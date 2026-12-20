# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-6 updater regression tests: T2 commit-last, T4 cleanup, T5 SOURCE, UX-Z toast."""
from __future__ import annotations

import importlib.util
import shutil
import sys
import unittest
import uuid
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


def _call_index(h, prefix):
    for i, c in enumerate(h.async_calls):
        argv = c["args"].get("args") or []
        if list(argv[:len(prefix)]) == list(prefix):
            return i
    return None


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
        h.write_home(".selfupdate/gate3a-mpv.new/.staged", "")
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
        self.assertFalse(h.home_exists("app/trial"))
        i = _call_index(h, ["rm", "-rf", "--"])
        self.assertIsNotNone(i, "U5: old-bundle removal must be an async rm -rf")
        self.assertEqual(async_argv(h, i), ["rm", "-rf", "--", (h.home / "gate3a-mpv.old").as_posix()])
        self.assertFalse(any("gate3a-mpv.old" in c for c in h.executes),
                         "U5: the Lua thread must not block in os.execute")
        self.assertTrue(h.complete_subprocess(index=i, status=0, stdout=""))
        self.assertIn("old bundle cleanup OK", h.logs)
        self.assertIn("gate3a-mpv.old", h.logs)

    def test_on_started_keeps_old_bundle_without_trial_and_for_another_build(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"gate3a-mpv.old/marker.txt": "old-bundle"})
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"),
                        "no trial -> gate3a-mpv.old must stay")
        self.assertIsNone(_call_index(h, ["rm", "-rf", "--"]))
        self.assertIsNone(_call_index(h, ["ls", "-1"]))
        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": "other-build\n0\n",
        })
        self.assertTrue(h2.home_exists("gate3a-mpv.old/marker.txt"))
        self.assertEqual(h2.read_home("app/trial").splitlines()[0], "other-build")
        self.assertIsNone(_call_index(h2, ["rm", "-rf", "--"]))
        self.assertIsNone(_call_index(h2, ["ls", "-1"]))

    def test_rolled_back_start_keeps_old_bundle(self):
        b = app_build(self.boot(DEFAULT_PLAYLIST, settings=FAST))
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": b + "\n0\n",
            "app/rolled_back": "uiux26\n",
        })
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"))
        self.assertFalse(h.home_exists("app/rolled_back"))
        self.assertIsNone(_call_index(h, ["rm", "-rf", "--"]))
        self.assertIsNone(_call_index(h, ["ls", "-1"]))


