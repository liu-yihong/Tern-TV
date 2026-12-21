# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-7 U2 (staged/.ready), U5 (async cleanup), U7 (per-build WHATS_NEW.json)."""
from __future__ import annotations

import json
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
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_selfupdate_lua import app_build, async_argv, su, current_build_id  # noqa: E402

CUR = "tern-tv-26.12.21b"
VERSION = "build=%s\nseq=26122102\nversion=26.12.21b\nlabel=26.12.21b\ncommit=abc1234\n" % CUR
SLOT_NOTES = ["槽内第一行", "槽内第二行"]
NEWER_NOTES = ["较新版本的第一行", "较新版本的第二行"]


def _info(build, notes, label=None):
    version = build[len("tern-tv-"):] if build.startswith("tern-tv-") else "26.12.21b"
    return json.dumps({"schema": 1, "build": build, "seq": 26122102, "version": version,
                       "label": label or version, "notes_zh": notes, "min_seq": 18,
                       "bundle_id": "e02791f8e6bf",
                       "assets": {"lean": {"url": "https://example.test/l.zip", "size": 1, "sha256": "a" * 64},
                                  "full": {"url": "https://example.test/f.zip", "size": 1, "sha256": "b" * 64}}},
                      ensure_ascii=False)


def _call_index(h, prefix):
    for i, c in enumerate(h.async_calls):
        argv = c["args"].get("args") or []
        if list(argv[:len(prefix)]) == list(prefix):
            return i
    return None


def _listed_names(old, keep):
    return sorted(list(old) + list(keep))


class TestAudit7Static(unittest.TestCase):
    sh = (PROJECT / "deploy" / "selfupdate.sh").read_text(encoding="utf-8")
    stub = (PROJECT / "deploy" / "stub.sh").read_text(encoding="utf-8")
    lua = (PROJECT / "src" / "selfupdate.lua").read_text(encoding="utf-8")

    def test_u2_stage_bundle_only_stages_and_stage_app_promotes_after_commit(self):
        sb = self.sh.split("stage-bundle)", 1)[1]
        self.assertIn("gate3a-mpv.new/.staged", sb)
        self.assertNotIn("gate3a-mpv.new/.ready", sb, "stage-bundle must not write .ready")
        sa = self.sh.split("stage-app)", 1)[1].split("stage-bundle)", 1)[0]
        self.assertIn(".staged", sa)
        self.assertIn(".ready", sa)
        self.assertIn("FAIL_CLEAN_BUNDLE=1", sa)
        commit = sa.index('mv "$APPS/$slot.new" "$APPS/$slot"')
        promote = sa.index('mv -f "$GAMEDIR/gate3a-mpv.new/.staged"')
        self.assertLess(commit, promote, "U2: promote .staged -> .ready only after the slot commit")
        self.assertIn("gate3a-mpv.new/.ready", sa[promote:])
        self.assertNotIn("gate3a-mpv.new/.staged", self.stub,
                         "stub must ignore .staged and only act on .ready")
        self.assertIn("gate3a-mpv.new/.ready", self.stub)

    def test_u5_cleanup_is_async_and_failure_path_stays_sync(self):
        self.assertNotIn("io.popen", self.lua, "U5: no blocking ls popen in selfupdate.lua")
        self.assertIn('"rm", "-rf", "--"', self.lua)
        self.assertIn('"ls", "-1", SU', self.lua)
        self.assertIn("old bundle cleanup OK", self.lua)
        self.assertIn("cleaned legacy update leftovers", self.lua)
        self.assertIn("cleanup_old_bundle_async", self.lua)
        self.assertIn("cleanup_legacy_update_files_async", self.lua)
        self.assertIn("cleanup_staged_bundle", self.lua)
        self.assertIn("remove_tree", self.lua)

    def test_u7_whats_new_slot_file_and_fallback(self):
        self.assertIn("WHATS_NEW.json", self.lua)
        self.assertIn("WHATS_NEW.json", self.sh)
        self.assertIn("WHATS_NEW.json", self.sh.split("stage-app)", 1)[1])
        self.assertIn('read_file(app .. "/WHATS_NEW.json")', self.lua)
        self.assertIn('read_file(SU .. "/update.json")', self.lua)


