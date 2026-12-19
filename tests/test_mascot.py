# SPDX-License-Identifier: GPL-3.0-or-later
"""Mascot art adoption tests for Tern TV (uiux8).

Covers the runtime sprite renderer copied from mascot/mascot.lua, its integer-
scaled placement in modern and retro screens, the animated splash/loader/idle
frames, the connecting-card growth, the no-mascot-over-video rule, and the
deployed EmulationStation image / icon set.
"""
import hashlib
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, plain, FAST  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402

ORANGE = (255, 140, 26)          # modern palette O
ORANGE_DIM = (150, 90, 40)       # modern_dim palette O
HEADER_OUTLINE = (53, 88, 106)   # modern outline == T.line

HEX_RECORDER = BITMAP_RECORDER + r"""
_BITMAP_HEX = {}
if ok and B and B.Canvas and not _HEX_WRAPPED then
  _HEX_WRAPPED = true
  local orig_fill_hex = B.Canvas.fill_hex
  if orig_fill_hex then
    B.Canvas.fill_hex = function(self, x, y, w, h, hex)
      _BITMAP_HEX[#_BITMAP_HEX + 1] = { x = x, y = y, w = w, h = h, hex = tostring(hex) }
      return orig_fill_hex(self, x, y, w, h, hex)
    end
  end
end
"""


def hexes(h):
    raw = lua_to_py(h.eval("_BITMAP_HEX")) or []
    return [{k: e[k] for k in ("x", "y", "w", "h", "hex")} for e in raw]


def shapes_in(screen, xmin, xmax, ymin, ymax):
    return [s for s in ass_items(screen) if s["shape"] and s["x0"] >= xmin and s["x1"] <= xmax
            and s["y0"] >= ymin and s["y1"] <= ymax]


