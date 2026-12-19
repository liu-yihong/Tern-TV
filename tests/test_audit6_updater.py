# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-6 updater regression tests: T2 commit-last, T4 cleanup, T5 SOURCE, UX-Z toast."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST  # noqa: E402
from test_selfupdate_lua import (  # noqa: E402
    NEW_BUILD, app_build, app_seq, async_argv, complete_check, make_info, start_check, su,
)


def _load_br():
    spec = importlib.util.spec_from_file_location("tern_build_release_audit6", PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_br()


def _new_bundle_boot(case, **kwargs):
    return case.boot(DEFAULT_PLAYLIST, settings=FAST,
                     env={"TERN_HWDEC_BUNDLE": "1", "TERN_BUNDLE_ID": "bundle-old-0000"}, **kwargs)


class TestAudit6T2CommitLast(AuditTestCase):
    def _begin_full_download(self, home_files=None, fetch_full=True):
        h = _new_bundle_boot(self, home_files=home_files)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h, bundle_id="bundle-new-0001")))
        h.press("RIGHT"); h.press("A")
        self.assertEqual(su(h)["phase"], "downloading")
        self.assertEqual(async_argv(h)[2], "fetch")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch lean"))
        self.assertEqual(len(h.async_calls), 3)
        self.assertEqual(async_argv(h)[2], "fetch")
        self.assertEqual(async_argv(h)[3], "https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/" + NEW_BUILD + "-full.zip")
        if fetch_full:
            self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch full"))
            self.assertEqual(async_argv(h)[2], "stage-bundle")
        return h

    def test_bundle_fetch_failure_happens_before_any_app_slot_commit(self):
        old_slot = {
            "app/a/VERSION": "build=old-uiux24\nseq=24\nversion=2026.12.26\nlabel=uiux24\n",
            "app/a/run.sh": "#!/bin/bash\n",
            "app/a/src/tv.lua": "--\n",
        }
        h = self._begin_full_download(home_files=old_slot, fetch_full=False)
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL network rc=22"))
        s = su(h)
        self.assertEqual(s["phase"], "error")
        self.assertEqual(s["msg"], "下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。")
        verbs = [async_argv(h, i)[2] for i in range(len(h.async_calls))]
        self.assertEqual(verbs, ["check", "fetch", "fetch"],
                         "a bundle fetch failure must not reach stage-bundle/stage-app")
        self.assertFalse(h.home_exists("app/trial"))
        self.assertFalse(h.home_exists("gate3a-mpv.new"))
        self.assertEqual(h.read_home("app/a/VERSION").splitlines()[0], "build=old-uiux24")
        self.assertEqual(h.read_home("app/a/VERSION").splitlines()[1], "seq=24")

    def test_stage_bundle_failure_does_not_run_stage_app(self):
        h = self._begin_full_download()
        h.write_home(".selfupdate/gate3a-mpv.new/partial", "partial")
        h.write_home(".selfupdate/SOURCE-full.staged", "Build: new   Variant: full\n")
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL file check"))
        s = su(h)
        self.assertEqual(s["phase"], "error")
        verbs = [async_argv(h, i)[2] for i in range(len(h.async_calls))]
        self.assertEqual(verbs, ["check", "fetch", "fetch", "stage-bundle"])
        self.assertFalse(h.home_exists("gate3a-mpv.new"))
        self.assertFalse(h.home_exists(".selfupdate/SOURCE-full.staged"))
        self.assertFalse(h.home_exists("app/trial"))

    def test_stage_app_failure_after_stage_bundle_removes_ready_new_tree(self):
        h = self._begin_full_download()
        h.write_home(".selfupdate/gate3a-mpv.new/.ready", "")
        h.write_home(".selfupdate/gate3a-mpv.new/SHA256SUMS", "x")
        h.write_home(".selfupdate/SOURCE-full.staged", "Build: " + NEW_BUILD + "   Variant: full\n")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-bundle new"))
        self.assertEqual(async_argv(h)[2], "stage-app")
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL file check"))
        s = su(h)
        self.assertEqual(s["phase"], "error")
        self.assertEqual(s["msg"], "下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。")
        self.assertFalse(h.home_exists("gate3a-mpv.new"),
                         "T2: stage-app failure after stage-bundle must remove gate3a-mpv.new")
        self.assertFalse(h.home_exists(".selfupdate/SOURCE-full.staged"))
        self.assertFalse(h.home_exists("app/trial"))
        self.assertTrue(any("gate3a-mpv.new" in c for c in h.executes),
                        "the staged bundle removal must be a real rm -rf: %r" % (h.executes,))

    def test_stage_app_failure_without_bundle_leaves_no_new_tree(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT"); h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch lean"))
        self.assertEqual(async_argv(h)[2], "stage-app")
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL file check"))
        self.assertEqual(su(h)["phase"], "error")
        self.assertFalse(h.home_exists("gate3a-mpv.new"))
        self.assertFalse(h.home_exists("app/trial"))