class TestAudit7U5AsyncCleanup(AuditTestCase):
    def _trial_boot(self):
        h0 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        b = current_build_id(h0)
        h0.cleanup()
        return self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.old/marker.txt": "old-bundle",
            "app/trial": b + "\n0\n",
        })

    def test_old_bundle_rm_is_async_and_logs_success(self):
        h = self._trial_boot()
        i = _call_index(h, ["rm", "-rf", "--"])
        self.assertIsNotNone(i, "U5: old bundle cleanup must be run_subprocess_async")
        self.assertEqual(async_argv(h, i), ["rm", "-rf", "--", (h.home / "gate3a-mpv.old").as_posix()])
        self.assertFalse(any("gate3a-mpv.old" in c for c in h.executes),
                         "U5: cleanup must not block in os.execute")
        self.assertTrue(h.complete_subprocess(index=i, status=0, stdout=""))
        self.assertIn("old bundle cleanup OK: removed ", h.logs)
        self.assertIn("gate3a-mpv.old", h.logs)

    def test_old_bundle_rm_failure_is_logged_with_detail(self):
        h = self._trial_boot()
        i = _call_index(h, ["rm", "-rf", "--"])
        self.assertTrue(h.complete_subprocess(index=i, status=1, stderr="rm: permission denied"))
        self.assertIn("old bundle cleanup failed", h.logs)
        self.assertIn("permission denied", h.logs)

    def test_legacy_cleanup_uses_async_ls_then_removes_and_logs(self):
        h0 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        b = current_build_id(h0)
        h0.cleanup()
        old = {"app.zip": "x", "full.zip": "x", "update.json.part": "x", "app.zip.part": "x",
               "full.zip.part": "x", "app-abcdef123456.zip.part": "x", "full-0123456789ab.zip.part": "x"}
        keep = {"update.json": "{}\n", "last_check": "1\n", "app-notes.txt": "keep"}
        files = {"app/trial": b + "\n0\n", ".selfupdate/gate3a-mpv.old/marker": "old"}
        for n, v in list(old.items()) + list(keep.items()):
            files[".selfupdate/" + n] = v
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        i = _call_index(h, ["ls", "-1"])
        self.assertIsNotNone(i, "U5: listing must be an async ls subprocess")
        self.assertEqual(async_argv(h, i), ["ls", "-1", (h.home / ".selfupdate").as_posix()])
        self.assertFalse(any(p.startswith("ls -1 ") for p in h.popens),
                         "U5: no io.popen ls")
        for n in old:
            self.assertTrue(h.home_exists(".selfupdate/" + n))
        self.assertTrue(h.complete_subprocess(index=i, status=0,
                                              stdout="\n".join(_listed_names(old, keep)) + "\n"))
        for n in old:
            self.assertFalse(h.home_exists(".selfupdate/" + n), "async ls callback must remove " + n)
        for n in keep:
            self.assertTrue(h.home_exists(".selfupdate/" + n), "async ls callback must keep " + n)
        self.assertIn("cleaned legacy update leftovers: 7", h.logs)

    def test_legacy_cleanup_ls_failure_logs_and_removes_nothing(self):
        h0 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        b = current_build_id(h0)
        h0.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "app/trial": b + "\n0\n", ".selfupdate/app.zip": "x", ".selfupdate/update.json": "{}\n"})
        i = _call_index(h, ["ls", "-1"])
        self.assertTrue(h.complete_subprocess(index=i, status=1, stderr="ls: cannot access"))
        self.assertTrue(h.home_exists(".selfupdate/app.zip"))
        self.assertIn("legacy update cleanup list failed", h.logs)
        self.assertIn("cannot access", h.logs)


