# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-2 regression tests for Tern TV (drives the real src/tv.lua in LuaJIT).

Covers the three high findings and two UX findings from tern-tv/AUDIT-2.md:

  * N1  a 3-line channel with one normal drop every ~30 min recovers every time
        over a multi-hour session and never shows a false "cannot play" screen.
  * N2  a channel listed in two groups appears in both groups, and failover uses
        all of its lines (including lines listed under the other group).
  * N3  the modern playback hint bar has an opaque panel/background behind it.
  * UX1 playback hints list L2/R2 音量, add-source hints list B 返回, and no
        footer hint list is silently truncated on any screen.
  * UX4 every Chinese character used in UI strings exists in both glyph atlases
        (glyphs_unifont.lua for the Unifont themes and glyphs_fusion.lua for mono).

Every test asserts the *desired* AUDIT-2 behaviour, not today's output.

    $env:PYTHONPATH = "$PWD/.tools/lupa"
    python tern-tv/tests/test_audit2.py -v
"""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import (  # noqa: E402
    HarnessTestCase,
    DEFAULT_PLAYLIST,
    MULTILINE_PLAYLIST,
    lua_to_py,
    plain_overlay,
)
from test_audit import AuditTestCase, ass_lines, plain, m3u, FAST, ALPHA  # noqa: E402

PROJECT = HERE.parent
SRC = PROJECT / "src"

# ----------------------------------------------------------------- fixtures ---

# N1: a normal drop is one end-file "eof" every 30 simulated minutes; the
# audit reproduced the false failure after 6 drops (3 hours) on a 3-line channel.
N1_STABLE_SECONDS = 30 * 60
N1_DROPS = 8  # 4 simulated hours

# N2: CCTV-5 is listed under 央视 and 体育; its lines are split across the two
# groups and interleaved with other channels. CCTV-1 also has two lines.
CCTV5_URLS = [
    "http://example.test/c5/yt1.m3u8",
    "http://example.test/c5/ty1.m3u8",
    "http://example.test/c5/yt2.m3u8",
    "http://example.test/c5/ty2.m3u8",
]
CCTV1_URLS = ["http://example.test/c1/1.m3u8", "http://example.test/c1/2.m3u8"]
TWO_GROUP_PLAYLIST = m3u([
    ("CCTV-1", "央视", "http://example.test/c1/1.m3u8"),
    ("CCTV-5", "央视", "http://example.test/c5/yt1.m3u8"),
    ("CCTV-5", "体育", "http://example.test/c5/ty1.m3u8"),
    ("CCTV-1", "央视", "http://example.test/c1/2.m3u8"),
    ("CCTV-5", "央视", "http://example.test/c5/yt2.m3u8"),
    ("CCTV-5", "体育", "http://example.test/c5/ty2.m3u8"),
    ("体育其他", "体育", "http://example.test/other/1.m3u8"),
])


# ------------------------------------------------------------- ASS helpers ---
# The modern playback overlay is an ASS document. Text lines carry \pos(x,y);
# U.rect/U.box draw filled vector shapes (\p1) as "m x y l x1 y1 ..." paths.

ASS_POS_RE = re.compile(r"\\pos\((\d+),(\d+)\)")
ASS_COLOUR_RE = re.compile(r"\\1?c&H([0-9A-Fa-f]{6})&")
ASS_ALPHA_RE = re.compile(r"\\1?a&H([0-9A-Fa-f]{1,2})&")
ASS_TAG_RE = re.compile(r"\{[^}]*\}")


def ass_colour_rgb(raw):
    """RGB tuple for an ASS colour override (ASS stores BGR), or None."""
    m = ASS_COLOUR_RE.search(raw)
    if not m:
        return None
    bgr = m.group(1)
    return (int(bgr[4:6], 16), int(bgr[2:4], 16), int(bgr[0:2], 16))


def ass_items(screen):
    """Split an ASS overlay into text items and filled vector shapes (in draw order)."""
    items = []
    for index, raw in enumerate(str(screen or "").splitlines()):
        pos_m = ASS_POS_RE.search(raw)
        pos = (int(pos_m.group(1)), int(pos_m.group(2))) if pos_m else None
        payload = raw.split("}", 1)[1] if "}" in raw else raw
        if "\\p1" in raw:
            nums = [int(n) for n in re.findall(r"-?\d+", payload)]
            pts = list(zip(nums[0::2], nums[1::2]))
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            alpha = ASS_ALPHA_RE.search(raw)
            opaque = alpha is None or int(alpha.group(1), 16) == 0
            items.append({
                "line": index, "shape": True, "pos": pos, "text": "", "raw": raw,
                "x0": min(xs), "y0": min(ys), "x1": max(xs), "y1": max(ys),
                "w": max(xs) - min(xs), "h": max(ys) - min(ys),
                "rgb": ass_colour_rgb(raw), "opaque": opaque,
            })
        else:
            text = ASS_TAG_RE.sub("", raw).strip()
            if not text or text.startswith("m "):
                continue
            items.append({"line": index, "shape": False, "pos": pos, "text": text, "raw": raw})
    return items


def _srgb_linear(value):
    v = value / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (_srgb_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def list_labels(h):
    """Channel-list row labels (drawn at x=102, like test_audit's list checks)."""
    return [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][0] == 102]


