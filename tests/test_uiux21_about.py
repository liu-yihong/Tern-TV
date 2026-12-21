#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux21 About: bootinfo facts, QR/credits generator, four tabs, license
viewer, diagnostics export and replay hook.

Drives both the standalone Lua modules under LuaJIT and the real tv.lua through
the off-device harness (modern ASS and retro bitmap themes).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
PROJECT_DIR = HERE.parent
SRC_DIR = PROJECT_DIR / "src"
REPO_ROOT = PROJECT_DIR.parent
LUPA_DIR = REPO_ROOT / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))

from lupa.luajit21 import LuaRuntime  # noqa: E402

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402

TMP = HERE / ".tmp"


def _q(s):
    return '"' + str(s).replace('\\', '/').replace('"', '\\"') + '"'


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path = " + _q(str(SRC_DIR) + "/?.lua;") + " .. package.path")
    return lua


def _open_about(case, theme="modern", env=None):
    settings = dict(FAST, theme=theme)
    kwargs = {"settings": settings}
    if theme != "modern":
        kwargs["preload_script"] = BITMAP_RECORDER
    if env:
        kwargs["env"] = env
    h = case.boot(DEFAULT_PLAYLIST, **kwargs)
    h.press("START"); h.press("DOWN", 4); h.press("A")
    return h


def _screen_text(h, theme):
    return plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))


# ============================================================ generator/data ===
class TestAboutDataGenerator(unittest.TestCase):
    def test_generator_check_and_qr_matrix(self):
        if not (PROJECT_DIR / "github-build" / "artifact-gate3a" / "gate3a-mpv" / "licenses" / "runtime" / "LIBRARIES.tsv").is_file():
            self.skipTest("full-bundle LIBRARIES.tsv not present (public checkout); --check needs it")
        r = subprocess.run([sys.executable, str(PROJECT_DIR / "tools" / "gen_about_data.py"), "--check"],
                           cwd=str(PROJECT_DIR), capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, (r.stdout or "") + (r.stderr or ""))
        lua = runtime()
        out = lua_to_py(lua.execute("""
          local Q = require('qr_repo')
          local C = require('credits')
          return { url = Q.url, version = Q.version, level = Q.level, modules = Q.modules,
                   quiet = Q.quiet, px = Q.module_px, nrows = #Q.rows, row1 = Q.rows[1],
                   base = #C.base, full = #C.full,
                   has_gp = (function() for _,e in ipairs(C.base) do if e.name == 'gptokeyb' then return true end end end)(),
                   has_font = (function() for _,e in ipairs(C.base) do if e.name == 'Liberation Sans Regular' then return true end end end)(),
                   has_mpv = (function() for _,e in ipairs(C.full) do if e.name == 'mpv (modified)' then return true end end end)(),
                   has_runtime = (function() for _,e in ipairs(C.full) do if e.name == 'libegl1' then return true end end end)(),
                   no_built = (function() for _,e in ipairs(C.full) do if e.name == 'built-from-source' then return false end end return true end)() }
        """))
        self.assertEqual(out["url"], "https://github.com/liu-yihong/Tern-TV")
        self.assertEqual((out["version"], out["level"], out["modules"], out["quiet"], out["px"]),
                         (3, "M", 29, 4, 4))
        self.assertEqual(out["nrows"], 29)
        self.assertEqual(len(out["row1"]), 29)
        self.assertTrue((SRC_DIR / "qr_repo.lua").read_text(encoding="utf-8").startswith("-- SPDX-License-Identifier: GPL-3.0-or-later"))
        self.assertTrue((SRC_DIR / "credits.lua").read_text(encoding="utf-8").startswith("-- SPDX-License-Identifier: GPL-3.0-or-later"))
        self.assertGreater(len((SRC_DIR / "credits.lua").read_text(encoding="utf-8").splitlines()), 80)
        self.assertEqual(out["base"], 10)
        self.assertEqual(out["full"], 71)
        self.assertTrue(out["has_gp"] and out["has_font"] and out["has_mpv"] and out["has_runtime"] and out["no_built"])
        # Compare the generated matrix with segno (29x29, version 3 / M).
        for p in (REPO_ROOT / ".tools" / "tmp" / "segno", REPO_ROOT / ".tools" / "segno"):
            if p.is_dir() and str(p) not in sys.path:
                sys.path.insert(0, str(p))
        try:
            import segno  # type: ignore
        except ImportError:
            self.skipTest("segno unavailable for independent matrix check")
        qr = segno.make("https://github.com/liu-yihong/Tern-TV", version=3, error="m", micro=False, boost_error=False)
        rows = ["".join("X" if v else "." for v in row) for row in qr.matrix]
        self.assertEqual(len(rows), 29)
        self.assertTrue(all(len(x) == 29 for x in rows))
        # Re-read the Lua rows and compare exactly.
        got = lua_to_py(lua.execute("return require('qr_repo').rows"))
        self.assertEqual(list(got), rows)

    def test_qr_runs_reconstruct_the_matrix(self):
        lua = runtime()
        out = lua_to_py(lua.execute("""
          local A = require('about')
          local Q = require('qr_repo')
          local _, runs = A.qr_runs()
          local grid = {}
          for r=1,29 do grid[r] = {}; for k=1,29 do grid[r][k] = '.' end end
          for _,run in ipairs(runs) do
            for k=run.col, run.col+run.len-1 do grid[run.row+1][k+1] = 'X' end
          end
          local bad = 0
          for r=1,29 do if table.concat(grid[r]) ~= Q.rows[r] then bad = bad + 1 end end
          return { nruns = #runs, bad = bad, first_row0 = runs[1].row, first_col0 = runs[1].col,
                   min_row = (function() local m=99; for _,x in ipairs(runs) do if x.row<m then m=x.row end end return m end)(),
                   max_row = (function() local m=-1; for _,x in ipairs(runs) do if x.row>m then m=x.row end end return m end)(),
                   min_col = (function() local m=99; for _,x in ipairs(runs) do if x.col<m then m=x.col end end return m end)(),
                   max_col = (function() local m=-1; for _,x in ipairs(runs) do if x.col+x.len-1>m then m=x.col+x.len-1 end end return m end)() }
        """))
        self.assertEqual(out["bad"], 0)
        self.assertLess(out["nruns"], 400)
        self.assertEqual((out["min_row"], out["min_col"]), (0, 0))
        self.assertEqual((out["max_row"], out["max_col"]), (28, 28))


