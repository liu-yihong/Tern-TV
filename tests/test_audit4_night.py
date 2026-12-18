# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-4 night regressions: R1 (sleep warning extends), UX-K (first key only
wakes the dark listen-only screen), UX-L (no light during the listen-only sleep
warning, volume fades out), and R3 (the sleep_end description).

R1   - a key during the one-minute warning re-arms the timer with the chosen
       settings.sleep_timer length, shows 睡眠已延长 N 分钟, the warning repeats
       before the new deadline, and extending works more than once.  The old
       已取消睡眠定时，继续播放 toast is gone; 睡眠定时=关 in settings is the
       way to cancel for good.
UX-K - while the listen-only screen is dark, the first key press only wakes it
       for 5 s (banner + hints) and is consumed: DOWN does not zap, A does not
       pause, Y does not favourite, SELECT does not cycle, etc.  Presses during
       the peek act normally.  B (raw x) is the exception: it stops playback
       immediately.  AUDIT-5 S1: the raw analog stick keys i/k/j/m are dropped
       during playback, so they never wake or extend anything.
UX-U - the 5 s wake peek is dim: 30% of the saved brightness, floored and at
       least 1 (204 -> 61).  .backlight_saved stays on disk for the whole peek
       and is only consumed when full brightness is restored (stop, leaving
       listen-only, shutdown).
UX-L - the sleep warning never wakes the dark listen-only screen; the volume
       fades from the current level to 0 in ten steps over the last minute
       without touching settings.volume, and is restored on extend, stop,
       timer fire and exit.  A peek that is already awake shows the warning.
R3   - the 睡眠结束后 description says exiting returns to EmulationStation and
       lights the screen again (≤30 chars, one retro line).
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import MULTILINE_PLAYLIST  # noqa: E402
from test_audit import FAST, ass_lines, plain  # noqa: E402
from test_audit3_power import SLEEP_WARN, PowerTestCase  # noqa: E402
from test_extras import open_settings  # noqa: E402

BETA = "http://example.test/beta/1.m3u8"
EXTEND15 = "睡眠已延长 15 分钟"
EXTEND30 = "睡眠已延长 30 分钟"


class NightCase(PowerTestCase):
    """Shared setup: a listen-only session with the screen already blanked."""

    def boot_dark(self, **extra):
        bl, env = self.backlight("204\n")
        settings = {**FAST, "listen_only": "1"}
        settings.update(extra)
        h = self.boot(MULTILINE_PLAYLIST, settings=settings, env=env)
        h.press("A"); h.finish_load()
        h.advance(3.1)
        self.assertEqual(self.bright(bl), "0", "listen-only must blank after the 3 s warning")
        self.assertEqual(self.saved(h), "204")
        return h, bl

    def advance_to_warning(self, h, seconds=840):
        """boot_dark leaves the clock at 3.1 s; the 15-min warning is at 840 s."""
        h.advance(seconds + 0.2 - 3.1)


