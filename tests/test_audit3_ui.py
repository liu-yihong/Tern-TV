# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-3 low UI regressions for Tern TV (task-7): UX-B, UX-D, UX-G, UX-H, UX-I.

Drives the real src/tv.lua in the LuaJIT harness.  Retro (bitmap) screens are
checked through BITMAP_RECORDER (Canvas.text) and, where pixel colour is the
claim (UX-B), through Canvas.fill_hex.  UX-E (real splash state) lives in
test_audit3.py TestSplashFeedback.

AUDIT-4 UX-N updates the mono expectations: every channel name now uses the
16 px Unifont face (not only names with a missing 12 px glyph), so names no
longer alternate between 12 px and 16 px in results/list/detail/picker.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, m3u, plain, ass_lines  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_mascot import HEX_RECORDER, hexes  # noqa: E402

# --------------------------------------------------------------- fixtures -----
# UX-D: the audit example (hn: 卫视频道 · 5 条) plus names with 睢, which is in
# neither the curated 12 px Fusion atlas nor the 16 px Unifont atlas (it falls
# back to the broad Unifont fallback).  One group is very long to exercise fit().
SEARCH_PL = m3u([
    ("湖南卫视", "卫视频道", ["http://example.test/hn1/%d.m3u8" % i for i in range(1, 6)]),
    ("海南卫视", "卫视频道", ["http://example.test/hn2/%d.m3u8" % i for i in range(1, 4)]),
    ("河南卫视", "这是一个非常长的分组名称测试", ["http://example.test/hn3/%d.m3u8" % i for i in range(1, 6)]),
    ("睢宁三农", "江苏频道", ["http://example.test/sn1/1.m3u8"]),
    ("睢宁综合", "江苏频道", ["http://example.test/sn2/1.m3u8"]),
    ("睢宁资讯", "江苏频道", ["http://example.test/sn3/1.m3u8"]),
    ("海宁新闻综合", "浙江频道", ["http://example.test/hn4/1.m3u8"]),
    ("湖南电视剧", "湖南频道", ["http://example.test/hn5/%d.m3u8" % i for i in range(1, 6)]),
])

FONT_RECORDER = BITMAP_RECORDER + r"""
_FONT_RUNS = {}
if ok and B and B.Canvas and not _FONT_WRAPPED then
  _FONT_WRAPPED = true
  local U = require("glyphs_unifont")
  local F = require("glyphs_fusion")
  local orig_text = B.Canvas.text
  B.Canvas.text = function(self, x, y, s, key, ...)
    _FONT_RUNS[#_FONT_RUNS + 1] = { x = x, y = y, s = tostring(s),
      unifont = (self.glyphs == U), fusion = (self.glyphs == F) }
    return orig_text(self, x, y, s, key, ...)
  end
end
"""


# ----------------------------------------------------------------- helpers ----
def bm_records(h):
    """Every Canvas:text record of the current frame(s): x, y, s, key."""
    raw = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
    return [{"x": int(r["x"]), "y": int(r["y"]), "s": str(r["s"]), "key": str(r["key"])} for r in raw]


def open_search(h):
    # UX-A (audit3-search-auto): 搜索频道 is the first item of the START menu.
    h.press("START")
    h.press("A")


def type_hn(h):
    # Keyboard: row 1 a..j, row 2 k..t.  h = row1 col8, n = row2 col4.
    h.press("RIGHT", 7); h.press("A")
    h.press("DOWN"); h.press("LEFT", 4); h.press("A")


def show_hn_results(h):
    reset_bitmap_texts(h)
    open_search(h)
    type_hn(h)
    reset_bitmap_texts(h)
    h.execute("_FONT_RUNS = {}")  # only record the results frame's font runs
    h.press("START")  # 查看结果
    return bm_records(h)


def bm_width(h, theme, text):
    """Canvas:width for a string in the given retro theme."""
    code = ("(function() local B=require('bitmap'); local c=B.new(%s); return c:width(%s) end)()" %
            (json.dumps(theme), json.dumps(text, ensure_ascii=False)))
    return int(h.eval(code))


def mono_name_width(h, text):
    """The mono channel-name width: every mono name is measured in 16 px Unifont."""
    # AUDIT-5 S3: ModernUI is a local in tv.lua; reach it via src/testapi.lua.
    code = ("(function() local B=require('bitmap'); local c=B.new('mono'); "
            "return require('testapi').get().ModernUI.name_width(c, %s) end)()" %
            json.dumps(text, ensure_ascii=False))
    return int(h.eval(code))


