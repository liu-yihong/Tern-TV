# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux12 stability fixes: ARM64 old-LuaJIT JIT workaround and playback-overlay state reset on stop."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_audit import AuditTestCase, FAST, MULTILINE_PLAYLIST, plain  # noqa: E402


class TestUiux12Fixes(AuditTestCase):
    def _flags(self, h):
        # AUDIT-5 S3: tv.lua's state is read through the harness test interface
        # (src/testapi.lua); the old renderer-upvalue walk is gone with the globals.
        return h.eval('(function() local st=require("testapi").get().state; '
                      'return tostring(st.help)..","..tostring(st.stats)..","..tostring(st.statsData~=nil) end)()')

    def test_old_arm64_luajit_disables_render_jit_new_keeps_it(self):
        old = self.boot(None, settings=FAST,
                        preload_script='jit.version="LuaJIT 2.1.0-beta3"; jit.arch="arm64"; __jit_off={}; __jit_off_rec={}; local __jit_off_orig=jit.off; jit.off=function(f, recursive) __jit_off[#__jit_off+1]=f; __jit_off_rec[#__jit_off_rec+1]=recursive; return __jit_off_orig(f, recursive) end')
        self.assertTrue(old.eval("jit.status()"), "global JIT stays on; only selected render functions are off")
        self.assertTrue(any("JIT disabled for UI render functions" in line for line in old.logs.splitlines()),
                        "render-JIT-off workaround should be logged")
        # Guard the exact target identities across the renderer-module split:
        # direct module-returned functions must still be what jit.off() receives
        # (not a wrapper or a stale pre-split local).  This is the 15-call set the
        # AUDIT-4/5 work fixed, including the five Overlays.* functions.
        spy = old.lua.execute(r'''
local api = require("testapi").get()
local seen = {}
for _, f in ipairs(__jit_off) do seen[f] = true end
local missing = {}
for _, n in ipairs({"render", "draw_bitmap_volume", "draw_bitmap_list", "draw_bitmap_modal", "draw_bitmap_splash",
                    "draw_play_stats", "draw_modern_overlay", "draw_play_overlay", "draw_modern_volume_osd", "draw_volume_osd"}) do
  if not seen[api[n]] then missing[#missing + 1] = n end
end
local ov_count = 0
for _, f in pairs(api.Overlays) do if type(f) == "function" and seen[f] then ov_count = ov_count + 1 end end
local rec_ok = true
for _, r in ipairs(__jit_off_rec) do if r ~= true then rec_ok = false end end
return table.concat(missing, ",") .. "|" .. tostring(#__jit_off) .. "|" .. tostring(ov_count) .. "|" .. tostring(rec_ok)
''')
        self.assertEqual(spy, "|15|5|true", "jit.off target identities/recursive flags changed: " + spy)
        new = self.boot(None, settings=FAST,
                        preload_script='jit.version="LuaJIT 2.1.2"; jit.arch="arm64"')
        self.assertTrue(new.eval("jit.status()"), "newer LuaJIT should keep JIT enabled")
        self.assertFalse(any("JIT disabled" in line for line in new.logs.splitlines()))

    def test_stop_clears_stats_overlay_state(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10})
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertEqual(self._flags(h), "true,false,false")
        h.press("SELECT")
        self.assertEqual(self._flags(h), "true,true,true")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self._flags(h), "false,false,false",
                         "stop must not leave stats/help overlay state armed for the list")

    def test_stop_clears_stats_when_play_info_on_from_settings(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10,
                                                     "play_hints": "off", "play_info": "on"})
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertEqual(self._flags(h), "false,true,true")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self._flags(h), "false,false,false")


if __name__ == "__main__":
    unittest.main()
