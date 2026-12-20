# SPDX-License-Identifier: GPL-3.0-or-later
r"""uiux28: modern log page scrolling + hardware VOLUME_UP/VOLUME_DOWN keys.

(1) The modern log viewer passes focus=0 ("no selected row") to U.list/U.window.
    U.window used to treat 0 < top as "focus is above the window" and reset top
    to 1 on every render, so UP/DOWN/L1/R1 never visibly scrolled.  focus <= 0
    (or nil) must keep top and only clamp it against the list length; positive
    focus keeps the old focus-visibility clamp for all other U.list callers.
(2) mpv reports the firmware VOLUME_UP / VOLUME_DOWN keys; they were unbound.
    They are now in Config.ALL_KEYS (forced bindings) and handled in tv.lua
    before screen dispatch: VOLUME_UP -> Volume.volume_key('b'), VOLUME_DOWN ->
    Volume.volume_key('v'), i.e. the same chord-aware +5/-5 path as R2/L2, in the
    log viewer, list, playback, About, menu and settings.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_uiux28_log_volume -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402


def long_log(n=90, source="app"):
    return "".join("2026-12-19 01:00:00 %s line %03d\n" % (source, i) for i in range(1, n + 1))


def open_log_view(h):
    """START -> 设置 -> 维护 tab -> 查看运行日志 (same path as UX12 tests)."""
    h.press("START"); h.press("DOWN", 3); h.press("A")  # settings
    h.press("R1", 3); h.press("DOWN"); h.press("A")    # maint tab -> 查看运行日志


def top_of(h):
    return int(test_api(h).state.logView.top)


def line_msg(h, idx):
    return str(h.eval("require('testapi').get().state.logView.lines[%d].msg" % idx))


# ============================================================ U.window =========
class TestWindowNoFocus(AuditTestCase):
    def test_focus_zero_or_nil_keeps_top_while_positive_focus_still_clamps(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval("""
          (function()
            local U = require('ui')
            return {
              zero = U.window(0, 5, 100, 14),
              neg = U.window(-1, 5, 100, 14),
              nilf = U.window(nil, 5, 100, 14),
              zero_end = U.window(0, 999, 100, 14),
              zero_start = U.window(0, 1, 100, 14),
              zero_short = U.window(0, 3, 5, 14),
              focus_up = U.window(3, 5, 100, 14),
              focus_down = U.window(40, 5, 100, 14),
              focus_inside = U.window(8, 5, 100, 14),
              focus_end = U.window(100, 5, 100, 14),
            }
          end)()
        """))
        self.assertEqual(int(out["zero"]), 5, "focus=0 must not act like focus<top and reset top")
        self.assertEqual(int(out["neg"]), 5)
        self.assertEqual(int(out["nilf"]), 5)
        self.assertEqual(int(out["zero_end"]), 87, "no-focus top is still clamped by list length (100-14+1)")
        self.assertEqual(int(out["zero_start"]), 1)
        self.assertEqual(int(out["zero_short"]), 1)
        # Positive focus behaviour for every other U.list caller is unchanged.
        self.assertEqual(int(out["focus_up"]), 3, "focus above the window scrolls up to it")
        self.assertEqual(int(out["focus_down"]), 27, "focus below the window scrolls down to it")
        self.assertEqual(int(out["focus_inside"]), 5, "focus inside the window keeps top (old contract)")
        self.assertEqual(int(out["focus_end"]), 87)
        h.cleanup()

    def test_u_list_focus_zero_returns_requested_top(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval("""
          (function()
            local U = require('ui')
            local items = {}
            for i = 1, 40 do items[i] = { label = "row " .. i } end
            local out = {}
            for _, top in ipairs({ 1, 2, 15, 27 }) do
              local buf = {}
              out[#out + 1] = { top = top, returned = U.list(buf, 0, 0, 500, 20, 14, items, 0, top, {}) }
            end
            return out
          end)()
        """))
        self.assertEqual([int(r["returned"]) for r in out], [1, 2, 15, 27])
        h.cleanup()


# ===================================================== modern log scrolling ====
class TestModernLogScroll(AuditTestCase):
    def _open_log(self, **extra):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, log_text=long_log(80), **extra)
        open_log_view(h)
        api = test_api(h)
        self.assertIsNotNone(api.state.logView, "log viewer did not open")
        return h, api

    def test_up_down_l1_r1_move_top_and_visible_rows_and_clamp(self):
        h, api = self._open_log()
        lv = api.state.logView
        self.assertEqual(str(lv.source), "tern.log")
        nrows = len(h.eval("require('testapi').get().state.logView.lines"))
        self.assertGreater(nrows, 30)
        self.assertEqual(top_of(h), 1)
        page1 = plain(h.screen)
        self.assertIn("运行日志 · 应用", page1)
        self.assertNotIn("app line 001", page1, "the oldest line must not be on the first page")
        self.assertIn(line_msg(h, 1), page1, "the first visible row must be log line 1")

        # DOWN by one: top 1 -> 2, and the first row changes to log line 2.
        h.press("DOWN")
        self.assertEqual(top_of(h), 2, "DOWN must persist lv.top=2 (modern log scroll)")
        page2 = plain(h.screen)
        self.assertNotEqual(page2, page1, "DOWN did not change the visible log rows")
        self.assertNotIn(line_msg(h, 1), page2, "row 1 should have scrolled off the top")
        self.assertIn(line_msg(h, 2), page2, "row 2 should now be the top visible row")

        # UP returns to the first page exactly.
        h.press("UP")
        self.assertEqual(top_of(h), 1)
        self.assertEqual(plain(h.screen), page1, "UP must restore the first page")
        # UP at the top stays at 1 (no negative top).
        h.press("UP")
        self.assertEqual(top_of(h), 1)

        # R1 pages down by LOG_ROWS (14); L1 pages back to 1.
        h.press("R1")
        self.assertEqual(top_of(h), 15, "R1 must add Config.LOG_ROWS to top")
        page15 = plain(h.screen)
        self.assertNotEqual(page15, page1)
        self.assertIn(line_msg(h, 15), page15, "R1 page must start at log line 15")
        self.assertNotIn(line_msg(h, 1), page15)
        h.press("R1")
        self.assertEqual(top_of(h), 29)
        h.press("L1")
        self.assertEqual(top_of(h), 15)
        h.press("L1")
        self.assertEqual(top_of(h), 1)
        self.assertEqual(plain(h.screen), page1)

        # End clamp: maxTop = count - LOG_ROWS + 1, and the oldest line is visible there.
        max_top = max(1, nrows - 14 + 1)
        h.press("DOWN", 500)
        self.assertEqual(top_of(h), max_top, "DOWN must clamp at the last full page")
        bottom = plain(h.screen)
        self.assertIn("app line 001", bottom, "the oldest log line must be reachable at the bottom")
        h.press("DOWN")
        self.assertEqual(top_of(h), max_top, "DOWN at the end must stay clamped")
        h.press("UP", 500)
        self.assertEqual(top_of(h), 1)
        self.assertEqual(plain(h.screen), page1, "scrolling back to the top restores the first page")
        h.cleanup()

    def test_render_keeps_lv_top_after_multiple_redraws(self):
        h, api = self._open_log()
        page1 = plain(h.screen)
        h.press("DOWN", 5)
        self.assertEqual(top_of(h), 6)
        page6 = plain(h.screen)
        self.assertNotEqual(page6, page1)
        # A redraw without a log key (e.g. timer/overlay refresh calling render)
        # must not snap the log page back to 1.
        h.execute("require('testapi').get().render()")
        self.assertEqual(top_of(h), 6, "render must preserve the scrolled lv.top")
        self.assertEqual(plain(h.screen), page6)
        h.press("UP")
        self.assertEqual(top_of(h), 5)
        h.cleanup()

    def test_launcher_log_scroll_also_works(self):
        h, api = self._open_log()
        h.write_home("launcher.log", "".join(
            "26-12-19 01:00:00 launcher line %03d\n" % i for i in range(1, 61)))
        h.press("Y")  # switch to the launcher log
        self.assertEqual(str(api.state.logView.source), "launcher.log")
        self.assertEqual(top_of(h), 1)
        self.assertIn("launcher line 060", plain(h.screen))
        h.press("DOWN", 3)
        self.assertEqual(top_of(h), 4, "launcher log must scroll like the app log")
        self.assertIn(line_msg(h, 4), plain(h.screen))
        self.assertIn("launcher line 057", plain(h.screen))
        self.assertNotIn("launcher line 060", plain(h.screen))
        h.press("R1")
        self.assertEqual(top_of(h), 18)
        h.cleanup()


# ====================================================== retro log scrolling ====
class TestRetroLogScroll(AuditTestCase):
    def test_retro_log_still_scrolls_with_up_down_and_l1_r1(self):
        for theme in ("dos386", "amber", "green", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme=theme),
                              log_text=long_log(80), preload_script=BITMAP_RECORDER)
                open_log_view(h)
                api = test_api(h)
                self.assertIsNotNone(api.state.logView, "%s: log viewer did not open" % theme)
                self.assertEqual(top_of(h), 1)
                reset_bitmap_texts(h)
                h.press("UP")  # redraw page 1 at top
                page1 = bitmap_texts(h)
                self.assertTrue(any("运行日志" in t for t in page1), page1[:5])
                reset_bitmap_texts(h)
                h.press("DOWN")
                self.assertEqual(top_of(h), 2, "%s: retro DOWN must still move top" % theme)
                page2 = bitmap_texts(h)
                self.assertNotEqual(page2, page1, "%s: retro DOWN must change the visible rows" % theme)
                reset_bitmap_texts(h)
                h.press("UP")
                self.assertEqual(top_of(h), 1)
                self.assertEqual(bitmap_texts(h), page1, "%s: retro UP must restore page 1" % theme)
                reset_bitmap_texts(h)
                h.press("R1")
                self.assertEqual(top_of(h), 15, "%s: retro R1 must page by LOG_ROWS" % theme)
                self.assertIn(line_msg(h, 15), "\n".join(bitmap_texts(h)),
                              "%s: R1 page must start at log line 15" % theme)
                h.press("L1")
                self.assertEqual(top_of(h), 1)
                h.cleanup()


# ===================================================== hardware volume keys =====
class TestHardwareVolumeKeys(AuditTestCase):
    def _boot(self, **kw):
        return self.boot(DEFAULT_PLAYLIST, settings=kw.pop("settings", dict(FAST)), **kw)

    def test_volume_keys_are_in_all_keys_and_forced_bound(self):
        h = self._boot()
        keys = [str(k) for k in lua_to_py(h.eval("require('config').ALL_KEYS"))]
        self.assertIn("VOLUME_UP", keys)
        self.assertIn("VOLUME_DOWN", keys)
        bindings = h.H["bindings"]
        for k in keys:
            self.assertIsNotNone(bindings[k], "Config.ALL_KEYS entry %r has no mpv forced binding" % k)
        self.assertIsNotNone(bindings["VOLUME_UP"])
        self.assertIsNotNone(bindings["VOLUME_DOWN"])
        names = h.H["binding_by_name"]
        self.assertEqual(str(names["tern_VOLUME_UP"]), "VOLUME_UP")
        self.assertEqual(str(names["tern_VOLUME_DOWN"]), "VOLUME_DOWN")
        self.assertNotIn("unbound", h.logs.lower())
        h.cleanup()

    def test_volume_keys_adjust_volume_in_list_with_chord_semantics(self):
        h = self._boot()
        api = test_api(h)
        self.assertEqual(h.get_prop("volume"), 80)
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85, "VOLUME_UP must act like R2 (+5)")
        self.assertFalse(bool(h.get_prop("mute")))
        self.assertIsNone(api.state.menu, "the hardware key must not be swallowed by a screen")
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 80, "VOLUME_DOWN must act like L2 (-5)")
        self.assertFalse(bool(h.get_prop("mute")))
        # Two identical hardware keys in a row are two steps, not a chord.
        h.advance(0.3)
        h.press("VOLUME_UP"); h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 90)
        self.assertFalse(bool(h.get_prop("mute")))
        # VOLUME_UP then VOLUME_DOWN within 200 ms is the same chord as R2+L2:
        # restore the pre-chord volume and toggle mute (Volume.volume_key owns it).
        h.advance(0.3)
        h.press("VOLUME_UP"); h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 90, "hardware chord restores the pre-chord volume")
        self.assertTrue(bool(h.get_prop("mute")), "hardware chord toggles mute like L2/R2")
        self.assertTrue(bool(api.Volume.is_muted()))
        # A single VOLUME_DOWN while muted unmutes and lowers one step.
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertFalse(bool(h.get_prop("mute")))
        self.assertEqual(h.get_prop("volume"), 85)
        h.cleanup()

    def test_volume_keys_work_while_log_view_is_open_and_keep_scroll(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, log_text=long_log(80))
        open_log_view(h)
        api = test_api(h)
        self.assertIsNotNone(api.state.logView)
        h.press("DOWN", 3)
        self.assertEqual(top_of(h), 4)
        before = plain(h.screen)
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85, "VOLUME_UP must change volume with the log open")
        self.assertIsNotNone(api.state.logView, "VOLUME_UP must not close the log viewer")
        self.assertEqual(str(api.state.logView.source), "tern.log")
        self.assertEqual(top_of(h), 4, "a hardware volume key must not reset the log scroll top")
        self.assertEqual(plain(h.screen), before, "volume with scope=play must leave the log rows intact")
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 80, "VOLUME_DOWN must change volume with the log open")
        self.assertIsNotNone(api.state.logView)
        self.assertEqual(top_of(h), 4)
        # Chord while the log is open: mute toggles, log stays open and in place.
        h.advance(0.3)
        h.press("VOLUME_UP"); h.press("VOLUME_DOWN")
        self.assertTrue(bool(h.get_prop("mute")))
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertIsNotNone(api.state.logView)
        self.assertEqual(top_of(h), 4)
        h.advance(0.3)
        # Still able to scroll after using the hardware volume keys.
        h.press("DOWN")
        self.assertEqual(top_of(h), 5)
        h.cleanup()

    def test_volume_keys_show_the_volume_osd_in_log_when_scope_is_both(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, volume_scope="both"), log_text=long_log(80))
        open_log_view(h)
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85)
        vs = plain(h.volume_screen)
        self.assertIn("音量", vs, "scope=both must show the volume OSD over the log for hardware keys")
        self.assertIn("85", vs)
        self.assertIsNotNone(test_api(h).state.logView)
        h.cleanup()

    def test_volume_keys_work_during_playback(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.advance(0.2)
        api = test_api(h)
        self.assertTrue(bool(api.state.playing))
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertTrue(bool(api.state.playing), "hardware volume must not stop playback")
        self.assertIn("音量", plain(h.volume_screen), "playing volume OSD should appear")
        self.assertFalse(bool(h.get_prop("mute")))
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertTrue(bool(api.state.playing))
        h.cleanup()

    def test_volume_keys_work_in_about_menu_and_settings(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        api = test_api(h)
        # About (its own key() handles L2/R2 too; hardware keys must not regress it).
        h.press("START"); h.press("DOWN", 4); h.press("A")  # About
        self.assertIsNotNone(api.state.about)
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertIsNotNone(api.state.about, "VOLUME_UP must not close About")
        self.assertEqual(str(api.state.about.tab), "overview")
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertIsNotNone(api.state.about)
        # Back to the menu: hardware volume works there without choosing an item.
        h.press("B")  # closes About -> menu
        self.assertIsNotNone(api.state.menu)
        h.advance(0.3)
        h.press("VOLUME_UP")
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertIsNotNone(api.state.menu)
        self.assertEqual(int(api.state.menu.index), 5, "the menu highlight must not move")
        # Menu -> Settings (row 4, one UP from 关于): still global, the screen stays open.
        h.press("UP"); h.press("A")
        self.assertIsNotNone(api.state.settings)
        h.advance(0.3)
        h.press("VOLUME_DOWN")
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertIsNotNone(api.state.settings)
        self.assertEqual(int(api.state.settings.index), 1)
        h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
