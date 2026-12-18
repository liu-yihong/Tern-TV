# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 F1: hide a wrong line from a channel (real src/tv.lua in LuaJIT).

Covers the whole design from AUDIT-5 F1:
  * line picker (X) advertises SELECT 隐藏线路; confirmation dialog title/text,
    safe default focus and the extra last-line warning;
  * after hiding: toast + picker title ("N 条线路 · 已隐藏 K"), picker stays open
    on the next line, last visible line closes the picker and removes the row;
  * hidden_lines.txt: one channel key<TAB>URL per line via Util.write_atomic,
    separate from settings.txt (恢复默认设置 and source reload leave it alone);
  * matching: same key and exact URL or URL without its query string;
  * filtering before buildRows: picker, list row counts, failover, 最快 and
    row_mode=line never see the line; rows merged across groups all lose it;
  * a hidden remembered goodline is cleared;
  * Settings → 维护 → 已隐藏线路 (value "N 条") opens the restore screen
    ("CCTV-5 · 112.30.73.119", A 恢复 / B 返回) in modern and retro themes.
"""
import json
import re
import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import LuaRuntime, SRC_DIR, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, m3u, plain, ass_lines  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_audit3_linecheck import focused_line, modern_rows, seed_line_times  # noqa: E402

# Ten lines for CCTV-5; line 3 is the wrong line in the AUDIT-5 example.
CCTV5_URLS = [
    "http://112.30.73.101/live/cctv5.m3u8?token=t1",
    "http://112.30.73.102/live/cctv5.m3u8?token=t2",
    "http://112.30.73.119/live/cctv5.m3u8?token=old",
] + ["http://112.30.73.%d/live/cctv5.m3u8?token=t%d" % (100 + i, i) for i in range(4, 11)]
CCTV1_URL = "http://example.test/live/cctv1.m3u8"
HIDDEN_LINE3 = "CCTV-5\thttp://112.30.73.119/live/cctv5.m3u8?token=old\n"


def cctv5_playlist(urls=None):
    return m3u([
        ("CCTV-5", "央视", urls or CCTV5_URLS),
        ("CCTV-1", "央视", CCTV1_URL),
    ])


F1_PLAYLIST = cctv5_playlist()


def rotated_playlist():
    """The same source after an update: every token in the query changed."""
    return cctv5_playlist([u.split("?")[0] + "?token=new%d" % i for i, u in enumerate(CCTV5_URLS, 1)])


def compact(s):
    return re.sub(r"\s+", "", s)


def focused(h):
    """Modern texts drawn in the focus-foreground colour."""
    return [l["text"] for l in ass_lines(h.screen) if "1c&H1F1810&" in l["raw"]]


def setting_row(h, tab, rid):
    rows = lua_to_py(test_api(h).SettingsKit.rows(tab)) or []  # AUDIT-5 S3: src/testapi.lua
    if isinstance(rows, dict):
        rows = list(rows.values())
    for r in rows:
        if str(r.get("id")) == rid:
            return r
    return None


def open_settings(h, tab="play"):
    h.press("START"); h.press("DOWN", 3); h.press("A")
    for _ in range(("play", "list", "appearance", "maint").index(tab)):
        h.press("R1")


def open_hidden_lines_screen(h):
    """From the channel list: START → 设置 → 维护 → 已隐藏线路 (5th row)."""
    h.press("START"); h.press("DOWN", 3); h.press("A")
    h.press("R1", 3)
    h.press("DOWN", 4)
    h.press("A")


def hide_line(h, line_no=1):
    """Picker is open on display position 1: move, SELECT, confirm 隐藏."""
    if line_no > 1:
        h.press("DOWN", line_no - 1)
    h.press("SELECT")
    h.press("RIGHT")
    h.press("A")


# ============================================================ module tests ==
class TestHiddenLinesModule(unittest.TestCase):
    """The hiddenlines.lua helpers load standalone (no mpv/tv.lua) and are pure."""

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute("package.path = " + json.dumps(str(SRC_DIR).replace("\\", "/") + "/?.lua;") + " .. package.path")

    def test_matching_and_filter_rules(self):
        out = lua_to_py(self.lua.execute(r"""
