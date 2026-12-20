# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent AUDIT-8 regression tests (radio follow-up).

These tests exercise the real Lua modules through the off-device harness only:
  * V2 - media-title/filename file-name classes must not become now-playing;
         a real "Artist - Track" media-title still is accepted.
  * V7 - invalid-UTF-8 ICY metadata / media-title falls back to waiting; valid
         Chinese and 4-byte emoji are accepted; invalid UTF-8 is logged once.
  * V8 - radio playback uses vid=no while TV playback keeps vid=auto.
  * V1 - a stored LF fixture converted to CRLF in-test still parses as 3 entries.
No network or device access is used.  No app code is modified.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, _data_parser, plain  # noqa: E402

ACCEPTANCE_PATH = ROOT / "radio-acceptance.m3u"
ACCEPTANCE = ACCEPTANCE_PATH.read_text(encoding="utf-8")
RADIO_SOURCE = "radio-acceptance.m3u"
FIXTURE_DIR = HERE / "fixtures" / "radio"
FIXTURE_M3U = FIXTURE_DIR / "radio-browser-m3u-limit3.m3u"

ACCEPT_STATION = "REPLAY NEWS 中文 · MP3"
ACCEPT_URL = "https://replaynewszh.ice.infomaniak.ch/replaynewszh-128.mp3"
WAITING = "等待曲目信息…"
LIVE = "电台直播"

# AUDIT-8 V2: every class of file name mpv's media-title may fall back to.
FILENAME_TITLES = (
    "index.m3u8",
    "playlist.m3u8",
    "hxfh.m3u8",
    "bbc_world_service-audio=96000.norewind.m3u8",
    "replaynewszh-128.mp3",
    "play.mp3",
    "stream.opus",
    "aac-320",
    "Service01",
)

# AUDIT-8 V7 byte sequences: GBK text, lone 0xFF, truncated 3-byte sequence,
# overlong form, UTF-16 surrogate, and a code point beyond U+10FFFF.
INVALID_UTF8 = (
    ("gbk", b"\xc4\xe3\xba\xc3"),
    ("lone_ff", b"\xff"),
    ("truncated_e4b8", b"\xe4\xb8"),
    ("overlong_c0af", b"\xc0\xaf"),
    ("surrogate_eda080", b"\xed\xa0\x80"),
    ("above_u10ffff_f4908080", b"\xf4\x90\x80\x80"),
)
VALID_CJK = "周杰伦 - 晴天"
VALID_EMOJI = "🎵 周杰伦 - 晴天"


def _boot_radio(case):
    return case.boot(ACCEPTANCE, settings=dict(FAST), source_name=RADIO_SOURCE)


def _play(h):
    h.press("A")
    h.finish_load()
    h.advance(0.2)


def _char_call(raw):
    return "string.char(" + ",".join(str(b) for b in raw) + ")"


def _set_metadata_raw(h, key, raw):
    """Set mpv metadata to one raw-byte string value (as an ICY title arrives)."""
    h.execute("__H.set_property('metadata', { [%s] = %s })" % (json.dumps(key), _char_call(raw)))


def _set_media_title_raw(h, raw):
    h.execute("__H.set_property('media-title', %s)" % _char_call(raw))


