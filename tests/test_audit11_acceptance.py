# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent AUDIT-11 acceptance tests for Y2 and Y3.

Y2: radio info-card geometry in modern and every retro theme, with and without
the sleep-timer row: every rendered row fits inside the card (retro row top +
font size), the 4th mute-chord row has a real gap to the border, the card
bottom stays <= 694 and leaves >= 10 px above the hints panel.

Y3: with 只听模式 on and two radio stations played, START = 上一台 immediately
(no double-tap timer): while the warning is pending, after a dark-screen wake
during the 5 s peek, and START as the dark wake key (the first press only
wakes).  radioDark pending/dark behaviour, normal radio double-tap and TV are
unchanged.

Run:  python tests/test_audit11_acceptance.py -v
"""
from __future__ import annotations

import re
import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, ass_lines, m3u, plain  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER  # noqa: E402

RADIO_TWO = m3u([
    ("电台甲", "电台分组", "http://example.test/r/one.mp3"),
    ("电台乙", "电台分组", "http://example.test/r/two.mp3"),
])
TV_TWO = m3u([
    ("Alpha", "测试", "http://example.test/tv-a/1.m3u8"),
    ("Beta", "测试", "http://example.test/tv-b/1.m3u8"),
])
RADIO_SOURCE = "radio-two.m3u"
THEMES = ("modern", "dos386", "mono", "amber")
RETRO = ("dos386", "mono", "amber")
SLEEP_TEXT = "睡眠 15 分钟"


def boot_radio(case, theme="modern", settings=None, **kw):
    st = dict(FAST, theme=theme)
    st.update(settings or {})
    if theme != "modern":
        kw.setdefault("preload_script", BITMAP_RECORDER)
    return case.boot(RADIO_TWO, settings=st, source_name=RADIO_SOURCE, **kw)


def play(h, advance=0.2):
    h.press("A")
    h.finish_load()
    h.advance(advance)


def state(h):
    return lua_to_py(h.eval(r"""(function()
      local s = require('testapi').get().state
      return { playing = s.playing and true or false,
               radioDark = s.radioDark and true or false,
               listenPending = s.listenPending and true or false,
               listenDark = s.listenDark and true or false,
               listenPeek = s.listenPeek and true or false }
    end)()"""))


def play_key(h):
    return str(h.eval("require('testapi').get().state.playRow.key"))


# ===================================================================== Y2 =====
def _text_span(line):
    """Vertical text bounds for one ASS line (retro \an7 top-left; modern \an4 centred)."""
    pos = line.get("pos")
    if not pos:
        return None
    sizes = [int(x) for x in re.findall(r"\\fs(\d+)", line["raw"])]
    size = max(sizes) if sizes else 26
    an = re.search(r"\\an(\d)", line["raw"])
    anchor = int(an.group(1)) if an else 7
    if anchor == 7:  # top-left anchored, as used by retro rows
        return pos[1], pos[1] + size
    if anchor in (4, 5, 6):  # middle-left/centre/right: vertically centred on y
        return pos[1] - size / 2.0, pos[1] + size / 2.0
    if anchor in (1, 2, 3):  # bottom anchored
        return pos[1] - size, pos[1]
    return pos[1], pos[1] + size


class TestAudit11Y2InfoCardBounds(AuditTestCase):
    def _assert_card(self, h, theme, sleep):
        shapes = [s for s in ass_items(h.screen)
                  if s["shape"] and s["x0"] == 24 and s["w"] >= 350 and s["h"] >= 100]
        self.assertTrue(shapes, "%s/sleep=%s: radio info-card outer box not found" % (theme, sleep))
        card = max(shapes, key=lambda s: s["h"])
        self.assertEqual(card["x0"], 24)
        self.assertEqual(card["w"], 402)
        bottom = card["y1"]
        self.assertLessEqual(bottom, 694,
                             "%s/sleep=%s: radio card bottom %s must stay <= 694" % (theme, sleep, bottom))
        self.assertGreaterEqual(704 - bottom, 10,
                                "%s/sleep=%s: radio card must leave >=10 px above hints 704 (bottom %s)" % (theme, sleep, bottom))

        hint_shapes = [s for s in ass_items(h.screen)
                       if s["shape"] and s["w"] >= 900 and s["y0"] > 600]
        self.assertTrue(hint_shapes, "%s/sleep=%s: hint panel shape missing" % (theme, sleep))
        hint_top = min(s["y0"] for s in hint_shapes)
        self.assertGreaterEqual(hint_top - bottom, 10,
                                "%s/sleep=%s: gap from card to actual hint panel (top %s, bottom %s) must be >=10" % (theme, sleep, hint_top, bottom))

        row_labels = ("音频", "网速", "缓冲", "L2+R2 同按 静音")
        spans = {}
        for label in row_labels:
            matches = [l for l in ass_lines(h.screen)
                       if l.get("pos") and l["pos"][0] == 42 and l["text"] == label]
            self.assertEqual(len(matches), 1,
                             "%s/sleep=%s: row %r must be rendered exactly once: %r" % (theme, sleep, label, matches))
            sp = _text_span(matches[0])
            self.assertIsNotNone(sp, "%s/sleep=%s: row %r has no position" % (theme, sleep, label))
            spans[label] = sp
            self.assertGreaterEqual(sp[0], card["y0"],
                                    "%s/sleep=%s: row %r starts above the card" % (theme, sleep, label))
            self.assertLessEqual(sp[1], bottom + 0.01,
                                 "%s/sleep=%s: row %r bottom %.1f must be inside card bottom %s"
                                 % (theme, sleep, label, sp[1], bottom))

        # The 4th (mute-chord) row must not sit on the border: show a real gap.
        row4 = spans["L2+R2 同按 静音"]
        row4_gap = bottom - row4[1]
        self.assertGreaterEqual(row4_gap, 4.0,
                                "%s/sleep=%s: 4th row must have a gap to the border (gap %.1f, bottom %s, row4 %r)"
                                % (theme, sleep, row4_gap, bottom, row4))

        # Rows must not overlap vertically; the sleep row, when enabled, goes
        # below the mute chord inside the same card.
        ordered = list(spans.items())
        if sleep:
            sleep_lines = [l for l in ass_lines(h.screen)
                           if l.get("pos") and l["pos"][0] == 42 and l["text"] == SLEEP_TEXT]
            self.assertEqual(len(sleep_lines), 1,
                             "%s: sleep row %r missing with sleep_timer=15: %r" % (theme, SLEEP_TEXT, [l["text"] for l in ass_lines(h.screen)]))
            sleep_span = _text_span(sleep_lines[0])
            self.assertLessEqual(sleep_span[1], bottom + 0.01,
                                 "%s: sleep row bottom %.1f must fit in card bottom %s" % (theme, sleep_span[1], bottom))
            self.assertGreaterEqual(sleep_span[0], row4[1],
                                    "%s: sleep row must sit below the 4th row" % theme)
            ordered.append(("sleep", sleep_span))
        else:
            self.assertNotIn(SLEEP_TEXT, plain(h.screen),
                             "%s: no sleep row without sleep_timer" % theme)

        ordered.sort(key=lambda kv: kv[1][0])
        for (an, a), (bn, b) in zip(ordered, ordered[1:]):
            self.assertLessEqual(a[1], b[0] + 0.01,
                                 "%s/sleep=%s: rows %r and %r overlap (%r vs %r)"
                                 % (theme, sleep, an, bn, a, b))

    def test_radio_info_card_bounds_all_themes_with_and_without_sleep(self):
        for theme in THEMES:
            for sleep in (False, True):
                with self.subTest(theme=theme, sleep=sleep):
                    settings = {"sleep_timer": "15"} if sleep else {}
                    h = boot_radio(self, theme, settings=settings)
                    try:
                        play(h)
                        h.press("SELECT")  # hints + info card
                        self.assertIn("电台信息", plain(h.screen))
                        self.assertIn("L2+R2 同按 静音", plain(h.screen))
                        self.assertEqual(bool(test_api(h).state.stats), True)
                        self._assert_card(h, theme, sleep)
                    finally:
                        h.cleanup()


# ============================================================ power harness =====
class PowerAudit11Case(AuditTestCase):
    def _backlight(self, value="204\n", max_value="255\n"):
        d = HERE / ".tmp" / ("audit11-acc-" + uuid.uuid4().hex[:10])
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        bl = d / "brightness"
        bl.write_text(value, encoding="utf-8")
        mx = d / "max_brightness"
        mx.write_text(max_value, encoding="utf-8")
        return bl, {"TERN_BACKLIGHT_PATH": bl.as_posix(),
                    "TERN_BACKLIGHT_MAX_PATH": mx.as_posix()}

    @staticmethod
    def bright(bl):
        return bl.read_text(encoding="utf-8").strip()

    @staticmethod
    def saved(h):
        p = h.home / ".backlight_saved"
        return p.read_text(encoding="utf-8").strip() if p.exists() else None

    def _radio(self, listen_only=False, settings=None):
        bl, env = self._backlight()
        st = dict(settings or {})
        if listen_only:
            st["listen_only"] = "1"
        h = boot_radio(self, "modern", settings=st, env=env)
        play(h)
        return h, bl

    def _tv(self, listen_only=False):
        bl, env = self._backlight()
        st = dict(FAST)
        if listen_only:
            st["listen_only"] = "1"
        h = self.boot(TV_TWO, settings=st, env=env)
        play(h)
        return h, bl

    @staticmethod
    def _zap_second(h):
        before = h.last_load
        h.press("DOWN")
        h.advance(0.5)
        h.finish_load()
        h.advance(0.2)
        assert h.last_load != before
        return h.last_load


class TestAudit11Y3ListenOnlyStart(PowerAudit11Case):
    def test_listen_only_radio_pending_start_goes_previous_immediately(self):
        h, bl = self._radio(listen_only=True)
        try:
            first_url = h.last_load
            second_url = self._zap_second(h)
            self.assertNotEqual(first_url, second_url)
            self.assertTrue(state(h)["listenPending"], "the 3 s listen-only warning must still be pending")
            self.assertFalse(state(h)["listenDark"])
            self.assertEqual(self.bright(bl), "204")
            # START during the pending warning must switch immediately (no 0.35 s
            # double-tap window, no wait for it to expire).
            h.press("START")
            self.assertEqual(h.last_load, first_url,
                             "radio + 只听模式 START while pending must go to previous immediately")
            self.assertNotEqual(play_key(h), "电台乙")
            self.assertTrue(state(h)["listenPending"], "starting playback pending must remain pending")
            self.assertFalse(state(h)["radioDark"])
            self.assertEqual(self.bright(bl), "204")
            h.finish_load()
            h.advance(0.2)
            self.assertEqual(h.last_load, first_url)
            self.assertEqual(play_key(h), "电台甲")
            self.assertEqual(self.bright(bl), "204")
            h.cleanup()
        finally:
            h.cleanup()

    def test_listen_only_radio_dark_any_key_wake_then_start_goes_previous(self):
        h, bl = self._radio(listen_only=True)
        try:
            first_url = h.last_load
            first_key = play_key(h)
            second_url = self._zap_second(h)
            second_key = play_key(h)
            self.assertNotEqual(first_key, second_key)
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "0", "listen-only warning must blank the screen after 3 s")
            self.assertTrue(state(h)["listenDark"])
            self.assertFalse(state(h)["listenPeek"])
            # Any key wakes the dim peek and is consumed (R2 does not change volume).
            vol = h.get_prop("volume")
            h.press("R2")
            self.assertEqual(self.bright(bl), "61")
            self.assertEqual(h.get_prop("volume"), vol, "the wake key is consumed")
            self.assertTrue(state(h)["listenPeek"])
            self.assertFalse(state(h)["listenDark"])
            self.assertEqual(h.last_load, second_url, "wake must not switch stations")
            # During the peek START is immediately previous: no 0.35 s wait.
            h.press("START")
            self.assertEqual(h.last_load, first_url,
                             "peek START must switch to previous immediately")
            self.assertEqual(play_key(h), first_key)
            self.assertFalse(state(h)["radioDark"])
            self.assertTrue(state(h)["listenPeek"], "listen-only peek continues across the switch")
            self.assertEqual(self.bright(bl), "61")
            h.finish_load()
            h.advance(0.2)
            self.assertEqual(h.last_load, first_url)
            self.assertTrue(state(h)["listenPeek"])
            h.cleanup()
        finally:
            h.cleanup()

    def test_listen_only_radio_dark_start_only_wakes_then_peek_start_switches(self):
        h, bl = self._radio(listen_only=True)
        try:
            first_url = h.last_load
            second_url = self._zap_second(h)
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(state(h)["listenDark"])
            # First key while dark is only the wake, even when it is START.
            h.press("START")
            self.assertEqual(self.bright(bl), "61")
            self.assertEqual(h.last_load, second_url,
                             "START while dark only wakes; it must not switch yet")
            self.assertTrue(state(h)["listenPeek"])
            self.assertFalse(state(h)["listenDark"])
            self.assertFalse(state(h)["radioDark"])
            # The next START during the peek switches to the previous station.
            h.press("START")
            self.assertEqual(h.last_load, first_url)
            self.assertEqual(play_key(h), "电台甲")
            self.assertTrue(state(h)["listenPeek"])
            self.assertFalse(state(h)["radioDark"])
            h.finish_load()
            h.advance(0.2)
            h.cleanup()
        finally:
            h.cleanup()

    def test_tv_listen_only_dark_wake_start_previous_and_tv_normal_immediate(self):
        # TV with 只听模式 on: same dark→wake→START previous path (unchanged).
        h, bl = self._tv(listen_only=True)
        try:
            first_url = h.last_load
            second_url = self._zap_second(h)
            self.assertNotEqual(first_url, second_url)
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(state(h)["listenDark"])
            h.press("R2")
            self.assertEqual(self.bright(bl), "61")
            self.assertTrue(state(h)["listenPeek"])
            h.press("START")
            self.assertEqual(h.last_load, first_url,
                             "TV listen-only START must still go to previous immediately")
            h.finish_load()
            h.advance(0.2)
            self.assertEqual(h.last_load, first_url)
            h.cleanup()
        finally:
            h.cleanup()

        # TV normal playback: START is immediate previous, no double-tap wait.
        h = self.boot(TV_TWO, settings=dict(FAST))
        try:
            play(h)
            first_url = h.last_load
            self._zap_second(h)
            h.press("START")
            self.assertEqual(h.last_load, first_url,
                             "TV START must stay immediate previous (no 0.35 s delay)")
            self.assertFalse(state(h)["radioDark"])
            self.assertFalse(state(h)["listenPending"])
            h.cleanup()
        finally:
            h.cleanup()

    def test_normal_radio_double_tap_preserved_and_radiodark_states_unchanged(self):
        h, bl = self._radio(listen_only=False)
        try:
            first_url = h.last_load
            second_url = self._zap_second(h)
            self.assertNotEqual(first_url, second_url)
            # Normal radio single tap: delayed 0.35 s, then previous.
            h.press("START")
            h.advance(0.2)
            self.assertEqual(h.last_load, second_url, "single tap must wait out the double-tap window")
            self.assertFalse(state(h)["radioDark"])
            self.assertEqual(self.bright(bl), "204")
            h.advance(0.2)
            h.finish_load()
            h.advance(0.2)
            self.assertEqual(h.last_load, first_url)
            self.assertFalse(state(h)["radioDark"])
            self.assertEqual(self.bright(bl), "204")
            # Normal radio double tap: screen-off warning, no previous switch.
            h.press("START", 2)
            self.assertTrue(state(h)["radioDark"], "normal radio double tap must keep 熄屏")
            self.assertTrue(state(h)["listenPending"])
            self.assertEqual(h.last_load, first_url, "double tap must not switch previous")
            self.assertIn("熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止", plain(h.screen))
            # Pending is consumed: a single START must not switch previous.
            h.press("START")
            self.assertEqual(h.last_load, first_url)
            self.assertTrue(state(h)["listenPending"])
            self.assertEqual(self.bright(bl), "204")
            # After 3 s: dark. START only wakes; next START re-darks; no previous.
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(state(h)["listenDark"])
            h.press("START")
            self.assertEqual(self.bright(bl), "61")
            self.assertTrue(state(h)["listenPeek"])
            self.assertEqual(h.last_load, first_url)
            h.press("START")
            self.assertEqual(self.bright(bl), "0", "peek START re-darks in radioDark mode")
            self.assertTrue(state(h)["radioDark"])
            self.assertEqual(h.last_load, first_url)
            h.cleanup()
        finally:
            h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
