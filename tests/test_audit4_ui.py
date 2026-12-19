# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-4 low UI regressions for Tern TV (task-2): UX-M, UX-N, UX-O, UX-P, UX-Q, UX-R, UX-S.

Drives the real src/tv.lua through the LuaJIT/mpv-stub harness.  Retro bitmap
frames are inspected through BITMAP_RECORDER and FONT_RECORDER; modern/retro
playback overlays are inspected through the harness ASS overlay.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, m3u, plain, ass_lines  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_audit3 import SPLASH_RECORDER  # noqa: E402
from test_audit3_ui import (  # noqa: E402
    SEARCH_PL, FONT_RECORDER, show_hn_results, bm_width, bm_records,
    mono_name_width, covers, footer_texts,
)
from test_extras import open_settings  # noqa: E402


MONO_NAME_PL = m3u([
    ("睢宁三农", "江苏", ["http://example.test/sn1/1.m3u8", "http://example.test/sn1/2.m3u8"]),
    ("湖南卫视", "江苏", ["http://example.test/hn1/1.m3u8", "http://example.test/hn1/2.m3u8"]),
])

SEARCH_RESULT_NAMES = {
    "湖南卫视", "海南卫视", "河南卫视", "睢宁三农", "睢宁综合",
    "睢宁资讯", "海宁新闻综合", "湖南电视剧",
}

RETRO_THEMES = ("dos386", "amber", "green", "mono")
PLAY_ROW_IDS = ["auto_failover", "timeout", "aspect", "bitrate", "decode",
                "hwdec", "sleep_timer", "volume_level", "listen_only", "sleep_end"]


def settings_rows(h):
    """All SettingsKit rows for all four tabs in the current theme (src/testapi.lua)."""
    sk = test_api(h).SettingsKit
    return {tab: lua_to_py(sk.rows(tab)) for tab in ("play", "list", "appearance", "maint")}


def play_row_ids(h):
    return [str(r["id"]) for r in lua_to_py(test_api(h).SettingsKit.rows("play"))]


