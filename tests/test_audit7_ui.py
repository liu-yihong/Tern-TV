# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-7 U1 + U6 UI regressions for Tern TV.

U1 - DOS 386 goodbye: the first 250 ms is a top-down black wipe over the list
     frame that was on screen (previously 'bg' was painted on an empty blue
     canvas, so the wipe was invisible).  Tests drive src/bootseq.lua directly
     for t=0/100/200/250 and through the real quit flow for the raw frame.
     AUDIT-8 V6: a booted app captures the real list; these U1 probes use a
     standalone fallback BootSeq (no capture) to cover draw_dos_list, while
     tests/test_radio_wording.py verifies the real-list capture path.
U6 - About overview footer parity: retro themes use the same five hints in the
     same order as modern ('A 检查新版本  X 重播开机动画  Y 查看更新内容
     L1/R1 切换  B 返回', B last, Y only when What's New notes exist) and the
     hint line fits the 512 px bitmap canvas (476 px / 382 px wide < 488 px).

The old retro hint assertion in tests/test_selfupdate_lua.py:688
('A 检查新版本   B 返回') is intentionally NOT edited here (lead owns it).

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_audit7_ui -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_section5_features import VERSION, _update_info  # noqa: E402

RETRO = ("dos386", "amber", "green", "mono")
NOTES_FILES = {"VERSION": VERSION, ".selfupdate/update.json": _update_info()}

# The five overview hints in the canonical (modern) order.
EXPECTED_HINTS = [
    ("A", "检查新版本"),
    ("X", "重播开机动画"),
    ("Y", "查看更新内容"),
    ("L1/R1", "切换"),
    ("B", "返回"),
]
EXPECTED_HINT_TEXT = "   ".join("%s %s" % kv for kv in EXPECTED_HINTS)
NO_NOTES_HINT_TEXT = "   ".join("%s %s" % kv for kv in EXPECTED_HINTS[:2] + EXPECTED_HINTS[3:])


def open_about(h):
    h.press("START"); h.press("DOWN", 4); h.press("A")


def confirm_quit(h):
    h.press("START"); h.press("DOWN", 5); h.press("A")
    h.press("RIGHT"); h.press("A")


