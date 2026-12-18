# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 small regressions (task-1): S1, UX-T, UX-U, UX-V.

S1   - analog sticks (raw i/k/j/m) are dropped while playing BEFORE
       Power.ambient_key: they cannot wake the dark listen-only screen, extend
       the sleep warning, zap, or touch an overlay.  Outside playback they
       still map to the D-pad.
UX-T - actionable update-failure copy: first run / no source yet ->
       下载失败。请检查网络后重试，或选 输入链接。; all sources failed ->
       N 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。 (N from the
       updater summary total); some failed -> 已更新 X 个节目源，N 个节目源更新失败，可能没有联网。;
       a non-first-run no-summary failure -> 更新失败。请检查网络后重试。原节目源仍可使用。
UX-U - the listen-only 5 s wake peek is 30% of the saved brightness, floored
       and at least 1 (204 -> 61).  .backlight_saved stays intact during the
       peek; the peek end writes 0 again; a full restore (stop / shutdown /
       leaving listen-only) writes the full saved value and consumes the
       marker; crash recovery still restores 204.
UX-V - the splash footer sits directly below the checklist card (no empty band
       where the progress bar was) and the compact card footer follows the
       source line; the layout is the same in amber, green and dos386.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, m3u, plain  # noqa: E402
from test_audit3 import SPLASH_RECORDER  # noqa: E402
from test_audit3_power import PowerTestCase, SLEEP_WARN  # noqa: E402
from test_audit3_search_auto import focused_list_label  # noqa: E402
from test_audit4_night import EXTEND15, NightCase  # noqa: E402