class TestAudit6T4Cleanup(AuditTestCase):
    def test_on_started_removes_old_bundle_only_after_matching_trial(self):
        b = app_build(self.boot(DEFAULT_PLAYLIST, settings=FAST))
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": b + "\n0\n",
        })
        self.assertFalse(h.home_exists("gate3a-mpv.old"),
                         "T4: a successful trial (matching app/trial) must delete gate3a-mpv.old")
        self.assertFalse(h.home_exists("app/trial"))
        self.assertTrue(any("rm -rf" in c and "gate3a-mpv.old" in c for c in h.executes),
                        h.executes)

    def test_on_started_keeps_old_bundle_without_trial_and_for_another_build(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"gate3a-mpv.old/marker.txt": "old-bundle"})
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"),
                        "no trial -> gate3a-mpv.old must stay")
        self.assertFalse(any("gate3a-mpv.old" in c for c in h.executes))
        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": "other-build\n0\n",
        })
        self.assertTrue(h2.home_exists("gate3a-mpv.old/marker.txt"))
        self.assertEqual(h2.read_home("app/trial").splitlines()[0], "other-build")
        self.assertFalse(any("gate3a-mpv.old" in c for c in h2.executes))

    def test_rolled_back_start_keeps_old_bundle(self):
        b = app_build(self.boot(DEFAULT_PLAYLIST, settings=FAST))
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": b + "\n0\n",
            "app/rolled_back": "uiux26\n",
        })
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"))
        self.assertFalse(h.home_exists("app/rolled_back"))
        self.assertFalse(any("gate3a-mpv.old" in c for c in h.executes))


class TestAudit6UXZToast(AuditTestCase):
    def test_manual_rollback_marker_shows_exact_once_toast(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "app/rolled_back_manual": "uiux22\n",
            ".selfupdate/resume_once": "build=uiux25\nkey=CCTV-2\ngroup=央视\nline=1\n",
        })
        self.assertEqual(h.eval("require('testapi').get().state.toast"), "已回退到 uiux22")
        self.assertFalse(h.home_exists("app/rolled_back_manual"))
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertIsNone(h.last_load, "a manual rollback start must not resume a channel")
        self.assertIn("manual rollback", h.logs)
        self.assertIn("uiux22", h.logs)

    def test_auto_message_is_unchanged_and_both_markers_are_consumed(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"app/rolled_back": "uiux26\n"})
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "新版本启动失败，已恢复到 " + app_build(h) + "。")
        self.assertIn("selfupdate: rolled back from uiux26", h.logs)
        h.cleanup()
        both = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "app/rolled_back": "uiux26\n",
            "app/rolled_back_manual": "uiux22\n",
        })
        self.assertEqual(both.eval("require('testapi').get().state.toast"), "已回退到 uiux22")
        self.assertFalse(both.home_exists("app/rolled_back"))
        self.assertFalse(both.home_exists("app/rolled_back_manual"))
        self.assertIn("rolled back from uiux26", both.logs)
        self.assertIn("rolled back to uiux22 (manual rollback)", both.logs)

    def test_empty_manual_marker_is_consumed_without_breaking_auto(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "app/rolled_back_manual": "\n",
            "app/rolled_back": "uiux26\n",
        })
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "新版本启动失败，已恢复到 " + app_build(h) + "。")
        self.assertFalse(h.home_exists("app/rolled_back_manual"))
        self.assertFalse(h.home_exists("app/rolled_back"))