# --------------------------------------------------------- UX1 hint recorder ---
# UX1 is about U.hints dropping items from the end until the row fits. Wrap the
# real U.hints before tv.lua loads it and record, for every call, how many hint
# items it was given, how many it rendered, the width, and the items themselves.
# The recorded count does not depend on tv.lua's wording, so the "no screen
# truncates" tour keeps working when hint lists are reworded or consolidated.

HINT_RECORDER = r'''
local U = require("ui")
local orig = U.hints
_HINT_CALLS = {}
U.hints = function(out, x, y, w, hints, ...)
  local items = {}
  for i = 1, #hints do
    local it = hints[i]
    if type(it) == "table" then
      items[i] = tostring(it[1]) .. " " .. tostring(it[2])
    else
      items[i] = tostring(it)
    end
  end
  local before = (type(out) == "table") and #out or 0
  local n, total = orig(out, x, y, w, hints, ...)
  local added = ((type(out) == "table") and #out or 0) - before
  _HINT_CALLS[#_HINT_CALLS + 1] = {
    count = #hints, shown = n, added = added, w = w, x = x, y = y, total = total, items = items,
  }
  return n, total
end
'''


def hint_calls(h):
    raw = lua_to_py(h.eval("_HINT_CALLS"))
    return raw if isinstance(raw, list) else []


def reset_hint_calls(h):
    h.execute("_HINT_CALLS = {}")


def shown_hints(call):
    """How many hint items U.hints actually rendered (from its return, or #out growth)."""
    shown = call.get("shown")
    if isinstance(shown, (int, float)):
        return int(shown)
    added = call.get("added")
    if isinstance(added, (int, float)):
        return int(added) // 2
    return None


def describe_call(call):
    return "w=%s y=%s shown=%s/%s items=[%s]" % (
        call.get("w"), call.get("y"), shown_hints(call), call.get("count"), " | ".join(call.get("items") or []))


