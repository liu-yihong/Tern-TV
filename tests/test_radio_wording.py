# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-8 UI/radio fixes: V4 pause/buffering in place + level bars, V5 radio
wording everywhere, V6 DOS 386 real-list wipe, V7 UTF-8 metadata guard,
V8 easy vid=no, and hygiene (no Python-repr metadata, cached whats_new).

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_radio_wording -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines, m3u  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_audit7_ui import screen_row_black  # noqa: E402
from test_section5_features import VERSION, _update_info  # noqa: E402
from test_radio_mode_ui import (  # noqa: E402
    ACCEPTANCE, ACCEPT_STATION, ACCEPT_URL, MULTI_RADIO, RADIO_SOURCE, RETRO, SINGLE_RADIO,
    WAITING, boot_radio, boot_tv, compact, footer_pairs, play, redraw_retro, set_meta,
    stats_box_height,
)

NOTES_FILES = {"VERSION": VERSION, ".selfupdate/update.json": _update_info()}
WATCH_DAY = "2026-12-20"
WATCH_FILE = "date=" + WATCH_DAY + "\nseconds=2880\n"
ENV_TODAY = {"TERN_TODAY": WATCH_DAY}
BAR_XS = (460, 476, 492, 508, 524, 540, 556)


def band_shapes(h):
    return [s for s in ass_items(h.screen)
            if s["shape"] and s["w"] == 8 and int(s["y1"]) == 620 and int(s["x0"]) in BAR_XS]


def bar_heights(h):
    return [int(s["y1"] - s["y0"]) for s in band_shapes(h)]


def bar_colours(h):
    return [s["rgb"] for s in band_shapes(h)]


def open_quit_dialog(h):
    h.press("START"); h.press("DOWN", 5); h.press("A")


def open_about(h):
    h.press("START"); h.press("DOWN", 4); h.press("A")


def open_maint(h):
    h.press("START"); h.press("DOWN", 3); h.press("A")
    h.press("R1", 3)


def confirm_quit(h):
    open_quit_dialog(h)
    h.press("RIGHT"); h.press("A")


def hide_first_address_modern(h):
    h.press("X")        # line picker
    h.press("SELECT")   # 隐藏地址 confirm
    h.press("RIGHT")    # focus 隐藏
    h.press("A")        # confirm


