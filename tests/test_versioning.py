# SPDX-License-Identifier: GPL-3.0-or-later
"""VERSIONING.md §7/§8: flight numbers, cuts.txt, --cut and flight verification."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
import zipfile
from datetime import datetime, timezone, date
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_audit5_release import _rewrite_zip  # noqa: E402


def _load_br():
    spec = importlib.util.spec_from_file_location("tern_build_release_versioning", PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_br()
HAVE_BUNDLE = (BR.BUNDLE_SRC / "bin" / "mpv").is_file()


def _tmpdir(prefix):
    root = HERE / ".tmp"
    root.mkdir(exist_ok=True)
    d = root / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _quiet(fn, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = fn(*args, **kwargs)
    return rc, buf.getvalue()


class TestFlightVersionMath(unittest.TestCase):
    def test_section8_vectors(self):
        self.assertEqual(BR.flight_seq("26.12.20"), 26122001)
        self.assertEqual(BR.flight_seq("26.12.20b"), 26122002)
        self.assertEqual(BR.flight_seq("26.12.20c"), 26122003)
        self.assertEqual(BR.flight_seq("26.12.20z"), 26122026)
        self.assertLess(BR.flight_seq("26.12.31z"), BR.flight_seq("27.01.01"))
        self.assertEqual(BR.flight_seq("27.01.01"), 27010101)

    def test_rejections(self):
        with self.assertRaises(ValueError):
            BR.flight_seq("26.02.30")
        with self.assertRaises(SystemExit):
            BR.flight_seq("26.12.20a")
        with self.assertRaises(SystemExit):
            BR.flight_seq("2027.01.07")
        with self.assertRaises(ValueError):
            BR.flight_seq("26.13.01")
        with self.assertRaises(SystemExit):
            BR.flight_seq("26.12.20bb")

    def test_next_flight_vectors(self):
        d20 = datetime(2026, 12, 20, tzinfo=timezone.utc)
        d21 = datetime(2026, 12, 21, tzinfo=timezone.utc)
        self.assertEqual(BR.next_flight(set(), d20), "26.12.20")
        self.assertEqual(BR.next_flight({"26.12.20"}, d20), "26.12.20b")
        self.assertEqual(BR.next_flight({"26.12.20", "26.12.20b"}, d20), "26.12.20c")
        self.assertEqual(BR.next_flight({"26.12.20", "26.12.20b"}, d21), "26.12.21")
        all_day = {"26.12.20"} | {"26.12.20" + chr(c) for c in range(ord("b"), ord("z") + 1)}
        with self.assertRaises(SystemExit) as cm:
            BR.next_flight(all_day, d20)
        self.assertIn("rest", str(cm.exception))

    def test_cuts_comments_read_append_and_duplicate(self):
        d = _tmpdir("versioning-cuts")
        self.addCleanup(shutil.rmtree, d, True)
        p = d / "release" / "cuts.txt"
        self.assertEqual(BR.read_cuts(p), [])
        p.parent.mkdir()
        p.write_text("# flight cuts\n26.12.20  # first\n\n26.12.20b\n", encoding="utf-8")
        self.assertEqual(BR.read_cuts(p), ["26.12.20", "26.12.20b"])
        BR.append_cut("26.12.20c", p)
        self.assertEqual(BR.read_cuts(p), ["26.12.20", "26.12.20b", "26.12.20c"])
        with self.assertRaises(SystemExit):
            BR.append_cut("26.12.20c", p)
        with self.assertRaises((SystemExit, ValueError)):
            BR.append_cut("26.12.20a", p)
        out = d / "written.txt"
        BR.write_cuts(["26.12.20", "26.12.20d"], out)
        self.assertEqual(out.read_text(encoding="utf-8"), "26.12.20\n26.12.20d\n")

    def test_taken_includes_v_tags_and_cuts_only(self):
        d = _tmpdir("versioning-taken")
        self.addCleanup(shutil.rmtree, d, True)
        cuts = d / "cuts.txt"
        cuts.write_text("26.12.20c\n", encoding="utf-8")
        tags = ["uiux36", "uiux35", "v26.12.20", "v26.12.20b", "other-tag"]
        with mock.patch.object(BR, "git_tags", return_value=tags):
            self.assertEqual(BR.taken_versions(cuts_path=cuts),
                             {"26.12.20", "26.12.20b", "26.12.20c"})
            self.assertEqual(BR.latest_published_seq(tags), 26122002)
            self.assertEqual(BR.latest_published_seq(tags, exclude_version="26.12.20b"), 26122001)
            self.assertEqual(BR.latest_published_seq(["uiux36"]), 36)

    def test_release_tag_and_flight_problems(self):
        self.assertEqual(BR.release_tag("26.12.20", "26.12.20"), "v26.12.20")
        self.assertEqual(BR.release_tag("2027.01.07", "uiux36"), "uiux36")
        self.assertEqual(BR.flight_version_problems("26.12.20", 26122001, "tern-tv-26.12.20",
                                                    "26.12.20", tags=["uiux36"]), [])
        # old 4-digit versions skip the flight checks entirely
        self.assertEqual(BR.flight_version_problems("2027.01.07", 36, "tern-tv-beta-old",
                                                    "uiux36", tags=["v26.12.20"]), [])
        bad = BR.flight_version_problems("26.12.20", 26122002, "tern-tv-26.12.20", "26.12.20",
                                         tags=["uiux36"])
        self.assertTrue(any("does not match flight_seq" in x for x in bad), bad)
        bad2 = BR.flight_version_problems("26.12.20", 26122001, "tern-tv-wrong", "26.12.20",
                                          tags=["uiux36"])
        self.assertTrue(any("flight build id" in x for x in bad2), bad2)
        bad3 = BR.flight_version_problems("26.12.20a", 26122002, "tern-tv-26.12.20a",
                                          "26.12.20a", tags=[])
        self.assertTrue(any("not a valid" in x for x in bad3), bad3)

    def test_published_date_warning(self):
        self.assertIsNone(BR.flight_published_warning("26.12.20", "2026-12-20T01:00:00Z"))
        self.assertIsNone(BR.flight_published_warning("26.12.20", "2026-12-21T23:00:00Z"))
        w = BR.flight_published_warning("26.12.20", "2026-12-23T00:00:00Z")
        self.assertIsNotNone(w)
        self.assertIn("WARNING", w)
        self.assertIsNone(BR.flight_published_warning("2027.01.07", "2027-01-20T00:00:00Z"))


class TestCutCli(unittest.TestCase):
    def _today(self):
        return datetime.now(timezone.utc).strftime("%y.%m.%d")

    def test_cut_dry_run_only_prints_and_writes_nothing(self):
        config_before = (PROJECT / "src" / "config.lua").read_bytes()
        cuts_path = PROJECT / "release" / "cuts.txt"
        had_cuts = cuts_path.exists()
        old_cuts = cuts_path.read_bytes() if had_cuts else None
        day = self._today()
        with mock.patch.object(BR, "git_tags", return_value=[]), \
                mock.patch.object(BR, "CUTS_PATH", cuts_path), \
                contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = BR.main(["--cut", "--dry-run"])
        self.assertEqual(rc, 0)
        text = buf.getvalue()
        self.assertIn("DRY-RUN cut: version " + day, text)
        self.assertIn("tern-tv-" + day, text)
        self.assertEqual((PROJECT / "src" / "config.lua").read_bytes(), config_before)
        self.assertEqual(cuts_path.exists(), had_cuts)
        if had_cuts:
            self.assertEqual(cuts_path.read_bytes(), old_cuts)

        # taken (git tags + cuts) determines the next letter.  Compute the
        # expected value from today's cuts so this stays true across a UTC date
        # rollover (the real cuts may belong to an earlier day).
        taken = set(BR.read_cuts(cuts_path))
        taken.add(day)  # mocked v<day> tag means the base flight for today is taken
        expected = BR.next_flight(taken)
        with mock.patch.object(BR, "git_tags", return_value=["v" + day]), \
                mock.patch.object(BR, "CUTS_PATH", cuts_path), \
                contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = BR.main(["--cut", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("DRY-RUN cut: version " + expected, buf.getvalue())
        self.assertEqual((PROJECT / "src" / "config.lua").read_bytes(), config_before)

    def test_cut_rejects_explicit_build_id_and_verify_combinations(self):
        for argv in (["--cut", "--dry-run", "--build-id", "x"],
                     ["--cut", "--dry-run", "some-build"],
                     ["--cut", "--verify", "x.zip"],
                     ["--cut", "--verify-update-json", "x.json"]):
            with self.subTest(argv=argv):
                with self.assertRaises(SystemExit):
                    BR.main(argv)
        with mock.patch.dict(os.environ, {"TERN_BUILD_ID": "x"}), self.assertRaises(SystemExit):
            BR.main(["--cut", "--dry-run"])

    def _copy_project(self, dest):
        for name in ("src", "assets", "deploy", "tools"):
            shutil.copytree(PROJECT / name, dest / name, dirs_exist_ok=True)
        for name in ("README.md", "THIRD_PARTY.md", "LICENSE", "fonts.conf"):
            src = PROJECT / name
            if src.is_file():
                shutil.copy2(src, dest / name)
        (dest / "release").mkdir(exist_ok=True)

    def test_temp_cut_builds_lean_and_second_cut_bumps_letter(self):
        d = _tmpdir("versioning-cutrun")
        self.addCleanup(shutil.rmtree, d, True)
        proj = d / "proj"
        self._copy_project(proj)
        env = os.environ.copy()
        # tests/.tmp lives inside the real tern-tv git checkout; stop git from
        # walking up and treating a published v<today> tag as this temp project's tag.
        env["GIT_CEILING_DIRECTORIES"] = str(d)
        env.update({"TERN_COMMIT": "testcommit", "TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "",
                    "TERN_CONTACT": ""})
        day = datetime.now(timezone.utc).strftime("%y.%m.%d")
        out1 = d / "out1"
        p = subprocess.run([sys.executable, "tools/build_release.py", "--cut", "--variant", "lean",
                            "--out-dir", str(out1)],
                           cwd=str(proj), env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("cut: version " + day, p.stdout)
        self.assertIn("tern-tv-" + day, p.stdout)
        self.assertEqual((proj / "release" / "cuts.txt").read_text(encoding="utf-8"), day + "\n")
        cfg = (proj / "src" / "config.lua").read_text(encoding="utf-8")
        self.assertIn('Config.APP_VERSION = "%s"' % day, cfg)
        self.assertIn('Config.APP_BUILD = "%s"' % day, cfg)
        seq1 = BR.flight_seq(day)
        self.assertIn("Config.APP_SEQ = %d" % seq1, cfg)
        z1 = out1 / ("tern-tv-" + day + "-lean.zip")
        self.assertTrue(z1.is_file())
        with zipfile.ZipFile(z1) as zf:
            self.assertEqual(json.loads(zf.read("manifest.json"))["build"], "tern-tv-" + day)
            vtext = zf.read("ports/tern-tv/VERSION").decode("utf-8")
        self.assertIn("build=tern-tv-" + day, vtext)
        self.assertIn("seq=%d" % seq1, vtext)
        self.assertIn("version=" + day, vtext)
        self.assertIn("label=" + day, vtext)
        v = subprocess.run([sys.executable, "tools/build_release.py", "--verify", str(z1)],
                           cwd=str(proj), env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

        # Second cut same day -> b, fresh config/seq, another zip.
        out2 = d / "out2"
        p2 = subprocess.run([sys.executable, "tools/build_release.py", "--cut", "--variant", "lean",
                             "--out-dir", str(out2)],
                            cwd=str(proj), env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        second = BR.next_flight({day}, now=datetime.now(timezone.utc))
        self.assertIn("cut: version " + second, p2.stdout)
        self.assertEqual((proj / "release" / "cuts.txt").read_text(encoding="utf-8"),
                         day + "\n" + second + "\n")
        cfg2 = (proj / "src" / "config.lua").read_text(encoding="utf-8")
        self.assertIn('Config.APP_VERSION = "%s"' % second, cfg2)
        self.assertIn("Config.APP_SEQ = %d" % BR.flight_seq(second), cfg2)
        self.assertTrue((out2 / ("tern-tv-" + second + "-lean.zip")).is_file())
        self.assertTrue(z1.is_file(), "a second cut must not overwrite the first build")


@unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
class TestFlightVerify(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = _tmpdir("versioning-verify")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        cls.ident = BR.read_config_identity()
        cls.version = cls.ident["version"]
        cls.label = cls.ident["label"]
        cls.seq = cls.ident["seq"]
        cls.build_id = "tern-tv-" + cls.version
        cls.out = cls.tmp / "out"
        cls.out.mkdir()
        env = {"TERN_COMMIT": "testcommit", "TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "",
               "TERN_CONTACT": ""}
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]), \
                mock.patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()):
            rc = BR.build_release(cls.build_id, cls.out, variant="both")
        if rc != 0:
            raise AssertionError("flight fixture build failed")
        cls.lean = cls.out / (cls.build_id + "-lean.zip")
        cls.full = cls.out / (cls.build_id + "-full.zip")
        vd = BR.flight_date(cls.version).isoformat()
        cls.published = vd + "T12:00:00Z"
        with contextlib.redirect_stdout(io.StringIO()):
            cls.info = BR.write_update_json(cls.build_id, cls.out, identity=cls.ident,
                                            notes_zh=["测试更新"], min_seq=18, published=cls.published)
        cls.json_path = cls.out / "tern-update.json"
        cls.tamper = cls.tmp / "tamper"
        cls.tamper.mkdir()

    def _v(self, path, **kw):
        kw.setdefault("config", self.ident)
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            return _quiet(BR.verify_release, path, **kw)

    def _j(self, path, **kw):
        kw.setdefault("config", self.ident)
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            return _quiet(BR.verify_update_json, path, **kw)

    def test_update_json_uses_v_tag_urls_and_flight_identity(self):
        info = json.loads(self.json_path.read_text(encoding="utf-8"))
        self.assertEqual(info["build"], self.build_id)
        self.assertEqual(info["version"], self.version)
        self.assertEqual(info["label"], self.version)
        self.assertEqual(info["seq"], BR.flight_seq(self.version))
        for variant in ("lean", "full"):
            self.assertEqual(info["assets"][variant]["url"],
                             "%s/v%s/%s-%s.zip" % (BR.UPDATE_URL_BASE, self.version,
                                                   self.build_id, variant))
        self.assertNotIn("/download/" + self.label + "/", json.dumps(info))

    def test_verify_zip_and_update_json_pass(self):
        rc, out = self._v(self.lean)
        self.assertEqual(rc, 0, out)
        self.assertIn("VERIFY OK", out)
        rc, out = self._j(self.json_path)
        self.assertEqual(rc, 0, out)
        self.assertIn("VERIFY UPDATE JSON OK", out)

    def test_already_published_tag_needs_allow_published(self):
        tags = ["uiux36", "v" + self.version]
        with mock.patch.object(BR, "git_tags", return_value=tags):
            rc, out = _quiet(BR.verify_release, self.lean, config=self.ident)
            self.assertNotEqual(rc, 0)
            self.assertIn("already a published tag", out)
            rc, out = _quiet(BR.verify_release, self.lean, config=self.ident, allow_published=True)
            self.assertEqual(rc, 0, out)
            rc, out = _quiet(BR.verify_update_json, self.json_path, config=self.ident)
            self.assertNotEqual(rc, 0)
            self.assertIn("already a published tag", out)
            rc, out = _quiet(BR.verify_update_json, self.json_path, config=self.ident, allow_published=True)
            self.assertEqual(rc, 0, out)

    def test_seq_must_beat_latest_published_tag(self):
        # Use the next flight after the current one (e.g. 26.12.20d for current
        # 26.12.20c) as the published tag whose seq must not be beaten.
        base = BR.flight_date(self.version).strftime("%y.%m.%d")
        taken = {base}
        for ch in "bcdefghijklmnopqrstuvwxyz":
            candidate = base + ch
            if BR.flight_seq(candidate) <= self.seq:
                taken.add(candidate)
        nxt = BR.next_flight(taken,
                             now=datetime.combine(BR.flight_date(self.version),
                                                  datetime.min.time(), tzinfo=timezone.utc))
        tags = ["uiux36", "v" + nxt]
        with mock.patch.object(BR, "git_tags", return_value=tags):
            rc, out = _quiet(BR.verify_release, self.lean, config=self.ident)
            self.assertNotEqual(rc, 0)
            self.assertIn("not higher than the latest published", out)
            rc, out = _quiet(BR.verify_update_json, self.json_path, config=self.ident,
                             allow_published=True)
            self.assertNotEqual(rc, 0)
            self.assertIn("not higher than the latest published", out)

    def test_seq_and_build_id_tampering_is_rejected(self):
        with zipfile.ZipFile(self.lean) as zf:
            vtext = zf.read("ports/tern-tv/VERSION").decode("utf-8")
        badseq = _rewrite_zip(self.lean, self.tamper / (self.build_id + "-lean.zip"),
                              extra={"ports/tern-tv/VERSION": vtext.replace(
                                  "seq=%d" % self.seq, "seq=%d" % (self.seq + 1)).encode("utf-8")})
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            rc, out = _quiet(BR.verify_release, badseq, config=self.ident)
        self.assertNotEqual(rc, 0)
        self.assertIn("does not match flight_seq", out)
        badbuild = _rewrite_zip(self.lean, self.tamper / (self.build_id + "-lean.zip"),
                                build="tern-tv-wrong")
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            rc, out = _quiet(BR.verify_release, badbuild, config=self.ident)
        self.assertNotEqual(rc, 0)
        self.assertIn("flight build id", out)

    def test_update_json_tampered_url_and_bad_build_are_rejected(self):
        bad = json.loads(self.json_path.read_text(encoding="utf-8"))
        bad["assets"]["lean"]["url"] = bad["assets"]["lean"]["url"].replace(
            "/download/v" + self.version + "/", "/download/" + self.label + "/")
        bp = self.tamper / "bad-url.json"
        bp.write_text(json.dumps(bad), encoding="utf-8")
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            rc, out = _quiet(BR.verify_update_json, bp, out_dir=self.out)
        self.assertNotEqual(rc, 0)
        self.assertIn("not tag-pinned", out)
        bad2 = json.loads(self.json_path.read_text(encoding="utf-8"))
        bad2["build"] = "tern-tv-wrong"
        bp2 = self.tamper / "bad-build.json"
        bp2.write_text(json.dumps(bad2), encoding="utf-8")
        with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
            rc, out = _quiet(BR.verify_update_json, bp2, out_dir=self.out)
        self.assertNotEqual(rc, 0)
        self.assertIn("flight build id", out)

    def test_published_date_diff_warning_is_nonfatal(self):
        d = self.tmp / "warn"
        d.mkdir()
        # reuse zips via out_dir; copy sidecars alongside a fresh json is not needed:
        # write the JSON in self.out with a far-away published timestamp, then restore.
        original = self.json_path.read_text(encoding="utf-8")
        try:
            vd = BR.flight_date(self.version)
            far = date.fromordinal(vd.toordinal() + 3).isoformat() + "T00:00:00Z"
            with contextlib.redirect_stdout(io.StringIO()):
                BR.write_update_json(self.build_id, self.out, identity=self.ident,
                                     notes_zh=["测试更新"], min_seq=18, published=far)
            with mock.patch.object(BR, "git_tags", return_value=["uiux36"]):
                rc, out = _quiet(BR.verify_update_json, self.json_path, config=self.ident)
            self.assertEqual(rc, 0, out)
            self.assertIn("WARNING: published date", out)
            self.assertIn("more than one day", out)
        finally:
            self.json_path.write_text(original, encoding="utf-8")

    def test_cli_verify_allow_published(self):
        with mock.patch.object(BR, "git_tags", return_value=["uiux36", "v" + self.version]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = BR.main(["--verify", str(self.lean)])
            self.assertNotEqual(rc, 0)
            self.assertIn("already a published tag", out.getvalue())
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc = BR.main(["--verify", str(self.lean), "--allow-published"])
            self.assertEqual(rc, 0, out2.getvalue())
            self.assertIn("VERIFY OK", out2.getvalue())


if __name__ == "__main__":
    unittest.main()