# ============================================================== UX-M descriptions ==
class TestUXMSettingsDescriptions(AuditTestCase):
    """UX-M: every settings description is one short retro line (<= 30 chars and
    <= 480 virtual px), including the R3 note on 睡眠结束后; the 10-row play page
    keeps the description clear of the last row."""

    def test_every_settings_description_fits_one_retro_line(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10})
        states = [
            ("software decoder", {}),
            ("hardware decoder", {"hwdec": "rkmpp-copy", "hwdec-current": "rkmpp-copy"}),
        ]
        for state_name, props in states:
            for key, val in props.items():
                h.set_prop(key, val)
            with self.subTest(decoder=state_name):
                tabs = settings_rows(h)
                for tab in ("play", "list", "appearance", "maint"):
                    rows = tabs.get(tab) or []
                    self.assertTrue(rows, "settings tab %s has no rows" % tab)
                    for r in rows:
                        desc = str(r.get("desc") or "")
                        self.assertTrue(desc, "%s/%s has no description" % (tab, r.get("id")))
                        self.assertLessEqual(len(desc), 30,
                                             "UX-M: %s/%s description is %d chars (>30): %r" % (
                                                 tab, r.get("id"), len(desc), desc))
                        for theme in RETRO_THEMES:
                            w = bm_width(h, theme, desc)
                            self.assertLessEqual(w, 480,
                                                 "UX-M: %s/%s description overflows the %s retro line: %d px: %r" % (
                                                     tab, r.get("id"), theme, w, desc))
        h.cleanup()

    def test_sleep_end_description_carries_the_es_bright_screen_note(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        rows = {str(r["id"]): r for r in settings_rows(h)["play"]}
        desc = str(rows["sleep_end"]["desc"])
        self.assertIn("ES", desc, "R3: the sleep_end description must say exit returns to ES")
        self.assertIn("亮屏", desc, "R3: the sleep_end description must say ES turns the screen on")
        self.assertIn("停止", desc)
        self.assertIn("退出", desc)
        self.assertLessEqual(len(desc), 30)
        timer = str(rows["sleep_timer"]["desc"])
        self.assertTrue(timer.startswith("开始播放后计时"))
        self.assertLessEqual(len(timer), 30, "睡眠定时 description must not lose its last char")
        h.cleanup()

    def test_retro_play_descriptions_render_in_full_and_clear_the_10th_row(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10},
                      preload_script=SPLASH_RECORDER)
        rows = settings_rows(h)["play"]
        timer_desc = str(rows[6]["desc"])
        end_desc = str(rows[9]["desc"])
        open_settings(h, "play")
        h.press("DOWN", 6)  # 睡眠定时 (row 7 of 10)
        self.assertIn(timer_desc, bitmap_texts(h), "UX-M: 睡眠定时 description was not drawn in full")
        h.press("DOWN", 3)  # 睡眠结束后 (row 10 of 10)
        self.assertIn(end_desc, bitmap_texts(h), "UX-M: 睡眠结束后 description was not drawn in full")
        # Force one fresh frame for the last row so the recorded fills/text belong
        # exactly to the 10-row play page.
        h.press("UP")  # row 9
        reset_bitmap_texts(h)
        h.execute("_BITMAP_FILLS = {}")
        h.press("DOWN")  # back to row 10 -> final frame
        recs = bm_records(h)
        fills = lua_to_py(h.eval("_BITMAP_FILLS")) or []
        label = [r for r in recs if r["x"] == 16 and r["y"] == 299 and r["s"].startswith("睡眠结束后")]
        self.assertEqual(len(label), 1, "the 10th row label should be at y299: %r" % recs[-12:])
        desc_recs = [r for r in recs if r["s"] == end_desc]
        self.assertEqual(len(desc_recs), 1, "the last-row description record is missing: %r" % recs[-12:])
        desc_y = desc_recs[0]["y"]
        self.assertEqual(desc_recs[0]["x"], 16)
        self.assertGreaterEqual(desc_y, 299 + 16 + 8,
                                "UX-M: description at y%d sits right under / on the 10th row" % desc_y)
        bands = [f for f in fills if int(f.get("x", -1)) == 10 and int(f.get("y", -1)) == 297
                 and int(f.get("w", -1)) == 492 and int(f.get("h", -1)) == 22]
        self.assertTrue(bands, "the 10th-row focus band at y297..318 is missing: %r" % fills)
        self.assertGreater(desc_y, 297 + 22 - 1,
                           "UX-M: description overlaps the selected 10th-row focus band")
        self.assertLessEqual(desc_y + 16, 362, "UX-M: description collides with the footer hint at y362")
        self.assertLessEqual(bm_width(h, "amber", end_desc), 480)
        h.cleanup()