# ============================================================ N1 long session =
class TestN1LongSessionRecovery(AuditTestCase):
    """AUDIT-2 N1: a 3-line channel with one normal drop per ~30 min must keep
    recovering for hours; failed lines must be forgotten after stable playback."""

    def _play_alpha(self, h):
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0], "A on the first row should play Alpha line 1")
        h.finish_load()

    def _assert_not_failed(self, h, where):
        text = plain_overlay(h.screen)
        for bad in ("暂时无法播放", "都没有响应", "所有线路"):
            self.assertNotIn(bad, text, "N1: %s showed a false failure screen: %r" % (where, text[:400]))

    def test_three_line_channel_recovers_from_half_hourly_drops_for_four_hours(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._play_alpha(h)
        self.assertEqual(h.loads(), [ALPHA[0]])
        for drop in range(1, N1_DROPS + 1):
            h.advance(N1_STABLE_SECONDS)  # ~30 min of normal stable viewing on the current line
            before = len(h.loads())
            h.emit_end_file("eof", entry_id=h.entry_id())  # one normal stream drop
            self._assert_not_failed(h, "drop %d of %d" % (drop, N1_DROPS))
            self.assertGreaterEqual(
                len(h.loads()), before + 1,
                "N1: drop %d of %d (after %d min of stable playback) did not start a recovery load; "
                "loads=%r logs=%r" % (drop, N1_DROPS, drop * 30, h.loads(), h.log_lines()[-8:]))
            self.assertIn(h.last_load, ALPHA,
                          "N1: drop %d loaded a URL outside the Alpha channel: %r" % (drop, h.last_load))
            h.finish_load()
            self._assert_not_failed(h, "after recovering from drop %d" % drop)
        self.assertGreaterEqual(len(h.loads()), 1 + N1_DROPS,
                                "N1: every half-hour drop should recover; loads=%r" % h.loads())
        # And the session is still healthy after the last recovery.
        h.advance(N1_STABLE_SECONDS)
        self._assert_not_failed(h, "30 min after the last recovery")

    def test_drop_after_a_stable_session_reconnects_the_same_line_first(self):
        # AUDIT-2 N1 also notes: "Each drop also moves to a different line
        # instead of reconnecting first." A drop after 30 min of stable viewing
        # must not consume another line from the tried set.
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._play_alpha(h)
        for drop in (1, 2):
            h.advance(N1_STABLE_SECONDS)
            h.emit_end_file("eof", entry_id=h.entry_id())
            self._assert_not_failed(h, "drop %d" % drop)
            self.assertIn(h.last_load, ALPHA)
            h.finish_load()
        self.assertEqual(
            h.loads(), [ALPHA[0], ALPHA[0], ALPHA[0]],
            "N1: after 30 min of stable playback the next EOF should reconnect the same line first; "
            "switching lines on every drop burns through the tried set. loads=%r" % h.loads())


# ================================================= N2 channels in two groups =
class TestN2ChannelInTwoGroups(AuditTestCase):
    """AUDIT-2 N2: one row per (group, channel); each row keeps every line of
    the channel for failover, including lines listed under the other group."""

    def test_channel_listed_in_two_groups_appears_in_both_groups(self):
        h = self.boot(TWO_GROUP_PLAYLIST, settings=FAST)
        self.assertIn("第 1 / 2 组", plain(h.screen))
        labels_cctv = list_labels(h)
        self.assertEqual(labels_cctv, ["CCTV-1", "CCTV-5"],
                         "央视 tab should list each channel once; got %r" % labels_cctv)
        h.press("DOWN")  # select CCTV-5 in 央视
        self.assertIn("CCTV-5", plain(h.screen))
        self.assertIn("4 条线路", plain(h.screen),
                      "央视's CCTV-5 row should carry all 4 lines of the channel for failover")
        h.press("RIGHT")  # 央视 -> 体育 tab
        self.assertIn("第 2 / 2 组", plain(h.screen), "RIGHT should move to 体育 tab: %r" % plain(h.screen)[:300])
        labels_sport = list_labels(h)
        self.assertEqual(labels_sport, ["CCTV-5", "体育其他"],
                         "N2: 体育频道 lost its copy of CCTV-5 (or got duplicates); got %r" % labels_sport)
        h.press("DOWN", labels_sport.index("CCTV-5"))
        self.assertIn("4 条线路", plain(h.screen),
                      "体育's CCTV-5 row should carry all 4 lines of the channel for failover")

    def _exhaust_cctv5(self, h, group_name):
        """Fail every line of the currently playing CCTV-5 row and check all 4 were used."""
        self.assertIn(h.last_load, CCTV5_URLS,
                      "N2: playing CCTV-5 from %s loaded %r, not one of its lines" % (group_name, h.last_load))
        loaded = [h.last_load]
        for i in range(len(CCTV5_URLS) - 1):
            eid = h.finish_load()
            h.emit_end_file("error", entry_id=eid)
            self.assertEqual(
                len(h.loads()), len(loaded) + 1,
                "N2: failover %d from %s did not load another line (loaded so far %r); logs=%r" % (
                    i + 1, group_name, loaded, h.log_lines()[-8:]))
            self.assertIn(h.last_load, CCTV5_URLS,
                          "N2: failover from %s left the channel: %r" % (group_name, h.last_load))
            loaded.append(h.last_load)
        self.assertEqual(
            sorted(loaded), sorted(CCTV5_URLS),
            "N2: failing over from the %s copy of CCTV-5 must try all %d lines (both groups), got %r" % (
                group_name, len(CCTV5_URLS), loaded))
        # One more failure exhausts the channel: the dialog talks about 4 lines.
        eid = h.finish_load()
        h.emit_end_file("error", entry_id=eid)
        text = plain(h.screen)
        self.assertIn("暂时无法播放", text, "N2: exhausting all 4 lines should show the failure dialog: %r" % text[:300])
        self.assertIn("4 条线路", text,
                      "N2: failure dialog should count all 4 lines of the channel: %r" % text[:300])

    def test_failover_from_second_group_uses_all_lines_of_the_channel(self):
        h = self.boot(TWO_GROUP_PLAYLIST, settings=FAST)
        h.press("RIGHT")  # 体育 tab
        labels = list_labels(h)
        self.assertIn("CCTV-5", labels, "N2: CCTV-5 missing from 体育频道; labels=%r" % labels)
        h.press("DOWN", labels.index("CCTV-5"))
        h.press("A")
        self._exhaust_cctv5(h, "体育频道")

    def test_failover_from_first_group_uses_all_lines_of_the_channel(self):
        h = self.boot(TWO_GROUP_PLAYLIST, settings=FAST)
        labels = list_labels(h)
        self.assertIn("CCTV-5", labels, "CCTV-5 missing from 央视; labels=%r" % labels)
        h.press("DOWN", labels.index("CCTV-5"))
        h.press("A")
        self._exhaust_cctv5(h, "央视频道")


# ================================================ N3 hint bar background =====
class TestN3PlaybackHintBarBackground(AuditTestCase):
    """AUDIT-2 N3: modern playback hints are bare text over video; the bar needs
    an opaque panel/background behind it so yellow/white text stays readable."""

    def test_modern_playback_hint_bar_has_an_opaque_panel_behind_it(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.finish_load()
        h.advance(3.2)  # channel banner gone; the playback hint bar remains
        items = ass_items(h.screen)
        hint_text = [it for it in items if not it["shape"] and it["pos"] and it["pos"][1] >= 700]
        texts = [it["text"] for it in hint_text]
        self.assertGreaterEqual(len(hint_text), 4,
                                "expected the modern playback hint bar at the bottom; got %r" % texts)
        self.assertTrue(any("换台" in t for t in texts),
                        "playback hint bar not found in the bottom row; got %r" % texts)
        anchors = [it["pos"] for it in hint_text]
        first_hint_line = min(it["line"] for it in hint_text)

        shapes = [it for it in items if it["shape"] and it["line"] < first_hint_line and it["opaque"]]
        covering = [
            s for s in shapes
            if s["w"] >= 300 and s["h"] >= 24
            and all(s["x0"] <= ax <= s["x1"] and s["y0"] <= ay <= s["y1"] for ax, ay in anchors)
        ]
        self.assertTrue(
            covering,
            "N3: no opaque panel/background rectangle is drawn behind the modern playback hint bar. "
            "Hint texts at %r; opaque shapes before the hints: %r" % (
                anchors, [(s["x0"], s["y0"], s["x1"], s["y1"], s["rgb"]) for s in shapes]))
        panel = covering[-1]  # last covering rect drawn before the text = the fill behind it
        self.assertIsNotNone(panel["rgb"], "could not read the panel fill colour")
        for it in hint_text:
            fg = ass_colour_rgb(it["raw"])
            if fg is None:
                continue
            ratio = contrast_ratio(fg, panel["rgb"])
            self.assertGreaterEqual(
                ratio, 4.5,
                "N3: hint text %r (RGB %r) has only %.1f:1 contrast against its panel (RGB %r)" % (
                    it["text"], fg, ratio, panel["rgb"]))


# ================================================================ UX1 hints ===
class TestUX1HintBars(AuditTestCase):
    """AUDIT-2 UX1: hint bars must not silently drop items. Playback must list
    L2/R2 音量 and add-source must list B 返回; no footer hint list may truncate."""

    def test_playback_hint_bar_lists_volume_and_truncates_nothing(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, preload_script=HINT_RECORDER)
        reset_hint_calls(h)
        h.press("A")
        h.finish_load()
        h.advance(3.2)
        footer = [c for c in hint_calls(h) if c["w"] >= 900 and c["y"] >= 600]
        self.assertTrue(footer, "playback should draw its hint bar through U.hints; calls=%r" % hint_calls(h))
        for c in footer:
            self.assertEqual(
                shown_hints(c), c["count"],
                "UX1: playback hint bar silently dropped %s of %s items: %s" % (
                    (c["count"] - shown_hints(c)) if shown_hints(c) is not None else "?", c["count"], describe_call(c)))
        last = footer[-1]
        joined = " | ".join(last["items"])
        self.assertIn("L2/R2 音量", joined,
                      "UX1: playback hint bar must list L2/R2 音量; items=[%s]" % joined)
        row = [it["text"] for it in ass_items(h.screen) if not it["shape"] and it["pos"] and it["pos"][1] >= 700]
        self.assertIn("L2/R2", row, "UX1: L2/R2 key not visible in the playback hint row %r" % row)
        self.assertTrue(any("音量" in t for t in row),
                        "UX1: 音量 label not visible in the playback hint row %r" % row)
        self.assertTrue(any("同按 静音" in t for t in row),
                        "LAUNCH-ABOUT-MUTE: 同按 静音 not visible in the playback hint row %r" % row)

    def test_retro_playback_hint_strip_also_lists_volume_without_truncation(self):
        # UX1 applies to both playback renderers: the retro themes share
        # play_hint_items() and their text helper also drops items from the end
        # when the strip is too wide, so all seven actions must be visible.
        for theme in ("amber", "mono", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(MULTILINE_PLAYLIST, settings={"theme": theme, "splash": "0", "timeout": 10})
                h.press("A")
                h.finish_load()
                h.advance(3.2)
                text = plain(h.screen)
                compact = re.sub(r"\s+", "", text)
                for needle in ("换台", "换线", "暂停", "收藏", "返回", "信息", "L2/R2音量"):
                    self.assertIn(
                        needle, compact,
                        "UX1: %s playback hint strip is missing %r (silently truncated?); text=%r" % (
                            theme, needle, text[:300]))

    def test_add_source_hint_bar_lists_b_back_and_truncates_nothing(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, preload_script=HINT_RECORDER)
        h.press("START")
        h.press("DOWN")
        h.press("A")  # source picker (搜索频道 is first)
        reset_hint_calls(h)
        h.press("X")  # add-source screen
        self.assertIn("添加节目源", plain(h.screen), "X on the source picker should open add-source")
        footer = [c for c in hint_calls(h) if c["w"] >= 900 and c["y"] >= 600]
        self.assertTrue(footer, "add-source should draw its hint bar through U.hints; calls=%r" % hint_calls(h))
        for c in footer:
            self.assertEqual(
                shown_hints(c), c["count"],
                "UX1: add-source hint bar silently dropped %s of %s items: %s" % (
                    (c["count"] - shown_hints(c)) if shown_hints(c) is not None else "?", c["count"], describe_call(c)))
        last = footer[-1]
        joined = " | ".join(last["items"])
        self.assertIn("B 返回", joined,
                      "UX1: add-source hint bar must keep B 返回; items=[%s]" % joined)
        row = [it["text"] for it in ass_items(h.screen) if not it["shape"] and it["pos"] and it["pos"][1] >= 700]
        self.assertIn("B", row, "UX1: B key not visible in the add-source hint row %r" % row)
        self.assertIn("返回", row, "UX1: 返回 label not visible in the add-source hint row %r" % row)

    def test_no_footer_hint_list_is_truncated_on_any_screen(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, preload_script=HINT_RECORDER)
        state = {"seen": 0, "label": "boot"}

        def step(label, fn, at_least=1, contains=None):
            state["label"] = label
            fn()
            calls = hint_calls(h)
            new = calls[state["seen"]:]
            state["seen"] = len(calls)
            if at_least:
                self.assertGreaterEqual(
                    len(new), at_least,
                    "UX1 tour: expected a hint-bar render on %s; got none (screen=%r)" % (label, plain(h.screen)[:200]))
            for c in new:
                shown = shown_hints(c)
                self.assertIsNotNone(shown, "could not tell how many hints U.hints rendered on %s: %s" % (label, describe_call(c)))
                self.assertEqual(
                    shown, c["count"],
                    "UX1: hint bar on %s silently dropped %d of %d items: %s" % (
                        label, c["count"] - shown, c["count"], describe_call(c)))
            if contains is not None:
                self.assertIn(contains, plain(h.screen),
                              "UX1 tour: expected %r on %s; screen=%r" % (contains, label, plain(h.screen)[:300]))
            return new

        # The boot render already called U.hints once (the main list footer).
        step("main channel list", lambda: None, contains="全部分组")
        step("menu", lambda: h.press("START"), contains="Tern TV 菜单")
        step("settings (play tab)", lambda: (h.press("DOWN", 3), h.press("A")), at_least=3, contains="设置")
        step("settings tabs", lambda: [h.press("R1") for _ in range(3)], at_least=3)
        step("back to list", lambda: (h.press("B"), h.press("B")), at_least=2)
        step("source picker", lambda: (h.press("START"), h.press("DOWN"), h.press("A")), contains="节目源")
        step("add source", lambda: h.press("X"), contains="添加节目源")
        step("leave add source", lambda: (h.press("B"), h.press("B"), h.press("B")), at_least=2)
        step("hidden groups", lambda: (h.press("START"), h.press("DOWN", 3), h.press("A"),
                                       h.press("R1"), h.press("DOWN", 2), h.press("A")),
             contains="隐藏分组")
        step("leave hidden groups", lambda: (h.press("B"), h.press("B"), h.press("B")), at_least=2)
        step("log view", lambda: (h.press("START"), h.press("DOWN", 3), h.press("A"),
                                  h.press("R1", 3), h.press("DOWN"), h.press("A")),
             contains="运行日志")
        step("leave log view", lambda: (h.press("B"), h.press("B"), h.press("B")), at_least=2)
        step("about", lambda: (h.press("START"), h.press("DOWN", 4), h.press("A")), contains="关于 Tern TV")
        step("leave about", lambda: (h.press("B"), h.press("B")), at_least=1)
        step("confirm reset", lambda: (h.press("START"), h.press("DOWN", 3), h.press("A"),
                                       h.press("R1", 3), h.press("DOWN", 2), h.press("A")),
             contains="恢复默认设置？")
        step("cancel reset", lambda: (h.press("B"), h.press("B"), h.press("B")), at_least=2)
        step("line picker", lambda: h.press("X"), contains="线路选择")
        step("close line picker", lambda: h.press("B"))
        step("group picker", lambda: h.press("SELECT"), contains="全部分组")
        step("close group picker", lambda: h.press("B"))
        step("connecting card", lambda: (h.press("A"), h.advance(0.4)), contains="正在连接")
        step("playback hints", lambda: (h.finish_load(), h.advance(3.2)), contains="换台")
        step("playback hints + info", lambda: h.press("SELECT"), contains="播放信息")
        step("buffering card", lambda: (h.set_prop("paused-for-cache", True), h.advance(1.1)),
             at_least=2, contains="网络较慢，正在缓冲")
        step("buffering recovered", lambda: (h.set_prop("paused-for-cache", False), h.advance(0.2)))
        step("paused card", lambda: h.press("A"), at_least=2, contains="已暂停")
        step("resumed", lambda: h.press("A"))
        # Fail through Alpha's three lines to reach the failure dialog.
        for i in range(4):
            if "暂时无法播放" in plain(h.screen):
                break
            eid = h.entry_id()
            step("end-file error %d" % i, lambda eid=eid: h.emit_end_file("error", entry_id=eid), at_least=1)
            if "暂时无法播放" in plain(h.screen):
                break
            step("connecting after error %d" % i, lambda: (h.advance(0.4), h.finish_load()))
        self.assertIn("暂时无法播放", plain(h.screen),
                      "UX1 tour: expected the failure dialog after exhausting Alpha's lines; screen=%r" % plain(h.screen)[:300])

        # The first-run card's footer is another hint list; it must fit too.
        h2 = self.boot(None, settings=FAST, preload_script=HINT_RECORDER)
        calls = hint_calls(h2)
        self.assertTrue(calls, "first-run card should draw its hint footer through U.hints")
        for c in calls:
            self.assertEqual(shown_hints(c), c["count"],
                             "UX1: hint bar on the first-run card silently truncated: %s" % describe_call(c))


# ======================================================== UX4 glyph atlases ==
def _atlas_codepoints(path):
    text = path.read_text(encoding="utf-8")
    return {int(m) for m in re.findall(r"^\s*\[(\d+)\]\s*=\s*\{", text, re.M)}


def _lua_string_literals(path):
    """Contents of Lua string literals in a source file, ignoring comments.

    Handles -- line comments, --[[ ]] long comments, quoted strings with
    backslash escapes and [[ ]] / [=[ ]=] long strings so only text that can
    reach the screen is collected (comment prose is not a UI string).
    """
    src = path.read_text(encoding="utf-8", errors="replace")
    i, n = 0, len(src)
    out = []
    while i < n:
        c = src[i]
        if c == "-" and src.startswith("--", i):
            m = re.match(r"--\[(=*)\[", src[i:])
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, i + m.end())
                i = n if j < 0 else j + len(close)
            else:
                j = src.find("\n", i)
                i = n if j < 0 else j + 1
        elif c in "\"'":
            q = c
            j = i + 1
            buf = []
            while j < n:
                if src[j] == "\\":
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                if src[j] == q:
                    break
                buf.append(src[j])
                j += 1
            out.append("".join(buf))
            i = j + 1
        elif c == "[":
            m = re.match(r"\[(=*)\[", src[i:])
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, i + m.end())
                out.append(src[i + m.end(): n if j < 0 else j])
                i = n if j < 0 else j + len(close)
            else:
                i += 1
        else:
            i += 1
    return out


def ui_string_chars():
    """Set of every non-ASCII character that appears in a UI source string literal."""
    chars = set()
    for path in sorted(SRC.glob("*.lua")):
        if path.name.startswith("glyphs_"):
            continue  # generated font data, not UI text
        for literal in _lua_string_literals(path):
            chars.update(c for c in literal if ord(c) > 127)
    return chars


def is_chinese(c):
    return "\u4e00" <= c <= "\u9fff"


class TestUX4GlyphAtlases(AuditTestCase):
    """AUDIT-2 UX4: both pixel atlases must contain every Chinese character used
    in UI strings, so the mono theme (glyphs_fusion) and the Unifont themes
    (glyphs_unifont) never fall back to another font size for UI text."""

    ATLASES = ("glyphs_unifont.lua", "glyphs_fusion.lua")

    def _atlas(self, name):
        path = SRC / name
        self.assertTrue(path.is_file(), "missing glyph atlas: %s" % path)
        keys = _atlas_codepoints(path)
        self.assertGreater(len(keys), 500, "glyph atlas %s parsed as nearly empty (%d entries)" % (name, len(keys)))
        return keys

    def test_every_chinese_char_in_ui_strings_exists_in_both_atlases(self):
        chars = sorted(c for c in ui_string_chars() if is_chinese(c))
        self.assertGreater(len(chars), 100,
                           "sanity: expected to find the Chinese UI characters in tv.lua; metadata=%r" % (SRC,))
        for name in self.ATLASES:
            keys = self._atlas(name)
            missing = [c for c in chars if ord(c) not in keys]
            self.assertFalse(
                missing,
                "UX4: %d of %d Chinese characters used in UI strings are missing from %s: %s" % (
                    len(missing), len(chars), name, "".join(missing)))

    def test_every_non_ascii_ui_string_char_exists_in_both_atlases(self):
        # The same atlases also render arrows, quotes, bullets and CJK punctuation;
        # a missing one falls back to the other font size just like a missing hanzi.
        chars = sorted(ui_string_chars())
        self.assertGreater(len(chars), 100)
        for name in self.ATLASES:
            keys = self._atlas(name)
            missing = [c for c in chars if ord(c) not in keys]
            self.assertFalse(
                missing,
                "UX4: %d of %d non-ASCII UI characters are missing from %s: %s" % (
                    len(missing), len(chars), name, "".join(missing)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
