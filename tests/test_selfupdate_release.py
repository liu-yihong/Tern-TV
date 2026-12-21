# SPDX-License-Identifier: GPL-3.0-or-later
"""Flight-version in-app-update release-side tests: VERSION, split launcher payload,
--update-json, parameterised --verify, legacy zip acceptance, and the stub/
selfupdate shell contracts.  The Lua-side selfupdate tests live elsewhere."""
from __future__ import annotations

import contextlib
import functools
import hashlib
import http.server
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

def _load_br():
    spec = importlib.util.spec_from_file_location("tern_build_release_selfupdate", PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

BR = _load_br()
from test_audit5_release import _find_bash, _rewrite_zip, HAVE_BUNDLE  # noqa: E402

BUILD_ID = "tern-tv-26.12.21c"
BUNDLE_ID = "e02791f8e6bf"  # sha256(shipped gate3a-mpv/SHA256SUMS)[:12] for the unchanged bundle


def _tmpdir(prefix):
    root = HERE / ".tmp"
    root.mkdir(exist_ok=True)
    d = root / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _quiet(fn, *args, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        rc = fn(*args, **kwargs)
    return rc, out.getvalue()


class TestUiux18PayloadAndVerify(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # VERSIONING.md: make verify tests deterministic even after the real
        # v26.12.21c tag / cuts.txt exists (CI tag run): only a legacy tag is seen.
        cls._tagpatch = mock.patch.object(BR, "git_tags", return_value=["uiux36"])
        cls._tagpatch.start()
        cls.addClassCleanup(cls._tagpatch.stop)
        cls.tmp = _tmpdir("selfupdate-release")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        cls.ident = BR.read_config_identity()
        env = {"TERN_COMMIT": "testcommit", "TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "", "TERN_CONTACT": ""}
        with mock.patch.dict(os.environ, env):
            rc, out = _quiet(BR.build_release, BUILD_ID, cls.tmp, variant=("both" if HAVE_BUNDLE else "lean"))
        if rc != 0:
            raise AssertionError("build failed: %s" % out)
        cls.lean = cls.tmp / (BUILD_ID + "-lean.zip")
        cls.full = cls.tmp / (BUILD_ID + "-full.zip") if HAVE_BUNDLE else None

    def test_payload_mapping_has_stub_run_selfupdate_and_version(self):
        pairs = dict((arc, p) for p, arc in BR.payload("lean"))
        for arc in (BR.VERSION_ARC, BR.RUN_ARC, BR.SELFUPDATE_ARC, BR.STUB_ARC):
            self.assertIn(arc, pairs)
        self.assertEqual(pairs[BR.STUB_ARC].name, "stub.sh")
        self.assertEqual(pairs[BR.RUN_ARC].name, "tern-tv.sh")
        self.assertEqual(pairs[BR.SELFUPDATE_ARC].name, "selfupdate.sh")
        self.assertEqual(pairs[BR.VERSION_ARC].name, "config.lua")
        for variant in ("full", "lean"):
            for arc in (BR.VERSION_ARC, BR.RUN_ARC, BR.SELFUPDATE_ARC, BR.STUB_ARC):
                self.assertIn(arc, BR.REQUIRED_ARCS[variant])
            for arc in (BR.RUN_ARC, BR.SELFUPDATE_ARC, BR.STUB_ARC):
                self.assertIn(arc, BR.EXEC_ARCS[variant])
                self.assertTrue(BR.is_executable(arc))
        self.assertFalse([a for a in BR.REQUIRED_ARCS["lean"] if a.startswith(BR.BUNDLE_ARC + "/")])

    def test_u4_payload_rule_docs_excluded_short_readme_and_install_cap(self):
        arcs = [arc for _, arc in BR.payload("lean")]
        self.assertFalse([a for a in arcs if a == "docs" or a.startswith("docs/")],
                         "AUDIT-7 U4: docs/ must not be in the update payload")
        self.assertIn(BR.README_ARC, arcs, "the short real README ships")
        self.assertIn(BR.INSTALL_ARC, arcs)
        self.assertLessEqual((PROJECT / "README.md").stat().st_size, BR.README_MAX_BYTES)
        self.assertLessEqual(len((PROJECT / "deploy" / "INSTALL.txt").read_bytes().splitlines()),
                             BR.INSTALL_MAX_LINES)
        for path in ([self.full] if self.full else []) + [self.lean]:
            with zipfile.ZipFile(path) as zf:
                names = zf.namelist()
                self.assertFalse([n for n in names if n == "docs" or n.startswith("docs/")])
                self.assertIn(BR.README_ARC, names)
                self.assertLessEqual(len(zf.read(BR.README_ARC)), BR.README_MAX_BYTES)
                self.assertLessEqual(len(zf.read(BR.INSTALL_ARC).splitlines()), BR.INSTALL_MAX_LINES)

    def test_version_matches_config_and_commit_override(self):
        ident = self.ident
        for path in ([self.full] if self.full else []) + [self.lean]:
            with zipfile.ZipFile(path) as zf:
                text = zf.read(BR.VERSION_ARC).decode("utf-8")
                self.assertEqual(text, "build=%s\nseq=%d\nversion=%s\nlabel=%s\ncommit=testcommit\n" % (
                    BUILD_ID, ident["seq"], ident["version"], ident["label"]))
                m = json.loads(zf.read("manifest.json"))
                entry = next(f for f in m["files"] if f["path"] == BR.VERSION_ARC)
                self.assertEqual(entry["sha256"], hashlib.sha256(text.encode("utf-8")).hexdigest())
                self.assertIn("run.sh", [n.rsplit("/", 1)[-1] for n in zf.namelist()])

    def test_launcher_files_ship_verbatim_and_are_executable(self):
        for path in ([self.full] if self.full else []) + [self.lean]:
            with zipfile.ZipFile(path) as zf:
                self.assertEqual(zf.read(BR.STUB_ARC), (PROJECT / "deploy" / "stub.sh").read_bytes())
                self.assertEqual(zf.read(BR.RUN_ARC), (PROJECT / "deploy" / "tern-tv.sh").read_bytes())
                self.assertEqual(zf.read(BR.SELFUPDATE_ARC), (PROJECT / "deploy" / "selfupdate.sh").read_bytes())
                for arc in (BR.RUN_ARC, BR.SELFUPDATE_ARC, BR.STUB_ARC):
                    self.assertTrue((zf.getinfo(arc).external_attr >> 16) & 0o111, arc)

    def test_source_full_ships_in_both_zips_and_is_the_full_variant_text(self):
        variants = ("lean", "full") if BR.BUNDLE_SRC.is_dir() else ("lean",)
        for variant in variants:
            arcs = [arc for _, arc in BR.payload(variant)]
            self.assertIn(BR.SOURCE_FULL_ARC, arcs)
        for variant in ("lean", "full"):
            self.assertIn(BR.SOURCE_FULL_ARC, BR.REQUIRED_ARCS[variant])
        paths = [(self.lean, "lean")] + ([(self.full, "full")] if self.full else [])
        for path, variant in paths:
            with self.subTest(zip=path.name), zipfile.ZipFile(path) as zf:
                self.assertIn(BR.SOURCE_FULL_ARC, zf.namelist())
                fulltxt = zf.read(BR.SOURCE_FULL_ARC).decode("utf-8")
                self.assertIn("Build: %s   Variant: full" % BUILD_ID, fulltxt)
                self.assertIn(BR.SOURCE_GPL_FULL, fulltxt)
                self.assertNotIn(BR.SOURCE_GPL_LEAN, fulltxt)
                self.assertNotRegex(fulltxt, r"\{[^{}]*\}")
                stxt = zf.read(BR.SOURCE_ARC).decode("utf-8")
                self.assertIn("Build: %s   Variant: %s" % (BUILD_ID, variant), stxt)
                if variant == "full":
                    self.assertEqual(stxt, fulltxt, "full zip carries the same full text twice")
                else:
                    self.assertNotEqual(stxt, fulltxt, "lean SOURCE must be lean, SOURCE-full must be full")

    def test_verify_requires_source_full_and_checks_its_build_variant(self):
        d = self.tmp / "sourcefull"
        d.mkdir(exist_ok=True)
        missing = _rewrite_zip(self.lean, d / (BUILD_ID + "-lean.zip"), remove=(BR.SOURCE_FULL_ARC,))
        rc, out = _quiet(BR.verify_release, missing)
        self.assertNotEqual(rc, 0)
        self.assertIn("missing required payload file: " + BR.SOURCE_FULL_ARC, out)
        with zipfile.ZipFile(self.lean) as zf:
            fulltxt = zf.read(BR.SOURCE_FULL_ARC)
        wrong_build = fulltxt.replace(("Build: %s" % BUILD_ID).encode(), b"Build: wrong-build")
        wd = d / "wrong-build"; wd.mkdir(exist_ok=True)
        bad = _rewrite_zip(self.lean, wd / (BUILD_ID + "-lean.zip"), extra={BR.SOURCE_FULL_ARC: wrong_build})
        rc, out = _quiet(BR.verify_release, bad)
        self.assertNotEqual(rc, 0)
        self.assertIn("SOURCE-full.txt has wrong Build/Variant line", out)
        wrong_variant = fulltxt.replace(b"Variant: full", b"Variant: lean")
        wv = d / "wrong-variant"; wv.mkdir(exist_ok=True)
        bad2 = _rewrite_zip(self.lean, wv / (BUILD_ID + "-lean.zip"), extra={BR.SOURCE_FULL_ARC: wrong_variant})
        rc, out = _quiet(BR.verify_release, bad2)
        self.assertNotEqual(rc, 0)
        self.assertIn("SOURCE-full.txt has wrong Build/Variant line", out)

    def test_verify_accepts_built_zip_and_rejects_config_mismatch(self):
        rc, out = _quiet(BR.verify_release, self.lean)
        self.assertEqual(rc, 0, out)
        self.assertIn("VERIFY OK", out)
        rc, out = _quiet(BR.verify_release, self.lean, config={"version": "1999.01.01", "label": "uiux0", "seq": 1})
        self.assertNotEqual(rc, 0)
        self.assertIn("VERSION version", out)
        self.assertIn("VERSION label", out)
        self.assertIn("VERSION seq", out)
        rc, out = _quiet(BR.verify_release, self.lean, check_config=False)
        self.assertEqual(rc, 0, out)

    def test_verify_rejects_tampered_version_and_missing_version(self):
        with zipfile.ZipFile(self.lean) as zf:
            vtext = zf.read(BR.VERSION_ARC).decode("utf-8")
        tampered = self.tmp / "tampered-version.zip"
        _rewrite_zip(self.lean, tampered, extra={BR.VERSION_ARC: vtext.replace("seq=%d" % self.ident["seq"], "seq=1").encode("utf-8")})
        rc, out = _quiet(BR.verify_release, tampered)
        self.assertNotEqual(rc, 0)
        self.assertIn("VERSION seq", out)
        nover = self.tmp / "missing-version.zip"
        _rewrite_zip(self.lean, nover, remove=(BR.VERSION_ARC,))
        rc, out = _quiet(BR.verify_release, nover)
        self.assertNotEqual(rc, 0)
        self.assertIn("missing required payload file: " + BR.VERSION_ARC, out)

    def test_verify_accepts_legacy_layout_without_new_files(self):
        ldir = self.tmp / "legacy"
        ldir.mkdir(exist_ok=True)
        legacy = ldir / (BUILD_ID + "-lean.zip")
        _rewrite_zip(self.lean, legacy, remove=(BR.VERSION_ARC, BR.RUN_ARC, BR.SELFUPDATE_ARC))
        rc, out = _quiet(BR.verify_release, legacy)
        self.assertEqual(rc, 0, "pre-uiux18 layout should still verify: " + out)

    def test_default_build_writes_no_update_json(self):
        self.assertFalse((self.tmp / "tern-update.json").exists())

    def test_read_config_identity_current(self):
        self.assertEqual(self.ident["version"], "26.12.21c")
        self.assertEqual(self.ident["label"], "26.12.21c")
        self.assertEqual(self.ident["seq"], 26122103)
        self.assertIn("commit=", BR.render_version_text("bid", env={"TERN_COMMIT": "abc123"}))
        self.assertIn("commit=abc123", BR.render_version_text("bid", env={"TERN_COMMIT": "abc123"}))


@unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
class TestUpdateJson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tagpatch = mock.patch.object(BR, "git_tags", return_value=["uiux36"])
        cls._tagpatch.start()
        cls.addClassCleanup(cls._tagpatch.stop)
        cls.tmp = _tmpdir("selfupdate-json")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        env = {"TERN_COMMIT": "testcommit", "TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "", "TERN_CONTACT": ""}
        with mock.patch.dict(os.environ, env):
            rc, out = _quiet(BR.main, ["--variant", "both", "--build-id", BUILD_ID, "--out-dir", str(cls.tmp),
                                        "--update-json", "--note-zh", "修复 A", "--note-zh", "新增 B",
                                        "--published", "2026-12-20T09:00:00Z"])
        if rc != 0:
            raise AssertionError("build --update-json failed: %s" % out)
        cls.json_path = cls.tmp / "tern-update.json"
        cls.full = cls.tmp / (BUILD_ID + "-full.zip")
        cls.lean = cls.tmp / (BUILD_ID + "-lean.zip")
        cls.info = json.loads(cls.json_path.read_text(encoding="utf-8"))

    def test_update_json_fields_and_tag_pinned_assets(self):
        info = self.info
        self.assertEqual(info["schema"], 1)
        self.assertEqual(info["build"], BUILD_ID)
        self.assertEqual(info["seq"], 26122103)
        self.assertEqual(info["version"], "26.12.21c")
        self.assertEqual(info["label"], "26.12.21c")
        self.assertEqual(info["published"], "2026-12-20T09:00:00Z")
        self.assertEqual(info["min_seq"], 18)
        self.assertEqual(info["notes_zh"], ["修复 A", "新增 B"])
        self.assertEqual(info["bundle_id"], BUNDLE_ID)
        self.assertEqual(info["bundle_id"], BR.bundle_id_for_zip(self.full))
        for variant, path in (("lean", self.lean), ("full", self.full)):
            a = info["assets"][variant]
            self.assertEqual(a["url"], "https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21c/%s-%s.zip" % (BUILD_ID, variant))
            self.assertEqual(a["size"], path.stat().st_size)
            self.assertEqual(a["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertNotIn("/latest/", a["url"])

    def test_verify_update_json_accepts_and_checks_previous_seq(self):
        rc, out = _quiet(BR.verify_update_json, self.json_path)
        self.assertEqual(rc, 0, out)
        rc, out = _quiet(BR.verify_update_json, self.json_path, config=BR.read_config_identity())
        self.assertEqual(rc, 0, out)
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122000})
        self.assertEqual(rc, 0, out)
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122001})
        self.assertEqual(rc, 0, out + " previous flight 26.12.20 (seq 26122001) must be accepted as previous")
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122002})
        self.assertEqual(rc, 0, out + " previous flight 26.12.20b (seq 26122002) must be accepted as previous")
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122003})
        self.assertEqual(rc, 0, out + " previous flight 26.12.20c (seq 26122003) must be accepted as previous")
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122101})
        self.assertEqual(rc, 0, out + " previous flight 26.12.21 (seq 26122101) must be accepted as previous")
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122102})
        self.assertEqual(rc, 0, out + " previous flight 26.12.21b (seq 26122102) must be accepted as previous")
        rc, out = _quiet(BR.verify_update_json, self.json_path, previous_json={"seq": 26122103})
        self.assertNotEqual(rc, 0)
        self.assertIn("not greater", out)
        rc, out = _quiet(BR.main, ["--verify-update-json", str(self.json_path), "--out-dir", str(self.tmp)])
        self.assertEqual(rc, 0, out)

    def test_verify_update_json_rejects_url_and_size_tampering(self):
        bad = json.loads(json.dumps(self.info))
        bad["assets"]["lean"]["url"] = bad["assets"]["lean"]["url"].replace("/download/v26.12.21c/", "/latest/download/")
        p = self.tmp / "bad-url.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        rc, out = _quiet(BR.verify_update_json, p)
        self.assertNotEqual(rc, 0)
        self.assertIn("not tag-pinned", out)
        bad2 = json.loads(json.dumps(self.info))
        bad2["assets"]["full"]["size"] += 1
        p2 = self.tmp / "bad-size.json"
        p2.write_text(json.dumps(bad2), encoding="utf-8")
        rc, out = _quiet(BR.verify_update_json, p2)
        self.assertNotEqual(rc, 0)
        self.assertIn("size mismatch", out)
        bad3 = json.loads(json.dumps(self.info))
        bad3["bundle_id"] = "000000000000"
        p3 = self.tmp / "bad-bundle.json"
        p3.write_text(json.dumps(bad3), encoding="utf-8")
        rc, out = _quiet(BR.verify_update_json, p3)
        self.assertNotEqual(rc, 0)
        self.assertIn("bundle_id mismatch", out)


