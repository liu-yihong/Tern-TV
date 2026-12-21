# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-7 U4 packaging: no docs/ in payload, short README only, INSTALL cap.

The rule is exercised with synthetic fixtures (README/docs/INSTALL) so it can
be tested while docs-release rewrites the real tree.  Run against the real
README/INSTALL too once they are short (test_real_tree_* below).
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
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
TMP = HERE / ".tmp"


def _load_build_release():
    spec = importlib.util.spec_from_file_location("tern_build_release_audit7", PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_build_release()
BUILD_ID = "tern-tv-26.12.21c"


def _tmpdir(prefix):
    TMP.mkdir(exist_ok=True)
    d = TMP / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _install_text(n):
    return "\n".join("step %d" % i for i in range(1, n + 1)) + ("\n" if n else "")


def _make_fixture(readme_bytes=400, install_lines=5, docs=("audit.md", "release-log.md")):
    """Minimal synthetic repo tree: real src/deploy/assets plus U4 test files."""
    root = _tmpdir("u4-fixture")
    for rel in ("fonts.conf", "THIRD_PARTY.md", "LICENSE"):
        src = PROJECT / rel
        if src.is_file():
            shutil.copy2(src, root / rel)
    (root / "assets").mkdir()
    (root / "assets" / "fonts").mkdir()
    src = PROJECT / "assets" / "SOURCE.txt"
    if src.is_file():
        shutil.copy2(src, root / "assets" / "SOURCE.txt")
    lic = PROJECT / "assets" / "licenses"
    if lic.is_dir():
        shutil.copytree(lic, root / "assets" / "licenses")
    shutil.copytree(PROJECT / "src", root / "src")
    shutil.copytree(PROJECT / "deploy", root / "deploy")
    head = b"# Tern TV\n\nA short front page.\n"
    if readme_bytes <= len(head):
        body = head[:readme_bytes]
    else:
        body = head + b"x" * (readme_bytes - len(head))
    (root / "README.md").write_bytes(body)
    (root / "deploy" / "INSTALL.txt").write_bytes(_install_text(install_lines).encode("utf-8"))
    d = root / "docs"
    d.mkdir()
    for name in docs:
        (d / name).write_text("# internal document\n", encoding="utf-8")
    return root


def _patched(root):
    return (mock.patch.object(BR, "ROOT", root), mock.patch.object(BR, "CONFIG_PATH", root / "src" / "config.lua"))


def _build_lean(root, out_dir, build_id):
    env = {"TERN_COMMIT": "u4test", "TERN_SOURCE_URL": "", "TERN_SOURCE_SHA256": "", "TERN_CONTACT": ""}
    buf = io.StringIO()
    p1 = mock.patch.object(BR, "ROOT", root)
    p2 = mock.patch.object(BR, "CONFIG_PATH", root / "src" / "config.lua")
    with mock.patch.dict(os.environ, env), p1, p2, \
            mock.patch.object(BR, "git_tags", return_value=["uiux36"]), \
            contextlib.redirect_stdout(buf):
        rc = BR.build_release(build_id, out_dir, variant="lean")
    return rc, buf.getvalue()


def _names(zip_path):
    with zipfile.ZipFile(zip_path) as zf:
        return zf.namelist()


def _read(zip_path, name):
    with zipfile.ZipFile(zip_path) as zf:
        return zf.read(name)


def _verify_quiet(path):
    out = io.StringIO()
    with mock.patch.object(BR, "git_tags", return_value=["uiux36"]), contextlib.redirect_stdout(out):
        rc = BR.verify_release(path)
    return rc, out.getvalue()


def _rewrite_zip(src, dst, *, extra=None, remove=()):
    """Copy a zip, optionally swapping payload entries, rebuilding both manifests."""
    with zipfile.ZipFile(src) as zin:
        infos = {i.filename: i for i in zin.infolist()}
        data = {n: zin.read(n) for n in infos}
    manifest = json.loads(data["manifest.json"].decode("utf-8"))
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


class TestAudit7U4Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = _tmpdir("audit7-u4")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        cls.root = _make_fixture(readme_bytes=400, install_lines=5)
        cls.addClassCleanup(shutil.rmtree, cls.root, True)
        cls.out_dir = cls.tmp / "out"
        cls.out_dir.mkdir()
        rc, out = _build_lean(cls.root, cls.out_dir, BUILD_ID)
        if rc != 0:
            raise AssertionError("fixture lean build failed: %s" % out)
        cls.build_stdout = out
        cls.zip = cls.out_dir / (BUILD_ID + "-lean.zip")
        cls.tamper = cls.tmp / "tamper"
        cls.tamper.mkdir()

    def test_short_readme_ships_docs_are_gone_and_verify_passes(self):
        names = _names(self.zip)
        self.assertIn(BR.README_ARC, names, "a 400-byte README is the short one and must ship")
        self.assertEqual(_read(self.zip, BR.README_ARC), (self.root / "README.md").read_bytes())
        self.assertIn(BR.INSTALL_ARC, names)
        self.assertEqual(_read(self.zip, BR.INSTALL_ARC), (self.root / "deploy" / "INSTALL.txt").read_bytes())
        self.assertFalse([n for n in names if n == "docs" or n.startswith("docs/")],
                         "docs/ is internal and must never ship")
        rc, out = _verify_quiet(self.zip)
        self.assertEqual(rc, 0, out)
        self.assertIn("VERIFY OK", out)
        self.assertIn("AUDIT-7 U4 payload rule", self.build_stdout)
        self.assertIn("docs/ excluded", self.build_stdout)
        self.assertIn("README.md", self.build_stdout)
        self.assertIn("INSTALL.txt max 60 lines", self.build_stdout)

    def test_payload_rejects_docs_and_obeys_short_readme_limit(self):
        with mock.patch.object(BR, "ROOT", self.root):
            arcs = [arc for _, arc in BR.payload("lean")]
        self.assertIn(BR.README_ARC, arcs)
        self.assertIn(BR.INSTALL_ARC, arcs)
        self.assertFalse([a for a in arcs if a == "docs" or a.startswith("docs/")])
        self.assertEqual(BR.README_MAX_BYTES, 16384)
        self.assertEqual(BR.INSTALL_MAX_LINES, 60)
        # Oversized README: omitted from the payload, not added under another path.
        bigroot = _tmpdir("u4-big-readme")
        self.addCleanup(shutil.rmtree, bigroot, True)
        shutil.copytree(self.root, bigroot, dirs_exist_ok=True)
        (bigroot / "README.md").write_bytes(b"x" * (BR.README_MAX_BYTES + 1))
        with mock.patch.object(BR, "ROOT", bigroot):
            arcs2 = [arc for _, arc in BR.payload("lean")]
            ship, why = BR.readme_ship_decision()
        self.assertNotIn(BR.README_ARC, arcs2)
        self.assertFalse(ship)
        self.assertIn("omitted", why)
        self.assertIn(BR.INSTALL_ARC, arcs2)
        self.assertFalse([a for a in arcs2 if a.startswith("docs/")])

    def test_oversized_readme_is_not_shipped_and_build_still_verifies(self):
        bigroot = _tmpdir("u4-big-readme-build")
        self.addCleanup(shutil.rmtree, bigroot, True)
        shutil.copytree(self.root, bigroot, dirs_exist_ok=True)
        (bigroot / "README.md").write_bytes(b"# release log\n" + b"z" * (BR.README_MAX_BYTES + 100))
        out_dir = self.tmp / "out-big"
        out_dir.mkdir()
        bid = BUILD_ID  # different out_dir, same flight build id
        rc, out = _build_lean(bigroot, out_dir, bid)
        self.assertEqual(rc, 0, out)
        self.assertIn("omitted", out)
        zpath = out_dir / (bid + "-lean.zip")
        names = _names(zpath)
        self.assertNotIn(BR.README_ARC, names, "an oversized README must not be in the zip")
        self.assertFalse([n for n in names if n.startswith("docs/")])
        self.assertIn(BR.INSTALL_ARC, names)
        rc, vout = _verify_quiet(zpath)
        self.assertEqual(rc, 0, "omitting an oversized README is the designed, valid state: " + vout)

    def test_verify_rejects_any_docs_entry(self):
        bad = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"),
                           extra={"docs/leak.md": b"internal\n", "docs/sub/audit.txt": b"x\n"})
        rc, out = _verify_quiet(bad)
        self.assertNotEqual(rc, 0, "docs/ entry must fail verify")
        self.assertIn("AUDIT-7 U4: docs/ must not be shipped", out)
        self.assertIn("docs/leak.md", out)

    def test_verify_readme_size_boundary(self):
        ok = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"),
                          extra={BR.README_ARC: b"x" * BR.README_MAX_BYTES})
        rc, out = _verify_quiet(ok)
        self.assertEqual(rc, 0, "README at README_MAX_BYTES is allowed: " + out)
        bad = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"),
                           extra={BR.README_ARC: b"x" * (BR.README_MAX_BYTES + 1)})
        rc, out = _verify_quiet(bad)
        self.assertNotEqual(rc, 0)
        self.assertIn("AUDIT-7 U4: README.md is too large to ship", out)
        self.assertIn(str(BR.README_MAX_BYTES + 1), out)

    def test_verify_install_line_boundary(self):
        at_cap = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"),
                              extra={BR.INSTALL_ARC: _install_text(BR.INSTALL_MAX_LINES).encode("utf-8")})
        rc, out = _verify_quiet(at_cap)
        self.assertEqual(rc, 0, "INSTALL at 60 lines is allowed: " + out)
        over = BR.INSTALL_MAX_LINES + 1
        too_long = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"),
                                extra={BR.INSTALL_ARC: _install_text(over).encode("utf-8")})
        rc, out = _verify_quiet(too_long)
        self.assertNotEqual(rc, 0, "INSTALL over 60 lines must fail verify")
        self.assertIn("AUDIT-7 U4: INSTALL.txt is too long: %d lines > %d" % (over, BR.INSTALL_MAX_LINES), out)

    def test_verify_accepts_a_zip_without_readme(self):
        no_readme = _rewrite_zip(self.zip, self.tamper / (BUILD_ID + "-lean.zip"), remove=(BR.README_ARC,))
        rc, out = _verify_quiet(no_readme)
        self.assertEqual(rc, 0, "README is optional (oversized files are omitted): " + out)

    def test_help_mentions_u4_rule(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
            BR.parse_args(["--help"])
        text = buf.getvalue()
        self.assertIn("AUDIT-7 U4 payload rule", text)
        self.assertIn("docs/", text)
        self.assertIn("README.md", text)
        self.assertIn("INSTALL.txt", text)
        self.assertIn(str(BR.README_MAX_BYTES), text)
        self.assertIn(str(BR.INSTALL_MAX_LINES), text)


class TestAudit7U4RealTree(unittest.TestCase):
    def test_real_readme_install_and_payload_obey_u4_rule(self):
        readme = PROJECT / "README.md"
        install = PROJECT / "deploy" / "INSTALL.txt"
        readme_size = readme.stat().st_size
        install_lines = len(install.read_bytes().splitlines())
        # docs-release's short README/INSTALL rewrite has landed (task-102).
        self.assertLessEqual(readme_size, BR.README_MAX_BYTES)
        self.assertLessEqual(install_lines, BR.INSTALL_MAX_LINES)
        arcs = [arc for _, arc in BR.payload("lean")]
        self.assertIn(BR.README_ARC, arcs, "the short real README must ship")
        self.assertIn(BR.INSTALL_ARC, arcs)
        self.assertFalse([a for a in arcs if a == "docs" or a.startswith("docs/")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