class TestR1SleepWarningExtends(NightCase):
    def test_key_extends_30_minutes_warning_repeats_and_works_more_than_once(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "30"}, env=env)
        h.press("A"); h.finish_load()
        loads = list(h.loads())
        h.advance(1740.1)  # warning at 30*60-60 = 1740 s
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(h.stop_count, 0)
        # R1: DOWN extends instead of zapping; the message is exactly N minutes.
        h.press("DOWN")
        self.assertIn(EXTEND30, plain(h.screen))
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        self.assertNotIn("已取消睡眠定时", plain(h.screen))
        self.assertNotIn("已取消睡眠定时，继续播放", h.logs)
        self.assertEqual(h.loads(), loads, "the extending key must not zap")
        self.assertEqual(h.logs.count("sleep timer extended by key: DOWN -> 30 min"), 1)
        self.assertEqual(h.stop_count, 0)
        # New deadline 1740.1 + 1800 = 3540.1; warning repeats at 3480.1.
        h.advance(60)  # t=1800.1: the old 1800 s deadline must be stale
        self.assertEqual(h.stop_count, 0)
        self.assertNotIn("全部分组", plain(h.screen))
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        h.advance(1680.2)  # t=3480.3: the warning repeats before the extended deadline
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(h.stop_count, 0)
        # A second key extends again; Y must not favourite while extending.
        h.advance(0.5)  # t=3480.8
        h.press("Y")
        self.assertIn(EXTEND30, plain(h.screen))
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(h.logs.count("sleep timer extended by key: f -> 30 min"), 1)
        self.assertEqual((h.read_home("favorites.txt") or "").strip(), "", "Y must not favourite while extending")
        self.assertEqual(h.stop_count, 0)
        # New deadline 3480.8 + 1800 = 5280.8; warning repeats at 5220.8.
        h.advance(60)  # t=3540.8: the first extension deadline is stale too
        self.assertEqual(h.stop_count, 0)
        self.assertNotIn("全部分组", plain(h.screen))
        self.assertNotIn(SLEEP_WARN, plain(h.screen))
        h.advance(1680.2)  # t=5221.0: the warning repeats after the second extend
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(h.stop_count, 0)
        h.advance(59.0)  # t=5280.0: still before the extended deadline
        self.assertEqual(h.stop_count, 0)
        self.assertIn(SLEEP_WARN, plain(h.screen))
        h.advance(1.0)  # t=5281.0: the twice-extended timer fires
        self.assertEqual(h.stop_count, 1)
        self.assertIn("全部分组", plain(h.screen))

    def test_analog_key_during_listen_only_warning_is_ignored(self):
        """AUDIT-5 S1: a drifting stick must not extend the warning or wake the screen."""
        h, bl = self.boot_dark(sleep_timer="15")
        loads = list(h.loads())
        self.advance_to_warning(h)  # t=840.2
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "0")
        self.assertLess(h.get_prop("volume"), 80)
        for key in ("i", "k", "j", "m"):
            h.press(key)  # raw analog keys: dropped before ambient_key while playing
            self.assertEqual(self.bright(bl), "0", "stick %s must not wake the dark screen" % key)
            self.assertEqual(self.saved(h), "204", "the saved brightness marker must stay intact")
            self.assertEqual(h.loads(), loads, "the analog key must not zap")
            self.assertEqual(h.stop_count, 0, "the analog key must not stop playback")
        self.assertNotIn(EXTEND15, plain(h.screen), "a stick must not extend the sleep timer")
        self.assertNotIn("睡眠已延长", plain(h.screen))
        self.assertFalse(h.log_has("sleep timer extended"), h.logs[-1200:])
        self.assertFalse(h.log_has("screen woken for 5 s"), h.logs[-1200:])
        self.assertEqual(h.get_prop("volume"), 72, "the fade keeps its schedule")
        h.advance(60)  # t=900.2: the un-extended deadline still fires on time
        self.assertEqual(h.stop_count, 1, "the timer was not extended by the sticks")
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(h.get_prop("volume"), 80, "the timer fire restores the volume")

    def test_b_during_sleep_warning_stops_playback_instead_of_extending(self):
        h, bl = self.boot_dark(sleep_timer="15")
        self.advance_to_warning(h)
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertLess(h.get_prop("volume"), 80)
        h.press("B")  # UX-K exception: B stops at once, even during the warning
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "204", "B stop restores the screen")
        self.assertIsNone(self.saved(h))
        self.assertNotIn("睡眠已延长", plain(h.screen))
        self.assertNotIn("sleep timer extended", h.logs)
        self.assertNotIn("sleep timer fired", h.logs)
        self.assertEqual(h.get_prop("volume"), 80, "stopping restores the faded volume")
        self.assertIn("全部分组", plain(h.screen))
        # A later settings save must still write the untouched original volume:
        # the fade changed only mpv's volume property, never settings.volume.
        open_settings(h, "play")
        h.press("A")  # toggle 自动换线 -> save_settings() writes the whole settings file
        self.assertIn("volume=80", h.read_home("settings.txt") or "",
                      "the fade must never modify settings.volume")

    def test_sleep_dark_list_first_b_only_wakes_the_list_and_does_not_quit(self):
        h, bl = self.boot_dark(sleep_timer="15")
        self.advance_to_warning(h)
        h.advance(60.2)  # t=900.4: timer fires, the list stays dark in listen-only
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        h.press("B")  # sleepDark ordering: the first key only wakes the list
        self.assertEqual(h.exits, 0, "B must not quit from the dark list")
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        self.assertIn("全部分组", plain(h.screen))
        self.assertIn("screen woken by key", h.logs)


