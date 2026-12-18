#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Focused module tests for the Tern TV audit remediation.

Covers only the modules owned by the data/lib workstream:
  * F3  - cleanText survives lone/truncated UTF-8 sequences
  * F10 - cache/favourites/recents state is written atomically (tmp + rename)
  * F13 - M3U/TXT URL scheme allowlist
  * F16 - logicalRow() gives per-line mode a merged failover row
  * F17 - buildRows() merges non-adjacent lines of one channel; rowAtChannel()
          looks rows up by row.lines, not by a contiguous [first, last] range
  * F19 - bitmap.lua passes the open(2) mode as a C int (ffi.cast)

The tests run the real Lua modules under lupa's LuaJIT 2.1 runtime. No mpv or
tv.lua is needed.

Run from anywhere:
    python tern-tv/tests/test_modules.py
or:
    python -m unittest discover -s tern-tv/tests -p "test_modules.py" -v
"""

from __future__ import annotations

import os
import shutil
import sys
import unittest
import uuid
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TESTS_DIR.parent
REPO_ROOT = PROJECT_DIR.parent
SRC_DIR = PROJECT_DIR / "src"
LUPA_DIR = REPO_ROOT / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))

from lupa.luajit21 import LuaError, LuaRuntime  # noqa: E402

PRELUDE = r"""
local function eq(a, b, msg)
    if a ~= b then
        error((msg or "eq") .. ": expected [" .. tostring(b) .. "] got [" .. tostring(a) .. "]", 2)
    end
end
local function truthy(v, msg)
    if not v then error(msg or "expected truthy value", 2) end
end
local function fileExists(p)
    local f = io.open(p, "r")
    if f then f:close(); return true end
    return false
end
local function readAll(p)
    local f = io.open(p, "r")
    if not f then return nil end
    local s = f:read("*a"); f:close()
    return s
