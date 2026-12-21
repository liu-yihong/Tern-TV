# SPDX-License-Identifier: GPL-3.0-or-later
r"""Radio mode UI (AUDIT-7 follow-up): dedicated audio listening screen + radio wording.

Covers modern and retro:
  * full-screen listening screen: Tern TV · 电台 / ● ON AIR / 正在收听 /
    large station name / 正在播放 + now-playing metadata (icy-title,
    StreamTitle='…', title, case-insensitive; media-title fallback only when
    clean) / 等待曲目信息… + 电台直播 fallback; URLs and the station name are
    never shown as the track; 1 Hz redraw picks metadata up.
  * radio play hints (换台, 暂停/继续, 收藏, 返回列表, 信息/隐藏, L2/R2 音量;
    line-switch hint 换地址 only for rows with more than one address), compact
    modern hint row, retro 20 px hint row; all items shown; TV hints unchanged.
    AUDIT-10 X1: START lives in the top-centre chip (radio: "START 上一台 ·
    双击熄屏", always shown while hints are on; TV chip "START 上一台" only
    when a previous channel exists). AUDIT-10 X4: radio info card adds the
    "L2+R2 同按 静音" row; normal radio screens/bottom hints still omit it.
  * connecting / buffering cards: station + 正在连接, 已等待…/地址 n/m (no 线路),
    B 返回列表 and 换下一个地址 / 现在换地址 only with multiple addresses; TV
    cards unchanged; TV-only banner is suppressed in radio mode.
  * info card: 音频 / 网速 / 缓冲 + L2+R2 同按 静音 in a smaller box (电台信息); TV 7-row
    播放信息 card unchanged.
  * list wording: header right 电台 · …; empty fav/recent/group use 电台;
    footer A 收听; side panel N 个播放地址; TV wording unchanged.
  * paused/listen/sleep/playMsg/volume-mute overlays still work on top.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_radio_mode_ui -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines, m3u  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402

ROOT = HERE.parent
ACCEPTANCE = (ROOT / "radio-acceptance.m3u").read_text(encoding="utf-8")
RADIO_SOURCE = "radio-acceptance.m3u"
RETRO = ("dos386", "amber", "green", "mono")

MULTI_RADIO = m3u([
    ("电台一", "电台分组", ["http://example.test/r1.mp3", "http://example.test/r2.mp3"]),
    ("电台二", "电台分组", "http://example.test/r3.mp3"),
])
SINGLE_RADIO = m3u([("电台一", "电台分组", "http://example.test/r1.mp3")])

ACCEPT_STATION = "REPLAY NEWS 中文 · MP3"
ACCEPT_URL = "https://replaynewszh.ice.infomaniak.ch/replaynewszh-128.mp3"
WAITING = "等待曲目信息…"


def boot_radio(case, theme="modern", playlist=ACCEPTANCE, source_name=RADIO_SOURCE, **kw):
    settings = dict(FAST, theme=theme)
    settings.update(kw.pop("settings", {}))
    if theme != "modern":
        kw.setdefault("preload_script", BITMAP_RECORDER)
    return case.boot(playlist, settings=settings, source_name=source_name, **kw)


def boot_tv(case, theme="modern", playlist=DEFAULT_PLAYLIST):
    kw = {"settings": dict(FAST, theme=theme)}
    if theme != "modern":
        kw["preload_script"] = BITMAP_RECORDER
    return case.boot(playlist, **kw)


def play(h, load=True, advance=0.2):
    h.press("A")
    if load:
        h.finish_load()
        h.advance(advance)


def footer_pairs(h):
    """(key, value) pairs of the modern bottom footer/hints at y>=700."""
    items = [l["text"] for l in ass_lines(h.screen) if l.get("pos") and l["pos"][1] >= 700]
    return [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]


def redraw_retro(h):
    reset_bitmap_texts(h)
    h.eval("(function() require('testapi').get().render() end)()")
    return bitmap_texts(h)


def set_meta(h, meta, advance=1.05):
    h.set_prop("metadata", h._to_lua(meta))
    if advance:
        h.advance(advance)


def compact(text):
    return re.sub(r"\s+", "", text)


def stats_box_height(h, x=598):
    """Height of the info-card outer box at x=598 (TV) or x=24 (radio)."""
    shapes = [s for s in ass_items(h.screen) if s["shape"] and s["x0"] == x and s["y1"] - s["y0"] > 100]
    return max(int(s["y1"] - s["y0"]) for s in shapes) if shapes else None


# ================================================================ radio list ===
class TestRadioListWording(AuditTestCase):
    def test_radio_acceptance_header_counts_side_panel_and_footer_modern(self):
        h = boot_radio(self, "modern")
        api = test_api(h)
        self.assertTrue(bool(api.state.radioMode), "radio-acceptance.m3u must enter radio mode")
        self.assertEqual(len(lua_to_py(h.eval("require('testapi').get().get_channels()"))), 23,
                         "acceptance corpus must load all 23 entries")
        self.assertEqual(int(h.eval("(function() local api=require('testapi').get(); return #api.ModernUI.group_tabs() end)()")), 9,
                         "acceptance corpus must expose 9 groups")
        text = plain(h.screen)
        self.assertIn("电台 · 第 1 / 9 组", text, "radio list header right must be prefixed 电台 ·")
        self.assertIn("1 个播放地址", text, "radio side panel must say 个播放地址")
        self.assertNotIn("条线路", text, "radio list must not use TV 条线路 wording")
        pairs = footer_pairs(h)
        self.assertIn(("A", "收听"), pairs, "radio list footer must be A 收听")
        self.assertNotIn(("A", "播放"), pairs)
        self.assertEqual([p[0] for p in pairs], ["A", "X", "Y", "←→", "L1/R1", "SELECT", "START"])
        h.cleanup()

    def test_radio_empty_states_modern_use_station_wording(self):
        h = boot_radio(self, "modern")
        h.press("LEFT", 2)  # content group -> 最近 -> 收藏
        text = plain(h.screen)
        self.assertIn("电台 · 收藏", text)
        self.assertIn("还没有收藏。在电台上按 Y 即可收藏。", text)
        self.assertNotIn("频道上按 Y", text)
        h.press("RIGHT")  # 最近
        text = plain(h.screen)
        self.assertIn("电台 · 最近", text)
        self.assertIn("还没有播放记录。听过的电台会出现在这里。", text)
        self.assertNotIn("看过的频道", text)
        h.eval("(function() local api=require('testapi').get(); api.state.tab='空组'; api.render() end)()")
        text = plain(h.screen)
        self.assertIn("这个分组没有电台。", text)
        self.assertNotIn("这个分组没有频道", text)
        h.cleanup()

    def test_radio_list_wording_retro_all_themes(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = boot_radio(self, theme)
                texts = redraw_retro(h)
                joined = "\n".join(texts)
                self.assertIn("电台 · 第 1 / 9 组", joined, "%s: radio retro header prefix missing" % theme)
                self.assertTrue(any(t.startswith("A 收听 X 地址 Y 收藏") for t in texts),
                                "%s: retro footer must start A 收听: %r" % (theme, texts[-6:]))
                self.assertFalse(any(t.startswith("A 播放") for t in texts), "%s: old A 播放 footer" % theme)
                self.assertIn("1 个播放地址", joined)
                self.assertNotIn("条线路", joined)
                reset_bitmap_texts(h)
                h.press("LEFT", 2)
                fav = "\n".join(bitmap_texts(h))
                self.assertIn("电台 · 收藏", fav)
                self.assertIn("还没有收藏。在电台上按 Y 即可收藏。", fav)
                reset_bitmap_texts(h)
                h.press("RIGHT")
                recent = "\n".join(bitmap_texts(h))
                self.assertIn("电台 · 最近", recent)
                self.assertIn("还没有播放记录。听过的电台会出现在这里。", recent)
                reset_bitmap_texts(h)
                h.eval("(function() local api=require('testapi').get(); api.state.tab='空组'; api.render() end)()")
                group = "\n".join(bitmap_texts(h))
                self.assertIn("这个分组没有电台。", group)
                self.assertNotIn("这个分组没有频道", group)
                h.cleanup()

    def test_tv_list_wording_is_unchanged(self):
        h = boot_tv(self, "modern")
        text = plain(h.screen)
        self.assertNotIn("电台", text)
        self.assertIn("第 1 / 2 组", text)
        self.assertIn("1 条线路", text)
        self.assertNotIn("个播放地址", text)
        pairs = footer_pairs(h)
        self.assertIn(("A", "播放"), pairs)
        self.assertNotIn(("A", "收听"), pairs)
        h.press("LEFT", 2)
        self.assertIn("还没有收藏。在频道上按 Y 即可收藏。", plain(h.screen))
        h.press("RIGHT")
        self.assertIn("还没有播放记录。看过的频道会出现在这里。", plain(h.screen))
        h.eval("(function() local api=require('testapi').get(); api.state.tab='空组'; api.render() end)()")
        self.assertIn("这个分组没有频道。", plain(h.screen))
        h.cleanup()


# =========================================================== modern radio =====
class TestRadioPlayingModern(AuditTestCase):
    def _play(self, playlist=ACCEPTANCE, source_name=RADIO_SOURCE):
        h = boot_radio(self, "modern", playlist=playlist, source_name=source_name)
        play(h)
        return h

    def test_listening_screen_station_mark_on_air_waiting_and_no_url(self):
        h = self._play()
        api = test_api(h)
        self.assertTrue(bool(api.state.playing))
        text = plain(h.screen)
        for needle in ("Tern TV · 电台", "● ON AIR", "正在收听", ACCEPT_STATION, "正在播放", WAITING, "电台直播"):
            self.assertIn(needle, text, "radio listening screen missing %r" % needle)
        self.assertNotIn(ACCEPT_URL, text, "station URL must never be shown")
        self.assertNotIn(ACCEPT_URL, h.screen)
        self.assertNotIn("线路", text, "TV-only 线路 banner/card wording leaked into radio")
        # Typography: top mark 30, ON AIR 28, station name 64, now-playing 40.
        items = ass_lines(h.screen)
        station = [l for l in items if l["text"] == ACCEPT_STATION]
        self.assertTrue(station, "station name line missing")
        self.assertIn("\\fs64", station[0]["raw"], "station name must be the large listening-screen title")
        mark = [l for l in items if l["text"] == "Tern TV · 电台"]
        self.assertTrue(mark and "\\fs30" in mark[0]["raw"])
        onair = [l for l in items if l["text"] == "● ON AIR"]
        self.assertTrue(onair and "\\fs28" in onair[0]["raw"])
        wait = [l for l in items if l["text"] == WAITING]
        self.assertTrue(wait and "\\fs40" in wait[0]["raw"], "now-playing line must be the 40 px line")
        # Hints: radio set, line-switch hint only with multiple addresses.
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [
            ("↑↓ L1/R1", "换台"), ("A", "暂停"), ("Y", "收藏"), ("B", "返回列表"),
            ("SELECT", "信息"), ("L2/R2", "音量"),
        ])
        self.assertNotIn("换线", text)
        self.assertNotIn("换地址", text, "single-address station must not show a line-switch hint")
        self.assertNotIn("同按 静音", text, "radio bottom hints drop the chord label; the info card shows it")
        self.assertIn("START 上一台 · 双击熄屏", text, "radio chip must explain both tap and double-tap")
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 6)
        self.assertEqual(int(last.get("requested", 0)), 6)
        self.assertEqual(float(last.get("width", 0)), 984, "modern hints use 8 px inner padding (20..1004)")
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
        h.cleanup()

    def test_modern_metadata_sources_case_insensitive_cleanup_and_fallback(self):
        h = self._play()

        def lines():
            return plain(h.screen).splitlines()

        # 1. icy-title (Lua metadata table; production has no Python-repr path)
        set_meta(h, {"icy-title": "Artist X - Song Y"})
        self.assertIn("Artist X - Song Y", lines(), "icy-title must reach the now-playing line")
        self.assertNotIn(WAITING, "\n".join(lines()))
        self.assertNotIn("电台直播", "\n".join(lines()), "waiting-only subline should hide once a track is known")
        self.assertNotIn(ACCEPT_URL, h.screen)

        # 2. case-insensitive key on a Lua metadata table (Icy-Title)
        set_meta(h, {"Icy-Title": "Mixed Case Song"})
        self.assertIn("Mixed Case Song", lines())

        # 3. StreamTitle='…' value cleaned of wrapper + quotes + semicolon
        set_meta(h, {"StreamTitle": "StreamTitle='Radio Song';"})
        text = "\n".join(lines())
        self.assertIn("Radio Song", text)
        self.assertNotIn("StreamTitle", text)

        # 4. title key (any casing) also counts
        set_meta(h, {"TITLE": "Upper Title Song"})
        self.assertIn("Upper Title Song", lines())

        # 4b. metadata values get the same junk guard: title= often mirrors
        # the station name or "Unknown"/a file name; never show those as a song.
        for junk in ("Unknown", "N/A", "REPLAY NEWS 中文",
                     "replaynewszh-128.mp3", "http://example.test/live.mp3"):
            set_meta(h, {"title": junk})
            text = "\n".join(lines())
            self.assertIn(WAITING, text, "junk metadata title must fall back to waiting: %r" % junk)
            self.assertIn("电台直播", text)
            self.assertNotIn("http://example.test/live.mp3", text)

        # 5. media-title fallback only for a clean "Artist - Title" (not the
        # station name, URL, filename, query-ish string, "Unknown", etc.)
        set_meta(h, {})
        h.set_prop("media-title", "Fallback Artist - Song")
        h.advance(1.05)
        self.assertIn("Fallback Artist - Song", lines())
        for junk in ("https://example.test/live.mp3", "replaynewszh-128.mp3", "play.mp3",
                     "fip-hifi.aac?id=radiofrance", "Unknown", "Dance Wave!",
                     "stream.opus?aggregator=web", "mellow-flac", "index.m3u8", "radio1"):
            h.set_prop("media-title", junk)
            h.advance(1.05)
            text = "\n".join(lines())
            self.assertIn(WAITING, text, "junk media-title must not be shown as the track: %s" % junk)
            self.assertNotIn(junk, text)
            self.assertIn("电台直播", text)
        h.set_prop("media-title", ACCEPT_STATION)
        h.advance(1.05)
        text = "\n".join(lines())
        self.assertIn(WAITING, text, "media-title equal to the station name must not be used as the track")
        self.assertEqual(text.count(ACCEPT_STATION), 1, "station name must appear only as the station title")
        # 6. Station-specific junk observed on device: Dance Wave!'s metadata
        # title= is the station's own base name.  It must not be shown as a song.
        h2 = self.boot(m3u([("Dance Wave! · Ogg Vorbis", "验收·Ogg Vorbis", "http://example.test/d.ogg")]),
                       settings=FAST, source_name="radio-dance.m3u")
        play(h2)
        h2.set_prop("metadata", h2._to_lua({"title": "Dance Wave!"}))
        h2.advance(1.05)
        text2 = plain(h2.screen)
        self.assertIn(WAITING, text2, "metadata title equal to the station base name must be ignored")
        self.assertIn("电台直播", text2)
        h2.cleanup()
        h.cleanup()

    def test_modern_metadata_updates_on_the_one_hz_redraw(self):
        h = self._play()
        self.assertIn(WAITING, plain(h.screen))
        h.set_prop("metadata", h._to_lua({"icy-title": "Tick Song"}))
        h.advance(0.5)
        self.assertNotIn("Tick Song", plain(h.screen), "metadata should arrive with the 1 Hz redraw")
        h.advance(0.6)
        self.assertIn("Tick Song", plain(h.screen), "1 Hz redraw must update the now-playing line")
        h.cleanup()

    def test_modern_radio_hints_add_swap_address_only_for_multi_address_rows(self):
        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        list_text = plain(h.screen)
        self.assertIn("2 个地址", list_text, "radio multi-address row count must say 个地址, not 线路")
        self.assertNotIn("2 线路", list_text)
        play(h)
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [
            ("↑↓ L1/R1", "换台"), ("←→ X", "换地址"), ("A", "暂停"), ("Y", "收藏"),
            ("B", "返回列表"), ("SELECT", "信息"), ("L2/R2", "音量"),
        ])
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 7, "all 7 multi-address radio hints must fit: %r" % (last,))
        self.assertEqual(int(last.get("requested", 0)), 7)
        self.assertEqual(float(last.get("width", 0)), 984)
        self.assertIn("START 上一台 · 双击熄屏", plain(h.screen))
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)),
                             "compact radio hint row must fit 1000 px")
        text = plain(h.screen)
        self.assertNotIn("换线", text)
        self.assertNotIn("换下一条线路", text)
        h.cleanup()

    def test_modern_radio_stats_card_has_only_audio_rows_and_smaller_box(self):
        h = self._play()
        h.press("SELECT")  # hints -> hints + info
        api = test_api(h)
        self.assertTrue(bool(api.state.stats))
        text = plain(h.screen)
        for label in ("电台信息", "音频", "网速", "缓冲", "L2+R2 同按 静音"):
            self.assertIn(label, text, "radio info card missing %r" % label)
        chord = [l for l in ass_lines(h.screen) if l["text"] == "L2+R2 同按 静音"]
        self.assertTrue(chord, "radio info card must list the mute chord (AUDIT-10 X4)")
        self.assertGreater(chord[0]["pos"][1], 642, "mute chord row must be below the 3 audio rows")
        self.assertLessEqual(chord[0]["pos"][1], 694, "mute chord row must stay inside the card/hint panel gap")
        for tv_only in ("画面", "视频", "丢帧", "音画同步"):
            self.assertNotIn(tv_only, text, "TV-only stats row %r leaked into radio" % tv_only)
        self.assertIn(ACCEPT_STATION, text, "the radio screen stays behind the info card")
        self.assertIn("● ON AIR", text, "info card must not cover the ON AIR mark")
        self.assertIn(("SELECT", "隐藏"), footer_pairs(h), "with info shown SELECT must offer 隐藏")
        height = stats_box_height(h, x=24)
        self.assertEqual(height, 176, "radio info box should be the shorter 176 px card, got %r" % height)
        h.cleanup()

    def test_modern_radio_connecting_card_single_and_multi_address(self):
        # Single address: no 线路/1/1, just 已等待 N 秒（最多 10 秒）.
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        h.press("A"); h.advance(0.5)
        text = plain(h.screen)
        self.assertIn("正在连接 电台一", text)
        self.assertRegex(text, r"已等待 \d+ 秒（最多 10 秒）")
        self.assertNotIn("线路", text)
        self.assertNotIn("地址 1/1", text)
        self.assertNotIn("换下一个地址", text)
        self.assertNotIn("换下一条线路", text)
        self.assertIn("B", text.splitlines())
        # the card hint must be B 返回列表
        hint_lines = [l["text"] for l in ass_lines(h.screen) if l.get("pos") and 400 <= l["pos"][1] <= 460]
        self.assertIn("返回列表", hint_lines)
        h.cleanup()

        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        h.press("A"); h.advance(0.5)
        text = plain(h.screen)
        self.assertIn("正在连接 电台一", text)
        self.assertRegex(text, r"地址 1/2，已等待 \d+ 秒（最多 10 秒）")
        self.assertIn("换下一个地址", text)
        self.assertNotIn("线路", text, "multi-address radio connecting card must say 地址, not 线路")
        self.assertNotIn("换下一条线路", text)
        self.assertNotIn("线路 1/2", text)
        h.cleanup()

    def test_modern_radio_buffering_card_single_and_multi_address(self):
        h = boot_radio(self, "modern", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        play(h)
        h.set_prop("paused-for-cache", True)
        h.advance(1.1)
        text = plain(h.screen)
        # AUDIT-8 V4: single-address radio stays in place: ● 缓冲中 + flat bars,
        # no centered buffering card covering the station.
        self.assertIn("● 缓冲中", text)
        self.assertNotIn("● ON AIR", text)
        self.assertIn("电台一", text)
        self.assertNotIn("网络较慢，正在缓冲", text, "single-address radio buffering must not show a card")
        self.assertNotIn("正在等待信号恢复", text)
        self.assertNotIn("线路", text)
        self.assertNotIn("换线", text)
        self.assertNotIn("换地址", text)
        self.assertNotIn("自动换到", text)
        self.assertIn(("B", "返回列表"), footer_pairs(h))
        h.cleanup()

        h = boot_radio(self, "modern", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        play(h)
        h.set_prop("paused-for-cache", True)
        h.advance(1.1)
        text = plain(h.screen)
        self.assertIn("● 缓冲中", text)
        self.assertIn("网络较慢，正在缓冲", text)
        m = re.search(r"(\d+) 秒后自动换到地址 2", text)
        self.assertTrue(m, "multi-address radio buffering must count down to the next 地址: %r" % text[:600])
        self.assertIn("现在换地址", text)
        self.assertNotIn("线路", text)
        self.assertNotIn("换线", text)
        self.assertNotIn("现在换线", text)
        h.cleanup()

    def test_modern_radio_paused_warnings_message_and_volume_mute_stay_on_top(self):
        h = self._play()
        api = test_api(h)
        # AUDIT-8 V4: paused is in place (Ⅱ 已暂停 replaces ● ON AIR), no card.
        h.press("A")
        self.assertTrue(bool(api.state.paused))
        text = plain(h.screen)
        self.assertIn("Ⅱ 已暂停", text)
        self.assertNotIn("● ON AIR", text)
        self.assertIn("继续", text)
        self.assertIn(ACCEPT_STATION, text, "paused state must not cover the station name")
        self.assertIn(("A", "继续"), footer_pairs(h), "paused radio hints must say A 继续")
        h.press("A")
        self.assertFalse(bool(api.state.paused))
        self.assertIn(("A", "暂停"), footer_pairs(h), "resumed radio hints must say A 暂停")
        self.assertIn("● ON AIR", plain(h.screen))
        # one-minute sleep warning and listen-only warning
        api.state.sleepWarn = True
        api.draw_play_overlay()
        text = plain(h.screen)
        self.assertIn("即将停止 · 按任意键继续", text)
        self.assertIn(ACCEPT_STATION, text)
        api.state.sleepWarn = False
        api.state.listenPending = True
        api.draw_play_overlay()
        text = plain(h.screen)
        self.assertIn("只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止", text)
        self.assertIn(ACCEPT_STATION, text)
        api.state.listenPending = False
        # play message box
        api.Overlays.show_play_message("电台提示测试")
        text = plain(h.screen)
        self.assertIn("电台提示测试", text)
        self.assertIn(ACCEPT_STATION, text)
        h.execute("require('testapi').get().state.playMsg = nil")
        api.draw_play_overlay()
        # volume OSD + mute chord are separate overlays; radio screen stays put
        h.press("L2"); h.press("R2")
        self.assertTrue(bool(h.get_prop("mute")))
        self.assertIn(ACCEPT_STATION, plain(h.screen), "mute chord must not replace the radio screen")
        self.assertIn("静音", plain(h.volume_screen))
        h.advance(2.6)
        self.assertIn("静音", plain(h.volume_screen), "persistent mute badge still appears in radio")
        self.assertIn(ACCEPT_STATION, plain(h.screen))
        h.cleanup()


# ============================================================ retro radio =====
class TestRadioPlayingRetro(AuditTestCase):
    def _play(self, theme="amber", playlist=ACCEPTANCE, source_name=RADIO_SOURCE):
        h = boot_radio(self, theme, playlist=playlist, source_name=source_name)
        play(h)
        return h

    def test_retro_radio_screen_marks_station_waiting_and_hints_all_themes(self):
        for theme in RETRO:
            with self.subTest(theme=theme):
                h = self._play(theme)
                text = plain(h.screen)
                for needle in ("Tern TV · 电台", "● ON AIR", "正在收听", ACCEPT_STATION,
                               "正在播放", WAITING, "电台直播"):
                    self.assertIn(needle, text, "%s: radio screen missing %r" % (theme, needle))
                self.assertNotIn(ACCEPT_URL, text)
                self.assertNotIn("线路", text)
                c = compact(text)
                for hint in ("↑↓L1/R1换台", "A暂停", "Y收藏", "B返回列表", "SELECT信息", "L2/R2音量"):
                    self.assertIn(hint, c, "%s: retro radio hint %r missing: %r" % (theme, hint, c[-300:]))
                self.assertNotIn("换线", c)
                self.assertNotIn("换地址", c, "%s: single-address radio must not show 换地址" % theme)
                self.assertNotIn("同按静音", c, "%s: radio drops the mute chord label" % theme)
                self.assertIn("\\fs20", h.screen, "%s: retro radio hints must be 20 px (AUDIT-9 W3)" % theme)
                self.assertNotIn("\\fs18", h.screen, "%s: no retro radio hint text may stay 18 px" % theme)
                self.assertIn("START 上一台 · 双击熄屏", text, "%s: radio chip must explain tap+double-tap" % theme)
                last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                self.assertEqual(int(last.get("shown", 0)), 6, "%s: all 6 radio hints must show: %r" % (theme, last))
                self.assertEqual(int(last.get("requested", 0)), 6)
                self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
                self.assertIn("\\fnUnifont", h.screen, "%s: retro overlay must keep the Unifont font" % theme)
                h.cleanup()

    def test_retro_radio_metadata_stays_in_sync(self):
        h = self._play("amber")
        set_meta(h, {"icy-title": "Retro Song"})
        text = plain(h.screen)
        self.assertIn("Retro Song", text)
        self.assertNotIn(WAITING, text)
        self.assertNotIn("电台直播", text)
        self.assertNotIn(ACCEPT_URL, text)
        set_meta(h, {"StreamTitle": "StreamTitle='Retro Stream';"})
        text = plain(h.screen)
        self.assertIn("Retro Stream", text)
        self.assertNotIn("StreamTitle", text)
        set_meta(h, {})
        h.set_prop("media-title", "Retro Artist - Song")
        h.advance(1.05)
        self.assertIn("Retro Artist - Song", plain(h.screen))
        h.set_prop("media-title", "Unknown")
        h.advance(1.05)
        self.assertIn(WAITING, plain(h.screen), "Unknown must not be shown as now-playing")
        h.set_prop("media-title", ACCEPT_URL)
        h.advance(1.05)
        text = plain(h.screen)
        self.assertIn(WAITING, text)
        self.assertNotIn(ACCEPT_URL, text)
        h.cleanup()

    def test_retro_radio_stats_card_only_audio_rows_smaller_box_and_hide_cycle(self):
        h = self._play("amber")
        api = test_api(h)
        h.press("SELECT")  # hints + info
        self.assertTrue(bool(api.state.stats))
        text = plain(h.screen)
        for label in ("电台信息", "音频", "网速", "缓冲", "L2+R2 同按 静音"):
            self.assertIn(label, text, "retro radio info card missing %r" % label)
        for tv_only in ("画面", "视频", "丢帧", "音画同步"):
            self.assertNotIn(tv_only, text, "TV-only row %r leaked into retro radio info" % tv_only)
        self.assertIn(ACCEPT_STATION, text)
        self.assertIn("\\fnUnifont", h.screen)
        self.assertIn("SELECT隐藏", compact(text), "retro radio info card must offer SELECT 隐藏")
        self.assertIn("● ON AIR", text, "radio info card must not cover ON AIR in retro")
        self.assertEqual(stats_box_height(h, x=24), 176)
        # second SELECT hides hints + info but the radio listening screen stays.
        h.press("SELECT")
        self.assertFalse(bool(api.state.stats))
        text = plain(h.screen)
        self.assertNotIn("电台信息", text)
        self.assertNotIn("音频", text)
        self.assertNotIn("↑↓ L1/R1", text)
        self.assertIn(ACCEPT_STATION, text, "hiding hints must not blank the radio listening screen")
        h.cleanup()

    def test_retro_radio_multi_address_hints_and_cards(self):
        h = self._play("amber", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        c = compact(plain(h.screen))
        for hint in ("↑↓L1/R1换台", "←→X换地址", "A暂停", "Y收藏", "B返回列表", "SELECT信息", "L2/R2音量"):
            self.assertIn(hint, c, "retro multi-address radio hint %r missing: %r" % (hint, c[-300:]))
        self.assertNotIn("换线", c)
        self.assertNotIn("同按静音", c)
        self.assertIn("\\fs20", h.screen)
        self.assertIn("START 上一台 · 双击熄屏", plain(h.screen))
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get("shown", 0)), 7, "all 7 retro multi-address radio hints must show: %r" % (last,))
        self.assertEqual(int(last.get("requested", 0)), 7)
        self.assertLessEqual(float(last.get("needed", 0)), float(last.get("width", 0)))
        h.cleanup()

        # retro multi-address connecting card
        h = boot_radio(self, "amber", playlist=MULTI_RADIO, source_name="radio-multi.m3u")
        h.press("A"); h.advance(0.5)
        text = plain(h.screen)
        self.assertIn("正在连接 电台一", text)
        self.assertRegex(text, r"地址 1/2，已等待 \d+ 秒（最多 10 秒）")
        self.assertIn("换下一个地址", text)
        self.assertNotIn("线路", text)
        self.assertNotIn("换下一条线路", text)
        # finish -> buffering multi wording in retro
        h.finish_load(); h.advance(0.2)
        h.set_prop("paused-for-cache", True)
        h.advance(1.1)
        text = plain(h.screen)
        self.assertIn("网络较慢，正在缓冲", text)
        self.assertRegex(text, r"\d+ 秒后自动换到地址 2")
        self.assertIn("现在换地址", text)
        self.assertNotIn("线路", text)
        self.assertNotIn("现在换线", text)
        self.assertNotIn("换线", text)
        h.cleanup()

    def test_retro_radio_paused_message_and_mute_stay_on_top(self):
        h = self._play("amber")
        api = test_api(h)
        h.press("A")
        text = plain(h.screen)
        self.assertIn("Ⅱ 已暂停", text)
        self.assertNotIn("● ON AIR", text)
        self.assertIn(ACCEPT_STATION, text, "paused state must not cover the retro station name")
        h.press("A")
        self.assertFalse(bool(api.state.paused))
        api.Overlays.show_play_message("电台提示测试")
        text = plain(h.screen)
        self.assertIn("电台提示测试", text)
        self.assertIn(ACCEPT_STATION, text)
        h.execute("require('testapi').get().state.playMsg = nil")
        api.draw_play_overlay()
        h.press("L2"); h.press("R2")
        self.assertTrue(bool(h.get_prop("mute")))
        self.assertIn(ACCEPT_STATION, plain(h.screen), "mute chord must not replace the retro radio screen")
        self.assertIn("静音", plain(h.volume_screen))
        h.advance(2.6)
        self.assertIn("静音", plain(h.volume_screen))
        self.assertIn(ACCEPT_STATION, plain(h.screen))
        h.cleanup()

    def test_retro_radio_single_connecting_card_has_no_line_wording(self):
        h = boot_radio(self, "amber", playlist=SINGLE_RADIO, source_name="radio-single.m3u")
        h.press("A"); h.advance(0.5)
        text = plain(h.screen)
        self.assertIn("正在连接 电台一", text)
        self.assertRegex(text, r"已等待 \d+ 秒（最多 10 秒）")
        self.assertNotIn("线路", text)
        self.assertNotIn("地址 1/1", text)
        self.assertNotIn("换下一个地址", text)
        self.assertNotIn("换下一条线路", text)
        c = compact(text)
        self.assertIn("B返回列表", c)
        h.cleanup()


# =============================================================== TV regression =
class TestTvModeUnchanged(AuditTestCase):
    def test_tv_playback_screen_hints_stats_and_cards_unchanged(self):
        h = boot_tv(self, "modern")
        play(h)
        text = plain(h.screen)
        for radio_only in ("Tern TV · 电台", "ON AIR", "正在收听", WAITING, "电台直播"):
            self.assertNotIn(radio_only, text, "TV playback must not show radio screen %r" % radio_only)
        self.assertIn("线路 1/1", text, "TV channel banner must still show 线路 n/m")
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [
            ("↑↓ L1/R1", "换台"), ("←→ X", "换线"), ("A", "暂停"), ("Y", "收藏"),
            ("B", "返回"), ("SELECT", "信息"), ("L2/R2", "音量 · 同按 静音"),
        ])
        h.press("SELECT")  # hints + info
        text = plain(h.screen)
        self.assertIn("播放信息", text)
        self.assertNotIn("电台信息", text)
        for label in ("画面", "视频", "音频", "网速", "缓冲", "丢帧", "音画同步"):
            self.assertIn(label, text, "TV info card lost row %r" % label)
        self.assertEqual(stats_box_height(h), 296, "TV 7-row info box must remain the 296 px card")
        h.cleanup()

    def test_tv_multi_line_connecting_card_keeps_line_wording(self):
        h = boot_tv(self, "modern", playlist=MULTILINE_PLAYLIST)
        h.press("A"); h.advance(0.5)
        text = plain(h.screen)
        self.assertIn("正在连接 Alpha", text)
        self.assertRegex(text, r"线路 1/3，已等待 \d+ 秒（最多 10 秒）")
        self.assertIn("换下一条线路", text)
        self.assertNotIn("地址", text)
        self.assertNotIn("换下一个地址", text)
        h.cleanup()

    def test_tv_retro_hints_stats_unchanged(self):
        h = boot_tv(self, "amber")
        play(h)
        c = compact(plain(h.screen))
        for hint in ("↑↓L1/R1换台", "←→X换线", "A暂停", "Y收藏", "B返回", "SELECT信息", "L2/R2音量·同按静音"):
            self.assertIn(hint, c, "TV retro playback hints changed: %r" % c[-300:])
        self.assertNotIn("返回列表", c)
        self.assertNotIn("电台", plain(h.screen))
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("播放信息", text)
        for label in ("画面", "视频", "音频", "网速", "缓冲", "丢帧", "音画同步"):
            self.assertIn(label, text)
        self.assertNotIn("电台信息", text)
        self.assertEqual(stats_box_height(h), 296)
        h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