class TestUXKFirstPressOnlyWakes(NightCase):
    NORMAL_KEYS = ["UP", "DOWN", "LEFT", "RIGHT", "A", "Y", "X", "START", "SELECT", "L1", "R1", "L2", "R2", "ENTER"]

    def test_every_normal_key_only_wakes_and_is_consumed_while_dark(self):
        for key in self.NORMAL_KEYS:
            with self.subTest(key=key):
                h, bl = self.boot_dark()
                loads = list(h.loads())
                fav = h.read_home("favorites.txt")
                settings_before = h.read_home("settings.txt")
                h.press(key)
                self.assertEqual(self.bright(bl), "61", "the dark first press wakes the dim 30% peek")
                self.assertEqual(self.saved(h), "204", "the peek keeps the saved-brightness marker")
                wake = plain(h.screen)
                self.assertIn("Alpha", wake, "the channel banner is shown on wake")
                self.assertIn("换台", wake, "the playback hints are shown on wake")
                self.assertNotIn("已收藏", wake)
                self.assertEqual(h.loads(), loads, "%s must be consumed, not act" % key)
                self.assertFalse(h.get_prop("pause"), "A/ENTER must not pause on the wake press")
                self.assertEqual(h.get_prop("volume"), 80, "L2/R2 must not change the volume on the wake press")
                self.assertEqual(h.read_home("favorites.txt"), fav, "Y must not favourite on the wake press")
                self.assertEqual(h.stop_count, 0)
                # Wait past any deferred action (zap debounce 0.4 s, settings save 2 s).
                h.advance(2.2)
                self.assertEqual(h.loads(), loads, "%s must not zap/switch line after a delay" % key)
                self.assertEqual(h.read_home("settings.txt"), settings_before, "%s must not change a setting" % key)
                self.assertEqual(h.get_prop("volume"), 80)
                self.assertEqual(self.bright(bl), "61", "still inside the 5 s peek")
                self.assertEqual(self.saved(h), "204", "the peek keeps the saved-brightness marker")

    def test_analog_stick_keys_do_not_wake_the_dark_screen(self):
        """AUDIT-5 S1: sticks in listenDark have no effect; a normal key still wakes."""
        for key in ("i", "k", "j", "m"):
            with self.subTest(key=key):
                h, bl = self.boot_dark()
                loads = list(h.loads())
                fav = h.read_home("favorites.txt")
                h.press(key)
                self.assertEqual(self.bright(bl), "0", "analog key must not wake the dark screen")
                self.assertEqual(self.saved(h), "204", "the saved brightness marker must stay intact")
                self.assertNotIn("listen-only: screen woken for 5 s", h.logs)
                self.assertEqual(h.read_home("favorites.txt"), fav)
                self.assertFalse(h.get_prop("pause"))
                self.assertEqual(h.get_prop("volume"), 80, "the stick is dropped, not acted on")
                self.assertEqual(h.loads(), loads)
                self.assertEqual(h.stop_count, 0)
                h.advance(0.8)  # past the zap debounce: still dark, still nothing happened
                self.assertEqual(self.bright(bl), "0")
                self.assertEqual(self.saved(h), "204")
                self.assertEqual(h.loads(), loads, "analog drift must not zap")
                # A normal key still wakes the dark screen (into the dim 5 s peek).
                h.press("DOWN")
                self.assertEqual(self.bright(bl), "61", "a normal key must still wake the dim peek")
                self.assertEqual(self.saved(h), "204")
                self.assertEqual(h.loads(), loads, "the waking key is consumed, not a zap")
                self.assertIn("listen-only: screen woken for 5 s", h.logs)
                wake = plain(h.screen)
                self.assertIn("Alpha", wake)
                self.assertIn("换台", wake)

    def test_presses_during_the_5s_peek_act_normally(self):
        h, bl = self.boot_dark()
        loads = list(h.loads())
        h.press("DOWN")  # dark first press: only wakes (dim peek)
        self.assertEqual(self.bright(bl), "61", "the 5 s wake peek is dim: 30% of 204")
        self.assertEqual(self.saved(h), "204")
        self.assertEqual(h.loads(), loads)
        h.press("DOWN")  # second press, during the peek: normal zap
        h.advance(0.45)
        self.assertEqual(h.loads()[-1], BETA, "a DOWN during the peek zaps channels")
        h.finish_load(); h.advance(0.1)
        self.assertIn("Beta", plain(h.screen))
        # A during the peek pauses and resumes.
        h.press("A")
        self.assertTrue(h.get_prop("pause"), "A during the peek pauses")
        h.press("A")
        self.assertFalse(h.get_prop("pause"))
        # Y during the peek favourites the current channel.
        h.press("Y")
        self.assertIn("Beta", h.read_home("favorites.txt") or "")
        self.assertIn("已收藏 Beta", plain(h.screen))
        # R2 during the peek changes the volume.
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), 85, "R2 during the peek changes the volume")
        self.assertTrue(h.volume_screen, "the volume OSD appears for the acted-on key")
        self.assertEqual(self.bright(bl), "61", "still peeking while the keys act")
        self.assertEqual(self.saved(h), "204")

    def test_b_stops_playback_immediately_while_dark(self):
        h, bl = self.boot_dark()
        h.press("B")
        self.assertEqual(h.stop_count, 1, "B is the exception: it stops at once")
        self.assertEqual(self.bright(bl), "204", "the stop path restores the screen")
        self.assertIsNone(self.saved(h))
        self.assertIn("全部分组", plain(h.screen))
        h.advance(6)
        self.assertEqual(self.bright(bl), "204", "no stale peek timer re-blanks after B")


