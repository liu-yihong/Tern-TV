# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-6 §5.1 What's New backend: notes API, dialog, one-time post-update display."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_selfupdate_lua import app_build, app_version, su  # noqa: E402

CUR_ID = "tern-tv-beta-20270101-uiux30"
VERSION = ("build=%s\nseq=30\nversion=2027.01.01\nlabel=uiux30\n" % CUR_ID)
NOTES = ["修复旧更新残留", "新增 What's New"]


def _update_info(notes=None, build=None, label="uiux30"):
    if notes is None:
        notes = NOTES
    info = {
        "schema": 1,
        "build": build or CUR_ID,
        "seq": 30,
        "version": "2027.01.01",
        "label": label,
        "published": "2026-12-19T18:00:00Z",
        "min_seq": 18,
        "bundle_id": "e02791f8e6bf",
        "notes_zh": notes,
        "assets": {"lean": {"url": "https://example.test/lean.zip", "size": 1, "sha256": "a" * 64},
                   "full": {"url": "https://example.test/full.zip", "size": 1, "sha256": "b" * 64}},
    }
    return json.dumps(info, ensure_ascii=False)


class TestSection5WhatsNewApi(AuditTestCase):
    def _boot_notes(self, notes=None, build=None, extra=None, env=None):
        files = {
            "VERSION": VERSION,
            ".selfupdate/update.json": _update_info(notes=notes, build=build),
        }
        if extra:
            files.update(extra)
        kwargs = {} if env is None else {"env": env}
        return self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files, **kwargs)

    def test_whats_new_returns_notes_only_for_the_current_build(self):
        h = self._boot_notes()
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual(str(wn["build"]), CUR_ID)
        self.assertEqual(str(wn["label"]), "uiux30")
        self.assertEqual([str(x) for x in wn["notes"]], NOTES)
        h.cleanup()
        other = self._boot_notes(build="tern-tv-beta-20261228-uiux26")
        self.assertIsNone(other.eval("require('testapi').get().SelfUpdate.whats_new()"),
                          "another build's notes must not be claimed")
        other.cleanup()

    def test_whats_new_nil_for_missing_or_empty_or_bad_notes(self):
        h = self._boot_notes(notes=[])
        self.assertIsNone(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        h.cleanup()
        no_notes = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION,
            ".selfupdate/update.json": json.dumps({"schema": 1, "build": CUR_ID, "label": "uiux30"}),
        })
        self.assertIsNone(no_notes.eval("require('testapi').get().SelfUpdate.whats_new()"))
        no_notes.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"VERSION": VERSION})
        self.assertIsNone(h.eval("require('testapi').get().SelfUpdate.whats_new()"),
                          "no update.json means no notes")
        h.cleanup()
        bad = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": VERSION, ".selfupdate/update.json": "{not json"})
        self.assertIsNone(bad.eval("require('testapi').get().SelfUpdate.whats_new()"))
        bad.cleanup()

    def test_whats_new_shows_at_most_three_notes(self):
        many = ["一", "二", "三", "四", "五"]
        h = self._boot_notes(notes=many)
        wn = lua_to_py(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertEqual([str(x) for x in wn["notes"]], many[:3])

    def test_show_whats_new_opens_a_single_close_dialog(self):
        h = self._boot_notes()
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        s = su(h)
        self.assertTrue(s["dialog"])
        self.assertEqual(s["phase"], "whats_new")
        self.assertIn("更新内容", s["title"])
        self.assertIn("uiux30", s["title"])
        self.assertEqual([str(x) for x in s["lines"]], NOTES)
        self.assertEqual([str(x) for x in s["buttons"]], ["关闭"])
        self.assertEqual(int(s["index"]), 1)
        screen = plain(h.screen)
        self.assertIn("更新内容", screen)
        self.assertIn(NOTES[0], screen)
        self.assertIn(NOTES[1], screen)
        h.press("A")
        self.assertFalse(su(h)["dialog"], "A closes the notes dialog")
        h.eval("require('testapi').get().SelfUpdate.show_whats_new()")
        self.assertTrue(su(h)["dialog"])
        h.press("B")
        self.assertFalse(su(h)["dialog"], "B closes the notes dialog")

    def test_show_whats_new_works_over_about(self):
        h = self._boot_notes()
        h.press("START"); h.press("DOWN", 4); h.press("A")
        self.assertTrue(bool(h.eval("require('testapi').get().state.about")))
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        self.assertTrue(su(h)["dialog"])
        screen = plain(h.screen)
        self.assertIn("更新内容", screen)
        self.assertIn(NOTES[0], screen)
        h.press("A")  # tv selfupdate_key consumes this before the About key handler
        self.assertFalse(su(h)["dialog"])
        self.assertTrue(bool(h.eval("require('testapi').get().state.about")),
                        "closing notes returns to About, not the list")
        self.assertIn("关于 Tern TV", plain(h.screen))
        h.eval("require('testapi').get().SelfUpdate.show_whats_new()")
        h.press("B")
        self.assertFalse(su(h)["dialog"])
        self.assertTrue(bool(h.eval("require('testapi').get().state.about")))

    def test_show_whats_new_without_notes_is_a_noop(self):
        h = self._boot_notes(notes=[])
        self.assertFalse(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        self.assertFalse(su(h)["dialog"])

    def test_seen_marker_does_not_block_manual_reshow(self):
        h = self._boot_notes(extra={".selfupdate/whats_new_seen": CUR_ID + "\n"})
        self.assertIsNotNone(h.eval("require('testapi').get().SelfUpdate.whats_new()"))
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        self.assertTrue(su(h)["dialog"])


class TestSection5PostUpdateNotes(AuditTestCase):
    def _files(self, notes=None, marker=None, resume="build=old-build\nlist\n", rolled=False):
        files = {
            "VERSION": VERSION,
            ".selfupdate/update.json": _update_info(notes=notes),
            ".selfupdate/resume_once": resume,
            "app/trial": CUR_ID + "\n1\n",
        }
        if marker is not None:
            files[".selfupdate/whats_new_seen"] = marker
        if rolled:
            files["app/rolled_back"] = "tern-tv-beta-20261228-uiux26\n"
        return files

    def test_update_restart_shows_notes_once_and_writes_marker(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=self._files())
        s = su(h)
        self.assertTrue(s["dialog"], "notes dialog must open after the update restart")
        self.assertEqual(s["phase"], "whats_new")
        self.assertEqual(s["title"],
                         "已更新到 Tern TV " + app_version(h) + " (" + app_build(h) + ")")
        self.assertEqual([str(x) for x in s["lines"]], NOTES)
        self.assertEqual([str(x) for x in s["buttons"]], ["关闭"])
        self.assertEqual(h.read_home(".selfupdate/whats_new_seen"), CUR_ID + "\n")
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertFalse(h.home_exists("app/trial"))
        self.assertIsNone(h.last_load)
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        screen = plain(h.screen)
        self.assertIn("已更新到 Tern TV", screen)
        self.assertIn(NOTES[0], screen)
        self.assertIn(NOTES[1], screen)
        self.assertIn("started updated build", h.logs)
        h.press("A")
        self.assertFalse(su(h)["dialog"])

    def test_second_start_with_marker_does_not_show_dialog(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files=self._files(marker=CUR_ID + "\n"))
        self.assertFalse(su(h)["dialog"], "whats_new_seen must suppress the automatic dialog")
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "已更新到 Tern TV " + app_version(h) + " (" + app_build(h) + ")")
        self.assertEqual(h.read_home(".selfupdate/whats_new_seen"), CUR_ID + "\n")

    def test_other_build_marker_does_not_suppress_this_builds_notes(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files=self._files(marker="tern-tv-beta-20261228-uiux26\n"))
        self.assertTrue(su(h)["dialog"])
        self.assertEqual(h.read_home(".selfupdate/whats_new_seen"), CUR_ID + "\n")

    def test_no_notes_keeps_the_existing_plain_toast_and_no_marker(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=self._files(notes=[]))
        self.assertFalse(su(h)["dialog"])
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "已更新到 Tern TV " + app_version(h) + " (" + app_build(h) + ")")
        self.assertFalse(h.home_exists(".selfupdate/whats_new_seen"))
        self.assertIn("started updated build " + app_build(h), h.logs)

    def test_rolled_back_start_never_shows_notes_or_writes_marker(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=self._files(rolled=True))
        self.assertFalse(su(h)["dialog"])
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "新版本启动失败，已恢复到 " + app_build(h) + "。")
        self.assertFalse(h.home_exists(".selfupdate/whats_new_seen"))
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))

    def test_saved_channel_resume_is_deferred_until_notes_are_closed(self):
        resume = "build=old-build\nkey=CCTV-2\ngroup=央视\nline=1\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files=self._files(resume=resume))
        self.assertTrue(su(h)["dialog"], "notes must be visible before the channel overlay")
        self.assertIsNone(h.last_load, "playback must wait until the notes are dismissed")
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        h.press("A")
        self.assertFalse(su(h)["dialog"])
        h.advance(0.25)
        self.assertEqual(h.last_load, "http://example.test/live/cctv2.m3u8")
        self.assertTrue(h.eval("require('testapi').get().state.playing"))
        self.assertIn("resumed after notes", h.logs)

    def test_existing_resume_without_notes_still_toasts_and_plays(self):
        resume = "build=old-build\nkey=CCTV-2\ngroup=央视\nline=1\n"
        files = self._files(resume=resume)
        del files[".selfupdate/update.json"]
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        self.assertFalse(su(h)["dialog"])
        self.assertEqual(h.last_load, "http://example.test/live/cctv2.m3u8")
        self.assertTrue(h.eval("require('testapi').get().state.playing"))
        self.assertEqual(h.eval("require('testapi').get().state.playMsg"),
                         "已更新到 Tern TV " + app_version(h) + " (" + app_build(h) + ")")


if __name__ == "__main__":
    unittest.main()