# ============================================================= S1 sticks ===
class TestS1SticksNeverWakeOrExtend(NightCase):
    """A drifting stick must never wake a dark screen or extend the timer."""

    STICKS = ("i", "k", "j", "m")

    def test_sticks_during_sleep_warning_do_nothing_but_a_normal_key_still_extends(self):
        h, bl = self.boot_dark(sleep_timer="15")
        loads = list(h.loads())
        self.advance_to_warning(h)  # t=840.2, the last-minute fade has started
        self.assertIn(SLEEP_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "0")
        vol = h.get_prop("volume")
        self.assertLess(vol, 80)
        for key in self.STICKS:
            h.press(key)
            self.assertEqual(self.bright(bl), "0", "stick %s woke the dark screen" % key)
            self.assertEqual(self.saved(h), "204", "stick %s touched .backlight_saved" % key)
            self.assertEqual(h.get_prop("volume"), vol, "stick %s acted on playback" % key)
            self.assertEqual(h.loads(), loads, "stick %s zapped" % key)
            self.assertEqual(h.stop_count, 0)
        self.assertFalse(h.log_has("sleep timer extended"), h.logs[-1200:])
        self.assertFalse(h.log_has("screen woken for 5 s"), h.logs[-1200:])
        self.assertNotIn(EXTEND15, plain(h.screen))
        self.assertNotIn("睡眠已延长", plain(h.screen))
        h.advance(10)  # t=850.2: still inside the warning (no extension happened)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(h.stop_count, 0)
        self.assertEqual(h.get_prop("volume"), 64, "the fade kept stepping while the sticks were ignored")
        # A normal key still extends the warning and wakes the dim 5 s peek.
        h.press("DOWN")
        self.assertEqual(self.bright(bl), "61", "DOWN extends and wakes at 30% brightness")
        self.assertEqual(self.saved(h), "204")
        self.assertIn("sleep timer extended by key: DOWN -> 15 min", h.logs)
        self.assertIn(EXTEND15, plain(h.screen))
        self.assertEqual(h.loads(), loads, "the extending key must not also zap")
        self.assertEqual(h.get_prop("volume"), 80, "extending restores the faded volume")
        h.advance(60)  # t=910.2: the original 900 s deadline is stale now
        self.assertEqual(h.stop_count, 0, "the normal key extended the timer by 15 min")
        self.assertEqual(self.bright(bl), "0", "the 5 s peek ended")
        self.assertEqual(self.saved(h), "204")
        h.advance(841)  # t=1751.2: the extended deadline (850.2 + 900 = 1750.2) fires
        self.assertEqual(h.stop_count, 1, "the normal-key extension armed a fresh 15 min deadline")
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")

    def test_sticks_in_listen_dark_have_no_effect_while_a_normal_key_still_wakes(self):
        for key in self.STICKS:
            with self.subTest(key=key):
                h, bl = self.boot_dark()
                loads = list(h.loads())
                h.press(key)
                self.assertEqual(self.bright(bl), "0", "stick %s must not wake listenDark" % key)
                self.assertEqual(self.saved(h), "204")
                self.assertNotIn("listen-only: screen woken for 5 s", h.logs)
                self.assertEqual(h.get_prop("volume"), 80)
                self.assertEqual(h.loads(), loads)
                self.assertEqual(h.stop_count, 0)
                h.advance(1.0)  # nothing delayed either
                self.assertEqual(self.bright(bl), "0")
                self.assertEqual(h.loads(), loads)
                # A normal key still wakes the dim 5 s peek and is consumed.
                h.press("DOWN")
                self.assertEqual(self.bright(bl), "61")
                self.assertEqual(self.saved(h), "204")
                self.assertEqual(h.loads(), loads, "the waking key is consumed, not a zap")
                self.assertIn("Alpha", plain(h.screen))
                self.assertIn("listen-only: screen woken for 5 s", h.logs)
                h.advance(5.5)  # the peek ends -> dark again
                self.assertEqual(self.bright(bl), "0")
                self.assertEqual(self.saved(h), "204")

    def test_sticks_still_map_to_the_dpad_outside_playback(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self.assertEqual(focused_list_label(h), "Alpha")
        h.press("k")  # analog down -> DOWN
        self.assertEqual(focused_list_label(h), "Beta", "k must still move down outside playback")
        h.press("i")  # analog up -> UP
        self.assertEqual(focused_list_label(h), "Alpha", "i must still move up outside playback")
        h.press("m")  # analog right -> RIGHT (next tab: 收藏)
        self.assertIn("还没有收藏", plain(h.screen), "m must still switch tabs outside playback")
        h.press("j")  # analog left -> LEFT (previous tab)
        self.assertEqual(focused_list_label(h), "Alpha", "j must still switch back outside playback")

    def test_stick_still_wakes_the_sleep_dark_list_outside_playback(self):
        h, bl = self.boot_dark(sleep_timer="15")
        self.advance_to_warning(h)
        h.advance(60.2)  # t=900.4: the timer fires; the listen-only list stays dark
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")
        # Not playing: a stick is just any other key here and wakes the dark list
        # (the sleepDark path), consumed without moving the selection.
        h.press("k")
        self.assertEqual(self.bright(bl), "204", "outside playback a stick still wakes the sleep-dark list")
        self.assertIsNone(self.saved(h))
        self.assertIn("screen woken by key", h.logs)
        self.assertIn("全部分组", plain(h.screen))


# ============================================================= UX-T copy ===
class TestUXTUpdateFailureCopy(AuditTestCase):
    OLD = "更新失败：无法获取新列表。原节目源仍可使用"
    FIRST_RUN = "下载失败。请检查网络后重试，或选 输入链接。"
    ALL_FAILED_8 = "8 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。"

    def _open_sources(self, h):
        h.press("START"); h.press("DOWN"); h.press("A")  # START -> 节目源
        self.assertIn("节目源", plain(h.screen))

    def test_first_run_failure_without_summary_offers_retry_or_link(self):
        h = self.boot(None)  # no playlist at all: nothing to keep
        h.press("A")  # 下载推荐源
        self.assertEqual(len(h.async_calls), 1)
        self.assertTrue(h.complete_subprocess(status=1, stdout=""))
        text = plain(h.screen)
        self.assertIn(self.FIRST_RUN, text)
        self.assertNotIn(self.OLD, text)
        self.assertNotIn("无法获取新列表", text)
        self.assertNotIn("原节目源仍可使用", text, "first run has no old source to keep")
        self.assertIn("下载推荐源", text)
        self.assertIn("输入链接", text)

    def test_first_run_all_sources_failed_uses_the_download_failed_copy(self):
        h = self.boot(None)
        h.press("A")
        self.assertTrue(h.complete_subprocess(status=8, stdout="FAIL a\nSUMMARY ok=0 fail=8 total=8\n"))
        text = plain(h.screen)
        self.assertIn(self.FIRST_RUN, text, "a failed first download must not talk about keeping an old source")
        self.assertNotIn(self.OLD, text)
        self.assertNotIn("原节目源仍可使用", text)

    def test_all_sources_failed_names_the_real_total_from_the_summary(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self._open_sources(h)
        h.press("Y")
        self.assertEqual(len(h.async_calls), 1)
        # 9 = 8 built-ins + 1 link source: the count must be the dynamic total.
        self.assertTrue(h.complete_subprocess(status=9, stdout="FAIL a\nSUMMARY ok=0 fail=9 total=9\n"))
        text = plain(h.screen)
        self.assertIn("9 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。", text)
        self.assertNotIn(self.OLD, text)
        self.assertNotIn("无法获取新列表", text)

    def test_all_sources_failed_without_total_falls_back_to_the_attempted_count(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self._open_sources(h)
        h.press("Y")
        self.assertTrue(h.complete_subprocess(status=8, stdout="SUMMARY ok=0 fail=8\n"))
        self.assertIn(self.ALL_FAILED_8, plain(h.screen))

    def test_partial_failure_says_how_many_sources_failed(self):
        other = m3u([("Other-1", "其他", "http://example.test/other/1.m3u8")])
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, tv_files={"other.m3u": other})
        self._open_sources(h)
        h.press("Y")
        self.assertTrue(h.complete_subprocess(
            status=3, stdout="OK other.m3u\nFAIL a.m3u\nFAIL b.m3u\nFAIL c.m3u\nSUMMARY ok=1 fail=3 total=4\n"))
        text = plain(h.screen)
        self.assertIn("已更新 1 个节目源，3 个节目源更新失败，可能没有联网。", text)
        self.assertNotIn("未更新（保留原内容）", text)
        self.assertNotIn("无法获取新列表", text)
        self.assertNotIn(self.OLD, text)

    def test_non_first_run_failure_without_summary_says_retry_and_keeps_source(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self._open_sources(h)
        h.press("Y")
        self.assertTrue(h.complete_subprocess(status=1, stdout=""))
        text = plain(h.screen)
        self.assertIn("更新失败。请检查网络后重试。原节目源仍可使用。", text)
        self.assertNotIn(self.OLD, text)
        self.assertNotIn("无法获取新列表", text)


# ============================================================= UX-U peek ====
class TestUXUDimListenOnlyPeek(PowerTestCase):
    def _boot_dark_listen(self, original="204"):
        bl, env = self.backlight(original + "\n")
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, "listen_only": "1"}, env=env)
        h.press("A"); h.finish_load(); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0", "listen-only must blank after the 3 s warning")
        self.assertEqual(self.saved(h), original)
        return h, bl, env

    def test_peek_brightness_is_30_percent_floored_and_the_marker_survives(self):
        # 204 * 30% = 61.2 -> floor 61.  The exact floor is the documented rule.
        h, bl, env = self._boot_dark_listen()
        h.press("R2")  # first key in the dark: wakes the 5 s peek only
        self.assertEqual(self.bright(bl), "61", "the peek must be 30% of the saved 204")
        self.assertEqual(self.saved(h), "204", "the full original stays saved during the peek")
        self.assertIn("listen-only: screen woken for 5 s", h.logs)
        self.assertIn("listen-only: peek backlight 61 (30% of 204)", h.logs)
        self.assertEqual(h.get_prop("volume"), 80, "the waking key is consumed")
        h.advance(4.8)  # still inside the 5 s peek
        self.assertEqual(self.bright(bl), "61")
        self.assertEqual(self.saved(h), "204")
        h.advance(0.3)  # peek ends -> 0 again, marker still there
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204", "ending the peek must not delete the marker")
        self.assertIn("peek ended", h.logs)
        h.advance(10)
        self.assertEqual(self.bright(bl), "0")
        self.assertEqual(self.saved(h), "204")

    def test_peek_floors_and_never_goes_below_one(self):
        for original, expected in (("204", "61"), ("10", "3"), ("2", "1")):
            with self.subTest(original=original):
                h, bl, env = self._boot_dark_listen(original)
                h.press("R2")
                self.assertEqual(self.bright(bl), expected)
                self.assertEqual(self.saved(h), original)

    def test_stop_during_peek_restores_full_brightness_and_consumes_the_marker(self):
        h, bl, env = self._boot_dark_listen()
        h.press("DOWN")  # wake the dim peek; consumed, no zap
        self.assertEqual(self.bright(bl), "61")
        self.assertEqual(self.saved(h), "204")
        h.press("B")  # stop during the peek
        h.advance(0.2)
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "204", "B stop during the peek restores the full 204")
        self.assertIsNone(self.saved(h), "the full restore consumes the saved marker")
        self.assertIn("listen-only: backlight restored 204 (full, from peek)", h.logs)
        h.advance(10)  # no stale peek timer may blank the restored screen
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))

    def test_shutdown_during_peek_restores_full_brightness(self):
        h, bl, env = self._boot_dark_listen()
        h.press("DOWN")
        self.assertEqual(self.bright(bl), "61")
        h.emit("shutdown", {})
        self.assertEqual(self.bright(bl), "204", "shutdown during a peek restores the full saved value")
        self.assertIsNone(self.saved(h))

    def test_crash_during_peek_still_recovers_the_full_saved_brightness(self):
        h, bl, env = self._boot_dark_listen()
        h.press("R2")
        self.assertEqual(self.bright(bl), "61")
        self.assertEqual(self.saved(h), "204")
        # Simulate an mpv crash during the dim peek: the marker stays on disk.
        self.assertTrue((h.home / ".backlight_saved").exists())
        h2 = h.restart(env=env)
        self.addCleanup(h2.cleanup)
        self.assertEqual(self.bright(bl), "204", "crash recovery writes the saved full 204, not the dim peek")
        self.assertFalse((h2.home / ".backlight_saved").exists(), "the recovery consumed the marker")
        self.assertIn("recovered saved backlight 204", h2.logs)

    def test_normal_stop_without_listen_only_is_unaffected(self):
        bl, env = self.backlight("204\n")
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, env=env)
        h.press("A"); h.finish_load(); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        h.press("B"); h.advance(0.2)
        self.assertEqual(h.stop_count, 1)
        self.assertEqual(self.bright(bl), "204")
        self.assertIsNone(self.saved(h))
        self.assertFalse(h.log_has("listen-only:"), h.logs[-1000:])


# ============================================================= UX-V layout ===
class TestUXVCompactSplashLayout(AuditTestCase):
    def test_compact_footer_follows_the_source_line_in_every_splash_theme(self):
        for theme in ("amber", "green", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST,
                              settings={"theme": theme, "timeout": 10, "splash_seconds": "1", "splash_detail": "0"},
                              env={"TERN_SPLASH_MS": None}, preload_script=SPLASH_RECORDER)
                texts = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
                foot = [int(t["y"]) for t in texts if str(t["s"]).startswith("按任意键立即进入")]
                src = [int(t["y"]) for t in texts if str(t["s"]).startswith("源: main")]
                self.assertTrue(foot and src, "compact splash text missing: %r" % [t["s"] for t in texts])
                gap = foot[-1] - (src[-1] + 16)  # 16 px glyph height
                self.assertGreaterEqual(gap, 0, "the compact footer overlaps the source line")
                self.assertLessEqual(gap, 24, "UX-V: empty band under the compact card: %d px" % gap)
                self.assertLess(foot[-1], 352, "UX-V: footer must not float at the old bottom y=352")


if __name__ == "__main__":
    unittest.main()
