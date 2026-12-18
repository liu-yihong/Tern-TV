"""AUDIT-3 P1/P4/UX-F/UX-J regressions: backlight persistence, sleep timer end,
listen-only warning/peek and the sleep-remaining readout.

P1   - the real brightness is persisted to $HOME/.backlight_saved before the
       screen is blanked; startup and the launcher EXIT trap restore it; 0 is
       never accepted as the original (fall back to max_brightness/2).
P4   - sleep_end=stop|exit; listen-only keeps the screen dark after a timer
       stop; one-minute warning with any-key cancel.
UX-F - listen-only warns for ~3 s before the first backlight-off; any key
       wakes the screen for 5 s (banner + hints) and it blanks again.
UX-J - "睡眠 N 分钟" in the playback info card and the channel banner.
"""
import shlex
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import MULTILINE_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST, ass_lines, plain  # noqa: E402
from test_extras import open_settings  # noqa: E402

TMP = HERE / ".tmp"
LAUNCHER = HERE.parent / "deploy" / "tern-tv.sh"
LISTEN_WARN = "只听模式 · 屏幕将在 3 秒后关闭 · B 停止"
SLEEP_WARN = "即将停止 · 按任意键继续"


class PowerTestCase(AuditTestCase):
    """Hermetic backlight path + max_brightness path inside tests/.tmp."""

    def backlight(self, value="204\n", max_value="255\n"):
        d = TMP / ("audit3-power-" + uuid.uuid4().hex[:10])
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        bl = d / "brightness"
        if value is not None:
            bl.write_text(value, encoding="utf-8")
        env = {"TERN_BACKLIGHT_PATH": bl.as_posix()}
        if max_value is not None:
            mx = d / "max_brightness"
            mx.write_text(max_value, encoding="utf-8")
            env["TERN_BACKLIGHT_MAX_PATH"] = mx.as_posix()
        return bl, env

    @staticmethod
    def saved(h):
        p = h.home / ".backlight_saved"
        return p.read_text(encoding="utf-8").strip() if p.exists() else None

    @staticmethod
    def bright(bl):
        return bl.read_text(encoding="utf-8").strip()


class TestP1BacklightPersistence(PowerTestCase):
    def test_crash_recovery_restores_saved_brightness_not_zero(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204", "blinding the screen must persist the real brightness")
        # Simulate an mpv crash: the marker stays on disk and no shutdown event runs.
        self.assertTrue((h.home / ".backlight_saved").exists())
        h2 = h.restart(env=env)
        self.addCleanup(h2.cleanup)
        self.assertEqual(self.bright(bl), "204", "next start must write the saved brightness back")
        self.assertFalse((h2.home / ".backlight_saved").exists(), "saved marker must be consumed")
        self.assertIn("recovered saved backlight 204", h2.logs)
        # The recovered 204 (not the 0 left on disk) is the original from now on.
        h2.press("A"); h2.finish_load(); h2.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h2), "204")
        h2.press("B"); h2.advance(0.2)
        self.assertEqual(self.bright(bl), "204", "the restored original must be 204, not 0")
        self.assertIsNone(self.saved(h2))

    def test_startup_restores_valid_saved_file_and_uses_it_as_original(self):
        bl, env = self.backlight("0\n", max_value="100\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env,
                      home_files={".backlight_saved": "150\n"})
        self.assertEqual(self.bright(bl), "150", "startup must write the saved value back")
        self.assertIsNone(self.saved(h), "the saved file is consumed on startup restore")
        self.assertIn("recovered saved backlight 150", h.logs)
        # The restored value is the original (not 0 nor the max/2 fallback 50).
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "150")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "150")

    def test_zero_saved_file_is_never_accepted_as_the_original(self):
        bl, env = self.backlight("0\n", max_value="100\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env,
                      home_files={".backlight_saved": "0\n"})
        self.assertEqual(self.bright(bl), "50", "a 0 marker must be ignored; fall back to max/2")
        self.assertIsNone(self.saved(h), "the invalid marker must be removed")
        self.assertIn("ignored invalid .backlight_saved", h.logs)
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.saved(h), "50", "the fallback, never 0, becomes the original")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "50")

    def test_zero_brightness_without_saved_file_falls_back_to_half_of_max(self):
        # max_brightness is derived as the sibling of TERN_BACKLIGHT_PATH.
        bl, env = self.backlight("0\n", max_value="100\n")
        env.pop("TERN_BACKLIGHT_MAX_PATH")
        self.assertTrue((bl.parent / "max_brightness").exists())
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        self.assertEqual(self.bright(bl), "50", "0 brightness must fall back to max_brightness/2")
        self.assertIsNone(self.saved(h))
        self.assertIn("fallback to max_brightness/2=50", h.logs)
        # ...and 50 (not 0) is the original restored on a normal stop.
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "50")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "50")

    def test_missing_brightness_file_uses_max_override_fallback(self):
        bl, env = self.backlight(None, max_value="84\n")
        self.assertFalse(bl.exists())
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, env=env)
        self.assertEqual(self.bright(bl), "42", "missing brightness must be written to max/2")
        self.assertIn("fallback to max_brightness/2=42", h.logs)

    def test_normal_stop_restores_and_cleans_then_shutdown_also_restores(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        # A clean shutdown while listen-only is blanked also restores.
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        h.emit("shutdown", {})
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))