class TestBootInfo(unittest.TestCase):
    def test_full_facts_and_pcall_omission(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r"""
          local B = require('bootinfo')
          local function bcmd(f) return 'for d in /sys/class/power_supply/*; do [ "$(cat "$d/type" 2>/dev/null)" = Battery ] && cat "$d/' .. f .. '" 2>/dev/null; done' end
          local files = {
            ['/proc/meminfo'] = 'MemTotal: 2048000 kB\nMemAvailable: 1400000 kB\n',
            ['/proc/device-tree/model'] = 'XIFAN NGP45HT\0',
            ['/proc/cpuinfo'] = 'processor : 0\nprocessor : 1\nprocessor : 2\nHardware : Rockchip RK3562\n',
            ['/proc/mounts'] = 'dev /storage/roms exfat rw 0 0\n',
            ['/sys/class/net/wlan0/operstate'] = 'up\n',
          }
          local i = B.read({ Config = {APP_VERSION='2026.12.22', APP_BUILD='uiux20', HOME='/h', APP_DIR='/h/app/b', W=1024, H=768},
            state = {selfUpdate={slot='app/b'}}, get_channels=function() return {1,2,3} end,
            get_tabs=function() return {1,2} end, list_sources=function() return {1} end },
            { files = files, statvfs = function() return 123456789, 987654321 end,
              shell = {[bcmd('capacity')]='95\n', [bcmd('status')]='Discharging\n',
                       ['cat /sys/class/power_supply/*/capacity']='10\n76\n5\n', ['cat /sys/class/power_supply/*/status']='Charging\nDischarging\nCharging\n',
                       ['cat /sys/class/power_supply/*/type']='Mains\nBattery\nUSB\n'},
              mp = { get_property = function(name)
                if name == 'mpv-version' then return 'mpv 0.42.0' end
                if name == 'ffmpeg-version' then return 'ffmpeg version 9.1' end
              end },
              uptime_s = 12, boot_ms = 274, last_run = '2026-12-19 01:00', bundle_id = 'e02791f8e6bf',
              gptokeyb = '/usr/bin/gptokeyb' })
          local u = B.read({ Config = {APP_VERSION='2026.12.22', APP_BUILD='uiux20'} },
            { files = {['/proc/meminfo']=false, ['/proc/device-tree/model']=false, ['/proc/cpuinfo']=false,
                       ['/proc/mounts']=false, ['/sys/class/net/wlan0/operstate']=false},
              shell = {['cat /sys/class/power_supply/*/capacity']=false, ['cat /sys/class/power_supply/*/status']=false,
                       ["df -kP '/storage/roms'"]=false} })
          return { i = i, u = u }
        """))
        i, u = out["i"], out["u"]
        for k, v in {
            "version": "2026.12.22", "build": "uiux20", "edition": "完整版", "model": "XIFAN NGP45HT",
            "soc": "Rockchip RK3562", "cores": 3, "mem_total_kb": 2048000, "mem_avail_kb": 1400000,
            "storage_mount": "/storage/roms", "storage_fs": "exfat", "storage_free_b": 123456789,
            "storage_total_b": 987654321, "network": "wlan0 已连接", "battery": "95% · 未充电",
            "mpv_version": "mpv 0.42.0", "ffmpeg_version": "ffmpeg version 9.1", "gptokeyb": "/usr/bin/gptokeyb",
            "app_dir": "/h/app/b", "slot": "app/b", "bundle_id": "e02791f8e6bf", "home": "/h",
            "uptime_s": 12, "boot_ms": 274, "last_run": "2026-12-19 01:00",
            "sources": 1, "channels": 3, "groups": 2,
        }.items():
            self.assertEqual(i.get(k), v, "bootinfo key %s" % k)
        self.assertIsNone(u.get("model"))
        self.assertIsNone(u.get("battery"))
        self.assertIsNone(u.get("storage_fs"))
        self.assertIsNone(u.get("sources"))
        # A missing /proc read and no mp must never raise (already returned here).
        self.assertEqual(u.get("edition"), "完整版")

    def test_edition_and_negative_counts_omit(self):
        lua = runtime()
        out = lua_to_py(lua.execute("""
          local B = require('bootinfo')
          local e = B.read({ TERN_HWDEC_BUNDLE = '0' }, { files = {}, shell = {} })
          local n = B.read({ Config = {APP_VERSION='x', APP_BUILD='uiux21'}, sources=nil, channels=nil, groups=nil }, { files={}, shell={} })
          local s = B.read({ Config = {APP_VERSION='x', APP_BUILD='uiux21'},
            Util = { uptime_ms = function() return 55000 end, BOOT_UPTIME_MS = 50000 } }, { files={}, shell={} })
          return { edition = e.edition, sources = n.sources, channels = n.channels, groups = n.groups, session = s.uptime_s }
        """))
        self.assertEqual(out["edition"], "精简版")
        self.assertEqual(out["session"], 5, "uptime is session time, not system uptime")
        self.assertIsNone(out.get("sources"))
        self.assertIsNone(out.get("channels"))
        self.assertIsNone(out.get("groups"))