def modern_footer_pairs(h):
    """[(key, label), ...] of the modern bottom footer (U.hints at y=732)."""
    items = [l["text"] for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
    return [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]


def retro_footer_entry(h):
    """(x, text) of the last bitmap footer hint (shell hint is drawn at y=362)."""
    raw = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
    rows = [(int(e.get("x", 0)), str(e.get("s", ""))) for e in raw if int(e.get("y", -1)) == 362]
    return rows[-1] if rows else (None, None)


def bitmap_width(h, theme, text):
    return float(h.eval("require('bitmap').new(%s):width(%s)"
                        % (h._lua_quote(theme), h._lua_quote(text))))


def pixel_colours(raw):
    """Distinct RGB triples in a raw BGRA frame (present() expands 1024x768)."""
    return {raw[i:i + 3] for i in range(0, len(raw), 4)}


def screen_pixel(raw, x, y):
    """RGB triple at a 1024x768 screen coordinate of a presented BGRA frame."""
    o = (y * 1024 + x) * 4
    return (raw[o + 2], raw[o + 1], raw[o])


def screen_row_black(raw, y):
    o = y * 1024 * 4
    return all(raw[i] == 0 and raw[i + 1] == 0 and raw[i + 2] == 0
               for i in range(o, o + 1024 * 4, 4))


# ============================================================ U1 DOS wipe =====
U1_PROBE = r'''
(function()
  local B = _FB or require('testapi').get().BootSeq
  local ffi, bit = require('ffi'), require('bit')
  local function grab(t)
    local c = B.draw_quit('dos386', { saved = true, bye = '晚安' }, t)
    local s = ffi.new('uint32_t[?]', 512 * 384)
    ffi.copy(s, c.pix, 512 * 384 * 4)   -- Canvas buffers are shared/reused
    return s
  end
  local cs = {}
  for _, t in ipairs({ 0, 100, 200, 250 }) do cs[t] = grab(t) end
  local function nonblack(s, y0, y1)
    local n = 0
    for y = y0, y1 do for x = 0, 511 do
      if bit.band(s[y * 512 + x], 0x00FFFFFF) ~= 0 then n = n + 1 end
    end end
    return n
  end
  local function nonbg(s, y0, y1)
    local n = 0
    for y = y0, y1 do for x = 0, 511 do
      if s[y * 512 + x] ~= 0xFF0000AA then n = n + 1 end
    end end
    return n
  end
  local function colours(s)
    local seen, n = {}, 0
    for i = 0, 512 * 384 - 1 do
      local v = tonumber(s[i])
      if not seen[v] then seen[v] = true; n = n + 1 end
    end
    return n
  end
  local function leading_black(s)
    local n = 0
    for y = 0, 383 do
      local all = true
      for x = 0, 511 do
        if bit.band(s[y * 512 + x], 0x00FFFFFF) ~= 0 then all = false; break end
      end
      if all then n = n + 1 else break end
    end
    return n
  end
  local function has(s, want)
    for i = 0, 512 * 384 - 1 do if tonumber(s[i]) == want then return true end end
    return false
  end
  local out = {}
  for _, t in ipairs({ 0, 100, 200, 250 }) do
    local s = cs[t]
    out['t' .. t] = {
      leading_black = leading_black(s), nonblack = nonblack(s, 0, 383),
      nonbg = nonbg(s, 0, 383), colours = colours(s),
      nonblack_low = nonblack(s, 153, 383), nonbg_low = nonbg(s, 153, 383),
    }
  end
  local diff = 0
  for y = 153, 383 do for x = 0, 511 do
    if cs[0][y * 512 + x] ~= cs[100][y * 512 + x] then diff = diff + 1 end
  end end
  out.lower_diff_0_100 = diff
  out.term_nonblack_below30 = nonblack(cs[250], 30, 383)
  out.t0_has_bg = has(cs[0], 0xFF0000AA)
  out.t0_has_focus = has(cs[0], 0xFF00AAAA)
  out.t0_has_title = has(cs[0], 0xFFFFFF55)
  out.t250_has_bg = has(cs[250], 0xFF0000AA)
  out.t250_has_focus = has(cs[250], 0xFF00AAAA)
  out.t250_has_title = has(cs[250], 0xFFFFFF55)
  out.t250_has_panel2 = has(cs[250], 0xFF00008C)
  out.r100_200_nonbg = nonbg(cs[100], 200, 200)
  out.r100_300_nonbg = nonbg(cs[100], 300, 300)
  out.r100_372_nonbg = nonbg(cs[100], 372, 372)
  out.r0_200_nonbg = nonbg(cs[0], 200, 200)
  return out
end)()
'''


class TestDos386GoodbyeWipe(AuditTestCase):
    def _boot_dos(self):
        return self.boot(DEFAULT_PLAYLIST,
                         settings={**FAST, "theme": "dos386", "quit_anim": "1", "boot_anim": "off"},
                         env={"TERN_HOUR": "20"}, preload_script=BITMAP_RECORDER)

    def test_list_shows_under_a_top_down_black_wipe_then_terminal(self):
        h = self._boot_dos()
        h.execute("_FB = require('bootseq').new({ Bitmap = require('bitmap') })")
        out = lua_to_py(h.eval(U1_PROBE))
        t0, t100, t200, t250 = out["t0"], out["t100"], out["t200"], out["t250"]
        cut100 = int(384 * 100 / 250)   # 153
        cut200 = int(384 * 200 / 250)   # 307

        # t=0: the frame is the list screen, not a blank blue canvas.
        self.assertEqual(int(t0["leading_black"]), 0)
        self.assertGreaterEqual(int(t0["colours"]), 5, "t=0 must be a real list frame, not one/two flat colours")
        self.assertGreater(int(t0["nonbg"]), 10000, "t=0 has almost no list content (only blue background)")
        self.assertTrue(bool(out["t0_has_bg"]) and bool(out["t0_has_focus"]) and bool(out["t0_has_title"]),
                        "t=0 list frame is missing the DOS list palette (bg/focus/title colours)")
        self.assertGreater(int(out["r0_200_nonbg"]), 0, "t=0 row 200 should contain list/pane pixels")

        # t=100: exactly the top 153 rows are black; everything below is the
        # untouched list frame (pixel-identical to t=0 below the wipe).
        self.assertEqual(int(t100["leading_black"]), cut100,
                         "at t=100 the wipe must cover the top %d rows with pure black" % cut100)
        self.assertEqual(int(out["lower_diff_0_100"]), 0,
                         "rows below the wipe at t=100 must still be the t=0 list frame")
        self.assertEqual(int(t100["nonblack_low"]), (384 - cut100) * 512,
                         "every pixel below the t=100 wipe must still be non-black (list visible)")
        self.assertEqual(int(t100["nonbg_low"]), int(t0["nonbg_low"]),
                         "the remaining lower rows must have the same list content as at t=0")
        self.assertGreater(int(t100["nonbg_low"]), 2000,
                           "lower rows at t=100 do not show list content")
        for y in (200, 300, 372):
            self.assertGreater(int(out["r100_%d_nonbg" % y]), 0,
                               "t=100 row %d lost the list/pane/footer content" % y)

        # t=200: the wipe has covered the top 307 rows; the footer area is still list.
        self.assertEqual(int(t200["leading_black"]), cut200)
        self.assertEqual(int(t200["nonblack_low"]), (384 - cut200) * 512,
                         "rows below the t=200 wipe must still be list")
        self.assertLess(int(t0["leading_black"]), int(t100["leading_black"]),
                        "the black wipe must grow from t=0 to t=100")
        self.assertLess(int(t100["leading_black"]), int(t200["leading_black"]),
                        "the black wipe must grow from t=100 to t=200")

        # t=250: terminal is unchanged - black field, grey 'Saving settings' text
        # only, no list palette colours survive below the first 30 rows.
        self.assertEqual(int(out["term_nonblack_below30"]), 0,
                         "t=250 still contains list pixels below the terminal text")
        self.assertTrue(100 < int(t250["nonblack"]) < 5000, "terminal text pixels missing at t=250")
        self.assertLessEqual(int(t250["colours"]), 2, "t=250 must be black + grey terminal text only")
        self.assertTrue(7 <= int(t250["leading_black"]) <= 12,
                        "terminal rows above the text should be black (got %r)" % t250["leading_black"])
        for k in ("t250_has_bg", "t250_has_focus", "t250_has_title", "t250_has_panel2"):
            self.assertFalse(bool(out[k]), "list colour %s leaked into the t=250 terminal" % k)
        h.cleanup()

    def test_bitmap_texts_show_the_list_during_the_wipe_and_terminal_from_250(self):
        h = self._boot_dos()
        h.execute("_FB = require('bootseq').new({ Bitmap = require('bitmap') })")

        def texts_at(t):
            reset_bitmap_texts(h)
            h.eval("_FB.draw_quit('dos386', {saved=true, bye='晚安'}, %d)" % t)
            return bitmap_texts(h)

        t0 = texts_at(0)
        self.assertIn("Tern TV", t0)
        self.assertIn("频道 01", t0)
        self.assertIn("上次播放", t0)
        self.assertTrue(any(t.startswith("A 播放") for t in t0), t0)
        self.assertNotIn("Saving settings ............ OK", t0)
        t100 = texts_at(100)
        self.assertIn("频道 01", t100, "the list text must still be painted under the t=100 wipe")
        self.assertIn("Tern TV", t100)
        t250 = texts_at(250)
        self.assertIn("Saving settings ............ OK", t250)
        self.assertNotIn("频道 01", t250, "from t=250 the terminal replaces the list text")
        self.assertNotIn("Tern TV", t250)
        h.cleanup()

    def test_real_quit_flow_shows_list_frame_then_black_wipe_in_the_raw_frame(self):
        # No preload recorder: exercise the real quit_app -> draw_goodbye ->
        # Canvas:present frame file (1024x768 BGRA, x2 of the 512x384 canvas).
        h = self.boot(DEFAULT_PLAYLIST,
                      settings={**FAST, "theme": "dos386", "quit_anim": "1", "boot_anim": "off"},
                      env={"TERN_HOUR": "20"})
        confirm_quit(h)
        api = test_api(h)
        self.assertTrue(bool(api.state.goodbye))
        raw0 = h.frame_path.read_bytes()
        self.assertEqual(len(raw0), 1024 * 768 * 4)
        # Header row = DOS panel2 (0,0,140), list body = DOS bg blue (0,0,170).
        self.assertEqual(screen_pixel(raw0, 10, 10), (0, 0, 140), "t=0 goodbye frame is not the DOS list header")
        self.assertEqual(screen_pixel(raw0, 10, 600), (0, 0, 170), "t=0 list body should be the DOS blue background")
        self.assertGreaterEqual(len(pixel_colours(raw0)), 4,
                                "t=0 goodbye frame is a flat blue screen, not the list")
        # h.advance(0.1) fires the 0.08 s goodbye tick -> elapsed ~80 ms:
        # floor(384*80/250)=122 virtual rows -> 244 screen rows black.
        h.advance(0.1)
        self.assertTrue(bool(api.state.goodbye))
        raw1 = h.frame_path.read_bytes()
        for y in (0, 50, 100, 150, 200, 240):
            self.assertTrue(screen_row_black(raw1, y),
                            "screen row %d should be black during the top-down wipe at ~80 ms" % y)
        lower_nonblack = 0
        lower_list = 0
        for y in range(600, 768):
            row_off = y * 1024 * 4
            for x in range(0, 1024, 4):
                o = row_off + x * 4
                if raw1[o] or raw1[o + 1] or raw1[o + 2]:
                    lower_nonblack += 1
                    if raw1[o:o + 3] == bytes((170, 0, 0)):
                        lower_list += 1
        self.assertGreater(lower_nonblack, 500, "the lower screen should still show list rows during the wipe")
        self.assertGreater(lower_list, 500, "the DOS list blue background should still be visible below the wipe")
        h.advance(0.3)  # elapsed ~400 ms -> terminal
        raw2 = h.frame_path.read_bytes()
        below = 0
        for y in range(120, 768):
            o = y * 1024 * 4
            for i in range(o, o + 1024 * 4, 4):
                if raw2[i] or raw2[i + 1] or raw2[i + 2]:
                    below += 1
        self.assertEqual(below, 0, "from 250 ms the terminal frame must not keep list pixels below the text")
        h.cleanup()


# ====================================================== U6 About footer =======
class TestAboutFooterParity(AuditTestCase):
    def _boot_about(self, theme="modern", notes=True):
        kw = {"settings": dict(FAST, theme=theme)}
        if notes:
            kw["home_files"] = NOTES_FILES
        if theme != "modern":
            kw["preload_script"] = BITMAP_RECORDER
        h = self.boot(DEFAULT_PLAYLIST, **kw)
        open_about(h)
        return h

    def test_modern_overview_footer_has_all_five_hints_with_y(self):
        h = self._boot_about("modern", notes=True)
        self.assertTrue(bool(h.eval("type(require('testapi').get().SelfUpdate.whats_new()) == 'table'")),
                        "fixture: What's New notes must be available")
        pairs = modern_footer_pairs(h)
        self.assertEqual(pairs, EXPECTED_HINTS, "modern overview footer changed its hint set/order")
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 5, "modern must show all 5 overview hints: %r" % (last,))
        self.assertEqual(int(last.get("requested", 0)), 5)
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
        h.cleanup()

    def test_retro_overview_footer_matches_modern_all_five_hints_b_last_and_fits(self):
        canon = ["%s %s" % kv for kv in EXPECTED_HINTS]
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = self._boot_about(theme, notes=True)
                self.assertTrue(bool(h.eval("type(require('testapi').get().SelfUpdate.whats_new()) == 'table'")),
                                "%s: fixture notes missing" % theme)
                # Redraw the overview once so the captured bitmap belongs to About only.
                reset_bitmap_texts(h)
                h.press("R1"); reset_bitmap_texts(h); h.press("L1")
                x, hint = retro_footer_entry(h)
                self.assertIsNotNone(hint, "%s: retro About footer hint not found" % theme)
                self.assertEqual(hint, EXPECTED_HINT_TEXT,
                                 "%s: retro overview footer is not the modern five-hint order" % theme)
                items = hint.split("   ")
                self.assertEqual(items, canon, "%s: retro footer hint set/order differs from modern" % theme)
                self.assertEqual(len(items), 5)
                self.assertTrue(items[-1].startswith("B "), "%s: B must be the last hint" % theme)
                self.assertEqual(items[0], "A 检查新版本")
                self.assertEqual(items[1], "X 重播开机动画")
                self.assertEqual(items[2], "Y 查看更新内容")
                self.assertEqual(items[3], "L1/R1 切换")
                self.assertEqual(int(x), 12, "%s: hint is not drawn at the shell hint x=12" % theme)
                width = bitmap_width(h, theme, hint)
                self.assertLessEqual(width, 488.0,
                                     "%s: retro About hint (%d px) would be trimmed by shell fit(488)" % (theme, width))
                self.assertLessEqual(12 + width, 512.0, "%s: hint overflows the 512 px canvas" % theme)
                self.assertGreater(width, 0)
                self.assertIn("查看更新内容", hint)
                self.assertNotIn("切换标签", hint, "old long hint wording should be gone")
                h.cleanup()

    def test_retro_y_opens_whats_new_and_returns_to_the_overview_footer(self):
        h = self._boot_about("amber", notes=True)
        api = test_api(h)
        reset_bitmap_texts(h)
        h.press("Y")
        self.assertTrue(bool(api.state.selfUpdate.dialog), "Y on retro About overview must open What's New")
        dialog = "\n".join(bitmap_texts(h))
        self.assertIn("更新内容 ·", dialog)
        self.assertIn("修复旧更新残留", dialog)
        reset_bitmap_texts(h)
        h.press("A")  # close dialog -> returns to About overview
        self.assertFalse(bool(api.state.selfUpdate.dialog))
        self.assertIsNotNone(api.state.about)
        _, hint = retro_footer_entry(h)
        self.assertEqual(hint, EXPECTED_HINT_TEXT, "footer must be back after closing What's New")
        h.press("Y")
        self.assertTrue(bool(api.state.selfUpdate.dialog), "Y still reopens the notes")
        h.press("B")
        self.assertIsNotNone(api.state.about)
        _, hint2 = retro_footer_entry(h)
        self.assertEqual(hint2, EXPECTED_HINT_TEXT)
        h.cleanup()

    def test_without_whats_new_notes_both_styles_omit_y_but_keep_the_same_order(self):
        h = self._boot_about("modern", notes=False)
        pairs = modern_footer_pairs(h)
        self.assertEqual(pairs, EXPECTED_HINTS[:2] + EXPECTED_HINTS[3:])
        self.assertNotIn("查看更新内容", plain(h.screen))
        h.cleanup()
        expected_retro = "   ".join("%s %s" % kv for kv in EXPECTED_HINTS[:2] + EXPECTED_HINTS[3:])
        self.assertEqual(expected_retro, NO_NOTES_HINT_TEXT)
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self._boot_about(theme, notes=False)
                reset_bitmap_texts(h)
                h.press("R1"); reset_bitmap_texts(h); h.press("L1")
                x, hint = retro_footer_entry(h)
                self.assertEqual(hint, NO_NOTES_HINT_TEXT,
                                 "%s: without notes the footer must match modern (no Y)" % theme)
                self.assertNotIn("查看更新内容", hint)
                self.assertTrue(hint.endswith("B 返回"), "B must stay last")
                self.assertLessEqual(bitmap_width(h, theme, hint), 488.0)
                h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
