# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-6 UI regressions for Tern TV (ui-auditor).

Covers:
  T1  goodbye animates in all five themes (frames at 0.1 s and 0.6 s differ),
      while the uiux25 non-detached quit-sound hold and any-key abort still work;
  T6  auto update check runs when an auto-play session ends and the list returns
      (and after a failure dialog returns to the list), with the 24 h stamp and
      the TERN_SELFUPDATE_AUTOCHECK opt-out preserved;
  T7  R2 ('b') no longer closes About or the licence/source viewer; L2/R2 reach
      Volume.volume_key like the list;
  UX-W the mute badge is right-anchored (\an6 at x+w-8) with fs20 text inside
      its 74x24 box in every theme, on the list and in playback;
  UX-X credits are two-line rows: name + licence on line 1, dimmed version/file
      on line 2; long bitmap rows are fitted without losing the licence;
  UX-Y the quit-dialog mascot sits fully inside the card, below the modern
      border / below the retro title rule;
  UX-Z About overview licence copy, and 最后：… from resume.txt right after
      launch; tv.lua stays at its 2400-line cap.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_audit6_ui -v
"""
from __future__ import annotations

import json
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_mascot import HEX_RECORDER, ORANGE, hexes  # noqa: E402

THEMES = ("modern", "dos386", "amber", "green", "mono")
RETRO = ("dos386", "amber", "green", "mono")
LICENCE_COPY = "许可：GPL-3.0-or-later · 见“许可”"
QUIT_LAST = "最后：CCTV-2"
RESUME_TEXT = "http://example.test/live/cctv2.m3u8\nkey=CCTV-2\ngroup=央视\n"

# Wrap Mascot.bitmap / Mascot.ass so the quit-dialog sprite placement can be
# asserted from the real draw calls without decoding the sprite pixels.
MASCOT_RECORDER = r'''
_MASCOT_DRAW = {}
local _M = require("mascot")
local _orig_bitmap, _orig_ass = _M.bitmap, _M.ass
_M.bitmap = function(c, theme, f, x, y, scale, ...)
  _MASCOT_DRAW[#_MASCOT_DRAW + 1] = { kind = "bitmap", theme = theme, frame = f, x = x, y = y, scale = scale or 1 }
  return _orig_bitmap(c, theme, f, x, y, scale, ...)
end
_M.ass = function(out, theme, f, x, y, scale, ...)
  _MASCOT_DRAW[#_MASCOT_DRAW + 1] = { kind = "ass", theme = theme, frame = f, x = x, y = y, scale = scale or 1 }
  return _orig_ass(out, theme, f, x, y, scale, ...)
end
'''


def open_menu_about(h):
    h.press("START"); h.press("DOWN", 4); h.press("A")


def open_quit_dialog(h):
    h.press("START"); h.press("DOWN", 5); h.press("A")


def confirm_quit(h):
    open_quit_dialog(h)
    h.press("RIGHT"); h.press("A")


def mascot_calls(h):
    raw = lua_to_py(h.eval("_MASCOT_DRAW")) or []
    return [dict(c) for c in raw]


def perch_draw(h):
    calls = [c for c in mascot_calls(h) if str(c.get("frame", "")).startswith("perch")]
    return calls[-1] if calls else None


def mascot_size(h, theme, frame="perch_sleek", scale=2):
    return tuple(lua_to_py(h.eval(
        '(function() local M=require("mascot"); return {M.size(%s, %s, %d)} end)()'
        % (json.dumps(theme), json.dumps(frame), scale))))


def bitmap_frame_widths(h, theme, texts):
    out = []
    for s in texts:
        out.append(float(h.eval("require('bitmap').new(%s):width(%s)"
                                % (h._lua_quote(theme), h._lua_quote(s)))))
    return out


def line_with(screen, needle):
    for l in plain(screen).splitlines():
        if needle in l:
            return l
    return None


# ============================================================ T1 goodbye ======
class TestGoodbyeAnimation(AuditTestCase):
    def _boot_theme(self, theme, **extra):
        settings = {**FAST, "theme": theme, "quit_anim": "1", "boot_anim": "off", "boot_sound": "off"}
        settings.update(extra)
        kw = {"settings": settings, "env": {"TERN_HOUR": "20"}}
        if theme != "modern":
            kw["preload_script"] = BITMAP_RECORDER
        return self.boot(DEFAULT_PLAYLIST, **kw)

    @staticmethod
    def _frame(h, theme):
        # Retro frames are the real 1024x768 BGRA frame written by Canvas:present;
        # modern frames are the ASS overlay data.
        return h.frame_path.read_bytes() if theme != "modern" else h.screen

    def test_goodbye_frames_at_0_1_and_0_6_differ_in_every_theme(self):
        for theme in THEMES:
            with self.subTest(theme=theme):
                h = self._boot_theme(theme)
                api = test_api(h)
                confirm_quit(h)
                self.assertTrue(bool(api.state.goodbye), "%s: goodbye did not start" % theme)
                h.advance(0.1)
                first = self._frame(h, theme)
                self.assertTrue(first, "%s: empty frame at 0.1 s" % theme)
                h.advance(0.5)
                second = self._frame(h, theme)
                self.assertTrue(second, "%s: empty frame at 0.6 s" % theme)
                self.assertNotEqual(first, second,
                                    "%s: goodbye is still a frozen frame at 0.1 s vs 0.6 s" % theme)
                self.assertTrue(bool(api.state.goodbye), "%s: goodbye ended before 1 s" % theme)
                h.advance(0.6)
                self.assertEqual(h.exits, 1, "%s: goodbye must still finish after about 1 s" % theme)
                self.assertIsNone(api.state.goodbye)
                h.cleanup()

    def test_retro_goodbye_still_animates_content_not_only_pixels(self):
        # DOS 386 starts as a plain blue/black wipe; at 0.6 s it must have text.
        h = self._boot_theme("dos386")
        confirm_quit(h)
        h.advance(0.65)
        texts = bitmap_texts(h)
        self.assertTrue(any("Saving settings" in t or "C:\\>EXIT" in t for t in texts),
                        "DOS goodbye at 0.6 s still shows the pre-wipe frame: %r" % (texts[-6:],))
        h.press("A")
        self.assertEqual(h.exits, 1)
        h.cleanup()

    def test_goodbye_animates_while_quit_sound_holds_and_any_key_aborts(self):
        st = {**FAST, "quit_anim": "1", "boot_sound": "both", "boot_anim": "off"}
        h = self.boot(DEFAULT_PLAYLIST, settings=st, env={"TERN_HOUR": "20"})
        api = test_api(h)
        confirm_quit(h)
        qc = [c for c in h.async_calls
              if str((c.get("args") or {}).get("args", [""])[-1]).endswith("quit-modern-standard-g1.wav")]
        self.assertEqual(len(qc), 1, h.async_calls)
        self.assertFalse(bool(qc[0]["args"].get("detach")),
                         "uiux25: quit sound must stay non-detached so skip can abort it")
        qidx = [i for i, c in enumerate(h.async_calls) if c["id"] == qc[0]["id"]][0]
        h.advance(0.1)
        f1 = h.screen
        h.advance(0.5)
        f2 = h.screen
        self.assertNotEqual(f1, f2, "goodbye must animate during the first second even with a quit clip")
        h.advance(0.6)  # 1.2 s elapsed: past the 1.0 s visual, inside the sound hold
        self.assertTrue(bool(api.state.goodbye), "uiux25: goodbye must hold until on_done")
        self.assertEqual(h.exits, 0)
        h.complete_subprocess(index=qidx)
        h.advance(0.1)
        self.assertEqual(h.exits, 1, "after on_done the goodbye exits")
        self.assertEqual(int(getattr(h.H, "abort_count", 0) or 0), 0,
                         "natural end must let the non-detached quit sound finish")
        h.cleanup()

        # Any key still quits immediately and aborts the sound, even after the
        # animated frames have started painting.
        h2 = self.boot(DEFAULT_PLAYLIST, settings=st, env={"TERN_HOUR": "20"})
        api2 = test_api(h2)
        confirm_quit(h2)
        qc2 = [c for c in h2.async_calls
               if str((c.get("args") or {}).get("args", [""])[-1]).endswith("quit-modern-standard-g1.wav")]
        self.assertEqual(len(qc2), 1)
        h2.advance(0.3)
        h2.press("A")
        self.assertIsNone(api2.state.goodbye)
        self.assertEqual(h2.exits, 1, "any key must still skip the goodbye at once")
        self.assertGreaterEqual(int(getattr(h2.H, "abort_count", 0) or 0), 1)
        self.assertTrue(bool(h2.async_calls[[i for i, c in enumerate(h2.async_calls) if c["id"] == qc2[0]["id"]][0]]["aborted"]))
        h2.cleanup()


# ======================================================= T6 auto update check =
class TestAutoCheckAfterPlayback(AuditTestCase):
    def _auto_play(self, env=None):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "start_mode": "auto"},
                      env=env if env is not None else {"TERN_SELFUPDATE_AUTOCHECK": "1"})
        api = test_api(h)
        h.advance(0.6)
        if api.state.playing:
            h.finish_load()
        h.advance(0.2)
        self.assertTrue(bool(api.state.playing), "auto-play test fixture did not start playback")
        self.assertTrue(bool(api.state.loaded))
        return h, api

    @staticmethod
    def _checks(h):
        return [c for c in h.async_calls if len((c.get("args") or {}).get("args") or []) > 2
                and (c["args"]["args"][2] == "check")]

    def test_auto_play_user_gets_check_when_stopping_to_list(self):
        h, api = self._auto_play()
        # At the 15 s mark the channel is playing, so the timer must stay idle.
        h.advance(16.0)
        self.assertTrue(bool(api.state.playing))
        self.assertEqual(len(h.async_calls), 0,
                         "auto-check must not run mid-playback (the 15 s timer is blocked)")
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "idle")
        # Stopping playback shows the list -> the deferred auto check runs once.
        h.press("B")
        h.advance(0.6)
        self.assertFalse(bool(api.state.playing))
        self.assertIn("全部分组", plain(h.screen))
        checks = self._checks(h)
        self.assertEqual(len(checks), 1, h.async_calls)
        self.assertEqual(len(h.async_calls), 1, h.async_calls)
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "checking")
        # A second list return inside 24 h must not start another request.
        h.advance(0.5)
        self.assertEqual(len(h.async_calls), 1)
        h.cleanup()

    def test_failure_dialog_returning_to_list_triggers_check(self):
        h, api = self._auto_play()
        h.advance(16.0)
        self.assertEqual(len(h.async_calls), 0)
        h.emit_end_file("error", error="network")
        h.advance(0.2)
        self.assertIsNotNone(api.state.fail, "a single-line channel failure must show the fail dialog")
        self.assertFalse(bool(api.state.playing))
        self.assertEqual(len(h.async_calls), 0, "the fail dialog itself is not the list yet")
        h.press("B")  # 返回列表
        h.advance(0.4)
        self.assertIsNone(api.state.fail)
        self.assertIn("全部分组", plain(h.screen))
        self.assertEqual(len(self._checks(h)), 1, h.async_calls)
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "checking")
        h.cleanup()

    def test_recent_24h_stamp_still_suppresses_the_list_return_check(self):
        h, api = self._auto_play()
        h.write_home(".selfupdate/last_check", str(int(time.time()) - 3600))
        h.advance(16.0)
        h.press("B")
        h.advance(0.6)
        self.assertFalse(bool(api.state.playing))
        self.assertEqual(len(h.async_calls), 0, "a stamp younger than 24 h must win over the list trigger")
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "idle")
        h.cleanup()

    def test_env_opt_out_still_disables_the_new_list_triggers(self):
        h, api = self._auto_play(env={"TERN_SELFUPDATE_AUTOCHECK": "0"})  # harness test default
        h.advance(16.0)
        h.press("B")
        h.advance(0.6)
        self.assertFalse(bool(api.state.playing))
        self.assertEqual(len(h.async_calls), 0, "TERN_SELFUPDATE_AUTOCHECK=0 must keep timing tests deterministic")
        h.cleanup()

    def test_initial_idle_list_still_waits_for_the_15s_timer(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={"TERN_SELFUPDATE_AUTOCHECK": "1"})
        api = test_api(h)
        h.advance(14.9)
        self.assertEqual(len(h.async_calls), 0, "showing the initial list must not start an immediate check")
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "idle")
        h.advance(0.2)
        self.assertEqual(len(self._checks(h)), 1, h.async_calls)
        self.assertEqual(str(lua_to_py(api.state.selfUpdate).get("phase")), "checking")
        h.advance(1.0)
        self.assertEqual(len(h.async_calls), 1, "the timer and list triggers must never double-request")
        h.cleanup()

    def test_tv_lua_line_cap_and_no_new_t6_locals_crowding(self):
        src = (HERE.parent / "src" / "tv.lua").read_text(encoding="utf-8")
        self.assertLessEqual(len(src.splitlines()), 2400, "tv.lua must stay within its 2400-line cap")
        self.assertIn("auto_check_on_list", src)


# ============================================================= T7 R2 in About =
class TestAboutVolumeKeys(AuditTestCase):
    LICENSE = "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\nGPL-3.0-or-later LICENSE TEXT\n"

    def test_r2_keeps_about_and_viewer_open_and_uses_volume_module(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"LICENSE": self.LICENSE})
        api = test_api(h)
        open_menu_about(h)
        self.assertIsNotNone(api.state.about)
        v0 = h.get_prop("volume")
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), v0 + 5, "R2 must raise the volume on the About screen")
        self.assertIsNotNone(api.state.about, "R2 must not close About")
        self.assertEqual(str(api.state.about.tab), "overview")
        h.advance(0.3)
        h.press("L2")
        self.assertEqual(h.get_prop("volume"), v0, "L2 must lower the volume")
        self.assertIsNotNone(api.state.about)
        h.advance(0.3)
        h.press("R1"); h.press("R1")
        self.assertEqual(str(api.state.about.tab), "license")
        h.press("X")  # 许可证全文
        self.assertIsNotNone(api.state.about.viewer, "X must still open the licence viewer")
        h.advance(0.3)
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), v0 + 5, "R2 must work inside the licence viewer")
        self.assertIsNotNone(api.state.about.viewer, "R2 must not close the licence viewer")
        self.assertEqual(str(api.state.about.tab), "license")
        h.advance(0.3)
        h.press("L2")
        self.assertEqual(h.get_prop("volume"), v0)
        self.assertIsNotNone(api.state.about.viewer)
        h.press("B")  # raw x: close the viewer, stay on About
        self.assertIsNone(api.state.about.viewer)
        self.assertIsNotNone(api.state.about)
        h.press("R2")  # back on the licence tab: still only volume
        self.assertEqual(h.get_prop("volume"), v0 + 5)
        self.assertIsNotNone(api.state.about)
        self.assertEqual(str(api.state.about.tab), "license")
        h.press("B")
        self.assertIsNone(api.state.about, "B must still close About")
        h.cleanup()

    def test_retro_r2_keeps_about_and_viewer_open(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "theme": "amber"},
                      home_files={"LICENSE": self.LICENSE}, preload_script=BITMAP_RECORDER)
        api = test_api(h)
        open_menu_about(h)
        v0 = h.get_prop("volume")
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), v0 + 5)
        self.assertIsNotNone(api.state.about, "R2 must not close retro About")
        h.advance(0.3)
        h.press("R1"); h.press("R1")
        h.press("X")
        self.assertIsNotNone(api.state.about.viewer, "X opens the retro licence viewer")
        reset_bitmap_texts(h)
        h.advance(0.3)
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), v0 + 10)
        self.assertIsNotNone(api.state.about.viewer, "R2 must not close the retro licence viewer")
        self.assertIsNotNone(api.state.about)
        h.press("B")
        self.assertIsNone(api.state.about.viewer)
        self.assertIsNotNone(api.state.about)
        h.press("B")
        self.assertIsNone(api.state.about)
        h.cleanup()


# ============================================================== UX-W mute badge =
class TestMuteBadgeLayout(AuditTestCase):
    BOX_X, BOX_W, BOX_H, BOX_Y = 942, 74, 24, 4

    def _badge(self, theme, playing=False):
        kw = {"settings": dict(FAST, theme=theme)}
        if theme != "modern":
            kw["preload_script"] = BITMAP_RECORDER
        h = self.boot(DEFAULT_PLAYLIST, **kw)
        if playing:
            h.press("A"); h.finish_load(); h.advance(0.1)
        h.press("L2"); h.press("R2")  # chord within 200 ms -> muted
        self.assertTrue(bool(test_api(h).Volume.is_muted()), "%s: mute chord did not mute" % theme)
        h.advance(2.6)  # the 420x60 mute OSD is gone; only the corner badge remains
        return h

    def _assert_badge(self, h, theme):
        vs = h.volume_screen
        self.assertTrue(vs, "%s: mute badge missing" % theme)
        self.assertIn("静音", plain(vs))
        badge = [l for l in vs.splitlines() if "静音" in l]
        self.assertEqual(len(badge), 1, "%s: expected one mute badge text line: %r" % (theme, badge))
        raw = badge[0]
        # UX-W: right-anchored at x+w-8, vertically centred in the 24 px box.
        self.assertIn(r"\an6\pos(1008,16)", raw, "%s: badge is not right-anchored at x+w-8: %s" % (theme, raw))
        self.assertNotIn(r"\an5", raw, "%s: old centre anchor still present" % theme)
        self.assertIn(r"\fs20", raw, "%s: badge text must be the 20 px size" % theme)
        expected_font = "Noto Sans SC" if theme == "modern" else "Unifont"
        self.assertIn("\\fn" + expected_font, raw, "%s: badge lost its theme font: %s" % (theme, raw))
        # Fit arithmetic: the two 20 px CJK glyphs span 40 px, ending at x+w-8 = 1008.
        text_right = self.BOX_X + self.BOX_W - 8
        text_left = text_right - 2 * 20
        box_left, box_right = self.BOX_X, self.BOX_X + self.BOX_W
        icon_left = box_left + 7
        icon_right = icon_left + int(20 * 0.7 + 0.5)  # mute_icon scale 0.7, widest x = 20
        self.assertGreaterEqual(text_left, icon_right + 2,
                                "%s: fs20 静音 would overlap the speaker icon (text starts %d, icon ends %d)"
                                % (theme, text_left, icon_right))
        self.assertGreaterEqual(text_left, box_left + 2, "%s: text overflows the box's left edge" % theme)
        self.assertLessEqual(text_right, box_right - 8, "%s: text overflows the box's right edge" % theme)
        self.assertGreaterEqual(16 - 10, self.BOX_Y + 2, "%s: text overflows the box's top edge" % theme)
        self.assertLessEqual(16 + 10, self.BOX_Y + self.BOX_H - 2, "%s: text overflows the box's bottom edge" % theme)

    def test_badge_is_right_anchored_inside_its_box_in_every_theme_on_the_list(self):
        for theme in THEMES:
            with self.subTest(theme=theme):
                h = self._badge(theme)
                self._assert_badge(h, theme)
                h.cleanup()

    def test_badge_stays_inside_its_box_in_every_theme_in_playback(self):
        for theme in THEMES:
            with self.subTest(theme=theme):
                h = self._badge(theme, playing=True)
                self._assert_badge(h, theme)
                h.cleanup()


# ============================================================== UX-X credits ===
class TestCreditsTwoLineRows(AuditTestCase):
    def _boot_credits(self, theme):
        kw = {"settings": dict(FAST, theme=theme), "env": {"TERN_HWDEC_BUNDLE": "1"}}
        if theme != "modern":
            kw["preload_script"] = BITMAP_RECORDER
        h = self.boot(DEFAULT_PLAYLIST, **kw)
        open_menu_about(h)
        h.press("R1"); h.press("R1"); h.press("R1")
        return h

    def test_credit_rows_put_name_and_licence_first_then_version_or_file(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        rows = lua_to_py(h.eval(
            "(function() local A=require('about'); local api=require('testapi').get(); return A.credit_rows(api) end)()"))
        rows = [dict(r) for r in rows]
        self.assertGreater(len(rows), 70)
        by_name = {str(r.get("name")): r for r in rows if r.get("name")}
        self.assertEqual(str(by_name["gptokeyb"]["label"]), "gptokeyb · GPL-2.0-or-later")
        self.assertEqual(str(by_name["gptokeyb"]["sub"]), "PortMaster / 设备固件（未随附）")
        self.assertEqual(str(by_name["SDL2"]["label"]), "SDL2 · zlib（系统）")
        self.assertIn("SDL-release-2.28.5-0-g15ead9a40", str(by_name["SDL2"]["sub"]))
        self.assertEqual(str(by_name["Liberation Sans Regular"]["label"]), "Liberation Sans Regular · SIL OFL 1.1")
        self.assertEqual(str(by_name["Liberation Sans Regular"]["sub"]), "LiberationSans-Regular.ttf")
        self.assertEqual(str(by_name["Fusion Pixel Font, 12 px proportional, zh_hans"]["label"]),
                         "Fusion Pixel Font, 12 px proportional, zh_hans · SIL OFL 1.1")
        self.assertIn("fusion-pixel-12px-proportional-zh_hans.ttf", str(by_name["Fusion Pixel Font, 12 px proportional, zh_hans"]["sub"]))
        self.assertIn("GPL-2.0-or-later", str(by_name["mpv (modified)"]["label"]))
        self.assertIn("mpv 0.42.0", str(by_name["mpv (modified)"]["sub"]))
        # Every entry's line 1 ends with its (shortened) licence and never the version.
        for r in rows:
            if r.get("section") or not r.get("name"):
                continue
            lic = str(r.get("license_short") or r.get("license") or "")
            self.assertTrue(str(r["label"]).endswith(lic), "licence lost on line 1: %r" % (r,))
            self.assertTrue(str(r["sub"]), "line 2 version/file missing: %r" % (r,))
            self.assertNotIn(" · " + str(r.get("version") or "") + " · ", str(r["label"]))
        h.cleanup()

    def test_credit_line_fit_shortens_the_name_but_keeps_the_licence(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval(r'''
          (function()
            local A = require('about')
            local function measure(s) return #s end
            local function fit(s, maxw)
              if #s <= maxw then return s end
              return s:sub(1, maxw - 1) .. "…"
            end
            local row = { label = string.rep("N", 80) .. " · SIL OFL 1.1", name = string.rep("N", 80), license_short = "SIL OFL 1.1" }
            local line = A.credit_line(row, 40, measure, fit)
            local plain = A.credit_line({ label = "SDL2 · zlib（系统）" }, 40, measure, fit)
            return { line = line, plain = plain, show_modern = A.credit_show("modern"), show_retro = A.credit_show("amber") }
          end)()
        '''))
        self.assertTrue(str(out["line"]).endswith(" · SIL OFL 1.1"), out["line"])
        self.assertIn("…", str(out["line"]))
        self.assertLessEqual(len(str(out["line"])) - len(" · SIL OFL 1.1"), 40 - len(" · SIL OFL 1.1"))
        self.assertEqual(str(out["plain"]), "SDL2 · zlib（系统）")
        self.assertEqual(int(out["show_modern"]), 12)
        self.assertEqual(int(out["show_retro"]), 8)
        h.cleanup()

    def test_modern_credits_render_two_lines_with_full_licences(self):
        h = self._boot_credits("modern")
        lines = plain(h.screen).splitlines()

        def pair(a, b):
            self.assertIn(a, lines)
            i = lines.index(a)
            self.assertTrue(i + 1 < len(lines), "second line missing after %r" % a)
            self.assertEqual(lines[i + 1], b, "row %r must be followed by its dimmed version/file" % a)

        pair("gptokeyb · GPL-2.0-or-later", "PortMaster / 设备固件（未随附）")
        pair("SDL2 · zlib（系统）", "device SDL 2.28.5 (SDL-release-2.28.5-0-g15ead9a40)")
        pair("Liberation Sans Regular · SIL OFL 1.1", "LiberationSans-Regular.ttf")
        pair("Fusion Pixel Font, 12 px proportional, zh_hans · SIL OFL 1.1",
             "fusion-pixel-12px-proportional-zh_hans.ttf")
        self.assertNotIn("SDL2 · device SDL", "\n".join(lines), "old single-line credit layout still present")
        # The old layout dropped the licence; every visible credit line 1 keeps one.
        # Scroll to the full (hardware decode) block: section rows and two-line rows render there too.
        h.press("DOWN", 12)
        lines = plain(h.screen).splitlines()
        nrows = len(lua_to_py(h.eval("require('about').credit_rows(require('testapi').get())")))
        self.assertEqual(int(h.eval("require('testapi').get().state.about.scroll")), 13,
                         "12 rows per page: 12 DOWN presses move the window by 12 rows")
        self.assertIn("mpv (modified) · GPL-2.0-or-later", lines)
        self.assertIn("hbiyik/mpv mpp @ a803550… (mpv 0.42.0)", lines)
        self.assertIn("FFmpeg / ffmpeg-rockchip (modified) · GPL-3.0-or-later", lines)
        h.press("DOWN", 200)
        self.assertEqual(int(h.eval("require('testapi').get().state.about.scroll")), nrows - 12 + 1,
                         "the end scroll must clamp at the last full page of two-line rows")
        h.cleanup()

    def test_retro_credits_render_two_lines_fitted_without_cutting_the_licence(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = self._boot_credits(theme)
                # Force one fresh redraw at scroll 1 so the capture is the top page only.
                h.press("DOWN")
                reset_bitmap_texts(h)
                h.press("UP")
                entries = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
                entries = [(int(e.get("x", 0)), int(e.get("y", 0)), str(e.get("s", ""))) for e in entries]
                texts = [e[2] for e in entries]
                for needle in ("SDL2 · zlib（系统）", "Liberation Sans Regular · SIL OFL 1.1",
                               "Fusion Pixel Font, 12 px proportional, zh_hans · SIL OFL 1.1",
                               "PortMaster / 设备固件（未随附）",
                               "device SDL 2.28.5 (SDL-release-2.28.5-0-g15ead9a40)",
                               "fusion-pixel-12px-proportional-zh_hans.ttf",
                               "LiberationSans-Regular.ttf"):
                    self.assertIn(needle, texts, "%s: missing %r in %r" % (theme, needle, texts))
                self.assertFalse(any(t.startswith("SDL2 · device SDL") for t in texts),
                                 "%s: old single-line credits still rendered" % theme)
                # Line 2 sits directly under line 1 (same x, y+16) and is a separate row.
                def pos(s):
                    for x, y, t in entries:
                        if t == s:
                            return x, y
                    return None
                x1, y1 = pos("SDL2 · zlib（系统）")
                x2, y2 = pos("device SDL 2.28.5 (SDL-release-2.28.5-0-g15ead9a40)")
                self.assertEqual((x1, y1 + 16), (x2, y2),
                                 "%s: version/file must be the dimmed second line under SDL2" % theme)
                xf, yf = pos("Fusion Pixel Font, 12 px proportional, zh_hans · SIL OFL 1.1")
                xg, yg = pos("fusion-pixel-12px-proportional-zh_hans.ttf")
                self.assertEqual((xf, yf + 16), (xg, yg))
                # Page 1 ends with row 8 (pypinyin) at y=302, its version at y=318, above
                # the hint rule at y=356; the footer hint stays outside the rows.
                xp, yp = pos("pypinyin data · MIT")
                xv, yv = pos("pypinyin 0.55.0")
                self.assertEqual(y1 + 5 * 34, yp, "%s: 8 two-line rows must fit on page 1" % theme)
                self.assertEqual(yp + 16, yv)
                self.assertEqual(xp, xv)
                self.assertLessEqual(yv + 16, 356, "%s: last credit row overlaps the hint rule" % theme)
                widths = bitmap_frame_widths(h, theme, texts)
                self.assertTrue(widths)
                self.assertLessEqual(max(widths), 488,
                                     "%s: a credits line is wider than the 488 px shell: %r"
                                     % (theme, [(t, w) for t, w in zip(texts, widths) if w > 488]))
                # Scrolling: 8 two-line rows per page; the 9th row starts the next page.
                h.press("DOWN", 7)
                reset_bitmap_texts(h)
                h.press("UP"); h.press("DOWN")  # redraw at scroll 8
                page2 = bitmap_texts(h)
                self.assertIn("Guovin iptv-api · 第三方节目源", page2)
                self.assertIn("YueChan Live · 第三方节目源", page2)
                self.assertNotIn("gptokeyb · GPL-2.0-or-later", page2)
                h.cleanup()


# ======================================================== UX-Y quit mascot =====
class TestQuitDialogMascot(AuditTestCase):
    def test_modern_mascot_is_fully_inside_the_quit_card_below_its_border(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, preload_script=MASCOT_RECORDER)
        open_quit_dialog(h)
        self.assertIn("退出 Tern TV？", plain(h.screen))
        call = perch_draw(h)
        self.assertIsNotNone(call, "modern quit dialog perch mascot was not drawn")
        self.assertEqual(str(call["kind"]), "ass")
        mw, mh = mascot_size(h, "modern")
        self.assertEqual(mw, 66, "modern outlined perch width changed; adjust the fit check")
        # The outer card border: the x=24..1000, y=80.. rect (U.box line).
        shapes = ass_items(h.screen)
        cards = [s for s in shapes if s["shape"] and s["x0"] == 24 and s["x1"] == 1000 and s["y0"] == 80]
        self.assertTrue(cards, "quit card border not found in the modern ASS")
        card_bottom = max(s["y1"] for s in cards)
        x, y = int(call["x"]), int(call["y"])
        self.assertGreaterEqual(y, 82, "mascot top must be below the 2 px card border at y=80")
        self.assertLessEqual(y + mh, card_bottom - 2, "mascot extends past the card's bottom border")
        self.assertGreaterEqual(x, 26, "mascot extends past the card's left border")
        self.assertLessEqual(x + mw, 998, "mascot extends past the card's right border")
        # Pixel proof: the orange bill shapes of the sprite are all inside the card
        # and none sits above the border (the old placement straddled y=80).
        orange = [s for s in shapes if s["shape"] and s["rgb"] == ORANGE and s["x0"] >= 850]
        self.assertTrue(orange, "modern quit mascot orange bill pixels missing")
        self.assertTrue(all(s["y0"] >= 82 for s in orange),
                        "mascot pixels are above/on the card border: %r" % [(s["x0"], s["y0"]) for s in orange if s["y0"] < 82])
        self.assertTrue(all(s["y1"] <= card_bottom - 2 for s in orange))
        h.cleanup()

    def test_modern_mascot_stays_inside_the_card_when_the_quit_line_is_present(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, preload_script=MASCOT_RECORDER,
                      home_files={"resume.txt": RESUME_TEXT, "watch_time.txt": "date=%s\nseconds=48\n" % time.strftime("%Y-%m-%d")})
        open_quit_dialog(h)
        self.assertIn(QUIT_LAST, plain(h.screen))
        call = perch_draw(h)
        self.assertIsNotNone(call)
        mw, mh = mascot_size(h, "modern")
        shapes = ass_items(h.screen)
        cards = [s for s in shapes if s["shape"] and s["x0"] == 24 and s["x1"] == 1000 and s["y0"] == 80]
        card_bottom = max(s["y1"] for s in cards)
        self.assertGreaterEqual(int(call["y"]), 82)
        self.assertLessEqual(int(call["y"]) + mh, card_bottom - 2)
        h.cleanup()

    def test_retro_mascot_sits_below_the_title_rule_and_inside_the_shell(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme=theme),
                              preload_script=MASCOT_RECORDER + HEX_RECORDER)
                h.execute("_BITMAP_HEX = {}")
                open_quit_dialog(h)
                call = perch_draw(h)
                self.assertIsNotNone(call, "%s: quit dialog perch mascot was not drawn" % theme)
                self.assertEqual(str(call["kind"]), "bitmap")
                mw, mh = mascot_size(h, theme)
                x, y = int(call["x"]), int(call["y"])
                self.assertEqual(y % 2, 0)
                # shell(): title rule at y=28 (1 px), card x=4..508, content ends at 356.
                self.assertGreater(y, 28, "%s: mascot still sits on the y=28 title rule" % theme)
                self.assertLessEqual(y + mh, 354, "%s: mascot bottom leaves the shell content area" % theme)
                self.assertGreaterEqual(x, 6)
                self.assertLessEqual(x + mw, 506)
                pix = hexes(h)
                self.assertTrue(pix, "%s: no bitmap pixels recorded for the quit dialog" % theme)
                if theme == "amber":
                    # Cap colour 2E1700 is the mascot's only use in the dialog: no
                    # cap pixel may be drawn on/above the rule any more.
                    caps = [e for e in pix if e["hex"] == "2E1700"]
                    self.assertTrue(caps, "amber mascot cap pixels missing")
                    self.assertTrue(all(e["y"] >= 32 for e in caps),
                                    "amber mascot cap still overlaps the title rule: %r"
                                    % [(e["x"], e["y"]) for e in caps if e["y"] < 32][:5])
                h.cleanup()


# ============================================================ UX-Z copy =========
class TestQuitAndAboutCopy(AuditTestCase):
    def test_about_overview_points_at_the_licence_tab_in_every_theme(self):
        for theme in THEMES:
            with self.subTest(theme=theme):
                kw = {"settings": dict(FAST, theme=theme)}
                if theme != "modern":
                    kw["preload_script"] = BITMAP_RECORDER
                h = self.boot(DEFAULT_PLAYLIST, **kw)
                open_menu_about(h)
                if theme == "modern":
                    text = plain(h.screen)
                else:
                    text = "\n".join(bitmap_texts(h))
                self.assertIn(LICENCE_COPY, text, "%s: About overview licence line missing" % theme)
                self.assertNotIn("开源许可见 THIRD_PARTY.md", text,
                                 "%s: old THIRD_PARTY.md pointer must be gone" % theme)
                self.assertIn("许可", text)
                h.cleanup()

    def test_quit_dialog_falls_back_to_resume_txt_right_after_launch(self):
        # start_mode=first skips resume_apply, so state.lastKey is empty: the
        # fallback must read the key from resume.txt itself.
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                kw = {"settings": dict(FAST, theme=theme, start_mode="first"),
                      "home_files": {"resume.txt": RESUME_TEXT}}
                if theme != "modern":
                    kw["preload_script"] = BITMAP_RECORDER
                h = self.boot(DEFAULT_PLAYLIST, **kw)
                api = test_api(h)
                self.assertIsNone(api.state.lastKey, "fixture: start_mode=first must not load lastKey")
                line = str(h.eval("require('testapi').get().Quit.dialog_line()"))
                self.assertIn(QUIT_LAST, line, "quit.dialog_line must fall back to resume.txt")
                open_quit_dialog(h)
                if theme == "modern":
                    text = plain(h.screen)
                else:
                    text = "\n".join(bitmap_texts(h))
                self.assertIn(QUIT_LAST, text, "%s: quit dialog does not show 最后：… right after launch" % theme)
                h.cleanup()

    def test_quit_dialog_prefers_the_channel_played_this_session(self):
        # resume.txt says CCTV-2, but this session played CCTV-1: the played
        # channel (state.lastRow) must win over the resume fallback.
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, start_mode="first"),
                      home_files={"resume.txt": RESUME_TEXT})
        h.press("A"); h.finish_load(); h.advance(0.1)
        h.press("B"); h.advance(0.3)
        open_quit_dialog(h)
        text = plain(h.screen)
        self.assertIn("最后：CCTV-1", text)
        self.assertNotIn("最后：CCTV-2", text)
        h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