class TestP1LauncherCleanup(unittest.TestCase):
    """The launcher restores .backlight_saved on EXIT/TERM/INT (P1)."""

    @staticmethod
    def _restore_function():
        src = LAUNCHER.read_text(encoding="utf-8")
        start = src.index("backlight_restore() {")
        end = src.index("\n}\n", start) + 3
        return src, src[start:end]

    def test_cleanup_is_wired_to_exit_term_and_int_traps(self):
        src, fn = self._restore_function()
        self.assertIn("$GAMEDIR/.backlight_saved", fn)
        self.assertIn("${TERN_BACKLIGHT_PATH:-/sys/class/backlight/backlight/brightness}", fn)
        self.assertIn("rm -f", fn)
        self.assertIn('[ "$val" -gt 0 ]', fn, "the launcher must never write 0 back")
        cleanup_start = src.index("cleanup() {")
        cleanup = src[cleanup_start:src.index("\n}\n", cleanup_start)]
        self.assertIn("backlight_restore", cleanup)
        self.assertIn("trap cleanup EXIT", src)
        self.assertIn("trap 'cleanup; exit 143' TERM", src)
        self.assertIn("trap 'cleanup; exit 130' INT", src)

    def test_backlight_restore_bash_function_restores_positive_value_only(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash not available")
        _, fn = self._restore_function()
        d = TMP / ("audit3-sh-" + uuid.uuid4().hex[:10])
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        bl = d / "brightness"
        saved = d / ".backlight_saved"
        script = "GAMEDIR=%s\nTERN_BACKLIGHT_PATH=%s\n%s\nbacklight_restore\n" % (
            shlex.quote(d.as_posix()), shlex.quote(bl.as_posix()), fn)
        try:
            bl.write_text("0\n", encoding="utf-8")
            saved.write_text("204\n", encoding="utf-8")
            proc = subprocess.run([bash, "-c", script], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            self.skipTest("bash unusable: %r" % (exc,))
        if proc.returncode != 0:
            self.skipTest("bash unusable here: %r" % ((proc.stderr or proc.stdout)[:200],))
        self.assertEqual(self.bright_of(bl), "204")
        self.assertFalse(saved.exists(), "the launcher removes the saved marker")
        # A 0 marker is never written back; it is just removed.
        bl.write_text("100\n", encoding="utf-8")
        saved.write_text("0\n", encoding="utf-8")
        subprocess.run([bash, "-c", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(self.bright_of(bl), "100")
        self.assertFalse(saved.exists())

    @staticmethod
    def bright_of(bl):
        return bl.read_text(encoding="utf-8").strip()


class TestP4SleepEndSetting(PowerTestCase):
    def test_sleep_end_row_is_after_listen_only_and_cycles(self):
        bl, env = self.backlight()
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, env=env)
        open_settings(h, "play")
        h.press("DOWN", 8)  # listen_only is still the 9th row
        self.assertIn("只听模式", plain(h.screen))
        self.assertIn("← 关 →", plain(h.screen))
        h.press("DOWN")  # the new row must be directly after listen_only
        self.assertIn("睡眠结束后", plain(h.screen))
        self.assertIn("← 停止播放 →", plain(h.screen))
        # all 10 play rows still fit above the divider line (y=636)
        pos = {ln["text"]: ln["pos"] for ln in ass_lines(h.screen) if ln["text"] in ("只听模式", "睡眠结束后")}
        self.assertIn("睡眠结束后", pos)
        self.assertLess(pos["睡眠结束后"][1], 636, "the 10th play row must stay above the divider")
        self.assertGreater(pos["睡眠结束后"][1], pos["只听模式"][1], "sleep_end must follow listen_only")
        h.press("RIGHT")
        self.assertIn("sleep_end=exit", h.read_home("settings.txt") or "")
        self.assertIn("← 退出 Tern TV →", plain(h.screen))
        self.assertIn("睡眠结束后: 退出 Tern TV", plain(h.screen))
        # persisted and loaded again on restart
        h2 = h.restart(env=env)
        self.addCleanup(h2.cleanup)
        open_settings(h2, "play")
        h2.press("DOWN", 9)
        self.assertIn("睡眠结束后", plain(h2.screen))
        self.assertIn("← 退出 Tern TV →", plain(h2.screen))
        h2.press("LEFT")
        self.assertIn("sleep_end=stop", h2.read_home("settings.txt") or "")

    def test_sleep_end_is_validated_saved_and_reset(self):
        bl, env = self.backlight()
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1", "sleep_end": "bogus"}, env=env)
        open_settings(h, "play")
        h.press("DOWN", 9)
        self.assertIn("← 停止播放 →", plain(h.screen), "an invalid sleep_end must validate to stop")
        h.press("RIGHT")  # stop -> exit
        self.assertIn("sleep_end=exit", h.read_home("settings.txt") or "")
        h.press("R1", 3)  # maint tab
        h.press("DOWN", 2)  # 恢复默认设置
        h.press("A")
        self.assertIn("恢复默认设置？", plain(h.screen))
        h.press("RIGHT")
        h.press("A")
        self.assertIn("已恢复默认设置", plain(h.screen))
        self.assertIn("sleep_end=stop", h.read_home("settings.txt") or "")
        self.assertIn("listen_only=0", h.read_home("settings.txt") or "")


class TestP4SleepTimerFlow(PowerTestCase):
    def test_sleep_timer_stop_in_listen_only_keeps_screen_dark_until_a_key(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15", "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load()
        h.advance(3.05)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        # 840 s: the one-minute warning wakes the screen (blanked again after 5 s).
        h.advance(840 - 3.05)
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204")
        h.advance(5.0)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        h.advance(55.0)  # exactly 900 s: the timer fires
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "0", "a sleep-timer stop in listen-only must keep the screen dark")
        self.assertEqual(self.saved(h), "204")
        self.assertIn("全部分组", plain(h.screen), "the timer returns to the list")
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        self.assertIn("sleep timer fired: stopping playback", h.logs)
        # Nothing restores the brightness by itself after the timer.
        h.advance(30)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        # Any key deliberately wakes the list and restores the original brightness.
        h.press("DOWN")
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        self.assertIn("screen woken by key", h.logs)
        self.assertIn("全部分组", plain(h.screen))
        # The wake key is consumed: the selection did not move to Beta yet.
        self.assertIn("Alpha", plain(h.screen))

    def test_sleep_end_exit_quits_app_and_restores_the_screen(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST,
                      settings={**FAST, "sleep_timer": "15", "listen_only": "1", "sleep_end": "exit"},
                      env=env)
        h.press("A"); h.finish_load(); h.advance(900.05)
        self.assertEqual(h.exits, 1, "sleep_end=exit must quit Tern TV")
        self.assertEqual(h.stop_count, 0, "the exit path does not need stop_playback")
        self.assertEqual(self.bright(bl), "204", "leaving the app restores the screen")
        self.assertIsNone(self.saved(h))
        self.assertIn("sleep timer fired: exiting Tern TV", h.logs)
        self.assertIn("sleep_end=exit", h.read_home("settings.txt") or "")
        self.assertIn("sleep_timer=15", h.read_home("settings.txt") or "")

    def test_sleep_end_exit_also_quits_when_listen_only_is_off(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15", "sleep_end": "exit"}, env=env)
        h.press("A"); h.finish_load(); h.advance(900.05)
        self.assertEqual(h.exits, 1)
        self.assertEqual(h.stop_count, 0)
        self.assertEqual(self.bright(bl), "204")

    def test_one_minute_warning_text_and_any_key_cancels_the_pending_stop(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15"}, env=env)
        h.press("A"); h.finish_load()
        h.advance(839.9)
        self.assertNotIn(SLEEP_WARN, plain(h.screen), "no warning before the last minute")
        h.advance(0.2)
        self.assertIn(SLEEP_WARN, plain(h.screen), "one minute before the timer ends")
        self.assertEqual(h.stop_count, 0)
        # Any key cancels: pressing A must not also toggle pause.
        h.press("A")
        self.assertFalse(h.get_prop("pause"), "the cancelling key must not reach the playback handler")
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        self.assertIn("已取消睡眠定时，继续播放", plain(h.screen))
        self.assertIn("sleep timer cancelled by key", h.logs)
        h.advance(120)
        self.assertEqual(h.stop_count, 0, "a cancelled timer must not stop playback later")
        self.assertNotIn("全部分组", plain(h.screen), "playback must continue after a cancel")
        self.assertNotIn(SLEEP_WARN, plain(h.screen))

    def test_sleep_warning_in_listen_only_wakes_and_any_key_cancels(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15", "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(3.05)
        self.assertEqual(self.bright(bl), "0")
        h.advance(840 - 3.05)
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204", "the warning wakes the dark listen-only screen")
        # Any key cancels the pending stop and continues playback (not zapping).
        h.press("DOWN")
        self.assertIn("已取消睡眠定时，继续播放", plain(h.screen))
        self.assertIn("sleep timer cancelled by key", h.logs)
        h.advance(10)  # the 5 s warning peek ends; playback continues
        self.assertEqual(self.bright(bl), "0")
        h.advance(60)  # the original 900 s mark has passed: still playing
        self.assertEqual(h.stop_count, 0)
        self.assertNotIn("全部分组", plain(h.screen))
        self.assertNotIn(SLEEP_WARN, plain(h.screen))

    def test_restarting_playback_rearms_timer_without_a_stale_deadline(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15"}, env=env)
        h.press("A"); h.finish_load(); h.advance(100)
        h.press("B"); h.advance(0.2)
        self.assertEqual(h.stop_count, 1)
        h.press("A"); h.finish_load()  # new session at t=100.2 -> deadline 1000.2
        h.advance(800)  # t=900.2: the stale deadline from the first session would be here
        self.assertEqual(h.stop_count, 1, "the old sleep deadline must not stop the new session")
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        h.advance(40)  # t=940.2: one minute before the new deadline
        self.assertIn(SLEEP_WARN, plain(h.screen))
        h.advance(60)  # t=1000.2: fires
        self.assertEqual(h.stop_count, 2)
        self.assertIn("全部分组", plain(h.screen))


class TestUXFListenOnly(PowerTestCase):
    def test_listen_only_start_warns_for_3s_then_blanks_the_screen(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertIn(LISTEN_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204", "the screen must stay on during the warning")
        self.assertEqual(h.get_prop("vid"), "no")
        h.advance(2.7)  # t=2.8: still inside the 3 s window
        self.assertIn(LISTEN_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204")
        h.advance(0.3)  # t=3.1: the delayed backlight-off has fired
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        self.assertNotIn(LISTEN_WARN, plain(h.screen))

    def test_any_key_wakes_the_screen_for_5s_then_it_blanks_again(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        # R2 (volume +5) is a normal playback key: it wakes the screen and still acts.
        h.press("R2")
        self.assertEqual(self.bright(bl), "204", "any key wakes the listen-only screen")
        self.assertIsNone(self.saved(h))
        self.assertEqual(h.get_prop("volume"), 85, "the wake key is still handled normally")
        wake = plain(h.screen)
        self.assertIn("Alpha", wake, "the channel banner is shown on wake")
        self.assertIn("换台", wake, "the playback hints are shown on wake")
        h.advance(4.8)  # t=7.9: inside the 5 s peek
        self.assertEqual(self.bright(bl), "204")
        h.advance(0.3)  # t=8.2: the peek has expired
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        self.assertIn("peek ended", h.logs)
        # Ordinary B stop after the peek still restores the brightness.
        h.press("B"); h.advance(0.2)
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        h.advance(10)
        self.assertEqual(self.bright(bl), "204", "normal stop must leave the screen restored")

    def test_stopping_before_the_3s_warning_finishes_cancels_the_off(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(0.5)
        self.assertIn(LISTEN_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204")
        h.press("B"); h.advance(0.2)
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h), "no screen-off happened, so no saved marker exists")
        h.advance(4.0)
        self.assertEqual(self.bright(bl), "204", "the cancelled 3 s timer must not blank the screen")
        self.assertIsNone(self.saved(h))
        self.assertNotIn(LISTEN_WARN, plain(h.screen))


class TestUXJSleepRemaining(PowerTestCase):
    def test_info_card_and_banner_show_remaining_minutes_and_update(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15", "play_info": "on"}, env=env)
        h.press("A"); h.finish_load(); h.advance(0.1)
        text = plain(h.screen)
        self.assertIn("播放信息", text)
        self.assertIn("睡眠 15 分钟", text)
        self.assertGreaterEqual(text.count("睡眠 15 分钟"), 2,
                                "expected the info card row and the channel banner to both show it")
        h.advance(61)  # t=61.1 -> ceil(838.9 / 60) = 14 minutes left
        text = plain(h.screen)
        self.assertIn("睡眠 14 分钟", text, "remaining time must be derived from the deadline")
        self.assertNotIn("睡眠 15 分钟", text)
        # a zap shows the banner again with the recomputed remaining time
        h.press("DOWN"); h.advance(0.45); h.finish_load(); h.advance(0.1)
        text = plain(h.screen)
        self.assertIn("Beta", text)
        self.assertIn("睡眠 14 分钟", text)
        self.assertGreaterEqual(text.count("睡眠 14 分钟"), 2)

    def test_remaining_time_is_hidden_when_unset_or_not_playing(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "play_info": "on"}, env=env)
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertIn("播放信息", plain(h.screen))
        self.assertNotIn("睡眠", plain(h.screen), "no timer set: no sleep row in the card or banner")
        h2 = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15", "play_info": "on"}, env=env)
        h2.press("A"); h2.finish_load(); h2.advance(0.1)
        self.assertIn("睡眠 15 分钟", plain(h2.screen))
        h2.press("B"); h2.advance(0.2)
        self.assertNotIn("睡眠", plain(h2.screen), "not playing: the remaining time is hidden")

    def test_retro_info_card_and_banner_show_remaining_minutes(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST,
                      settings={**FAST, "theme": "amber", "sleep_timer": "15", "play_info": "on"},
                      env=env)
        h.press("A"); h.finish_load(); h.advance(0.1)
        text = plain(h.screen)
        self.assertIn("播放信息", text)
        self.assertIn("Alpha", text)
        self.assertIn("睡眠 15 分钟", text)
        self.assertGreaterEqual(text.count("睡眠 15 分钟"), 2,
                                "retro info card and retro channel banner must both show it")
        h.advance(61)
        self.assertIn("睡眠 14 分钟", plain(h.screen))


if __name__ == "__main__":
    unittest.main()
