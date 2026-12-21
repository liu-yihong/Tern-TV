# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent AUDIT-9 acceptance tests: W1 real radio titles, W3 20 px hints,
and W4 START screen-off on the radio screen.

Black-box harness tests derived from reports/AUDIT-9.md (not from the
implementation or the ui-auditor regression tests).  They drive the real
src/*.lua through the offline mpv harness.

Run:  python tests/test_audit9_acceptance.py -v
"""
from __future__ import annotations

import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, ass_lines, m3u, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER  # noqa: E402

ROOT = HERE.parent
ACCEPTANCE = (ROOT / "radio-acceptance.m3u").read_text(encoding="utf-8")
RADIO_SOURCE = "radio-acceptance.m3u"
ACCEPT_STATION = "REPLAY NEWS 中文 · MP3"
WAITING = "等待曲目信息…"
LIVE = "电台直播"
LISTEN_WARN = "只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"
RADIO_WARN = "熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"
RADIO_CHIP = "START 上一台 · 双击熄屏"
RETRO = ("dos386", "amber", "green", "mono")

# All 14 real titles from AUDIT-9.md W1 (lines 67-82).
REAL_TITLES = (
    "周杰伦 - 晴天",
    "Daft Punk - Harder, Better, Faster, Stronger",
    "Prince - 1999",
    "Queen - Bohemian Rhapsody (Live)",
    "Simon & Garfunkel - The Boxer",
    "Earth, Wind & Fire - September",
    "R&B Mix - Usher",
    "Pixies - Where Is My Mind?",
    "U2 - #1 Hits",
    "Chopin - Nocturne Op.9 No.2",
    "Mozart - Piano Sonata K.331",
    "Bach - Cello Suite No.1",
    "Rondo Veneziano - Vol.3",
    "Artist feat. Someone - Song ft.X",
)

# Junk which must stay hidden as metadata (AUDIT-9 W1 lines 103-107).
JUNK_METADATA = (
    "play.mp3",
    "index.m3u8",
    ";listen.mp3",
    "stream.opus?sid=1",
    "http://x/y",
    "Unknown",
    ACCEPT_STATION,
)

MULTI_RADIO = m3u([
    ("电台一", "电台分组", ["http://example.test/r1.mp3", "http://example.test/r2.mp3"]),
    ("电台二", "电台分组", "http://example.test/r3.mp3"),
])
TV_TWO = m3u([
    ("Alpha", "测试", "http://example.test/tv-a/1.m3u8"),
    ("Beta", "测试", "http://example.test/tv-b/1.m3u8"),
])


def boot_radio(case, theme="modern", **kw):
    settings = dict(FAST, theme=theme)
    settings.update(kw.pop("settings", {}))
    if theme != "modern":
        kw.setdefault("preload_script", BITMAP_RECORDER)
    return case.boot(ACCEPTANCE, settings=settings, source_name=RADIO_SOURCE, **kw)


def boot_multi_radio(case, theme="modern", **kw):
    settings = dict(FAST, theme=theme)
    settings.update(kw.pop("settings", {}))
    if theme != "modern":
        kw.setdefault("preload_script", BITMAP_RECORDER)
    return case.boot(MULTI_RADIO, settings=settings, source_name="radio-multi.m3u", **kw)


def play(h, advance=0.2):
    h.press("A")
    h.finish_load()
    h.advance(advance)


def now_playing_line(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if "正在播放" not in lines:
        return None
    i = lines.index("正在播放")
    return lines[i + 1] if i + 1 < len(lines) else None


def footer_pairs(h):
    """(key, value) pairs of the modern bottom hint row (y >= 700)."""
    items = [l["text"] for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
    return [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]


def compact(text):
    return "".join(text.split())


def retro_hint_line(h):
    lines = [l for l in ass_lines(h.screen)
             if "换台" in l["text"] and l.get("pos") and l["pos"][1] >= 700]
    return lines[-1] if lines else None


def _raw_meta(h, key, raw):
    h.execute("__H.set_property('metadata', { [%s] = string.char(%s) })"
              % (json.dumps(key), ",".join(str(b) for b in raw)))


class Audit9Case(AuditTestCase):
    def _assert_waiting(self, h, where=""):
        text = plain(h.screen)
        self.assertIn(WAITING, text, "waiting title missing %s" % where)
        self.assertIn(LIVE, text, "电台直播 missing %s" % where)
        self.assertEqual(now_playing_line(text), WAITING,
                         "now-playing line must stay on waiting %s: %r" % (where, now_playing_line(text)))
        self.assertNotIn("\ufffd", text)

    def _assert_shown(self, h, title, where=""):
        text = plain(h.screen)
        now = now_playing_line(text)
        if title not in text:
            # The large now-playing line is fitted to the screen; a long retro
            # title may be visibly truncated with a trailing ellipsis.
            shown = (now or "").rstrip("…").rstrip()
            self.assertTrue(now and now.endswith("…") and title.startswith(shown) and shown == title[:len(shown)],
                            "real title hidden %s: %r (now %r)" % (where, title, now))
        self.assertNotEqual(now, WAITING,
                            "real title must replace the waiting line %s: %r" % (where, now))
        self.assertNotIn(WAITING, text)
        self.assertNotIn(LIVE, text)


# ================================================================== W1 titles ==
class TestAudit9W1RealTitles(Audit9Case):
    def test_all_14_real_titles_show_in_modern_and_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                try:
                    play(h)
                    for title in REAL_TITLES:
                        with self.subTest(theme=theme, title=title):
                            h.set_prop("metadata", h._to_lua({"icy-title": title}))
                            h.advance(1.05)
                            self._assert_shown(h, title, "icy-title/%s" % theme)
                finally:
                    h.cleanup()

    def test_real_titles_through_title_and_StreamTitle_keys(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            # Every title as the generic title key.
            for title in REAL_TITLES:
                with self.subTest(key="title", title=title):
                    h.set_prop("metadata", h._to_lua({"title": title}))
                    h.advance(1.05)
                    self._assert_shown(h, title, "title key")
            # Special punctuation titles via the StreamTitle='...'; wrapper.
            for title in REAL_TITLES[4:]:
                with self.subTest(key="StreamTitle", title=title):
                    h.set_prop("metadata", h._to_lua({"StreamTitle": "StreamTitle='" + title + "';"}))
                    h.advance(1.05)
                    self._assert_shown(h, title, "StreamTitle key")
        finally:
            h.cleanup()

    def test_junk_metadata_is_still_hidden_for_every_key(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                try:
                    play(h)
                    for key in ("icy-title", "StreamTitle", "title"):
                        for junk in JUNK_METADATA:
                            with self.subTest(theme=theme, key=key, junk=junk):
                                h.set_prop("metadata", h._to_lua({key: junk}))
                                h.advance(1.05)
                                self._assert_waiting(h, "%s/%s" % (key, junk))
                                text = plain(h.screen)
                                if junk == ACCEPT_STATION:
                                    self.assertEqual(text.count(ACCEPT_STATION), 1,
                                                     "station name may appear only as the station title")
                                else:
                                    self.assertNotIn(junk, text)
                    # Invalid UTF-8 metadata must fall back to waiting too.
                    h.set_prop("metadata", h._to_lua({}))
                    _raw_meta(h, "icy-title", b"\xc4\xe3\xba\xc3")
                    h.advance(1.05)
                    self._assert_waiting(h, "invalid-utf8")
                finally:
                    h.cleanup()

    def test_media_title_strict_fallback(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            h.set_prop("metadata", h._to_lua({}))
            for junk in ("aac-320", "opus", "play.mp3", "index.m3u8", "stream.opus?sid=1"):
                with self.subTest(junk=junk):
                    h.set_prop("media-title", junk)
                    h.advance(1.05)
                    self._assert_waiting(h, "media-title %s" % junk)
                    self.assertNotIn(junk, plain(h.screen))
            h.set_prop("media-title", "Fallback Artist - Song")
            h.advance(1.05)
            self._assert_shown(h, "Fallback Artist - Song", "clean media-title fallback")
        finally:
            h.cleanup()


# ================================================================== W3 hints ====
class TestAudit9W3Hints(Audit9Case):
    def test_modern_radio_hints_are_6_and_chip_explains_double_tap(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            pairs = footer_pairs(h)
            text = plain(h.screen)
            self.assertIn(("L2/R2", "音量"), pairs,
                          "radio L2/R2 hint must be just 音量: %r" % (pairs,))
            self.assertNotIn(("START", "熄屏"), pairs,
                             "START moved out of the bottom radio hint row")
            self.assertEqual(len(pairs), 6, "single-address radio should have 6 hints: %r" % (pairs,))
            self.assertIn(RADIO_CHIP, text, "radio chip must advertise tap + double-tap START")
            self.assertNotIn("长按熄屏", text, "old hold wording must be gone")
            chips = [l for l in ass_lines(h.screen) if l["text"] == RADIO_CHIP]
            self.assertEqual(len(chips), 1, "radio must draw exactly one START chip")
            self.assertIn(r"\fs22", chips[0]["raw"], "radio chip font must be 22 px")
            self.assertEqual(chips[0]["pos"], (512, 53), "radio chip stays top-centre")
            self.assertNotIn("同按 静音", text, "normal radio screen must not carry the mute chord")
            last = lua_to_py(h.eval("require('ui').last_hints")) or {}
            self.assertEqual(int(last.get("shown", 0)), int(last.get("requested", 0)),
                             "all modern radio hints must be shown: %r" % (last,))
            self.assertEqual(int(last.get("requested", 0)), 6)
            self.assertEqual(len(pairs), int(last.get("requested", 0)))
            self.assertEqual(int(last.get("width", 0)), 984,
                             "modern hints use 8 px inner padding / 984 width: %r" % (last,))
            self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
            hint_lines = [l for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
            self.assertTrue(hint_lines)
            self.assertEqual(min(l["pos"][0] for l in hint_lines), 20,
                             "modern hint row text must start at x=20 after the 8 px padding")
        finally:
            h.cleanup()

    def test_modern_multi_address_radio_shows_all_7_hints(self):
        h = boot_multi_radio(self, "modern")
        try:
            play(h)
            pairs = footer_pairs(h)
            text = plain(h.screen)
            self.assertIn(("L2/R2", "音量"), pairs)
            self.assertIn(("←→ X", "换地址"), pairs)
            self.assertNotIn(("START", "熄屏"), pairs)
            self.assertEqual(len(pairs), 7, "multi-address radio should have 7 hints: %r" % (pairs,))
            self.assertIn(RADIO_CHIP, text)
            self.assertNotIn("同按 静音", text)
            last = lua_to_py(h.eval("require('ui').last_hints")) or {}
            self.assertEqual(int(last.get("shown", 0)), int(last.get("requested", 0)),
                             "all multi-address radio hints must be shown: %r" % (last,))
            self.assertEqual(int(last.get("requested", 0)), 7)
            self.assertEqual(len(pairs), int(last.get("requested", 0)))
            self.assertEqual(int(last.get("width", 0)), 984)
            self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
        finally:
            h.cleanup()

    def test_retro_radio_hint_row_is_20px_with_all_hints(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                try:
                    play(h)
                    line = retro_hint_line(h)
                    self.assertIsNotNone(line, "%s: retro radio hint row missing" % theme)
                    self.assertIn(r"\fs20", line["raw"],
                                  "%s: retro radio hint row must be 20 px: %r" % (theme, line["raw"]))
                    self.assertNotIn(r"\fs18", line["raw"])
                    c = compact(plain(h.screen))
                    for hint in ("↑↓L1/R1换台", "A暂停", "Y收藏", "B返回列表", "SELECT信息", "L2/R2音量"):
                        self.assertIn(hint, c, "%s: retro radio hint %r missing: %r" % (theme, hint, c[-300:]))
                    self.assertIn(RADIO_CHIP, plain(h.screen),
                                  "%s: radio chip must explain tap and double-tap" % theme)
                    self.assertNotIn("START熄屏", c)
                    self.assertNotIn("同按静音", c, "%s: normal radio must not carry the TV mute-chord hint" % theme)
                    self.assertNotIn("换地址", c, "%s: single-address radio must not show 换地址" % theme)
                    last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                    self.assertEqual(int(last.get("shown", 0)), int(last.get("requested", 0)),
                                     "%s: retro radio must show every hint: %r" % (theme, last))
                    self.assertEqual(int(last.get("requested", 0)), 6,
                                     "%s: single-address retro radio should request 6 hints: %r" % (theme, last))
                    self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                                         "%s: retro radio hints must fit: %r" % (theme, last))
                finally:
                    h.cleanup()

    def test_tv_hints_keep_mute_chord_padding_and_20px(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST))
        try:
            play(h)
            pairs = footer_pairs(h)
            self.assertIn(("L2/R2", "音量 · 同按 静音"), pairs, "TV modern must keep 同按 静音")
            self.assertNotIn(("START", "熄屏"), pairs)
            self.assertEqual(len(pairs), 7, "TV should still show all 7 hints: %r" % (pairs,))
            self.assertNotIn("熄屏", plain(h.screen))
            self.assertNotIn("长按熄屏", plain(h.screen))
            self.assertNotIn("双击熄屏", plain(h.screen))
            last = lua_to_py(h.eval("require('ui').last_hints")) or {}
            self.assertEqual(int(last.get("shown", 0)), int(last.get("requested", 0)),
                             "TV must show all 7 hints with the tighter gap: %r" % (last,))
            self.assertEqual(int(last.get("requested", 0)), 7)
            self.assertEqual(int(last.get("width", 0)), 984)
            self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
            hint_lines = [l for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
            self.assertEqual(min(l["pos"][0] for l in hint_lines), 20,
                             "TV modern hint row text must also start at x=20")
        finally:
            h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme="amber"),
                      preload_script=BITMAP_RECORDER)
        try:
            play(h)
            line = retro_hint_line(h)
            self.assertIsNotNone(line, "TV retro hint row missing")
            self.assertIn(r"\fs20", line["raw"], "TV retro hint row must stay 20 px: %r" % (line["raw"],))
            c = compact(plain(h.screen))
            self.assertIn("同按静音", c)
            self.assertIn("L2/R2音量·同按静音", c)
            self.assertNotIn("熄屏", c)
            self.assertNotIn("长按熄屏", c)
            self.assertNotIn("双击熄屏", c)
        finally:
            h.cleanup()

    def test_x4_radio_info_card_adds_mute_chord_while_bottom_hint_stays_volume(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                try:
                    play(h)
                    self.assertNotIn("同按 静音", plain(h.screen),
                                     "%s: normal radio screen must not show the mute chord" % theme)
                    h.press("SELECT")
                    text = plain(h.screen)
                    self.assertIn("电台信息", text)
                    self.assertIn("L2+R2 同按 静音", text,
                                  "%s: radio info card must mention the L2+R2 mute chord" % theme)
                    if theme == "modern":
                        self.assertIn(("L2/R2", "音量"), footer_pairs(h),
                                      "modern bottom radio hint must stay L2/R2 音量")
                    else:
                        self.assertIn("L2/R2音量", compact(text),
                                      "retro bottom radio hint must stay L2/R2 音量")
                    self.assertIn(RADIO_CHIP, text)
                finally:
                    h.cleanup()


# ============================================================ W4 screen-off ====
class PowerAcceptanceCase(Audit9Case):
    def _backlight(self, value="204\n", max_value="255\n"):
        d = HERE / ".tmp" / ("audit9-accept-" + uuid.uuid4().hex[:10])
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        bl = d / "brightness"
        bl.write_text(value, encoding="utf-8")
        mx = d / "max_brightness"
        mx.write_text(max_value, encoding="utf-8")
        env = {"TERN_BACKLIGHT_PATH": bl.as_posix(),
               "TERN_BACKLIGHT_MAX_PATH": mx.as_posix()}
        return bl, env

    @staticmethod
    def bright(bl):
        return bl.read_text(encoding="utf-8").strip()

    @staticmethod
    def saved(h):
        p = h.home / ".backlight_saved"
        return p.read_text(encoding="utf-8").strip() if p.exists() else None

    @staticmethod
    def radio_dark(h):
        return bool(h.eval("require('testapi').get().state.radioDark"))

    def _start_radio(self, theme="modern", settings=None):
        bl, env = self._backlight()
        h = boot_radio(self, theme, settings=settings or {}, env=env)
        play(h)
        return h, bl


class TestAudit9W4StartScreenOff(PowerAcceptanceCase):
    def test_start_warns_then_blanks_screen_and_any_key_wakes_dim_peek(self):
        h, bl = self._start_radio()
        try:
            self.assertFalse(self.radio_dark(h))
            self.assertIn(RADIO_CHIP, plain(h.screen))
            h.press("START")
            h.advance(0.1)
            h.press("START")  # second press inside 0.35 s arms screen-off
            text = plain(h.screen)
            self.assertNotIn(LISTEN_WARN, text, "radio screen-off must use the radio warning, not 只听模式")
            self.assertIn(RADIO_WARN, text)
            self.assertIn("任意键亮屏", text)
            self.assertEqual(self.bright(bl), "204", "warning period must keep the full backlight")
            self.assertIsNone(self.saved(h), "no saved marker before the screen is blanked")
            self.assertTrue(self.radio_dark(h), "a START double-tap must enter the radio-dark state")
            h.advance(2.7)
            self.assertIn(RADIO_WARN, plain(h.screen))
            self.assertEqual(self.bright(bl), "204", "still inside the 3 s warning window")
            h.advance(0.4)
            self.assertEqual(self.bright(bl), "0", "after 3 s the radio screen must blank")
            self.assertEqual(self.saved(h), "204")
            self.assertNotIn(RADIO_WARN, plain(h.screen))
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenDark")))
            # Any key while dark wakes to the dim 5 s peek and is consumed.
            h.press("R2")
            self.assertEqual(self.bright(bl), "61", "any key wake uses the 30% dim peek (204 -> 61)")
            self.assertEqual(self.saved(h), "204", "peek keeps the saved full-brightness marker")
            self.assertEqual(h.get_prop("volume"), 80, "the wake key is consumed, not handled normally")
            self.assertIn(ACCEPT_STATION, plain(h.screen), "wake shows the radio screen")
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenPeek")))
            self.assertTrue(self.radio_dark(h), "radio-dark state stays active through the peek")
            # The next key during the peek acts normally (R2 = volume +5).
            h.press("R2")
            self.assertEqual(h.get_prop("volume"), 85)
            self.assertTrue(h.volume_screen, "the acted-on key shows the volume OSD")
            h.advance(4.8)
            self.assertEqual(self.bright(bl), "61", "the dim peek lasts 5 s")
            h.advance(0.3)
            self.assertEqual(self.bright(bl), "0", "after the peek the radio screen blanks again")
            self.assertEqual(self.saved(h), "204")
            self.assertFalse(bool(h.eval("require('testapi').get().state.listenPeek")))
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenDark")))
            self.assertTrue(self.radio_dark(h))
        finally:
            h.cleanup()

    def test_b_while_dark_stops_immediately_and_restores_full_brightness(self):
        h, bl = self._start_radio()
        try:
            h.press("START", 2)
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "0")
            self.assertEqual(self.saved(h), "204")
            h.press("B")
            h.advance(0.2)
            self.assertEqual(h.stop_count, 1, "B while dark must stop immediately")
            self.assertFalse(bool(h.eval("require('testapi').get().state.playing")))
            self.assertEqual(self.bright(bl), "204", "stop restores the full brightness, not the peek")
            self.assertIsNone(self.saved(h), "full restore consumes the saved marker")
            self.assertFalse(self.radio_dark(h), "radio-dark state must be cleared on stop")
            self.assertIn("全部分组", plain(h.screen))
            self.assertNotIn(RADIO_WARN, plain(h.screen))
            h.advance(5)
            self.assertEqual(self.bright(bl), "204")
        finally:
            h.cleanup()

    def test_repeated_start_in_pending_is_noop_and_peek_start_is_consumed(self):
        h, bl = self._start_radio()
        try:
            h.press("START", 2)
            self.assertIn(RADIO_WARN, plain(h.screen))
            # A short tap in the 3 s warning must not re-enter/restart it.
            h.press("START")
            h.advance(2.7)
            self.assertIn(RADIO_WARN, plain(h.screen))
            self.assertEqual(self.bright(bl), "204")
            h.advance(0.4)
            self.assertEqual(self.bright(bl), "0", "pending START tap must not restart the 3 s timer")
            # While dark, the first key (START) is the normal immediate any-key
            # wake to the dim 5 s peek, not a new radio-off warning.
            h.press("START")
            self.assertEqual(self.bright(bl), "61")
            self.assertNotIn(RADIO_WARN, plain(h.screen))
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenPeek")))
            self.assertTrue(self.radio_dark(h))
            # A short START tap during the peek is consumed and re-darks at once
            # without another warning.
            h.press("START")
            self.assertEqual(self.bright(bl), "0", "START during peek must re-dark immediately")
            self.assertNotIn(RADIO_WARN, plain(h.screen))
            h.advance(5.1)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(self.radio_dark(h))
        finally:
            h.cleanup()

    def test_b_during_warning_cancels_the_radio_screen_off(self):
        h, bl = self._start_radio()
        try:
            h.press("START", 2)
            h.advance(0.5)
            self.assertIn(RADIO_WARN, plain(h.screen))
            h.press("B")
            h.advance(0.2)
            self.assertEqual(h.stop_count, 1)
            self.assertEqual(self.bright(bl), "204")
            self.assertIsNone(self.saved(h))
            self.assertFalse(self.radio_dark(h))
            h.advance(4.0)
            self.assertEqual(self.bright(bl), "204", "cancelled 3 s radio-off timer must not blank the screen")
            self.assertIsNone(self.saved(h))
        finally:
            h.cleanup()

    def test_radio_double_tap_does_not_call_previous_and_zap_clears_radio_dark(self):
        h, bl = self._start_radio()
        try:
            h.press("DOWN")
            h.advance(0.45)
            h.finish_load()
            h.advance(0.2)
            before_key = str(h.eval("require('testapi').get().state.playRow.key"))
            before_url = h.last_load
            self.assertIn(RADIO_CHIP, plain(h.screen))
            h.press("START", 2)
            h.advance(0.1)
            self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), before_key,
                             "radio START double-tap must not call play_previous/switch stations")
            self.assertEqual(h.last_load, before_url)
            self.assertIn(RADIO_WARN, plain(h.screen))
            h.advance(3.0)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(self.radio_dark(h))
            # First key while dark only wakes the dim peek; it must not zap.
            h.press("DOWN")
            self.assertEqual(self.bright(bl), "61")
            self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), before_key)
            self.assertEqual(h.last_load, before_url)
            # The next key during the peek acts normally: zap to the next station;
            # the radio-dark state must be cleared and the screen restored.
            h.press("DOWN")
            h.advance(0.45)
            h.finish_load()
            h.advance(0.2)
            self.assertNotEqual(h.last_load, before_url, "second DOWN should zap")
            self.assertFalse(self.radio_dark(h), "zap must clear state.radioDark")
            self.assertFalse(bool(h.eval("require('testapi').get().state.listenDark")))
            self.assertEqual(self.bright(bl), "204")
            self.assertIsNone(self.saved(h))
        finally:
            h.cleanup()

    def test_tv_start_is_previous_channel_and_tv_hints_unchanged(self):
        bl, env = self._backlight()
        h = self.boot(TV_TWO, settings=dict(FAST), env=env)
        try:
            play(h, advance=0.1)
            a_url = h.last_load
            h.press("DOWN")
            h.advance(0.45)
            h.finish_load()
            h.advance(0.1)
            b_url = h.last_load
            self.assertNotEqual(a_url, b_url)
            pairs = footer_pairs(h)
            self.assertIn(("L2/R2", "音量 · 同按 静音"), pairs)
            self.assertNotIn(("START", "熄屏"), pairs)
            self.assertNotIn("熄屏", plain(h.screen))
            self.assertIn("START 上一台", plain(h.screen), "TV keeps its short previous-channel chip")
            self.assertNotIn("双击熄屏", plain(h.screen), "TV chip must not gain radio's double-tap text")
            self.assertNotIn("长按熄屏", plain(h.screen), "TV chip must not gain radio's gesture text")
            h.press("START")
            self.assertEqual(h.last_load, a_url, "TV START must still go to the previous channel")
            self.assertFalse(self.radio_dark(h))
            self.assertEqual(self.bright(bl), "204", "TV START must not enter the radio screen-off state")
            h.advance(3.1)
            self.assertEqual(self.bright(bl), "204")
            self.assertIsNone(self.saved(h))
        finally:
            h.cleanup()

    def test_radio_pause_resume_and_hints_still_work(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            self.assertIn(RADIO_CHIP, plain(h.screen))
            h.press("A")
            text = plain(h.screen)
            self.assertIn("Ⅱ 已暂停", text)
            self.assertNotIn("● ON AIR", text)
            h.press("A")
            text = plain(h.screen)
            self.assertIn("● ON AIR", text)
            self.assertNotIn("Ⅱ 已暂停", text)
        finally:
            h.cleanup()

    def test_radio_listen_only_warning_and_peek_are_unchanged(self):
        bl, env = self._backlight()
        h = boot_radio(self, "modern", settings={"listen_only": "1"}, env=env)
        try:
            h.press("A")
            h.finish_load()
            h.advance(0.1)
            text = plain(h.screen)
            self.assertIn(LISTEN_WARN, text, "listen-only must show its synced warning")
            self.assertIn("任意键亮屏", text)
            self.assertNotIn(RADIO_WARN, text)
            self.assertFalse(self.radio_dark(h))
            h.advance(2.7)
            self.assertIn(LISTEN_WARN, plain(h.screen))
            self.assertEqual(self.bright(bl), "204")
            h.advance(0.3)
            self.assertEqual(self.bright(bl), "0")
            self.assertEqual(self.saved(h), "204")
            self.assertFalse(self.radio_dark(h))
            h.press("R2")
            self.assertEqual(self.bright(bl), "61")
            self.assertEqual(h.get_prop("volume"), 80, "listen-only wake key is still consumed")
            h.press("B")
            h.advance(0.2)
            self.assertEqual(h.stop_count, 1)
            self.assertEqual(self.bright(bl), "204")
            self.assertIsNone(self.saved(h))
        finally:
            h.cleanup()


# =============================================================== X1 START key ====
class TestAudit10X1StartKey(PowerAcceptanceCase):
    def test_radio_start_single_tap_is_previous_station_not_screen_off(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h, bl = self._start_radio(theme=theme)
                try:
                    first_url = h.last_load
                    first_key = str(h.eval("require('testapi').get().state.playRow.key"))
                    self.assertIn(RADIO_CHIP, plain(h.screen),
                                  "%s: chip must advertise tap 上一台 + double-tap 熄屏" % theme)
                    self.assertNotIn("长按熄屏", plain(h.screen))
                    h.press("DOWN")
                    h.advance(0.5)
                    h.finish_load()
                    h.advance(0.2)
                    second_key = str(h.eval("require('testapi').get().state.playRow.key"))
                    second_url = h.last_load
                    self.assertNotEqual(second_key, first_key)
                    # A single START press arms the ~0.35 s timer and does not
                    # switch immediately (it must wait to see whether a 2nd press comes).
                    h.press("START")
                    h.advance(0.2)
                    self.assertEqual(h.last_load, second_url,
                                     "%s: first press must not switch before the 0.35 s window closes" % theme)
                    self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), second_key)
                    self.assertFalse(self.radio_dark(h))
                    self.assertEqual(self.bright(bl), "204")
                    self.assertNotIn(RADIO_WARN, plain(h.screen))
                    # No second press: after ~0.35 s it is a single tap -> previous.
                    h.advance(0.2)  # total 0.4 s
                    h.finish_load()
                    h.advance(0.2)
                    self.assertEqual(h.last_load, first_url,
                                     "%s: radio START single tap must go back to the previous station" % theme)
                    self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), first_key)
                    self.assertFalse(self.radio_dark(h))
                    for st in ("listenPending", "listenDark", "listenPeek"):
                        self.assertFalse(bool(h.eval("require('testapi').get().state." + st)))
                    self.assertEqual(self.bright(bl), "204", "%s: single tap must not dim the screen" % theme)
                    self.assertNotIn(RADIO_WARN, plain(h.screen))
                    h.advance(1.0)
                    self.assertEqual(h.last_load, first_url, "%s: a single tap must not arm screen-off" % theme)
                    self.assertFalse(self.radio_dark(h))
                    # Once that timer has fired, another single press starts a
                    # fresh single-tap timer (it is not mistaken for a double-tap).
                    h.press("START")
                    h.advance(0.4)
                    h.finish_load()
                    h.advance(0.2)
                    self.assertEqual(h.last_load, second_url, "%s: a later single tap is previous again" % theme)
                    self.assertFalse(self.radio_dark(h))
                    self.assertEqual(self.bright(bl), "204")
                finally:
                    h.cleanup()

    def test_radio_start_tap_without_previous_is_consumed_without_screen_off(self):
        h, bl = self._start_radio()
        try:
            h.press("START")
            h.advance(0.4)
            self.assertIn("没有上一台", plain(h.screen))
            self.assertFalse(self.radio_dark(h))
            self.assertEqual(self.bright(bl), "204")
            self.assertNotIn(RADIO_WARN, plain(h.screen))
            h.advance(1.0)
            self.assertFalse(self.radio_dark(h))
            self.assertEqual(self.bright(bl), "204")
        finally:
            h.cleanup()

    def test_double_tap_while_pending_is_consumed_and_does_not_restart_timer(self):
        h, bl = self._start_radio()
        try:
            before_key = str(h.eval("require('testapi').get().state.playRow.key"))
            h.press("START", 2)
            self.assertIn(RADIO_WARN, plain(h.screen))
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenPending")))
            # Both presses of a new double-tap during the warning are immediate
            # no-ops: no previous switch, no second warning/timer restart.
            h.press("START", 2)
            self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), before_key)
            self.assertIn(RADIO_WARN, plain(h.screen))
            self.assertTrue(bool(h.eval("require('testapi').get().state.listenPending")))
            self.assertEqual(self.bright(bl), "204")
            h.advance(2.7)
            self.assertIn(RADIO_WARN, plain(h.screen), "pending START presses must not restart the 3 s timer")
            self.assertEqual(self.bright(bl), "204")
            h.advance(0.4)
            self.assertEqual(self.bright(bl), "0")
            self.assertTrue(self.radio_dark(h))
        finally:
            h.cleanup()

    def test_stop_before_delayed_single_tap_cancels_previous(self):
        h, bl = self._start_radio()
        try:
            h.press("DOWN")
            h.advance(0.5)
            h.finish_load()
            h.advance(0.2)
            before_url = h.last_load
            h.press("START")  # pending single-tap timer
            h.advance(0.1)
            h.press("B")
            h.advance(0.2)
            self.assertEqual(h.stop_count, 1)
            h.advance(0.3)  # well past the old 0.35 s single-tap timer
            self.assertEqual(h.last_load, before_url,
                             "stop before the single-tap timer must not call play_previous")
            self.assertFalse(bool(h.eval("require('testapi').get().state.playing")))
            self.assertFalse(self.radio_dark(h))
            self.assertEqual(self.bright(bl), "204")
            self.assertNotIn(RADIO_WARN, plain(h.screen))
        finally:
            h.cleanup()


# =========================================================== X2 artist + title ====
class TestAudit10X2ArtistTitle(Audit9Case):
    def test_title_artist_compose_mixed_case_and_no_double_prefix(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            cases = [
                ({"title": "Clocks", "artist": "Coldplay"}, "Coldplay - Clocks"),
                ({"TITLE": "Clocks", "ARTIST": "Coldplay"}, "Coldplay - Clocks"),
                ({"Title": "Clocks", "Artist": "Coldplay"}, "Coldplay - Clocks"),
                ({"title": "Coldplay - Clocks", "artist": "Coldplay"}, "Coldplay - Clocks"),
                ({"title": "Where Is My Mind?", "artist": "Pixies"}, "Pixies - Where Is My Mind?"),
            ]
            for meta, want in cases:
                with self.subTest(meta=meta):
                    h.set_prop("metadata", h._to_lua(meta))
                    h.advance(1.05)
                    self._assert_shown(h, want, "title+artist %r" % (meta,))
        finally:
            h.cleanup()

    def test_artist_only_waits_and_bad_or_missing_artist_falls_back_to_title(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            for meta in ({"artist": "Coldplay"}, {"ARTIST": "Coldplay"}):
                with self.subTest(meta=meta):
                    h.set_prop("metadata", h._to_lua(meta))
                    h.advance(1.05)
                    self._assert_waiting(h, "artist-only %r" % (meta,))
            for meta in ({"title": "Clocks", "artist": "play.mp3"},
                         {"title": "Clocks", "artist": "Unknown"},
                         {"title": "Clocks", "artist": "http://x/y"},
                         {"title": "Clocks", "artist": ""}):
                with self.subTest(meta=meta):
                    h.set_prop("metadata", h._to_lua(meta))
                    h.advance(1.05)
                    self._assert_shown(h, "Clocks", "valid title + bad artist %r" % (meta,))
            # Invalid UTF-8 artist with valid title: title alone, log once/station.
            h.execute("__H.set_property('metadata', { ['title'] = 'Clocks', ['artist'] = string.char(255) })")
            h.advance(1.05)
            self._assert_shown(h, "Clocks", "invalid UTF-8 artist")
            log_count = h.logs.count("invalid UTF-8 ignored for station")
            self.assertEqual(log_count, 1, "invalid artist UTF-8 must be logged once per station")
            h.execute("__H.set_property('metadata', { ['title'] = 'Clocks', ['artist'] = string.char(254) })")
            h.advance(1.05)
            self._assert_shown(h, "Clocks", "second invalid UTF-8 artist")
            self.assertEqual(h.logs.count("invalid UTF-8 ignored for station"), 1,
                             "invalid UTF-8 must still log only once per station")
        finally:
            h.cleanup()

    def test_icy_precedence_and_fallthrough_to_streamtitle_or_title_artist(self):
        h = boot_radio(self, "modern")
        try:
            play(h)
            cases = [
                ({"icy-title": "Real - ICY", "streamtitle": "Stream - Title",
                  "title": "Clocks", "artist": "Coldplay"}, "Real - ICY"),
                ({"streamtitle": "Stream - Title", "title": "Clocks", "artist": "Coldplay"},
                 "Stream - Title"),
                ({"icy-title": "play.mp3", "streamtitle": "Stream - Title",
                  "title": "Clocks", "artist": "Coldplay"}, "Stream - Title"),
                ({"icy-title": "play.mp3", "title": "Clocks", "artist": "Coldplay"},
                 "Coldplay - Clocks"),
                ({"icy-title": "Unknown", "title": "Clocks", "artist": "Coldplay"},
                 "Coldplay - Clocks"),
                ({"streamtitle": "play.mp3", "title": "Clocks", "artist": "Coldplay"},
                 "Coldplay - Clocks"),
            ]
            for meta, want in cases:
                with self.subTest(meta=meta):
                    h.set_prop("metadata", h._to_lua(meta))
                    h.advance(1.05)
                    self._assert_shown(h, want, "ICY fallthrough %r" % (meta,))
            # Invalid UTF-8 ICY must fall through to valid title+artist (not wait).
            h.execute("__H.set_property('metadata', { ['icy-title'] = string.char(255), "
                      "['title'] = 'Clocks', ['artist'] = 'Coldplay' })")
            h.advance(1.05)
            self._assert_shown(h, "Coldplay - Clocks", "invalid ICY falls through to title+artist")
        finally:
            h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
    unittest.main(verbosity=2)
