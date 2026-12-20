# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-2 "low/UX" regression wave for Tern TV (drives the real src/tv.lua in LuaJIT).

Companion to test_audit2.py. Covers the medium/low and UI/UX findings that the
first wave did not: N6 (source list counts from the cache header), N10 (SELECT
from info-only), N12/UX2 (codec display + info card height), N13 (state-write
amplification), UX3 (connecting cover), UX5/UX6/UX7 (retro first run, empty
lists, About), UX8 (content-sized panels), UX9 (group labels), UX10 (hidden
group labels/order), UX11 (add-source typography/keys) and UX12 (log toggle and
settings A hint wording).

Retro list screens are painted through bitmap.lua rather than the ASS overlay,
so a small preload script wraps Bitmap.Canvas.text to record the strings the
pixel renderer draws. That makes the retro wording testable on the desktop
harness without decoding the raw framebuffer.

    $env:PYTHONPATH = "$PWD/.tools/lupa"
    python tern-tv/tests/test_audit2_low.py -v
"""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import (  # noqa: E402
    DEFAULT_PLAYLIST,
    MULTILINE_PLAYLIST,
    lua_to_py,
)
from test_audit import AuditTestCase, ass_lines, plain, m3u, FAST  # noqa: E402
from test_audit2 import ass_items, TWO_GROUP_PLAYLIST  # noqa: E402

# ----------------------------------------------------------------- fixtures ---

# N6: an already-opened main source plus a second playlist that has never been opened.
ALT_PLAYLIST = m3u([
    ("Alt-1", "AltG", "http://example.test/alt/1.m3u8"),
    ("Alt-2", "AltG", "http://example.test/alt/2.m3u8"),
])

# UX9: raw playlist group names as they arrive from public playlists.
UX9_PLAYLIST = m3u([
    ("News (1080p)", "Music;Religious", "http://example.test/n1.m3u8"),
    ("Other (720p)", "Undefined", "http://example.test/n2.m3u8"),
    ("Plain", "News (1080p)", "http://example.test/n3.m3u8"),
    ("Plain", "News (1080p)", "http://example.test/n4.m3u8"),
])

CANVAS_RGB = (5, 9, 13)  # U.T.canvas = 05090D

# ---------------------------------------------------------- retro text capture ---
# Bitmap screens are painted with Bitmap.Canvas:text (glyph -> BGRA).  Since the
# AUDIT-3 P2 TERN_FRAME_PATH redirect + Windows ffi.C shim the frame is really
# written and presented in tests.  Recording Canvas:text lets the retro wording be asserted.

BITMAP_RECORDER = r'''
local ok, B = pcall(require, "bitmap")
_BITMAP_TEXTS = {}
if ok and B and B.Canvas then
  local orig = B.Canvas.text
  B.Canvas.text = function(self, x, y, s, key, ...)
    _BITMAP_TEXTS[#_BITMAP_TEXTS + 1] = { x = x, y = y, s = tostring(s), key = tostring(key) }
    return orig(self, x, y, s, key, ...)
  end
end
'''


def bitmap_texts(h):
    raw = lua_to_py(h.eval("_BITMAP_TEXTS"))
    if not isinstance(raw, list):
        return []
    return [str(t.get("s", "")) for t in raw]


def reset_bitmap_texts(h):
    h.execute("_BITMAP_TEXTS = {}")


def retro_settings(theme, **extra):
    s = {"theme": theme, "splash": "0", "timeout": 10}
    s.update(extra)
    return s


def footer_texts(h):
    """Text runs drawn in the modern bottom hint bar (y >= 700)."""
    return [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][1] >= 700]


def write_opens(h):
    """Basenames of every io.open() with a write-ish mode since the last reset."""
    out = []
    for rec in h.opens:
        mode = str(rec.get("mode", ""))
        if any(ch in mode for ch in "wa+"):
            out.append(str(rec.get("path", "")).replace("\\", "/").rsplit("/", 1)[-1])
    return out


# ============================================================ N6 source list ==
class TestN6SourceListCounts(AuditTestCase):
    """AUDIT-2 N6: the source list reads counts from the existing cache header,
    never parsing an unopened playlist on the UI thread; never-opened sources
    show — and a source opened in this session shows its count when reopened."""

    def test_uncached_source_shows_dash_then_count_after_opening_without_parsing(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True,
                      tv_files={"alt.m3u": ALT_PLAYLIST})
        self.assertEqual(len(list(h.home.glob(".cache_*.dat"))), 1,
                         "boot should have cached the main source only")
        h.press("START")
        h.press("DOWN")
        h.press("A")  # source picker (搜索频道 is first)
        text = plain(h.screen)
        self.assertIn("节目源", text)
        self.assertIn("共 2 个", text)
        self.assertIn("6 个频道", text, "the already-opened current source should show its cached count")
        self.assertIn("—", text, "N6: a never-opened source should show —")
        self.assertNotIn("无法读取", text, "N6: an unopened but readable source must not be called 无法读取")
        alt_reads = [o for o in h.opens if str(o.get("path", "")).replace("\\", "/").endswith("alt.m3u")]
        self.assertEqual(alt_reads, [], "N6: opening the source list must not read/parse an uncached playlist")
        self.assertEqual(len(list(h.home.glob(".cache_*.dat"))), 1,
                         "N6: merely listing the sources must not create a cache for the unopened one")

        h.press("A")  # first row = alt.m3u; load it
        h.advance(0.2)
        text = plain(h.screen)
        self.assertIn("Alt-1", text, "A on alt.m3u should switch to the two-channel alt source")
        self.assertIn("Alt-2", text)
        self.assertTrue(
            any(str(o.get("path", "")).replace("\\", "/").endswith("alt.m3u") for o in h.opens),
            "selecting alt.m3u should read/parse its playlist")
        self.assertEqual(len(list(h.home.glob(".cache_*.dat"))), 2,
                         "opening alt.m3u should create its cache")

        h.press("START")
        h.press("DOWN")
        h.press("A")  # reopen the source picker in the same session
        text = plain(h.screen)
        self.assertIn("2 个频道", text,
                      "N6: after opening alt in this session its cached count should show on reopen "
                      "(stale negative cache must not keep —)")
        self.assertIn("6 个频道", text, "main should still show its cached count")
        self.assertNotIn("—", text, "both sources are cached now; no row should still show —")


# ============================================================= N10 SELECT =====
class TestN10SelectCycle(AuditTestCase):
    """AUDIT-2 N10: with only the info card on, the first SELECT adds the hints
    (both) instead of hiding everything; the cycle is both -> hidden -> hints."""

    def test_info_only_first_select_goes_to_both_then_hidden_then_hints(self):
        settings = dict(FAST, play_info="on", play_hints="off")
        h = self.boot(MULTILINE_PLAYLIST, settings=settings)
        h.press("A")
        h.finish_load()
        h.advance(3.2)
        text = plain(h.screen)
        self.assertIn("播放信息", text, "play_info=on should start with the info card")
        self.assertNotIn("换台", text, "play_hints=off should start without the hint strip")
        h.press("SELECT")  # N10: info-only -> both (hints appear), not straight to hidden
        text = plain(h.screen)
        self.assertIn("播放信息", text, "first SELECT from info-only should keep the info card")
        self.assertIn("换台", text, "N10: first SELECT from info-only should add the hints too (both)")
        h.press("SELECT")  # both -> hidden
        self.assertFalse(h.screen_visible, "SELECT in both mode should hide hints and info")
        h.press("SELECT")  # hidden -> hints
        text = plain(h.screen)
        self.assertIn("换台", text, "SELECT from hidden should show the hints again")
        self.assertNotIn("播放信息", text, "the cycle lands on hints-only, not both")


# ======================================================= N12 / UX2 info card ===
class TestN12UX2InfoCard(AuditTestCase):
    """AUDIT-2 UX2/N12: the info card shows short codec names from video-format /
    audio-codec-name (H.264, AAC, not 'H'), just '-' before the codec is known,
    and is sized to its content (296 px, not the old 326 px)."""

    def _show_card(self, h, props=None):
        h.press("A")
        h.finish_load()
        h.advance(3.2)
        for k, v in (props or {}).items():
            h.set_prop(k, v)
        h.press("SELECT")  # hints -> hints + info; this samples the stats
        return plain(h.screen)

    def test_unknown_codec_shows_dash_and_info_card_is_296_px(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        text = self._show_card(h)
        rows = text.splitlines()
        self.assertIn("播放信息", rows, "info card title missing")
        i = rows.index("视频")
        self.assertEqual(rows[i + 1], "-", "before the codec is known the 视频 row should be just -")
        self.assertNotIn("软解", text, "N12: the unknown-codec row must not read '- 软解'")
        self.assertIn("音频", rows)
        self.assertEqual(rows[rows.index("音频") + 1], "-", "unknown audio codec should show -")
        panels = [s for s in ass_items(h.screen) if s["shape"] and s["x0"] == 598 and s["w"] == 402]
        self.assertTrue(panels, "info card panel at x=598 w=402 not found: %r" % (
            [(s["x0"], s["y0"], s["w"], s["h"]) for s in ass_items(h.screen) if s["shape"]],))
        self.assertEqual(sorted({s["h"] for s in panels}), [296],
                         "N12: the info card should be 296 px high (old fixed 326 px)")

    def test_video_format_and_audio_codec_name_show_short_display_names(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        text = self._show_card(h, {
            "video-format": "h264",
            "audio-codec-name": "aac",
            "hwdec-current": "no",
        })
        rows = text.splitlines()
        self.assertIn("H.264 软解", rows[rows.index("视频") + 1],
                      "UX2: video-format h264 should display H.264, not the long description's 'H'")
        self.assertEqual(rows[rows.index("音频") + 1], "AAC",
                         "UX2: audio-codec-name aac should display AAC")
        self.assertNotIn("H 软解", text)
        self.assertNotIn("H.264 / AVC", text, "the long mpv description must not be dumped on the card")

    def test_long_video_codec_descriptions_also_resolve_to_short_display_names(self):
        # video-codec / audio-codec hold long descriptions ('H.264 / AVC / ...').
        # When video-format / audio-codec-name are absent the fallback must still
        # resolve them to the short display names, never to 'H 软解'.
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        text = self._show_card(h, {
            "video-codec": "H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10",
            "audio-codec": "AAC (Advanced Audio Coding)",
            "hwdec-current": "no",
        })
        rows = text.splitlines()
        self.assertEqual(rows[rows.index("视频") + 1], "H.264 软解",
                         "UX2 fallback: the long video-codec description should resolve to H.264")
        self.assertEqual(rows[rows.index("音频") + 1], "AAC",
                         "UX2 fallback: the long audio-codec description should resolve to AAC")
        self.assertNotIn("H 软解", text)


# ===================================================== N13 write amplification ==
class TestN13WriteAmplification(AuditTestCase):
    """AUDIT-2 N13: one channel change must not open tern.log per log line, and
    goodlines/resume must not be rewritten when unchanged."""

    @staticmethod
    def _is_log_write(rec):
        return (str(rec.get("path", "")).replace("\\", "/").endswith("tern.log")
                and any(ch in str(rec.get("mode", "")) for ch in "wa+"))

    def test_zapping_reuses_one_log_handle_and_writes_only_changed_state_files(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.finish_load()
        h.advance(0.5)
        self.assertEqual(len([o for o in h.opens if self._is_log_write(o)]), 1,
                         "N13: tern.log should be opened once for appending for the whole session")
        h.reset_io_log()
        h.press("DOWN")
        h.advance(0.45)  # N5: quiet window, then Beta loads
        self.assertEqual(h.last_load, "http://example.test/beta/1.m3u8")
        h.finish_load()
        h.advance(0.5)

        self.assertEqual(h.file_writes("tern.log"), [],
                         "N13: logging must not reopen tern.log once per log line")
        self.assertIn("play Beta line 1/2", h.logs,
                      "N13: lines written through the kept handle must still reach tern.log")
        self.assertIn("playback-restart", h.logs)
        self.assertEqual(
            sorted(write_opens(h)),
            ["goodlines.txt.tmp", "recents.txt.tmp", "resume.txt.tmp"],
            "N13: one channel change should write just the three changed state files (via tmp), "
            "not tern.log per line; write opens were %r" % (write_opens(h),))
        self.assertEqual(
            sorted(str(r.get("dst", "")).replace("\\", "/").rsplit("/", 1)[-1] for r in h.renames),
            ["goodlines.txt", "recents.txt", "resume.txt"],
            "the three changed state files should be renamed into place")
        for name in ("goodlines.txt", "resume.txt", "recents.txt"):
            self.assertEqual(h.direct_writes(name), [], "state files must only be written via their .tmp file")

    def test_replaying_the_same_channel_skips_unchanged_goodlines_and_resume(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.finish_load()
        h.advance(0.5)
        h.press("B")  # stop -> list
        h.advance(0.5)
        self.assertOnList(h)
        h.reset_io_log()
        h.press("A")  # same channel, same line, same URL
        h.finish_load()
        h.advance(0.5)
        self.assertEqual(h.last_load, "http://example.test/alpha/1.m3u8")
        self.assertEqual(write_opens(h), [],
                         "N13: replaying the same channel must not rewrite unchanged state; wrote %r" % (write_opens(h),))
        self.assertFalse(h.renames, "N13: no state rename should happen when nothing changed: %r" % (h.renames,))
        self.assertEqual(h.file_writes("tern.log"), [], "logging must still use the already-open handle")


# ================================================================ UX3 cover ====
class TestUX3ConnectingCover(AuditTestCase):
    """AUDIT-2 UX3: while connecting after a channel change, an opaque full-screen
    canvas rect covers the old channel's picture; the card is drawn on top."""

    def test_connecting_after_channel_change_draws_full_screen_canvas_before_the_card(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.finish_load()
        h.advance(3.2)
        h.press("DOWN")
        h.advance(0.45)  # N5: quiet window -> Beta starts connecting
        self.assertEqual(h.last_load, "http://example.test/beta/1.m3u8")
        h.advance(0.35)  # connecting card becomes visible after 0.3 s
        text = plain(h.screen)
        self.assertIn("正在连接 Beta", text, "connecting card for the new channel should be visible")
        items = ass_items(h.screen)
        full = [s for s in items if s["shape"] and s["opaque"]
                and s["x0"] <= 0 and s["y0"] <= 0 and s["x1"] >= 1024 and s["y1"] >= 768]
        self.assertTrue(
            full,
            "UX3: connecting overlay should draw an opaque full-screen canvas rect over the old picture; "
            "shapes=%r" % ([(s["x0"], s["y0"], s["x1"], s["y1"], s["rgb"]) for s in items if s["shape"]],))
        cover = full[0]
        self.assertEqual(cover["rgb"], CANVAS_RGB,
                         "UX3: the connecting cover should be the canvas colour 05090D, not an arbitrary rect")
        text_lines = [it["line"] for it in items if not it["shape"] and it["text"]]
        self.assertLess(cover["line"], min(text_lines),
                        "UX3: the canvas cover must be drawn before the banner/card text")
        # uiux8: the connecting card grew vertically to make room for the mascot
        # loader (620x212 at 202,246); geometry and cover-order rule are unchanged.
        card = [s for s in items if s["shape"] and s["x0"] == 202 and s["y0"] == 246 and s["w"] == 620 and s["h"] == 212]
        self.assertTrue(card, "connecting card panel (620x212 at 202,246) not found")
        self.assertGreater(card[0]["line"], cover["line"],
                           "UX3: the connecting card must be drawn on top of the canvas cover")


# ============================================================ UX5 retro first run /
# list hints ====================================================================
class TestUX5RetroFirstRunAndHints(AuditTestCase):
    """AUDIT-2 UX5: the retro first-run card shows the same copy as modern (no tab
    strip, no empty side panel, one title, 需要联网 + /storage/roms/TV/ lines), and
    the retro list hint strip includes L1/R1 翻页 and the 全部分组 wording."""

    def test_retro_first_run_card_matches_modern_copy_without_tabs(self):
        for theme in ("amber", "mono", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(None, settings=retro_settings(theme), preload_script=BITMAP_RECORDER)
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertTrue(texts, "the retro first-run screen should have drawn text")
                self.assertIn("还没有节目源", joined)
                self.assertEqual(texts.count("还没有节目源"), 1,
                                 "UX5: the retro first-run title should appear once, not repeated: %r" % (texts,))
                self.assertIn("下载推荐源后就可以开始看电视，需要联网。", joined,
                              "UX5: the retro first-run card should keep the 需要联网 line")
                self.assertIn("也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", joined,
                              "UX5: the retro first-run card should keep the /storage/roms/TV/ line")
                for label in ("下载推荐源", "输入链接", "退出"):
                    self.assertIn(label, texts, "first-run button %r missing in retro" % label)
                for dead in ("♦收藏", "最近", "还没有收藏", "还没有播放记录", "线路"):
                    self.assertNotIn(dead, joined,
                                     "UX5: retro first run must not draw the tab strip/empty panel (%r found)" % dead)
                self.assertTrue(any(t.startswith("←→ 选择") and "确定" in t for t in texts),
                                "retro first-run footer should be the same ←→ 选择 A 确定 hint; got %r" % (texts,))

    def test_retro_list_hints_include_l1_r1_paging_and_full_group_label(self):
        for theme in ("amber", "mono", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=retro_settings(theme), preload_script=BITMAP_RECORDER)
                texts = bitmap_texts(h)
                footers = [t for t in texts if "START 菜单" in t]
                self.assertTrue(footers, "retro list footer hint not found in %r" % (texts,))
                footer = footers[-1]
                self.assertIn("L1/R1", footer, "UX5: retro list hints should include L1/R1 翻页")
                self.assertIn("翻页", footer)
                self.assertRegex(footer, r"SELECT\s+全部分组", "UX5: retro list hints should say 全部分组")
                self.assertNotRegex(footer, r"SELECT\s+全部(?!\s*分组)",
                                    "UX5: old 'SELECT 全部' wording should be gone")


# ============================================================ UX6 empty lists ====
class TestUX6EmptyLists(AuditTestCase):
    """AUDIT-2 UX6: empty 收藏/最近 hide the side panel and only advertise working
    actions; A jumps to the first real group."""

    def test_empty_favourites_and_recents_hide_side_panel_and_offer_working_hints(self):
        cases = [(2, "还没有收藏。在频道上按 Y 即可收藏。"), (1, "还没有播放记录。看过的频道会出现在这里。")]
        for presses, msg in cases:
            with self.subTest(message=msg):
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
                for _ in range(presses):
                    h.press("LEFT")
                text = plain(h.screen)
                self.assertIn(msg, text, "expected the empty-tab message")
                footer = footer_texts(h)
                joined = " ".join(footer)
                self.assertIn("A", footer, "empty tab footer should offer A")
                self.assertIn("去看 央视", joined, "UX6: empty tab should offer A 去看 <first group>; footer=%r" % (footer,))
                for dead in ("播放", "线路", "收藏", "翻页", "L1/R1"):
                    self.assertNotIn(dead, joined,
                                     "UX6: empty tab footer must not advertise dead action %r; footer=%r" % (dead, footer))
                for live in ("分组", "全部分组", "菜单"):
                    self.assertIn(live, joined, "empty tab footer should keep %r" % live)
                shapes = [s for s in ass_items(h.screen) if s["shape"]]
                side = [s for s in shapes if s["x0"] >= 650 and s["w"] >= 200 and s["y1"] <= 700]
                self.assertFalse(side, "UX6: empty tab must not draw the side detail panel; shapes=%r" % (
                    [(s["x0"], s["y0"], s["w"], s["h"]) for s in shapes],))
                # A goes forward to the first real group.
                h.press("A")
                h.advance(0.2)
                self.assertOnList(h, "A on an empty tab should jump to the first group")
                after = plain(h.screen)
                self.assertIn("第 1 / 2 组", after)
                self.assertIn("CCTV-1", after)

    def test_retro_empty_tab_footer_has_no_dead_hints_and_offers_jump(self):
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=retro_settings(theme), preload_script=BITMAP_RECORDER)
                reset_bitmap_texts(h)
                h.press("LEFT")
                h.press("LEFT")  # 收藏
                joined = "\n".join(bitmap_texts(h))
                self.assertIn("还没有收藏", joined)
                self.assertNotIn("A 播放", joined, "UX6: retro empty tab must not show A 播放")
                self.assertNotIn("X 线路", joined, "UX6: retro empty tab must not show X 线路")
                self.assertIn("A 去看 央视", joined, "UX6: retro empty tab should offer A 去看 <first group>")
                self.assertIn("START 菜单", joined)


# ================================================================== UX7 About ====
class TestUX7About(AuditTestCase):
    """AUDIT-2 UX7: About leads with Tern TV's build, labels the player, and shows
    decoder, data folder, source/channel count and the licence pointer."""

    def _assert_about(self, text, where):
        self.assertIn("Tern TV 26.12.20b+dev · 完整版", text,
                      "%s: About should show the flight version (+dev in the harness) first" % where)
        self.assertNotIn("(uiux", text, "%s: old uiux build label should be gone from About" % where)
        self.assertIn("播放器 mpv", text, "%s: About should label the player separately" % where)
        self.assertIn("当前解码:", text, "%s: About should show the actual decoder" % where)
        self.assertIn("数据目录: ", text, "%s: About should show the data folder" % where)
        self.assertIn("节目源 1 个 · 频道 6 个", text, "%s: About should show source and channel counts" % where)
        self.assertIn("许可：GPL-3.0-or-later · 见“许可”", text,
                      "%s: About should point at the 许可 tab (AUDIT-6 UX-Z)" % where)
        self.assertNotIn("Phase 16", text, "%s: old developer phase label should be gone" % where)
        self.assertNotIn("单进程 mpv 电视界面", text, "%s: old developer subtitle should be gone" % where)

    def test_modern_about_content(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START")
        h.press("DOWN", 4)
        h.press("A")
        self._assert_about(plain(h.screen), "modern")

    def test_retro_about_content(self):
        for theme in ("amber", "mono", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST, settings=retro_settings(theme), preload_script=BITMAP_RECORDER)
                reset_bitmap_texts(h)
                h.press("START")
                h.press("DOWN", 4)
                h.press("A")
                self._assert_about("\n".join(bitmap_texts(h)), "retro " + theme)


# ============================================================= UX8 panel height ==
class TestUX8ContentSizedPanels(AuditTestCase):
    """AUDIT-2 UX8: dialogs are sized to their content (old fixed heights: 360 for
    confirm/first-run, 358 for the failure dialog) with ~24 px below the buttons."""

    def _panel(self, h, label):
        shapes = [s for s in ass_items(h.screen) if s["shape"]]
        panels = [s for s in shapes if s["x0"] == 24 and s["w"] == 976 and s["y1"] < 700]
        self.assertTrue(panels, "%s: dialog panel at x=24 w=976 not found; shapes=%r" % (
            label, [(s["x0"], s["y0"], s["w"], s["h"]) for s in shapes]))
        panel = max(panels, key=lambda s: s["h"])
        buttons = [s for s in shapes if s["h"] == 60 and s["y0"] > 120]
        self.assertTrue(buttons, "%s: dialog buttons not found" % label)
        margin = panel["y1"] - max(s["y1"] for s in buttons)
        self.assertGreaterEqual(margin, 12, "%s: expected content-sized card with bottom padding" % label)
        self.assertLessEqual(margin, 32, "%s: too much empty space below the buttons (%d px)" % (label, margin))
        return panel["h"]

    def test_confirm_first_run_and_failure_panels_are_sized_to_content(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN", 3); h.press("A"); h.press("R1", 3); h.press("DOWN", 2); h.press("A")
        self.assertIn("恢复默认设置？", plain(h.screen))
        confirm_h = self._panel(h, "confirm reset")
        self.assertLess(confirm_h, 360, "UX8: confirm card should be sized to content, not the old fixed 360 px")

        h = self.boot(None, settings=FAST)
        self.assertIn("还没有节目源", plain(h.screen))
        first_h = self._panel(h, "first run")
        self.assertLess(first_h, 360, "UX8: first-run card should be sized to content, not the old fixed 360 px")

        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.advance(10.2); h.advance(10.2); h.advance(10.2)  # 3 lines all time out
        self.assertIn("Alpha 暂时无法播放", plain(h.screen))
        fail_h = self._panel(h, "failure dialog")
        self.assertLess(fail_h, 358, "UX8: failure card should be sized to content, not the old fixed 358 px")


# ============================================================ N9 group counts ===
class TestN9GroupCounts(AuditTestCase):
    """AUDIT-2 N9: 全部分组 counts channels per group, not the group's source lines."""

    def test_all_groups_picker_counts_channels_not_streams(self):
        # 央视 holds 2 channels (CCTV-1, CCTV-5) across 4 source lines; 体育 holds
        # 2 channels (CCTV-5, 体育其他) across 3 source lines.
        h = self.boot(TWO_GROUP_PLAYLIST, settings=FAST)
        h.press("SELECT")  # 全部分组 picker
        text = plain(h.screen)
        self.assertIn("全部分组", text)
        self.assertIn("央视", text)
        self.assertIn("体育", text)
        self.assertEqual(text.count("2 个"), 2,
                         "N9: 央视 and 体育 each have 2 channels, so both picker rows should read 2 个: %r" % text)
        self.assertNotIn("4 个", text, "N9: 央视 was counted as 4 streams instead of 2 channels")
        self.assertNotIn("3 个", text, "N9: 体育 was counted as 3 streams instead of 2 channels")


# ============================================================ UX9 group labels ====
class TestUX9GroupDisplay(AuditTestCase):
    """AUDIT-2 UX9: raw playlist group tags become readable tab labels: ';' -> ' · ',
    Undefined -> 未分类, a trailing (1080p) becomes a small tag instead of wrapping."""

    def test_group_labels_and_resolution_tag(self):
        h = self.boot(UX9_PLAYLIST, settings=FAST)
        text = plain(h.screen)
        self.assertIn("Music · Religious", text, "UX9: ';' in a group name should read as ' · '")
        self.assertIn("未分类", text, "UX9: Undefined should be renamed 未分类")
        self.assertNotIn("Undefined", text)
        self.assertNotIn("Music;Religious", text)
        header = [l["text"] for l in ass_lines(h.screen)][:8]
        self.assertIn("News", header, "UX9: a group 'News (1080p)' should tab as 'News' (resolution stripped)")
        self.assertFalse(any("(1080p)" in t for t in header), "UX9: resolution should not sit in the tab label: %r" % header)

        h.press("RIGHT")  # 未分类
        self.assertIn("Other (720p)", plain(h.screen))
        self.assertIn("未分类", plain(h.screen))
        h.press("RIGHT")  # News (1080p)
        texts = [l["text"] for l in ass_lines(h.screen)]
        self.assertIn("1080p", texts, "UX9: the resolution should be shown as its own small tag")
        tag = next(l for l in ass_lines(h.screen) if l["text"] == "1080p")
        self.assertIn("fs26", tag["raw"], "UX9: the resolution tag should use the small (26 px) size")
        # Side panel: group label without the resolution + the tag, plus the channel row.
        self.assertIn("News", texts)
        self.assertIn("2 条线路", texts)


# ========================================================= UX10 hidden groups =====
class TestUX10HiddenGroups(AuditTestCase):
    """AUDIT-2 UX10: the hidden-groups screen says 显示中 / 已隐藏 (not 显示 as an
    apparent button), and hidden rows move to the end of the list."""

    def test_hidden_group_state_words_and_order(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN", 3); h.press("A")  # settings
        h.press("R1"); h.press("DOWN", 2); h.press("A")    # list tab -> 隐藏分组
        self.assertIn("隐藏分组", plain(h.screen))

        def rows(hh):
            labels, values = {}, {}
            for l in ass_lines(hh.screen):
                if not l["pos"] or l["pos"][1] >= 700 or l["pos"][1] < 100:
                    continue
                if l["pos"][0] == 38:
                    labels[l["pos"][1]] = l["text"]
                elif l["pos"][0] == 986:
                    values[l["pos"][1]] = l["text"]
            return [(y, labels[y], values.get(y, "")) for y in sorted(labels)]

        before = rows(h)
        self.assertEqual([(g, v) for _, g, v in before],
                         [("央视", "显示中"), ("卫视", "显示中")],
                         "UX10: every visible group should be labelled 显示中, not 显示")
        h.press("A")  # hide 央视
        after = rows(h)
        self.assertEqual([(g, v) for _, g, v in after],
                         [("卫视", "显示中"), ("央视", "已隐藏")],
                         "UX10: hiding 央视 should mark it 已隐藏 and move it to the end of the list")
        self.assertLess(after[0][0], after[1][0], "UX10: the hidden row should be drawn below the visible one")


# ============================================================ UX11 add source =====
class TestUX11AddSource(AuditTestCase):
    """AUDIT-2 UX11: nothing on the add-source screen is smaller than 26 px and the
    key grid ends at x=960 (with padding inside the panel)."""

    def test_smallest_font_is_26_and_key_grid_ends_at_960(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("X")  # add-source keyboard
        self.assertIn("添加节目源", plain(h.screen))
        items = ass_items(h.screen)
        texts = [it for it in items if not it["shape"]]
        self.assertGreater(len(texts), 20, "add-source screen text not found")
        for it in texts:
            sizes = [int(x) for x in re.findall(r"fs(\d+)", it["raw"])]
            self.assertTrue(sizes, "text %r has no font size" % it["text"])
            self.assertGreaterEqual(min(sizes), 26,
                                    "UX11: %r uses %d px, below the 26 px Small minimum" % (it["text"], min(sizes)))
        quick = [it for it in texts if it["text"] == "快捷词"]
        self.assertTrue(quick, "快捷词 label missing")
        for it in texts:
            if it["text"] in ("https://", "www.", ".m3u", ".m3u8", "/storage/roms/TV/"):
                self.assertGreaterEqual(min(int(x) for x in re.findall(r"fs(\d+)", it["raw"])), 26,
                                        "UX11: shortcut chip %r should use 26 px" % it["text"])
        key_boxes = [s for s in items if s["shape"] and s["h"] == 48]
        self.assertTrue(key_boxes, "on-screen keyboard key boxes (48 px high) not found")
        right = max(s["x1"] for s in key_boxes)
        self.assertEqual(right, 960,
                         "UX11: key grid should end at x=960 (84 px keys) leaving padding inside the panel; got %d" % right)
        self.assertTrue(all(s["x1"] <= 960 for s in key_boxes), "UX11: a key extends past x=960")

    def test_add_source_hint_order_puts_b_back_before_rarely_used_keys(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("X")
        row = footer_texts(h)
        self.assertIn("B", row)
        self.assertIn("返回", row)
        joined = " ".join(row)
        self.assertLess(joined.index("B 返回"), joined.index("L1/R1 快捷词"),
                        "UX1/UX12: B 返回 should come before the rarely-used keys; footer=%r" % (row,))
        self.assertLess(joined.index("B 返回"), joined.index("START 确定"))


# ============================================================ UX12 wording =========
class TestUX12Wording(AuditTestCase):
    """AUDIT-2 UX12: the log toggle says what Y switches to (mpv 日志 / 应用日志),
    and settings only offer 'A 切换' on toggle rows / 'A 确定' on action rows."""

    def test_log_view_toggle_label_says_what_y_switches_to(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN", 3); h.press("A")  # settings
        h.press("R1", 3); h.press("DOWN"); h.press("A")    # maint tab -> 查看运行日志
        self.assertTrue(plain(h.screen).startswith("运行日志 · 应用"), "expected the app log view")
        footer = footer_texts(h)
        joined = " ".join(footer)
        self.assertIn("Y mpv 日志", joined, "UX12: Y should say it switches to mpv 日志; footer=%r" % (footer,))
        self.assertNotIn("Y 切换", joined)
        h.press("Y")
        self.assertTrue(plain(h.screen).startswith("运行日志 · 启动器"), "Y should switch to the launcher log")
        joined = " ".join(footer_texts(h))
        self.assertIn("Y 应用日志", joined, "UX12: Y should say it switches to 应用日志; footer=%r" % (footer_texts(h),))
        self.assertNotIn("Y 切换", joined)

    def test_settings_a_hint_only_on_toggle_and_action_rows(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("START"); h.press("DOWN", 3); h.press("A")  # settings, play tab, row 1 = 自动换线 (toggle)

        def a_hint(hh):
            footer = footer_texts(hh)
            return "A" in footer, " ".join(footer)

        has_a, joined = a_hint(h)
        self.assertTrue(has_a, "UX12: a toggle row should offer A 切换; footer=%r" % (joined,))
        self.assertIn("切换", joined)
        h.press("DOWN")  # 连接超时: value row, A does not open anything
        has_a, joined = a_hint(h)
        self.assertFalse(has_a, "UX12: a plain value row should not advertise A; footer=%r" % (joined,))
        h.press("DOWN", 4)  # 硬件解码（实验）: toggle row
        has_a, joined = a_hint(h)
        self.assertTrue(has_a and "切换" in joined,
                        "UX12: the hardware-decode toggle should offer A 切换; footer=%r" % (joined,))

        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h2.press("START"); h2.press("DOWN", 3); h2.press("A")  # settings
        h2.press("R1"); h2.press("DOWN", 2)                   # list tab -> 隐藏分组 (action row)
        has_a, joined = a_hint(h2)
        self.assertTrue(has_a and "确定" in joined,
                        "UX12: an action row (隐藏分组) should offer A 确定; footer=%r" % (joined,))


if __name__ == "__main__":
    unittest.main(verbosity=2)