class TestAudit6T5BuildSource(unittest.TestCase):
    def test_payload_ships_source_full_in_both_variants(self):
        variants = ("lean", "full") if BR.BUNDLE_SRC.is_dir() else ("lean",)
        for variant in variants:
            arcs = [arc for _, arc in BR.payload(variant)]
            self.assertIn(BR.SOURCE_FULL_ARC, arcs)
            self.assertIn(BR.SOURCE_ARC, arcs)
        for variant in ("lean", "full"):
            self.assertIn(BR.SOURCE_FULL_ARC, BR.REQUIRED_ARCS[variant])

    def test_source_full_is_rendered_as_full_for_lean_and_full(self):
        template = (PROJECT / "assets" / "SOURCE.txt").read_text(encoding="utf-8")
        blobs = [
            (Path("assets/SOURCE.txt"), BR.SOURCE_ARC, template.encode("utf-8")),
            (Path("assets/SOURCE.txt"), BR.SOURCE_FULL_ARC, template.encode("utf-8")),
        ]
        ident = BR.read_config_identity()
        for variant in ("lean", "full"):
            with self.subTest(variant=variant):
                rendered = BR.fill_variant_blobs(blobs, "tern-tv-beta-20261227-uiux25", variant,
                                                 identity=ident, commit="testcommit")
                data = {arc: body.decode("utf-8") for _, arc, body in rendered}
                self.assertIn("Build: tern-tv-beta-20261227-uiux25   Variant: %s" % variant, data[BR.SOURCE_ARC])
                self.assertIn("Build: tern-tv-beta-20261227-uiux25   Variant: full", data[BR.SOURCE_FULL_ARC])
                self.assertIn(BR.SOURCE_GPL_FULL, data[BR.SOURCE_FULL_ARC])
                self.assertNotIn(BR.SOURCE_GPL_LEAN, data[BR.SOURCE_FULL_ARC])
                if variant == "full":
                    self.assertEqual(data[BR.SOURCE_ARC], data[BR.SOURCE_FULL_ARC])
                else:
                    self.assertIn(BR.SOURCE_GPL_LEAN, data[BR.SOURCE_ARC])
                    self.assertNotEqual(data[BR.SOURCE_ARC], data[BR.SOURCE_FULL_ARC])


class TestAudit6StaticContracts(unittest.TestCase):
    sh = (PROJECT / "deploy" / "selfupdate.sh").read_text(encoding="utf-8")
    lua = (PROJECT / "src" / "selfupdate.lua").read_text(encoding="utf-8")

    def test_part_names_are_per_sha_and_legacy_parts_cleaned(self):
        self.assertIn("part_name()", self.sh)
        self.assertIn('part=$(part_name "$out" "$sha")', self.sh)
        self.assertIn("app-*.zip.part", self.sh)
        self.assertIn("full-*.zip.part", self.sh)
        self.assertIn("app.zip.part", self.sh)
        self.assertIn("full.zip.part", self.sh)
        self.assertIn("clean_parts", self.sh)
        self.assertNotIn('"$out.part"', self.sh.split("fetch)", 1)[1].split("stage-app)", 1)[0])

    def test_shell_cleanup_and_source_full_wiring(self):
        for needle in ('rm -f "$zip"', 'rm -f "$zip" "$SU_DIR/full.zip"',
                       'FAIL_CLEAN_BUNDLE', 'rm -rf "$GAMEDIR/gate3a-mpv.new"',
                       'SOURCE-full.staged', 'SOURCE-full.txt', "Variant: full",
                       'trial.tmp', 'unzip -l "$zip" | awk'):
            self.assertIn(needle, self.sh)
        stage_app = self.sh.split("stage-app)", 1)[1].split("stage-bundle)", 1)[0]
        self.assertIn('rm -f "$zip"', stage_app)
        self.assertIn("SOURCE-full.staged", stage_app)
        stage_bundle = self.sh.split("stage-bundle)", 1)[1]
        self.assertIn('rm -f "$zip"', stage_bundle)
        self.assertIn("SOURCE-full.staged", stage_bundle)

    def test_lua_commit_last_order_and_old_bundle_gate(self):
        dl = self.lua.split("function api.download()", 1)[1].split("function api.restart_now()", 1)[0]
        self.assertLess(dl.index('script({ "fetch", p.bundle.url'), dl.index('script({ "stage-bundle"'))
        self.assertLess(dl.index('script({ "stage-bundle"'), dl.rindex("stage_app()"))
        self.assertIn("cleanup_staged_bundle", dl)
        self.assertIn("gate3a-mpv.new", self.lua)
        self.assertIn("gate3a-mpv.old", self.lua)
        self.assertIn("trial_match and not rolled", self.lua)
        self.assertIn("rolled_back_manual", self.lua)
        self.assertIn("已回退到 ", self.lua)


if __name__ == "__main__":
    unittest.main()