local H = require("hiddenlines")
local e = { key = "CCTV-5", url = "http://h/a.m3u8?token=old" }
local ch = {
  { key = "CCTV-5", name = "CCTV-5", url = "http://h/a.m3u8?token=new", lineNo = 9, lineTotal = 9 },
  { key = "CCTV-5", name = "CCTV-5", url = "http://h/b.m3u8?token=x", lineNo = 9, lineTotal = 9 },
  { key = "CCTV-1", name = "CCTV-1", url = "http://h/a.m3u8?token=old" },
  { key = " CCTV-5 ", name = " CCTV-5 ", url = "http://h/c.m3u8" },
}
local out = H.filter(ch, { e })
return {
  exact = H.matches(e, "CCTV-5", "http://h/a.m3u8?token=old"),
  query_only = H.matches(e, "CCTV-5", "http://h/a.m3u8?token=new"),
  queryless = H.matches({ key = "CCTV-5", url = "http://h/a.m3u8" }, "CCTV-5", "http://h/a.m3u8?token=z"),
  other_key = H.matches(e, "CCTV-1", "http://h/a.m3u8?token=old"),
  other_path = H.matches(e, "CCTV-5", "http://h/b.m3u8?token=old"),
  is_hidden = H.is_hidden({ e }, "CCTV-5", "http://h/a.m3u8?token=whatever"),
  kept = #out,
  urls = { out[1].url, out[2].url, out[3].url },
  lineNo = { out[1].lineNo, out[2].lineNo, out[3].lineNo },
  lineTotal = { out[1].lineTotal, out[2].lineTotal, out[3].lineTotal },
  raw_lineNo = ch[1].lineNo,
  raw_lineTotal = ch[1].lineTotal,
  raw_len = #ch,
  key_of = H.key_of(ch[4]),
  count_all = H.count_all(ch, "CCTV-5"),
}
"""))
        self.assertTrue(out["exact"])
        self.assertTrue(out["query_only"], "a rotated query token must still match")
        self.assertTrue(out["queryless"], "a stored URL without ? must match one with a query")
        self.assertFalse(out["other_key"], "the channel key must match too")
        self.assertFalse(out["other_path"], "a different path is a different line")
        self.assertTrue(out["is_hidden"])
        self.assertEqual(out["kept"], 3)
        self.assertEqual(out["urls"], [
            "http://h/b.m3u8?token=x",
            "http://h/a.m3u8?token=old",
            "http://h/c.m3u8",
        ])
        # Visible copies are renumbered for row_mode=line / picker labels ...
        self.assertEqual(out["lineNo"], [1, 1, 2])
        self.assertEqual(out["lineTotal"], [2, 1, 2])
        # ... while the raw source channels are untouched.
        self.assertEqual(out["raw_lineNo"], 9)
        self.assertEqual(out["raw_lineTotal"], 9)
        self.assertEqual(out["raw_len"], 4)
        self.assertEqual(out["key_of"], "CCTV-5")
        self.assertEqual(out["count_all"], 3)

    def test_parse_serialize_add_remove_and_counts(self):
        out = lua_to_py(self.lua.execute(r"""
local H = require("hiddenlines")
local raw = "CCTV-5\thttp://h/a.m3u8?x=1\r\n"
  .. "this line is malformed\n"
  .. "\n"
  .. "CCTV-1\thttp://h/b.m3u8\n"
  .. "CCTV-5\thttp://h/a.m3u8?x=1\n"
local list = H.parse(raw)
local n_parsed = #list
local first = list[1].key .. "|" .. list[2].url
local dup = H.add(list, "CCTV-5", "http://h/a.m3u8?x=2")
local dup_is_first = dup == list[1]
local n_after_dup = #list
local new = H.add(list, "CCTV-1", "http://h/c.m3u8")
local n_after_new = #list
local serialized = H.serialize(list)
local removed = H.remove_at(list, 1)
local n_after_remove = #list
local missing = H.remove_at(list, 99)
return {
  n_parsed = n_parsed,
  first = first,
  dup_same = dup_is_first,
  n_after_dup = n_after_dup,
  n_after_new = n_after_new,
  serialized = serialized,
  removed_key = removed and removed.key or "nil",
  n_after_remove = n_after_remove,
  missing_is_nil = missing == nil,
  count_for_1 = H.count_for({ { key = "CCTV-1" }, { key = "CCTV-1" }, { key = "CCTV-5" } }, "CCTV-1"),
  bad_remove = H.remove_at(list, 0) == nil,
}
"""))
        self.assertEqual(out["n_parsed"], 2, "duplicate and malformed lines are ignored")
        self.assertEqual(out["first"], "CCTV-5|http://h/b.m3u8")
        self.assertTrue(out["dup_same"], "add() reuses an existing key+base URL record")
        self.assertEqual(out["n_after_dup"], 2)
        self.assertEqual(out["n_after_new"], 3)
        self.assertEqual(
            out["serialized"],
            "CCTV-5\thttp://h/a.m3u8?x=1\nCCTV-1\thttp://h/b.m3u8\nCCTV-1\thttp://h/c.m3u8\n",
            "one channel key<TAB>URL per line, in insertion order",
        )
        self.assertEqual(out["removed_key"], "CCTV-5")
        self.assertEqual(out["n_after_remove"], 2)
        self.assertTrue(out["missing_is_nil"])
        self.assertTrue(out["bad_remove"])
        self.assertEqual(out["count_for_1"], 2)

    def test_save_and_load_use_atomic_write(self):
        root = HERE / ".tmp" / ("audit5-f1-" + uuid.uuid4().hex[:10])
        root.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        path = (root / "hidden_lines.txt").as_posix()
        out = lua_to_py(self.lua.execute(r"""