class TestLauncherScriptContracts(unittest.TestCase):
    def test_scripts_have_spdx_and_expected_shebang(self):
        for name, shebang in (("stub.sh", "#!/bin/bash"), ("tern-tv.sh", "#!/bin/bash"), ("selfupdate.sh", "#!/bin/sh")):
            lines = (PROJECT / "deploy" / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], shebang, name)
            self.assertTrue(any("SPDX-License-Identifier: GPL-3.0-or-later" in l for l in lines[:4]), name)

    def test_run_sh_is_slot_aware_and_keeps_contracts(self):
        sh = (PROJECT / "deploy" / "tern-tv.sh").read_text(encoding="utf-8")
        for needle in ('GAMEDIR="${TERN_GAMEDIR:-/storage/roms/ports/tern-tv}"', 'APP_DIR="${TERN_APP_DIR:-$GAMEDIR}"',
                       'export TERN_APP_DIR="$APP_DIR"', 'export TERN_BUNDLE_ID=', '--script="$APP_DIR/src/tv.lua"',
                       '--input-conf="$APP_DIR/fallback.conf"', '"$GPK_BIN" "mpv" -c "$APP_DIR/tern.gptk"',
                       'if [ "$RC" = "75" ]; then exit 75; fi', 'backlight_restore() {', 'trap cleanup EXIT',
                       'HW_BUNDLE="$GAMEDIR/gate3a-mpv"', 'GPK_BIN=""', 'export TERN_HWDEC_BUNDLE=0'):
            self.assertIn(needle, sh, "run.sh missing %r" % needle)
        self.assertLess(sh.index('if [ "$RC" = "75" ]'), sh.index('if [ "$RC" = "0" ]'))
        self.assertLess(sh.index('if [ "$RC" = "75" ]'), sh.index('automatic fallback to stock mpv'))

    def test_stub_and_selfupdate_contracts(self):
        stub = (PROJECT / "deploy" / "stub.sh").read_text(encoding="utf-8")
        for needle in ('TERN_GAMEDIR', 'TERN_APP_DIR="$pick"', '$APPS/trial', '$APPS/rolled_back', '$APPS/bad',
                       'gate3a-mpv.new/.ready', '[ "$rc" = 75 ]', 'seq_of()', 'usable()'):
            self.assertIn(needle, stub)
        su = (PROJECT / "deploy" / "selfupdate.sh").read_text(encoding="utf-8")
        for needle in ('check)', 'fetch)', 'stage-app)', 'stage-bundle)', 'unzip -l "$zip" | awk',
                       'sha256sum -c -', 'TERN_SELFUPDATE_ALLOW_HTTP', 'releases/download/*',
                       'VERSION does not match update info', 'bundle id mismatch', 'trial.tmp', 'selfupdate.sh'):
            self.assertIn(needle, su)
        self.assertNotIn('latest/download/tern-tv-26.12.21c', su)

    def test_deploy_to_device_maps_new_launcher_files(self):
        t = (PROJECT / "tools" / "deploy_to_device.py").read_text(encoding="utf-8")
        for needle in ("'deploy' / 'stub.sh'", "'deploy' / 'tern-tv.sh'", "'deploy' / 'selfupdate.sh'",
                       "'/storage/roms/ports_scripts/tern-tv.sh'", "TARGET + '/run.sh'", "TARGET + '/selfupdate.sh'"):
            self.assertIn(needle, t)
        self.assertNotIn("assets' / 'bin' / 'gptokeyb'", t)

    def test_source_template_lists_new_own_sources_and_keeps_six_placeholders(self):
        text = (PROJECT / "assets" / "SOURCE.txt").read_text(encoding="utf-8")
        for needle in ("ports/tern-tv/run.sh", "ports/tern-tv/selfupdate.sh", "ports/tern-tv/update_sources.sh", "companion source archive"):
            self.assertIn(needle, text)
        import re as _re
        self.assertEqual(set(_re.findall(r"\{([A-Z0-9_]+)\}", text)),
                         {"BUILD_ID", "VARIANT", "GPL_COMPONENTS", "SOURCE_URL", "SOURCE_SHA256", "CONTACT"})


