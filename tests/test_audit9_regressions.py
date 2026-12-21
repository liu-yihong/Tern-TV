# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-9 W1/W3/W4 regressions.

W1 - narrow metadata title filter: all 14 real titles (incl. & ? # = and
     dot-number endings) show via icy-title/StreamTitle/title, while file/URL/
     query junk, station names, Unknown and invalid UTF-8 stay hidden and the
     media-title fallback keeps the strict "Artist - Title" rule.
W3 - retro radio hints are 20 px, radio bottom hints drop the mute-chord label
     (L2/R2 音量) and START; ALL radio items fit/show in modern + retro; TV hints
     still include 同按 静音 and never 熄屏/START.  AUDIT-10 X1 adds the radio
     chip "START 上一台 · 双击熄屏" (always visible with hints); TV chip stays
     the exact old "START 上一台".
W4/X1 - radio START arms the shared warn -> dark -> dim-peek state machine
     (state.radioDark): single press = previous station after the 0.35 s timer;
     two quick presses = screen-off (device-check double-tap design); 3 s radio
     warning, 5 s 30% peek, any-key wake, press during peek re-darks immediately,
     B immediate restore, user zap/switch_line wake, automatic EOF reconnect/
     failover stay dark, terminal fail_list/quit/sleep hygiene, TV START still
     immediate previous channel.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_audit9_regressions -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SRC = PROJECT / "src"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines, m3u  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402
from test_audit3_power import PowerTestCase  # noqa: E402
from test_radio_mode_ui import (  # noqa: E402
    ACCEPTANCE, ACCEPT_STATION, MULTI_RADIO, RADIO_SOURCE, RETRO, SINGLE_RADIO, WAITING,
    boot_radio, boot_tv, compact, footer_pairs, play, set_meta,
)

RADIO_TITLES = [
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
]
RETRO_SYMBOL_TITLES = [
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
]
RADIO_WARN = "熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"
LISTEN_WARN = "只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"
METADATA_JUNK = [
    "play.mp3", "index.m3u8", ";listen.mp3", "stream.opus?sid=1", "http://x/y",
    "https://example.test/live.m3u8", "Unknown", "N/A", "None", "Undefined",
    "REPLAY NEWS 中文", ACCEPT_STATION,
]
MEDIA_JUNK = [
    "play.mp3", "index.m3u8", "aac-320", "opus", "stream.opus?sid=1",
    "http://x/y", "https://example.test/live.mp3", "Unknown", ACCEPT_STATION,
    "Dance Wave!",
]


def _char_call(raw):
    return "string.char(" + ",".join(str(b) for b in raw) + ")"