end
local function newData(logs)
    local Data = require("data")
    return Data.new({
        log = function(s) if logs then logs[#logs + 1] = tostring(s) end end,
        getCwd = function() return TEST_HOME end,
        CACHE_VERSION = 2,
        SKIP_GROUP_MARK = "更新时间",
    })
end
local function newLib()
    local Lib = require("library")
    return Lib.new({
        log = function() end,
        getCwd = function() return TEST_HOME end,
        sanitizeLine = function(s) return (tostring(s or ""):gsub("[\r\n\t]", " ")) end,
    })
end
local function sampleChannels()
    -- Interleaved lines of A and B (F17 trigger), plus single-line C and D.
    return {
        { key = "A", name = "Alpha", group = "G1", url = "http://a1", lineNo = 1, lineTotal = 3 },
        { key = "B", name = "Beta", group = "G1", url = "http://b1", lineNo = 1, lineTotal = 2 },
        { key = "A", name = "Alpha", group = "G1", url = "http://a2", lineNo = 2, lineTotal = 3 },
        { key = "C", name = "Gamma", group = "G2", url = "http://c1", lineNo = 1, lineTotal = 1 },
        { key = "B", name = "Beta", group = "G1", url = "http://b2", lineNo = 2, lineTotal = 2 },
        { key = "A", name = "Alpha", group = "G1", url = "http://a3", lineNo = 3, lineTotal = 3 },
        { key = "D", name = "Delta", group = "G2", url = "http://d1", lineNo = 1, lineTotal = 1 },
    }
end
local function rowKeys(rows)
    local t = {}
    for i, r in ipairs(rows) do t[i] = r.key end
    return table.concat(t, ",")
end
"""


class ModuleTestCase(unittest.TestCase):
    """Base: fresh LuaJIT runtime and a throwaway HOME per test."""

    def setUp(self):
        # NOTE: no tempfile.mkdtemp here. On Windows Python 3.13 it creates a
        # directory with an ACL that LuaJIT's fopen (and even Python's rmtree)
        # cannot access; a plain workspace dir works for both runtimes.
        self.home = str(TESTS_DIR / ("_tmp_modules_" + uuid.uuid4().hex[:12]))
        os.makedirs(self.home, exist_ok=False)
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.rt = LuaRuntime(unpack_returned_tuples=True)
        g = self.rt.globals()
        g.TEST_HOME = self.home.replace("\\", "/")
        g.SRC_DIR = str(SRC_DIR).replace("\\", "/")
        self.rt.execute("package.path = SRC_DIR .. '/?.lua;' .. package.path")

    def run_lua(self, script):
        try:
            self.rt.execute(PRELUDE + "\n" + script)
        except LuaError as exc:
            self.fail("Lua check failed:\n" + str(exc))


# --------------------------------------------------------------------------- #
# data.lua - F3: cleanText / parser must survive lone and truncated UTF-8
# --------------------------------------------------------------------------- #
class DataCleanTextTests(ModuleTestCase):
    def test_cleanText_survives_truncated_utf8(self):
        self.run_lua(r"""
local data = newData()
local ct = data.cleanText

-- These used to throw "attempt to compare nil with number" on s:byte(i+1)/(i+2).
for _, tail in ipairs({
    string.char(226), string.char(226, 128), string.char(226, 128, 139),
    string.char(239), string.char(239, 184), string.char(239, 187, 191),
    string.char(194), string.char(194, 173), string.char(240), string.char(240, 159, 152),
}) do
    local ok, res = pcall(ct, "CCTV" .. tail)
    truthy(ok, "cleanText threw for truncated tail: " .. tostring(res))
    eq(type(res), "string", "cleanText must return a string")
    eq(res:sub(1, 4), "CCTV", "prefix before truncated bytes must survive")
end

-- Lone / truncated bytes in the middle of a name do not throw either.
for _, b in ipairs({ 128, 191, 226, 239, 240 }) do
    local ok, res = pcall(ct, "A" .. string.char(b) .. "B")
    truthy(ok, "cleanText threw for lone byte " .. b .. ": " .. tostring(res))
    eq(res:sub(1, 1), "A", "leading char kept for lone byte " .. b)
end

-- Valid sequences keep their existing filter behaviour.
eq(ct("A" .. string.char(226, 128, 139) .. "B"), "AB", "ZWSP must be filtered")
eq(ct("A" .. string.char(239, 184, 128) .. "B"), "AB", "variation selector must be filtered")
eq(ct("A" .. string.char(239, 187, 191) .. "B"), "AB", "interior BOM must be filtered")
eq(ct("\239\187\191  CCTV-1  \226\128\139"), "CCTV-1", "BOM + trim + trailing ZWSP")
eq(ct("A\240\159\152\128B"), "AB", "4-byte emoji must be filtered")
eq(ct("CCTV\228\184\173\230\150\135"), "CCTV中文", "valid CJK must be kept")
eq(ct("A\1B\127C"), "ABC", "ASCII control chars must be filtered")
eq(ct("  plain  "), "plain", "plain trim still works")
eq(ct(nil), "", "nil -> empty string")
""")

    def test_parsePlaylist_survives_truncated_utf8_names(self):
        self.run_lua(r"""
local data = newData()
local cut = string.char(226)

-- M3U: display name ends in a lone 0xE2 byte.
local m3u = "#EXTM3U\n#EXTINF:-1 tvg-name=\"BadName\",Bad" .. cut .. "\nhttp://example.com/a.m3u8\n"
local ok, channels = pcall(data.parsePlaylist, m3u)
truthy(ok, "M3U parse threw on truncated display name: " .. tostring(channels))
eq(#channels, 1, "M3U channel still parsed")
eq(channels[1].url, "http://example.com/a.m3u8")

-- M3U: truncated tvg-name (display name empty, fallback path).
local m3u2 = "#EXTM3U\n#EXTINF:-1 tvg-name=\"Tvg" .. cut .. "\",\nhttps://example.com/b.m3u8\n"
local ok2, channels2 = pcall(data.parsePlaylist, m3u2)
truthy(ok2, "M3U parse threw on truncated tvg-name: " .. tostring(channels2))
eq(#channels2, 1, "M3U channel still parsed from tvg-name fallback")
eq(channels2[1].url, "https://example.com/b.m3u8")

-- TXT: channel name ends in a lone 0xE2 byte.
local txt = "Bad" .. cut .. ",http://example.com/c.m3u8\n"
local ok3, channels3 = pcall(data.parsePlaylist, txt)
truthy(ok3, "TXT parse threw on truncated name: " .. tostring(channels3))
eq(#channels3, 1, "TXT channel still parsed")
eq(channels3[1].url, "http://example.com/c.m3u8")
""")

    def test_cleanText_handles_full_realistic_line(self):
        # The exact shape from the audit: a name ending in a cut-off UTF-8 character
        # inside a real playlist must parse without error.
        self.run_lua(r"""
local data = newData()
local content = "#EXTM3U\n#EXTINF:-1 group-title=\"央视\",CCTV-1\226\nhttp://example.com/1.m3u8\n#EXTINF:-1 group-title=\"央视\",CCTV-2\nhttp://example.com/2.m3u8\n"
local ok, channels = pcall(data.parsePlaylist, content)
truthy(ok, "playlist with cut-off final UTF-8 byte threw: " .. tostring(channels))
eq(#channels, 2, "both channels parsed")
eq(channels[1].name, "CCTV-1" .. string.char(226), "truncated name kept as-is")
eq(channels[2].name, "CCTV-2", "following channel unaffected")
""")

# --------------------------------------------------------------------------- #
# data.lua - F13: URL scheme allowlist in parseM3U and parseTXT
# --------------------------------------------------------------------------- #
class DataSchemeAllowlistTests(ModuleTestCase):
    def test_allowlist_api(self):
        self.run_lua(r"""
local data = newData()
local allowed = { "http", "https", "rtmp", "rtmps", "rtmpt", "rtmpe", "rtsp", "rtsps", "rtp", "udp", "srt", "mms", "mmsh", "mmst" }
for _, s in ipairs(allowed) do
    eq(data.URL_SCHEMES[s], true, "URL_SCHEMES[" .. s .. "]")
    truthy(data.isAllowedURL(s .. "://example.com/live"), s .. " should be allowed")
end
truthy(data.isAllowedURL("HTTPS://example.com/live"), "scheme check must be case-insensitive")
truthy(data.isAllowedURL("rtmp://user:pw@example.com/live/1"), "credentials in URL still allowed")

local rejected = {
    "file:///etc/passwd", "FILE:///etc/passwd", "file://localhost/etc/passwd",
    "av://lavfi:testsrc", "edl:///etc/passwd", "concat://x", "concatf://x",
    "pipe://3", "fd://0", "data://text/plain,hi", "lavfi://testsrc", "cache://x",
    "unix:///tmp/s", "tcp://127.0.0.1:1", "ftp://example.com/a", "memory://x",
    "sub://x", "crypto://x", "javascript://x",
    "http:/example.com/a", "file:/etc/passwd", "/etc/passwd", "example.com/a",
}
for _, u in ipairs(rejected) do
    truthy(not data.isAllowedURL(u), "must reject " .. u)
end
truthy(not data.isAllowedURL(nil), "nil rejected")
truthy(not data.isAllowedURL(""), "empty rejected")
truthy(not data.isAllowedURL(42), "non-string rejected")
eq(data.URL_SCHEMES.file, nil, "file not in allowlist")
eq(data.URL_SCHEMES.av, nil, "av not in allowlist")
eq(data.URL_SCHEMES.edl, nil, "edl not in allowlist")
""")

    def test_m3u_filters_disallowed_schemes(self):
        self.run_lua(r"""
local data = newData()
local allowed = { "http", "https", "rtmp", "rtmps", "rtmpt", "rtmpe", "rtsp", "rtsps", "rtp", "udp", "srt", "mms", "mmsh", "mmst" }
local lines = { "#EXTM3U" }
for i, s in ipairs(allowed) do
    lines[#lines + 1] = string.format('#EXTINF:-1 tvg-name="Ok%d",Ok%d', i, i)
    lines[#lines + 1] = s .. "://example.com/live/" .. i
end
local bad = {
    "file:///etc/passwd", "av://lavfi:testsrc", "edl:///etc/passwd",
    "concat://a", "fd://0", "data://text/plain,hi",
}
for i, u in ipairs(bad) do
    lines[#lines + 1] = string.format('#EXTINF:-1 tvg-name="Bad%d",Bad%d', i, i)
    lines[#lines + 1] = u
end
lines[#lines + 1] = '#EXTINF:-1 tvg-name="After",After'
lines[#lines + 1] = "https://example.com/after"
lines[#lines + 1] = '#EXTINF:-1 tvg-name="Upper",Upper'
lines[#lines + 1] = "HTTPS://example.com/upper"

local channels = data.parseM3U(table.concat(lines, "\n"))
eq(#channels, #allowed + 2, "only allowlisted M3U URLs survive")
local urls, names = {}, {}
for _, c in ipairs(channels) do
    urls[c.url] = true
    names[c.name] = true
    for _, bads in ipairs(bad) do
        assert(c.url ~= bads, "disallowed URL leaked into M3U channels: " .. bads)
    end
end
truthy(urls["http://example.com/live/1"], "http kept")
truthy(urls["https://example.com/live/2"], "https kept")
truthy(urls["rtmp://example.com/live/3"], "rtmp kept")
truthy(urls["udp://example.com/live/10"], "udp kept")
truthy(urls["https://example.com/after"], "channel after rejected entries kept")
truthy(urls["HTTPS://example.com/upper"], "uppercase scheme URL kept")
truthy(names["After"] and names["Upper"], "names after rejected entries kept")
""")

    def test_txt_filters_disallowed_schemes(self):
        self.run_lua(r"""
local data = newData()
local txt = table.concat({
    "GroupA,#genre#",
    "Good,http://example.com/good",
    "Local,file:///etc/passwd",
    "Av,av://lavfi:testsrc",
    "Edl,edl:///etc/passwd",
    "Multi,http://example.com/m1#rtmp://example.com/m2#file:///etc/passwd#edl://x#udp://239.0.0.1:1234",
    "SchemeLess,/etc/passwd",
    "NoSlash,file:/etc/passwd",
    "BadScheme,ftp://example.com/x",
    "Note,http://example.com/n.m3u8$备用线路",
    "Upper,HTTPS://example.com/upper",
}, "\n")

local channels = data.parsePlaylist(txt)   -- routes to parseTXT (no #EXTINF/#EXTM3U)
local direct = data.parseTXT(txt)
eq(#direct, #channels, "parsePlaylist and parseTXT agree")
eq(#channels, 6, "allowed TXT URLs: Good + 3 Multi + Note + Upper")

local urls, nMulti = {}, 0
for _, c in ipairs(channels) do
    urls[c.url] = true
    eq(c.group, "GroupA", "group kept")
    if c.name == "Multi" then nMulti = nMulti + 1 end
    for _, bad in ipairs({ "file:///etc/passwd", "av://lavfi:testsrc", "edl:///etc/passwd", "ftp://example.com/x", "/etc/passwd", "file:/etc/passwd" }) do
        assert(c.url ~= bad, "disallowed URL leaked into TXT channels: " .. bad)
    end
end
eq(nMulti, 3, "Multi keeps http + rtmp + udp")
truthy(urls["http://example.com/good"], "http kept")
truthy(urls["http://example.com/m1"], "multi http kept")
truthy(urls["rtmp://example.com/m2"], "multi rtmp kept")
truthy(urls["udp://239.0.0.1:1234"], "multi udp kept")
truthy(urls["http://example.com/n.m3u8"], "$备注 suffix still stripped")
truthy(urls["HTTPS://example.com/upper"], "uppercase scheme URL kept")
""")

    def test_parsePlaylist_does_not_leak_scheme_less_or_local(self):
        self.run_lua(r"""
local data = newData()
local m3u = table.concat({
    "#EXTM3U",
    '#EXTINF:-1 tvg-name="Local",Local',
    "file:///etc/passwd",
    '#EXTINF:-1 tvg-name="Av",Av',
    "av://lavfi:testsrc",
    '#EXTINF:-1 tvg-name="Edl",Edl',
    "edl:///etc/passwd",
    '#EXTINF:-1 tvg-name="Real",Real',
    "rtsp://example.com/real",
}, "\n")
local channels = data.parsePlaylist(m3u)
eq(#channels, 1, "only the rtsp channel remains")
eq(channels[1].name, "Real")
eq(channels[1].url, "rtsp://example.com/real")
""")


# --------------------------------------------------------------------------- #
# library.lua - F17: non-adjacent line merging + rowAtChannel by row.lines
# --------------------------------------------------------------------------- #
class LibraryRowTests(ModuleTestCase):
    def test_non_adjacent_lines_merge_in_first_seen_order(self):
        self.run_lua(r"""
local lib = newLib()
local channels = sampleChannels()
local rows = lib.buildRows(channels, false)

eq(#rows, 4, "one row per channel key")
eq(rowKeys(rows), "A,B,C,D", "first-seen key order preserved")
eq(rows[1].name, "Alpha"); eq(rows[1].group, "G1")
eq(rows[1].first, 1, "A first"); eq(rows[1].last, 6, "A last"); eq(rows[1].count, 3, "A count")
eq(table.concat(rows[1].lines, ","), "1,3,6", "A lines")
eq(rows[2].first, 2, "B first"); eq(rows[2].last, 5, "B last"); eq(rows[2].count, 2, "B count")
eq(table.concat(rows[2].lines, ","), "2,5", "B lines")
eq(rows[3].first, 4); eq(rows[3].last, 4); eq(rows[3].count, 1); eq(rows[3].lines[1], 4)
eq(rows[4].first, 7); eq(rows[4].last, 7); eq(rows[4].count, 1); eq(rows[4].lines[1], 7)

-- rowAtChannel must find by row.lines, not by the contiguous [first, last] range.
local wantKey = { [1] = "A", [2] = "B", [3] = "A", [4] = "C", [5] = "B", [6] = "A", [7] = "D" }
local wantRi  = { [1] = 1,   [2] = 2,   [3] = 1,   [4] = 3,   [5] = 2,   [6] = 1,   [7] = 4 }
for idx = 1, 7 do
    local r, ri = lib.rowAtChannel(rows, idx)
    truthy(r ~= nil, "rowAtChannel(" .. idx .. ") returned nil")
    eq(r.key, wantKey[idx], "rowAtChannel key at " .. idx)
    eq(ri, wantRi[idx], "rowAtChannel rowIndex at " .. idx)
    local found = false
    for _, ci in ipairs(r.lines) do if ci == idx then found = true end end
    truthy(found, "rowAtChannel(" .. idx .. ") returned a row that does not list " .. idx)
end
for _, idx in ipairs({ 0, -1, 8, 99 }) do
    local r, ri = lib.rowAtChannel(rows, idx)
    truthy(r == nil and ri == nil, "rowAtChannel out-of-range index " .. idx .. " must return nil, nil")
end
-- index 4 is C, not A even though 4 lies inside A's first..last span (1..6)
local r4 = lib.rowAtChannel(rows, 4)
eq(r4.key, "C", "gap index belongs to the row that lists it, not A")
""")

    def test_contiguous_and_adjacent_cases_still_work(self):
        self.run_lua(r"""
local lib = newLib()
-- adjacent same-key lines still merge into one row
local rows = lib.buildRows({
    { key = "X", name = "X", group = "G", url = "http://x1" },
    { key = "X", name = "X", group = "G", url = "http://x2" },
    { key = "Y", name = "Y", group = "G", url = "http://y1" },
    { key = "Y", name = "Y", group = "G", url = "http://y2" },
    { key = "X", name = "X", group = "G", url = "http://x3" },
}, false)
eq(rowKeys(rows), "X,Y", "two keys")
eq(table.concat(rows[1].lines, ","), "1,2,5", "X lines")
eq(rows[1].first, 1); eq(rows[1].last, 5); eq(rows[1].count, 3)
eq(table.concat(rows[2].lines, ","), "3,4", "Y lines")
eq(rows[2].first, 3); eq(rows[2].last, 4); eq(rows[2].count, 2)

-- empty input / nil input
eq(#lib.buildRows({}, false), 0)
eq(#lib.buildRows(nil, false), 0)

-- key falls back to name (keyOf), rows group by that key
local rows2 = lib.buildRows({
    { name = "Solo", group = "G", url = "http://s1" },
    { key = "Z", name = "Zed", group = "G", url = "http://z1" },
    { name = "Solo", group = "G", url = "http://s2" },
}, false)
eq(rowKeys(rows2), "Solo,Z")
eq(table.concat(rows2[1].lines, ","), "1,3")
""")

    def test_virtual_tabs_and_goodline_still_work_with_merged_rows(self):
        self.run_lua(r"""
local lib = newLib()
local channels = sampleChannels()
local rows = lib.buildRows(channels, false)

-- favourites tab: one merged row per key, list order
eq(lib.toggleFavorite("A"), true)
eq(lib.toggleFavorite("D"), true)
local favs = lib.filterRows(rows, "fav")
eq(rowKeys(favs), "A,D", "favourites tab keeps row order")
eq(#favs[1].lines, 3, "favourite row carries all lines")

-- recents tab: newest first, merged row lookup by key
eq(lib.pushRecent("C"), true)
eq(lib.pushRecent("B"), true)
local recent = lib.filterRows(rows, "recent")
eq(rowKeys(recent), "B,C", "recents tab newest first")
eq(#recent[1].lines, 2, "recent row B carries both lines")

-- tabs in first-seen group order
local tabs = lib.tabs(rows)
eq(tabs[1].id, "fav"); eq(tabs[2].id, "recent"); eq(tabs[3].id, "G1"); eq(tabs[4].id, "G2")

-- goodline selection uses row.lines (incl. non-contiguous)
local good = { lines = { A = "http://a2", B = "http://b2" } }
eq(lib.chooseLine(rows[1], channels, good), 3, "A chooses line index 3")
eq(lib.chooseLine(rows[2], channels, good), 5, "B chooses line index 5")
eq(lib.chooseLine(rows[1], channels, nil), 1, "no goodline -> first line")
""")


# --------------------------------------------------------------------------- #
# library.lua - F16: per-line mode keeps one row per line + logicalRow failover
# --------------------------------------------------------------------------- #
class LibraryLogicalRowTests(ModuleTestCase):
    def test_per_line_build_unchanged(self):
        self.run_lua(r"""
local lib = newLib()
local channels = sampleChannels()
local rows = lib.buildRows(channels, true)
eq(#rows, 7, "per-line mode shows one row per source line")
local expected = {
    "Alpha (1/3)", "Beta (1/2)", "Alpha (2/3)", "Gamma",
    "Beta (2/2)", "Alpha (3/3)", "Delta",
}
for i = 1, 7 do
    eq(rows[i].first, i, "first " .. i)
    eq(rows[i].last, i, "last " .. i)
    eq(rows[i].count, 1, "count " .. i)
    eq(rows[i].lines[1], i, "lines " .. i)
    eq(#rows[i].lines, 1, "single line " .. i)
    truthy(rows[i].perLine, "perLine flag " .. i)
    eq(rows[i].name, expected[i], "suffix name " .. i)
end
-- rowAtChannel still works for per-line rows (each row lists exactly one index)
for i = 1, 7 do
    local r, ri = lib.rowAtChannel(rows, i)
    truthy(r ~= nil)
    eq(ri, i, "per-line rowAtChannel rowIndex")
    eq(r.first, i)
end
local r, ri = lib.rowAtChannel(rows, 99)
truthy(r == nil and ri == nil, "per-line rowAtChannel out of range")
""")

    def test_logical_row_merges_all_lines_of_key(self):
        self.run_lua(r"""
local lib = newLib()
local channels = sampleChannels()
local rows = lib.buildRows(channels, true)

for _, ri in ipairs({ 1, 3, 6 }) do
    local lr = lib.logicalRow(rows, rows[ri])
    truthy(lr ~= nil, "logicalRow nil for row " .. ri)
    eq(lr.key, "A", "key")
    eq(lr.name, "Alpha", "base name without (n/N) suffix")
    eq(lr.group, "G1", "group")
    eq(table.concat(lr.lines, ","), "1,3,6", "all A lines in order")
    eq(lr.count, 3, "count = all lines")
    eq(lr.first, 1, "first = first line index"); eq(lr.last, 6, "last = last line index")
    eq(lr.lineNo, rows[ri].lineNo, "selected lineNo kept")
    eq(lr.lineTotal, 3, "lineTotal kept")
    eq(lr.logical, true, "logical flag")
    truthy(not lr.perLine, "merged logical row is not a per-line row")
end

local lrB = lib.logicalRow(rows, rows[5])
eq(lrB.key, "B"); eq(lrB.name, "Beta")
eq(table.concat(lrB.lines, ","), "2,5", "B all lines")
eq(lrB.count, 2); eq(lrB.first, 2); eq(lrB.last, 5); eq(lrB.lineNo, 2)

local lrC = lib.logicalRow(rows, rows[4])
eq(lrC.key, "C"); eq(lrC.name, "Gamma"); eq(table.concat(lrC.lines, ","), "4"); eq(lrC.count, 1)

truthy(lib.logicalRow(rows, nil) == nil, "logicalRow(rows, nil) must be nil")
truthy(lib.logicalRow(nil, rows[1]) ~= nil, "logicalRow(nil, row) still returns that row's channel")
local lrNil = lib.logicalRow(nil, rows[1])
eq(table.concat(lrNil.lines, ","), "1", "with no rows list, only the row's own line is known")
eq(lrNil.count, 1, "nil rows fallback count")
eq(lrNil.name, "Alpha", "nil rows fallback still strips the suffix")

-- channel-mode rows are already logical and are returned unchanged
local chRows = lib.buildRows(channels, false)
truthy(lib.logicalRow(chRows, chRows[1]) == chRows[1], "non-per-line row returned as-is")
truthy(lib.logicalRow(chRows, nil) == nil)
""")

    def test_logical_row_supports_failover_and_choice(self):
        self.run_lua(r"""
local lib = newLib()
local channels = sampleChannels()
local rows = lib.buildRows(channels, true)
local lr = lib.logicalRow(rows, rows[3])   -- user picked Alpha line 2/3

-- position of the chosen line inside the logical row (tv.lua sets state.lineIdx from it)
local pos
for i, ci in ipairs(lr.lines) do
    if ci == rows[3].first then pos = i end
end
eq(pos, 2, "picked per-line row maps to position 2 of the logical channel")

-- failover loop over the logical row reaches all 3 lines
local seen = {}
for li = 1, lr.count do seen[#seen + 1] = channels[lr.lines[li]].url end
eq(table.concat(seen, " "), "http://a1 http://a2 http://a3", "failover walks all A lines")

-- remembered goodline works on the merged row, and per-line rows keep old behaviour
local good = { lines = { A = "http://a2" } }
eq(lib.chooseLine(lr, channels, good), 3, "chooseLine uses remembered URL across merged lines")
eq(lib.chooseLine(lr, channels, nil), 1, "chooseLine falls back to first line")
eq(lib.chooseLine(rows[6], channels, good), 6, "plain per-line row still returns its own line")
""")


# --------------------------------------------------------------------------- #
# library.lua - F10: favourites/recents saved atomically (tmp + rename)
# --------------------------------------------------------------------------- #
class LibraryAtomicStateTests(ModuleTestCase):
    def test_favorites_and_recents_written_atomically(self):
        self.run_lua(r"""
local lib = newLib()
local favPath = TEST_HOME .. "/favorites.txt"
local recPath = TEST_HOME .. "/recents.txt"

-- favourites: toggle writes through .tmp + rename, no temp left behind
eq(lib.toggleFavorite("A"), true)
eq(readAll(favPath), "A\n", "favorites.txt after first toggle")
truthy(not fileExists(favPath .. ".tmp"), "favorites temp left behind")
eq(lib.toggleFavorite("B"), true)
eq(readAll(favPath), "A\nB\n")
eq(lib.toggleFavorite("A"), false)
eq(readAll(favPath), "B\n")
eq(lib.toggleFavorite("A"), true)
eq(readAll(favPath), "B\nA\n")
truthy(not fileExists(favPath .. ".tmp"), "favorites temp left behind after toggles")

-- recents: newest first, unique
eq(lib.pushRecent("C"), true)
eq(readAll(recPath), "C\n")
eq(lib.pushRecent("A"), true)
eq(readAll(recPath), "A\nC\n")
eq(lib.pushRecent("C"), true)
eq(readAll(recPath), "C\nA\n")
truthy(not fileExists(recPath .. ".tmp"), "recents temp left behind")

-- reload through a fresh instance to prove the persisted state is complete
local lib2 = newLib()
eq(lib2.loadFavorites(), 2, "reloaded favourite count")
eq(table.concat(lib2.favoriteKeys(), ","), "B,A", "reloaded favourite order")
eq(lib2.loadRecents(), 2, "reloaded recent count")
eq(table.concat(lib2.recents(), ","), "C,A", "reloaded recent order")

-- the save really is <path>.tmp -> <path> (observe os.rename)
local origRename = os.rename
local seen = {}
os.rename = function(a, b)
    local ok, err = origRename(a, b)
    if ok then seen[#seen + 1] = a .. " -> " .. b end
    return ok, err
end
local okFav = lib.saveFavorites()
local okRec = lib.saveRecents()
os.rename = origRename
eq(okFav, true, "saveFavorites returned true")
eq(okRec, true, "saveRecents returned true")
truthy(#seen >= 2, "expected os.rename calls for saveFavorites/saveRecents, saw " .. #seen)
eq(seen[1], favPath .. ".tmp -> " .. favPath, "favorites rename source/destination")
eq(seen[2], recPath .. ".tmp -> " .. recPath, "recents rename source/destination")
truthy(not fileExists(favPath .. ".tmp"), "no favorites temp after rename")
truthy(not fileExists(recPath .. ".tmp"), "no recents temp after rename")

-- existing destination is replaced (not appended / not truncated in place)
eq(readAll(favPath), "B\nA\n")
eq(readAll(recPath), "C\nA\n")
""")

    def test_failed_temp_write_keeps_previous_state(self):
        self.run_lua(r"""
local lib = newLib()
local recPath = TEST_HOME .. "/recents.txt"
eq(lib.pushRecent("A"), true)
eq(lib.pushRecent("B"), true)
eq(readAll(recPath), "B\nA\n")

-- make the .tmp open fail: save must report false and the old file must survive intact
local origOpen = io.open
io.open = function(p, mode)
    if p == recPath .. ".tmp" then return nil end
    return origOpen(p, mode)
end
local ok = lib.saveRecents()
io.open = origOpen
eq(ok, false, "saveRecents must return false when the temp file cannot be opened")
eq(readAll(recPath), "B\nA\n", "previous recents file intact after failed save")
truthy(not fileExists(recPath .. ".tmp"), "no temp after failed save")

local favPath = TEST_HOME .. "/favorites.txt"
eq(lib.toggleFavorite("A"), true)
eq(readAll(favPath), "A\n")
io.open = function(p, mode)
    if p == favPath .. ".tmp" then return nil end
    return origOpen(p, mode)
end
ok = lib.saveFavorites()
io.open = origOpen
eq(ok, false, "saveFavorites must return false when the temp file cannot be opened")
eq(readAll(favPath), "A\n", "previous favorites file intact after failed save")
""")


# --------------------------------------------------------------------------- #
# data.lua - F10: saveCache atomic + loadCache round-trip
# --------------------------------------------------------------------------- #
class DataCacheAtomicTests(ModuleTestCase):
    def test_saveCache_is_atomic_and_round_trips(self):
        self.run_lua(r"""
local data = newData()
local sf = { name = "sample", file = "/playlists/sample.m3u", real = "/playlists/sample.m3u", mtime = 1234, size = 5678 }
local content = table.concat({
    "#EXTM3U",
    '#EXTINF:-1 tvg-name="One" group-title="G",One',
    "http://example.com/one.m3u8",
    '#EXTINF:-1 tvg-name="Two" group-title="G",Two',
    "https://example.com/two.m3u8",
}, "\n")
local channels = data.parseM3U(content)
eq(#channels, 2)
local cp = data.cachePath(sf)

eq(data.saveCache(sf, channels), true, "saveCache returned true")
truthy(fileExists(cp), "cache file exists at cachePath")
truthy(not fileExists(cp .. ".tmp"), "no cache temp left behind")

local loaded = data.loadCache(sf)
truthy(loaded ~= nil, "loadCache returned nil after save")
eq(#loaded, 2, "cache round-trip channel count")
eq(loaded[1].name, "One"); eq(loaded[1].url, "http://example.com/one.m3u8"); eq(loaded[1].key, "One")
eq(loaded[1].lineNo, 1); eq(loaded[1].lineTotal, 1)
eq(loaded[2].name, "Two"); eq(loaded[2].url, "https://example.com/two.m3u8")

-- mtime/size are part of the cache key check (F1 caller contract): mismatch -> reject
local stale = { name = "sample", file = sf.file, real = sf.real, mtime = sf.mtime, size = sf.size + 1 }
truthy(data.loadCache(stale) == nil, "loadCache must reject a size mismatch")
local stale2 = { name = "sample", file = sf.file, real = sf.real, mtime = sf.mtime + 1, size = sf.size }
truthy(data.loadCache(stale2) == nil, "loadCache must reject an mtime mismatch")

-- second save replaces the existing cache through <path>.tmp -> <path>
local content2 = "#EXTM3U\n#EXTINF:-1 tvg-name=\"One\",One\nhttp://example.com/one-new.m3u8\n"
local channels2 = data.parseM3U(content2)
eq(#channels2, 1)
local origRename = os.rename
local seen = {}
os.rename = function(a, b)
    local ok, err = origRename(a, b)
    if ok then seen[#seen + 1] = a .. " -> " .. b end
    return ok, err
end
local ok2 = data.saveCache(sf, channels2)
os.rename = origRename
eq(ok2, true, "second saveCache returned true")
truthy(#seen >= 1, "saveCache did not call os.rename")
eq(seen[1], cp .. ".tmp -> " .. cp, "cache rename source/destination")
truthy(not fileExists(cp .. ".tmp"), "no temp after replacing cache")
local loaded2 = data.loadCache(sf)
eq(#loaded2, 1, "cache now holds the new channels")
eq(loaded2[1].url, "http://example.com/one-new.m3u8")
""")

    def test_failed_cache_write_keeps_old_cache(self):
        self.run_lua(r"""
local data = newData()
local logs = {}
data = newData(logs)
local sf = { name = "sample", file = "/playlists/sample.m3u", real = "/playlists/sample.m3u", mtime = 1, size = 2 }
local channels = data.parseM3U("#EXTM3U\n#EXTINF:-1 tvg-name=\"Old\",Old\nhttp://example.com/old.m3u8\n")
local cp = data.cachePath(sf)
eq(data.saveCache(sf, channels), true)
truthy(data.loadCache(sf) ~= nil, "initial cache loads")

local channels2 = data.parseM3U("#EXTM3U\n#EXTINF:-1 tvg-name=\"New\",New\nhttp://example.com/new.m3u8\n")
local origOpen = io.open
io.open = function(p, mode)
    if p == cp .. ".tmp" then return nil end
    return origOpen(p, mode)
end
local ok = data.saveCache(sf, channels2)
io.open = origOpen
eq(ok, false, "saveCache must return false when the temp file cannot be opened")
truthy(not fileExists(cp .. ".tmp"), "no temp after failed cache save")
local loaded = data.loadCache(sf)
truthy(loaded ~= nil, "old cache still loads after failed save")
eq(#loaded, 1); eq(loaded[1].url, "http://example.com/old.m3u8", "old cache content intact")
local sawLog = false
for _, line in ipairs(logs) do if line:find("缓存保存失败", 1, true) then sawLog = true end end
truthy(sawLog, "failure is logged with the existing log style")
""")


# --------------------------------------------------------------------------- #
# bitmap.lua - F19: open(2) mode passed as C int via ffi.cast("int", 420)
# --------------------------------------------------------------------------- #
class BitmapOpenModeTests(ModuleTestCase):
    def test_present_passes_mode_as_c_int(self):
        self.run_lua(r"""
local realffi = require("ffi")
realffi.cdef[[
int open(const char *pathname, int flags, ...);
long write(int fd, const void *buf, unsigned long count);
int close(int fd);
]]

-- Intercept the libc calls: ffi.C.open cannot be resolved on the Windows test
-- host, and intercepting lets us inspect the exact argument types bitmap.lua used.
local calls = {}
local stub = setmetatable({
    C = {
        open = function(path, flags, mode)
            local modeType = type(mode)
            calls.open = {
                path = type(path) == "string" and path or realffi.string(path),
                flags = flags,
                mode = tonumber(mode),
                isInt = modeType == "cdata" and realffi.typeof(mode) == realffi.typeof("int"),
                isNumber = modeType == "number",
            }
            return 9
        end,
        write = function(fd, buf, n)
            calls.write = { fd = fd, n = tonumber(n) }
            return n
        end,
        close = function(fd) calls.close = fd; return 0 end,
    },
}, { __index = realffi })
package.loaded["ffi"] = stub

local overlays = {}
mp = {
    commandv = function(...) overlays[#overlays + 1] = { ... }; return true end,
    msg = { info = function() end },
}

local Bitmap = require("bitmap")
local canvas = Bitmap.new("dos386")
local ok, err = canvas:present("/tmp/tern_frame.raw", 55)
truthy(ok, "Canvas:present failed: " .. tostring(err))

truthy(calls.open ~= nil, "ffi.C.open was not called")
eq(calls.open.path, "/tmp/tern_frame.raw")
eq(calls.open.flags, 577, "O_WRONLY|O_CREAT|O_TRUNC flags")
eq(calls.open.mode, 420, "mode 0644")
truthy(calls.open.isInt, "F19: open mode must be a C int (ffi.cast('int', 420)); typeof was not int (isNumber=" .. tostring(calls.open.isNumber) .. ")")
truthy(not calls.open.isNumber, "mode must not be passed as a Lua double")

eq(calls.write.fd, 9)
eq(calls.write.n, 1024 * 768 * 4, "full-frame write size")
eq(calls.close, 9)
eq(#overlays, 1, "overlay-add called once")
local a = overlays[1]
eq(a[1], "overlay-add"); eq(a[2], 55); eq(a[3], 0); eq(a[4], 0)
eq(a[5], "/tmp/tern_frame.raw"); eq(a[6], 0); eq(a[7], "bgra")
eq(a[8], 1024); eq(a[9], 768); eq(a[10], 1024 * 4)
""")


if __name__ == "__main__":
    unittest.main(verbosity=2)