# ============================================================ UX-N mono names =
class TestUXNMonoChannelNames(AuditTestCase):
    """UX-N: in mono every channel name is drawn at the 16 px Unifont fallback
    size, and name_width() measures that same face, in results, list rows, the
    detail panel and the retro line-picker title."""

    def test_mono_name_width_matches_unifont_for_every_name(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "mono", "splash": "0", "timeout": 10})
        for text in ("睢宁三农", "湖南卫视", "CCTV-5", "海宁新闻综合"):
            with self.subTest(text=text):
                self.assertEqual(mono_name_width(h, text), bm_width(h, "amber", text),
                                 "mono name_width must use the 16 px Unifont metrics for every name")
                self.assertGreaterEqual(mono_name_width(h, text), bm_width(h, "mono", text))
        self.assertEqual(mono_name_width(h, "湖南卫视"), 64)
        self.assertEqual(mono_name_width(h, "睢宁三农"), 64)
        self.assertEqual(bm_width(h, "mono", "湖南卫视"), 48)
        self.assertEqual(bm_width(h, "mono", "睢宁三农"), 52)
        h.cleanup()

    def test_search_results_all_names_are_16px_unifont(self):
        h = self.boot(SEARCH_PL, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=FONT_RECORDER)
        show_hn_results(h)
        runs = lua_to_py(h.eval("_FONT_RUNS")) or []
        names = {str(r["s"]): r for r in runs if int(r["x"]) == 16 and 30 <= int(r["y"]) <= 230}
        self.assertEqual(set(names), SEARCH_RESULT_NAMES,
                         "result frame names mismatch: %r" % sorted(names))
        for nm, r in names.items():
            with self.subTest(name=nm):
                self.assertTrue(r["unifont"], "UX-N: result name %r is not 16 px Unifont" % nm)
                self.assertFalse(r["fusion"], "UX-N: result name %r still uses 12 px Fusion" % nm)
        h.cleanup()

    def test_list_rows_and_detail_panel_use_16px_unifont(self):
        h = self.boot(MONO_NAME_PL, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=FONT_RECORDER)
        runs = lua_to_py(h.eval("_FONT_RUNS")) or []
        row_runs = {str(r["s"]): r for r in runs if int(r["x"]) == 46 and 55 <= int(r["y"]) <= 120}
        self.assertIn("睢宁三农", row_runs); self.assertIn("湖南卫视", row_runs)
        for nm, r in row_runs.items():
            self.assertTrue(r["unifont"], "UX-N: list name %r must be 16 px Unifont" % nm)
            self.assertFalse(r["fusion"], "UX-N: list name %r must not be 12 px Fusion" % nm)
        detail = [r for r in runs if int(r["x"]) == 324 and int(r["y"]) < 140
                  and str(r["s"]) in ("睢宁三农", "湖南卫视")]
        self.assertTrue(detail, "selected channel name missing from the retro detail panel")
        for r in detail:
            self.assertTrue(r["unifont"], "UX-N: detail-panel name must be 16 px Unifont")
            self.assertFalse(r["fusion"])
        # Move to the second row: its detail panel name must use Unifont too.
        h.execute("_FONT_RUNS = {}")
        h.press("DOWN")
        runs = lua_to_py(h.eval("_FONT_RUNS")) or []
        detail = [r for r in runs if int(r["x"]) == 324 and int(r["y"]) < 140
                  and str(r["s"]) in ("睢宁三农", "湖南卫视")]
        self.assertEqual([r["s"] for r in detail], ["湖南卫视"],
                         "second detail-panel name should be recorded: %r" % detail)
        self.assertTrue(detail[0]["unifont"]); self.assertFalse(detail[0]["fusion"])
        h.cleanup()

    def test_retro_picker_title_uses_16px_unifont_and_its_metrics(self):
        h = self.boot(MONO_NAME_PL, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=FONT_RECORDER)
        def open_picker_title():
            runs = lua_to_py(h.eval("_FONT_RUNS")) or []
            titles = [r for r in runs if int(r["y"]) == 8 and str(r["s"]).startswith("线路选择")]
            self.assertTrue(titles, "line-picker title missing from mono frame")
            return titles[-1]
        h.execute("_FONT_RUNS = {}")
        h.press("X")  # line picker for first row 睢宁三农
        title = open_picker_title()
        self.assertEqual(title["s"], "线路选择 — 睢宁三农")
        self.assertTrue(title["unifont"], "UX-N: picker title must use 16 px Unifont")
        self.assertFalse(title["fusion"])
        self.assertLessEqual(mono_name_width(h, title["s"]), 490,
                             "picker title must be fitted with the same Unifont metrics")
        h.press("B")
        h.press("DOWN")  # second row 湖南卫视
        h.execute("_FONT_RUNS = {}")
        h.press("X")
        title = open_picker_title()
        self.assertEqual(title["s"], "线路选择 — 湖南卫视")
        self.assertTrue(title["unifont"], "ordinary names in the picker title also use 16 px")
        self.assertFalse(title["fusion"])
        h.cleanup()