# ============================================================ About module ====
class TestAboutModule(unittest.TestCase):
    def setUp(self):
        self.tmp = TMP / ("about-" + uuid.uuid4().hex[:8])
        self.home = self.tmp / "home"
        self.home.mkdir(parents=True)
        self.diag = self.tmp / "diag"
        self.diag.mkdir()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.home / "LICENSE").write_text("GPL LICENSE LINE ONE\nhttps://example.test/x?token=LICTOKEN\n", encoding="utf-8")
        (self.home / "SOURCE.txt").write_text("SOURCE LINE ONE\n", encoding="utf-8")
        (self.home / "settings.txt").write_text("source=https://example.test/live.m3u8?token=SETTINGS_TOKEN\nvolume=20\n", encoding="utf-8")
        log = "\n".join("2026-12-19 01:00:00 log line %03d https://example.test/x?token=LOGTOKEN%03d" % (i, i) for i in range(1, 251))
        (self.home / "tern.log").write_text(log + "\n", encoding="utf-8")
        (self.home / "launcher.log").write_text("2026-12-19 01:00:00 launcher line https://example.test/y?token=LAUNCHTOKEN\n", encoding="utf-8")
        self.lua = runtime()

    def _ctx(self):
        return self.lua.execute("""
          local home, diag = ...
          local render, checks, replays, toasts = 0, 0, 0, 0
          local ctx = {
            Config = { APP_VERSION='2026.12.22', APP_BUILD='uiux20', HOME=home, APP_DIR=home,
                       SETTINGS_PATH=home .. '/settings.txt', W=1024, H=768 },
            state = {}, settings = { theme = 'modern' }, DIAG_DIR = diag,
            render = function() render = render + 1 end,
            Overlays = { decoder_label = function() return '硬件解码 rkmpp-copy' end, toast = function() toasts = toasts + 1 end },
            SelfUpdate = { about_hint = function() return '检查新版本：A' end,
                            manual_check = function() checks = checks + 1 end },
            BootAnim = { replay = function() replays = replays + 1; return true end },
            get_channels = function() return {1,2,3,4,5,6} end,
            get_tabs = function() return {1,2,3} end,
            list_sources = function() return {1} end,
            counters = function() return render, checks, replays, toasts end,
          }
          return ctx
        """, str(self.home).replace("\\", "/"), str(self.diag).replace("\\", "/"))

    def test_open_tabs_rows_keys_viewer_and_replay(self):
        ctx = self._ctx()
        out = lua_to_py(self.lua.execute("""
          local ctx = ...
          local A = require('about')
          A.open(ctx); local a = A.ensure(ctx)
          local ov = A.rows(ctx)
          local tabs = {}
          local function labels() local t={}; for i,x in ipairs(A.TABS) do t[i]=x.label end; return table.concat(t, ',') end
          local out = { tab = a.tab, nrows = #ov, first = ov[1].label, labels = labels() }
          A.key(ctx, 'r'); out.t2 = a.tab; out.nsys = #A.rows(ctx); out.scroll2 = a.scroll
          local sys = A.rows(ctx); local seen = {}
          for _,r in ipairs(sys) do seen[#seen+1] = r.label end
          out.syslabels = table.concat(seen, ',')
          A.key(ctx, 'r'); out.t3 = a.tab
          A.key(ctx, 'p'); out.viewer = a.viewer and a.viewer.title or ''
          out.vlines = a.viewer and #a.viewer.lines or 0
          A.key(ctx, 'x'); out.viewer_closed = (a.viewer == nil)
          A.key(ctx, 'p'); A.key(ctx, 'x')
          A.key(ctx, 'r'); out.t4 = a.tab; local cr = A.rows(ctx); out.ncredits = #cr
          A.key(ctx, 'l'); out.back = a.tab
          A.key(ctx, 'l'); A.key(ctx, 'l')
          out.t1 = a.tab
          A.key(ctx, 'p'); out.check = (function() local r,c,re = ctx.counters(); return {render=r, checks=c, replays=re} end)()
          A.key(ctx, 'r'); A.key(ctx, 'p'); out.sysreplay = (function() local r,c,re = ctx.counters(); return re end)()
          A.key(ctx, 'l'); out.before_close = (a.tab)
          A.key(ctx, 'x'); out.closed = (ctx.state.about == nil)
          return out
        """, ctx))
        self.assertEqual(out["tab"], "overview")
        self.assertEqual(out["labels"], "概览,系统,许可,致谢")
        self.assertGreaterEqual(out["nrows"], 8)
        self.assertIn("Tern TV 2026.12.22 (uiux20) · 完整版", out["first"])
        self.assertEqual(out["t2"], "system")
        self.assertGreaterEqual(out["nsys"], 6)
        for lab in ("显示", "程序", "数据", "运行"):
            self.assertIn(lab, out["syslabels"])
        self.assertEqual(out["t3"], "license")
        self.assertEqual(out["viewer"], "许可证全文")
        self.assertGreater(out["vlines"], 0)
        self.assertTrue(out["viewer_closed"])
        self.assertEqual(out["t4"], "credits")
        self.assertGreater(out["ncredits"], 70)
        self.assertEqual(out["back"], "license")
        self.assertEqual(out["t1"], "overview")
        self.assertEqual(out["check"]["checks"], 0)  # p is replay on overview, not check
        self.assertEqual(out["check"]["replays"], 1)
        self.assertEqual(out["sysreplay"], 1)  # replay counter unchanged on system (same 1)
        self.assertTrue(out["closed"])

    def test_manual_check_A_and_watch_and_lean_license(self):
        ctx = self._ctx()
        out = lua_to_py(self.lua.execute("""
          local ctx = ...
          local A = require('about')
          A.open(ctx); local a = A.ensure(ctx)
          A.key(ctx, 'c'); local _, checks = ctx.counters()
          ctx.state.watchSeconds = 3000
          local w1 = A.watch_text(ctx)
          ctx.Quit = { watch_seconds = function() return 3660 end }
          local w2 = A.watch_text(ctx)
          ctx.Quit = nil; ctx.state.watchSeconds = 0
          local nrows = #A.license_rows(ctx, { version='2026.12.22', build='uiux20', edition='精简版' })
          local text = A.license_text(ctx, 'LICENSE')
          return { checks = checks, w1 = w1, w2 = w2, leanrows = nrows,
                   has_license = text ~= nil and text:find('GPL LICENSE LINE ONE', 1, true) ~= nil }
        """, ctx))
        self.assertEqual(out["checks"], 1)
        self.assertEqual(out["w1"], "今天 50 分 · 本周 50 分")
        self.assertEqual(out["w2"], "今天 1 小时 1 分 · 本周 1 小时 1 分")
        self.assertEqual(out["leanrows"], 8)  # no SOURCE.txt notice line
        self.assertTrue(out["has_license"])

    def test_diagnostics_export_redacts_queries_and_keeps_last_200(self):
        ctx = self._ctx()
        out = lua_to_py(self.lua.execute("""
          local ctx = ...
          local A = require('about')
          A.open(ctx); local a = A.ensure(ctx)
          A.key(ctx, 'r') -- system
          local n = #A.rows(ctx)
          A.key(ctx, 'f') -- Y
          return { msg = a.msg or '', n = n }
        """, ctx))
        self.assertIn("已导出诊断信息", out["msg"])
        files = list(self.diag.glob("tern-diagnostics-*.txt"))
        self.assertEqual(len(files), 1)
        text = files[0].read_text(encoding="utf-8")
        self.assertIn("Tern TV 诊断信息", text)
        self.assertIn("显示: 1024×768", text)
        self.assertIn("[设置]", text)
        self.assertIn("volume=20", text)
        for token in ("SETTINGS_TOKEN", "LOGTOKEN", "LAUNCHTOKEN", "LICTOKEN"):
            self.assertNotIn(token, text)
        # AUDIT-6 T3: diagnostics reduce URLs to scheme+host+port+extension.
        self.assertIn("https://example.test/…/*.m3u8", text)
        self.assertIn("https://example.test/…", text)
        self.assertNotIn("example.test/live.m3u8", text)
        self.assertNotIn("[redacted]", text)
        self.assertIn("log line 250", text)
        self.assertNotIn("log line 001", text)
        self.assertIn("launcher line", text)
        self.assertIn("[最后 200 行 · tern.log", text)
        self.assertIn("[最后 200 行 · launcher.log", text)


