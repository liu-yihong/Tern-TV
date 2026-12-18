# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux10 quick wins: clock/battery header cluster and background source auto-update."""
import re
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402
from test_extras import open_settings  # noqa: E402

TMP = HERE / ".tmp"


class TestClockBattery(AuditTestCase):
    def _battery_env(self, capacity="83", status="Charging", ac="Discharging"):
        TMP.mkdir(exist_ok=True)
        tag = uuid.uuid4().hex[:10]
        cap = TMP / f"uiux10-cap-{tag}.txt"
        bst = TMP / f"uiux10-bst-{tag}.txt"
        acp = TMP / f"uiux10-ac-{tag}.txt"
        cap.write_text(capacity + "\n", encoding="utf-8")
        bst.write_text(status + "\n", encoding="utf-8")
        acp.write_text(ac + "\n", encoding="utf-8")
        self.addCleanup(lambda: [p.unlink(missing_ok=True) for p in (cap, bst, acp)])
        return cap, {"TERN_BATTERY_CAPACITY_PATH": cap.as_posix(),
                     "TERN_BATTERY_STATUS_PATH": bst.as_posix(), "TERN_AC_STATUS_PATH": acp.as_posix()}

    def test_modern_header_shows_clock_battery_and_charging(self):
        cap, env = self._battery_env("83", "Charging")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env=env)
        text = plain(h.screen)
        self.assertRegex(text, r"\b\d\d:\d\d\b", "clock missing from modern list header")
        self.assertIn("83%", text)
        self.assertIn("充电", text)
        right = [s for s in ass_items(h.screen) if not s["shape"] and "83%" in s["text"]]
        self.assertTrue(right, "battery should be part of the right header cluster")
        self.assertTrue(any(s["pos"] and s["pos"][0] == 1000 for s in right))
        # Battery changes are picked up by the 30 s status ticker (cache 10 s).
        cap.write_text("42\n", encoding="utf-8")
        h.advance(31)
        self.assertIn("42%", plain(h.screen), "battery percentage did not refresh on the timer")
        self.assertNotIn("83%", plain(h.screen))

    def test_retro_header_also_gets_clock_and_battery(self):
        cap, env = self._battery_env("77", "Discharging", "Discharging")
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      env=env, preload_script=BITMAP_RECORDER)
        joined = "\n".join(bitmap_texts(h))
        self.assertRegex(joined, r"\b\d\d:\d\d\b", "clock missing from retro list header")
        self.assertIn("77%", joined)
        self.assertNotIn("充电", joined)

    def test_clock_still_shows_when_there_is_no_battery_sysfs(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={"TERN_BATTERY_CAPACITY_PATH": (TMP / "missing-cap.txt").as_posix()})
        self.assertRegex(plain(h.screen), r"\b\d\d:\d\d\b", "clock should not depend on a battery")
        self.assertNotIn("nil", plain(h.screen))


class TestAutoUpdate(AuditTestCase):
    def test_auto_update_is_off_by_default(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.advance(2.0)
        self.assertEqual(h.async_calls, [], "auto_update off must not launch any updater")

    def test_setting_row_toggles_and_starts_background_update(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        open_settings(h, "maint")
        h.press("DOWN", 3)  # rows: clear, logs, reset, auto-update
        self.assertIn("自动更新节目源", h.screen)
        h.press("A")
        self.assertIn("auto_update=1", h.read_home("settings.txt") or "")
        self.assertIn("自动更新节目源: 开", plain(h.screen))
        self.assertEqual(len(h.async_calls), 1, "toggling on should start the background updater immediately")
        argv = h.async_calls[0]["args"].get("args") or []
        self.assertEqual(argv[0], "sh")
        self.assertTrue(argv[1].endswith("update_sources.sh"))
        self.assertTrue(argv[2].endswith(".auto_update_progress"))
        self.assertTrue(argv[3].endswith(".auto_update_cancel"))
        h.complete_subprocess(status=0, stdout="SUMMARY ok=0 fail=0\n")
        h.press("A")
        self.assertIn("auto_update=0", h.read_home("settings.txt") or "")
        self.assertIn("自动更新节目源: 关", plain(h.screen))

    def test_startup_update_reloads_current_source_and_stamp_skips_restart(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"})
        self.assertEqual(h.async_calls, [], "startup auto update should wait briefly for the UI")
        h.advance(1.6)
        calls = h.async_calls
        self.assertEqual(len(calls), 1)
        argv = calls[0]["args"].get("args") or []
        self.assertEqual(argv[0], "sh")
        self.assertTrue(argv[1].endswith("update_sources.sh"))
        self.assertTrue(argv[2].endswith(".auto_update_progress"))
        self.assertTrue(argv[3].endswith(".auto_update_cancel"))
        new_main = DEFAULT_PLAYLIST + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\nhttp://example.test/live/new.m3u8\n'
        h.write_playlist(new_main); h.refresh_sources()
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertIn("新频道", h.screen, "updated current source should be reloaded automatically")
        self.assertIn("节目源已自动更新", plain(h.screen))
        self.assertTrue((h.home / ".auto_update_last").exists())
        # A restart within six hours must skip the update.
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        h2.advance(1.6)
        self.assertEqual(h2.async_calls, [], "6h stamp should prevent an immediate repeat")
        self.assertTrue(h2.log_has("auto update: skipped"), h2.logs[-800:])

    def test_startup_update_during_playback_defers_reload_until_stop(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"})
        h.advance(1.6)
        self.assertEqual(len(h.async_calls), 1)
        h.press("A"); h.finish_load(); h.advance(0.1)
        playing_load = h.last_load
        new_main = DEFAULT_PLAYLIST + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\nhttp://example.test/live/new.m3u8\n'
        h.write_playlist(new_main); h.refresh_sources()
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertEqual(h.last_load, playing_load, "playback must not reload mid-stream")
        self.assertTrue(h.log_has("reload deferred until playback stops"), h.logs[-1000:])
        h.press("B")  # stop -> finish_stop applies the deferred reload
        self.assertIn("新频道", h.screen, "deferred reload should apply after stopping")


if __name__ == "__main__":
    unittest.main()