BASH = _find_bash()
UNZIP = shutil.which("unzip")


def _make_app(copy_dir, seq, build, body):
    (copy_dir / "src").mkdir(parents=True, exist_ok=True)
    (copy_dir / "src" / "tv.lua").write_text("-- test app\n", encoding="utf-8")
    (copy_dir / "VERSION").write_text("build=%s\nseq=%d\nversion=26.12.20\nlabel=26.12.20\ncommit=test\n" % (build, seq), encoding="utf-8")
    (copy_dir / "run.sh").write_text(body, encoding="utf-8")


@unittest.skipUnless(BASH, "bash is not usable here")
class TestStubBehaviour(unittest.TestCase):
    def _run_stub(self, gamedir, extra_env=None):
        env = os.environ.copy()
        env.pop("TERN_APP_DIR", None)
        env.pop("TERN_GAMEDIR", None)
        env["TERN_GAMEDIR"] = str(gamedir)
        if extra_env:
            env.update(extra_env)
        return subprocess.run([BASH, str(PROJECT / "deploy" / "stub.sh")], capture_output=True, text=True, timeout=40, env=env)

    def test_picks_highest_seq_and_passes_paths(self):
        work = _tmpdir("stub-pick"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        marker = work / "runs.txt"
        body = '#!/bin/bash\necho "$TERN_APP_DIR|$TERN_HOME|$TERN_GAMEDIR" >> "$MARKER"\nexit 0\n'
        _make_app(gamedir, 18, "base18", body)
        _make_app(gamedir / "app" / "a", 18, "slot18", body)
        _make_app(gamedir / "app" / "b", 19, "slot19", body)
        proc = self._run_stub(gamedir, {"MARKER": str(marker)})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = marker.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1, lines)
        parts = lines[0].split("|")
        self.assertEqual(Path(parts[0]), gamedir / "app" / "b")
        self.assertEqual(Path(parts[1]), gamedir)
        self.assertEqual(Path(parts[2]), gamedir)

    def test_rc75_restarts_once_then_returns_zero(self):
        work = _tmpdir("stub-rc75"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        marker = work / "runs.txt"
        body = ('#!/bin/bash\nn=0\n[ -f "$MARKER.count" ] && n=$(cat "$MARKER.count")\nn=$((n + 1))\necho "$n" > "$MARKER.count"\n'
                'echo "run$n" >> "$MARKER"\nif [ "$n" = 1 ]; then exit 75; fi\nexit 0\n')
        _make_app(gamedir, 18, "base18", body)
        proc = self._run_stub(gamedir, {"MARKER": str(marker)})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(marker.read_text(encoding="utf-8").splitlines(), ["run1", "run2"])

    def test_failed_trial_is_marked_bad_and_previous_copy_runs(self):
        work = _tmpdir("stub-trial"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        marker = work / "runs.txt"
        body = '#!/bin/bash\necho "ran:$TERN_APP_DIR" >> "$MARKER"\nexit 0\n'
        _make_app(gamedir, 18, "base18", body)
        _make_app(gamedir / "app" / "a", 19, "bad19", body)
        (gamedir / "app" / "trial").write_text("bad19\n2\n", encoding="utf-8")
        proc = self._run_stub(gamedir, {"MARKER": str(marker)})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = marker.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertEqual(Path(lines[0].split("ran:", 1)[1]), gamedir)
        self.assertIn("bad19", (gamedir / "app" / "bad").read_text(encoding="utf-8"))
        self.assertIn("bad19", (gamedir / "app" / "rolled_back").read_text(encoding="utf-8"))
        self.assertFalse((gamedir / "app" / "trial").exists())

    def test_stub_ignores_staged_bundle_until_ready(self):
        work = _tmpdir("stub-u2-staged"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        body = '#!/bin/bash\nexit 0\n'
        _make_app(gamedir, 18, "base18", body)
        (gamedir / "gate3a-mpv").mkdir()
        (gamedir / "gate3a-mpv" / "old.txt").write_text("old", encoding="utf-8")
        newtree = gamedir / "gate3a-mpv.new"; newtree.mkdir()
        (newtree / "new.txt").write_text("new", encoding="utf-8")
        (newtree / ".staged").write_text("", encoding="utf-8")
        proc = self._run_stub(gamedir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((newtree / ".staged").is_file(), "U2: stub must ignore a .staged bundle")
        self.assertEqual((gamedir / "gate3a-mpv" / "old.txt").read_text(encoding="utf-8"), "old")
        self.assertFalse((gamedir / "gate3a-mpv" / "new.txt").exists())

    def test_stub_swaps_ready_bundle_and_keeps_old(self):
        work = _tmpdir("stub-u2-ready"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        body = '#!/bin/bash\nexit 0\n'
        _make_app(gamedir, 18, "base18", body)
        (gamedir / "gate3a-mpv").mkdir()
        (gamedir / "gate3a-mpv" / "old.txt").write_text("old", encoding="utf-8")
        newtree = gamedir / "gate3a-mpv.new"; newtree.mkdir()
        (newtree / "new.txt").write_text("new", encoding="utf-8")
        (newtree / ".ready").write_text("", encoding="utf-8")
        proc = self._run_stub(gamedir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((gamedir / "gate3a-mpv" / "new.txt").is_file())
        self.assertEqual((gamedir / "gate3a-mpv.old" / "old.txt").read_text(encoding="utf-8"), "old")
        self.assertFalse(newtree.exists())


def _make_update_zip(zip_path, build, seq, *, include_ports_script=True, gate3a=False, source_variant="lean"):
    files = {}
    def add(arc, data):
        files[arc] = data if isinstance(data, bytes) else data.encode("utf-8")
    add("ports/tern-tv/VERSION", "build=%s\nseq=%d\nversion=26.12.21c\nlabel=26.12.21c\ncommit=test\n" % (build, seq))
    add("ports/tern-tv/SOURCE.txt", "Build: %s   Variant: %s\n" % (build, source_variant))
    add("ports/tern-tv/SOURCE-full.txt", "Build: %s   Variant: full\n" % build)
    add("ports/tern-tv/run.sh", "#!/bin/bash\nexit 0\n")
    add("ports/tern-tv/selfupdate.sh", "#!/bin/sh\nexit 0\n")
    add("ports/tern-tv/src/tv.lua", "-- test\n")
    if include_ports_script:
        add("ports_scripts/tern-tv.sh", "#!/bin/bash\nexit 0\n")
    if gate3a:
        add("ports/tern-tv/gate3a-mpv/SHA256SUMS", "abc  bin/mpv\n")
        add("ports/tern-tv/gate3a-mpv/bin/mpv", b"fake")
    lines = ["%s  %s\n" % (hashlib.sha256(d).hexdigest(), a) for a, d in sorted(files.items())]
    lines.sort()
    manifest = "".join(lines)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for a in sorted(files):
            zf.writestr(a, files[a])
        zf.writestr("manifest.sha256", manifest)
    return zip_path


@unittest.skipUnless(BASH and UNZIP, "bash+unzip not usable here")
class TestSelfupdateStage(unittest.TestCase):
    def _run(self, args, env_extra):
        env = os.environ.copy()
        env.update(env_extra)
        return subprocess.run([BASH, str(PROJECT / "deploy" / "selfupdate.sh")] + list(args),
                              capture_output=True, text=True, timeout=60, env=env)

    def test_stage_app_into_free_slot_and_updates_stub(self):
        work = _tmpdir("selfupdate-stage"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        stub = work / "ports_scripts" / "tern-tv.sh"; stub.parent.mkdir(parents=True)
        stub.write_text("#!/bin/bash\n# old stub\nexit 0\n", encoding="utf-8")
        zip_path = work / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 18)
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir),
               "TERN_STUB_PATH": str(stub)}
        proc = self._run(["stage-app", str(zip_path), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(proc.stdout.strip().splitlines()[-1].startswith("OK stage-app"), proc.stdout)
        self.assertTrue((gamedir / "app" / "a" / "VERSION").is_file())
        self.assertIn("build=%s" % BUILD_ID, (gamedir / "app" / "a" / "VERSION").read_text(encoding="utf-8"))
        self.assertEqual((gamedir / "app" / "trial").read_text(encoding="utf-8"), "%s\n0\n" % BUILD_ID)
        self.assertEqual(stub.read_text(encoding="utf-8"), "#!/bin/bash\nexit 0\n")

    def test_stage_app_rejects_version_mismatch(self):
        work = _tmpdir("selfupdate-mismatch"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        zip_path = work / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 17)
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["stage-app", str(zip_path), BUILD_ID, "18"], env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("FAIL VERSION does not match update info", proc.stdout)
        self.assertFalse((gamedir / "app" / "a").exists())

    def test_fetch_rejects_non_allowlisted_url(self):
        work = _tmpdir("selfupdate-url"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["fetch", "http://example.test/x.zip", "10", "00", str(work / "o.zip")], env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("FAIL url not allowed", proc.stdout)

    def test_stage_bundle_places_staged_tree_not_ready(self):
        work = _tmpdir("selfupdate-bundle"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        zip_path = work / "full.zip"
        _make_update_zip(zip_path, BUILD_ID, 18, include_ports_script=False, gate3a=True)
        with zipfile.ZipFile(zip_path) as zf:
            bid = hashlib.sha256(zf.read("ports/tern-tv/gate3a-mpv/SHA256SUMS")).hexdigest()[:12]
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["stage-bundle", str(zip_path), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".staged").is_file())
        self.assertEqual((gamedir / "gate3a-mpv.new" / ".staged").read_text(encoding="utf-8"), bid,
                         "V3: .staged must carry the expected bundle id")
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists(),
                         "U2: stem-bundle must not mark the bundle ready before stage-app commits")
        self.assertTrue((gamedir / "gate3a-mpv.new" / "SHA256SUMS").is_file())

    def test_stage_app_deletes_its_zip_and_cleans_stale_parts_after_commit(self):
        work = _tmpdir("selfupdate-t4"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        su = gamedir / ".selfupdate"; su.mkdir()
        for n in ("app.zip.part", "app-000000000000.zip.part", "full.zip.part",
                  "full-000000000000.zip.part", "update.json.part", "full.zip"):
            (su / n).write_text("stale", encoding="utf-8")
        zip_path = work / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 18)
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["stage-app", str(zip_path), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(zip_path.exists(), "app.zip must be deleted after the stage-app commit")
        for n in ("app.zip.part", "app-000000000000.zip.part", "full.zip.part",
                  "full-000000000000.zip.part", "update.json.part", "full.zip"):
            self.assertFalse((su / n).exists(), "stale part/cache %s was not cleaned" % n)

    def test_stage_app_full_edition_uses_lean_zip_source_full(self):
        work = _tmpdir("selfupdate-t5-app"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        (gamedir / "SOURCE.txt").write_text("Build: old-base   Variant: full\n", encoding="utf-8")
        zip_path = work / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 18, source_variant="lean")
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir),
               "TERN_HWDEC_BUNDLE": "1"}
        proc = self._run(["stage-app", str(zip_path), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        text = (gamedir / "app" / "a" / "SOURCE.txt").read_text(encoding="utf-8")
        self.assertIn("Build: %s   Variant: full" % BUILD_ID, text)
        self.assertNotIn("old-base", text)

    def test_stage_bundle_stashes_source_and_stage_app_consumes_it(self):
        work = _tmpdir("selfupdate-t5-bundle"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        (gamedir / "SOURCE.txt").write_text("Build: old-base   Variant: full\n", encoding="utf-8")
        full_zip = work / "full.zip"
        _make_update_zip(full_zip, BUILD_ID, 18, gate3a=True, source_variant="full")
        with zipfile.ZipFile(full_zip) as zf:
            bid = hashlib.sha256(zf.read("ports/tern-tv/gate3a-mpv/SHA256SUMS")).hexdigest()[:12]
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir),
               "TERN_HWDEC_BUNDLE": "1"}
        proc = self._run(["stage-bundle", str(full_zip), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(full_zip.exists(), "full.zip must be deleted after the stage-bundle commit")
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".staged").is_file())
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists())
        self.assertTrue((gamedir / ".selfupdate" / "SOURCE-full.staged").is_file())
        app_zip = work / "app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "18", bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        text = (gamedir / "app" / "a" / "SOURCE.txt").read_text(encoding="utf-8")
        self.assertIn("Build: %s   Variant: full" % BUILD_ID, text)
        self.assertFalse((gamedir / ".selfupdate" / "SOURCE-full.staged").exists())
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".ready").is_file(),
                        "U2: stage-app promotes .staged to .ready after its slot commit")
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".staged").exists())

    def test_stage_app_failure_after_bundle_removes_new_bundle_and_stash(self):
        work = _tmpdir("selfupdate-t2"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        (gamedir / "SOURCE.txt").write_text("Build: old-base   Variant: full\n", encoding="utf-8")
        full_zip = work / "full.zip"
        _make_update_zip(full_zip, BUILD_ID, 18, gate3a=True, source_variant="full")
        with zipfile.ZipFile(full_zip) as zf:
            bid = hashlib.sha256(zf.read("ports/tern-tv/gate3a-mpv/SHA256SUMS")).hexdigest()[:12]
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir),
               "TERN_HWDEC_BUNDLE": "1"}
        proc = self._run(["stage-bundle", str(full_zip), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".staged").is_file())
        app_zip = work / "bad-app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "17"], env)  # seq mismatch -> fail
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("VERSION does not match update info", proc.stdout)
        self.assertFalse((gamedir / "gate3a-mpv.new").exists(),
                         "stage-app failure after stage-bundle must remove gate3a-mpv.new")
        self.assertFalse((gamedir / ".selfupdate" / "SOURCE-full.staged").exists())
        self.assertFalse((gamedir / "app" / "trial").exists())
        self.assertFalse((gamedir / "app" / "a").exists())

    def test_stage_app_copies_update_json_to_slot_whats_new(self):
        work = _tmpdir("selfupdate-u7"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        su = gamedir / ".selfupdate"; su.mkdir()
        info = {"schema": 1, "build": BUILD_ID, "seq": 18, "label": "26.12.21c",
                "notes_zh": ["第一行更新内容", "第二行更新内容"]}
        raw = json.dumps(info, ensure_ascii=False)
        (su / "update.json").write_text(raw, encoding="utf-8")
        zip_path = work / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 18)
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["stage-app", str(zip_path), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        copied = gamedir / "app" / "a" / "WHATS_NEW.json"
        self.assertTrue(copied.is_file(), "U7: stage-app must copy notes into the new running slot")
        self.assertEqual(json.loads(copied.read_text(encoding="utf-8"))["notes_zh"], info["notes_zh"])
        self.assertEqual(json.loads(copied.read_text(encoding="utf-8"))["build"], BUILD_ID)

    def test_next_stage_bundle_replaces_an_interrupted_staged_tree(self):
        work = _tmpdir("selfupdate-u2-left"); self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"; gamedir.mkdir()
        zip_path = work / "full.zip"
        _make_update_zip(zip_path, BUILD_ID, 18, include_ports_script=False, gate3a=True,
                         source_variant="full")
        with zipfile.ZipFile(zip_path) as zf:
            bid = hashlib.sha256(zf.read("ports/tern-tv/gate3a-mpv/SHA256SUMS")).hexdigest()[:12]
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        proc = self._run(["stage-bundle", str(zip_path), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        stale = gamedir / "gate3a-mpv.new" / "stale-marker"
        stale.write_text("old interrupted staged tree", encoding="utf-8")
        zip2 = work / "full2.zip"
        _make_update_zip(zip2, BUILD_ID, 18, include_ports_script=False, gate3a=True,
                         source_variant="full")
        proc = self._run(["stage-bundle", str(zip2), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(stale.exists(), "a new stage-bundle must replace the old .new tree")
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".staged").is_file())
        self.assertEqual((gamedir / "gate3a-mpv.new" / ".staged").read_text(encoding="utf-8"), bid)

    def test_fetch_uses_per_sha_part_and_cleans_legacy_parts(self):
        work = _tmpdir("selfupdate-t4-fetch"); self.addCleanup(shutil.rmtree, work, True)
        src = work / "src"; src.mkdir()
        zip_path = src / "app.zip"
        _make_update_zip(zip_path, BUILD_ID, 18)
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        gamedir = work / "gamedir"; su = gamedir / ".selfupdate"; su.mkdir(parents=True)
        (su / "app.zip.part").write_text("legacy junk", encoding="utf-8")
        (su / "app-000000000000.zip.part").write_text("old-sha junk", encoding="utf-8")
        (su / "full-000000000000.zip.part").write_text("old-full junk", encoding="utf-8")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(src))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        out = su / "app.zip"
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir),
               "TERN_SELFUPDATE_ALLOW_HTTP": "1"}
        url = "http://127.0.0.1:%d/app.zip" % server.server_address[1]
        proc = self._run(["fetch", url, str(zip_path.stat().st_size), sha, str(out)], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(out.is_file())
        self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), sha)
        self.assertFalse((su / ("app-%s.zip.part" % sha[:12])).exists())
        for n in ("app.zip.part", "app-000000000000.zip.part", "full-000000000000.zip.part"):
            self.assertFalse((su / n).exists(), "stale part %s was not cleaned after success" % n)


if __name__ == "__main__":
    unittest.main()
