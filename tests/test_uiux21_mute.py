# SPDX-License-Identifier: GPL-3.0-or-later
"""LAUNCH-ABOUT-MUTE section 3: mute chord + mute OSD/badge/banner/hint.

Drives src/volume.lua through the live state/settings/Overlays from the LuaJIT
harness.  The module is constructed with env.overlays = testapi Overlays so
these tests exercise the real OSD/badge rendering while tv.lua's wiring of
volume_key is done independently (same API the lead wires for L2/R2).
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402

INSTALL_VOLUME = r'''
local api = require('testapi').get()
__mute_logs = {}
__mute_saves = 0
__mute_vol = require('volume').new({
  state = api.state, settings = api.settings, Config = require('config'), Util = require('util'),
  log = function(msg) __mute_logs[#__mute_logs + 1] = tostring(msg) end,
  overlays = api.Overlays,
  toast = api.Overlays.toast,
  save_settings = function() __mute_saves = __mute_saves + 1 end,
})
'''


def install_volume(h):
    h.execute(INSTALL_VOLUME)


def key(h, k):
    """volume_key('v'=L2 or 'b'=R2) on the module instance."""
    h.execute("__mute_vol.volume_key('%s')" % k)


def is_muted(h):
    return bool(h.eval("__mute_vol.is_muted()"))


def chord(h):
    """L2 then R2 inside the 200 ms window -> toggle mute, restore volume."""
    key(h, "v"); key(h, "b")


def compact(s):
    return re.sub(r"\s+", "", s)


# ============================================================= 7 chord cases ===
class TestMuteChordCases(AuditTestCase):
    """The seven cases from launch-about-mute/prototype/mute_chord.lua."""

    def _boot(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        install_volume(h)
        return h

    def test_case1_single_r2_raises_volume(self):
        h = self._boot()
        key(h, "b")
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertFalse(is_muted(h))
        self.assertFalse(bool(h.get_prop("mute")))
        lc = lua_to_py(h.eval("__mute_vol.last_chord()"))
        self.assertEqual(lc["key"], "b")
        self.assertEqual(int(lc["volume"]), 80)
        self.assertFalse(bool(lc["muted"]))

    def test_case2_l2_then_r2_within_200ms_mutes_without_level_change(self):
        h = self._boot()
        h.advance(1.0)
        key(h, "v")
        self.assertEqual(h.get_prop("volume"), 75)
        h.advance(0.08)  # 80 ms: inside the 200 ms chord window
        key(h, "b")
        self.assertEqual(h.get_prop("volume"), 80, "chord must restore the pre-chord volume")
        self.assertEqual(h.get_prop("mute"), True)
        self.assertTrue(is_muted(h))
        self.assertIsNone(h.eval("__mute_vol.last_chord()"), "chord consumes the first half")
        self.assertIn("mute: on", lua_to_py(h.eval("__mute_logs")))
        self.assertEqual(h.eval("__mute_saves"), 0)
        h.advance(2.0)
        self.assertEqual(h.eval("__mute_saves"), 1,
                         "the restored volume must still go through the 2 s save debounce")

    def test_case3_chord_again_unmutes_without_level_change(self):
        h = self._boot()
        h.advance(1.0); chord(h)
        self.assertTrue(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 80)
        h.advance(2.0)
        key(h, "b")      # single R2 while muted: unmute + one step (=85)
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertFalse(is_muted(h))
        h.advance(0.05)
        key(h, "v")      # chord: undo the first half (back to 80), mute stays off
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertFalse(is_muted(h))

    def test_case4_chord_at_the_same_instant_mutes(self):
        h = self._boot()
        h.advance(1.0)
        key(h, "v"); key(h, "b")  # no time passes between the two
        self.assertTrue(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 80)

    def test_case5_single_r2_while_muted_unmutes_and_raises(self):
        h = self._boot()
        h.advance(1.0); chord(h)
        self.assertTrue(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 80)
        h.advance(0.5)  # well outside the chord window
        key(h, "b")
        self.assertFalse(is_muted(h))
        self.assertFalse(bool(h.get_prop("mute")))
        self.assertEqual(h.get_prop("volume"), 85)

    def test_case6_l2_twice_is_not_a_chord(self):
        h = self._boot()
        h.advance(1.0)
        key(h, "v"); h.advance(0.1); key(h, "v")
        self.assertFalse(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 70)

    def test_case7_l2_then_r2_300ms_apart_is_two_steps(self):
        h = self._boot()
        h.advance(1.0)
        key(h, "v"); h.advance(0.3); key(h, "b")
        self.assertFalse(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 80)

    def test_reset_chord_discards_a_pending_first_half(self):
        h = self._boot()
        h.advance(1.0)
        key(h, "v")
        self.assertIsNotNone(h.eval("__mute_vol.last_chord()"))
        h.execute("__mute_vol.reset_chord()")
        self.assertIsNone(h.eval("__mute_vol.last_chord()"))
        key(h, "b")
        self.assertFalse(is_muted(h), "without the pending half R2 is a normal +5 step")
        self.assertEqual(h.get_prop("volume"), 80)


# ================================================== OSD, badge, banner, hint ===
class TestMuteOverlays(AuditTestCase):
    def test_mute_osd_text_badge_persistence_and_unmute_osd(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        install_volume(h)
        h.advance(1.0); chord(h)
        vs = h.volume_screen
        self.assertTrue(vs, "mute chord should show the mute OSD")
        self.assertIn("静音", plain(vs))
        self.assertIn("m 302 628 l 722 628 722 688 302 688", vs,
                      "mute OSD reuses the lower-centre volume zone")
        self.assertIn("\\p1", vs, "mute OSD draws the crossed-speaker icon")
        h.advance(2.5)
        vs = h.volume_screen
        self.assertTrue(vs, "the badge must persist after the OSD timer")
        self.assertIn("静音", plain(vs))
        self.assertNotIn("302 628", vs, "only the small corner badge remains")
        h.advance(0.3)
        key(h, "v"); key(h, "b")  # chord again: unmute -> normal volume OSD
        self.assertFalse(is_muted(h))
        vs = plain(h.volume_screen)
        self.assertIn("音量", vs)
        self.assertIn("80", vs)
        self.assertNotIn("静音", vs)
        h.advance(2.5)
        self.assertEqual(h.volume_screen, "", "unmuted: no OSD and no badge remain")

    def test_chord_in_list_with_volume_scope_both_shows_osd_and_badge(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, volume_scope="both"))
        install_volume(h)
        h.advance(1.0)
        key(h, "v")  # list volume OSD (scope both)
        self.assertIn("音量", plain(h.volume_screen))
        h.advance(0.05)
        key(h, "b")  # chord
        self.assertTrue(is_muted(h))
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertIn("静音", plain(h.volume_screen))
        h.advance(2.5)
        self.assertIn("静音", plain(h.volume_screen), "badge persists on the channel list")

    def test_badge_persists_in_list_and_playback_for_modern_and_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                kw = {"preload_script": BITMAP_RECORDER} if theme != "modern" else {}
                h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme=theme), **kw)
                install_volume(h)
                h.advance(1.0); chord(h)
                h.advance(2.5)  # OSD gone, corner badge stays
                self.assertIn("静音", plain(h.volume_screen))
                list_text = plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))
                self.assertIn("全部分组", list_text)
                h.press("A"); h.finish_load(); h.advance(0.1)
                self.assertIn("静音", plain(h.volume_screen), "badge stays during playback")
                h.press("B"); h.advance(0.2)
                self.assertIn("静音", plain(h.volume_screen), "badge stays after stopping to the list")
                list_text = plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))
                self.assertIn("全部分组", list_text)
                h.cleanup()

    def test_channel_banner_adds_mute_suffix_in_modern_and_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme=theme))
                install_volume(h)
                h.press("A"); h.finish_load()  # playback-restart -> channel banner
                chord(h)  # same instant: mute without advancing past the banner
                self.assertTrue(is_muted(h))
                h.execute("require('testapi').get().draw_play_overlay()")
                text = plain(h.screen)
                self.assertIn("线路 1/1 · 静音", text,
                              "%s channel banner must carry the mute suffix" % theme)
                h.cleanup()

    def test_playback_hint_lists_mute_chord_and_fits_modern_and_retro(self):
        needles = ("换台", "换线", "暂停", "收藏", "返回", "信息", "L2/R2音量", "同按静音")
        # modern: U.hints exposes shown/requested/needed; all 7 must fit in the 976..1000 px row
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.advance(3.2)
        self.assertIn("同按 静音", plain(h.screen))
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 7, "all 7 playback hints must be drawn: %r" % last)
        self.assertEqual(int(last.get("requested", 0)), 7)
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                             "the hint row must fit the panel width: %r" % last)
        h.cleanup()
        # retro: play_help_text must keep the volume item and render at a fitting size
        h = self.boot(MULTILINE_PLAYLIST, settings=dict(FAST, theme="amber"))
        h.press("A"); h.finish_load(); h.advance(3.2)
        c = compact(plain(h.screen))
        for needle in needles:
            self.assertTrue(needle in c, "retro playback hint strip is missing %r: %r" % (needle, c[-300:]))
        self.assertIn("同按静音", c)

    def test_listen_only_wake_keeps_the_mute_badge(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, listen_only="1"))
        install_volume(h)
        h.press("A"); h.finish_load()
        chord(h)  # muted while playing, before the screen blanks
        self.assertTrue(is_muted(h))
        h.advance(3.2)  # listen-only enters dark; badge is still armed on vol_ov
        self.assertTrue(bool(h.eval("require('testapi').get().state.listenDark")))
        h.press("UP")  # first key only wakes the screen (5 s peek)
        h.advance(0.2)
        self.assertIn("静音", plain(h.volume_screen), "the wake screen must show the mute badge")

    def test_wired_l2_r2_keys_use_the_volume_module_in_playback(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.assertEqual(h.eval("type(require('testapi').get().Volume)"), "table",
                         "tv.lua should expose Volume through testapi after wiring")
        h.press("L2")
        self.assertEqual(h.get_prop("volume"), 75, "L2 is a normal -5 step on the first press")
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), 80, "L2+R2 chord restores the pre-chord volume")
        self.assertTrue(bool(h.get_prop("mute")))
        self.assertTrue(bool(h.eval("require('testapi').get().Volume.is_muted()")))
        self.assertIn("静音", plain(h.volume_screen))
        h.advance(0.3)
        h.press("R2")
        self.assertFalse(bool(h.get_prop("mute")), "single R2 while muted unmutes")
        self.assertEqual(h.get_prop("volume"), 85)

    def test_wired_list_volume_keys_use_the_volume_module(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("L2")
        self.assertEqual(h.get_prop("volume"), 75)
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertTrue(bool(h.get_prop("mute")))
        self.assertIn("静音", plain(h.volume_screen))


# ============================================== persistence / settings contract ===
class TestMutePersistence(AuditTestCase):
    def test_mute_is_never_persisted_and_restart_starts_unmuted(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        install_volume(h)
        before = h.read_home("settings.txt") or ""
        h.advance(1.0); chord(h)
        self.assertTrue(is_muted(h))
        self.assertIsNone(h.eval("require('testapi').get().settings.mute"),
                          "mute must not become a settings field")
        self.assertNotIn("mute", (h.read_home("settings.txt") or "").lower())
        h.advance(2.5)
        self.assertNotIn("mute", (h.read_home("settings.txt") or "").lower())
        self.assertEqual(h.read_home("settings.txt") or "", before,
                         "mute toggling must not rewrite saved settings")
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        self.assertFalse(bool(h2.get_prop("mute")), "a fresh launch starts unmuted")
        self.assertFalse(bool(h2.eval("mp.get_property_bool('mute')")))

    def test_volume_step_persists_only_the_restored_level_via_debounce(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        install_volume(h)
        h.advance(1.0); chord(h)  # 80 -> 75 -> chord restores 80
        self.assertEqual(int(h.eval("require('testapi').get().settings.volume")), 80)
        self.assertEqual(h.eval("__mute_saves"), 0)
        h.advance(2.0)
        self.assertEqual(h.eval("__mute_saves"), 1)
        self.assertEqual(h.get_prop("volume"), 80)


if __name__ == "__main__":
    unittest.main(verbosity=2)