# ============================================================ UX-O decode wording ==
class TestUXODecodeValues(AuditTestCase):
    """UX-O: 卡顿时降低画质 is answered with 关 / 开 and explains what 开 skips."""

    def test_modern_decode_values_cycle_and_explain_what_on_skips(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        rows = {str(r["id"]): r for r in settings_rows(h)["play"]}
        dec = rows["decode"]
        self.assertEqual(dec["value"], "关", "default decode must read 关")
        desc = str(dec["desc"])
        self.assertIn("开", desc); self.assertIn("跳过", desc)
        for old in ("画质优先", "流畅优先"):
            self.assertNotIn(old, desc, "UX-O: old prioritization wording must be gone: %r" % old)
        open_settings(h, "play")
        h.press("DOWN", 4)  # 卡顿时降低画质 (row 5)
        text = plain(h.screen)
        self.assertIn("← 关 →", text)
        self.assertIn(desc, text)
        h.press("RIGHT")
        self.assertIn("decode=smooth", h.read_home("settings.txt") or "")
        text = plain(h.screen)
        self.assertIn("← 开 →", text)
        self.assertIn("卡顿时降低画质: 开", text)
        for old in ("画质优先", "流畅优先"):
            self.assertNotIn(old, text)
        h.press("LEFT")
        self.assertIn("decode=quality", h.read_home("settings.txt") or "")
        self.assertIn("卡顿时降低画质: 关", plain(h.screen))
        h.cleanup()

    def test_retro_decode_shows_off_on_and_the_skip_description(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10},
                      preload_script=BITMAP_RECORDER)
        rows = {str(r["id"]): r for r in settings_rows(h)["play"]}
        desc = str(rows["decode"]["desc"])
        self.assertEqual(rows["decode"]["value"], "关")
        open_settings(h, "play")
        h.press("DOWN", 4)
        texts = bitmap_texts(h)
        self.assertIn("← 关 →", texts)
        self.assertIn("卡顿时降低画质", texts)
        self.assertIn(desc, texts)
        h.press("RIGHT")
        texts = bitmap_texts(h)
        self.assertIn("← 开 →", texts)
        self.assertIn("卡顿时降低画质: 开", texts)
        self.assertIn("decode=smooth", h.read_home("settings.txt") or "")
        joined = "\n".join(texts)
        for old in ("画质优先", "流畅优先"):
            self.assertNotIn(old, joined)
        h.cleanup()