class TestUXLSleepWarningDarkAndFade(NightCase):
    def test_warning_stays_dark_and_fades_volume_to_zero_in_ten_steps(self):
        h, bl = self.boot_dark(sleep_timer="15")
        settings_before = h.read_home("settings.txt")
        self.advance_to_warning(h)  # t=840.2: the warning has just started
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "0", "the warning must not light the listen-only screen")
        self.assertNotIn("listen-only: screen woken for 5 s", h.logs)
        self.assertEqual(self.saved(h), "204")
        self.assertEqual(h.get_prop("volume"), 72, "first fade step: 80 -> 72")
        self.assertIn("sleep fade: starting at volume 80", h.logs)
        expected = [64, 56, 48, 40, 32, 24, 16, 8, 0]
        for i, want in enumerate(expected):
            h.advance(6.0)
            self.assertEqual(h.get_prop("volume"), want, "fade step %d/10" % (i + 2))
            self.assertEqual(self.bright(bl), "0", "the screen stays dark for the whole final minute")
            self.assertEqual(self.saved(h), "204")
        self.assertIn(SLEEP_WARN, plain(h.screen), "the warning is still pending before the stop")
        self.assertEqual(h.read_home("settings.txt"), settings_before, "the fade must never touch settings.volume")
        h.advance(6.0)  # t=900.2: timer fire
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(h.get_prop("volume"), 80, "the timer fire restores the original volume")
        self.assertEqual(self.bright(bl), "0", "listen-only still stays dark after the stop")
        self.assertEqual(self.saved(h), "204")
        self.assertIn("sleep fade: volume restored to 80", h.logs)
        self.assertEqual(h.read_home("settings.txt"), settings_before)

    def test_already_awake_peek_shows_the_warning_then_blanks_again(self):
        h, bl = self.boot_dark(sleep_timer="15")
        h.advance(837 - 3.1)  # t=837: wake so the 5 s peek (until 842) covers 840
        h.press("SELECT")
        self.assertEqual(self.bright(bl), "61", "the wake peek is dim")
        self.assertEqual(self.saved(h), "204")
        h.advance(3.2)  # t=840.2: warning while the peek is awake
        self.assertIn(SLEEP_WARN, plain(h.screen), "an already awake screen shows the warning normally")
        self.assertEqual(self.bright(bl), "61", "the peek is still running")
        self.assertEqual(h.get_prop("volume"), 72, "the fade still runs during the peek")
        h.advance(2.0)  # t=842.2: the peek expires
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        self.assertIn("peek ended", h.logs)
        self.assertEqual(h.get_prop("volume"), 72)
        h.advance(4.0)  # t=846.2: next fade step
        self.assertEqual(self.bright(bl), "0", "no new flash after the peek ends")
        self.assertEqual(h.get_prop("volume"), 64)

    def test_extend_restores_volume_and_a_later_warning_fades_again(self):
        h, bl = self.boot_dark(sleep_timer="15")
        self.advance_to_warning(h)  # t=840.2
        self.assertEqual(h.get_prop("volume"), 72)
        h.advance(12.0)  # t=852.2: steps at 846 and 852
        self.assertEqual(h.get_prop("volume"), 56)
        self.assertEqual(self.bright(bl), "0")
        h.press("DOWN")  # extend + wake
        self.assertEqual(self.bright(bl), "61", "extend wakes into the dim 30% peek")
        self.assertEqual(self.saved(h), "204", "the peek keeps the saved marker")
        self.assertIn(EXTEND15, plain(h.screen))
        self.assertEqual(h.get_prop("volume"), 80, "extending restores the faded volume")
        self.assertIn("sleep fade: volume restored to 80", h.logs)
        # SELECT during the peek acts normally and saves settings: the saved
        # volume must still be the original 80, never the faded level.
        h.press("SELECT")
        self.assertIn("volume=80", h.read_home("settings.txt") or "",
                      "the fade must never modify settings.volume")
        # New deadline 852.2 + 900 = 1752.2; warning at 1692.2.
        h.advance(10.0)  # t=862.2: the peek ended at 857.2; no fade until the new warning
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(h.get_prop("volume"), 80, "the restored volume stays after the peek")
        h.advance(830.2)  # t=1692.4: the warning repeats and the fade starts again
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "0", "the repeated warning still stays dark")
        self.assertEqual(h.get_prop("volume"), 72, "a new fade starts from the restored level")
        self.assertEqual(h.logs.count("sleep fade: starting at volume 80"), 2)
        h.advance(6.0)  # t=1698.4: second step of the new fade
        self.assertEqual(h.get_prop("volume"), 64)
        h.advance(54.0)  # t=1752.4: the extended timer fires
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(h.get_prop("volume"), 80, "the fire restores the original volume again")
        self.assertEqual(self.bright(bl), "0")

    def test_no_volume_fade_outside_listen_only(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15"}, env=env)
        h.press("A"); h.finish_load()
        h.advance(840.2)
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204", "the normal warning is still visible")
        self.assertEqual(h.get_prop("volume"), 80, "the fade is only for listen-only")
        self.assertNotIn("sleep fade:", h.logs)


class TestR3SleepEndDescription(NightCase):
    def test_sleep_end_description_says_exit_returns_to_es_and_lights_the_screen(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "sleep_timer": "15"})
        open_settings(h, "play")
        h.press("DOWN", 9)  # sleep_end is the 10th play row
        self.assertIn("睡眠结束后", plain(h.screen))
        desc = [l["text"] for l in ass_lines(h.screen) if l["pos"] and 636 < l["pos"][1] < 700]
        self.assertTrue(desc, "no description line rendered for the sleep_end row")
        joined = "\n".join(desc)
        self.assertIn("退出", joined)
        self.assertIn("亮屏", joined, "R3: the description must say exiting lights the screen: %r" % joined)
        self.assertIn("回到 ES", joined, "R3: the description must name EmulationStation: %r" % joined)
        self.assertIn("停止", joined, "the description still explains the stop option")
        for line in desc:
            self.assertLessEqual(len(line), 30, "UX-M/R3: sleep_end desc must fit one retro line <=30 chars: %r" % line)


if __name__ == "__main__":
    unittest.main()