class TestAudit6BootMigration(AuditTestCase):
    """uiux25 -> new transitions: boot-time T4 leftovers + T5 SOURCE repair."""
    CUR = "tern-tv-beta-20270102-uiux31"
    VERSION = "build=%s\nseq=31\nversion=2027.01.02\nlabel=uiux31\n" % CUR
    OLD_SOURCE = "Build: tern-tv-beta-20261220-uiux18   Variant: full\nold base text\n"

    def _full(self, build=None, variant="full"):
        return "Build: %s   Variant: %s\nnew source text\n" % (build or self.CUR, variant)

    def test_promotes_matching_source_full_on_full_edition(self):
        for old in (self.OLD_SOURCE,
                    "Build: tern-tv-beta-20261225-uiux25   Variant: lean\nold lean text\n"):
            for env in (None, "1"):
                with self.subTest(old=old.splitlines()[0], env=env):
                    full = self._full()
                    kwargs = {} if env is None else {"env": {"TERN_HWDEC_BUNDLE": env}}
                    h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
                        "VERSION": self.VERSION,
                        "SOURCE.txt": old,
                        "SOURCE-full.txt": full,
                    }, **kwargs)
                    self.assertEqual(h.read_home("SOURCE.txt"), full)
                    self.assertIn("promoted SOURCE-full.txt for " + self.CUR, h.logs)
                    h.cleanup()

    def test_does_not_promote_mismatched_build_or_non_full_variant(self):
        for full in (self._full(build="tern-tv-beta-20261228-uiux26"),
                     self._full(variant="lean")):
            with self.subTest(full=full.splitlines()[0]):
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
                    "VERSION": self.VERSION,
                    "SOURCE.txt": self.OLD_SOURCE,
                    "SOURCE-full.txt": full,
                })
                self.assertEqual(h.read_home("SOURCE.txt"), self.OLD_SOURCE)
                self.assertNotIn("promoted SOURCE-full.txt", h.logs)
                h.cleanup()

    def test_lean_edition_is_not_touched(self):
        full = self._full()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      env={"TERN_HWDEC_BUNDLE": "0"}, home_files={
                          "VERSION": self.VERSION,
                          "SOURCE.txt": self.OLD_SOURCE,
                          "SOURCE-full.txt": full,
                      })
        self.assertEqual(h.read_home("SOURCE.txt"), self.OLD_SOURCE,
                         "a lean install must not get a full SOURCE.txt")
        self.assertNotIn("promoted SOURCE-full.txt", h.logs)

    def test_promotion_is_idempotent_when_source_already_current_full(self):
        full = self._full()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": self.VERSION,
            "SOURCE.txt": full,
            "SOURCE-full.txt": full,
        })
        self.assertEqual(h.read_home("SOURCE.txt"), full)
        self.assertNotIn("promoted SOURCE-full.txt", h.logs)

    def test_promotes_in_app_slot_directory(self):
        root = HERE / ".tmp" / ("audit6-slot-" + uuid.uuid4().hex[:8])
        slot = root / "home" / "app" / "b"
        slot.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, root, True)
        full = self._full()
        (slot / "SOURCE.txt").write_text(self.OLD_SOURCE, encoding="utf-8")
        (slot / "SOURCE-full.txt").write_text(full, encoding="utf-8")
        (slot / "VERSION").write_text(self.VERSION, encoding="utf-8")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, root=root,
                      env={"TERN_APP_DIR": slot.as_posix(), "TERN_HWDEC_BUNDLE": "1"})
        self.assertEqual((slot / "SOURCE.txt").read_text(encoding="utf-8"), full)
        self.assertIn("promoted SOURCE-full.txt for " + self.CUR, h.logs)

    def _leftovers(self):
        return {
            ".selfupdate/app.zip": "app",
            ".selfupdate/full.zip": "full",
            ".selfupdate/update.json.part": "json-part",
            ".selfupdate/app.zip.part": "legacy-app-part",
            ".selfupdate/full.zip.part": "legacy-full-part",
            ".selfupdate/app-abcdef123456.zip.part": "sha-app-part",
            ".selfupdate/full-0123456789ab.zip.part": "sha-full-part",
            ".selfupdate/update.json": "{}\n",
            ".selfupdate/last_check": "123\n",
            ".selfupdate/progress": "STEP install\n",
            ".selfupdate/cancel": "cancel\n",
            ".selfupdate/app-notes.txt": "keep me",
            "gate3a-mpv.old/marker.txt": "old-bundle",
        }

    def test_trial_success_cleans_legacy_leftovers_by_enumeration(self):
        b = app_build(self.boot(DEFAULT_PLAYLIST, settings=FAST))
        files = self._leftovers()
        files["app/trial"] = b + "\n0\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        i_rm = _call_index(h, ["rm", "-rf", "--"])
        i_ls = _call_index(h, ["ls", "-1"])
        self.assertIsNotNone(i_rm)
        self.assertIsNotNone(i_ls)
        self.assertEqual(async_argv(h, i_rm)[-1], (h.home / "gate3a-mpv.old").as_posix())
        self.assertEqual(async_argv(h, i_ls), ["ls", "-1", (h.home / ".selfupdate").as_posix()])
        self.assertFalse(any(p.startswith("ls -1 ") for p in h.popens),
                         "U5: cleanup must not block in io.popen")
        names = sorted(p.name for p in (h.home / ".selfupdate").iterdir())
        self.assertTrue(h.complete_subprocess(index=i_rm, status=0, stdout=""))
        self.assertIn("old bundle cleanup OK", h.logs)
        self.assertTrue(h.complete_subprocess(index=i_ls, status=0, stdout="\n".join(names) + "\n"))
        for name in ("app.zip", "full.zip", "update.json.part", "app.zip.part",
                     "full.zip.part", "app-abcdef123456.zip.part", "full-0123456789ab.zip.part"):
            self.assertFalse(h.home_exists(".selfupdate/" + name),
                             "legacy update leftover %s must be removed after trial success" % name)
        for keep in ("update.json", "last_check", "progress", "cancel", "app-notes.txt"):
            self.assertTrue(h.home_exists(".selfupdate/" + keep),
                            "boot cleanup must keep %s" % keep)
        self.assertFalse(h.home_exists("app/trial"))
        self.assertIn("cleaned legacy update leftovers: 7", h.logs)

    def test_no_cleanup_without_matching_trial(self):
        files = self._leftovers()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        for name in ("app.zip", "full.zip", "update.json.part", "app.zip.part",
                     "app-abcdef123456.zip.part", "full-0123456789ab.zip.part"):
            self.assertTrue(h.home_exists(".selfupdate/" + name), "no trial -> %s stays" % name)
        self.assertIsNone(_call_index(h, ["ls", "-1"]))
        self.assertIsNone(_call_index(h, ["rm", "-rf", "--"]))

        files2 = self._leftovers()
        files2["app/trial"] = "other-build\n0\n"
        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files2)
        self.assertTrue(h2.home_exists(".selfupdate/app.zip"))
        self.assertEqual(h2.read_home("app/trial").splitlines()[0], "other-build")
        self.assertIsNone(_call_index(h2, ["ls", "-1"]))
        self.assertIsNone(_call_index(h2, ["rm", "-rf", "--"]))

    def test_rolled_back_start_does_not_clean_leftovers(self):
        b = app_build(self.boot(DEFAULT_PLAYLIST, settings=FAST))
        files = self._leftovers()
        files["app/trial"] = b + "\n0\n"
        files["app/rolled_back"] = "uiux26\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        for name in ("app.zip", "full.zip", "update.json.part", "app.zip.part",
                     "app-abcdef123456.zip.part", "full-0123456789ab.zip.part"):
            self.assertTrue(h.home_exists(".selfupdate/" + name),
                            "a rolled-back start must not clean leftovers: %s" % name)
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"))
        self.assertFalse(h.home_exists("app/rolled_back"))
        self.assertIsNone(_call_index(h, ["ls", "-1"]))
        self.assertIsNone(_call_index(h, ["rm", "-rf", "--"]))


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