# ============================================================== UX-P splash ==
class TestUXPSplashNoFakeProgress(AuditTestCase):
    """UX-P: the splash no longer draws an always-100% progress bar; it keeps
    the four real ticks, the real loaded values and the 按任意键立即进入 line."""

    def test_retro_splash_has_real_ticks_and_values_but_no_progress_bar(self):
        for theme in ("amber", "green", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST,
                              settings={"theme": theme, "timeout": 10, "splash_seconds": "1", "splash_detail": "1"},
                              env={"TERN_SPLASH_MS": None}, preload_script=SPLASH_RECORDER)
                texts = bitmap_texts(h)
                for needle in ("读取设置", "读取节目源", "载入频道", "恢复频道",
                               "准备就绪", "main", "6 个 · 6 行", "央视 · CCTV-1"):
                    self.assertIn(needle, texts, "splash is missing real state %r" % needle)
                self.assertTrue(any(t.startswith("按任意键立即进入") for t in texts),
                                "UX-P: splash must keep the 按任意键立即进入 line")
                for gone in ("启动进度", "100%"):
                    self.assertNotIn(gone, texts, "UX-P: %r progress decoration must be gone" % gone)
                fills = lua_to_py(h.eval("_BITMAP_FILLS")) or []
                ticks = [f for f in fills if int(f.get("x", -1)) == 38 and int(f.get("w", -1)) == 6
                         and int(f.get("h", -1)) == 6 and str(f.get("key")) == "accent"]
                self.assertEqual(len(ticks), 4, "all four real ticks should remain: %r" % ticks)
                bars = [f for f in fills if (int(f.get("x", -1)), int(f.get("y", -1)),
                                             int(f.get("w", -1)), int(f.get("h", -1)))
                        in ((28, 280, 456, 6), (24, 276, 464, 14))]
                self.assertEqual(bars, [], "UX-P: progress bar/track must be removed: %r" % bars)
                h.cleanup()

    def test_splash_footer_follows_the_checklist_with_no_empty_band(self):
        """AUDIT-5 UX-V: the footer sits directly below the checklist card (the
        band where the progress bar used to be is gone) and the card is centred."""
        for theme in ("amber", "green", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST,
                              settings={"theme": theme, "timeout": 10, "splash_seconds": "1", "splash_detail": "1"},
                              env={"TERN_SPLASH_MS": None}, preload_script=SPLASH_RECORDER)
                texts = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
                footer = [int(t["y"]) for t in texts if str(t["s"]).startswith("按任意键立即进入")]
                last_row = [int(t["y"]) for t in texts if str(t["s"]) == "恢复频道"]
                self.assertTrue(footer, "splash footer missing")
                self.assertTrue(last_row, "last checklist row missing")
                foot_y, last_y = footer[-1], last_row[-1]
                fills = lua_to_py(h.eval("_BITMAP_FILLS")) or []
                panels = [f for f in fills if int(f.get("w", -1)) == 464 and int(f.get("h", -1)) == 140
                          and str(f.get("key")) == "panel"]
                self.assertEqual(len(panels), 1, "the checklist panel fill was not drawn: %r" % fills[:6])
                panel_top, panel_bottom = int(panels[0]["y"]), int(panels[0]["y"]) + int(panels[0]["h"])
                self.assertGreaterEqual(last_y, panel_top, "checklist row must start inside its panel")
                self.assertLessEqual(last_y + 16, panel_bottom, "checklist row must fit inside its panel")
                # 16 px glyphs: the footer (top y) must be close below the last row.
                gap = foot_y - (last_y + 16)
                self.assertGreaterEqual(gap, 0, "the footer overlaps the checklist")
                self.assertLessEqual(gap, 40, "UX-V: empty band between checklist and footer: %d px" % gap)
                self.assertGreaterEqual(foot_y - panel_bottom, 0,
                                        "the footer must not overlap the checklist panel")
                self.assertLessEqual(foot_y - panel_bottom, 20,
                                     "UX-V: the footer should follow the checklist card directly")
                self.assertLess(foot_y, 352, "UX-V: footer still floats at the old y=352")
                # The card is centred: the band above the mascot (title y - 10, 28 px
                # header) equals the band below the 16 px footer in the 384 px canvas.
                brand_y = [int(t["y"]) for t in texts if str(t["s"]) == "Tern TV"][-1]
                top_gap = (brand_y - 10) - 28
                bottom_gap = 384 - (foot_y + 16)
                self.assertGreaterEqual(top_gap, 40, "the card should be centred, not crammed under the header")
                self.assertEqual(top_gap, bottom_gap, "UX-V: splash card should be vertically centred")
                h.cleanup()

    def test_modern_legacy_fixture_shows_simple_splash_without_fake_progress(self):
        # LAUNCH-ABOUT-MUTE: modern themes now also get the simple (legacy)
        # card; no fake progress decoration, and the list follows after 1 s.
        h = self.boot(DEFAULT_PLAYLIST,
                      settings={"theme": "modern", "timeout": 10, "splash_seconds": "1", "splash_detail": "1"},
                      env={"TERN_SPLASH_MS": None}, preload_script=SPLASH_RECORDER)
        text = plain(h.screen)
        self.assertIn("读取设置", text)
        self.assertIn("按任意键立即进入", text)
        self.assertNotIn("启动进度", text)
        self.assertNotIn("100%", text)
        h.advance(1.1)
        self.assertIn("全部分组", plain(h.screen))
        h.cleanup()