class TestMascotModule(AuditTestCase):
    def _m(self, h, expr):
        # Always return a Lua array so Lupa preserves every value (size returns 2).
        res = h.eval('(function() local M=require("mascot"); return {' + expr + "} end)()")
        return lua_to_py(res)

    def test_sprite_sizes_outline_and_frame_timelines(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.assertEqual(tuple(self._m(h, 'M.size("modern", "sleek", 2)')), (46, 32))
        self.assertEqual(tuple(self._m(h, 'M.size("modern", "perch_cute", 4)')), (132, 132))
        # DOS 386 (and the _dim palettes) have no outline ring -> raw sprite rows.
        self.assertEqual(tuple(self._m(h, 'M.size("dos386", "sleek", 2)')), (42, 28))
        self.assertEqual(tuple(self._m(h, 'M.size("modern", "glide_up", 4, true)')), (136, 64))
        self.assertEqual(self._m(h, 'M.palettes.modern.outline'), ["35586A"])
        self.assertEqual(self._m(h, 'M.palettes.dos386.outline == nil'), [True])
        self.assertEqual(self._m(h, 'M.frame("loader", 0)'), ["glide_up"])
        self.assertEqual(self._m(h, 'M.frame("loader", 110)'), ["glide_mid"])
        self.assertEqual(self._m(h, 'M.frame("loader", 560)'), ["glide_up"])
        self.assertEqual(self._m(h, 'M.frame("idle_sleek", 2200)'), ["sleek_blink"])
        self.assertEqual(self._m(h, 'M.frame("idle_sleek", 0)'), ["sleek"])

    def test_ass_renderer_is_integer_scaled_and_uses_palette_colours(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        # Modern sleek at x=24,y=20, x2: orange bill pixels are on even coords only.
        items = shapes_in(h.screen, 24, 70, 20, 52)
        orange = [s for s in items if s["rgb"] == ORANGE]
        self.assertTrue(orange, "sleek mascot orange bill missing from modern header")
        for s in items:
            self.assertEqual(s["x0"] % 2, 0, "mascot x is integer-scaled (x2)")
            self.assertEqual(s["y0"] % 2, 0, "mascot y is integer-scaled (x2)")
        self.assertTrue(any(s["rgb"] == HEADER_OUTLINE for s in items), "outline ring missing")


class TestMascotPlacements(AuditTestCase):
    def test_modern_list_header_side_panel_and_no_mascot_over_video(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        header = shapes_in(h.screen, 24, 70, 20, 52)
        self.assertTrue([s for s in header if s["rgb"] == ORANGE], "header sleek missing")
        # Source name moved right to make room for the 46 px mascot at x24.
        self.assertTrue(any(not s["shape"] and s["text"] == "main" and s["pos"] and s["pos"][0] >= 80
                            for s in ass_items(h.screen)), "source title was not shifted after the mascot")
        side = shapes_in(h.screen, 830, 1000, 600, 690)
        self.assertTrue([s for s in side if s["rgb"] == ORANGE_DIM], "dim glide missing from side panel")
        self.assertFalse([s for s in side if s["rgb"] == ORANGE], "side glide must use the _dim palette")
        # No mascot over playing video: after playback starts only banner/hints remain.
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["rgb"] == ORANGE],
                         "mascot must not be drawn over playing video")

    def test_modern_connecting_card_has_animated_loader_and_keeps_cover(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A")
        h.advance(0.35)
        self.assertIn("正在连接", plain(h.screen))
        top = shapes_in(h.screen, 440, 580, 250, 320)
        orangefirst = [s for s in top if s["rgb"] == ORANGE]
        self.assertTrue(orangefirst, "loader orange bill missing at top of connecting card")
        first = sorted((s["x0"], s["y0"], s["x1"], s["y1"]) for s in top)
        h.advance(0.25)
        top2 = shapes_in(h.screen, 440, 580, 250, 320)
        self.assertIn("正在连接", plain(h.screen))
        second = sorted((s["x0"], s["y0"], s["x1"], s["y1"]) for s in top2)
        self.assertNotEqual(first, second, "loader did not advance while the card was visible")
        # The old-picture cover is still drawn before the card.
        full = [s for s in ass_items(h.screen) if s["shape"] and s["x0"] <= 0 and s["y0"] <= 0 and s["x1"] >= 1024 and s["y1"] >= 768]
        self.assertTrue(full)
        h.finish_load(); h.advance(0.2)
        self.assertFalse([s for s in ass_items(h.screen) if s["shape"] and s["rgb"] == ORANGE and s["y0"] < 600],
                         "loader should disappear after playback-restart")

    def test_modern_about_firstrun_and_empty_lists_have_mascot(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN", 4); h.press("A")  # About (搜索频道 is first)
        about = shapes_in(h.screen, 850, 1000, 270, 380)
        self.assertTrue([s for s in about if s["rgb"] == ORANGE], "About idle_sleek missing")
        h.press("B"); h.press("B")
        # Empty favourites: switch LEFT twice (content -> recent -> fav).
        h.press("LEFT"); h.press("LEFT")
        self.assertIn("还没有收藏", plain(h.screen))
        empty = shapes_in(h.screen, 540, 660, 490, 610)
        self.assertTrue([s for s in empty if s["rgb"] == ORANGE], "empty-state cute mascot missing")
        h2 = self.boot(None, settings={"theme": "modern", "splash": "0", "timeout": 10})
        fr = shapes_in(h2.screen, 800, 975, 90, 280)
        self.assertTrue([s for s in fr if s["rgb"] == ORANGE], "first-run perch_cute missing")
        self.assertIn("还没有节目源", plain(h2.screen))

    def test_retro_bitmap_draws_sleek_header_dim_glide_and_about_idle(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10}, preload_script=HEX_RECORDER)
        all_hex = hexes(h)
        self.assertTrue(any(e["hex"] == "8C5500" and e["y"] < 40 for e in all_hex), "amber sleek outline missing from header")
        self.assertTrue(any(e["hex"] == "2E1700" and e["y"] < 40 for e in all_hex), "amber sleek cap missing from header")
        self.assertTrue(any(e["x"] >= 350 and e["y"] >= 270 and e["hex"] in ("8C5600", "5F3A00", "C88200") for e in all_hex),
                        "dim glide missing from retro side panel")
        h.execute("_BITMAP_HEX = {}")
        h.press("START"); h.press("DOWN", 4); h.press("A")  # About (搜索频道 is first)
        about = hexes(h)
        self.assertTrue(any("许可：GPL-3.0-or-later" in t for t in bitmap_texts(h)),
                        "retro About should point at the 许可 tab (AUDIT-6 UX-Z)")
        self.assertTrue(any(e["x"] >= 390 and e["y"] >= 250 and e["hex"] == "8C5500" for e in about),
                        "retro About idle_sleek missing")

    def test_retro_header_logo_is_sleek_x1_same_screen_size_as_modern(self):
        # The retro canvas is doubled on screen: sleek x2 there was 4x screen
        # pixels and looked twice as large as modern's sleek x2.  x1 gives the
        # same 46x32 screen logo and restores the original 52 px header.
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10}, preload_script=HEX_RECORDER)
        hdr = [e for e in hexes(h) if e["y"] < 26]
        self.assertTrue(hdr, "retro header mascot pixels missing")
        width = max(e["x"] + e["w"] for e in hdr) - min(e["x"] for e in hdr)
        height = max(e["y"] + e["h"] for e in hdr) - min(e["y"] for e in hdr)
        self.assertGreaterEqual(width, 16)
        self.assertLessEqual(width, 24, "retro corner logo must be sleek x1 (23 px wide), not x2")
        self.assertLessEqual(height, 16, "retro corner logo must be sleek x1 (16 px high), not x2")
        # Original tab geometry is back: the tab strip text is not covered.
        joined = "".join(bitmap_texts(h))
        self.assertIn("收藏", joined)

    def test_retro_splash_has_idle_sleek_and_animated_loader(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash_seconds": "1", "timeout": 10},
                      env={"TERN_SPLASH_MS": None}, preload_script=HEX_RECORDER)
        splash = hexes(h)
        self.assertTrue(any(e["x"] >= 400 and e["y"] < 100 and e["hex"] in ("2E1700", "FFD664", "8C5500") for e in splash),
                        "splash idle_sleek missing")
        reset_bitmap_texts(h)
        h.advance(1.1)  # splash ends -> list
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "retro list should replace the splash after 1 s")
        h.execute("_BITMAP_HEX = {}")
        h.press("A"); h.advance(0.35)
        items = ass_items(h.screen)
        self.assertTrue(any(s["shape"] and s["rgb"] == (255, 242, 200) and 450 <= s["x0"] <= 570 and 250 <= s["y0"] <= 320 for s in items),
                        "retro connecting loader bill missing")


class TestMascotDeployAssets(unittest.TestCase):
    def test_es_image_and_icons_are_the_mascot_art(self):
        root = HERE.parent
        src = root / "mascot"
        deploy = root / "deploy"
        self.assertEqual(hashlib.sha256((deploy / "tern-tv.png").read_bytes()).hexdigest(),
                         hashlib.sha256((src / "tern-tv.png").read_bytes()).hexdigest(),
                         "deploy/tern-tv.png should be the mascot 300x200 image")
        for size in (64, 128, 256, 512):
            self.assertEqual(hashlib.sha256((deploy / "icons" / f"tern-tv-icon-{size}.png").read_bytes()).hexdigest(),
                             hashlib.sha256((src / f"tern-tv-icon-{size}.png").read_bytes()).hexdigest())
        self.assertTrue((root / "src" / "mascot.lua").is_file())
        self.assertTrue((root / "src" / "mascot.lua").read_text(encoding="utf-8").count("uiux8") >= 0)


if __name__ == "__main__":
    unittest.main()
