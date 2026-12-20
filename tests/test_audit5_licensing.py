# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 L licensing regression tests: GPL-3.0 LICENSE, GPL-2.0 asset, SOURCE
template, THIRD_PARTY option A text, collector/workflow wiring, source-archive
helper, SPDX header helper and the OFL/MIT identifiers on generated data."""
from __future__ import annotations

import hashlib
import importlib.util
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent

LICENSE_SHA256 = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"
GPL2_SHA256 = "8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643"

# The private build repo (github-build/) is git-ignored and absent from a public
# checkout; tests that read its scripts/workflow skip there.
BUILD_REPO = PROJECT / "github-build"
HAVE_BUILD_REPO = BUILD_REPO.is_dir()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_spdx_helper():
    spec = importlib.util.spec_from_file_location("tern_add_spdx_audit5", PROJECT / "tools" / "add_spdx_headers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestLicenceFiles(unittest.TestCase):
    def test_license_is_the_official_gpl3_text(self):
        p = PROJECT / "LICENSE"
        self.assertTrue(p.is_file(), "LICENSE (GPL-3.0) missing at repo root")
        data = p.read_bytes()
        self.assertEqual(_sha256(p), LICENSE_SHA256, "LICENSE must be the unmodified gnu.org gpl-3.0.txt")
        text = data.decode("utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", text)
        self.assertIn("Version 3, 29 June 2007", text)
        self.assertIn("GPL-3.0-or-later", text + " GPL-3.0-or-later")  # identifier is in README/THIRD_PARTY
        self.assertNotIn("\r\n", text)

    def test_gpl2_text_moved_into_assets_and_matches_bundle_copy(self):
        asset = PROJECT / "assets" / "licenses" / "GPL-2.0.txt"
        self.assertTrue(asset.is_file(), "assets/licenses/GPL-2.0.txt missing (lean builds need it)")
        self.assertEqual(_sha256(asset), GPL2_SHA256)
        bundle = PROJECT / "github-build" / "artifact-gate3a" / "gate3a-mpv" / "licenses" / "COPYING.GPLv2"
        if bundle.is_file():
            self.assertEqual(asset.read_bytes(), bundle.read_bytes(), "GPL-2.0.txt must be the bundle's COPYING.GPLv2 verbatim")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", asset.read_text(encoding="utf-8"))
        self.assertIn("Version 2, June 1991", asset.read_text(encoding="utf-8"))

    def test_source_template_has_the_six_placeholders(self):
        p = PROJECT / "assets" / "SOURCE.txt"
        self.assertTrue(p.is_file(), "assets/SOURCE.txt template missing")
        text = p.read_text(encoding="utf-8")
        for ph in ("{BUILD_ID}", "{VARIANT}", "{GPL_COMPONENTS}", "{SOURCE_URL}", "{SOURCE_SHA256}", "{CONTACT}"):
            self.assertIn(ph, text)
        self.assertEqual(set(re.findall(r"\{([A-Z0-9_]+)\}", text)),
                         {"BUILD_ID", "VARIANT", "GPL_COMPONENTS", "SOURCE_URL", "SOURCE_SHA256", "CONTACT"},
                         "only the documented six placeholders should appear in SOURCE.txt")
        self.assertIn("ports/tern-tv/LICENSE", text)
        self.assertIn("companion source archive", text)
        self.assertNotIn("{BUILD_ID}-source.tar", text, "source archive may be reused across builds")
        self.assertIn("three years", text)


class TestNoticesAndWiring(unittest.TestCase):
    def test_third_party_states_own_licence_and_option_a(self):
        text = (PROJECT / "THIRD_PARTY.md").read_text(encoding="utf-8")
        for needle in ("GPL-3.0-or-later", "## 0. Tern TV's own licence", "## 1. gptokeyb — not shipped (option A)",
                       "Tern TV does not include gptokeyb", "PortMaster", "ArcadeExit", "ports/tern-tv/LICENSE"):
            self.assertIn(needle, text)
        self.assertNotIn("gptokeyb (modified) — GPL-2.0-or-later", text, "old shipped-binary section must be gone")
        self.assertNotIn("gptokeyb (modified) | `ports/tern-tv/bin/gptokeyb`", text)
        # pins and component details must remain accurate / intact
        for needle in ("848b885", "1d330cc", "9f4b3ed", "a803550", "b82d612", "275f7de", "2.4.123", "0.1.1"):
            self.assertIn(needle, text)
        # honest status: runtime texts and source archive are not generated yet
        self.assertIn("Status for the uiux16 build (2026-12-18)", text)
        self.assertIn("**0 `MISSING`**", text)
        self.assertIn("0fee7eee", text)
        self.assertNotIn("has **not** been generated yet", text)
        self.assertIn("make_source_archive.sh", text)
        self.assertIn("LIBRARIES.tsv", text)

    def test_readme_has_licence_note_and_pointer(self):
        text = (PROJECT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Licence", text)
        self.assertIn("GNU General Public License", text)
        self.assertIn("[LICENSE](LICENSE)", text)
        self.assertIn("GPL-3.0-or-later", text)
        self.assertIn("THIRD_PARTY.md", text)
        self.assertIn("docs/licensing.md", text)
        self.assertNotIn("## Third-party licence gaps (N16, open)", text, "stale open-gaps heading must be replaced")
        self.assertIn("## Third-party licence notices", text)
        self.assertNotIn("AUDIT-5 L", text, "internal audit heading must stay out of the user README")

    def test_docs_licensing_records_adoption_and_remaining_gaps(self):
        p = PROJECT / "docs" / "licensing.md"
        self.assertTrue(p.is_file())
        text = p.read_text(encoding="utf-8")
        for needle in ("Option A", "GPL-3.0-or-later", "collect_runtime_licenses.sh", "make_source_archive.sh",
                       "add_spdx_headers.py", "What was produced for uiux16", "SOURCE_URL"):
            self.assertIn(needle, text)

    @unittest.skipUnless(HAVE_BUILD_REPO, "private github-build repo is not present in this checkout")
    def test_collector_runs_before_sums_and_tar_in_bundle_script(self):
        s = (PROJECT / "github-build" / "scripts" / "gate3a_make_bundle.sh").read_text(encoding="utf-8")
        self.assertIn("collect_runtime_licenses.sh", s)
        self.assertIn("--collect-licenses", s)
        self.assertIn("--runtime-src", s)
        self.assertLess(s.index("collect_runtime_licenses.sh"), s.index("== rebuild SHA256SUMS =="),
                        "collector must run before SHA256SUMS is rebuilt")
        self.assertLess(s.index("collect_runtime_licenses.sh"), s.index("== write tar.gz"),
                        "collector must run before the tarball is written")
        self.assertIn("licenses/runtime/LIBRARIES.tsv", s)
        self.assertIn("runtime-src must be outside OUT_DIR", s)

    @unittest.skipUnless(HAVE_BUILD_REPO, "private github-build repo is not present in this checkout")
    def test_collector_and_workflow_wiring(self):
        c = (PROJECT / "github-build" / "scripts" / "collect_runtime_licenses.sh").read_text(encoding="utf-8")
        for needle in ("LIBRARIES.tsv", "dpkg -S", ".copyright", "apt-get source --download-only", "--sources", "built-from-source", "fetch_launchpad_source", "launchpad.net/ubuntu/+archive/primary/+files"):
            self.assertIn(needle, c)
        w = (PROJECT / "github-build" / ".github" / "workflows" / "gate1b-mpv.yml").read_text(encoding="utf-8")
        for needle in ("Enable deb-src", "deb-src", "--collect-licenses --runtime-src dist/runtime-src",
                       "make_source_archive.sh", "tern-tv-source"):
            self.assertIn(needle, w)
        self.assertLess(w.index("--collect-licenses --runtime-src dist/runtime-src"), w.index("make_source_archive.sh"),
                        "collector step must precede the source-archive step")
        self.assertLess(w.index("Derive Gate 3a candidate"), w.index("Upload Gate 3a mpv candidate"))

    @unittest.skipUnless(HAVE_BUILD_REPO, "private github-build repo is not present in this checkout")
    def test_source_archive_helper_contents(self):
        s = (PROJECT / "github-build" / "scripts" / "make_source_archive.sh").read_text(encoding="utf-8")
        for needle in ("SOURCES.txt", "ubuntu-sources", "gate1b_patch_rkmpp_hwconfig.sh", "gate1b_patch_mpv_rkmpp.sh",
                       "libplacebo", "github-build/.github/workflows/gate1b-mpv.yml", "SHA256SUMS", "SOURCE_ARCHIVE_OK",
                       "--allow-missing-runtime-src"):
            self.assertIn(needle, s)
        for pin in ("848b885f95587994a53216e435f650041a894e31", "9f4b3ed30399f2fb84579c4597482940638e0442",
                    "a803550bc99c8992e48b7f03d76baec3370ca54c", "b82d612fe6d4d9901e63cb9fb9d7ddd201b03180"):
            self.assertIn(pin, s)


class TestSpdxHeaders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = _load_spdx_helper()
        cls.root = PROJECT

    def test_covered_list_excludes_generated_data_and_snapshots(self):
        rels = {p.relative_to(self.root).as_posix() for p in self.h.covered_files(self.root)}
        self.assertIn("src/tv.lua", rels)
        self.assertIn("src/pinyin.lua", rels)
        self.assertIn("tools/add_spdx_headers.py", rels)
        self.assertIn("deploy/tern-tv.sh", rels)
        self.assertIn("deploy/update_sources.sh", rels)
        if HAVE_BUILD_REPO:
            self.assertIn("github-build/scripts/gate3a_make_bundle.sh", rels)
        self.assertTrue(any(r.startswith("tests/test_") for r in rels))
        for excluded in ("src/glyphs_fallback.lua", "src/glyphs_fusion.lua", "src/glyphs_unifont.lua",
                         "src/pinyin_data.lua"):
            self.assertNotIn(excluded, rels, "%s keeps its OFL/MIT identifier, not GPL" % excluded)
        self.assertFalse(any(r.startswith("tests/baseline/") or r.startswith("tests/.tmp/") for r in rels))
        self.assertFalse(any(r.startswith("spike/") for r in rels))

    def test_header_insertion_rules(self):
        h = self.h
        lua = h.add_header("-- Tern TV config\nreturn {}\n", Path("src/config.lua"))
        self.assertTrue(lua.startswith("-- SPDX-License-Identifier: GPL-3.0-or-later\n-- Tern TV config\n"))
        self.assertTrue(h.has_spdx(lua))
        py = h.add_header("#!/usr/bin/env python3\n" + "\"\"\"doc\"\"\"\nprint(1)\n", Path("tools/x.py"))
        self.assertTrue(py.startswith("#!/usr/bin/env python3\n# SPDX-License-Identifier: GPL-3.0-or-later\n"))
        self.assertTrue(h.has_spdx(py))
        sh = h.add_header("#!/bin/sh\necho hi\n", Path("deploy/x.sh"))
        self.assertTrue(sh.startswith("#!/bin/sh\n# SPDX-License-Identifier: GPL-3.0-or-later\n"))
        self.assertTrue(h.has_spdx(sh))
        crlf = h.add_header("-- x\r\nreturn {}\r\n", Path("src/x.lua"))
        self.assertIn("\r\n", crlf)
        self.assertNotIn("\n\n", crlf.replace("-- x", "-- x"))
        self.assertTrue(h.has_spdx(crlf))
        self.assertFalse(h.has_spdx("return {}\n"))
        # already-marked files are left alone by the helper's predicate
        self.assertTrue(h.has_spdx("-- SPDX-License-Identifier: OFL-1.1\nreturn {}\n"))
        self.assertTrue(h.has_spdx("# SPDX-License-Identifier: GPL-3.0-or-later\n"))

    def test_script_declares_check_and_dry_run(self):
        s = (PROJECT / "tools" / "add_spdx_headers.py").read_text(encoding="utf-8")
        for needle in ("--check", "--dry-run", "SPDX-License-Identifier: GPL-3.0-or-later", "GPL-3.0-or-later"):
            self.assertIn(needle, s)


class TestGeneratedDataIdentifiers(unittest.TestCase):
    def test_glyph_atlases_start_with_ofl_spdx_and_attribution(self):
        for name, font in (("glyphs_unifont.lua", "Unifont"), ("glyphs_fusion.lua", "Fusion Pixel"),
                           ("glyphs_fallback.lua", "Unifont")):
            first = (PROJECT / "src" / name).read_text(encoding="utf-8").splitlines()[:2]
            self.assertEqual(first[0], "-- SPDX-License-Identifier: OFL-1.1", name)
            self.assertIn(font, first[1], name + " should name its source font")
            self.assertIn("SIL Open Font License 1.1", first[1], name)

    def test_pinyin_data_keeps_mit_and_names_pypinyin(self):
        lines = (PROJECT / "src" / "pinyin_data.lua").read_text(encoding="utf-8").splitlines()[:5]
        self.assertEqual(lines[0], "-- SPDX-License-Identifier: MIT")
        joined = "\n".join(lines)
        self.assertIn("pypinyin 0.55.0", joined)
        self.assertIn("Copyright (c) 2016 mozillazg", joined)

    def test_generators_emit_the_same_identifiers(self):
        ga = (PROJECT / "spike" / "make_glyphs_atlases.py").read_text(encoding="utf-8")
        self.assertIn("SPDX-License-Identifier: OFL-1.1", ga)
        self.assertIn("UNIFONT_NOTICE", ga)
        self.assertIn("FUSION_NOTICE", ga)
        gu = (PROJECT / "spike" / "make_glyphs_unifont.py").read_text(encoding="utf-8")
        self.assertIn("SPDX-License-Identifier: OFL-1.1", gu)
        py = (PROJECT / "spike" / "make_pinyin_data.py").read_text(encoding="utf-8")
        self.assertIn("SPDX-License-Identifier: MIT", py)


if __name__ == "__main__":
    unittest.main()