local H = require("hiddenlines")
local U = require("util")
local p = %s
local list = {
  { key = "CCTV-5", url = "http://h/a.m3u8?x=1" },
  { key = "CCTV-1", url = "http://h/b.m3u8" },
}
local ok = H.save(p, list, U)
local loaded = H.load(p)
return {
  ok = ok,
  n = #loaded,
  text = H.serialize(loaded),
  tmp_left = U.file_exists(p .. ".tmp"),
  missing = #H.load(p .. ".missing"),
  raw = U.file_exists(p),
}
""" % json.dumps(path)))
        self.assertTrue(out["ok"])
        self.assertTrue(out["raw"])
        self.assertFalse(out["tmp_left"], "the .tmp file must be renamed away")
        self.assertEqual(out["n"], 2)
        self.assertEqual(out["missing"], 0)
        self.assertEqual(out["text"], "CCTV-5\thttp://h/a.m3u8?x=1\nCCTV-1\thttp://h/b.m3u8\n")
        self.assertEqual((root / "hidden_lines.txt").read_text(encoding="utf-8"), out["text"])


# ======================================================= modern integration ==
class TestF1ModernHide(AuditTestCase):
    def test_select_hint_confirm_hide_counts_and_atomic_file(self):
        h = self.boot(F1_PLAYLIST, settings=FAST)
        h.press("X")
        text = plain(h.screen)
        self.assertIn("线路选择 — CCTV-5", text)
        self.assertIn("10 条线路", text)
        self.assertIn("SELECT", text)
        self.assertIn("隐藏线路", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 11)])
        # Move to line 3 and ask to hide it.
        h.press("DOWN", 2)
        h.reset_io_log()
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("隐藏 CCTV-5 的线路 3？", text)
        self.assertIn("取消", text)
        self.assertIn("隐藏", text)
        self.assertEqual(focused(h), ["取消"], "the safe choice (取消) must be focused first")
        sent = "112.30.73.119 · 以后不再显示，也不会自动换到这条线路。可在 设置 → 维护 → 已隐藏线路 恢复。"
        self.assertIn(compact(sent), compact(text), "the confirmation must show the full AUDIT-5 text")
        self.assertNotIn("这是最后一条线路", text, "not the last line: no last-line warning")
        h.press("RIGHT")
        self.assertEqual(focused(h), ["隐藏"])
        h.press("A")
        text = plain(h.screen)
        self.assertIn("线路选择 — CCTV-5", text, "the picker stays open")
        self.assertIn("10 条线路 · 已隐藏 1", text)
        self.assertIn("已隐藏线路 3，还剩 9 条", text, "toast wording from AUDIT-5 F1")
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 10)])
        self.assertNotIn("线路 10", text)
        self.assertNotIn("112.30.73.119", text, "the hidden line's host is gone from the picker")
        self.assertEqual(focused_line(h), "线路 3", "the picker stays on the next line (old line 4)")
        self.assertEqual(h.read_home("hidden_lines.txt"), HIDDEN_LINE3)
        # Util.write_atomic: written to a .tmp file, then renamed; never in place.
        self.assertEqual(h.direct_writes("hidden_lines.txt"), [], "hidden_lines.txt must be written atomically")
        self.assertTrue(h.file_writes("hidden_lines.txt.tmp"), "expected a hidden_lines.txt.tmp write")
        self.assertTrue(h.renames_to("hidden_lines.txt"), "expected a rename onto hidden_lines.txt")
        self.assertIn("hidden line: CCTV-5 line 3", h.logs)
        # Back on the list: row value, side-panel count and picker rows all hid it.
        h.press("B")
        text = plain(h.screen)
        self.assertIn("CCTV-5", text)
        self.assertIn("9 线路", text)
        self.assertIn("9 条线路", text)
        self.assertNotIn("10 条线路", text)
        self.assertNotIn("112.30.73.119", text)

    def test_hide_removes_line_from_failover_and_fastest(self):
        # Line 2 is the stored fastest line; hide it and fail line 1.
        h = self.boot(F1_PLAYLIST, settings=FAST,
                      home_files={"line_times.txt": seed_line_times([(CCTV5_URLS[1], 100, 0)])})
        h.press("X")
        self.assertIn("线路 2 · 0.1 秒 · 最快", plain(h.screen))
        self.assertEqual(focused_line(h), "线路 2 · 0.1 秒 · 最快", "picker opens on the stored fastest line")
        h.press("SELECT"); h.press("RIGHT"); h.press("A")  # hide line 2 (the focused fastest line)
        text = plain(h.screen)
        self.assertIn("10 条线路 · 已隐藏 1", text)
        self.assertNotIn("最快", text, "the hidden fastest line must not be ordered or marked")
        self.assertNotIn("112.30.73.102", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 10)])
        h.press("B")
        h.press("A")
        self.assertEqual(h.last_load, CCTV5_URLS[0])
        eid = h.finish_load()
        h.emit_end_file("error", entry_id=eid)
        self.assertEqual(h.last_load, CCTV5_URLS[2],
                         "failover must skip hidden line 2 and load old line 3 as the next line")
        self.assertNotIn(CCTV5_URLS[1], h.loads())
        self.assertEqual(h.loads(), [CCTV5_URLS[0], CCTV5_URLS[2]])

    def test_hidden_line_survives_reload_with_new_query_and_restart(self):
        h = self.boot(F1_PLAYLIST, settings=FAST)
        h.press("X"); h.press("DOWN", 2); h.press("SELECT"); h.press("RIGHT"); h.press("A")
        h.press("B")
        saved = h.read_home("hidden_lines.txt")
        self.assertEqual(saved, HIDDEN_LINE3)
        new_text = rotated_playlist()
        self.assertNotIn("token=old", new_text)
        h.set_playlist(new_text)
        h.press("START"); h.press("DOWN", 2); h.press("A")  # 重新读取当前源
        self.assertOnList(h)
        text = plain(h.screen)
        self.assertIn("CCTV-5", text)
        self.assertIn("9 线路", text, "after reload a new query string must not bring the line back")
        self.assertEqual(h.read_home("hidden_lines.txt"), saved,
                         "a source reload must not rewrite or erase hidden_lines.txt")
        h.press("X")
        text = plain(h.screen)
        self.assertIn("10 条线路 · 已隐藏 1", text)
        self.assertNotIn("112.30.73.119", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 10)])
        h.press("B")
        # Restart over the same home: the file is loaded at boot and still filters.
        h2 = h.restart(playlist=new_text)
        self.addCleanup(h2.cleanup)
        text = plain(h2.screen)
        self.assertIn("CCTV-5", text)
        self.assertIn("9 线路", text)
        h2.press("X")
        self.assertIn("10 条线路 · 已隐藏 1", plain(h2.screen))
        self.assertNotIn("112.30.73.119", plain(h2.screen))
        h2.press("B")
        # The persisted record is restorable after the restart too.
        open_hidden_lines_screen(h2)
        text = plain(h2.screen)
        self.assertIn("已隐藏线路", text)
        self.assertIn("CCTV-5 · 112.30.73.119", text)
        h2.press("A")
        self.assertIn("没有已隐藏的线路", plain(h2.screen))
        h2.press("B"); h2.press("B"); h2.press("B")
        text = plain(h2.screen)
        self.assertIn("10 线路", text)
        h2.press("X")
        self.assertEqual(modern_rows(h2), ["线路 %d" % i for i in range(1, 11)])
        self.assertNotIn("已隐藏", plain(h2.screen))

    def test_last_line_warning_removes_row_and_single_line_picker_opens(self):
        two = m3u([
            ("CCTV-5", "央视", ["http://112.30.73.101/live/cctv5.m3u8?token=a",
                                "http://112.30.73.102/live/cctv5.m3u8?token=b"]),
            ("CCTV-1", "央视", CCTV1_URL),
        ])
        h = self.boot(two, settings=FAST)
        h.press("X")
        self.assertIn("线路选择 — CCTV-5", plain(h.screen))
        self.assertIn("2 条线路", plain(h.screen))
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("隐藏 CCTV-5 的线路 1？", text)
        self.assertNotIn("这是最后一条线路", text)
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("2 条线路 · 已隐藏 1", text)
        self.assertIn("已隐藏线路 1，还剩 1 条", text)
        self.assertEqual(modern_rows(h), ["线路 1"])
        self.assertIn("线路选择 — CCTV-5", text, "one visible line remains: picker stays open")
        # Hiding the last visible line: warning first, then the row disappears.
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("隐藏 CCTV-5 的线路 1？", text)
        warning = "这是最后一条线路，隐藏后 CCTV-5 会从列表中消失。"
        self.assertIn(compact(warning), compact(text), "the last-line warning must be shown in full")
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertNotIn("线路选择", text, "with no line left the picker closes")
        self.assertIn("已隐藏线路 1，还剩 0 条", text)
        self.assertIn("CCTV-1", text)
        self.assertNotIn("CCTV-5", text, "the last line removes the row from the list")
        self.assertNotIn("2 线路", text)
        lines = (h.read_home("hidden_lines.txt") or "").strip().splitlines()
        self.assertEqual(lines, [
            "CCTV-5\thttp://112.30.73.101/live/cctv5.m3u8?token=a",
            "CCTV-5\thttp://112.30.73.102/live/cctv5.m3u8?token=b",
        ])
        # A channel that only ever had one line can be hidden from the picker too.
        one = m3u([
            ("独行", "测试", "http://example.test/only.m3u8"),
            ("Other", "测试", "http://example.test/other.m3u8"),
        ])
        h2 = self.boot(one, settings=FAST)
        h2.press("X")
        text = plain(h2.screen)
        self.assertIn("线路选择 — 独行", text)
        self.assertIn("1 条线路", text)
        self.assertIn("SELECT", text)
        self.assertIn("隐藏线路", text)
        h2.press("SELECT")
        self.assertIn("隐藏 独行 的线路 1？", plain(h2.screen))
        self.assertIn(compact("这是最后一条线路，隐藏后 独行 会从列表中消失。"), compact(plain(h2.screen)))
        h2.press("RIGHT"); h2.press("A")
        self.assertNotIn("独行", plain(h2.screen))
        self.assertIn("Other", plain(h2.screen))

    def test_hidden_remembered_line_clears_goodlines(self):
        h = self.boot(F1_PLAYLIST, settings=FAST, goodlines={"CCTV-5": CCTV5_URLS[1]})
        h.press("X")
        self.assertEqual(focused_line(h), "线路 2", "picker opens on the remembered good line")
        h.press("SELECT")
        self.assertIn("隐藏 CCTV-5 的线路 2？", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        good = h.read_home("goodlines.txt")
        self.assertEqual((good or "").strip(), "", "hiding the remembered line must clear goodlines[key]")
        self.assertNotIn("CCTV-5", good or "")
        self.assertIn("goodline removed after hide: CCTV-5", h.logs)
        self.assertEqual(h.read_home("hidden_lines.txt"),
                         "CCTV-5\thttp://112.30.73.102/live/cctv5.m3u8?token=t2\n")
        self.assertIn("10 条线路 · 已隐藏 1", plain(h.screen))

    def test_preloaded_hidden_remembered_line_clears_goodlines_at_boot(self):
        h = self.boot(F1_PLAYLIST, settings=FAST,
                      goodlines={"CCTV-5": CCTV5_URLS[1]},
                      home_files={"hidden_lines.txt": "CCTV-5\thttp://112.30.73.102/live/cctv5.m3u8?token=t2\n"})
        self.assertEqual((h.read_home("goodlines.txt") or "").strip(), "",
                         "a remembered line that is already hidden is cleared at boot")
        self.assertIn("goodline removed (line is hidden): CCTV-5", h.logs)
        self.assertIn("9 线路", plain(h.screen))

    def test_restore_screen_brings_the_line_back(self):
        h = self.boot(F1_PLAYLIST, settings=FAST)
        row = setting_row(h, "maint", "hidden_lines")
        self.assertEqual(str(row["label"]), "已隐藏线路")
        self.assertEqual(str(row["value"]), "0 条")
        self.assertTrue(row["action"])
        h.press("X"); h.press("DOWN", 2); h.press("SELECT"); h.press("RIGHT"); h.press("A")
        h.press("B")
        open_hidden_lines_screen(h)
        text = plain(h.screen)
        self.assertIn("已隐藏线路", text)
        self.assertIn("1 条", text)
        self.assertIn("CCTV-5 · 112.30.73.119", text, "restore rows read channel · host")
        footer = [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][1] >= 700]
        joined = " ".join(footer)
        self.assertIn("A 恢复", joined)
        self.assertIn("B 返回", joined)
        h.reset_io_log()
        h.press("A")
        text = plain(h.screen)
        self.assertIn("没有已隐藏的线路", text)
        self.assertIn("0 条", text)
        self.assertNotIn("CCTV-5 ·", text)
        self.assertEqual(h.read_home("hidden_lines.txt"), "")
        self.assertTrue(h.renames_to("hidden_lines.txt"), "restore must also save hidden_lines.txt atomically")
        self.assertEqual(h.direct_writes("hidden_lines.txt"), [])
        h.press("B")
        self.assertIn("已恢复线路：CCTV-5·112.30.73.119", compact(plain(h.screen)))
        self.assertEqual(str(setting_row(h, "maint", "hidden_lines")["value"]), "0 条")
        h.press("B"); h.press("B")
        text = plain(h.screen)
        self.assertIn("10 线路", text)
        self.assertIn("10 条线路", text)
        h.advance(3.0)  # let the 2.5 s hide toast expire before checking the fresh picker
        h.press("X")
        text = plain(h.screen)
        self.assertIn("线路选择 — CCTV-5", text)
        self.assertIn("10 条线路", text)
        self.assertNotIn("已隐藏", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 11)])
        self.assertIn("112.30.73.119", text, "the restored line is back in the picker")

    def test_reset_defaults_keeps_hidden_lines(self):
        h = self.boot(F1_PLAYLIST, settings=FAST)
        h.press("X"); h.press("DOWN", 2); h.press("SELECT"); h.press("RIGHT"); h.press("A")
        h.press("B")
        saved = h.read_home("hidden_lines.txt")
        self.assertEqual(saved, HIDDEN_LINE3)
        open_settings(h, "maint")
        h.press("DOWN", 2); h.press("A")  # 恢复默认设置 (3rd maint row)
        self.assertIn("恢复默认设置？", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        self.assertIn("已恢复默认设置", plain(h.screen))
        self.assertEqual(h.read_home("hidden_lines.txt"), saved, "恢复默认设置 must not wipe hidden_lines.txt")
        self.assertEqual(str(setting_row(h, "maint", "hidden_lines")["value"]), "1 条")
        h.press("R1", 3); h.press("DOWN", 4); h.press("A")
        text = plain(h.screen)
        self.assertIn("已隐藏线路", text)
        self.assertIn("CCTV-5 · 112.30.73.119", text)
        h.press("B"); h.press("B"); h.press("B")
        text = plain(h.screen)
        self.assertIn("CCTV-5", text)
        self.assertIn("9 线路", text, "the line stays hidden after resetting settings")
        h.press("X")
        text = plain(h.screen)
        self.assertIn("10 条线路 · 已隐藏 1", text)
        self.assertNotIn("112.30.73.119", text)

    def test_rows_merged_across_groups_lose_the_line_everywhere(self):
        mg = m3u([
            ("CCTV-5", "央视", ["http://112.30.73.201/live/cctv5.m3u8?token=a",
                                "http://112.30.73.202/live/cctv5.m3u8?token=b"]),
            ("CCTV-5", "体育", ["http://112.30.73.203/live/cctv5.m3u8?token=c",
                                "http://112.30.73.204/live/cctv5.m3u8?token=d"]),
            ("Other", "体育", "http://example.test/other.m3u8"),
        ])
        h = self.boot(mg, settings=FAST)
        h.press("X")
        self.assertIn("线路选择 — CCTV-5", plain(h.screen))
        self.assertIn("4 条线路", plain(h.screen))
        h.press("SELECT"); h.press("RIGHT"); h.press("A")  # hide the shared key's line 1
        self.assertIn("4 条线路 · 已隐藏 1", plain(h.screen))
        h.press("B")
        self.assertIn("3 线路", plain(h.screen))
        h.press("RIGHT")  # 央视 -> 体育
        text = plain(h.screen)
        self.assertIn("第 2 / 2 组", text)
        self.assertIn("CCTV-5", text)
        self.assertIn("Other", text)
        self.assertIn("3 线路", text, "the merged 体育 row also lost the line")
        self.assertNotIn("4 线路", text)
        h.press("X")
        text = plain(h.screen)
        self.assertIn("线路选择 — CCTV-5", text)
        self.assertIn("4 条线路 · 已隐藏 1", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 4)])
        self.assertNotIn("112.30.73.201", text)

    def test_row_mode_line_hides_and_renumbers_the_line(self):
        h = self.boot(F1_PLAYLIST, settings=dict(FAST, row_mode="line"))

        def labels():
            return [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][0] == 102]

        first = labels()
        self.assertEqual(sum(1 for x in first if x.startswith("CCTV-5")), 10)
        self.assertIn("CCTV-5 (3/10)", first)
        h.press("DOWN", 2)  # CCTV-5 (3/10)
        h.press("X")
        self.assertIn("线路选择 — CCTV-5", plain(h.screen))
        h.press("DOWN", 2); h.press("SELECT"); h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("10 条线路 · 已隐藏 1", text)
        self.assertIn("已隐藏线路 3，还剩 9 条", text)
        h.press("B")
        after = labels()
        self.assertEqual(sum(1 for x in after if x.startswith("CCTV-5")), 9,
                         "row_mode=line must not list the hidden line")
        self.assertIn("CCTV-1", after)
        self.assertIn("CCTV-5 (3/9)", after)
        self.assertNotIn("CCTV-5 (3/10)", after)
        self.assertNotIn("CCTV-5 (10/10)", after)
        self.assertTrue(all(x.endswith("/9)") for x in after if x.startswith("CCTV-5")),
                        "visible lines renumber 1/9..9/9: %r" % after)
        self.assertNotIn("112.30.73.119", plain(h.screen))

    def test_hiding_every_line_keeps_the_start_menu_and_restore_path(self):
        only = m3u([("Only", "测试", "http://example.test/only.m3u8")])
        h = self.boot(only, settings=FAST)
        h.press("X")
        h.press("SELECT"); h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertNotIn("还没有节目源", text, "all lines hidden is not first run")
        self.assertNotIn("下载推荐源", text)
        self.assertIn("所有线路已隐藏", compact(text))
        self.assertIn("START", text)
        h.press("START")
        self.assertIn("Tern TV 菜单", plain(h.screen), "START menu stays reachable when every line is hidden")
        h.press("DOWN", 3); h.press("A")  # 设置
        h.press("R1", 3); h.press("DOWN", 4); h.press("A")  # 维护 -> 已隐藏线路
        text = plain(h.screen)
        self.assertIn("Only · example.test", text, "the restore screen is reachable from the empty list")
        h.press("A")
        self.assertIn("没有已隐藏的线路", plain(h.screen))
        h.press("B"); h.press("B"); h.press("B")
        # The list fell back to 收藏 while every line was hidden; A jumps to the
        # restored group (the same UX6 jump an empty 收藏 tab already offers).
        self.assertIn("去看测试", compact(plain(h.screen)))
        h.press("A")
        self.assertIn("Only", plain(h.screen), "restoring brings the only channel back")

    def test_preloaded_records_match_exact_and_queryless_urls(self):
        h = self.boot(F1_PLAYLIST, settings=FAST, home_files={"hidden_lines.txt": (
            "CCTV-5\thttp://112.30.73.101/live/cctv5.m3u8?token=t1\n"
            "CCTV-5\thttp://112.30.73.119/live/cctv5.m3u8\n"
        )})
        text = plain(h.screen)
        self.assertIn("8 线路", text)
        self.assertIn("8 条线路", text)
        h.press("X")
        text = plain(h.screen)
        self.assertIn("10 条线路 · 已隐藏 2", text)
        self.assertEqual(modern_rows(h), ["线路 %d" % i for i in range(1, 9)])
        self.assertNotIn("112.30.73.101", text, "exact URL record (query included) hides line 1")
        self.assertNotIn("112.30.73.119", text, "queryless record hides line 3 after boot")
        self.assertIn("112.30.73.102", text, "line 2 was not hidden")
        self.assertEqual(str(setting_row(h, "maint", "hidden_lines")["value"]), "2 条")


# =========================================================== retro (bitmap) ==
RETRO_THEMES = ("amber", "mono")


class TestF1Retro(AuditTestCase):
    def _boot(self, theme, playlist=F1_PLAYLIST):
        return self.boot(playlist, settings={"theme": theme, "splash": "0", "timeout": 10},
                         preload_script=BITMAP_RECORDER)

    def _texts(self, h):
        return lua_to_py(h.eval("_BITMAP_TEXTS")) or []

    def _focus_keys(self, h):
        out = {}
        for r in self._texts(h):
            out.setdefault(str(r.get("s", "")), []).append(str(r.get("key", "")))
        return out

    def test_retro_hint_dialog_toast_and_restore_screen(self):
        for theme in RETRO_THEMES:
            with self.subTest(theme=theme):
                h = self._boot(theme)
                reset_bitmap_texts(h)
                h.press("X")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("线路选择 — CCTV-5", joined)
                self.assertIn("10 条线路", texts)
                hint = next((t for t in texts if "SELECT 隐藏线路" in t and "播放" in t), None)
                self.assertIsNotNone(hint, "retro picker hint must advertise SELECT 隐藏线路: %r" % texts)
                for part in ("Y 测线", "B 返回", "L1/R1 翻页"):
                    self.assertIn(part, hint, "the longer picker hint must not be truncated: %r" % hint)
                rows = sorted(set(t for t in texts if re.match(r"^(?:► )?线路 \d+", t)))
                self.assertEqual(len(rows), 10, "retro picker rows: %r" % rows)
                h.press("DOWN", 2)
                reset_bitmap_texts(h)
                h.press("SELECT")
                texts = bitmap_texts(h)
                flat = "".join(texts)
                self.assertIn("隐藏 CCTV-5 的线路 3？", texts)
                self.assertIn("112.30.73.119 · 以后不再显示，也不会自动换到这条线路。可在 设置 → 维护 → 已隐藏线路 恢复。",
                              flat, "retro modal wraps the long confirmation text instead of cutting it")
                self.assertIn("取消", texts)
                self.assertIn("隐藏", texts)
                keys = self._focus_keys(h)
                self.assertIn("focusFg", keys.get("取消", []), "取消 must be focused first in retro too")
                self.assertNotIn("focusFg", keys.get("隐藏", []))
                reset_bitmap_texts(h)
                h.press("RIGHT")
                keys = self._focus_keys(h)
                self.assertIn("focusFg", keys.get("隐藏", []), "→ moves focus to 隐藏")
                reset_bitmap_texts(h)
                h.press("A")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("10 条线路 · 已隐藏 1", joined, "retro picker title carries the hidden count")
                self.assertIn("已隐藏线路 3，还剩 9 条", joined, "retro picker shows the hide toast")
                self.assertIn("SELECT 隐藏线路", joined)
                rows = sorted(set(t for t in texts if re.match(r"^(?:► )?线路 \d+", t)))
                self.assertEqual(len(rows), 9, "retro picker must not draw the hidden line: %r" % rows)
                self.assertFalse(any(t.startswith("线路 10") for t in rows))
                self.assertNotIn("112.30.73.119", joined)
                # Close the picker and go to 设置 → 维护 → 已隐藏线路.
                h.press("B")
                reset_bitmap_texts(h)
                h.press("START"); h.press("DOWN", 3); h.press("A")
                h.press("R1", 3); h.press("DOWN", 4)
                texts = bitmap_texts(h)
                self.assertIn("已隐藏线路", texts)
                self.assertIn("← 1 条 →", "\n".join(texts), "维护 row value is N 条")
                reset_bitmap_texts(h)
                h.press("A")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("已隐藏线路", joined)
                self.assertIn("1 条", texts)
                self.assertIn("CCTV-5 · 112.30.73.119", texts)
                rhint = next((t for t in texts if "A 恢复" in t), None)
                self.assertIsNotNone(rhint, "retro restore hint missing: %r" % texts)
                self.assertIn("B 返回", rhint)
                reset_bitmap_texts(h)
                h.press("A")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("没有已隐藏的线路", joined)
                self.assertIn("0 条", joined)
                self.assertEqual(h.read_home("hidden_lines.txt"), "")
                h.press("B")
                h.press("B"); h.press("B")
                reset_bitmap_texts(h)
                h.press("DOWN")  # fresh list frame
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("CCTV-5", joined)
                self.assertIn("10 线路", joined)
                h.press("UP")
                h.advance(3.0)  # let the 2.5 s hide toast expire
                reset_bitmap_texts(h)
                h.press("X")
                texts = bitmap_texts(h)
                self.assertIn("线路选择 — CCTV-5", "\n".join(texts))
                self.assertIn("10 条线路", texts)
                self.assertFalse(any("条线路 · 已隐藏" in t for t in texts))
                rows = sorted(set(t for t in texts if re.match(r"^(?:► )?线路 \d+", t)))
                self.assertEqual(len(rows), 10, "retro picker shows the restored line again")

    def test_retro_last_line_warning_and_single_line_picker(self):
        one = m3u([
            ("独行", "测试", "http://example.test/only.m3u8"),
            ("Other", "测试", "http://example.test/other.m3u8"),
        ])
        for theme in RETRO_THEMES:
            with self.subTest(theme=theme):
                h = self._boot(theme, playlist=one)
                reset_bitmap_texts(h)
                h.press("X")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertIn("线路选择 — 独行", joined, "a single-line channel still opens the picker")
                self.assertIn("1 条线路", texts)
                self.assertIn("SELECT 隐藏线路", joined)
                reset_bitmap_texts(h)
                h.press("SELECT")
                texts = bitmap_texts(h)
                flat = "".join(texts)
                self.assertIn("隐藏 独行 的线路 1？", texts)
                self.assertIn("这是最后一条线路，隐藏后 独行 会从列表中消失。", flat,
                              "retro modal shows the full last-line warning")
                h.press("RIGHT")
                reset_bitmap_texts(h)
                h.press("A")
                texts = bitmap_texts(h)
                joined = "\n".join(texts)
                self.assertNotIn("线路选择 — 独行", joined, "hiding the last line closes the picker")
                self.assertIn("已隐藏线路 1，还剩 0 条", joined)
                self.assertNotIn("独行", joined, "the channel row is gone from the list")
                self.assertIn("Other", joined)


if __name__ == "__main__":
    unittest.main(verbosity=2)