# ============================================================ UI harness =====
class TestAboutTabsUI(AuditTestCase):
    def test_modern_four_tabs_and_content(self):
        h = _open_about(self, "modern")
        self.addCleanup(h.cleanup)
        text = plain(h.screen)
        self.assertIn("关于 Tern TV", text)
        for lab in ("概览", "系统", "许可", "致谢"):
            self.assertIn(lab, text)
        self.assertIn("1 / 4", text)
        self.assertIn("Tern TV " + str(h.eval("require('util').display_version(require('config'))")) + " · 完整版", text)
        self.assertIn("版本日期 2026-12-21 · 当天第 2 版 · 开发版 · 尚未发布", text)
        self.assertIn("检查新版本：A", text)
        self.assertIn("本次启动", text)
        h.press("R1")
        text = plain(h.screen)
        self.assertIn("2 / 4", text)
        self.assertIn("系统", text)
        for lab in ("显示", "程序", "数据", "运行", "导出诊断信息"):
            self.assertIn(lab, text)
        h.press("R1")
        text = plain(h.screen)
        self.assertIn("3 / 4", text)
        self.assertIn("Copyright (C) 2026 liu-yihong", text)
        self.assertIn("GNU 通用公共许可证", text)
        self.assertIn("扫码打开仓库", text)
        self.assertIn("SOURCE.txt", text)
        self.assertIn("&HFFFFFF&", h.screen, "QR needs white modules")
        self.assertIn("&H000000&", h.screen, "QR needs black modules")
        h.press("R1")
        text = plain(h.screen)
        self.assertIn("4 / 4", text)
        self.assertIn("组件与字体", text)
        self.assertIn("gptokeyb", text)
        self.assertIn("Liberation Sans Regular", text)
        self.assertIn("硬件解码组件（完整版）", text)
        for _ in range(12):
            h.press("DOWN")
        self.assertIn("mpv (modified)", plain(h.screen))
        # Reading to the end: the scroll clamps at the last page and further
        # DOWN keys are no-ops (no redraw, no per-key bootinfo rescan).
        nrows = int(h.eval("require('testapi').get() and #require('about').credit_rows(require('testapi').get())"))
        h.press("DOWN", 200)
        end_scroll = int(h.eval("require('testapi').get().state.about.scroll"))
        self.assertEqual(end_scroll, max(1, nrows - 12 + 1))
        h.press("DOWN")
        self.assertEqual(int(h.eval("require('testapi').get().state.about.scroll")), end_scroll)
        self.assertTrue(h.eval("(function() local c=require('testapi').get(); local A=require('about'); return A.info(c) == A.info(c) end)()"))
        h.press("L1")
        self.assertIn("3 / 4", plain(h.screen))
        h.press("B")
        self.assertIsNone(h.eval("require('testapi').get().state.about"))

    def test_retro_four_tabs_and_lean_credits(self):
        for theme in ("amber", "mono"):
            with self.subTest(theme=theme):
                h = _open_about(self, theme, env={"TERN_HWDEC_BUNDLE": "0"})
                reset_bitmap_texts(h); h.press("R1")
                text = "\n".join(bitmap_texts(h))
                self.assertIn("系统", text)
                self.assertIn("程序", text)
                self.assertIn("精简版", text)
                reset_bitmap_texts(h); h.press("R1")
                text = "\n".join(bitmap_texts(h))
                self.assertIn("许可", text)
                self.assertIn("GNU 通用公共", text)
                self.assertIn("许可证第 3 版", text)
                self.assertIn("扫码打开仓库", text)
                self.assertNotIn("源码与书面提供", text)
                reset_bitmap_texts(h); h.press("R1")
                text = "\n".join(bitmap_texts(h))
                self.assertIn("致谢", text)
                self.assertIn("gptokeyb", text)
                self.assertIn("Liberation Sans Regular", text)
                h.press("DOWN")
                text = "\n".join(bitmap_texts(h))
                self.assertNotIn("mpv (modified)", text)
                self.assertIn("精简版不含硬件解码包", text)
                h.cleanup()

    def test_license_viewer_source_viewer_and_lean_y(self):
        h = _open_about(self, "modern")
        self.addCleanup(h.cleanup)
        h.write_home("LICENSE", "                    GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\nGPL-3.0-or-later LICENSE TEXT\nline two\n")
        h.write_home("SOURCE.txt", "SOURCE.txt offers the corresponding source\n")
        h.press("R1"); h.press("R1")
        h.press("X")
        text = plain(h.screen)
        self.assertIn("许可证全文", text)
        self.assertIn("GNU GENERAL PUBLIC LICENSE", text, "licence lines wrap at words, not mid-word")
        self.assertIn("GPL-3.0-or-later LICENSE TEXT", text)
        h.press("B")
        self.assertIn("扫码打开仓库", plain(h.screen))
        h.press("Y")
        text = plain(h.screen)
        self.assertIn("源代码提供说明", text)
        self.assertIn("SOURCE.txt offers the corresponding source", text)
        h.press("B")
        self.assertIsNone(h.eval("require('testapi').get().state.about.viewer"))
        self.assertIn("3 / 4", plain(h.screen))
        h.press("B")
        self.assertIsNone(h.eval("require('testapi').get().state.about"))

        lean = _open_about(self, "modern", env={"TERN_HWDEC_BUNDLE": "0"})
        self.addCleanup(lean.cleanup)
        lean.write_home("LICENSE", "LEAN LICENSE\n")
        lean.press("R1"); lean.press("R1")
        lean.press("Y")
        self.assertIn("精简版不含 SOURCE.txt", plain(lean.screen))
        self.assertNotIn("源码与书面提供", plain(lean.screen))
        lean.press("X")
        self.assertIn("许可证全文", plain(lean.screen))

    def test_diagnostics_export_y_redacts(self):
        diag = TMP / ("diag-" + uuid.uuid4().hex[:8])
        diag.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, diag, True)
        h = _open_about(self, "modern", env={"TERN_DIAG_DIR": str(diag)})
        self.addCleanup(h.cleanup)
        h.write_home("settings.txt", "source=https://example.test/live.m3u8?token=SETTINGS_TOKEN\nvolume=20\n")
        lines = "\n".join("2026-12-19 01:00:00 app line %03d https://example.test/a?token=LOGTOKEN%03d" % (i, i) for i in range(1, 251))
        h.write_home("tern.log", lines + "\n")
        h.write_home("launcher.log", "2026-12-19 01:00:00 launcher https://example.test/b?token=LAUNCHTOKEN\n")
        h.press("R1")
        h.press("Y")
        self.assertIn("已导出诊断信息：tern-diagnostics-", plain(h.screen), "About message uses the short filename")
        toast = str(h.eval("require('testapi').get().state.toast"))
        self.assertTrue(toast.startswith("诊断已导出：tern-diagnostics-"), "toast uses the short filename")
        files = list(diag.glob("tern-diagnostics-*.txt"))
        self.assertEqual(len(files), 1)
        text = files[0].read_text(encoding="utf-8")
        self.assertIn("Tern TV 诊断信息", text)
        self.assertIn("https://example.test/…/*.m3u8", text)
        self.assertIn("https://example.test/…", text)
        self.assertNotIn("example.test/live.m3u8", text)
        self.assertNotIn("[redacted]", text)
        for tok in ("SETTINGS_TOKEN", "LOGTOKEN", "LAUNCHTOKEN"):
            self.assertNotIn(tok, text)
        self.assertIn("app line 250", text)
        self.assertNotIn("app line 001", text)
        # Diagnostics .txt files share TV_DIR with playlists but are not sources.
        tvdir = Path(str(h.eval("require('config').TV_DIR")))
        tvdir.mkdir(parents=True, exist_ok=True)
        (tvdir / "tern-diagnostics-20261219-000000.txt").write_text("x", encoding="utf-8")
        srcs = [str(s) for s in lua_to_py(h.eval("require('testapi').get().list_sources()"))]
        self.assertFalse(any("tern-diagnostics" in s for s in srcs), "diagnostics export must not become a programme source")

    def test_overview_replay_hook_and_system_does_not_replay(self):
        h = _open_about(self, "modern")
        self.addCleanup(h.cleanup)
        h.press("X")
        self.assertTrue(h.eval("require('testapi').get().state.bootanim and require('testapi').get().state.bootanim.active"))
        self.assertTrue(h.eval("require('testapi').get().state.bootanim.replay"))
        h2 = _open_about(self, "modern")
        self.addCleanup(h2.cleanup)
        h2.press("R1")
        h2.press("X")
        self.assertFalse(h2.eval("require('testapi').get().state.bootanim and require('testapi').get().state.bootanim.active"))
        self.assertIn("2 / 4", plain(h2.screen))


if __name__ == "__main__":
    unittest.main(verbosity=2)