class TestAudit9W1TitleFilter(AuditTestCase):
    def _play_modern(self):
        h = boot_radio(self, "modern")
        play(h)
        return h

    def test_all_14_real_titles_show_via_icy_title_modern(self):
        h = self._play_modern()
        for title in RADIO_TITLES:
            with self.subTest(title=title):
                set_meta(h, {"icy-title": title})
                text = plain(h.screen)
                self.assertIn(title, text, "real title was hidden by the narrow filter: %r" % title)
                self.assertNotIn(WAITING, text, "waiting placeholder must be replaced by %r" % title)
                self.assertNotIn("电台直播", text, "waiting-only subline must hide for %r" % title)
                self.assertEqual(text.count(ACCEPT_STATION), 1)
                self.assertEqual(text.count(title), 1, "title must appear once on the now-playing line")
        h.cleanup()

    def test_real_titles_show_via_title_and_streamtitle_wrappers(self):
        h = self._play_modern()
        cases = [
            ("title", "Chopin - Nocturne Op.9 No.2"),
            ("StreamTitle", "StreamTitle='Pixies - Where Is My Mind?';"),
            ("Icy-Title", "R&B Mix - Usher"),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                set_meta(h, {key: value})
                text = plain(h.screen)
                expected = value
                if key == "StreamTitle":
                    expected = "Pixies - Where Is My Mind?"
                self.assertIn(expected, text)
                self.assertNotIn(WAITING, text)
        h.cleanup()

    def test_metadata_file_url_and_unknown_junk_stays_hidden(self):
        h = self._play_modern()
        for junk in METADATA_JUNK:
            with self.subTest(metadata=junk):
                set_meta(h, {"icy-title": junk})
                text = plain(h.screen)
                self.assertIn(WAITING, text, "metadata junk must fall back to waiting: %r" % junk)
                self.assertIn("电台直播", text)
                if junk in (ACCEPT_STATION, "REPLAY NEWS 中文"):
                    self.assertEqual(text.count(ACCEPT_STATION), 1, "station name only as station title")
                else:
                    self.assertNotIn(junk, text, "junk metadata reached the now-playing line: %r" % junk)
        h.cleanup()

    def test_metadata_accepts_symbols_and_dot_endings_but_junk_file_still_hidden(self):
        h = self._play_modern()
        # Same characters that used to be rejected outright are valid in real metadata.
        for title in ("Simon & Garfunkel - The Boxer", "Pixies - Where Is My Mind?",
                      "U2 - #1 Hits", "Chopin - Nocturne Op.9 No.2",
                      "Rondo Veneziano - Vol.3", "Artist feat. Someone - Song ft.X"):
            with self.subTest(title=title):
                set_meta(h, {"icy-title": title})
                self.assertIn(title, plain(h.screen))
        # No-space media file / query / URL shapes are still junk in metadata.
        for junk in ("play.mp3", "index.m3u8", ";listen.mp3", "stream.opus?sid=1", "http://x/y"):
            with self.subTest(junk=junk):
                set_meta(h, {"icy-title": junk})
                text = plain(h.screen)
                self.assertIn(WAITING, text)
                self.assertNotIn(junk, text)
        h.cleanup()

    def test_media_title_fallback_remains_strict(self):
        h = self._play_modern()
        set_meta(h, {})
        h.set_prop("media-title", "Fallback Artist - Song")
        h.advance(1.05)
        self.assertIn("Fallback Artist - Song", plain(h.screen))
        # Real "Artist - Title" strings with symbols / dot endings also pass.
        for good in ("Simon & Garfunkel - The Boxer", "Chopin - Nocturne Op.9 No.2",
                      "R&B Mix - Usher"):
            h.set_prop("media-title", good)
            h.advance(1.05)
            self.assertIn(good, plain(h.screen), "clean Artist - Title media-title rejected: %r" % good)
        for junk in MEDIA_JUNK:
            with self.subTest(media_title=junk):
                h.set_prop("media-title", junk)
                h.advance(1.05)
                text = plain(h.screen)
                self.assertIn(WAITING, text, "junk media-title must not be shown: %r" % junk)
                self.assertIn("电台直播", text)
                if junk not in (ACCEPT_STATION,):
                    self.assertNotIn(junk, text)
        # The bare filename/query/unknown/dot-no-space cases stay hidden as media-title.
        for junk in ("aac-320", "opus", "Service01", "mellow-flac"):
            h.set_prop("media-title", junk)
            h.advance(1.05)
            self.assertIn(WAITING, plain(h.screen), "strict media-title must hide %r" % junk)
        h.cleanup()

    def test_real_titles_show_in_retro_and_invalid_utf8_still_waits_once(self):
        h = boot_radio(self, "amber")
        play(h)
        for title in RETRO_SYMBOL_TITLES:
            with self.subTest(theme="amber", title=title):
                set_meta(h, {"icy-title": title})
                text = plain(h.screen)
                self.assertIn(title, text, "retro radio hid a real title: %r" % title)
                self.assertNotIn(WAITING, text)
        # The longest title may be fitted/truncated in retro, but it must not be hidden.
        set_meta(h, {"icy-title": RADIO_TITLES[1]})
        text = plain(h.screen)
        self.assertNotIn(WAITING, text)
        self.assertIn("Daft Punk - Harder", text)
        h.cleanup()

        h = self._play_modern()
        h.execute("mp.set_property('metadata', {['icy-title']=%s})" % _char_call(b"\xd6\xd0\xce\xc4"))
        h.advance(1.05)
        self.assertIn(WAITING, plain(h.screen), "invalid UTF-8 metadata must still fall back to waiting")
        self.assertEqual(h.logs.count("radio metadata: invalid UTF-8 ignored for station"), 1)
        h.advance(1.05)
        self.assertEqual(h.logs.count("radio metadata: invalid UTF-8 ignored for station"), 1,
                         "invalid UTF-8 must still be logged once per station")
        h.cleanup()


class TestAudit9W3Hints(AuditTestCase):
    def test_modern_radio_single_and_multi_show_all_hints_with_short_mute_label(self):
        for playlist, src, n in ((SINGLE_RADIO, "radio-single.m3u", 6), (MULTI_RADIO, "radio-multi.m3u", 7)):
            with self.subTest(playlist=src):
                h = boot_radio(self, "modern", playlist=playlist, source_name=src)
                play(h)
                pairs = footer_pairs(h)
                for pair in (("B", "返回列表"), ("SELECT", "信息"), ("L2/R2", "音量")):
                    self.assertIn(pair, pairs, "modern radio hint %r missing: %r" % (pair, pairs))
                self.assertNotIn(("START", "熄屏"), pairs, "X1 moved START out of the bottom radio row")
                self.assertNotIn(("L2/R2", "音量 · 同按 静音"), pairs)
                joined = " ".join(a + b for a, b in pairs)
                self.assertNotIn("同按 静音", joined, "radio bottom hints must not show the mute-chord label")
                last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                self.assertEqual(int(last.get("shown", 0)), n, "all %d radio hints must show: %r" % (n, last))
                self.assertEqual(int(last.get("requested", 0)), n)
                self.assertEqual(float(last.get("width", 0)), 984, "modern hint row uses 8 px inner padding")
                self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                                     "radio hints must fit the row: %r" % last)
                text = plain(h.screen)
                for needle in ("START 上一台 · 双击熄屏", "B", "返回列表", "SELECT", "信息", "L2/R2", "音量"):
                    self.assertIn(needle, text)
                h.cleanup()

    def test_retro_radio_hints_20px_all_items_all_multi_and_single_themes(self):
        for theme in ("amber", "dos386"):
            for playlist, src, n in ((MULTI_RADIO, "radio-multi.m3u", 7), (SINGLE_RADIO, "radio-single.m3u", 6)):
                with self.subTest(theme=theme, playlist=src):
                    h = boot_radio(self, theme, playlist=playlist, source_name=src)
                    play(h)
                    c = compact(plain(h.screen))
                    required = ["↑↓L1/R1换台", "A暂停", "Y收藏", "B返回列表", "SELECT信息", "L2/R2音量"]
                    if n == 7:
                        required.append("←→X换地址")
                    for hint in required:
                        self.assertIn(hint, c, "%s: retro radio hint %r missing: %r" % (theme, hint, c[-320:]))
                    self.assertNotIn("同按静音", c, "%s: radio bottom hints must not show the mute-chord label" % theme)
                    self.assertIn("START 上一台 · 双击熄屏", plain(h.screen), "%s: radio chip must explain tap+double-tap" % theme)
                    self.assertIn("\\fs20", h.screen, "%s: retro radio hint row must be 20 px" % theme)
                    self.assertNotIn("\\fs18", h.screen, "%s: no retro radio hint text may stay 18 px" % theme)
                    last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                    self.assertEqual(int(last.get("shown", 0)), n, "%s: all radio hints shown: %r" % (theme, last))
                    self.assertEqual(int(last.get("requested", 0)), n)
                    self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                                         "%s: retro radio hints must fit: %r" % (theme, last))
                    h.cleanup()

    def test_tv_hints_unchanged_keep_mute_chord_and_no_screen_off(self):
        h = boot_tv(self, "modern")
        play(h)
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [
            ("↑↓ L1/R1", "换台"), ("←→ X", "换线"), ("A", "暂停"), ("Y", "收藏"),
            ("B", "返回"), ("SELECT", "信息"), ("L2/R2", "音量 · 同按 静音"),
        ])
        self.assertNotIn(("START", "熄屏"), pairs)
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 7)
        self.assertEqual(int(last.get("requested", 0)), 7)
        self.assertEqual(float(last.get("width", 0)), 984, "X4 modern hint row is padded to 20..1004 (width 984)")
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                             "TV's 7 hints must still fit after 8 px padding: %r" % last)
        first = [l for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
        self.assertTrue(first and first[0]["pos"][0] == 20, "modern hint text must start at x=20, got %r" % (first[:1],))
        self.assertNotIn("长按熄屏", plain(h.screen), "TV chip must remain the exact old START 上一台")
        h.cleanup()
        h = boot_tv(self, "amber")
        play(h)
        c = compact(plain(h.screen))
        for hint in ("↑↓L1/R1换台", "←→X换线", "A暂停", "Y收藏", "B返回", "SELECT信息", "L2/R2音量·同按静音"):
            self.assertIn(hint, c, "TV retro hint changed: %r" % c[-300:])
        self.assertNotIn("START熄屏", c)
        self.assertNotIn("熄灭", c)
        self.assertIn("\\fs20", h.screen)
        h.cleanup()

    def test_radio_hint_config_and_warning_text(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.assertEqual(str(h.eval("require('config').RADIO_SCREEN_OFF_TEXT")), RADIO_WARN)
        self.assertEqual(str(h.eval("require('config').LISTEN_WARN_TEXT")), LISTEN_WARN)
        h.cleanup()


class TestAudit9W4RadioScreenOff(PowerTestCase):
    def _radio(self, playlist=ACCEPTANCE, source="radio.m3u", theme="modern", settings=None, env_extra=None):
        bl, env = self.backlight("204\n")
        if env_extra:
            env.update(env_extra)
        st = dict(FAST, theme=theme)
        if settings:
            st.update(settings)
        kw = {"settings": st, "source_name": source, "env": env}
        if theme != "modern":
            kw["preload_script"] = BITMAP_RECORDER
        h = self.boot(playlist, **kw)
        play(h)
        return h, bl

    def _st(self, h):
        return lua_to_py(h.eval(r"""(function()
          local s = require('testapi').get().state
          return { playing = s.playing and true or false, radioMode = s.radioMode and true or false,
                   radioDark = s.radioDark and true or false, listenPending = s.listenPending and true or false,
                   listenDark = s.listenDark and true or false, listenPeek = s.listenPeek and true or false,
                   listenSeq = tonumber(s.listenSeq) or 0, sleepWarn = s.sleepWarn and true or false,
                   sleepDark = s.sleepDark and true or false, sleepFade = s.sleepFade ~= nil,
                   fail = s.fail ~= nil, help = s.help and true or false }
        end)()"""))

    def _key(self, h):
        return str(h.eval("require('testapi').get().state.playRow and require('testapi').get().state.playRow.key or ''"))

    def _start_dark(self, h):
        # AUDIT-10 X1 (device-check double-tap): two quick START presses arm it.
        h.press("START"); h.press("START"); h.advance(3.1)
        s = self._st(h)
        self.assertTrue(s["radioDark"] and s["listenDark"] and not s["listenPending"], s)
        return s

    def test_start_warning_3s_dark_dim_peek_any_key_wake_and_B_restores(self):
        h, bl = self._radio()
        self.assertEqual(self.bright(bl), "204")
        s = self._st(h)
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"])
        h.press("START"); h.press("START")
        s = self._st(h)
        self.assertTrue(s["radioDark"] and s["listenPending"], s)
        self.assertFalse(s["listenDark"] or s["listenPeek"])
        self.assertEqual(self.bright(bl), "204", "screen stays on during the 3 s warning")
        text = plain(h.screen)
        self.assertIn(RADIO_WARN, text)
        self.assertNotIn(LISTEN_WARN, text)
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), int(last.get("requested", 0)))
        h.advance(2.7)
        self.assertTrue(self._st(h)["listenPending"], "still inside the 3 s window")
        self.assertEqual(self.bright(bl), "204")
        h.advance(0.4)
        s = self._st(h)
        self.assertFalse(s["listenPending"]); self.assertTrue(s["listenDark"] and s["radioDark"], s)
        self.assertEqual(self.bright(bl), "0", "after 3 s the radio screen goes dark")
        self.assertEqual(self.saved(h), "204", "the real brightness is persisted for crash/quit restore")
        self.assertNotIn(RADIO_WARN, plain(h.screen))
        # Any key wakes a dim 30% peek and is consumed: R2 must not change volume.
        h.press("R2")
        s = self._st(h)
        self.assertTrue(s["listenPeek"] and s["radioDark"] and not s["listenDark"], s)
        self.assertEqual(self.bright(bl), "61", "peek must be 30% of 204")
        self.assertEqual(self.saved(h), "204")
        self.assertEqual(h.get_prop("volume"), 80, "the wake key is consumed")
        self.assertIn("换台", plain(h.screen))
        # The next key during the peek acts normally (R2 = volume +5).
        h.press("R2")
        self.assertEqual(h.get_prop("volume"), 85, "second key acts during the peek")
        h.advance(4.8)
        self.assertEqual(self.bright(bl), "61", "dim peek lasts 5 s")
        h.advance(0.3)
        s = self._st(h)
        self.assertTrue(s["listenDark"] and not s["listenPeek"] and s["radioDark"], s)
        self.assertEqual(self.bright(bl), "0", "peek ends back into radio dark, not full restore")
        self.assertEqual(self.saved(h), "204")
        # B while dark stops immediately and restores the full brightness.
        h.press("B")
        h.advance(0.2)
        s = self._st(h)
        self.assertFalse(s["playing"]); self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
        self.assertEqual(self.bright(bl), "204", "B restores full brightness from radio dark")
        self.assertIsNone(self.saved(h), "full restore consumes .backlight_saved")
        self.assertEqual(h.stop_count, 1)
        h.advance(1.2)
        self.assertEqual(self.bright(bl), "204")
        self.assertFalse(self._st(h)["radioDark"])
        h.cleanup()

    def test_start_while_pending_noop_and_start_while_dark_wakes(self):
        h, bl = self._radio()
        h.press("START"); h.press("START")
        seq0 = self._st(h)["listenSeq"]
        h.press("START")  # second START during the warning: consumed no-op, no timer restart
        s = self._st(h)
        self.assertTrue(s["listenPending"] and s["radioDark"], s)
        self.assertEqual(s["listenSeq"], seq0, "repeated START must not restart the 3 s warning timer")
        self.assertEqual(self.bright(bl), "204")
        mid = plain(h.screen)
        self.assertEqual(mid.count(RADIO_WARN), 1)
        h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        # START while dark is just the any-key 5 s wake (no play_previous, no switch).
        before_key = h.eval("require('testapi').get().state.playRow.key")
        h.press("START")
        s = self._st(h)
        self.assertTrue(s["listenPeek"] and not s["listenDark"] and s["radioDark"], s)
        self.assertEqual(self.bright(bl), "61")
        self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), str(before_key))
        self.assertIsNone(h.eval("require('testapi').get().state.prevPlay"))
        h.cleanup()

    def test_start_during_peek_re_darks_immediately_without_second_warning(self):
        h, bl = self._radio()
        self._start_dark(h)
        h.press("RIGHT")  # any key wakes to the dim peek (single-address radio: no switch)
        self.assertEqual(self.bright(bl), "61")
        s = self._st(h)
        self.assertTrue(s["listenPeek"])
        seq_before = s["listenSeq"]
        h.press("START")
        s = self._st(h)
        self.assertTrue(s["listenDark"] and not s["listenPeek"] and not s["listenPending"] and s["radioDark"], s)
        self.assertEqual(self.bright(bl), "0", "START during peek immediately re-blacks the screen")
        self.assertEqual(self.saved(h), "204")
        self.assertEqual(s["listenSeq"], seq_before + 1, "peek timer is superseded")
        self.assertNotIn(RADIO_WARN, plain(h.screen), "re-dark must not show a second 3 s warning")
        self.assertIn("re-dark during peek", h.logs)
        h.advance(5.2)
        self.assertEqual(self.bright(bl), "0", "old peek timer must not restore after re-dark")
        self.assertTrue(self._st(h)["listenDark"])
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        h.cleanup()

    def test_radio_tap_is_previous_and_double_tap_is_screen_off_with_chip(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h, bl = self._radio(playlist=MULTI_RADIO, source="radio-multi.m3u", theme=theme)
                # No previous station yet: the radio chip still advertises both gestures.
                text = plain(h.screen)
                self.assertIn("START 上一台 · 双击熄屏", text, "%s: radio chip missing before any switch" % theme)
                if theme != "modern":
                    self.assertIn("\\fnUnifont", h.screen)
                # Zap to a second station so prevPlay exists.
                h.press("DOWN"); h.advance(0.5); h.finish_load(); h.advance(0.2)
                self.assertTrue(bool(h.eval("require('testapi').get().state.prevPlay ~= nil")),
                                "fixture: zap should populate prevPlay")
                before = str(h.eval("require('testapi').get().state.playRow.key"))
                self.assertIn("START 上一台 · 双击熄屏", plain(h.screen))
                # Tap START: previous station after the 0.35 s single-tap timer, no screen-off.
                h.press("START"); h.advance(0.4); h.finish_load(); h.advance(0.2)
                prev_key = str(h.eval("require('testapi').get().state.playRow.key"))
                self.assertNotEqual(prev_key, before, "%s: radio START tap must switch to the previous station" % theme)
                s = self._st(h)
                self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
                self.assertEqual(self.bright(bl), "204")
                # Tap again: back to the station we came from.
                h.press("START"); h.advance(0.4); h.finish_load(); h.advance(0.2)
                self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), before)
                # Double-tap START: screen-off warning, no station switch, no tap action.
                cur = str(h.eval("require('testapi').get().state.playRow.key"))
                h.press("START"); h.press("START")
                s = self._st(h)
                self.assertTrue(s["radioDark"] and s["listenPending"], s)
                self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), cur,
                                 "radio START double-tap must not switch to the previous station")
                text = plain(h.screen)
                self.assertIn(RADIO_WARN, text)
                self.assertIn("START 上一台 · 双击熄屏", text)
                self.assertNotIn("没有上一台", text)
                h.press("B"); h.advance(0.2)
                self.assertEqual(self.bright(bl), "204")
                h.cleanup()

    def test_tv_start_still_switches_to_previous_channel_and_has_no_radio_dark(self):
        h = boot_tv(self, "modern")
        play(h)
        first = str(h.eval("require('testapi').get().state.playRow.key"))
        h.press("DOWN"); h.advance(0.5); h.finish_load(); h.advance(0.2)
        second = str(h.eval("require('testapi').get().state.playRow.key"))
        self.assertNotEqual(first, second)
        self.assertIn("START 上一台", plain(h.screen), "TV keeps the previous-channel chip")
        self.assertNotIn("双击熄屏", plain(h.screen), "TV chip must not gain radio's double-tap text")
        self.assertNotIn("长按熄屏", plain(h.screen), "TV chip must not gain any long-press text")
        self.assertTrue(bool(h.eval("require('testapi').get().state.prevPlay ~= nil")))
        h.press("START"); h.advance(0.2); h.finish_load(); h.advance(0.2)
        self.assertEqual(str(h.eval("require('testapi').get().state.playRow.key")), first,
                         "TV START must still toggle to the previous channel")
        s = self._st(h)
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"])
        self.assertNotIn(RADIO_WARN, plain(h.screen))
        self.assertNotIn(LISTEN_WARN, plain(h.screen))
        h.cleanup()

    def test_user_zap_and_switch_line_wake_and_restore_from_radio_dark(self):
        # Zap path: first DOWN wakes the peek, second DOWN schedules the channel change.
        h, bl = self._radio()
        before = str(h.eval("require('testapi').get().state.playRow.key"))
        self._start_dark(h)
        h.press("DOWN")
        self.assertEqual(self.bright(bl), "61", "first DOWN only wakes the dim peek")
        self.assertTrue(self._st(h)["listenPeek"])
        h.press("DOWN"); h.advance(0.5); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertTrue(s["playing"], s)
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
        self.assertEqual(self.bright(bl), "204", "a user zap wakes the screen to full brightness")
        self.assertIsNone(self.saved(h))
        self.assertNotEqual(str(h.eval("require('testapi').get().state.playRow.key")), before)
        h.advance(1.0)
        self.assertEqual(self.bright(bl), "204")
        self.assertFalse(self._st(h)["radioDark"])
        h.cleanup()
        # switch_line path (multi-address radio).
        h, bl = self._radio(playlist=MULTI_RADIO, source="radio-multi.m3u")
        self._start_dark(h)
        h.press("LEFT")  # wake peek
        self.assertEqual(self.bright(bl), "61")
        h.press("LEFT"); h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(int(h.eval("require('testapi').get().state.lineIdx")), 2)
        self.assertTrue(s["playing"])
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
        self.assertEqual(self.bright(bl), "204", "a user line switch wakes the screen to full brightness")
        self.assertIsNone(self.saved(h))
        h.cleanup()

    def test_automatic_eof_reconnect_and_failover_keep_radio_dark(self):
        # Same-line EOF reconnect: play_line -> apply_playback_options must keep screen-off state.
        h, bl = self._radio()
        self._start_dark(h)
        h.emit_end_file("eof"); h.advance(0.1)
        s = self._st(h)
        self.assertTrue(s["playing"] and s["radioDark"] and s["listenDark"] and not s["listenPending"], s)
        self.assertFalse(s["fail"])
        self.assertEqual(self.bright(bl), "0", "automatic EOF reconnect must not wake the radio screen")
        self.assertEqual(self.saved(h), "204")
        h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertTrue(s["radioDark"] and s["listenDark"])
        self.assertEqual(self.bright(bl), "0")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        h.cleanup()
        # Error failover to the next address: also stays dark.
        h, bl = self._radio(playlist=MULTI_RADIO, source="radio-multi.m3u")
        self._start_dark(h)
        h.emit_end_file("error"); h.advance(0.1)
        s = self._st(h)
        self.assertTrue(s["playing"] and s["radioDark"] and s["listenDark"], s)
        self.assertFalse(s["fail"])
        self.assertEqual(int(h.eval("require('testapi').get().state.lineIdx")), 2, "fixture: failover moved to address 2")
        self.assertEqual(self.bright(bl), "0", "automatic failover must not wake the radio screen")
        h.finish_load(); h.advance(0.2)
        self.assertTrue(self._st(h)["listenDark"])
        self.assertEqual(self.bright(bl), "0")
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        h.cleanup()

    def test_terminal_fail_list_clears_radio_dark_and_restores_screen(self):
        h, bl = self._radio()
        self._start_dark(h)
        h.execute("require('testapi').get().settings.auto_failover = false")
        h.execute("require('testapi').get().try_next_line('error')")
        s = self._st(h)
        self.assertTrue(s["fail"], "terminal fail_list screen expected")
        self.assertFalse(s["playing"])
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
        self.assertEqual(self.bright(bl), "204", "terminal failure must restore the full brightness")
        self.assertIsNone(self.saved(h))
        h.advance(1.2)
        self.assertEqual(self.bright(bl), "204")
        h.cleanup()

    def test_quit_clears_radio_dark_and_restores_backlight(self):
        h, bl = self._radio()
        self._start_dark(h)
        h.eval("require('testapi').get().Quit.quit_app('menu')")
        s = self._st(h)
        self.assertFalse(s["radioDark"], "quit must clear state.radioDark")
        self.assertEqual(self.bright(bl), "204", "quit restores the full brightness from radio dark")
        self.assertIsNone(self.saved(h))
        h.cleanup()

    def test_sleep_warning_in_radio_dark_wakes_dim_peek_without_fade_then_stop_restores(self):
        h, bl = self._radio(settings={"sleep_timer": "2"})
        h.press("START"); h.press("START"); h.advance(3.1)
        self.assertEqual(self.bright(bl), "0")
        self.assertTrue(self._st(h)["listenDark"])
        h.advance(57.0)  # t ~= 60.5: one-minute warning fires
        s = self._st(h)
        self.assertTrue(s["sleepWarn"], s)
        self.assertTrue(s["listenPeek"] and not s["listenDark"] and s["radioDark"], s)
        self.assertEqual(self.bright(bl), "61", "sleep warning in radio dark wakes the dim peek via listen_wake")
        self.assertFalse(s["sleepFade"], "no listen-only volume fade outside settings.listen_only")
        self.assertEqual(h.get_prop("volume"), 80)
        self.assertIn("即将停止 · 按任意键继续", plain(h.screen))
        h.advance(5.2)
        self.assertEqual(self.bright(bl), "0", "peek ends back into radio dark")
        self.assertTrue(self._st(h)["listenDark"])
        h.advance(56.0)  # sleep timer fires: stop restores and clears radioDark
        s = self._st(h)
        self.assertFalse(s["playing"]); self.assertFalse(s["radioDark"] or s["listenDark"] or s["listenPeek"], s)
        self.assertEqual(self.bright(bl), "204", "sleep-timer stop restores the screen")
        self.assertIsNone(self.saved(h))
        h.cleanup()

    def test_sleep_exit_from_radio_dark_restores_screen_and_clears_state(self):
        h, bl = self._radio(settings={"sleep_timer": "1", "sleep_end": "exit"})
        self._start_dark(h)
        self.assertEqual(self.bright(bl), "0")
        h.advance(60.0)  # sleep timer armed at play (~0.2 s) -> fires; exit path
        self.assertEqual(h.exits, 1, "sleep_end=exit must quit Tern TV")
        self.assertEqual(self.bright(bl), "204", "sleep exit restores the screen from radio dark")
        s = self._st(h)
        self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"] or s["listenPeek"], s)
        self.assertIsNone(self.saved(h))
        self.assertIn("sleep timer fired: exiting Tern TV", h.logs)
        h.cleanup()

    def test_radio_listen_only_start_is_previous_in_pending_dark_wake_and_peek(self):
        # AUDIT-11 Y3: radio + 只听模式 START = immediate 上一台 (like TV); the
        # listen-only warning/peek/dark cycle itself and radioDark stay unchanged.
        h, bl = self._radio(playlist=MULTI_RADIO, source="radio-multi.m3u", settings={"listen_only": "1"})
        play(h)  # 电台一, listen-only warning pending
        h.press("DOWN"); h.advance(0.5); h.finish_load(); h.advance(0.2)  # 电台二, prevPlay=电台一
        self.assertEqual(self._key(h), "电台二")
        s = self._st(h)
        self.assertTrue(s["listenPending"]); self.assertFalse(s["radioDark"])
        self.assertIn(LISTEN_WARN, plain(h.screen))
        self.assertNotIn(RADIO_WARN, plain(h.screen))
        # Pending warning: START is immediately previous (no 0.35 s tap timer, no radio screen-off).
        h.press("START"); h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(self._key(h), "电台一", "Y3: listen-only START must go to previous immediately")
        self.assertIsNone(h.eval("require('testapi').get().state.startHold"),
                          "Y3: listen-only START must not arm the double-tap timer")
        self.assertTrue(s["listenPending"]); self.assertFalse(s["radioDark"])
        self.assertIn(LISTEN_WARN, plain(h.screen)); self.assertNotIn(RADIO_WARN, plain(h.screen))
        self.assertEqual(self.bright(bl), "204")
        # Dark -> any key only wakes the peek -> START during the peek goes previous.
        h.advance(3.1)
        s = self._st(h)
        self.assertTrue(s["listenDark"]); self.assertFalse(s["radioDark"])
        self.assertEqual(self.bright(bl), "0")
        h.press("RIGHT")
        s = self._st(h)
        self.assertTrue(s["listenPeek"] and not s["listenDark"])
        self.assertEqual(self.bright(bl), "61")
        self.assertEqual(self._key(h), "电台一", "any-key wake itself must not switch station")
        h.press("START"); h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(self._key(h), "电台二", "Y3: START during listen-only peek must go to previous")
        self.assertTrue(s["listenPeek"] and not s["listenDark"], "listen-only peek persists; no radio screen-off")
        self.assertFalse(s["radioDark"]); self.assertEqual(self.bright(bl), "61")
        self.assertNotIn(RADIO_WARN, plain(h.screen))
        self.assertIsNone(h.eval("require('testapi').get().state.startHold"))
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        self.assertFalse(self._st(h)["radioDark"])
        h.cleanup()

    def test_radio_dark_is_cleared_by_stop_and_rearmable_next_play(self):
        h, bl = self._radio()
        self._start_dark(h)
        h.press("B"); h.advance(0.2)
        s = self._st(h)
        self.assertFalse(s["playing"]); self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"])
        self.assertEqual(self.bright(bl), "204")
        # Next playback starts in normal (bright) radio state; START arms a fresh one-shot cycle.
        h.press("A"); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertTrue(s["playing"]); self.assertFalse(s["radioDark"] or s["listenPending"] or s["listenDark"])
        self.assertEqual(self.bright(bl), "204")
        h.press("START"); h.press("START")
        self.assertTrue(self._st(h)["radioDark"] and self._st(h)["listenPending"])
        h.press("B"); h.advance(0.2)
        self.assertEqual(self.bright(bl), "204")
        self.assertFalse(self._st(h)["radioDark"])
        h.cleanup()