# ============================================================ V4 in-place ======
class TestRadioPauseBuffering(AuditTestCase):
    def test_modern_paused_swaps_on_air_in_place_and_bars_go_flat_dim(self):
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        play(h)
        api = test_api(h)
        self.assertIn("● ON AIR", plain(h.screen))
        active = bar_heights(h)
        self.assertEqual(len(active), 7)
        self.assertGreater(len(set(active)), 1, "active level bars should not be flat")
        self.assertTrue(all(c == (156, 215, 255) for c in bar_colours(h)), "active bars must use the accent colour")
        h.advance(1.05)
        api.draw_play_overlay()
        self.assertNotEqual(bar_heights(h), active, "level bars should step once per second while playing")

        h.press("A")  # pause
        self.assertTrue(bool(api.state.paused))
        text = plain(h.screen)
        self.assertIn("Ⅱ 已暂停", text, "ON AIR must be replaced in place by Ⅱ 已暂停")
        self.assertNotIn("● ON AIR", text)
        self.assertIn("电台一", text, "paused state must not cover the station name")
        self.assertEqual(sum(1 for l in text.splitlines() if "已暂停" in l), 1,
                         "radio pause must not add a second centered 已暂停 card")
        self.assertIn(("A", "继续"), footer_pairs(h))
        self.assertEqual(bar_heights(h), [8] * 7, "paused level bars must be flat")
        self.assertTrue(all(c == (170, 184, 194) for c in bar_colours(h)), "paused bars must be dim")
        self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 282 and s["y0"] == 286],
                         "paused card shape must not be drawn in radio mode")
        h.press("A")  # resume
        self.assertFalse(bool(api.state.paused))
        text = plain(h.screen)
        self.assertIn("● ON AIR", text)
        self.assertNotIn("Ⅱ 已暂停", text)
        self.assertIn(("A", "暂停"), footer_pairs(h))
        self.assertGreater(len(set(bar_heights(h))), 1, "resumed bars should animate again")
        h.cleanup()

    def test_retro_paused_swaps_on_air_in_place_and_bars_go_flat(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = boot_radio(self, theme, playlist=SINGLE_RADIO, source_name="radio-single.m3u")
                play(h)
                api = test_api(h)
                active = bar_heights(h)
                self.assertEqual(len(active), 7)
                self.assertGreater(len(set(active)), 1, "%s: active retro bars should not be flat" % theme)
                h.advance(1.05)
                api.draw_play_overlay()
                self.assertNotEqual(bar_heights(h), active, "%s: retro bars should step per second" % theme)
                h.press("A")
                text = plain(h.screen)
                self.assertIn("Ⅱ 已暂停", text, "%s: retro ON AIR not swapped in place" % theme)
                self.assertNotIn("● ON AIR", text)
                self.assertIn("电台一", text, "%s: retro paused state covered the station" % theme)
                self.assertEqual(sum(1 for l in text.splitlines() if "已暂停" in l), 1,
                                 "%s: retro radio paused card should be gone" % theme)
                self.assertEqual(bar_heights(h), [8] * 7, "%s: retro paused bars must be flat" % theme)
                self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 282 and s["y0"] == 286],
                                 "%s: retro paused card shape must not be drawn in radio mode" % theme)
                self.assertIn("A继续", compact(text), "%s: retro paused hint should say A 继续" % theme)
                h.press("A")
                self.assertIn("● ON AIR", plain(h.screen))
                self.assertIn("A暂停", compact(plain(h.screen)))
                self.assertGreater(len(set(bar_heights(h))), 1)
                h.cleanup()

    def test_modern_single_address_buffering_is_in_place(self):
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        play(h)
        api = test_api(h)
        h.set_prop("paused-for-cache", True)
        h.advance(1.1)
        text = plain(h.screen)
        self.assertIn("● 缓冲中", text, "buffering must swap ON AIR in place")
        self.assertNotIn("● ON AIR", text)
        self.assertIn("电台一", text, "single-address buffering must not cover the station")
        self.assertNotIn("网络较慢，正在缓冲", text, "single-address radio should not show the buffering card")
        self.assertNotIn("正在等待信号恢复", text)
        self.assertNotIn("线路", text)
        self.assertEqual(bar_heights(h), [8] * 7, "buffering level bars must be flat")
        self.assertTrue(all(c == (170, 184, 194) for c in bar_colours(h)), "buffering bars must be dim")
        self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 202 and s["y0"] == 286],
                         "single-address buffering card must not be drawn")
        self.assertIn(("B", "返回列表"), footer_pairs(h), "hints stay on top during in-place buffering")
        h.set_prop("paused-for-cache", False)
        h.advance(0.3)
        api.draw_play_overlay()
        text = plain(h.screen)
        self.assertIn("● ON AIR", text)
        self.assertNotIn("● 缓冲中", text)
        self.assertGreater(len(set(bar_heights(h))), 1, "bars should animate after buffering recovers")
        h.cleanup()

    def test_retro_single_address_buffering_is_in_place(self):
        h = boot_radio(self, "amber", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        play(h)
        api = test_api(h)
        h.set_prop("paused-for-cache", True)
        h.advance(1.1)
        text = plain(h.screen)
        self.assertIn("● 缓冲中", text)
        self.assertNotIn("● ON AIR", text)
        self.assertIn("电台一", text)
        self.assertNotIn("网络较慢，正在缓冲", text)
        self.assertNotIn("正在等待信号恢复", text)
        self.assertEqual(bar_heights(h), [8] * 7)
        self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 202 and s["y0"] == 286])
        self.assertIn("\\fnUnifont", h.screen)
        h.set_prop("paused-for-cache", False)
        h.advance(0.3)
        api.draw_play_overlay()
        self.assertIn("● ON AIR", plain(h.screen))
        self.assertGreater(len(set(bar_heights(h))), 1)
        h.cleanup()

    def test_multi_address_buffering_keeps_swap_card_and_shows_buffering_status(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_radio(self, theme, playlist=MULTI_RADIO, source_name="radio-multi.m3u")
                play(h)
                h.set_prop("paused-for-cache", True)
                h.advance(1.1)
                text = plain(h.screen)
                self.assertIn("● 缓冲中", text, "%s: multi-address buffering status missing" % theme)
                self.assertNotIn("● ON AIR", text)
                self.assertIn("网络较慢，正在缓冲", text,
                              "%s: multi-address card must stay to offer a swap" % theme)
                self.assertRegex(text, r"(\d+) 秒后自动换到地址 2")
                self.assertIn("现在换地址", text)
                self.assertNotIn("线路", text)
                self.assertNotIn("换线", text)
                self.assertEqual(bar_heights(h), [8] * 7, "%s: buffering bars must be flat" % theme)
                self.assertTrue([s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 202 and s["y0"] == 286],
                                "%s: multi-address swap card shape missing" % theme)
                h.cleanup()

    def test_radio_info_card_moves_clear_of_on_air_modern_and_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                play(h)
                h.press("SELECT")  # hints + info
                self.assertIn("电台信息", plain(h.screen))
                self.assertIn("● ON AIR", plain(h.screen), "%s: info card must not cover ON AIR" % theme)
                shapes = [s for s in ass_items(h.screen) if s["shape"]]
                cards = [s for s in shapes if s["x0"] == 24 and s["w"] >= 400 and s["y1"] - s["y0"] > 100]
                self.assertTrue(cards, "%s: radio info card not found at the lower-left x=24" % theme)
                card = max(cards, key=lambda s: s["y1"] - s["y0"])
                self.assertEqual(int(card["y1"] - card["y0"]), 186, "%s: radio info card height changed (AUDIT-11 Y2)" % theme)
                self.assertGreaterEqual(int(card["y0"]), 100, "%s: card is not moved down from the top row" % theme)
                self.assertLessEqual(int(card["y1"]), 704, "%s: card overlaps the hint panel" % theme)
                self.assertLessEqual(int(card["x1"]), 500, "%s: card reaches the centered station title" % theme)
                self.assertFalse([s for s in shapes if s["x0"] == 598 and s["y0"] == 24],
                                 "%s: radio card still uses the TV top-right position" % theme)
                # No shape other than the full-screen background covers the ON AIR anchor (x=960,y=76).
                covering = [s for s in shapes
                            if s["x0"] <= 960 <= s["x1"] and s["y0"] <= 76 <= s["y1"]
                            and not (s["x0"] == 0 and s["y0"] == 0 and s["w"] == 1024 and s["h"] == 768)]
                self.assertFalse(covering, "%s: info card/overlay covers ON AIR at (960,76): %r" % (theme, covering[:3]))
                h.cleanup()


# ============================================================ V5 wording ======
class TestRadioWordingV5(AuditTestCase):
    def test_list_footer_x_address_in_radio_and_x_line_in_tv(self):
        h = boot_radio(self, "modern")
        pairs = footer_pairs(h)
        self.assertIn(("X", "地址"), pairs, "radio list footer must say X 地址")
        self.assertNotIn(("X", "线路"), pairs)
        h.cleanup()
        h = boot_radio(self, "amber")
        texts = bitmap_texts(h)
        self.assertTrue(any("A 收听 X 地址 Y 收藏" in t for t in texts), texts[-6:])
        self.assertFalse(any("X 线路" in t and "A 收听" in t for t in texts))
        h.cleanup()
        h = boot_tv(self, "modern")
        pairs = footer_pairs(h)
        self.assertIn(("X", "线路"), pairs, "TV list footer must keep X 线路")
        self.assertNotIn(("X", "地址"), pairs)
        h.cleanup()
        h = boot_tv(self, "amber")
        self.assertTrue(any("A 播放 X 线路 Y 收藏" in t for t in bitmap_texts(h)))
        h.cleanup()

    def test_radio_line_picker_modern_says_address_speed_and_listen(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        h.press("X")
        text = plain(h.screen)
        for needle in ("播放地址 — 电台一", "2 个地址", "地址 1", "地址 2"):
            self.assertIn(needle, text, "radio picker missing %r" % needle)
        for old in ("线路选择", "条线路", "线路 1", "线路 2"):
            self.assertNotIn(old, text, "radio picker still says %r" % old)
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [
            ("↑↓", "选择"), ("L1/R1", "翻页"), ("Y", "测速"),
            ("SELECT", "隐藏地址"), ("A", "收听此地址"), ("B", "返回"),
        ])
        for old in ("测线", "隐藏线路", "播放此线路"):
            self.assertNotIn(old, text, "radio picker footer still says %r" % old)
        h.cleanup()

    def test_radio_line_picker_retro_says_address_speed_and_listen(self):
        h = boot_radio(self, "amber", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        reset_bitmap_texts(h)
        h.press("X")
        texts = bitmap_texts(h)
        joined = "\n".join(texts)
        for needle in ("播放地址 — 电台一", "2 个地址", "地址 1", "地址 2",
                       "A 收听此地址", "Y 测速", "SELECT 隐藏地址", "B 返回", "L1/R1 翻页"):
            self.assertIn(needle, joined, "retro radio picker missing %r: %r" % (needle, texts))
        for old in ("线路选择", "测线", "隐藏线路", "播放此线路", "线路 1", "A 播放"):
            self.assertNotIn(old, joined, "retro radio picker still says %r" % old)
        h.cleanup()

    def test_tv_line_picker_keeps_tv_wording(self):
        h = boot_tv(self, "modern", playlist=MULTILINE_PLAYLIST)
        h.press("X")
        text = plain(h.screen)
        for needle in ("线路选择 — Alpha", "3 条线路", "线路 1"):
            self.assertIn(needle, text)
        for old in ("播放地址", "个地址", "地址 1", "测速", "隐藏地址", "收听此地址"):
            self.assertNotIn(old, text)
        self.assertEqual(footer_pairs(h), [
            ("↑↓", "选择"), ("L1/R1", "翻页"), ("Y", "测线"),
            ("SELECT", "隐藏线路"), ("A", "播放此线路"), ("B", "返回"),
        ])
        h.cleanup()

    def test_radio_quit_dialog_says_listened_and_continue_listening(self):
        h = self.boot(ACCEPTANCE, settings=FAST, source_name=RADIO_SOURCE,
                      env=ENV_TODAY, home_files={"watch_time.txt": WATCH_FILE})
        open_quit_dialog(h)
        text = plain(h.screen)
        self.assertIn("今天听了 48 分钟", text)
        self.assertIn("继续听", text)
        self.assertNotIn("今天看了", text)
        self.assertNotIn("继续看", text)
        h.cleanup()

        h = self.boot(ACCEPTANCE, settings=FAST, source_name=RADIO_SOURCE, env=ENV_TODAY,
                      home_files={"watch_time.txt": "date=" + WATCH_DAY + "\nseconds=10\n"})
        open_quit_dialog(h)
        self.assertIn("今天听了不到 1 分钟", plain(h.screen))
        h.cleanup()

        # Control: TV keeps 看了 / 继续看.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env=ENV_TODAY,
                      home_files={"watch_time.txt": WATCH_FILE})
        open_quit_dialog(h)
        text = plain(h.screen)
        self.assertIn("今天看了 48 分钟", text)
        self.assertIn("继续看", text)
        self.assertNotIn("今天听了", text)
        self.assertNotIn("继续听", text)
        h.cleanup()

        # Retro bitmap quit dialog uses the same radio wording.
        h = self.boot(ACCEPTANCE, settings=dict(FAST, theme="amber"), source_name=RADIO_SOURCE,
                      env=ENV_TODAY, home_files={"watch_time.txt": WATCH_FILE},
                      preload_script=BITMAP_RECORDER)
        reset_bitmap_texts(h)
        open_quit_dialog(h)
        texts = bitmap_texts(h)
        self.assertIn("今天听了 48 分钟", texts)
        self.assertIn("继续听", texts)
        self.assertNotIn("今天看了 48 分钟", texts)
        h.cleanup()

    def test_about_overview_says_listening_in_radio_and_watching_in_tv(self):
        h = self.boot(ACCEPTANCE, settings=FAST, source_name=RADIO_SOURCE, env=ENV_TODAY,
                      home_files={"watch_time.txt": WATCH_FILE})
        open_about(h)
        text = plain(h.screen)
        self.assertIn("收听: 今天 48 分 · 本周 48 分", text)
        self.assertNotIn("观看:", text)
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env=ENV_TODAY,
                      home_files={"watch_time.txt": WATCH_FILE})
        open_about(h)
        text = plain(h.screen)
        self.assertIn("观看: 今天 48 分 · 本周 48 分", text)
        self.assertNotIn("收听:", text)
        h.cleanup()
        h = self.boot(ACCEPTANCE, settings=dict(FAST, theme="amber"), source_name=RADIO_SOURCE,
                      env=ENV_TODAY, home_files={"watch_time.txt": WATCH_FILE},
                      preload_script=BITMAP_RECORDER)
        open_about(h)
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("收听: 今天 48 分 · 本周 48 分", joined)
        self.assertNotIn("观看:", joined)
        h.cleanup()

    def test_radio_settings_maintenance_and_hidden_address_screen_modern(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        open_maint(h)
        text = plain(h.screen)
        self.assertIn("已隐藏地址", text)
        self.assertIn("清除记忆地址", text)
        self.assertIn("下次播放会从第 1 个地址开始。", text)
        self.assertNotIn("已隐藏线路", text)
        self.assertNotIn("清除记忆线路", text)
        h.press("DOWN", 4)  # row 5 = 已隐藏地址
        h.press("A")
        text = plain(h.screen)
        self.assertIn("已隐藏地址", text)
        self.assertIn("0 个", text)
        self.assertIn("没有已隐藏的地址", text)
        self.assertNotIn("已隐藏线路", text)
        self.assertNotIn("没有已隐藏的线路", text)
        h.press("B")
        self.assertIsNotNone(test_api(h).state.settings)
        h.press("UP", 4)  # back to row 1 清除记忆地址
        h.press("A")
        text = plain(h.screen)
        self.assertIn("清除所有记忆地址？", text)
        self.assertIn("下次播放会从第 1 个地址开始。", text)
        self.assertNotIn("记忆线路", text)
        h.press("B")
        h.cleanup()

    def test_radio_settings_hidden_address_screen_retro(self):
        h = boot_radio(self, "amber", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        open_maint(h)
        reset_bitmap_texts(h)
        h.press("DOWN", 4)
        h.press("A")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("已隐藏地址", joined)
        self.assertIn("0 个", joined)
        self.assertIn("没有已隐藏的地址", joined)
        self.assertNotIn("已隐藏线路", joined)
        self.assertNotIn("没有已隐藏的线路", joined)
        h.cleanup()

    def test_radio_hide_address_confirm_toast_restore_flow_modern(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        h.press("X")
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("隐藏 电台一 的地址 1？", text)
        self.assertIn("不会自动换到这条地址", text)
        self.assertIn("已隐藏地址 恢复", text)
        self.assertNotIn("这条线路", text)
        self.assertNotIn("已隐藏线路", text)
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("已隐藏地址 1，还剩 1 个", text)
        self.assertIn("2 个地址 · 已隐藏 1", text)
        self.assertIn("地址 1", text)
        self.assertNotIn("线路", text)
        h.press("B")  # close picker -> list
        self.assertIn("1 个播放地址", plain(h.screen))
        # maintenance row now reports 1 个; hidden screen lists and restores it
        open_maint(h)
        text = plain(h.screen)
        self.assertIn("已隐藏地址", text)
        self.assertIn("1 个", text)
        h.press("DOWN", 4); h.press("A")
        text = plain(h.screen)
        self.assertIn("已隐藏地址", text)
        self.assertIn("1 个", text)
        self.assertNotIn("没有已隐藏的地址", text)
        h.press("A")  # restore
        self.assertTrue(str(test_api(h).state.settingsMsg).startswith("已恢复地址："),
                        "restore message must say 已恢复地址：, got %r" % test_api(h).state.settingsMsg)
        h.press("B"); h.press("B"); h.press("B")  # hidden screen -> settings -> menu -> list
        self.assertIn("2 个播放地址", plain(h.screen))
        h.cleanup()

    def test_radio_hide_address_retro_toast_and_confirm_wording(self):
        h = boot_radio(self, "amber", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        reset_bitmap_texts(h)
        h.press("X"); h.press("SELECT")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("隐藏 电台一 的地址 1？", joined)
        self.assertIn("这条地址", joined)
        self.assertIn("已隐藏地址 恢复", joined)
        reset_bitmap_texts(h)
        h.press("RIGHT"); h.press("A")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("已隐藏地址 1，还剩 1 个", joined)
        self.assertIn("2 个地址 · 已隐藏 1", joined)
        self.assertNotIn("线路", joined)
        h.cleanup()

    def test_radio_empty_state_after_hiding_every_address_uses_address_maintenance_copy(self):
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        hide_first_address_modern(h)       # the only address -> list becomes empty
        self.assertIsNone(test_api(h).state.picker)
        text = plain(h.screen)
        self.assertIn("已隐藏地址 1，还剩 0 个", text)
        self.assertIn("所有播放地址已隐藏。按 START → 设置 → 维护 恢复。", text)
        self.assertNotIn("所有线路已隐藏", text)
        h.cleanup()

        # TV control keeps 所有线路已隐藏 wording.
        h = boot_tv(self, "modern", playlist=m3u([("独行", "测试", "http://example.test/only.m3u8")]))
        h.press("X"); h.press("SELECT"); h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("所有线路已隐藏", text)
        self.assertNotIn("所有播放地址已隐藏", text)
        h.cleanup()

    def test_radio_switch_address_messages_use_address_language(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        play(h)
        h.press("RIGHT")  # switch to address 2
        h.advance(0.1)
        text = plain(h.screen)
        self.assertIn("地址 2/2", text, "radio address switch message must say 地址: %r" % text[:300])
        self.assertNotIn("线路", text)
        h.cleanup()
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        play(h)
        h.press("RIGHT")  # only one address -> toast
        h.advance(0.1)
        text = plain(h.screen)
        self.assertIn("这个电台只有 1 个地址", text)
        self.assertNotIn("这个频道只有 1 条线路", text)
        h.cleanup()


# ========================================================== V6 real-list wipe ==
class TestDosRealListWipe(AuditTestCase):
    def test_dos386_goodbye_wipes_captured_real_radio_list_not_fake(self):
        h = self.boot(ACCEPTANCE, settings=dict(FAST, theme="dos386", boot_anim="off"),
                      source_name=RADIO_SOURCE, env={"TERN_HOUR": "20"})
        raw_list = h.frame_path.read_bytes()
        # The old hard-coded preview, rendered via a standalone fallback BootSeq.
        fake_path = HERE / ".tmp" / "audit8_fake_dos_list.raw"
        fake_path.parent.mkdir(exist_ok=True)
        h.execute("_FB = require('bootseq').new({ Bitmap = require('bitmap'), Mascot = require('mascot') })")
        h.eval("_FB.draw_quit('dos386', {saved=true, bye='晚安'}, 0):present(%s, 55)" % h._lua_quote(str(fake_path).replace("\\", "/")))
        fake = fake_path.read_bytes()
        self.assertNotEqual(raw_list, fake, "fixture: real radio list frame is not the fake preview")

        confirm_quit(h)
        api = test_api(h)
        self.assertTrue(bool(api.state.goodbye))
        raw0 = h.frame_path.read_bytes()
        self.assertEqual(raw0, raw_list,
                         "DOS 386 goodbye t=0 must be the captured real radio list (tabs/header/footer/rows), not 频道 01..15")
        self.assertNotEqual(raw0, fake)
        h.advance(0.1)
        raw1 = h.frame_path.read_bytes()
        self.assertNotEqual(raw1, raw0, "the black wipe must advance")
        for y in (0, 50, 100, 150, 200, 240):
            self.assertTrue(screen_row_black(raw1, y), "screen row %d should be black during the wipe" % y)
        self.assertEqual(raw1[600 * 1024 * 4:], raw_list[600 * 1024 * 4:],
                         "rows below the wipe must still be the captured real radio list")
        h.cleanup()

    def test_dos_capture_tracks_the_latest_scrolled_list_not_the_boot_frame(self):
        h = self.boot(ACCEPTANCE, settings=dict(FAST, theme="dos386", boot_anim="off"),
                      source_name=RADIO_SOURCE, env={"TERN_HOUR": "20"})
        boot_raw = h.frame_path.read_bytes()
        h.press("DOWN")  # select row 2; list redraws and capture updates
        scrolled = h.frame_path.read_bytes()
        self.assertNotEqual(scrolled, boot_raw, "fixture: moving the selection should change the list frame")
        confirm_quit(h)
        raw0 = h.frame_path.read_bytes()
        self.assertEqual(raw0, scrolled, "DOS goodbye must wipe the latest real list frame")
        self.assertNotEqual(raw0, boot_raw)
        h.advance(0.1)
        raw1 = h.frame_path.read_bytes()
        self.assertTrue(screen_row_black(raw1, 100))
        self.assertEqual(raw1[600 * 1024 * 4:], scrolled[600 * 1024 * 4:])
        h.cleanup()


# ======================================================= V7 UTF-8 + hygiene ====
UTF8_MATRIX = r'''
(function()
  local U = require('util'); local c = string.char
  return {
    ascii = U.is_valid_utf8('Hello 123'),
    chinese = U.is_valid_utf8('中文电台'),
    emoji = U.is_valid_utf8('Music 🎵'),
    mixed = U.is_valid_utf8('A中🎵'),
    empty = U.is_valid_utf8(''),
    f4max = U.is_valid_utf8(c(0xF4, 0x8F, 0xBF, 0xBF)),
    ed9f = U.is_valid_utf8(c(0xED, 0x9F, 0xBF)),
    lone = U.is_valid_utf8(c(0x80)),
    trunc2 = U.is_valid_utf8(c(0xC2)),
    trunc3 = U.is_valid_utf8(c(0xE4, 0xB8)),
    trunc4 = U.is_valid_utf8(c(0xF0, 0x9F, 0x8E)),
    overlong2 = U.is_valid_utf8(c(0xC0, 0xAF)),
    overlong3 = U.is_valid_utf8(c(0xE0, 0x80, 0xAF)),
    overlong4 = U.is_valid_utf8(c(0xF0, 0x80, 0x80, 0xAF)),
    c1 = U.is_valid_utf8(c(0xC1, 0xBF)),
    surrogate = U.is_valid_utf8(c(0xED, 0xA0, 0x80)),
    max_plus1 = U.is_valid_utf8(c(0xF4, 0x90, 0x80, 0x80)),
    badcont = U.is_valid_utf8(c(0xE4, 0x41, 0xAD)),
    ff = U.is_valid_utf8(c(0xFF)),
    gbk = U.is_valid_utf8(c(0xD6, 0xD0, 0xCE, 0xC4)),
  }
end)()
'''


class TestUtf8Guards(AuditTestCase):
    def test_util_is_valid_utf8_matrix(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval(UTF8_MATRIX))
        for k in ("ascii", "chinese", "emoji", "mixed", "empty", "f4max", "ed9f"):
            self.assertTrue(bool(out[k]), "valid UTF-8 rejected: %s" % k)
        for k in ("lone", "trunc2", "trunc3", "trunc4", "overlong2", "overlong3", "overlong4",
                  "c1", "surrogate", "max_plus1", "badcont", "ff", "gbk"):
            self.assertFalse(bool(out[k]), "invalid UTF-8 accepted: %s" % k)
        h.cleanup()

    def test_invalid_utf8_icy_metadata_waits_and_logs_once_then_valid_title_works(self):
        h = self.boot(ACCEPTANCE, settings=FAST, source_name=RADIO_SOURCE)
        play(h)
        # GBK bytes for 中文 (D6 D0 CE C4): raw ICY title, invalid UTF-8.
        h.execute("mp.set_property('metadata', {['icy-title']=string.char(0xD6,0xD0,0xCE,0xC4)})")
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(WAITING, text, "invalid UTF-8 must fall back to the waiting text")
        self.assertIn("电台直播", text)
        self.assertEqual(text.count("中文"), 1, "GBK bytes must not be shown as mojibake (station name only)")
        logs = h.logs
        self.assertEqual(logs.count("invalid UTF-8"), 1, "one invalid-UTF-8 log line expected: %r" % logs[-500:])
        self.assertIn(ACCEPT_STATION, logs)
        # Another invalid refresh for the same station must not log again.
        h.advance(1.05)
        self.assertEqual(h.logs.count("invalid UTF-8"), 1)
        # Invalid media-title too: still one log for this station.
        h.execute("mp.set_property('metadata', {})")
        h.execute("mp.set_property('media-title', string.char(0xD6,0xD0,0xCE,0xC4))")
        h.advance(1.05)
        self.assertIn(WAITING, plain(h.screen))
        self.assertEqual(h.logs.count("invalid UTF-8"), 1)
        # Valid Chinese + emoji passes through unchanged.
        set_meta(h, {"icy-title": "中文歌曲 🎵"})
        text = plain(h.screen)
        self.assertIn("中文歌曲 🎵", text)
        self.assertNotIn(WAITING, text)
        self.assertEqual(plain(h.screen).count("中文歌曲 🎵"), 1)
        self.assertEqual(h.logs.count("invalid UTF-8"), 1)
        h.cleanup()

    def test_invalid_media_title_and_once_per_station_logging(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        play(h)
        h.execute("mp.set_property('media-title', string.char(0xE4,0xB8))")  # truncated 中
        h.advance(1.05)
        self.assertIn(WAITING, plain(h.screen))
        self.assertEqual(h.logs.count("invalid UTF-8"), 1)
        self.assertIn("电台一", h.logs)
        h.press("B"); h.advance(0.3)  # stop -> list
        h.press("DOWN"); h.press("A"); h.finish_load(); h.advance(0.2)  # second station
        self.assertIn("电台二", plain(h.screen))
        h.execute("mp.set_property('media-title', string.char(0xD6,0xD0,0xCE,0xC4))")
        h.advance(1.05)
        self.assertIn(WAITING, plain(h.screen))
        self.assertEqual(h.logs.count("invalid UTF-8"), 2, "a second station logs once more")
        self.assertIn("电台二", h.logs)
        h.advance(1.05)
        h.execute("mp.set_property('metadata', {['icy-title']=string.char(0xD6,0xD0,0xCE,0xC4)})")
        h.advance(1.05)
        self.assertEqual(h.logs.count("invalid UTF-8"), 2, "same station must not log twice")
        self.assertIn(WAITING, plain(h.screen))
        h.cleanup()

    def test_python_dict_metadata_repr_branch_is_gone(self):
        h = self.boot(ACCEPTANCE, settings=FAST, source_name=RADIO_SOURCE)
        play(h)
        # Literal Python dict -> Lupa userdata, not a Lua metadata table: ignored.
        h.set_prop("metadata", {"icy-title": "Python Repr Song"})
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(WAITING, text)
        self.assertNotIn("Python Repr Song", text)
        src = (HERE.parent / "src" / "overlays.lua").read_text(encoding="utf-8")
        self.assertNotIn("tostring(m):gmatch", src, "Python-repr metadata parsing must be removed")
        self.assertNotIn("Python/harness dict userdata", src)
        h.cleanup()


# ====================================================== hygiene + V8 vid ======
class TestWhatsNewCacheAndVid(AuditTestCase):
    def _count_whats_new(self, h):
        h.execute("(function() _WN=0; local api=require('testapi').get(); local su=api.SelfUpdate; local o=su.whats_new; su.whats_new=function(...) _WN=_WN+1; return o(...) end end)()")

    def _count(self, h):
        return int(h.eval("_WN"))

    def test_whats_new_cached_once_per_about_open_modern(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=NOTES_FILES)
        self._count_whats_new(h)
        open_about(h)
        self.assertEqual(self._count(h), 1, "opening About should probe whats_new exactly once")
        self.assertIn("查看更新内容：Y", plain(h.screen))
        h.eval("(function() local api=require('testapi').get(); api.render(); api.render(); api.render() end)()")
        h.press("R1"); h.press("L1")
        h.press("R1"); h.press("L1")
        self.assertEqual(self._count(h), 1, "redraws/tab switches must reuse the cached whats_new")
        self.assertIn("查看更新内容：Y", plain(h.screen), "cached notes must still show the Y row")
        h.press("B"); h.press("B")  # About -> menu -> list
        open_about(h)
        self.assertEqual(self._count(h), 2, "a new About visit probes once again")
        h.cleanup()

    def test_whats_new_cached_once_per_about_open_retro(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme="amber"),
                      home_files=NOTES_FILES, preload_script=BITMAP_RECORDER)
        self._count_whats_new(h)
        open_about(h)
        self.assertEqual(self._count(h), 1, "retro About opening should probe whats_new exactly once")
        self.assertIn("查看更新内容：Y", "\n".join(bitmap_texts(h)))
        reset_bitmap_texts(h)
        h.eval("(function() local api=require('testapi').get(); api.render(); api.render(); end)()")
        h.press("R1"); h.press("L1")
        joined = "\n".join(bitmap_texts(h))
        self.assertEqual(self._count(h), 1, "retro redraws/tab switches must reuse the cached whats_new")
        self.assertIn("查看更新内容：Y", joined)
        self.assertIn("Y 查看更新内容", joined, "retro footer Y hint must still show")
        h.press("B"); h.press("B")  # About -> menu -> list
        open_about(h)
        self.assertEqual(self._count(h), 2, "a new retro About visit probes once again")
        h.cleanup()

    def test_radio_sets_vid_no_and_tv_keeps_auto(self):
        h = boot_radio(self, "modern")
        self.assertTrue(bool(test_api(h).state.radioMode))
        self.assertEqual(h.get_prop("vid"), "no", "radio source must set vid=no even before playback")
        play(h)
        self.assertEqual(h.get_prop("vid"), "no", "radio playback must keep vid=no")
        self.assertFalse(bool(h.get_prop("mute")), "vid=no must not mute radio audio")
        h.cleanup()
        h = boot_tv(self, "modern")
        self.assertEqual(h.get_prop("vid"), "auto", "TV must keep vid=auto")
        play(h)
        self.assertEqual(h.get_prop("vid"), "auto")
        h.cleanup()
        # TV listen-only still sets vid=no as before.
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, listen_only="1"))
        play(h)
        self.assertEqual(h.get_prop("vid"), "no", "listen_only TV keeps vid=no")
        h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