def _now_playing_line(text):
    """The visible now-playing line (the text right after the 正在播放 label)."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if "正在播放" not in lines:
        return None
    i = lines.index("正在播放")
    return lines[i + 1] if i + 1 < len(lines) else None


def _assert_waiting(case, h, where=""):
    text = plain(h.screen)
    case.assertIn(WAITING, text, "waiting title missing %s" % where)
    case.assertIn(LIVE, text, "电台直播 missing %s" % where)
    case.assertEqual(text.count(WAITING), 1, "waiting title count %s" % where)
    case.assertEqual(text.count(LIVE), 1, "电台直播 count %s" % where)
    case.assertEqual(_now_playing_line(text), WAITING,
                     "the now-playing line must be the waiting placeholder %s: %r" % (where, _now_playing_line(text)))
    case.assertNotIn("\ufffd", text, "replacement character on screen %s" % where)
    case.assertEqual(text.count(ACCEPT_STATION), 1,
                     "station name must appear only as the station title %s" % where)
    return text


class TestAudit8V2FilenameTitles(AuditTestCase):
    def test_media_title_and_filename_file_names_never_become_now_playing(self):
        h = _boot_radio(self)
        _play(h)
        self.assertIn(WAITING, plain(h.screen), "fresh radio playback should start at the waiting state")
        self.assertEqual(h.get_prop("vid"), "no", "radio playback must disable video (vid=no)")

        for junk in FILENAME_TITLES:
            with self.subTest(media_title=junk):
                h.set_prop("metadata", h._to_lua({}))
                h.set_prop("filename", junk)
                h.set_prop("media-title", junk)
                h.advance(1.05)
                self.assertEqual(h.get_prop("filename"), junk)
                self.assertEqual(h.get_prop("media-title"), junk)
                text = _assert_waiting(self, h, "for filename-class media-title %r" % junk)
                self.assertNotIn(junk, text, "file name must never be shown as the song: %r" % junk)

        # A genuine Artist - Track media-title remains accepted after the junk cases.
        h.set_prop("metadata", h._to_lua({}))
        h.set_prop("filename", "index.m3u8")
        h.set_prop("media-title", "Artist - Track")
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn("Artist - Track", text, "a clean Artist - Track media-title must still be shown")
        self.assertEqual(_now_playing_line(text), "Artist - Track")
        self.assertNotIn(WAITING, text)
        self.assertNotIn(LIVE, text, "电台直播 belongs only to the waiting state")
        self.assertEqual(text.count(ACCEPT_STATION), 1)


class TestAudit8V7Utf8(AuditTestCase):
    def test_util_is_valid_utf8_rejects_audit_sequences_and_accepts_cjk_emoji(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)

        def valid(raw):
            return bool(h.execute("return require('util').is_valid_utf8(%s)" % _char_call(raw)))

        for label, raw in INVALID_UTF8:
            self.assertFalse(valid(raw), "is_valid_utf8 must reject %s (%r)" % (label, raw))
        self.assertTrue(valid(VALID_CJK.encode("utf-8")), "valid Chinese UTF-8 must pass")
        self.assertTrue(valid(VALID_EMOJI.encode("utf-8")), "4-byte emoji UTF-8 must pass")
        self.assertTrue(valid(b"Artist - Track"))
        self.assertTrue(valid(b""), "the empty string is valid UTF-8")

    def test_invalid_utf8_metadata_and_media_title_wait_and_log_once(self):
        h = _boot_radio(self)
        _play(h)
        self.assertEqual(h.logs.count("radio metadata: invalid UTF-8 ignored for station"), 0,
                         "no invalid-UTF-8 log before any bad title arrives")

        # Every metadata key x every invalid byte pattern: waiting screen, no mojibake.
        for key in ("icy-title", "StreamTitle", "title"):
            for label, raw in INVALID_UTF8:
                with self.subTest(source="metadata", key=key, bad=label):
                    _set_metadata_raw(h, key, raw)
                    h.advance(1.05)
                    text = _assert_waiting(self, h, "for metadata %s=%s" % (key, label))
                    self.assertNotIn(raw.decode("latin-1"), text,
                                     "invalid bytes must not leak onto the radio screen")
        self.assertEqual(h.logs.count("radio metadata: invalid UTF-8 ignored for station"), 1,
                         "invalid UTF-8 must be logged once per station, not once per 1 Hz redraw")

        # Valid UTF-8 Chinese / 4-byte emoji metadata is accepted.
        h.set_prop("metadata", h._to_lua({"icy-title": VALID_CJK}))
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(VALID_CJK, text)
        self.assertEqual(_now_playing_line(text), VALID_CJK)
        self.assertNotIn(WAITING, text)
        self.assertNotIn(LIVE, text)

        h.set_prop("metadata", h._to_lua({"title": VALID_EMOJI}))
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(VALID_EMOJI, text)
        self.assertEqual(_now_playing_line(text), VALID_EMOJI)
        self.assertNotIn(WAITING, text)
        self.assertNotIn(LIVE, text)

        # Invalid raw bytes arriving through media-title as well.
        h.set_prop("metadata", h._to_lua({}))
        for label, raw in INVALID_UTF8:
            with self.subTest(source="media-title", bad=label):
                _set_media_title_raw(h, raw)
                h.advance(1.05)
                text = _assert_waiting(self, h, "for media-title %s" % label)
                self.assertNotIn(raw.decode("latin-1"), text)

        # Valid Chinese / emoji media-title still accepted (with the clean - form).
        for title in (VALID_CJK, VALID_EMOJI):
            h.set_prop("metadata", h._to_lua({}))
            h.set_prop("media-title", title)
            h.advance(1.05)
            text = plain(h.screen)
            self.assertIn(title, text)
            self.assertEqual(_now_playing_line(text), title)
            self.assertNotIn(WAITING, text)
            self.assertNotIn(LIVE, text)

        self.assertEqual(h.logs.count("radio metadata: invalid UTF-8 ignored for station"), 1,
                         "one invalid-UTF-8 log per station across metadata and media-title")
        self.assertIn(ACCEPT_STATION, h.logs, "the log should name the station")
        self.assertEqual(h.get_prop("vid"), "no")


class TestAudit8V8RadioVideo(AuditTestCase):
    def test_radio_playback_sets_vid_no_and_tv_playback_autos_video(self):
        h = _boot_radio(self)
        self.assertTrue(bool(h.eval("require('testapi').get().state.radioMode")))
        h.press("A")
        h.finish_load()
        h.advance(0.2)
        self.assertEqual(h.get_prop("vid"), "no", "radio playback must set mpv vid=no")
        self.assertTrue(bool(h.eval("require('testapi').get().state.playing")))

        tv = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.assertFalse(bool(tv.eval("require('testapi').get().state.radioMode")))
        tv.press("A")
        tv.finish_load()
        tv.advance(0.2)
        self.assertEqual(tv.get_prop("vid"), "auto", "TV playback must keep mpv vid=auto")
        self.assertTrue(bool(tv.eval("require('testapi').get().state.playing")))


class TestAudit8V1CrlfFixture(AuditTestCase):
    def test_lf_fixture_converted_to_crlf_in_test_still_parses_three_entries(self):
        raw = FIXTURE_M3U.read_bytes()
        self.assertNotIn(b"\r", raw, "the stored fixture must be LF-only after the V1 fix")
        text = raw.decode("utf-8")
        crlf = text.replace("\r\n", "\n").replace("\n", "\r\n")
        self.assertEqual(crlf.count("\r\n"), text.count("\n"), "the in-test conversion must create one CRLF per LF")
        self.assertGreater(crlf.count("\r\n"), 10, "the CRLF conversion must be non-trivial")
        self.assertNotIn("\r\n", text)

        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        lf_channels = lua_to_py(_data_parser(h, "parsePlaylist")(text))
        channels = lua_to_py(_data_parser(h, "parsePlaylist")(crlf))
        self.assertEqual(len(channels), 3, "CRLF-converted fixture must parse as 3 entries")
        self.assertEqual([c["name"] for c in channels],
                         ["Blasmusikradio mit Bernd", "Hard Rock Radio FM", "psyradio * fm - progressive"])
        self.assertEqual([c["url"] for c in channels],
                         ["https://stream.laut.fm/blasmusikradio_mit_bernd",
                          "http://67.249.184.45:8015/listen.pls",
                          "http://streamer.psyradio.org:8010/;listen.mp3"])
        self.assertEqual([c["name"] for c in channels], [c["name"] for c in lf_channels])
        self.assertEqual([c["url"] for c in channels], [c["url"] for c in lf_channels])
        for c in channels:
            self.assertNotIn("\r", c["name"] + c["url"], "parser must trim CR from CRLF lines")

        # No stored fixture may carry CRLF: the conversion is in-test only.
        for f in FIXTURE_DIR.iterdir():
            if f.is_file():
                self.assertNotIn(b"\r\n", f.read_bytes(), "stored fixture has CRLF: " + f.name)


class TestAudit8Hygiene(AuditTestCase):
    def test_python_repr_metadata_string_is_not_parsed_as_a_title(self):
        # AUDIT-8 hygiene: the old fallback parsed Python repr strings when mpv
        # metadata was not a Lua table.  A plain string must now simply be ignored.
        h = _boot_radio(self)
        _play(h)
        h.set_prop("metadata", "{'icy-title': 'Repr Song'}")
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(WAITING, text)
        self.assertIn(LIVE, text)
        self.assertNotIn("Repr Song", text)
        self.assertNotIn("icy-title", text)

    def test_about_whats_new_cached_per_about_visit(self):
        # AUDIT-8 hygiene: the overview row and both footers must not call
        # SelfUpdate.whats_new() (JSON reads) on every 1 Hz redraw.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.execute(r'''
local A = require('about')
local calls = 0
local ctx = { state = {}, settings = {}, SelfUpdate = { whats_new = function()
  calls = calls + 1
  return { notes = { 'note one' } }
end } }
A.open(ctx)
local w1 = A.whats_new(ctx)
local w2 = A.whats_new(ctx)
local after_two = calls
A.close(ctx); A.open(ctx)
local w3 = A.whats_new(ctx)
return { after_two = after_two, after_reopen = calls,
         w1 = w1 ~= nil, w2 = w2 ~= nil, w3 = w3 ~= nil }
'''))
        self.assertEqual(out["after_two"], 1, "whats_new must be cached across redraws")
        self.assertEqual(out["after_reopen"], 2, "a fresh About visit should reload once")
        self.assertTrue(out["w1"] and out["w2"] and out["w3"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