class TestAudit9Static(unittest.TestCase):
    def test_tv_lua_exactly_2400_lines_and_w4_wiring(self):
        src = (SRC / "tv.lua").read_text(encoding="utf-8")
        self.assertEqual(len(src.splitlines()), 2400, "tv.lua must stay exactly 2400 lines")
        self.assertIn("listenSeq = 0, listenPending = false, listenDark = false, listenPeek = false, radioDark = false, startHold = nil,", src)
        self.assertIn("state.listen_wake = Power.listen_wake; state.radio_screen_off = Power.radio_screen_off", src)
        self.assertIn('if k == "q" then if state.radioMode and state.radioDark then Power.radio_screen_off(); return true end; play_previous(); return true end', src)
        self.assertNotIn("state.radioMode and settings.listen_only", src, "AUDIT-11 Y3 removed the radio listen-only START no-op guard")
        self.assertIn('if k == "q" then mp.add_forced_key_binding("q", "tern_q", function() Power.start_key_event({ event = "press" }, key_handler) end) else mp.add_forced_key_binding(k, "tern_" .. k, function() key_handler(k) end) end', src)
        self.assertIn('function() Power.start_key_event({ event = "press" }, key_handler) end', src)
        self.assertNotIn("{ complex = true }", src, "X1 device-check redesign uses a simple q binding (press only)")
        self.assertIn("Ctx.render = render; Ctx.key_handler = key_handler", src)
        self.assertIn("local listen = state.playing and (settings.listen_only or state.radioDark == true)", src)
        self.assertIn("if state.radioDark then Power.listen_leave() end; play_line(r, li)", src)
        self.assertIn("state.zapStarting = true; if state.radioDark then Power.listen_leave() end", src)
        self.assertIn("Power = Power, MemTrim = MemTrim, Ctx = Ctx,", src)

    def test_overlays_w1_filter_w3_hints_and_w4_copy(self):
        src = (SRC / "overlays.lua").read_text(encoding="utf-8")
        self.assertIn("local function looks_like_file_or_url(t)", src)
        self.assertIn("local MEDIA_EXT = { mp3 = true, aac = true, aacp = true, m3u8 = true, m3u = true, pls = true,", src)
        self.assertIn("if media_title and t:find(\" - \", 1, true) == nil then return nil end", src)
        self.assertIn("local function radio_meta_candidate(raw, station, media_title)", src)
        self.assertIn("radio_meta_candidate(mt, station, true)", src)
        self.assertNotIn('items[#items + 1] = { "START", "熄屏" }', src, "X1 removed START from the bottom radio row")
        self.assertIn('items[#items + 1] = { "L2/R2", "音量" }\n      return items', src)
        self.assertIn('radio and "START 上一台 · 双击熄屏" or "START 上一台"', src)
        self.assertIn("local X, LIMIT = 20, 984", src)
        self.assertIn("local fs = 20", src)
        self.assertNotIn("radio and 18 or 20", src, "the 18 px retro radio hint branch must be gone")
        self.assertIn("local w, h = 780, 58", src, "X4 wake warning boxes widened on both themes")
        self.assertIn('{ "L2+R2 同按 静音", "" }', src)
        self.assertIn("local w, h = 780, 58", src)
        self.assertIn("RADIO_SCREEN_OFF_TEXT", src)

    def test_power_composite_predicate_and_helpers(self):
        src = (SRC / "power.lua").read_text(encoding="utf-8")
        self.assertIn("local function screen_off_enabled()", src)
        self.assertIn("return settings.listen_only or state.radioDark == true", src)
        self.assertIn("function api.radio_screen_off()", src)
        self.assertIn("if not (state.playing and state.radioMode and not state.stopping) then return false end", src)
        self.assertIn("function api.start_key_event(e, handle)", src)
        self.assertIn("mp.add_timeout(0.35, function()", src)
        self.assertIn("state.watchSeq == tap.watchSeq", src)
        self.assertIn("s.watchSeq == state.watchSeq", src)
        self.assertIn("api.radio_screen_off()", src)
        self.assertIn("not settings.listen_only", src)
        self.assertIn("state.radioDark = false", src)
        self.assertIn("if not screen_off_enabled() then", src)
        self.assertIn("if state.playing and screen_off_enabled() and state.listenDark then", src)
        self.assertNotIn("io.popen", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