def covers(h):
    """Opaque full-screen vector rects in the current ASS overlay."""
    return [s for s in ass_items(h.screen) if s["shape"] and s["opaque"]
            and s["x0"] <= 0 and s["y0"] <= 0 and s["x1"] >= 1024 and s["y1"] >= 768]


def footer_texts(h):
    """Text runs in the bottom hint bar row (y >= 700)."""
    return [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][1] >= 700]


# ============================================================== UX-B: mono dim ==
class TestUXBMonoDimGlide(AuditTestCase):
    """UX-B: the mono side-panel glide lost its outline and its white body/bill
    in the dim palette.  mono_dim now keeps a light-grey outline."""

    def test_mono_dim_palette_keeps_a_light_grey_outline_and_outlined_size(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        p = lua_to_py(h.eval('(function() local M=require("mascot"); local q=M.dim_palette("mono"); return { outline=q.outline, w=q.W, g=q.G } end)()'))
        outline = str(p.get("outline") or "")
        self.assertRegex(outline, r"^[0-9A-Fa-f]{6}$", "mono_dim must keep an outline colour (UX-B)")
        r, g, b = (int(outline[i:i + 2], 16) for i in (0, 2, 4))
        self.assertEqual((r, g, b), (r, r, r), "mono_dim outline should be neutral grey, got #%s" % outline)
        self.assertGreaterEqual(r, 0x80, "mono_dim outline should be light grey, not black")
        self.assertLess(r, 0xF0, "mono_dim outline should not be white/invisible")
        # The outlined dim sprite has the same bounds as the normal (outlined) mono one.
        dim = list(lua_to_py(h.eval('(function() local M=require("mascot"); return {M.size("mono","glide_up",4,true)} end)()')) or [])
        normal = list(lua_to_py(h.eval('(function() local M=require("mascot"); return {M.size("mono","glide_up",4,false)} end)()')) or [])
        self.assertEqual(dim, normal, "the dimmed mono glide should be outlined like the normal sprite")
        # Other themes' computed dim palettes keep their old no-outline look.
        for theme in ("modern", "amber", "green", "dos386"):
            o = h.eval('(function() local M=require("mascot"); return M.dim_palette(%s).outline end)()' % json.dumps(theme))
            self.assertIn(o, (None, ""), "%s dim palette should keep its existing no-outline look" % theme)
        h.cleanup()

    def test_mono_side_panel_glide_draws_an_outlined_body_on_white(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=HEX_RECORDER)
        entries = hexes(h)
        side = [e for e in entries if e["x"] >= 350 and e["y"] >= 270]
        self.assertTrue(side, "dim glide missing from the retro side panel")
        outline = [e for e in side if e["hex"] == "9E9E9E"]
        self.assertTrue(outline, "UX-B: mono side-panel glide has no light-grey outline ring")
        ys = sorted({e["y"] for e in outline})
        self.assertGreaterEqual(len(ys), 12, "outline ring should outline the whole glide, got rows %r" % ys)
        self.assertTrue(any(e["hex"] == "FFFFFF" for e in side), "mono glide body/bill pixels must exist")
        self.assertEqual(max(e["x"] + e["w"] for e in side), 504, "glide stays anchored to the right edge")
        h.cleanup()


# ============================================================ UX-D: retro search =
class TestUXDRetroSearchResults(AuditTestCase):
    """UX-D: right column fits with 8 px padding; AUDIT-4 UX-N: every mono
    channel name is drawn whole in the 16 px Unifont face for consistent size."""

    def _results(self, theme):
        h = self.boot(SEARCH_PL, settings={"theme": theme, "splash": "0", "timeout": 10},
                      preload_script=BITMAP_RECORDER)
        recs = show_hn_results(h)
        return h, recs

    def test_right_column_is_right_aligned_with_8px_padding_in_mono_and_amber(self):
        for theme in ("mono", "amber"):
            with self.subTest(theme=theme):
                h, recs = self._results(theme)
                vals = [r for r in recs if r["x"] >= 300 and r["y"] < 330]
                names = [r for r in recs if r["x"] == 16 and r["y"] < 330]
                self.assertGreaterEqual(len(vals), 8, "expected the 8 hn result rows, got %r" % recs[:14])
                self.assertEqual(len(names), len(vals), "each result row needs a name and a value")
                for r in vals:
                    w = bm_width(h, theme, r["s"])
                    self.assertLessEqual(w, 120, "count column should be capped at 120 px: %r" % r)
                    self.assertEqual(r["x"] + w, 496,
                                     "UX-D: right column must end at x=496 (8 px padding inside the 504 px content area), got %r w=%d" % (r["s"], w))
                texts = [r["s"] for r in vals]
                self.assertIn("卫视频道 · 5 条", texts, "the audit example must be drawn in full (条 not clipped)")
                self.assertIn("卫视频道 · 3 条", texts)
                self.assertIn("江苏频道 · 1 条", texts)
                # The long group name is fitted rather than allowed to overflow.
                long_rows = [r for r in vals if r["s"].startswith("这是")]
                self.assertTrue(long_rows, "long-group row missing: %r" % texts)
                self.assertLessEqual(bm_width(h, theme, long_rows[0]["s"]), 120)
                for n, v in zip(names, vals):
                    nw = mono_name_width(h, n["s"]) if theme == "mono" else bm_width(h, theme, n["s"])
                    self.assertLessEqual(16 + nw + 8, v["x"],
                                         "name overlaps the count column: %r / %r" % (n, v))
                h.cleanup()

    def test_mono_all_result_names_draw_in_the_16px_unifont_face(self):
        h = self.boot(SEARCH_PL, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=FONT_RECORDER)
        show_hn_results(h)
        runs = lua_to_py(h.eval("_FONT_RUNS")) or []
        names = {str(r["s"]): r for r in runs if int(r["x"]) == 16 and 30 <= int(r["y"]) <= 230}
        self.assertIn("睢宁三农", names, "the 睢 result name was not drawn: %r" % list(names))
        self.assertTrue(names["睢宁三农"]["unifont"],
                        "UX-N: a name with 睢 must be drawn whole in the 16 px Unifont face")
        self.assertFalse(names["睢宁三农"]["fusion"])
        self.assertIn("湖南卫视", names)
        self.assertTrue(names["湖南卫视"]["unifont"],
                        "UX-N: every mono channel name uses the 16 px face, including ordinary names")
        self.assertFalse(names["湖南卫视"]["fusion"], "ordinary mono names must not stay at 12 px")
        for nm in ("睢宁综合", "睢宁资讯", "湖南电视剧", "海南卫视"):
            self.assertIn(nm, names)
            self.assertTrue(names[nm]["unifont"], "%s should use the 16 px face throughout" % nm)
        self.assertEqual(len(names), 8, "all eight result names should be recorded: %r" % list(names))
        self.assertTrue(all(r["unifont"] and not r["fusion"] for r in names.values()),
                        "UX-N: no channel name may alternate to the 12 px Fusion face")
        # The width used for fit() matches the face actually drawn: 4 * 16 = 64 px
        # for both names (raw Canvas:width still reports the old 12 px widths).
        self.assertEqual(mono_name_width(h, "睢宁三农"), 64)
        self.assertEqual(mono_name_width(h, "湖南卫视"), 64)
        self.assertEqual(bm_width(h, "mono", "睢宁三农"), 52)
        self.assertEqual(bm_width(h, "mono", "湖南卫视"), 48)
        self.assertEqual(names["睢宁三农"]["s"], "睢宁三农", "the name must not be truncated")
        h.cleanup()

    def test_mono_list_rows_draw_all_names_in_the_16px_unifont_face(self):
        pl = m3u([("睢宁三农", "江苏", "http://example.test/sn/1.m3u8"),
                  ("湖南卫视", "江苏", "http://example.test/hn/1.m3u8")])
        h = self.boot(pl, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=FONT_RECORDER)
        runs = lua_to_py(h.eval("_FONT_RUNS")) or []
        rows = {str(r["s"]): r for r in runs if int(r["x"]) == 46 and 55 <= int(r["y"]) <= 120}
        self.assertIn("睢宁三农", rows, "first list row name record missing: %r" % list(rows))
        self.assertTrue(rows["睢宁三农"]["unifont"], "mono list rows must use the 16 px face for a 睢 name")
        self.assertFalse(rows["睢宁三农"]["fusion"])
        self.assertIn("湖南卫视", rows)
        self.assertTrue(rows["湖南卫视"]["unifont"],
                        "UX-N: ordinary mono list names use the 16 px face too")
        self.assertFalse(rows["湖南卫视"]["fusion"], "ordinary mono list names must not stay 12 px")
        h.cleanup()


# ====================================================== UX-G: connecting card ==
class TestUXGConnectingHidesHintBar(AuditTestCase):
    """UX-G: the connecting card carries its own B/→ hints, so the bottom hint
    bar (a second, disagreeing row) is hidden while the card is up."""

    def test_connecting_card_hides_the_bottom_hint_bar_both_renderers(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = self.boot(MULTILINE_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10})
                h.press("A"); h.finish_load(); h.advance(0.2)
                self.assertIn("换台", plain(h.screen), "playing should show the bottom hint bar")
                h.press("DOWN"); h.advance(0.45); h.advance(0.35)  # zap -> card visible ~0.7 s
                text = plain(h.screen)
                self.assertIn("正在连接 Beta", text)
                self.assertIn("返回列表", text)
                self.assertIn("换下一条线路", text, "the connecting card keeps its own hints")
                self.assertNotIn("换台", text, "UX-G: bottom hint bar must be hidden while connecting")
                self.assertEqual(footer_texts(h), [], "UX-G: no bottom-row hint text while connecting")
                h.finish_load(); h.advance(0.05)
                self.assertIn("换台", plain(h.screen), "after the load the bottom hint bar is back")
                h.cleanup()


# ======================================================= UX-H: zap cover/banner ==
class TestUXHZapCoverAndPendingBanner(AuditTestCase):
    """UX-H: from the zap press through the delayed connecting card the old
    picture stays covered and a pending banner (→ name) stays up."""

    def test_zap_cover_and_pending_banner_bridge_the_load_start_gap(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = self.boot(MULTILINE_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10})
                h.press("A"); h.finish_load(); h.advance(0.2)
                self.assertIn("Alpha", plain(h.screen))
                h.press("DOWN")
                # t=0: the queued channel is pending; cover + → banner appear at once.
                text = plain(h.screen)
                self.assertIn("→ Beta", text, "UX-H: the waiting banner should be marked pending (→ Beta)")
                self.assertNotIn("Alpha", text, "the old channel name must not remain under the pending banner")
                self.assertTrue(covers(h), "UX-H: full-screen cover must be drawn as soon as the zap starts")
                self.assertEqual(h.last_load, "http://example.test/alpha/1.m3u8", "no load before 0.4 s quiet")
                h.advance(0.3)  # t=0.3: still the quiet window
                self.assertTrue(covers(h)); self.assertIn("→ Beta", plain(h.screen))
                h.advance(0.1)  # t=0.4: load starts, connecting card is still delayed 0.3 s
                self.assertEqual(h.last_load, "http://example.test/beta/1.m3u8")
                text = plain(h.screen)
                self.assertIn("→ Beta", text, "UX-H: pending banner must stay when the load starts")
                self.assertNotIn("正在连接", text, "connecting card is still delayed")
                self.assertTrue(covers(h), "UX-H: cover must stay across the 0.4-0.7 s window")
                h.advance(0.1); h.advance(0.1)  # t=0.6: still the gap
                self.assertTrue(covers(h)); self.assertIn("→ Beta", plain(h.screen))
                self.assertNotIn("正在连接", plain(h.screen))
                h.advance(0.1)  # t=0.7: card appears
                text = plain(h.screen)
                self.assertIn("正在连接 Beta", text)
                self.assertTrue(covers(h))
                self.assertNotIn("→ Beta", text, "pending banner gives way to the connecting card")
                h.finish_load(); h.advance(0.05)
                self.assertFalse(covers(h), "after playback-restart the cover is gone")
                text = plain(h.screen)
                self.assertIn("Beta", text)
                self.assertNotIn("→ Beta", text, "a loaded channel banner is not a pending banner")
                h.cleanup()


# ============================================================ UX-I: retro hint ==
class TestUXIRetroPinyinHint(AuditTestCase):
    HINT = "拼音可输入全拼、首字母或混合缩写（如 chongqing / cq / chongq）。"

    def test_retro_search_keyboard_shows_the_same_pinyin_help_line_as_modern(self):
        hm = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        open_search(hm)
        self.assertIn(self.HINT, plain(hm.screen), "modern search shows the pinyin help line")
        hm.cleanup()
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10},
                              preload_script=BITMAP_RECORDER)
                reset_bitmap_texts(h); open_search(h)
                recs = bm_records(h)
                hits = [r for r in recs if r["s"] == self.HINT]
                self.assertTrue(hits, "UX-I: retro search keyboard must draw the pinyin help line; got %r" % [r["s"] for r in recs][-12:])
                rec = hits[-1]
                w = bm_width(h, theme, self.HINT)
                self.assertGreaterEqual(rec["x"], 8)
                self.assertLessEqual(rec["x"] + w, 504, "the help line must stay inside the frame")
                self.assertEqual(rec["y"], 282, "the help line sits under the count message at y=256")
                h.press("RIGHT", 7); h.press("A")  # type h -> live count message
                self.assertIn(self.HINT, bitmap_texts(h), "help line must stay under the live count while typing")
                reset_bitmap_texts(h); h.press("START")  # results view
                self.assertNotIn(self.HINT, bitmap_texts(h), "results view should not repeat the keyboard help line")
                h.cleanup()


if __name__ == "__main__":
    unittest.main()
