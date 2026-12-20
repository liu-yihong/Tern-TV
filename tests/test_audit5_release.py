# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 F2 + L1 regression tests: full/lean release zips, launcher contract,
and the lean-zip hardware-decode UI (dimmed row, no-op toggle, About edition).

The release tests build both variants into tests/.tmp (never release/; the full-variant
tests skip when the git-ignored hardware bundle is not present in the checkout) and run
the real tools/build_release.py; verify failures are exercised on tampered
copies. The app tests drive the real src/tv.lua through the LuaJIT harness with
TERN_HWDEC_BUNDLE=0. The launcher bash probe is skipped where bash is unusable
(the Windows host denies bash); its static contract checks always run.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, ass_lines, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_audit3_ui import bm_records, bm_width  # noqa: E402
from test_extras import open_settings  # noqa: E402


def _load_build_release():
    spec = importlib.util.spec_from_file_location("tern_build_release_audit5", PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_build_release()
BUILD_ID = "tern-tv-26.12.20c"
BUNDLE_ARC = "ports/tern-tv/gate3a-mpv"
HAVE_BUNDLE = (BR.BUNDLE_SRC / "bin" / "mpv").is_file()
LEAN_DESC = "精简版不含硬件解码组件；需要时请安装完整版。"
LEAN_MSG = "精简版不支持硬件解码"
BUNDLE_ONLY = ("MPP-Apache-2.0.txt", "MPP-MIT.txt", "libdrm-MIT.txt", "libdisplay-info-MIT.txt")
KEPT_LICENSES = ("Apache-2.0.txt", "FusionPixel-OFL-1.1.txt", "OFL-1.1.txt",
                 "Unifont-OFL-1.1.txt", "pypinyin-MIT.txt", "GPL-2.0.txt")
UNSET = object()


def _tmpdir(prefix):
    root = HERE / ".tmp"
    root.mkdir(exist_ok=True)
    d = root / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _manifest(zip_path):
    with zipfile.ZipFile(zip_path) as zf:
        return json.loads(zf.read("manifest.json").decode("utf-8"))


def _names(zip_path):
    with zipfile.ZipFile(zip_path) as zf:
        return zf.namelist()


def _read_member(zip_path, name):
    with zipfile.ZipFile(zip_path) as zf:
        return zf.read(name)


def _zip_hashes(zip_path):
    return {n: hashlib.sha256(_read_member(zip_path, n)).hexdigest() for n in _names(zip_path)}


def _rewrite_zip(src, dst, *, variant=UNSET, build=UNSET, extra=None, remove=()):
    """Copy a built zip with a modified manifest (and optional extra entries).

    Keeps ZipInfo attributes (executable bits) of copied entries and rebuilds
    manifest.json + manifest.sha256 from the resulting payload, so verify sees
    only the intended variant problem.
    """
    with zipfile.ZipFile(src) as zin:
        infos = {i.filename: i for i in zin.infolist()}
        data = {n: zin.read(n) for n in infos}
    manifest = json.loads(data["manifest.json"].decode("utf-8"))
    if variant is not UNSET:
        if variant is None:
            manifest.pop("variant", None)
        else:
            manifest["variant"] = variant
    if build is not UNSET:
        manifest["build"] = build
    payload = {n: d for n, d in data.items() if n not in ("manifest.json", "manifest.sha256")}
    for n in remove:
        payload.pop(n, None)
        data.pop(n, None)
    if extra:
        payload.update(extra)
        data.update(extra)
    manifest["files"] = [
        {"path": n, "size": len(d), "sha256": hashlib.sha256(d).hexdigest()}
        for n, d in sorted(payload.items())
    ]
    data["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    data["manifest.sha256"] = "".join("%s  %s\n" % (f["sha256"], f["path"]) for f in manifest["files"]).encode("utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in sorted(data):
            zi = infos.get(n) or zipfile.ZipInfo(n)
            zout.writestr(zi, data[n])
    return Path(dst)


def _verify_quiet(path):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = BR.verify_release(path)
    return rc, out.getvalue()


# ============================================================ F2 release builds ==
class TestReleaseBuildVariants(unittest.TestCase):
    """Build both variants once into tests/.tmp, then verify/inspect them."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = _tmpdir("audit5-release")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        # Deterministic published-tag baseline: building the current flight again after
        # release tagging must not depend on this checkout's real git tags.
        cls._tagpatch = mock.patch.object(BR, "git_tags", return_value=["uiux36"])
        cls._tagpatch.start()
        cls.addClassCleanup(cls._tagpatch.stop)
        out = io.StringIO()
        # Pin the SOURCE.txt source fields to their defaults for this baseline build.
        with mock.patch.dict(os.environ, {"TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "", "TERN_CONTACT": ""}), \
                contextlib.redirect_stdout(out):
            rc = BR.build_release(BUILD_ID, cls.tmp, variant=("both" if HAVE_BUNDLE else "lean"))
        if rc != 0:
            raise AssertionError("build_release(both) returned %r: %s" % (rc, out.getvalue()))
        cls.build_stdout = out.getvalue()
        cls.have_bundle = HAVE_BUNDLE
        cls.full = cls.tmp / (BUILD_ID + "-full.zip") if HAVE_BUNDLE else None
        cls.lean = cls.tmp / (BUILD_ID + "-lean.zip")
        cls.tamper = cls.tmp / "tampered"
        cls.tamper.mkdir(exist_ok=True)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_both_variants_built_with_names_sidecars_and_manifest(self):
        for path, variant in ((self.full, "full"), (self.lean, "lean")):
            with self.subTest(variant=variant):
                self.assertTrue(path.is_file(), "missing %s" % path.name)
                sidecar = path.with_name(path.name + ".sha256")
                self.assertTrue(sidecar.is_file(), "missing sidecar for %s" % path.name)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(sidecar.read_text(encoding="utf-8"), "%s  %s\n" % (digest, path.name))
                m = _manifest(path)
                self.assertEqual(m["build"], BUILD_ID, "manifest build must be the requested id")
                self.assertEqual(m["variant"], variant)
                self.assertTrue(m.get("files"))
                self.assertTrue(all(f.get("path") and "sha256" in f for f in m["files"]))
        self.assertFalse((self.tmp / (BUILD_ID + ".zip")).exists(), "old single-zip name must not be produced")
        self.assertIn(BUILD_ID + "-full.zip", self.build_stdout)
        self.assertIn(BUILD_ID + "-lean.zip", self.build_stdout)

    def test_u4_docs_excluded_short_readme_and_install_cap(self):
        # AUDIT-7 U4: docs/ never ships; the short README ships; INSTALL is capped.
        for path in [self.lean] + ([self.full] if self.full else []):
            with self.subTest(zip=path.name):
                names = set(_names(path))
                self.assertFalse([n for n in names if n == "docs" or n.startswith("docs/")],
                                 "AUDIT-7 U4: docs/ must not be in a release zip")
                self.assertIn("README.md", names, "the short real README must ship")
                self.assertLessEqual(len(_read_member(path, "README.md")), BR.README_MAX_BYTES)
                self.assertIn("INSTALL.txt", names)
                self.assertLessEqual(len(_read_member(path, "INSTALL.txt").splitlines()),
                                     BR.INSTALL_MAX_LINES)
        self.assertLessEqual((PROJECT / "README.md").stat().st_size, BR.README_MAX_BYTES)
        self.assertLessEqual(len((PROJECT / "deploy" / "INSTALL.txt").read_bytes().splitlines()),
                             BR.INSTALL_MAX_LINES)
        self.assertIn("AUDIT-7 U4 payload rule", self.build_stdout)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_verify_accepts_both_variants(self):
        for path, variant in ((self.full, "full"), (self.lean, "lean")):
            with self.subTest(variant=variant):
                rc, out = _verify_quiet(path)
                self.assertEqual(rc, 0, out)
                self.assertIn("VERIFY OK", out)
                self.assertIn("(%s)" % variant, out)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_lean_has_no_bundle_and_no_bundle_only_licences(self):
        lean_names = set(_names(self.lean))
        full_names = set(_names(self.full))
        self.assertFalse([n for n in lean_names if n == BUNDLE_ARC or n.startswith(BUNDLE_ARC + "/")],
                         "lean zip must not contain any gate3a-mpv path")
        self.assertFalse([n for n in lean_names if "gate3a-mpv" in n])
        self.assertIn(BUNDLE_ARC + "/bin/mpv", full_names)
        self.assertTrue([n for n in full_names if n.startswith(BUNDLE_ARC + "/lib/")], "full zip lacks bundle libs")
        for name in BUNDLE_ONLY:
            self.assertNotIn("ports/tern-tv/licenses/" + name, lean_names,
                             "lean must leave out bundle-only licence text %s" % name)
            self.assertIn("ports/tern-tv/licenses/" + name, full_names,
                          "full should still ship bundle licence text %s" % name)
        for name in KEPT_LICENSES:
            self.assertIn("ports/tern-tv/licenses/" + name, lean_names,
                          "lean must keep licence text %s" % name)
            self.assertIn("ports/tern-tv/licenses/" + name, full_names)
        # AUDIT-5 L1 option A: no gptokeyb binary in either variant.
        for names in (lean_names, full_names):
            self.assertFalse([n for n in names if "gptokeyb" in n], "gptokeyb must not be shipped")
            self.assertNotIn("ports/tern-tv/bin/gptokeyb", names)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_gpl2_text_comes_from_assets_and_ships_in_both(self):
        asset = PROJECT / "assets" / "licenses" / "GPL-2.0.txt"
        self.assertTrue(asset.is_file(), "assets/licenses/GPL-2.0.txt is missing")
        expected = asset.read_bytes()
        for path in (self.full, self.lean):
            with self.subTest(zip=path.name):
                self.assertEqual(_read_member(path, "ports/tern-tv/licenses/GPL-2.0.txt"), expected)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_license_ships_in_both(self):
        src = PROJECT / "LICENSE"
        if not src.is_file():
            self.skipTest("repo LICENSE not added yet (licence task/lead)")
        expected = src.read_bytes()
        for path in (self.full, self.lean):
            with self.subTest(zip=path.name):
                self.assertIn("ports/tern-tv/LICENSE", _names(path))
                self.assertEqual(_read_member(path, "ports/tern-tv/LICENSE"), expected)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_source_txt_is_filled_per_variant_in_both(self):
        src = PROJECT / "assets" / "SOURCE.txt"
        if not src.is_file():
            src = PROJECT / "SOURCE.txt"
        if not src.is_file():
            self.skipTest("repo SOURCE.txt not added yet (licence task/lead)")
        self.assertRegex(src.read_text(encoding="utf-8"), r"\{BUILD_ID\}",
                         "the repo SOURCE.txt should still be the placeholder template")
        for path, variant in ((self.full, "full"), (self.lean, "lean")):
            with self.subTest(variant=variant):
                self.assertIn("ports/tern-tv/SOURCE.txt", _names(path))
                text = _read_member(path, "ports/tern-tv/SOURCE.txt").decode("utf-8")
                self.assertNotRegex(text, r"\{[^{}]*\}", "unfilled placeholder in %s SOURCE.txt" % variant)
                self.assertIn("Build: %s   Variant: %s" % (BUILD_ID, variant), text)
                self.assertEqual("mpv, FFmpeg, libplacebo, libdrm, libdisplay-info, LuaJIT and the Ubuntu runtime libraries in gate3a-mpv/lib (see THIRD_PARTY.md)" in text,
                                 variant == "full", "GPL_COMPONENTS must be variant-specific")
                self.assertIn(BR.SOURCE_DEFAULT_URL, text)
                self.assertIn(BR.SOURCE_DEFAULT_SHA256, text)
                self.assertIn(BR.SOURCE_DEFAULT_CONTACT, text)
        full_text = _read_member(self.full, "ports/tern-tv/SOURCE.txt").decode("utf-8")
        lean_text = _read_member(self.lean, "ports/tern-tv/SOURCE.txt").decode("utf-8")
        self.assertIn(BR.SOURCE_GPL_FULL, full_text)
        self.assertNotIn(BR.SOURCE_GPL_LEAN, full_text)
        self.assertIn(BR.SOURCE_GPL_LEAN, lean_text)
        self.assertNotIn(BR.SOURCE_GPL_FULL, lean_text)
        self.assertNotEqual(full_text, lean_text)

    def test_source_placeholder_substitution_env_override_and_failure(self):
        src = PROJECT / "assets" / "SOURCE.txt"
        if not src.is_file():
            self.skipTest("repo SOURCE.txt not added yet")
        template = src.read_text(encoding="utf-8")
        env = {"TERN_SOURCE_URL": "https://example.test/tern-source.tar",
               "TERN_SOURCE_SHA256": "0123456789abcdef",
               "TERN_CONTACT": "release@example.test"}
        for variant in ("full", "lean"):
            with self.subTest(variant=variant):
                out = BR.render_source_text(template, "tern-tv-beta-20261218-uiux16", variant, env=env)
                self.assertNotRegex(out, r"\{[^{}]*\}")
                self.assertIn("Build: tern-tv-beta-20261218-uiux16   Variant: %s" % variant, out)
                self.assertIn("https://example.test/tern-source.tar", out)
                self.assertIn("sha256: 0123456789abcdef", out)
                self.assertIn("release@example.test", out)
                self.assertNotIn(BR.SOURCE_DEFAULT_URL, out)
        # Empty env values fall back to the honest "not provided yet" defaults.
        out = BR.render_source_text(template, "bid", "lean", env={"TERN_SOURCE_URL": "", "TERN_CONTACT": "  "})
        self.assertIn(BR.SOURCE_DEFAULT_URL, out)
        self.assertIn(BR.SOURCE_DEFAULT_CONTACT, out)
        # Unknown / leftover placeholders fail the build.
        with self.assertRaises(SystemExit) as cm:
            BR.render_source_text("Build {BUILD_ID} {UNKNOWN}", "bid", "lean")
        self.assertIn("unfilled placeholders", str(cm.exception))
        self.assertIn("{UNKNOWN}", str(cm.exception))
        with self.assertRaises(SystemExit):
            BR.render_source_text(template, "bid", "both")

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_executable_bits_and_required_lists_are_variant_specific(self):
        for path, variant in ((self.full, "full"), (self.lean, "lean")):
            with zipfile.ZipFile(path) as zf:
                for arc in BR.EXEC_ARCS[variant]:
                    info = zf.getinfo(arc)
                    self.assertTrue((info.external_attr >> 16) & 0o111, "%s should be executable in %s" % (arc, variant))
                for arc in ("ports_scripts/tern-tv.sh", "ports/tern-tv/update_sources.sh"):
                    self.assertTrue((zf.getinfo(arc).external_attr >> 16) & 0o111)
        self.assertNotIn("ports/tern-tv/bin/gptokeyb", BR.EXEC_ARCS["full"] + BR.EXEC_ARCS["lean"])
        self.assertNotIn("ports/tern-tv/bin/gptokeyb", BR.REQUIRED_ARCS["full"] + BR.REQUIRED_ARCS["lean"])
        self.assertIn(BUNDLE_ARC + "/bin/mpv", BR.REQUIRED_ARCS["full"])
        self.assertNotIn(BUNDLE_ARC + "/bin/mpv", BR.REQUIRED_ARCS["lean"])
        self.assertIn(BUNDLE_ARC + "/bin/ffmpeg", BR.EXEC_ARCS["full"])
        self.assertNotIn(BUNDLE_ARC + "/bin/ffmpeg", BR.EXEC_ARCS["lean"])
        for variant in ("full", "lean"):
            for arc in ("ports/tern-tv/LICENSE", "ports/tern-tv/SOURCE.txt",
                        "ports/tern-tv/licenses/GPL-2.0.txt"):
                self.assertIn(arc, BR.REQUIRED_ARCS[variant], "%s must be required in %s" % (arc, variant))
        self.assertFalse(BR.is_executable("ports/tern-tv/bin/gptokeyb"))
        self.assertTrue(BR.is_executable("ports/tern-tv/gate3a-mpv/bin/mpv"))
        self.assertTrue(BR.is_executable("ports_scripts/tern-tv.sh"))

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_full_zip_bundle_sha256sums_still_match_shipped_files(self):
        with zipfile.ZipFile(self.full) as zf:
            names = zf.namelist()
            sums = zf.read(BUNDLE_ARC + "/SHA256SUMS").decode("utf-8")
            listed = {}
            for line in sums.splitlines():
                digest, ref = line.split(None, 1)
                ref = ref.strip()
                if ref.startswith("./"):
                    ref = ref[2:]
                listed[ref] = digest
            shipped = {n[len(BUNDLE_ARC) + 1:] for n in names if n.startswith(BUNDLE_ARC + "/") and not n.endswith("/SHA256SUMS")}
            self.assertEqual(set(listed), shipped)
            for ref, digest in listed.items():
                self.assertEqual(hashlib.sha256(zf.read(BUNDLE_ARC + "/" + ref)).hexdigest(), digest, ref)
            self.assertNotIn("samples/h264_1080p_5s.h264", shipped)
            self.assertNotIn("run_mpv_probe.sh", shipped)

    def test_lean_payload_and_build_do_not_need_the_bundle(self):
        asset = PROJECT / "assets" / "licenses" / "GPL-2.0.txt"
        if not asset.is_file():
            self.skipTest("assets/licenses/GPL-2.0.txt not present yet, so a bundle-less lean cannot ship GPL-2.0")
        missing = self.tmp / "no-such-gate3a-mpv"
        old = BR.BUNDLE_SRC
        BR.BUNDLE_SRC = missing
        try:
            arcs = [arc for _, arc in BR.payload("lean")]
            self.assertFalse([a for a in arcs if a.startswith(BUNDLE_ARC + "/")])
            self.assertIn("ports/tern-tv/licenses/GPL-2.0.txt", arcs)
            with self.assertRaises(SystemExit) as cm:
                BR.payload("full")
            self.assertIn("missing Gate3a bundle", str(cm.exception))
            out_dir = self.tmp / "lean-no-bundle"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = BR.build_release(BUILD_ID, out_dir, variant="lean")
            self.assertEqual(rc, 0, buf.getvalue())
            built = out_dir / (BUILD_ID + "-lean.zip")
            self.assertTrue(built.is_file())
            self.assertFalse([n for n in _names(built) if n.startswith(BUNDLE_ARC + "/")])
            self.assertEqual(_verify_quiet(built)[0], 0)
        finally:
            BR.BUNDLE_SRC = old

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_verify_rejects_lean_with_any_gate3a_mpv_path(self):
        # A full zip relabelled as lean: many gate3a paths (and bundle texts).
        a = _rewrite_zip(self.full, self.tamper / (BUILD_ID + "-lean.zip"), variant="lean")
        rc, out = _verify_quiet(a)
        self.assertNotEqual(rc, 0, "lean zip with gate3a-mpv paths must fail verify")
        self.assertIn("lean zip must not contain gate3a-mpv paths", out)
        self.assertIn("bundle-only licence text", out)
        # A single extra gate3a-mpv path in an otherwise valid lean zip.
        bdir = self.tamper / "single"
        bdir.mkdir(exist_ok=True)
        b = _rewrite_zip(self.lean, bdir / (BUILD_ID + "-lean.zip"),
                         extra={BUNDLE_ARC + "/extra.txt": b"x"})
        rc, out = _verify_quiet(b)
        self.assertNotEqual(rc, 0, "lean zip with one gate3a-mpv path must fail verify")
        self.assertIn("lean zip must not contain gate3a-mpv paths: " + BUNDLE_ARC + "/extra.txt", out)

    def test_verify_rejects_full_without_bundle(self):
        fdir = self.tamper / "nobundle"
        fdir.mkdir(exist_ok=True)
        p = _rewrite_zip(self.lean, fdir / (BUILD_ID + "-full.zip"), variant="full")
        rc, out = _verify_quiet(p)
        self.assertNotEqual(rc, 0, "full zip without the bundle must fail verify")
        self.assertIn("full zip is missing the gate3a-mpv hardware-decode bundle", out)
        self.assertIn("missing required payload file: " + BUNDLE_ARC + "/bin/mpv", out)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_verify_requires_license_and_source_in_both_variants(self):
        for variant, src in (("full", self.full), ("lean", self.lean)):
            with self.subTest(variant=variant):
                d = self.tamper / ("nolicence-" + variant)
                d.mkdir(exist_ok=True)
                p = _rewrite_zip(src, d / (BUILD_ID + "-" + variant + ".zip"),
                                 remove=("ports/tern-tv/LICENSE", "ports/tern-tv/SOURCE.txt"))
                rc, out = _verify_quiet(p)
                self.assertNotEqual(rc, 0, "%s zip without LICENSE/SOURCE.txt must fail verify" % variant)
                self.assertIn("missing required payload file: ports/tern-tv/LICENSE", out)
                self.assertIn("missing required payload file: ports/tern-tv/SOURCE.txt", out)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_verify_requires_manifest_variant(self):
        d = self.tamper / "novariant"
        d.mkdir(exist_ok=True)
        p = _rewrite_zip(self.full, d / (BUILD_ID + "-full.zip"), variant=None)
        rc, out = _verify_quiet(p)
        self.assertNotEqual(rc, 0, "manifest without variant must fail verify")
        self.assertIn("manifest missing valid variant", out)

    def test_verify_rejects_manifest_suffix_mismatch(self):
        d = self.tamper / "mismatch"
        d.mkdir(exist_ok=True)
        p = self.tamper / "copy-full.zip"
        shutil.copyfile(self.lean, p)
        # lean manifest (build id + lean) under the -full suffix
        rc, out = _verify_quiet(p)
        self.assertNotEqual(rc, 0)
        self.assertIn("lean", out)
        # right manifest under the wrong suffix
        q = d / (BUILD_ID + "-full.zip")
        shutil.copyfile(self.lean, q)
        rc, out = _verify_quiet(q)
        self.assertNotEqual(rc, 0)
        self.assertIn("does not match zip name suffix", out)

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_explicit_id_refuses_existing_zip_or_sidecar_without_writing(self):
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.tmp.glob("*.zip*") if "tampered" not in p.name}
        for variant in ("both", "full", "lean"):
            with self.subTest(variant=variant):
                with self.assertRaises(SystemExit) as cm:
                    BR.build_release(BUILD_ID, self.tmp, variant=variant)
                self.assertIn("refusing to overwrite existing release", str(cm.exception))
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.tmp.glob("*.zip*") if "tampered" not in p.name}
        self.assertEqual(hashes, after, "a refused build must not touch existing artifacts")

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_explicit_id_refuses_preexisting_sidecar_alone(self):
        d = _tmpdir("audit5-sidecar")
        self.addCleanup(shutil.rmtree, d, True)
        (d / (BUILD_ID + "-lean.zip.sha256")).write_text("deadbeef  x\n", encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            BR.build_release(BUILD_ID, d, variant="both")
        self.assertIn("refusing to overwrite existing release", str(cm.exception))
        self.assertEqual(sorted(p.name for p in d.iterdir()), [BUILD_ID + "-lean.zip.sha256"])

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_auto_id_bumps_when_any_variant_zip_or_sidecar_exists(self):
        d = _tmpdir("audit5-auto")
        self.addCleanup(shutil.rmtree, d, True)
        old = BR.make_build_id
        BR.make_build_id = lambda now=None: "tern-tv-beta-20261218-000000"
        try:
            (d / "tern-tv-beta-20261218-000000-lean.zip.sha256").write_text("x  y\n", encoding="utf-8")
            bid, dests = BR.next_destinations(d, None, ("full", "lean"))
            self.assertEqual(bid, "tern-tv-beta-20261218-000000-2")
            self.assertEqual([p.name for _, p in dests],
                             ["tern-tv-beta-20261218-000000-2-full.zip", "tern-tv-beta-20261218-000000-2-lean.zip"])
            # A full auto build creates both variants under the same build id.
            # The legacy auto-id path is still testable under an old 4-digit config.
            legacy_cfg = d / "legacy-config.lua"
            legacy_cfg.write_text('Config.APP_VERSION = "2027.01.07"\n'
                                  'Config.APP_BUILD = "uiux36"\n'
                                  'Config.APP_SEQ = 36\n', encoding="utf-8")
            buf = io.StringIO()
            with mock.patch.object(BR, "CONFIG_PATH", legacy_cfg), contextlib.redirect_stdout(buf):
                self.assertEqual(BR.build_release(None, d, variant="both"), 0)
            auto_full = d / "tern-tv-beta-20261218-000000-2-full.zip"
            auto_lean = d / "tern-tv-beta-20261218-000000-2-lean.zip"
            self.assertTrue(auto_full.is_file() and auto_lean.is_file())
            self.assertEqual(_manifest(auto_full)["build"], "tern-tv-beta-20261218-000000-2")
            self.assertEqual(_manifest(auto_lean)["build"], "tern-tv-beta-20261218-000000-2")
            self.assertEqual(_manifest(auto_full)["variant"], "full")
            self.assertEqual(_manifest(auto_lean)["variant"], "lean")
        finally:
            BR.make_build_id = old

    @unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
    def test_cli_single_variant_and_verify(self):
        d = _tmpdir("audit5-cli")
        self.addCleanup(shutil.rmtree, d, True)
        bid = BUILD_ID
        buf = io.StringIO()
        override = {"TERN_SOURCE_URL": "https://example.test/tern-source.tar",
                    "TERN_SOURCE_SHA256": "feedface", "TERN_CONTACT": "release@example.test"}
        with mock.patch.dict(os.environ, override), contextlib.redirect_stdout(buf):
            rc = BR.main(["--variant", "lean", "--build-id", bid, "--out-dir", str(d)])
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertEqual(sorted(p.name for p in d.iterdir()),
                         [bid + "-lean.zip", bid + "-lean.zip.sha256"])
        self.assertEqual(_manifest(d / (bid + "-lean.zip"))["variant"], "lean")
        source_txt = _read_member(d / (bid + "-lean.zip"), "ports/tern-tv/SOURCE.txt").decode("utf-8")
        self.assertIn("Build: %s   Variant: lean" % bid, source_txt)
        self.assertIn("https://example.test/tern-source.tar", source_txt)
        self.assertIn("sha256: feedface", source_txt)
        self.assertIn("release@example.test", source_txt)
        self.assertNotRegex(source_txt, r"\{[^{}]*\}")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = BR.main(["--verify", str(d / (bid + "-lean.zip"))])
        self.assertEqual(rc, 0, out.getvalue())
        self.assertIn("VERIFY OK", out.getvalue())

        # Default --variant is both; --dry-run shows both names and writes nothing.
        dd = _tmpdir("audit5-dry")
        self.addCleanup(shutil.rmtree, dd, True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = BR.main(["--dry-run", "--build-id", bid, "--out-dir", str(dd)])
        self.assertEqual(rc, 0, out.getvalue())
        text = out.getvalue()
        self.assertIn("DRY-RUN variant: full", text)
        self.assertIn("DRY-RUN variant: lean", text)
        self.assertIn(bid + "-full.zip", text)
        self.assertIn(bid + "-lean.zip", text)
        self.assertEqual(list(dd.iterdir()), [], "--dry-run must not write files")


# ============================================================== L1 launcher ====
def _find_bash():
    cands = []
    w = shutil.which("bash")
    if w:
        cands.append(w)
    cands += [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe",
              "/bin/bash", "/usr/local/bin/bash"]
    seen = set()
    for c in cands:
        if not c or c in seen or not Path(c).exists():
            continue
        seen.add(c)
        try:
            p = subprocess.run([c, "-c", "echo bash-ok"], capture_output=True, text=True, timeout=15)
        except Exception:
            continue
        if p.returncode == 0 and "bash-ok" in p.stdout:
            return c
    return None


BASH = _find_bash()


class TestLauncherContract(unittest.TestCase):
    """Static contract for the launcher: flag export + gptokeyb option A search."""

    @classmethod
    def setUpClass(cls):
        cls.sh = (PROJECT / "deploy" / "tern-tv.sh").read_text(encoding="utf-8")

    def test_exports_hwdec_bundle_flag_from_bundle_presence(self):
        self.assertIn('[ -x "$HW_BUNDLE/bin/mpv" ]', self.sh)
        self.assertRegex(self.sh, r'if \[ -x "\$HW_BUNDLE/bin/mpv" \]; then export TERN_HWDEC_BUNDLE=1; else export TERN_HWDEC_BUNDLE=0; fi')
        self.assertIn('if [ "$HW_REQUESTED" = 1 ] && [ "$TERN_HWDEC_BUNDLE" = 1 ]; then HW_AVAILABLE=1; fi', self.sh)
        # The existing requested-but-missing fallback warning and stock fallback stay.
        self.assertIn("WARN: hwdec requested but bundle missing; falling back to stock mpv", self.sh)
        self.assertIn("HW_OPT=\"--hwdec=no\"", self.sh)
        self.assertIn('echo "TERN_HWDEC_BUNDLE=$TERN_HWDEC_BUNDLE" >> "$LOGFILE"', self.sh)
        # The export happens before the app is started (and even with hwdec off).
        self.assertLess(self.sh.index("export TERN_HWDEC_BUNDLE=0"), self.sh.index('"$MPV_BIN" --no-config'))
        self.assertNotIn('if [ "$HW_REQUESTED" = 1 ] && [ -x "$HW_BUNDLE/bin/mpv" ]; then HW_AVAILABLE=1', self.sh)

    def test_gptokeyb_option_a_search_order_and_warning(self):
        self.assertNotIn('GPK_BIN="$GAMEDIR/bin/gptokeyb"', self.sh, "old bundled-first assignment must be gone")
        self.assertNotIn("TERN-private gptokeyb", self.sh)
        order = [
            '"/roms/ports/PortMaster/gptokeyb"',
            '"/storage/roms/ports/PortMaster/gptokeyb"',
            '"$GAMEDIR/bin/gptokeyb"',
            "WARN: using firmware gptokeyb (BACK may crash it)",
            "gptokeyb_bin=$GPK_BIN",
        ]
        positions = [self.sh.index(s) for s in order]
        self.assertEqual(positions, sorted(positions), "gptokeyb search order/warn/log order changed")
        self.assertIn("for c in ", self.sh)
        self.assertIn('if [ -z "$GPK_BIN" ] && [ -x /usr/bin/gptokeyb ]; then', self.sh)
        # Supervisor, backoff, HOTKEY and cleanup logic are still present.
        for needle in ('export HOTKEY="guide"', "GPK_BACKOFF_MAX_MS=30000", "GPK_STABLE_SECS=10",
                       "gptokeyb exited rc=$rc after ${GPK_RAN}s; restarting in ${GPK_DELAY}s",
                       "GPK_SUP_PID=$!", "trap cleanup EXIT"):
            self.assertIn(needle, self.sh)

    def test_install_documents_variants_and_switching(self):
        txt = (PROJECT / "deploy" / "INSTALL.txt").read_text(encoding="utf-8")
        self.assertIn("换成精简版：删除 ports/tern-tv/gate3a-mpv/ 文件夹。", txt)
        self.assertIn("-full.zip", txt)
        self.assertIn("-lean.zip", txt)
        self.assertIn("--variant", txt)
        self.assertNotIn("modified gptokeyb", txt)


HW_RE = re.compile(r'^HW_BUNDLE="\$GAMEDIR/gate3a-mpv"\n.*?^USE_HW=\$HW_AVAILABLE\n', re.M | re.S)
GPK_RE = re.compile(r'^GPK_BIN=""\n.*?^echo [^\n]*gptokeyb_bin=\$GPK_BIN[^\n]*\n', re.M | re.S)


def _launcher_probe_script():
    sh = (PROJECT / "deploy" / "tern-tv.sh").read_text(encoding="utf-8")
    hw = HW_RE.search(sh)
    gpk = GPK_RE.search(sh)
    if not hw or not gpk:
        raise AssertionError("could not extract the launcher HW_BUNDLE/GPK_BIN blocks from deploy/tern-tv.sh")
    gpktxt = gpk.group(0)
    # Map the device-only absolute paths onto the temp probe root.
    gpktxt = gpktxt.replace('"/roms/ports/PortMaster/gptokeyb"', '"$WORK/roms/gptokeyb"')
    gpktxt = gpktxt.replace('"/storage/roms/ports/PortMaster/gptokeyb"', '"$WORK/storage/gptokeyb"')
    gpktxt = gpktxt.replace("/usr/bin/gptokeyb", "$WORK/fw/gptokeyb")
    return hw.group(0), gpktxt


@unittest.skipUnless(BASH, "bash is not usable here (Windows bash denied); static launcher contract still runs")
class TestLauncherBashProbe(unittest.TestCase):
    """Run the real launcher HW_BUNDLE/GPK_BIN blocks in bash with temp paths."""

    @classmethod
    def setUpClass(cls):
        cls.hw_block, cls.gpk_block = _launcher_probe_script()
        cls.script_body = "\n".join([
            "set -u",
            "WORK=__WORK__",
            'GAMEDIR="$WORK/gamedir"',
            'mkdir -p "$GAMEDIR"',
            'LOGFILE="$WORK/launcher.log"',
            ': > "$LOGFILE"',
            cls.hw_block.rstrip("\n"),
            cls.gpk_block.rstrip("\n"),
            'printf "PROBE_ENV=%s\\n" "$(printenv TERN_HWDEC_BUNDLE || true)"',
            'printf "PROBE_BUNDLE=%s\\n" "${TERN_HWDEC_BUNDLE:-}"',
            'printf "PROBE_REQUESTED=%s\\n" "${HW_REQUESTED:-}"',
            'printf "PROBE_AVAILABLE=%s\\n" "${HW_AVAILABLE:-}"',
            'printf "PROBE_USE_HW=%s\\n" "${USE_HW:-}"',
            'printf "PROBE_GPK=%s\\n" "${GPK_BIN:-}"',
            "",
        ])

    def _probe(self, *, bundle=False, settings=None, executables=(), env_extra=None):
        work = _tmpdir("audit5-bash")
        self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"
        gamedir.mkdir(parents=True, exist_ok=True)
        if bundle:
            mpv = gamedir / "gate3a-mpv" / "bin" / "mpv"
            mpv.parent.mkdir(parents=True, exist_ok=True)
            mpv.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            mpv.chmod(0o755)
        if settings is not None:
            (gamedir / "settings.txt").write_text(settings, encoding="utf-8")
        for rel in executables:
            p = work / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            p.chmod(0o755)
        script = self.script_body.replace("__WORK__", "'%s'" % work.as_posix())
        env = os.environ.copy()
        env.pop("TERN_HWDEC", None)
        env.pop("TERN_HWDEC_BUNDLE", None)
        if env_extra:
            env.update(env_extra)
        proc = subprocess.run([BASH, "-c", script], capture_output=True, text=True, timeout=30, env=env)
        self.assertEqual(proc.returncode, 0, "bash probe failed rc=%s\nstdout=%s\nstderr=%s" % (
            proc.returncode, proc.stdout, proc.stderr))
        out = {}
        for line in proc.stdout.splitlines():
            if line.startswith("PROBE_") and "=" in line:
                k, v = line.split("=", 1)
                out[k] = v
        out["log"] = (work / "launcher.log").read_text(encoding="utf-8", errors="replace") if (work / "launcher.log").exists() else ""
        out["work"] = work
        return out

    def test_flag_is_always_exported_even_when_hwdec_not_requested(self):
        # bundle present, nothing requested: flag 1 but stock mpv still used
        r = self._probe(bundle=True)
        self.assertEqual(r["PROBE_ENV"], "1")
        self.assertEqual(r["PROBE_REQUESTED"], "0")
        self.assertEqual(r["PROBE_AVAILABLE"], "0")
        self.assertEqual(r["PROBE_USE_HW"], "0")
        # bundle absent, nothing requested: flag 0
        r = self._probe(bundle=False)
        self.assertEqual(r["PROBE_ENV"], "0")
        self.assertEqual(r["PROBE_REQUESTED"], "0")
        self.assertEqual(r["PROBE_AVAILABLE"], "0")
        self.assertEqual(r["PROBE_USE_HW"], "0")

    def test_requested_hwdec_uses_bundle_only_when_present(self):
        r = self._probe(bundle=True, settings="hwdec=1\n")
        self.assertEqual(r["PROBE_ENV"], "1")
        self.assertEqual(r["PROBE_REQUESTED"], "1")
        self.assertEqual(r["PROBE_AVAILABLE"], "1")
        self.assertEqual(r["PROBE_USE_HW"], "1")
        r = self._probe(bundle=False, settings="hwdec=1\n")
        self.assertEqual(r["PROBE_ENV"], "0")
        self.assertEqual(r["PROBE_REQUESTED"], "1")
        self.assertEqual(r["PROBE_AVAILABLE"], "0")
        self.assertEqual(r["PROBE_USE_HW"], "0")
        r = self._probe(bundle=True, settings="hwdec=1\n", env_extra={"TERN_HWDEC": "0"})
        self.assertEqual(r["PROBE_ENV"], "1")
        self.assertEqual(r["PROBE_REQUESTED"], "0")
        self.assertEqual(r["PROBE_USE_HW"], "0")

    def test_gptokeyb_search_order_portmaster_storage_gamedir_firmware(self):
        def gp(r):
            return (r["PROBE_GPK"] or "").replace("\\", "/")
        allc = ("roms/gptokeyb", "storage/gptokeyb", "gamedir/bin/gptokeyb", "fw/gptokeyb")
        r = self._probe(executables=allc)
        self.assertEqual(gp(r), r["work"].as_posix() + "/roms/gptokeyb")
        self.assertIn("gptokeyb_bin=" + gp(r), r["log"])
        self.assertNotIn("WARN: using firmware gptokeyb", r["log"])
        r = self._probe(executables=allc[1:])
        self.assertEqual(gp(r), r["work"].as_posix() + "/storage/gptokeyb")
        r = self._probe(executables=allc[2:])
        self.assertEqual(gp(r), r["work"].as_posix() + "/gamedir/bin/gptokeyb")
        r = self._probe(executables=allc[3:])
        self.assertEqual(gp(r), r["work"].as_posix() + "/fw/gptokeyb")
        self.assertIn("WARN: using firmware gptokeyb (BACK may crash it)", r["log"])
        self.assertIn("gptokeyb_bin=" + gp(r), r["log"])
        r = self._probe(executables=())
        self.assertEqual(r["PROBE_GPK"], "")
        self.assertNotIn("WARN: using firmware gptokeyb", r["log"])
        self.assertIn("gptokeyb_bin=\n", r["log"].replace("\r\n", "\n"))


# ======================================================== F2 lean app behaviour ==
class TestLeanAppEdition(AuditTestCase):
    """TERN_HWDEC_BUNDLE=0: dimmed 硬件解码 row, no-op L/R, 精简版 in About."""

    def _hw_row(self, h):
        rows = lua_to_py(test_api(h).SettingsKit.rows("play"))  # AUDIT-5 S3: src/testapi.lua
        return {str(r["id"]): r for r in rows}

    def test_lean_settings_row_value_description_dim(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "timeout": 10, "hwdec": "1"},
                      env={"TERN_HWDEC_BUNDLE": "0"})
        rows = self._hw_row(h)
        row = rows["hwdec"]
        self.assertEqual(str(row["label"]), "硬件解码（实验）")
        self.assertEqual(str(row["value"]), "不可用")
        self.assertEqual(str(row["desc"]), LEAN_DESC)
        self.assertTrue(row.get("dim"), "lean hardware row must be marked dim")
        self.assertNotIn("note", row, "lean row carries its reason in the description, not a note")
        # Row order/indices stay stable vs AUDIT-4 UX-R.
        self.assertEqual(list(rows), ["auto_failover", "timeout", "aspect", "bitrate", "decode",
                                      "hwdec", "sleep_timer", "volume_level", "listen_only", "sleep_end"])
        self.assertLessEqual(bm_width(h, "amber", LEAN_DESC), 480, "lean description must fit one retro line")
        self.assertLessEqual(len(LEAN_DESC), 30)
        h.cleanup()

    def test_modern_lean_row_is_dimmed_unfocused_and_noop(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "timeout": 10, "hwdec": "1"},
                      env={"TERN_HWDEC_BUNDLE": "0"})
        open_settings(h, "play")
        # Row 6 unfocused while row 1 is selected: dim label and value, 不可用.
        lab = next((l for l in ass_lines(h.screen) if l["text"] == "硬件解码（实验）"), None)
        val = next((l for l in ass_lines(h.screen) if l["text"] == "不可用"), None)
        self.assertIsNotNone(lab, "unfocused hardware label missing")
        self.assertIsNotNone(val, "unfocused hardware value 不可用 missing")
        self.assertIn("c&HC2B8AA&", lab["raw"], "unfocused lean label should be dim like 睡眠结束后")
        self.assertIn("c&HC2B8AA&", val["raw"], "unfocused lean value should be dim")
        # Focus it: row is still selectable; value shows arrows, description is the reason.
        h.press("DOWN", 5)
        text = plain(h.screen)
        self.assertIn("← 不可用 →", text)
        self.assertIn(LEAN_DESC, text)
        self.assertIn("c&H1F1810&", next(l for l in ass_lines(h.screen) if l["text"] == "硬件解码（实验）")["raw"])
        before = h.read_home("settings.txt")
        before_logs = h.logs
        h.press("RIGHT")
        self.assertIn(LEAN_MSG, plain(h.screen), "→ must show 精简版不支持硬件解码")
        self.assertIn("← 不可用 →", plain(h.screen))
        self.assertEqual(h.read_home("settings.txt"), before, "→ must not change saved settings.hwdec")
        self.assertIn("hwdec=1", before)
        self.assertEqual(h.logs, before_logs, "no-op must not log a setting change")
        h.press("LEFT")
        self.assertIn(LEAN_MSG, plain(h.screen), "← must show 精简版不支持硬件解码")
        self.assertEqual(h.read_home("settings.txt"), before)
        h.press("A")
        self.assertIn(LEAN_MSG, plain(h.screen), "A on the lean row must also explain the no-op")
        self.assertEqual(h.read_home("settings.txt"), before)
        h.cleanup()

    def test_modern_lean_noop_does_not_enable_a_saved_off_setting(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "timeout": 10, "hwdec": "0"},
                      env={"TERN_HWDEC_BUNDLE": "0"})
        open_settings(h, "play")
        h.press("DOWN", 5)  # focus hwdec
        self.assertIn("← 不可用 →", plain(h.screen), "value must be 不可用, not 关")
        before = h.read_home("settings.txt")
        h.press("RIGHT")
        self.assertIn(LEAN_MSG, plain(h.screen))
        self.assertEqual(h.read_home("settings.txt"), before, "→ must not set hwdec=1")
        self.assertIn("hwdec=0", before)
        h.press("RIGHT")
        self.assertEqual(h.read_home("settings.txt"), before)
        h.cleanup()

    def test_retro_lean_row_is_dimmed_unfocused_and_noop(self):
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST,
                              settings={"theme": theme, "splash": "0", "timeout": 10, "hwdec": "1"},
                              env={"TERN_HWDEC_BUNDLE": "0"}, preload_script=BITMAP_RECORDER)
                open_settings(h, "play")
                reset_bitmap_texts(h)
                h.press("DOWN")  # row 2 focused -> row 6 (hwdec) is unfocused
                recs = bm_records(h)
                labs = [r for r in recs if r["s"] == "硬件解码（实验）"]
                vals = [r for r in recs if r["s"] == "不可用"]
                self.assertTrue(labs and vals, "retro lean row missing: %r" % recs[-20:])
                self.assertEqual(labs[-1]["key"], "dim", "unfocused lean label must be dim in bitmap")
                self.assertEqual(vals[-1]["key"], "dim", "unfocused 不可用 value must be dim in bitmap")
                self.assertEqual(labs[-1]["y"], 191, "row index/position must stay stable")
                reset_bitmap_texts(h)
                h.press("DOWN", 4)  # focus row 6
                recs = bm_records(h)
                labs = [r for r in recs if r["s"] == "硬件解码（实验）"]
                self.assertEqual(labs[-1]["key"], "focusFg", "focused lean label should be focusFg")
                self.assertTrue(any(r["s"] == "← 不可用 →" and r["key"] == "focusFg" for r in recs),
                                "focused value should be ← 不可用 →: %r" % recs[-15:])
                self.assertTrue(any(r["s"] == LEAN_DESC for r in recs), "lean description missing in retro")
                before = h.read_home("settings.txt")
                reset_bitmap_texts(h)
                h.press("RIGHT")
                recs = bm_records(h)
                msg = [r for r in recs if r["s"] == LEAN_MSG]
                self.assertTrue(msg, "retro → must show 精简版不支持硬件解码: %r" % recs[-15:])
                self.assertEqual(msg[-1]["key"], "accent", "settings message uses the accent key")
                self.assertEqual(h.read_home("settings.txt"), before, "retro → must not save")
                reset_bitmap_texts(h)
                h.press("LEFT")
                recs = bm_records(h)
                self.assertTrue(any(r["s"] == LEAN_MSG for r in recs), "retro ← must show the message")
                self.assertEqual(h.read_home("settings.txt"), before)
                h.cleanup()

    def test_default_and_flag_one_keep_hardware_toggle_working(self):
        for label, env in (("unset", None), ("flag=1", {"TERN_HWDEC_BUNDLE": "1"})):
            with self.subTest(env=label):
                kwargs = {} if env is None else {"env": env}
                h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "timeout": 10, "hwdec": "0"}, **kwargs)
                open_settings(h, "play")
                h.press("DOWN", 5)
                self.assertIn("← 关 →", plain(h.screen))
                self.assertIn("重启后生效；当前解码：软件解码。", plain(h.screen))
                h.press("RIGHT")
                self.assertIn("硬件解码: 开（重新打开 Tern TV 后生效）", plain(h.screen))
                self.assertIn("hwdec=1", h.read_home("settings.txt") or "")
                h.press("LEFT")
                self.assertIn("硬件解码: 关（重新打开 Tern TV 后生效）", plain(h.screen))
                self.assertIn("hwdec=0", h.read_home("settings.txt") or "")
                h.cleanup()

    def test_about_shows_edition_next_to_build_modern(self):
        cases = [("full (unset)", None, "完整版"), ("full (flag=1)", {"TERN_HWDEC_BUNDLE": "1"}, "完整版"),
                 ("lean", {"TERN_HWDEC_BUNDLE": "0"}, "精简版")]
        for label, env, want in cases:
            with self.subTest(case=label):
                kwargs = {} if env is None else {"env": env}
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST, **kwargs)
                h.press("START")
                h.press("DOWN", 4)
                h.press("A")
                text = plain(h.screen)
                self.assertRegex(text, r"Tern TV 26\.12\.20c(?:\+dev)?(?: \([^)]+\))? · " + want)
                other = "精简版" if want == "完整版" else "完整版"
                self.assertNotIn(other, text, "About must show exactly one edition label")
                h.cleanup()

    def test_about_shows_edition_next_to_build_retro(self):
        cases = [("amber", None, "完整版"), ("amber", {"TERN_HWDEC_BUNDLE": "0"}, "精简版"),
                 ("mono", {"TERN_HWDEC_BUNDLE": "0"}, "精简版"), ("mono", None, "完整版")]
        for theme, env, want in cases:
            with self.subTest(theme=theme, env=env):
                kwargs = {"env": env} if env else {}
                h = self.boot(DEFAULT_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10},
                              preload_script=BITMAP_RECORDER, **kwargs)
                reset_bitmap_texts(h)
                h.press("START")
                h.press("DOWN", 4)
                h.press("A")
                text = "\n".join(bitmap_texts(h))
                self.assertRegex(text, r"Tern TV 26\.12\.20c(?:\+dev)?(?: \([^)]+\))? · " + want)
                other = "精简版" if want == "完整版" else "完整版"
                self.assertNotIn(other, text, "retro About must show exactly one edition label")
                h.cleanup()


if __name__ == "__main__":
    unittest.main()
