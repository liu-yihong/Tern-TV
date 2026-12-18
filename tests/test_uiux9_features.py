# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux9: retro logo size fix, previous-channel toggle and sleep timer."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import MULTILINE_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, ALPHA, BETA, FAST, plain  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_extras import open_settings  # noqa: E402


class TestPreviousChannel(AuditTestCase):
    def test_start_toggles_previous_channel_and_has_a_top_centre_chip(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0])
        h.finish_load()
        h.advance(0.1)
        self.assertNotIn("START 上一台", plain(h.screen), "no previous channel before the first switch")
        # START with no previous must not stop the stream or reload it; it explains.
        h.press("START")
        h.advance(0.1)
        self.assertIn("没有上一台", plain(h.screen))
        self.assertEqual(h.last_load, ALPHA[0])
        # Zap to Beta: now Alpha is the previous channel and the top-centre chip appears.
        h.press("DOWN")
        h.advance(0.45)
        self.assertEqual(h.last_load, BETA[0])
        h.finish_load()
        h.advance(0.1)
        self.assertIn("START 上一台", plain(h.screen))
        chips = [s for s in ass_items(h.screen) if not s["shape"] and "START" in s["text"] and "上一台" in s["text"]]
        self.assertTrue(chips, "top-centre previous-channel chip missing")
        self.assertTrue(all(s["pos"] and s["pos"][0] == 512 for s in chips), "chip should be centred at x=512")
        # START goes back to Alpha; START again toggles to Beta.
        h.press("START")
        self.assertEqual(h.last_load, ALPHA[0], "START should go to the previous channel")
        h.finish_load()
        h.advance(0.1)
        h.press("START")
        self.assertEqual(h.last_load, BETA[0], "START again should toggle back")

    def test_line_switch_does_not_replace_the_previous_channel(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.advance(0.1)
        h.press("DOWN"); h.advance(0.45)
        self.assertEqual(h.last_load, BETA[0])
        h.finish_load(); h.advance(0.1)
        h.press("RIGHT")  # switch Beta line 1 -> line 2 (play_line direct, not play_row)
        self.assertEqual(h.last_load, BETA[1])
        h.finish_load(); h.advance(0.1)
        h.press("START")
        self.assertEqual(h.last_load, ALPHA[0], "line switch must not overwrite previous-channel memory")

    def test_b_still_stops_playback(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.advance(0.1)
        h.press("B")
        self.assertIn("全部分组", plain(h.screen))
        self.assertEqual(h.stop_count, 1)


class TestSleepTimer(AuditTestCase):
    def test_sleep_row_is_in_play_settings_and_cycles(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        open_settings(h, "play")
        h.press("DOWN", 6)  # sleep timer is the 7th (last) play row
        self.assertIn("睡眠定时", h.screen)
        self.assertIn("开始播放后计时", plain(h.screen))
        h.press("RIGHT")
        self.assertIn("sleep_timer=15", h.read_home("settings.txt") or "")
        self.assertIn("15 分钟", plain(h.screen))
        self.assertIn("开始播放后计时", plain(h.screen))
        h.press("RIGHT")
        self.assertIn("sleep_timer=30", h.read_home("settings.txt") or "")
        h.press("LEFT"); h.press("LEFT")
        self.assertIn("sleep_timer=0", h.read_home("settings.txt") or "")
        self.assertIn("睡眠定时: 关", plain(h.screen))

    def test_sleep_timer_stops_after_the_viewing_window_and_zapping_does_not_reset_it(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15"})
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0])
        h.finish_load()
        h.advance(600)  # 10 min of watching
        self.assertEqual(h.stop_count, 0)
        h.press("DOWN"); h.advance(0.45)  # zap to Beta; same viewing session
        self.assertEqual(h.last_load, BETA[0])
        h.finish_load()
        h.advance(299)  # 899.45 s since playback began; still inside the 15 min
        self.assertEqual(h.stop_count, 0, "zapping must not restart the sleep timer")
        h.advance(1.0)  # past 900 s -> stop and return to the list with a toast
        self.assertGreaterEqual(h.stop_count, 1, "sleep timer should stop playback")
        self.assertIn("睡眠定时已到，已停止播放", plain(h.screen))
        self.assertIn("全部分组", plain(h.screen), "timer should return to the list")

    def test_sleep_timer_is_off_by_default(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load()
        h.advance(1000)  # no timer configured: still playing after > 15 min
        self.assertEqual(h.stop_count, 0)
        self.assertNotIn("全部分组", plain(h.screen))


if __name__ == "__main__":
    unittest.main()
