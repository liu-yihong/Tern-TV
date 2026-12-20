# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-4 R2: tv.lua local-variable headroom and the module split.

Guards:
  * config.lua, util.lua, the feature modules (power, linecheck, search,
    autoupdate, overlays, selfupdate) and the two renderer view modules
    (modernview, retroview) load on their own via require() in the
    LuaJIT runtime the app uses, with no mpv/tv.lua needed;
  * pure helpers moved to util.lua keep their behaviour, and the module
    factories construct and expose the expected interfaces;
  * tv.lua is clearly smaller than the 4,821-line audit baseline and still
    compiles with 30 extra top-level locals appended (LuaJIT allows 200; the
    pre-split main chunk only had 4 slots left);
  * a real tv.lua boot loads every new module through the harness and exposes
    the renderer names through the harness test interface (AUDIT-5 S3; tv.lua
    writes no globals).
"""
from __future__ import annotations

import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
SRC_DIR = PROJECT_DIR / "src"
REPO_ROOT = PROJECT_DIR.parent
TV_LUA = SRC_DIR / "tv.lua"
LUPA_DIR = REPO_ROOT / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lupa.luajit21 import LuaRuntime  # noqa: E402

from lua_harness import DEFAULT_PLAYLIST, HarnessTestCase, lua_to_py, test_api  # noqa: E402
from test_audit import FAST  # noqa: E402

MODULES = ["config", "util", "power", "linecheck", "search", "autoupdate", "overlays", "retroview", "modernview", "selfupdate", "about", "bootinfo", "credits", "qr_repo", "bootconfig", "bootseq", "bootsound", "bootmodern", "bootanim", "quit", "volume", "memtrim"]
FEATURE_MODULES = ["power", "linecheck", "search", "autoupdate", "overlays", "retroview", "modernview", "selfupdate", "bootseq", "bootsound", "bootmodern", "bootanim", "quit", "volume", "memtrim"]
BASELINE_LINES = 4821


def _lua_quote(s):
    return '"' + str(s).replace('\\', '/').replace('"', '\\"') + '"'


def _runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path = " + _lua_quote(str(SRC_DIR) + "/?.lua;") + " .. package.path")
    return lua


class TestAudit4R2Modules(unittest.TestCase):
    def test_each_module_file_exists_and_loads_standalone(self):
        for name in MODULES:
            path = SRC_DIR / (name + ".lua")
            self.assertTrue(path.is_file(), "missing module src/%s.lua" % name)
            self.assertGreater(path.stat().st_size, 100, "src/%s.lua is unexpectedly empty" % name)
            self.assertLessEqual(len(path.read_text(encoding="utf-8").splitlines()), 1200,
                                 "src/%s.lua should stay at most 1200 lines" % name)
        lua = _runtime()
        rows = lua_to_py(lua.execute(
            "local names = {'config','util','power','linecheck','search','autoupdate','overlays','retroview','modernview','selfupdate','about','bootinfo','credits','qr_repo','bootconfig','bootseq','bootsound','bootmodern','bootanim','quit','volume','memtrim'}\n"
            "local out = {}\n"
            "for i, n in ipairs(names) do\n"
            "  local ok, mod = pcall(require, n)\n"
            "  out[i] = { name = n, ok = ok, kind = type(mod), new = type(mod) == 'table' and type(mod.new) or nil }\n"
            "end\n"
            "return out"))
        self.assertEqual(len(rows), len(MODULES))
        for row in rows:
            self.assertTrue(row["ok"], "require(%r) failed standalone" % row["name"])
            self.assertEqual(row["kind"], "table", "module %s did not return a table" % row["name"])
            if row["name"] in FEATURE_MODULES:
                self.assertEqual(row["new"], "function", "%s should expose .new(env)" % row["name"])

    def test_moved_pure_helpers_keep_their_behaviour(self):
        lua = _runtime()
        out = lua_to_py(lua.execute(r'''
local C = require('config')
local U = require('util')
local hs = U.parse_hidden(U.encode_hidden({ 'a|b', 'c\\d' }))
return {
  w = C.W, h = C.H, theme_count = #C.THEME_ORDER, mono = C.THEME_NAMES.mono,
  keys = #C.ALL_KEYS, sleep = C.SLEEP_TIMER_NAMES[30],
  uth = U.uth('abcdef', 3),
  basename = U.basename('/storage/roms/TV/guovin2.m3u'),
  rgb = U.rgb_bgr('112233'),
  esc = U.esc('a{b}\\c'),
  hidden1 = hs[1], hidden2 = hs[2], hiddenn = #hs,
  cycle = U.settings_cycle({ 10, 20, 30 }, 20, 1),
  bits = U.fmt_bits(1500000), rate = U.fmt_bytes_rate(2048),
  codec = U.short_codec('H.264 / AVC / MPEG-4 AVC', C.CODEC_SHORT),
  units = U.ass_text_units('ab', 10),
}
'''))
        self.assertEqual(out["w"], 1024)
        self.assertEqual(out["h"], 768)
        self.assertEqual(out["theme_count"], 5)
        self.assertEqual(out["mono"], "经典黑白")
        self.assertEqual(out["keys"], 21)  # uiux28: + VOLUME_UP/VOLUME_DOWN hardware keys
        self.assertEqual(out["sleep"], "30 分钟")
        self.assertEqual(out["uth"], "ab…")
        self.assertEqual(out["basename"], "guovin2")
        self.assertEqual(out["rgb"], "332211")
        self.assertEqual(out["esc"], "a｛b｝／c")
        self.assertEqual(out["hidden1"], "a|b")
        self.assertEqual(out["hidden2"], "c\\d")
        self.assertEqual(out["hiddenn"], 2)
        self.assertEqual(out["cycle"], 30)
        self.assertEqual(out["bits"], "1.50 Mbps")
        self.assertEqual(out["rate"], "2 KB/s")
        self.assertEqual(out["codec"], "H.264")
        self.assertEqual(out["units"], 12)  # floor(2 * 10 * 0.58 + 0.5)

    def test_module_factories_construct_and_expose_interfaces(self):
        lua = _runtime()
        out = lua_to_py(lua.execute(r'''
local C = require('config')
local U = require('util')
local scheduled = 0
mp = {
  add_periodic_timer = function() scheduled = scheduled + 1 end,
  add_timeout = function() end,
  get_property = function() return nil end,
  set_property_number = function() end,
}
local state = { lineTimes = {}, searchLast = '', searchLastPath = C.HOME .. '/search_last.txt' }
local settings = { theme = 'modern', volume = 80 }
local env = { state = state, settings = settings, Config = C, Util = U, log = function() end,
  U = {}, Mascot = nil, Bitmap = nil,
  ov = { remove = function() end }, vol_ov = { remove = function() end },
  get_channels = function() return {} end, get_rows = function() return {} end,
  get_tabs = function() return {} end, current_rows = function() return {} end,
  render = function() end, overlays = {}, power = {} }
local P = require('power').new(env)
local L = require('linecheck').new(env)
local S = require('search').new(env)
local A = require('autoupdate').new(env)
local O = require('overlays').new(env)
local R = require('retroview').new(env)
local M = require('modernview').new(env)
local SU = require('selfupdate').new(env)
local MT = require('memtrim').new(env)
local mk = {}
for k in pairs(M) do mk[#mk+1] = k end
table.sort(mk)
local st = O.overlay_style()
return {
  scheduled = scheduled,
  p = type(P.set_backlight_off), pb = type(P.backlight_off), pa = type(P.ambient_key),
  l = type(L.url_host), lt = type(L.time_text), ls = type(L.start),
  s = type(S.find_channels), sk = type(S.key),
  a = type(A.run), au = type(A.update_all_sources),
  o = type(O.draw_play_overlay), ob = type(O.show_channel_banner), om = type(O.show_play_message),
  rv = type(R.draw_bitmap_volume), rl = type(R.draw_bitmap_list),
  rmd = type(R.draw_bitmap_modal), rsp = type(R.draw_bitmap_splash),
  mr = type(M.render), mn = type(M.name_width), mkeys = table.concat(mk, ','),
  su = type(SU.check), sm = type(SU.maybe_auto_check), sb = type(SU.has_update_badge),
  sr = type(SU.restart_now), sv = type(SU.slot_label), sl = SU.slot_label(),
  mt = type(MT.schedule), ma = type(MT.available), ms = type(MT.stats), mst = MT.stats.scheduled,
  bg = st.bg, font = st.font,
  ipv6 = L.url_host('http://[2409:8a55:1234:5678::1]:8080/live/1.m3u8'),
  unsupported = L.time_text('rtmp://example.test/live/1'),
}
'''))
        self.assertEqual(out["scheduled"], 3, "overlays should own the three periodic repaint timers")
        for key in ("p", "pb", "pa", "l", "lt", "ls", "s", "sk", "a", "au", "o", "ob", "om",
                    "su", "sm", "sb", "sr", "sv", "mt", "ma"):
            self.assertIn(out[key], ("function", "boolean", "number"), "missing interface %s: %r" % (key, out[key]))
        self.assertEqual(out["sl"], "base", "the standalone selfupdate factory labels a non-slot APP_DIR base")
        self.assertEqual(out["ms"], "table", "memtrim exposes stats")
        self.assertEqual(out["mst"], 0, "memtrim schedules nothing at construction")
        # Post-AUDIT-5 renderer split: both view factories construct with a stubbed
        # env and expose the exact renderer/ModernUI interface (independent of tv.lua).
        for key in ("rv", "rl", "rmd", "rsp", "mr", "mn"):
            self.assertEqual(out[key], "function", "missing renderer interface %s" % key)
        self.assertEqual(out["mkeys"],
                         "active_tab_index,display_group,display_name,group_counts,group_resolution,"
                         "group_tabs,message_box,name_text,name_width,render,row_value")
        self.assertEqual(out["l"], "function")
        self.assertEqual(out["bg"], "0D0905", "modern overlay bg is rgb_bgr(05090D)")
        self.assertEqual(out["font"], "Noto Sans SC")
        self.assertEqual(out["ipv6"], "[2409:8a55:1234:5678::1]:8080", "bracketed IPv6 host must not be cut at ':'")
        self.assertEqual(out["unsupported"], "不支持测速", "non-HTTP(S) lines are never probed")


class TestAudit4R2Headroom(unittest.TestCase):
    def test_tv_lua_is_clearly_smaller_than_the_audit_baseline(self):
        lines = TV_LUA.read_text(encoding="utf-8").splitlines()
        self.assertLess(len(lines), BASELINE_LINES,
                        "AUDIT-4 R2: tv.lua must stay below the %d-line baseline" % BASELINE_LINES)
        self.assertLessEqual(len(lines), 2400,
                             "AUDIT-4 R2/5: tv.lua should stay clearly smaller after the renderer split (got %d lines)" % len(lines))

    def test_tv_lua_compiles_with_thirty_extra_top_level_locals(self):
        src = TV_LUA.read_text(encoding="utf-8")
        tmp_root = HERE / ".tmp"
        tmp_root.mkdir(exist_ok=True)
        tmp = tmp_root / ("audit4-r2-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            probe = tmp / "tv_probe.lua"
            tail = "\n".join("local __r2_probe_%d = %d" % (i, i) for i in range(30))
            probe.write_text(src + "\n" + tail + "\n", encoding="utf-8")
            lua = LuaRuntime(unpack_returned_tuples=True)
            ok, err = lua.execute("local f, e = loadfile(%s); return f ~= nil, tostring(e or '')" % _lua_quote(str(probe)))
            self.assertTrue(ok, "tv.lua failed to compile with 30 extra top-level locals (R2 headroom regression): %s" % err)
            ok0, err0 = lua.execute("local f, e = loadfile(%s); return f ~= nil, tostring(e or '')" % _lua_quote(str(TV_LUA)))
            self.assertTrue(ok0, "tv.lua no longer compiles: %s" % err0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestAudit4R2TvWiring(HarnessTestCase):
    def test_boot_loads_all_modules_and_keeps_public_render_names(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        loaded = lua_to_py(h.lua.execute(
            "local out = {}\n"
            "for _, n in ipairs({'config','util','power','linecheck','search','autoupdate','overlays','retroview','modernview','selfupdate'}) do\n"
            "  out[n] = package.loaded[n] ~= nil\n"
            "end\n"
            "return out"))
        # about/bootinfo/credits/qr_repo are lazy-loaded by the About screens;
        # the core modules below are the ones tv.lua boot must load.
        for name in MODULES[:10]:
            self.assertTrue(loaded.get(name), "tv.lua boot did not load src/%s.lua" % name)
        # AUDIT-5 S3: tv.lua keeps its renderers/scaffolding local; the harness
        # reaches them through src/testapi.lua, never through globals.
        api = test_api(h)
        for name in ("draw_play_overlay", "draw_modern_overlay", "draw_bitmap_modal",
                     "draw_bitmap_list", "draw_bitmap_splash", "show_channel_banner",
                     "render", "toggle_fav", "play_line", "try_next_line",
                     "build_log_view", "source_add_submit", "update_all_sources",
                     "open_add_source"):
            self.assertEqual(h.eval("type(require('testapi').get().%s)" % name), "function",
                             "test interface is missing %s" % name)
        self.assertEqual(h.eval("type(require('testapi').get().state)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().SettingsKit)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().ModernUI)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().SelfUpdate)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().MemTrim)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().Ctx)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().fail_list)"), "function")
        self.assertTrue(bool(h.eval("package.loaded.memtrim ~= nil")), "tv.lua boot must load memtrim")
        self.assertIsNotNone(api.state, "the test interface must expose tv.lua's state table")
        rows = lua_to_py(api.SettingsKit.rows("play"))
        ids = [str(r["id"]) for r in rows]
        self.assertEqual(ids[0], "auto_failover")
        self.assertIn("listen_only", ids)
        self.assertIn("sleep_end", ids)


if __name__ == "__main__":
    unittest.main()