class TestAudit7U7SlotNotes(AuditTestCase):
    def _boot_default(self, slot_notes=None, update_build=None, update_notes=None):
        files = {"VERSION": VERSION}
        if slot_notes is not None:
            files["WHATS_NEW.json"] = _info(CUR, slot_notes)
        files[".selfupdate/update.json"] = _info(update_build or CUR, update_notes or NEWER_NOTES)
        return self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)

    def test_slot_whats_new_wins_over_a_newer_update_json(self):
        h = self._boot_default(slot_notes=SLOT_NOTES, update_build="tern-tv-26.12.20d")
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual(str(wn["build"]), CUR)
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        self.assertEqual([str(x) for x in su(h)["lines"]], SLOT_NOTES)
        self.assertIn(SLOT_NOTES[0], plain(h.screen))
        self.assertNotIn(NEWER_NOTES[0], plain(h.screen))

    def test_without_slot_file_falls_back_to_current_update_json(self):
        h = self._boot_default(slot_notes=None, update_build=CUR, update_notes=SLOT_NOTES)
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))

    def test_wrong_build_slot_file_falls_back_to_update_json(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION,
            "WHATS_NEW.json": _info("tern-tv-26.12.19", ["wrong slot notes"]),
            ".selfupdate/update.json": _info(CUR, SLOT_NOTES),
        })
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)

    def test_empty_slot_notes_fall_back_and_both_wrong_gives_nil(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION,
            "WHATS_NEW.json": _info(CUR, []),
            ".selfupdate/update.json": _info(CUR, SLOT_NOTES),
        })
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)
        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION,
            "WHATS_NEW.json": _info("other-build", ["slot old"]),
            ".selfupdate/update.json": _info("another-build", ["update old"]),
        })
        self.assertIsNone(h2.eval("require('testapi').get().SelfUpdate.whats_new()"))

    def test_slot_whats_new_is_read_from_configured_app_dir(self):
        root = HERE / ".tmp" / ("audit7-slot-" + uuid.uuid4().hex[:8])
        slot = root / "home" / "app" / "b"
        slot.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, root, True)
        (slot / "VERSION").write_text(VERSION, encoding="utf-8")
        (slot / "WHATS_NEW.json").write_text(_info(CUR, SLOT_NOTES), encoding="utf-8")
        su_home = root / "home" / ".selfupdate"
        su_home.mkdir(parents=True)
        (su_home / "update.json").write_text(_info("tern-tv-26.12.20d", NEWER_NOTES),
                                                encoding="utf-8")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, root=root,
                      env={"TERN_APP_DIR": slot.as_posix()})
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        self.assertEqual([str(x) for x in su(h)["lines"]], SLOT_NOTES)

    def test_on_started_prefers_slot_whats_new_over_newer_update_json(self):
        root = HERE / ".tmp" / ("audit7-slot-on-" + uuid.uuid4().hex[:8])
        slot = root / "home" / "app" / "b"
        slot.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, root, True)
        (slot / "VERSION").write_text(VERSION, encoding="utf-8")
        (slot / "WHATS_NEW.json").write_text(_info(CUR, SLOT_NOTES), encoding="utf-8")
        su_home = root / "home" / ".selfupdate"
        su_home.mkdir(parents=True)
        (su_home / "update.json").write_text(_info("tern-tv-26.12.20d", NEWER_NOTES),
                                                encoding="utf-8")
        (su_home / "resume_once").write_text("build=old-build\nlist\n", encoding="utf-8")
        (root / "home" / "app").mkdir(parents=True, exist_ok=True)
        (root / "home" / "app" / "trial").write_text(CUR + "\n1\n", encoding="utf-8")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, root=root,
                      env={"TERN_APP_DIR": slot.as_posix()})
        s = su(h)
        self.assertTrue(s["dialog"])
        self.assertEqual([str(x) for x in s["lines"]], SLOT_NOTES)
        self.assertIn(SLOT_NOTES[0], plain(h.screen))
        self.assertEqual((su_home / "whats_new_seen").read_text(encoding="utf-8"), CUR + "\n")

    def test_old_updater_transition_without_slot_file_shows_update_json_notes_once(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION,
            ".selfupdate/update.json": _info(CUR, SLOT_NOTES),
            ".selfupdate/resume_once": "build=old-build\nlist\n",
            "app/trial": CUR + "\n1\n",
        })
        self.assertTrue(su(h)["dialog"])
        self.assertEqual([str(x) for x in su(h)["lines"]], SLOT_NOTES)
        self.assertTrue(h.home_exists("WHATS_NEW.json"),
                        "old-updater transition snapshots current notes into the running slot")
        self.assertTrue(h.home_exists(".selfupdate/whats_new_seen"))
        # A newer check overwriting update.json must not erase About -> Y now.
        h.write_home(".selfupdate/update.json",
                     _info("tern-tv-26.12.21c", NEWER_NOTES, label="26.12.21c"))
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], SLOT_NOTES)
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))


if __name__ == "__main__":
    unittest.main()
