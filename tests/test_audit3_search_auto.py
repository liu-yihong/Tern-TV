# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-3: automatic-update focus (P6), shared update busy state (P9), search UX-A."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST, ass_lines, m3u, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402

SEARCH_PL = m3u([
    ("重庆卫视", "重庆", "http://example.test/cq/1.m3u8"),
    ("CCTV-5", "央视", "http://example.test/5.m3u8"),
    ("湖南卫视", "湖南", "http://example.test/hn/1.m3u8"),
    ("凤凰中文", "香港", "http://example.test/fh/1.m3u8"),
    ("音乐频道", "音乐", "http://example.test/yy/1.m3u8"),
])

FOCUS_FG = "1c&H1F1810&"  # modern focus-foreground colour (RGB 10181F -> ASS BGR)

GROUP12 = m3u(
    [("CCTV-%d" % i, "央视", "http://example.test/live/cctv%d.m3u8" % i) for i in range(1, 13)]
    + [("湖南卫视", "卫视", "http://example.test/hn.m3u8")])
GROUP12_NEW = (GROUP12
               + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\n'
               + "http://example.test/live/new.m3u8\n")

MENU_LABELS = ["搜索频道", "节目源", "重新读取当前源", "设置", "关于", "退出"]


def focused_list_label(h):
    """Text of the modern list row drawn in the focus colour (not its number/arrow)."""
    for line in ass_lines(h.screen):
        pos = line["pos"] or (0, 0)
        if (pos[0] >= 100 and pos[0] < 650 and FOCUS_FG in line["raw"]
                and line["text"] not in ("►",) and not line["text"].isdigit()):
            return line["text"]
    return None


class TestAutoUpdateFocus(AuditTestCase):
    """P6: an automatic reload must keep the focused row, not jump to row 1."""

    def test_auto_reload_preserves_focused_row_in_group(self):
        h = self.boot(GROUP12, settings={**FAST, "auto_update": "1"})
        h.press("DOWN", 8)  # row 9 = CCTV-9
        self.assertEqual(focused_list_label(h), "CCTV-9")
        h.write_playlist(GROUP12_NEW)
        h.refresh_sources()
        h.advance(1.6)  # startup auto-update timer
        self.assertEqual(len(h.async_calls), 1, "auto update should have started")
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        text = plain(h.screen)
        self.assertIn("新频道", text, "new channels should be loaded after the auto reload")
        self.assertEqual(focused_list_label(h), "CCTV-9",
                         "P6: auto reload moved focus away from row 9 (CCTV-9)")
        self.assertIn("节目源已自动更新", text)
        self.assertTrue(h.log_has("auto update: focus preserved"), h.logs[-1200:])

    def test_deferred_auto_reload_keeps_focus_after_playback_stops(self):
        h = self.boot(GROUP12, settings={**FAST, "auto_update": "1"})
        h.advance(1.6)
        self.assertEqual(len(h.async_calls), 1)
        h.press("DOWN", 8)  # row 9 = CCTV-9
        h.press("A")
        h.finish_load()
        h.advance(0.1)
        playing_load = h.last_load
        h.write_playlist(GROUP12_NEW)
        h.refresh_sources()
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertEqual(h.last_load, playing_load, "playback must not reload mid-stream")
        self.assertTrue(h.log_has("reload deferred until playback stops"), h.logs[-1000:])
        h.press("B")  # stop -> finish_stop applies the deferred reload
        h.advance(0.2)
        text = plain(h.screen)
        self.assertIn("新频道", text, "deferred reload should apply after stopping")
        self.assertEqual(focused_list_label(h), "CCTV-9",
                         "P6: deferred reload lost the focused row (row 9 = CCTV-9)")
        self.assertTrue(h.log_has("auto update: deferred source reload applied"), h.logs[-1200:])
        self.assertTrue(h.log_has("auto update: focus preserved"), h.logs[-1200:])

    def test_auto_reload_clamps_safely_when_the_focused_channel_disappears(self):
        h = self.boot(GROUP12, settings={**FAST, "auto_update": "1"})
        h.press("DOWN", 8)
        self.assertEqual(focused_list_label(h), "CCTV-9")
        short = m3u([("CCTV-%d" % i, "央视", "http://example.test/live/cctv%d.m3u8" % i)
                     for i in range(1, 4)])
        h.write_playlist(short)
        h.refresh_sources()
        h.advance(1.6)
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        text = plain(h.screen)
        self.assertIn("CCTV-3", text, "the shorter list should still render")
        self.assertEqual(focused_list_label(h), "CCTV-3",
                         "the old row 9 should be clamped into the 3-row list")
        self.assertTrue(h.log_has("auto update: focus row not found; clamped"), h.logs[-1200:])

    def test_auto_reload_matches_key_and_group_not_just_key(self):
        # 央视一套 exists in two groups: focus its 卫视 copy; keep that copy.
        same = m3u([
            ("央视一套", "央视", "http://example.test/one/a.m3u8"),
            ("湖南卫视", "卫视", "http://example.test/hn.m3u8"),
            ("央视一套", "卫视", "http://example.test/one/b.m3u8"),
        ])
        same_new = same + '#EXTINF:-1 tvg-name="新频道" group-title="卫视",新频道\nhttp://example.test/new.m3u8\n'
        h = self.boot(same, settings={**FAST, "auto_update": "1"})
        h.press("RIGHT")  # 央视 -> 卫视 tab
        h.press("DOWN")   # last row in 卫视 = its 央视一套 row
        self.assertEqual(focused_list_label(h), "央视一套")
        h.write_playlist(same_new)
        h.refresh_sources()
        h.advance(1.6)
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertIn("新频道", plain(h.screen))
        self.assertEqual(focused_list_label(h), "央视一套")
        # The focused row is the 卫视 copy: its detail panel shows the 卫视 group tag.
        detail = "\n".join(l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][0] >= 682)
        self.assertIn("卫视", detail)