# ==================================================== UX-Q hint bar from zap press ==
class TestUXQHintBarHiddenFromFirstZap(AuditTestCase):
    """UX-Q: the bottom playback hint bar is hidden from the first zap press and
    stays hidden through the connecting card; it returns after the load."""

    def test_hint_bar_hidden_from_first_zap_press_both_renderers(self):
        for theme in ("modern", "amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(MULTILINE_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10})
                h.press("A"); h.finish_load(); h.advance(0.2)
                self.assertIn("换台", plain(h.screen), "playing should show the bottom hint bar")
                self.assertTrue(footer_texts(h), "bottom hint bar missing before zap")
                h.press("DOWN")  # first zap press; load is queued for 0.4 s
                text = plain(h.screen)
                self.assertIn("→ Beta", text, "pending zap banner should be up immediately")
                self.assertTrue(covers(h), "zap cover should be up immediately")
                self.assertNotIn("换台", text, "UX-Q: hint bar must hide from the first zap press")
                self.assertEqual(footer_texts(h), [], "UX-Q: no bottom-row hint text at t=0")
                h.advance(0.3)  # t=0.3: still quiet window
                self.assertEqual(footer_texts(h), [], "UX-Q: hint bar must stay hidden at t=0.3")
                self.assertNotIn("换台", plain(h.screen))
                h.advance(0.1)  # t=0.4: load starts, connecting card delayed
                self.assertEqual(h.last_load, "http://example.test/beta/1.m3u8")
                self.assertNotIn("正在连接", plain(h.screen))
                self.assertEqual(footer_texts(h), [], "UX-Q: hint bar must stay hidden at t=0.4")
                self.assertNotIn("换台", plain(h.screen))
                h.advance(0.1); h.advance(0.1)  # t=0.6: gap before card
                self.assertEqual(footer_texts(h), [], "UX-Q: hint bar must stay hidden at t=0.6")
                self.assertNotIn("换台", plain(h.screen))
                h.advance(0.1)  # t=0.7: connecting card appears
                text = plain(h.screen)
                self.assertIn("正在连接 Beta", text)
                self.assertIn("换下一条线路", text, "connecting card keeps its own hints")
                self.assertEqual(footer_texts(h), [], "UX-Q: no bottom row while connecting card is up")
                self.assertNotIn("换台", text)
                h.finish_load(); h.advance(0.05)
                self.assertIn("换台", plain(h.screen), "hint bar should return after the load")
                self.assertTrue(footer_texts(h), "bottom hint bar missing after load")
                h.cleanup()

    def test_hint_bar_returns_after_cancelling_a_pending_zap(self):
        for theme in ("modern", "amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(MULTILINE_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10},
                              preload_script=BITMAP_RECORDER)
                h.press("A"); h.finish_load(); h.advance(0.2)
                h.press("DOWN")
                self.assertNotIn("换台", plain(h.screen))
                self.assertEqual(footer_texts(h), [])
                h.press("B"); h.advance(0.2)  # cancel the pending zap / stop
                if theme == "modern":
                    list_text = plain(h.screen)
                else:
                    list_text = "\n".join(bitmap_texts(h))
                self.assertIn("全部分组", list_text, "B should return to the list")
                self.assertNotIn("→ Beta", plain(h.screen))
                self.assertNotIn("换台", plain(h.screen))
                # A fresh playback start shows the hint bar again (no stuck hide).
                h.press("A"); h.finish_load(); h.advance(0.2)
                self.assertIn("换台", plain(h.screen), "hint bar returns on the next loaded playback")
                h.cleanup()


# ================================================== UX-R disabled sleep_end row ==
class TestUXRSleepEndWhenTimerOff(AuditTestCase):
    """UX-R: with 睡眠定时 = 关 the 睡眠结束后 row stays in place and selectable,
    is dimmed while unfocused and shows （需开启睡眠定时） in both renderers."""

    HINT = "（需开启睡眠定时）"

    def test_modern_sleep_end_row_is_dimmed_and_annotated_while_timer_off(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        open_settings(h, "play")
        ids_before = play_row_ids(h)
        self.assertEqual(ids_before, PLAY_ROW_IDS, "row order/indices must stay stable")
        def line_with(needle):
            return next((l for l in ass_lines(h.screen) if needle in l["text"]), None)
        lab = line_with("睡眠结束后")
        val = next((l for l in ass_lines(h.screen) if l["text"] == "停止播放"), None)
        self.assertIsNotNone(lab); self.assertIsNotNone(val)
        self.assertEqual(lab["text"], "睡眠结束后" + self.HINT,
                         "UX-R: unfocused 睡眠结束后 row must show the hint")
        self.assertIn("c&HC2B8AA&", lab["raw"], "UX-R: unfocused sleep_end label should be dim")
        self.assertIn("c&HC2B8AA&", val["raw"], "UX-R: unfocused sleep_end value should be dim")
        # Navigate straight to row 10: order/indices did not shift, hint persists.
        h.press("DOWN", 9)
        lab = line_with("睡眠结束后")
        self.assertEqual(lab["text"], "睡眠结束后" + self.HINT)
        self.assertIn("← 停止播放 →", plain(h.screen))
        self.assertEqual(play_row_ids(h), ids_before)
        # The row stays editable (preselect) so existing saved behavior is intact.
        h.press("RIGHT")
        self.assertIn("sleep_end=exit", h.read_home("settings.txt") or "")
        self.assertIn("← 退出 Tern TV →", plain(h.screen))
        self.assertEqual(play_row_ids(h), ids_before)
        # Turn the timer on (row 7) and return: the dim/hint state must clear.
        h.press("UP", 3); h.press("RIGHT")
        self.assertIn("sleep_timer=15", h.read_home("settings.txt") or "")
        h.press("DOWN", 3)  # focused sleep_end, timer now on
        self.assertNotIn("需开启睡眠定时", plain(h.screen))
        self.assertEqual(line_with("睡眠结束后")["text"], "睡眠结束后")
        h.press("UP")  # expose sleep_end as an unfocused row
        lab = line_with("睡眠结束后")
        val = next((l for l in ass_lines(h.screen) if l["text"] == "退出 Tern TV"), None)
        self.assertIsNotNone(val)
        self.assertNotIn("c&HC2B8AA&", lab["raw"], "UX-R: label should no longer be dim with timer on")
        self.assertIn("c&HF5F3F0&", lab["raw"], "UX-R: label returns to normal text colour")
        self.assertIn("c&HFFD79C&", val["raw"], "UX-R: value returns to the accent colour")
        self.assertEqual(play_row_ids(h), ids_before)
        h.cleanup()

    def test_bitmap_sleep_end_row_is_dimmed_and_annotated_while_timer_off(self):
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10},
                              preload_script=BITMAP_RECORDER)
                open_settings(h, "play")
                ids_before = play_row_ids(h)
                self.assertEqual(ids_before, PLAY_ROW_IDS)
                # Move off row 1 so 睡眠结束后 (row 10) is unfocused; fresh frame.
                reset_bitmap_texts(h)
                h.press("DOWN")
                recs = bm_records(h)
                label = next((r for r in recs if r["x"] == 16 and r["s"] == "睡眠结束后" + self.HINT), None)
                self.assertIsNotNone(label, "UX-R: bitmap row should show 睡眠结束后（需开启睡眠定时）: %r" % recs[-20:])
                self.assertEqual(label["y"], 299, "row index/position must stay stable")
                value = next((r for r in recs if r["y"] == 299 and r["s"] == "停止播放"), None)
                self.assertIsNotNone(value)
                self.assertEqual(label["key"], "dim", "UX-R: unfocused label should be dim in bitmap")
                self.assertEqual(value["key"], "dim", "UX-R: unfocused value should be dim in bitmap")
                # Navigate from row 2 to row 10; hint stays and focus is readable.
                h.press("DOWN", 8)
                recs = bm_records(h)
                focus_labels = [r for r in recs if r["s"] == "睡眠结束后" + self.HINT and r["key"] == "focusFg"]
                self.assertTrue(focus_labels, "focused 睡眠结束后 should keep the hint on the focus row")
                self.assertTrue(any(r["s"] == "← 停止播放 →" and r["key"] == "focusFg" for r in recs))
                self.assertEqual(play_row_ids(h), ids_before)
                # Enable the timer from row 7, then return to sleep_end.
                h.press("UP", 3); h.press("RIGHT")
                self.assertIn("sleep_timer=15", h.read_home("settings.txt") or "")
                reset_bitmap_texts(h)
                h.press("DOWN", 3)  # focused sleep_end, timer on
                recs = bm_records(h)
                self.assertFalse(any("需开启睡眠定时" in r["s"] for r in recs),
                                 "UX-R: hint must disappear once the timer is on")
                self.assertTrue(any(r["s"] == "睡眠结束后" and r["key"] == "focusFg" for r in recs))
                reset_bitmap_texts(h)
                h.press("UP")  # sleep_end now unfocused with timer on
                recs = bm_records(h)
                labs = [r for r in recs if r["s"] == "睡眠结束后" and r["x"] == 16]
                vals = [r for r in recs if r["y"] == 299 and r["s"] == "停止播放"]
                self.assertTrue(labs); self.assertTrue(vals)
                self.assertEqual(labs[-1]["key"], "text", "UX-R: label returns to normal colour")
                self.assertEqual(vals[-1]["key"], "accent", "UX-R: value returns to accent colour")
                self.assertEqual(play_row_ids(h), ids_before)
                h.cleanup()


