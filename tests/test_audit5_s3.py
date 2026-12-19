# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 S3: tv.lua writes no globals; tests reach its locals via src/testapi.lua.

The 21 compatibility globals tv.lua used to define (bitmap/render entry points,
overlay wrappers, the SettingsKit/ModernUI tables, toggle_fav, build_log_view,
source_add_submit, update_all_sources) are locals now.  A boot must add nothing
to _G, and the harness-only test interface must still reach the locals the
regression suites read and drive.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, HarnessTestCase, lua_to_py, test_api  # noqa: E402
from test_audit import FAST  # noqa: E402

# Exactly the names the module-cleanliness probe found tv.lua adding to _G
# before AUDIT-5 S3 (render/play_line/try_next_line/open_add_source were
# already locals).
FORMER_GLOBALS = [
    "draw_bitmap_list", "draw_bitmap_modal", "draw_bitmap_splash",
    "SettingsKit", "ModernUI",
    "overlay_style", "add_overlay_box", "play_help_text", "draw_play_stats",
    "draw_modern_overlay", "draw_play_overlay", "toggle_play_info",
    "show_channel_banner", "toggle_play_help", "draw_modern_volume_osd",
    "draw_volume_osd", "show_volume_osd",
    "toggle_fav", "build_log_view", "source_add_submit", "update_all_sources",
]
TABLE_NAMES = {"SettingsKit", "ModernUI"}


class TestAudit5S3NoGlobals(HarnessTestCase):
    def test_boot_adds_no_globals_and_the_old_names_are_nil(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      preload_script="__s3_before = {}; for k in pairs(_G) do __s3_before[k] = true end")
        added = lua_to_py(h.lua.execute(
            "local out = {}\n"
            "for k, v in pairs(_G) do\n"
            "  if not __s3_before[k] then out[#out + 1] = k .. ':' .. type(v) end\n"
            "end\n"
            "table.sort(out)\n"
            "return out"
        ))
        self.assertFalse(added, "tv.lua and its modules must not create globals: %r" % (added,))
        leaked = lua_to_py(h.lua.execute(
            "local names = {%s}\n"
            "local out = {}\n"
            "for _, n in ipairs(names) do if rawget(_G, n) ~= nil then out[#out + 1] = n end end\n"
            "return out" % ",".join("'%s'" % n for n in FORMER_GLOBALS)
        ))
        self.assertFalse(leaked, "former tv.lua globals are still defined: %r" % (leaked,))
        self.assertIsNone(h.eval("rawget(_G, 'testapi')"), "the test interface must not be a global")
        for name in FORMER_GLOBALS:
            want = "table" if name in TABLE_NAMES else "function"
            self.assertEqual(h.eval("type(require('testapi').get().%s)" % name), want,
                             "test interface is missing %s" % name)

    def test_test_interface_reaches_live_state_settings_and_renderers(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        api = test_api(h)
        # state/settings are the live tables: writes through the interface stick.
        self.assertFalse(api.state.playing)
        api.state.row = 2
        self.assertEqual(test_api(h).state.row, 2, "interface state must be tv.lua's live state table")
        self.assertEqual(api.settings.theme, "modern")
        # SettingsKit rows come from the real module, as before.
        ids = [str(r["id"]) for r in lua_to_py(api.SettingsKit.rows("play"))]
        self.assertEqual(ids[0], "auto_failover")
        self.assertIn("listen_only", ids)
        self.assertIn("sleep_end", ids)
        # ModernUI.name_width works on a real bitmap canvas.
        bitmap = h.eval("require('bitmap')")
        width = api.ModernUI.name_width(bitmap.new("mono"), "湖南卫视")
        self.assertGreater(int(width), 0, "ModernUI.name_width via the interface must measure a name")
        # The renderer entry point draws the real list screen through the interface.
        api.state.splash = False
        api.render()
        self.assertTrue(h.screen_visible, "api.render() should draw the list overlay")
        self.assertIn("全部分组", h.screen)
        # Overlay API and bitmap renderers are exposed too.
        self.assertIsNotNone(api.Overlays.overlay_style)
        for name in ("draw_bitmap_list", "draw_bitmap_modal", "draw_bitmap_splash", "draw_bitmap_volume",
                     "draw_play_overlay", "draw_modern_overlay", "overlay_style"):
            self.assertEqual(h.eval("type(require('testapi').get().%s)" % name), "function")


if __name__ == "__main__":
    unittest.main()
