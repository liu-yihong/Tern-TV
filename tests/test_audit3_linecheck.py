# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-3 line-check fixes (P5, P8, UX-C) exercised through the real src/tv.lua.

  * P5   curl probes send the same User-Agent/Referer as playback; non-HTTP(S)
         lines (rtmp/rtsp/udp/...) are skipped and shown as 不支持测速.
  * P8   save_line_times drops entries older than 7 days and prunes lineTimes.
  * UX-C curl exit 28 / timeout wording -> 超时, other failures -> 失败; IPv6
         hosts are shown with their brackets; the fastest healthy line is
         marked 最快, results are sorted fastest-first, and display positions
         map back to the original row.lines index on play.
"""
import re
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import lua_to_py, MULTILINE_PLAYLIST  # noqa: E402
from test_audit import (  # noqa: E402
    AuditTestCase, FAST, ALPHA, channel_urls, plain, ass_lines, m3u,
)
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402

RETRO = {"theme": "mono", "splash": "0", "timeout": 10}

UA_PLAYLIST = (
    "#EXTM3U\n"
    '#EXTINF:-1 tvg-name="UA" group-title="测试",UA\n'
    "#EXTVLCOPT:http-user-agent=CustomUA/1.0\n"
    "#EXTVLCOPT:http-referrer=https://ref.example/page\n"
    "http://example.test/ua/1.m3u8\n"
    '#EXTINF:-1 tvg-name="UA" group-title="测试",UA\n'
    "http://example.test/ua/2.m3u8\n"
    '#EXTINF:-1 tvg-name="UA" group-title="测试",UA\n'
    "#EXTVLCOPT:http-referrer=https://ref2.example/\n"
    "http://example.test/ua/3.m3u8\n"
)

MIXED_SCHEME_PLAYLIST = (
    "#EXTM3U\n"
    '#EXTINF:-1 tvg-name="Mixed" group-title="测试",Mixed\n'
    "http://example.test/mix/1.m3u8\n"
    '#EXTINF:-1 tvg-name="Mixed" group-title="测试",Mixed\n'
    "rtmp://example.test/live/2\n"
    '#EXTINF:-1 tvg-name="Mixed" group-title="测试",Mixed\n'
    "udp://239.1.1.1:1234\n"
    '#EXTINF:-1 tvg-name="Mixed" group-title="测试",Mixed\n'
    "rtsp://[2409:8a55:1234:5678::1]:8554/live/4\n"
)

NONHTTP_PLAYLIST = (
    "#EXTM3U\n"
    '#EXTINF:-1 tvg-name="RTMP" group-title="测试",RTMP\n'
    "rtmp://example.test/live/1\n"
    '#EXTINF:-1 tvg-name="RTMP" group-title="测试",RTMP\n'
    "rtsp://example.test/live/2\n"
)

IPV6_PLAYLIST = m3u([
    ("IPv6", "测试", [
        "http://[2409:8a55:1234:5678::1]:8080/live/1.m3u8",
        "https://[2001:db8::2]/live/2.m3u8",
    ]),
])

FIVE_LINE_URLS = channel_urls("Alpha", 5)
FIVE_LINE_PLAYLIST = m3u([("Alpha", "测试", FIVE_LINE_URLS)])

# tv.lua keeps `state` local; read it through a global renderer's upvalue, the
# same way the retro tests read _BITMAP_TEXTS.  Used only for deep assertions
# (lineTimes sentinels, picker display index, unmodified row.lines).
STATE_EXPR = (
    "(function()\n"
    "  local fns = { draw_bitmap_modal, draw_play_overlay, draw_bitmap_list, draw_bitmap_splash }\n"
    "  for _, f in ipairs(fns) do\n"
    "    if type(f) == 'function' then\n"
    "      for i = 1, 80 do\n"
    "        local n, v = debug.getupvalue(f, i)\n"
    "        if not n then break end\n"
    "        if n == 'state' then return v end\n"
    "      end\n"
    "    end\n"
    "  end\n"
    "end)()"
)

ROW_RE = re.compile(r"^线路 (\d+)")


def state_table(h):
    """Reach tv.lua's local `state` via a global renderer's upvalue (test only)."""
    st = h.eval(STATE_EXPR)
    if st is None:
        raise AssertionError("tv.lua state upvalue not found on a global renderer")
    return st


def modern_rows(h):
    """Visible modern picker rows as text, top to bottom."""
    rows = [(int(l["pos"][1]), l["text"]) for l in ass_lines(h.screen)
            if l["pos"] and ROW_RE.match(l["text"])]
    rows.sort()
    return [text for _, text in rows]


def focused_line(h):
    """Text of the modern picker row carrying the focus-bar bold tag."""
    for l in ass_lines(h.screen):
        if l["pos"] and ROW_RE.match(l["text"]) and r"\b1" in l["raw"]:
            return l["text"]
    return None


def retro_rows(h):
    """Visible retro bitmap picker rows as text, top to bottom."""
    raw = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
    seen, rows = set(), []
    for t in raw:
        s = str(t.get("s", ""))
        if re.match(r"^(?:► )?线路 \d+", s) and s not in seen:
            seen.add(s)
            rows.append((int(t.get("y", 0)), s))
    rows.sort()
    return [s for _, s in rows]


def seed_line_times(entries):
    """entries: [(url, ms, age_seconds)] -> line_times.txt content."""
    now = int(time.time())
    return "".join("%d\t%d\t%s\n" % (ms, now - age, url) for url, ms, age in entries)


class TestP5ProbeParity(AuditTestCase):
    def test_curl_probe_uses_playback_user_agent_and_referer(self):
        h = self.boot(UA_PLAYLIST, settings=FAST)
        h.press("X")
        h.press("Y")
        self.assertEqual(len(h.async_calls), 1)
        args = h.async_calls[0]["args"]["args"]
        self.assertEqual(args[0], "curl")
        self.assertEqual(args[args.index("-A") + 1], "CustomUA/1.0")
        self.assertEqual(args[args.index("-e") + 1], "https://ref.example/page")
        self.assertEqual(args[-1], "http://example.test/ua/1.m3u8")

        h.complete_subprocess(index=0, status=0, stdout="0.60\n")
        args = h.async_calls[1]["args"]["args"]
        self.assertEqual(args[args.index("-A") + 1], "Mozilla/5.0",
                         "no channel UA => the same default as apply_http_options")
        self.assertNotIn("-e", args, "no referrer => no -e (playback sets an empty referrer)")

        h.complete_subprocess(index=1, status=0, stdout="0.70\n")
        args = h.async_calls[2]["args"]["args"]
        self.assertEqual(args[args.index("-A") + 1], "Mozilla/5.0")
        self.assertEqual(args[args.index("-e") + 1], "https://ref2.example/")

        h.complete_subprocess(index=2, status=0, stdout="0.80\n")
        self.assertEqual(len(h.async_calls), 3)

        # The same values are what playback applies: line 1 is fastest, so A
        # from the channel list loads it and sets the identical mpv properties.
        h.press("B")
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/ua/1.m3u8")
        self.assertEqual(h.get_prop("user-agent"), "CustomUA/1.0")
        self.assertEqual(h.get_prop("referrer"), "https://ref.example/page")

    def test_non_http_lines_are_skipped_and_shown_as_unsupported(self):
        h = self.boot(MIXED_SCHEME_PLAYLIST, settings=FAST)
        h.press("X")
        before = plain(h.screen)
        self.assertIn("线路 2 · 不支持测速", before)
        self.assertIn("线路 3 · 不支持测速", before)
        self.assertIn("线路 4 · 不支持测速", before)
        self.assertNotIn("超时", before)
        self.assertNotIn("失败", before)

        h.press("Y")
        self.assertEqual(len(h.async_calls), 1, "only the http line should be probed")
        self.assertEqual(h.async_calls[0]["args"]["args"][-1], "http://example.test/mix/1.m3u8")
        h.complete_subprocess(index=0, status=0, stdout="1.0\n")
        self.assertEqual(len(h.async_calls), 1, "rtmp/udp/rtsp lines must not launch curl")
        text = plain(h.screen)
        self.assertIn("线路 1 · 1.0 秒 · 最快", text)
        self.assertIn("线路 2 · 不支持测速", text)
        self.assertIn("线路 3 · 不支持测速", text)
        self.assertIn("线路 4 · 不支持测速", text)
        self.assertNotIn("超时", text)
        self.assertNotIn("失败", text)

        st = state_table(h)
        lt = lua_to_py(st.lineTimes)
        self.assertEqual(lt["rtmp://example.test/live/2"]["ms"], -3)
        self.assertEqual(lt["udp://239.1.1.1:1234"]["ms"], -3)
        self.assertEqual(lt["rtsp://[2409:8a55:1234:5678::1]:8554/live/4"]["ms"], -3)
        self.assertFalse(st.lineCheck.busy)
        self.assertEqual(st.lineCheck.done, 4)
        self.assertEqual(st.fastest_line_index(st.picker.row), 1,
                         "negative sentinels must never win fastest_line_index")
        h.press("B")
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/mix/1.m3u8")

    def test_all_non_http_channel_finishes_without_any_curl(self):
        h = self.boot(NONHTTP_PLAYLIST, settings=FAST)
        h.press("X")
        h.press("Y")
        self.assertEqual(len(h.async_calls), 0, "no probe may be launched for rtmp/rtsp")
        st = state_table(h)
        self.assertFalse(st.lineCheck.busy)
        self.assertEqual(st.lineCheck.done, 2)
        text = plain(h.screen)
        self.assertIn("线路 1 · 不支持测速", text)
        self.assertIn("线路 2 · 不支持测速", text)
        self.assertNotIn("最快", text)
        self.assertIsNone(st.fastest_line_index(st.picker.row))
        h.press("B")
        h.press("A")
        self.assertEqual(h.last_load, "rtmp://example.test/live/1")


class TestUXCLineCheckWording(AuditTestCase):
    def test_timeout_and_failure_are_distinguished_and_ordered(self):
        h = self.boot(FIVE_LINE_PLAYLIST, settings=FAST)
        h.press("X")
        h.press("Y")
        h.complete_subprocess(index=0, status=28, stdout="")
        h.complete_subprocess(index=1, status=7, stdout="", error_string="Connection refused")
        h.complete_subprocess(index=2, status=0, stdout="0.90\n")
        h.complete_subprocess(index=3, status=7, stdout="", error_string="Operation timed out")
        h.complete_subprocess(index=4, status=0, stdout="1.50\n")
        text = plain(h.screen)
        self.assertIn("线路 1 · 超时", text)
        self.assertIn("线路 2 · 失败", text)
        self.assertIn("线路 3 · 0.9 秒 · 最快", text)
        self.assertIn("线路 4 · 超时", text)
        self.assertIn("线路 5 · 1.5 秒", text)
        self.assertNotIn("线路 1 · 失败", text)
        self.assertNotIn("线路 2 · 超时", text)
        self.assertEqual([ROW_RE.match(t).group(1) for t in modern_rows(h)],
                         ["3", "5", "1", "2", "4"],
                         "healthy lines first (fastest first), failures after in row order")
        st = state_table(h)
        lt = lua_to_py(st.lineTimes)
        self.assertEqual(lt[FIVE_LINE_URLS[0]]["ms"], -1, "curl exit 28 => timeout sentinel")
        self.assertEqual(lt[FIVE_LINE_URLS[1]]["ms"], -2, "refused => failed sentinel")
        self.assertEqual(lt[FIVE_LINE_URLS[3]]["ms"], -1, "timeout wording => timeout sentinel")

        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        h2.press("X")
        text2 = plain(h2.screen)
        self.assertIn("线路 1 · 超时", text2)
        self.assertIn("线路 2 · 失败", text2)
        self.assertIn("线路 3 · 0.9 秒 · 最快", text2)
        self.assertIn("线路 4 · 超时", text2)
        self.assertEqual([ROW_RE.match(t).group(1) for t in modern_rows(h2)],
                         ["3", "5", "1", "2", "4"])

    def test_ipv6_host_is_not_truncated_in_modern_and_retro_pickers(self):
        h = self.boot(IPV6_PLAYLIST, settings=FAST)
        h.press("X")
        text = plain(h.screen)
        self.assertIn("[2409:8a55:1234:5678::1]:8080", text)
        self.assertIn("[2001:db8::2]", text)
        self.assertNotIn("[2409\n", text)

        hb = self.boot(IPV6_PLAYLIST, settings=RETRO, preload_script=BITMAP_RECORDER)
        hb.press("X")
        joined = "\n".join(bitmap_texts(hb))
        self.assertIn("[2409:8a55:1234:5678::1]:8080", joined)
        self.assertIn("[2001:db8::2]", joined)


class TestUXCSortedPicker(AuditTestCase):
    def _check_alpha(self, h, times=("1.20\n", "0.45\n", "1.50\n")):
        h.press("X")
        h.press("Y")
        self.assertEqual(len(h.async_calls), 1)
        for i, out in enumerate(times):
            h.complete_subprocess(index=i, status=0, stdout=out)

    def test_fastest_line_is_marked_and_results_sorted_without_reordering_row(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("X")
        st = state_table(h)
        original = list(lua_to_py(st.picker.row.lines))
        h.press("Y")
        for i, out in enumerate(("1.20\n", "0.45\n", "1.50\n")):
            h.complete_subprocess(index=i, status=0, stdout=out)
        rows = modern_rows(h)
        self.assertEqual(rows, ["线路 2 · 0.5 秒 · 最快", "线路 1 · 1.2 秒", "线路 3 · 1.5 秒"])
        self.assertEqual(sum("最快" in r for r in rows), 1, "exactly one 最快 marker")
        self.assertEqual(list(lua_to_py(st.picker.row.lines)), original,
                         "row.lines must keep its original order for play/goodlines/tried")
        self.assertEqual(int(st.picker.index), 1, "display position 1 is the fastest line")
        self.assertEqual(focused_line(h), "线路 2 · 0.5 秒 · 最快")
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[1], "A plays fastest original line via the mapping")

    def test_display_position_maps_back_to_original_index_for_play(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._check_alpha(h)
        h.press("DOWN")  # display row 2 == original line 1 (1.2 s)
        self.assertEqual(focused_line(h), "线路 1 · 1.2 秒")
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0])

    def test_picker_reopens_on_fastest_after_restart(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._check_alpha(h)
        h.press("B")
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        h2.press("X")
        self.assertEqual(modern_rows(h2)[0], "线路 2 · 0.5 秒 · 最快")
        self.assertEqual(focused_line(h2), "线路 2 · 0.5 秒 · 最快")
        h2.press("A")
        self.assertEqual(h2.last_load, ALPHA[1])

    def test_goodline_marker_and_priority_survive_sorted_display(self):
        lt = seed_line_times([(ALPHA[0], 1200, 60), (ALPHA[1], 450, 60), (ALPHA[2], 1500, 60)])
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, goodlines={"Alpha": ALPHA[2]},
                      home_files={"line_times.txt": lt})
        h.press("X")
        self.assertEqual(modern_rows(h),
                         ["线路 2 · 0.5 秒 · 最快", "线路 1 · 1.2 秒", "线路 3 · 1.5 秒"])
        self.assertEqual(focused_line(h), "线路 3 · 1.5 秒",
                         "the remembered goodline still opens focused after sorting")
        good_y = self.lineStarting(h, "线路 3")["pos"][1]
        marks = [l for l in ass_lines(h.screen) if l["text"] == "►"]
        self.assertTrue(any(l["pos"] and l["pos"][1] == good_y for l in marks),
                        "► should mark the goodline row")
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[2], "choosing the focused goodline still plays it")

    def test_retro_picker_sorted_marked_and_maps_selection(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=RETRO, preload_script=BITMAP_RECORDER)
        h.press("X")
        h.press("Y")
        h.complete_subprocess(index=0, status=0, stdout="1.20\n")
        h.complete_subprocess(index=1, status=0, stdout="0.45\n")
        reset_bitmap_texts(h)
        h.complete_subprocess(index=2, status=0, stdout="1.50\n")
        rows = retro_rows(h)
        self.assertEqual(len(rows), 3)
        self.assertIn("线路 2 · 0.5 秒 · 最快", rows[0])
        self.assertIn("线路 1 · 1.2 秒", rows[1])
        self.assertIn("线路 3 · 1.5 秒", rows[2])
        h.press("DOWN")  # display row 2 -> original line 1
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0],
                         "retro display position 2 maps back to original line 1")

    def test_retro_goodline_marker_survives_sorted_display(self):
        lt = seed_line_times([(ALPHA[0], 1200, 60), (ALPHA[1], 450, 60), (ALPHA[2], 1500, 60)])
        h = self.boot(MULTILINE_PLAYLIST, settings=RETRO, preload_script=BITMAP_RECORDER,
                      goodlines={"Alpha": ALPHA[2]}, home_files={"line_times.txt": lt})
        h.press("X")
        rows = retro_rows(h)
        self.assertTrue(rows[0].startswith("线路 2 · 0.5 秒 · 最快"), rows[0])
        self.assertTrue(rows[2].startswith("► 线路 3 · 1.5 秒"), rows[2])
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[2])


class TestP8LineTimesPruning(AuditTestCase):
    def test_save_drops_entries_older_than_seven_days_and_prunes_state(self):
        now = int(time.time())
        old_at = now - 8 * 24 * 3600
        fresh_at = now - 3600
        fresh_url = "http://example.test/fresh/kept.m3u8"
        content = (
            "%d\t%d\t%s\n" % (100, old_at, "http://example.test/old/gone.m3u8")
            + "%d\t%d\t%s\n" % (55, old_at, "http://example.test/old/gone2.m3u8")
            + "%d\t%d\t%s\n" % (900, fresh_at, fresh_url)
            + "%d\t%d\t%s\n" % (777, old_at, ALPHA[1])
        )
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST,
                      home_files={"line_times.txt": content})
        h.press("X")
        before = plain(h.screen)
        self.assertNotIn("0.8 秒", before, "the expired 777 ms entry is ignored when reading")
        self.assertEqual(modern_rows(h), ["线路 1", "线路 2", "线路 3"])
        h.press("Y")
        for i, out in enumerate(("1.0\n", "0.8\n", "1.2\n")):
            h.complete_subprocess(index=i, status=0, stdout=out)

        st = state_table(h)
        lt = lua_to_py(st.lineTimes)
        self.assertNotIn("http://example.test/old/gone.m3u8", lt, "state.lineTimes is pruned too")
        self.assertNotIn("http://example.test/old/gone2.m3u8", lt)
        self.assertIn(fresh_url, lt, "a fresh entry is kept")
        self.assertEqual(lt[fresh_url]["ms"], 900)
        self.assertEqual(lt[fresh_url]["at"], fresh_at)

        saved = h.read_home("line_times.txt") or ""
        self.assertNotIn("old/gone", saved, "expired entries are dropped from the file")
        self.assertIn("%d\t%d\t%s" % (900, fresh_at, fresh_url), saved)
        for url in ALPHA:
            self.assertIn(url, saved)
        self.assertEqual(len(saved.splitlines()), 4, "3 new results + the fresh kept entry")
        self.assertEqual(saved.splitlines(), sorted(saved.splitlines()), "format stays sorted")
        self.assertEqual(st.lineTimesDisk, saved)

        # Content-dirty check: a second save with no changes must not rewrite.
        before_renames = len(h.renames)
        st.save_line_times()
        self.assertEqual(len(h.renames), before_renames, "unchanged content must not be rewritten")

    def test_all_expired_entries_become_an_empty_saved_file(self):
        now = int(time.time())
        content = "%d\t%d\t%s\n" % (100, now - 8 * 24 * 3600, "http://example.test/old/gone.m3u8")
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST,
                      home_files={"line_times.txt": content})
        st = state_table(h)
        st.save_line_times()
        self.assertEqual(h.read_home("line_times.txt"), "")
        self.assertEqual(lua_to_py(st.lineTimes), {})
        before_renames = len(h.renames)
        st.save_line_times()
        self.assertEqual(len(h.renames), before_renames,
                         "the empty content matches lineTimesDisk, so no rewrite")


if __name__ == "__main__":
    unittest.main()