# ===================================================== UX-S search case hint ==
class TestUXSSearchHidesCaseHint(AuditTestCase):
    """UX-S: the search keyboard no longer advertises Y 大小写 (search ignores
    case); the add-source keyboard, which does use case, keeps the hint."""

    def test_modern_search_keyboard_hides_y_case_hint(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("A")
        self.assertIn("搜索频道", plain(h.screen))
        footer = footer_texts(h)
        joined = " ".join(footer)
        self.assertNotIn("大小写", joined, "UX-S: search keyboard must not advertise Y 大小写")
        self.assertNotIn("大小写", plain(h.screen))
        self.assertNotIn("Y", footer, "UX-S: search footer should not list the ignored Y key")
        for expected in ("输入", "删除", "返回", "清空", "查看结果"):
            self.assertIn(expected, joined, "search keyboard lost a working hint: %r" % footer)
        # Add-source keeps Y 大小写 because it is functional there.
        h.press("B")  # close empty search back to the list
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("X")
        self.assertIn("添加节目源", plain(h.screen))
        add_footer = footer_texts(h)
        self.assertIn("大小写", " ".join(add_footer), "add-source should keep its real Y 大小写 hint")
        self.assertIn("Y", add_footer)
        h.cleanup()

    def test_retro_search_keyboard_hides_y_case_hint(self):
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10},
                              preload_script=BITMAP_RECORDER)
                reset_bitmap_texts(h)
                h.press("START"); h.press("A")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("搜索频道", joined, "retro search keyboard not shown")
                self.assertNotIn("大小写", joined, "UX-S: retro search keyboard must hide Y 大小写")
                hint = next((t for t in texts if t.startswith("A 输入") and "X 删除" in t), None)
                self.assertIsNotNone(hint, "retro search hint row missing: %r" % texts[-20:])
                self.assertNotIn("Y", hint)
                for expected in ("SELECT 清空", "START 查看", "B 返回"):
                    self.assertIn(expected, hint)
                # Add-source keyboard still advertises the working Y key.
                h.press("B")
                h.press("START"); h.press("DOWN"); h.press("A"); h.press("X")
                all_texts = bitmap_texts(h)
                self.assertTrue(any(t == "添加节目源" for t in all_texts))
                self.assertTrue(any("Y 大小写" in t for t in all_texts),
                                "retro add-source should keep its Y 大小写 hint")
                h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
