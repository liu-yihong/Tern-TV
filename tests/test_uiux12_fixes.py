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
                        preload_script='jit.version="LuaJIT 2.1.0-beta3"; jit.arch="arm64"')
        self.assertTrue(old.eval("jit.status()"), "global JIT stays on; only selected render functions are off")
        self.assertTrue(any("JIT disabled for UI render functions" in line for line in old.logs.splitlines()),
                        "render-JIT-off workaround should be logged")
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