class TestSharedUpdateBusyState(AuditTestCase):
    """P9: automatic and manual Y updates must never run at the same time."""

    def test_manual_update_blocked_while_auto_update_is_running(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"})
        h.advance(1.6)
        self.assertEqual(len(h.async_calls), 1)
        auto_argv = h.async_calls[0]["args"]["args"]
        self.assertTrue(auto_argv[2].endswith(".auto_update_progress"))
        h.press("START"); h.press("DOWN"); h.press("A")  # 节目源
        self.assertIn("节目源", plain(h.screen))
        h.press("Y")  # 全部更新 while the auto updater is busy
        self.assertEqual(len(h.async_calls), 1,
                         "P9: Y started a manual updater alongside the automatic one")
        self.assertIn("正在自动更新…", plain(h.screen))
        self.assertTrue(h.log_has("source update: skipped (auto update in progress)"), h.logs[-1000:])
        # When the automatic update finishes the shared flag is released: Y now starts.
        new_main = DEFAULT_PLAYLIST + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\nhttp://example.test/live/new.m3u8\n'
        h.write_playlist(new_main)
        h.refresh_sources()
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        h.press("Y")
        self.assertEqual(len(h.async_calls), 2, "manual update should start once auto is done")
        self.assertTrue(h.async_calls[1]["args"]["args"][2].endswith(".update_progress"))
        self.assertIn("正在准备更新…", plain(h.screen))
        self.assertTrue(h.log_has("source update: start"), h.logs[-1000:])

    def test_auto_update_skipped_while_manual_update_is_running(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"})
        h.press("START"); h.press("DOWN"); h.press("A")  # 节目源
        h.press("Y")  # manual update starts before the 1.5 s startup auto timer
        self.assertEqual(len(h.async_calls), 1)
        self.assertTrue(h.async_calls[0]["args"]["args"][2].endswith(".update_progress"))
        h.advance(1.6)  # startup auto_update.run fires while the manual update is busy
        self.assertEqual(len(h.async_calls), 1,
                         "P9: auto update started while the manual updater was running")
        self.assertTrue(h.log_has("auto update: skipped (manual source update in progress)"),
                        h.logs[-1200:])
        self.assertFalse(h.log_has("auto update: start"))
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertIn("已更新 1 个节目源", plain(h.screen))
        # the shared flag is free again after the manual callback
        h.press("Y")
        self.assertEqual(len(h.async_calls), 2)

    def test_shared_busy_flag_resets_after_failures(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"})
        h.advance(1.6)
        self.assertEqual(len(h.async_calls), 1)
        # Auto updater fails without a SUMMARY line: the busy flag must still clear.
        self.assertTrue(h.complete_subprocess(status=1, stdout=""))
        self.assertTrue(h.log_has("auto update: failed (no summary)"), h.logs[-1000:])
        h.press("START"); h.press("DOWN"); h.press("A")
        h.press("Y")
        self.assertEqual(len(h.async_calls), 2,
                         "P9: auto failure left the shared busy flag set")
        # Manual updater failure too: the next Y must still be able to retry.
        self.assertTrue(h.complete_subprocess(status=1, stdout=""))
        self.assertIn("更新失败。请检查网络后重试。原节目源仍可使用。", plain(h.screen))
        h.press("Y")
        self.assertEqual(len(h.async_calls), 3,
                         "P9: manual failure left the shared busy flag set")


class TestSearchReachabilityUXA(AuditTestCase):
    """UX-A: search first in the START menu, and the last query is remembered."""

    def test_search_is_the_first_menu_item_and_a_opens_search(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START")
        texts = plain(h.screen).splitlines()
        menu = [t for t in texts if t in MENU_LABELS]
        self.assertEqual(menu, MENU_LABELS, "UX-A: menu order should put 搜索频道 first")
        h.press("A")  # one press from the first item = search
        text = plain(h.screen)
        self.assertIn("搜索频道", text)
        self.assertIn("输入英文或拼音", text)
        self.assertIn("拼音可输入全拼", text, "the search keyboard should still be shown")

    def test_retro_menu_also_lists_search_first(self):
        h = self.boot(SEARCH_PL, settings={**FAST, "theme": "mono"},
                      preload_script=BITMAP_RECORDER)
        h.press("START")
        joined = "\n".join(bitmap_texts(h))
        positions = [joined.find(label) for label in MENU_LABELS]
        self.assertTrue(all(p >= 0 for p in positions),
                        "retro menu is missing an item: %r" % joined[-500:])
        self.assertEqual(positions, sorted(positions),
                         "UX-A: retro menu should put 搜索频道 first")
        h.press("A")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("搜索频道", joined)
        self.assertIn("输入英文或拼音", joined)

    def _type_cq(self, h):
        # keyboard starts at a (row 1, col 1): c is RIGHT 2, q is row 2 col 5.
        h.press("RIGHT", 2); h.press("A")
        h.press("DOWN"); h.press("RIGHT", 4); h.press("A")

    def test_last_query_reopens_with_results_and_survives_restart(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START"); h.press("A")
        self._type_cq(h)
        self.assertIn("找到 1 个频道", plain(h.screen))
        h.press("START")
        self.assertIn("搜索结果 — cq", plain(h.screen))
        self.assertIn("重庆卫视", plain(h.screen))
        self.assertEqual((h.read_home("search_last.txt") or "").strip(), "cq",
                         "the submitted query should be remembered in HOME")
        h.press("B")  # results -> keyboard
        h.press("B")  # keyboard -> list
        self.assertOnList(h)
        # Reopening search prefills cq and shows its results straight away.
        h.press("START"); h.press("A")
        text = plain(h.screen)
        self.assertIn("搜索结果 — cq", text)
        self.assertIn("重庆卫视", text)
        h.press("B")
        self.assertIn("搜索频道", plain(h.screen), "B from results should return to the keyboard")
        self.assertIn("拼音可输入全拼", plain(h.screen))
        h.press("B")
        self.assertOnList(h)
        # ... including after a restart (same HOME).
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        h2.press("START"); h2.press("A")
        text2 = plain(h2.screen)
        self.assertIn("搜索结果 — cq", text2)
        self.assertIn("重庆卫视", text2)
        h2.press("A")  # the remembered results are still playable
        self.assertEqual(h2.last_load, "http://example.test/cq/1.m3u8")

    def test_keyboard_still_edits_after_reopening_the_last_query(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START"); h.press("A")
        self._type_cq(h)
        h.press("START")
        self.assertIn("搜索结果 — cq", plain(h.screen))
        h.press("B")  # back to the prefilled keyboard
        self.assertIn("cq", plain(h.screen))
        # Backspace once -> "c"; the live count updates and a new key appends normally.
        h.press("X")  # X is the backspace key here
        self.assertIn("找到 2 个频道", plain(h.screen))
        # the cursor stayed on the q key (row 2 col 7); move to c (row 1 col 3).
        h.press("UP"); h.press("LEFT", 4); h.press("A")  # type c -> "cc"
        self.assertIn("找到 1 个频道", plain(h.screen))

    def test_clearing_the_query_forgets_it_and_search_reopens_on_the_keyboard(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START"); h.press("A")
        self._type_cq(h)
        h.press("START")
        h.press("B")  # results -> keyboard
        h.press("SELECT")  # clear the text
        h.press("B")  # close search with an empty query
        self.assertOnList(h)
        self.assertEqual((h.read_home("search_last.txt") or "").strip(), "")
        h.press("START"); h.press("A")
        text = plain(h.screen)
        self.assertNotIn("搜索结果", text)
        self.assertIn("输入英文或拼音", text, "the keyboard should reopen with no query")

    def test_closing_a_typed_query_without_submitting_still_remembers_it(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START"); h.press("A")
        self._type_cq(h)
        h.press("B")  # close from the keyboard without pressing START
        self.assertOnList(h)
        self.assertEqual((h.read_home("search_last.txt") or "").strip(), "cq")
        h.press("START"); h.press("A")
        self.assertIn("搜索结果 — cq", plain(h.screen))
        self.assertIn("重庆卫视", plain(h.screen))


if __name__ == "__main__":
    unittest.main()
