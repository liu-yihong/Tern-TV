# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-6 hygiene: watch-time midnight split + boot sound/cache + statvfs.

Covers AUDIT-6 hygiene items plus §5.3 watch stats:
  * src/quit.lua watch-time midnight split and 7-day watch history (injected clocks);
  * bootsound capture=false for detached players and old-GEN wav pruning;
  * bootinfo statvfs FFI hook / df fallback precedence.
"""
from __future__ import annotations

import datetime
import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
SRC_DIR = PROJECT_DIR / "src"
REPO_ROOT = PROJECT_DIR.parent
LUPA_DIR = REPO_ROOT / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lupa.luajit21 import LuaRuntime  # noqa: E402

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_uiux21_boot import boot_settings  # noqa: E402

TMP = HERE / ".tmp"


def _q(s):
    return '"' + str(s).replace('\\', '/').replace('"', '\\"') + '"'


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path = " + _q(str(SRC_DIR) + "/?.lua;") + " .. package.path")
    return lua


# ======================================================== watch midnight split =
WATCH_PRELUDE = r'''
local Q = require('quit')
local now, day, secs = 0, '2026-12-19', 23*3600 + 58*60 + 20   -- 23:58:20
local saved, state = {}, {}
local env = {
  state = state, settings = {}, Config = { HOME = HOME_PATH },
  Util = { uptime_ms = function() return now end,
           write_atomic = function(path, content) saved[#saved+1] = content; return true end },
  log = function() end,
  today = function() return day end,
  seconds_today = function() return secs end,
}
local q = Q.new(env)
local function at(t, d, s)
  now = t; if d then day = d end; if s then secs = s end
end
'''


def watch_run(tmp, body, initial=None, today=None):
    """Run a quit.lua watch snippet against a fresh temp HOME."""
    if initial is not None:
        (Path(tmp) / "watch_time.txt").write_text(initial, encoding="utf-8")
    prelude = WATCH_PRELUDE.replace("HOME_PATH", json.dumps(Path(tmp).as_posix()))
    if today:
        prelude = prelude.replace("'2026-12-19'", "'" + today + "'")
    lua = runtime()
    return lua_to_py(lua.execute(prelude + "\n" + body))


class TestWatchMidnightSplit(unittest.TestCase):
    def setUp(self):
        self.tmp = TMP / ("hygiene-watch-" + uuid.uuid4().hex[:8])
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _run(self, body):
        lua = runtime()
        prelude = WATCH_PRELUDE.replace("HOME_PATH", json.dumps(self.tmp.as_posix()))
        return lua_to_py(lua.execute(prelude + "\n" + body))

    def test_midnight_split_attributes_post_midnight_time_to_new_day(self):
        out = self._run(r'''
q.watch_start()                       -- 23:58:20 -> boundary in 100 s
at(200000, '2026-12-20', 100)         -- 00:01:40: 100 s after the boundary
local mid = q.watch_seconds()         -- must not be 0 (old roll_day) or 200
local st = state.watchSeconds
q.watch_stop()
return { mid = mid, st = st, saved = saved[#saved], n = #saved, after = q.watch_seconds() }
''')
        self.assertEqual(out["mid"], 100, "post-midnight 100 s must belong to the new day")
        self.assertEqual(out["st"], 100)
        self.assertEqual(out["after"], 100)
        self.assertIn("date=2026-12-20", out["saved"])
        self.assertIn("seconds=100", out["saved"])
        self.assertNotIn("seconds=200", out["saved"], "pre-midnight time must not be charged to the new day")

    def test_watch_stop_directly_after_midnight_retains_the_post_midnight_part(self):
        # The original bug: no watch_seconds() call before stop -> roll_day wiped it.
        out = self._run(r'''
at(0, '2026-12-19', 23*3600 + 59*60 + 50)  -- 23:59:50, boundary in 10 s
q.watch_start()
at(100000, '2026-12-20', 90)         -- 100 s later, 90 s of it on the new day
q.watch_stop()
return { saved = saved[#saved], st = state.watchSeconds }
''')
        self.assertEqual(out["st"], 90)
        self.assertIn("date=2026-12-20", out["saved"])
        self.assertIn("seconds=90", out["saved"])

    def test_watch_add_after_midnight_keeps_the_split_and_adds_to_new_day(self):
        out = self._run(r'''
at(0, '2026-12-19', 23*3600 + 59*60 + 50)  -- 23:59:50, boundary in 10 s
q.watch_start()
at(70000, '2026-12-20', 60)          -- 60 s on the new day after the boundary
q.watch_add(5)                        -- should be 60 + 5, not 10 + 60 + 5
local mid = q.watch_seconds()
q.watch_stop()
return { mid = mid, saved = saved[#saved] }
''')
        self.assertEqual(out["mid"], 65)
        self.assertIn("seconds=65", out["saved"])

    def test_watch_seconds_keeps_accruing_after_the_split(self):
        out = self._run(r'''
at(0, '2026-12-19', 23*3600 + 59*60 + 50)  -- 23:59:50, boundary in 10 s
q.watch_start()
at(30000, '2026-12-20', 20)          -- 20 s into the new day
local a = q.watch_seconds()
at(80000, nil, 70)                    -- 50 s more, same new day
local b = q.watch_seconds()
q.watch_stop()
return { a = a, b = b, saved = saved[#saved] }
''')
        self.assertEqual(out["a"], 20)
        self.assertEqual(out["b"], 70)
        self.assertIn("seconds=70", out["saved"])

    def test_day_change_while_idle_still_resets_to_zero(self):
        out = self._run(r'''
q.watch_add(120)
local first = saved[#saved]
at(0, '2026-12-20', 0)
local a = q.watch_seconds()
q.watch_add(30)
return { first = first, a = a, second = saved[#saved] }
''')
        self.assertIn("date=2026-12-19", out["first"])
        self.assertIn("seconds=120", out["first"])
        self.assertEqual(out["a"], 0, "an idle watch counter resets on the new day")
        self.assertIn("date=2026-12-20", out["second"])
        self.assertIn("seconds=30", out["second"])

    def test_multi_midnight_session_counts_only_todays_remainder(self):
        out = self._run(r'''
at(0, '2026-12-19', 22*3600)          -- 22:00:00 -> boundary in 7200 s
q.watch_start()
at(93700000, '2026-12-21', 100)      -- 7200 s + 86400 s + 100 s later
local a = q.watch_seconds()
q.watch_stop()
return { a = a, saved = saved[#saved] }
''')
        self.assertEqual(out["a"], 100, "only today's 100 s remainder is kept")
        self.assertIn("date=2026-12-21", out["saved"])
        self.assertIn("seconds=100", out["saved"])

    def test_day_flip_without_a_reached_boundary_keeps_the_running_session(self):
        # TERN_TODAY-style date change while the monotonic clock has not reached
        # the computed midnight boundary: do not drop the session (fallback path).
        out = self._run(r'''
at(0, '2026-12-19', 0)                -- boundary 86400 s away
q.watch_start()
at(30000, '2026-12-20', 0)           -- date flipped, clock only 30 s in
local a = q.watch_seconds()
q.watch_stop()
return { a = a, saved = saved[#saved], st = state.watchSeconds }
''')
        self.assertEqual(out["a"], 30)
        self.assertIn("date=2026-12-20", out["saved"])
        self.assertIn("seconds=30", out["saved"])


# ================================================== boot sound capture / cache =
class TestBootSoundHygiene(AuditTestCase):
    def _sound_requests(self, h):
        out = []
        for c in h.async_calls:
            req = c.get("args") or {}
            argv = req.get("args") or []
            if argv and str(argv[0]).endswith("mpv"):
                out.append(req)
        return out

    def test_boot_sound_subprocess_uses_capture_false(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings("amber", boot_sound="boot"),
                      env={"TERN_SPLASH_MS": None, "TERN_MPV_BIN": "/usr/bin/mpv"})
        reqs = self._sound_requests(h)
        self.assertEqual(len(reqs), 1, "boot sound should launch the throwaway player once")
        req = reqs[0]
        self.assertIs(req.get("capture_stdout"), False,
                      "AUDIT-6 hygiene: boot sound subprocess must not capture stdout")
        self.assertIs(req.get("capture_stderr"), False,
                      "AUDIT-6 hygiene: boot sound subprocess must not capture stderr")
        self.assertIs(req.get("detach"), False, "the boot sound is abortable (detach=false)")

    def test_detached_quit_sound_still_passes_capture_false(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.execute("require('testapi').get().BootSound.play('quit','modern','standard',{volume=80, detach=true})")
        reqs = self._sound_requests(h)
        self.assertEqual(len(reqs), 1, h.async_calls)
        req = reqs[0]
        self.assertIs(req.get("detach"), True, "detach option is passed through")
        self.assertIs(req.get("capture_stdout"), False)
        self.assertIs(req.get("capture_stderr"), False)


class TestBootSoundCachePrune(unittest.TestCase):
    def test_old_generation_wavs_are_pruned_current_kept(self):
        home = TMP / ("hygiene-prune-" + uuid.uuid4().hex[:8])
        (home / ".cache").mkdir(parents=True)
        current = home / ".cache" / "boot-modern-standard-g1.wav"
        current.write_bytes(b"RIFF")  # current clip exists -> ensure_clip returns early
        self.addCleanup(shutil.rmtree, home, True)
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local home = ...
package.config = '/\n;\n?\n!\n-\n'   -- exercise the Linux-only prune logic on this host
local cache_names = {'boot-modern-standard-g1.wav', 'boot-amber-fast-g0.wav',
  'quit-modern-standard-g1.wav', 'boot-amber-fast-g2.wav', 'unrelated.wav', 'notes.txt'}
local home_names = {'boot-green-fast-g0.wav', 'random.wav'}
local removed, cmds = {}, {}
io.popen = function(cmd)
  cmds[#cmds+1] = cmd
  local names = cmd:find('/.cache', 1, true) and cache_names or home_names
  local i = 0
  local h = {}
  function h:lines() return function() i = i + 1; return names[i] end end
  function h:close() end
  return h
end
os.remove = function(p) removed[#removed+1] = p; return true end
local B = require('bootsound').new({ Config = { HOME = home } })
local p = B.ensure_clip('boot', 'modern', 'standard')
return { p = p, removed = removed, cmds = cmds }
''', home.as_posix()))
        self.assertEqual(Path(out["p"]).name, "boot-modern-standard-g1.wav")
        names = sorted(Path(p).name for p in out["removed"])
        self.assertEqual(names, ["boot-amber-fast-g0.wav", "boot-amber-fast-g2.wav",
                                 "boot-green-fast-g0.wav"])
        self.assertTrue(any("/.cache" in c for c in out["cmds"]), out["cmds"])
        self.assertEqual(len(out["cmds"]), 2, "prune scans .cache and the legacy HOME fallback")


# ============================================================== statvfs FFI ===
class TestBootInfoStatvfsHygiene(unittest.TestCase):
    def test_statvfs_hook_precedence_skips_df_fallback(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local B = require('bootinfo')
local calls = {}
local df = 'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/mmcblk0p1 100000 50000 5000 50% /storage/roms'
local i = B.read({ Config = { APP_VERSION='v', APP_BUILD='b', HOME='/h' }, battery='x', network='x', model='m' },
  { files = {}, shell = { ["df -kP '/storage/roms'"] = df },
    statvfs = function(m) calls[#calls+1] = tostring(m); return 111, 222 end })
return { free = i.storage_free_b, total = i.storage_total_b, calls = calls }
'''))
        self.assertEqual(out["free"], 111)
        self.assertEqual(out["total"], 222)
        self.assertEqual(out["calls"], ["/storage/roms"], "opts.statvfs is called with the mount")
        self.assertNotEqual(out["free"], 5000 * 1024, "df shell fallback must not override the hook")

    def test_statvfs_hook_error_falls_back_to_df(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local B = require('bootinfo')
local mount = '/definitely-not-a-real-tern-mount'
local df = 'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/mmcblk0p1 100000 50000 5000 50% ' .. mount
local i = B.read({ Config = { APP_VERSION='v', APP_BUILD='b', HOME='/h' }, battery='x', network='x', model='m' },
  { files = {}, storage_mount = mount,
    shell = { ["df -kP '" .. mount .. "'"] = df },
    statvfs = function() error('statvfs failed') end })
return { free = i.storage_free_b, total = i.storage_total_b }
'''))
        self.assertEqual(out["free"], 5000 * 1024, "df -kP fallback still works after a failed hook")
        self.assertEqual(out["total"], 100000 * 1024)

    def test_fake_ffi_statvfs_linux_path_reads_free_and_total(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local util = require('util')  -- load util/bitmap with the real ffi first
package.loaded['ffi'] = nil
local st = { cdef = 0, newc = 0, mount = nil }
package.preload['ffi'] = function()
  return { os = 'Linux', cdef = function() st.cdef = st.cdef + 1 end,
    new = function() st.newc = st.newc + 1; return { [0] = { f_frsize = 4096, f_bavail = 1000, f_blocks = 2000 } } end,
    C = { statvfs = function(m, buf) st.mount = tostring(m); return 0 end } }
end
local B = require('bootinfo')
local i = B.read({ Config = { APP_VERSION='v', APP_BUILD='b', HOME='/h' }, battery='x', network='x', model='m' },
  { files = {}, shell = {} })
return { free = i.storage_free_b, total = i.storage_total_b, cdef = st.cdef, newc = st.newc, mount = st.mount }
'''))
        self.assertEqual(out["free"], 1000 * 4096)
        self.assertEqual(out["total"], 2000 * 4096)
        self.assertGreaterEqual(out["cdef"], 1, "FFI cdef ran on the Linux path")
        self.assertEqual(out["newc"], 1)
        self.assertEqual(out["mount"], "/storage/roms")

    def test_fake_ffi_statvfs_is_skipped_off_linux(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local util = require('util')  -- load util/bitmap with the real ffi first
package.loaded['ffi'] = nil
local st = { cdef = 0, newc = 0 }
package.preload['ffi'] = function()
  return { os = 'Windows', cdef = function() st.cdef = st.cdef + 1 end,
    new = function() st.newc = st.newc + 1; error('must not be called') end,
    C = { statvfs = function() error('must not be called') end } }
end
local B = require('bootinfo')
local i = B.read({ Config = { APP_VERSION='v', APP_BUILD='b', HOME='/h' }, battery='x', network='x', model='m' },
  { files = {}, shell = {} })
return { free = i.storage_free_b, total = i.storage_total_b, cdef = st.cdef, newc = st.newc }
'''))
        self.assertIsNone(out.get("free"))
        self.assertIsNone(out.get("total"))
        self.assertEqual(out["cdef"], 0)
        self.assertEqual(out["newc"], 0)


# ===================================================== §5.3 watch stats (7 days) ===
class TestWatchStatsHistory(unittest.TestCase):
    def setUp(self):
        self.tmp = TMP / ("hygiene-stats-" + uuid.uuid4().hex[:8])
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _run(self, body, initial=None, today=None):
        return watch_run(self.tmp, body, initial=initial, today=today)

    def test_legacy_date_seconds_file_loads_and_saves_backward_compatible(self):
        out = self._run(r'''
local a = q.watch_seconds()
local w = q.watch_week_seconds()
q.watch_add(30)
return { a = a, w = w, saved = saved[#saved], n = #saved }
''', initial='date=2026-12-19\nseconds=120\n')
        self.assertEqual(out["a"], 120)
        self.assertEqual(out["w"], 120)
        self.assertEqual(out["n"], 1)
        self.assertEqual(out["saved"].splitlines(), ["date=2026-12-19", "seconds=150"])
        self.assertNotIn("history=", out["saved"])

    def test_old_date_on_load_moves_seconds_to_history_and_starts_today_zero(self):
        out = self._run(r'''
local a = q.watch_seconds()
local w = q.watch_week_seconds()
local init_save = saved[1] or ''
q.watch_add(30)
return { a = a, w = w, init_save = init_save, final = saved[#saved], n = #saved }
''', initial='date=2026-12-18\nseconds=600\n')
        self.assertEqual(out["a"], 0, "a previous-day file starts today at zero")
        self.assertEqual(out["w"], 600, "yesterday's 600 s is in the rolling week")
        self.assertEqual(out["n"], 2)
        self.assertEqual(out["init_save"].splitlines(), [
            "date=2026-12-19", "seconds=0", "history=2026-12-18=600"])
        self.assertEqual(out["final"].splitlines(), [
            "date=2026-12-19", "seconds=30", "history=2026-12-18=600"])

    def test_rolling_window_boundary_and_prune_of_old_or_future_history(self):
        initial = ("date=2026-12-19\nseconds=10\n"
                   "history=2026-12-13=100\n"   # today-6: in window
                   "history=2026-12-12=500\n"   # today-7: out
                   "history=2026-12-20=999\n")  # future: out
        out = self._run(r'''
local w = q.watch_week_seconds()
q.watch_add(1)
return { w = w, saved = saved[#saved], n = #saved }
''', initial=initial)
        self.assertEqual(out["w"], 110, "today 10 + only the today-6 entry 100")
        self.assertEqual(out["saved"].splitlines(), [
            "date=2026-12-19", "seconds=11", "history=2026-12-13=100"])

    def test_save_prunes_history_to_six_prior_days_plus_today(self):
        today = datetime.date(2026, 12, 19)
        prior = [(today - datetime.timedelta(days=n)).strftime("%Y-%m-%d") for n in range(1, 9)]
        initial = "date=2026-12-19\nseconds=100\n" + "".join(
            "history=%s=100\n" % d for d in prior)
        out = self._run(r'''
local w0 = q.watch_week_seconds()
q.watch_add(1)
local w1 = q.watch_week_seconds()
return { w0 = w0, w1 = w1, saved = saved[#saved], n = #saved }
''', initial=initial)
        self.assertEqual(out["n"], 1)
        self.assertEqual(out["w0"], 700, "today 100 + six prior days of 100")
        self.assertEqual(out["w1"], 701)
        lines = out["saved"].splitlines()
        hist = [l for l in lines if l.startswith("history=")]
        self.assertEqual(len(hist), 6, "save keeps today + 6 prior dates (7 dates)")
        self.assertEqual(hist, ["history=%s=100" % d for d in sorted(prior[:6])])
        self.assertEqual(lines[0], "date=2026-12-19")
        self.assertEqual(lines[1], "seconds=101")
        for dropped in prior[6:]:
            self.assertNotIn(dropped, out["saved"])

    def test_midnight_split_adds_pre_midnight_seconds_to_history(self):
        out = self._run(r'''
q.watch_start()                       -- 23:58:20, boundary in 100 s, old day already 50 s
at(200000, '2026-12-20', 100)         -- 100 s pre-midnight + 100 s post-midnight
local w = q.watch_week_seconds()
local t = q.watch_seconds()
q.watch_stop()
return { w = w, t = t, saved = saved[#saved] }
''', initial='date=2026-12-19\nseconds=50\n')
        self.assertEqual(out["t"], 100, "today is the post-midnight remainder only")
        self.assertEqual(out["w"], 250, "100 today + old day 50 + pre-midnight 100")
        self.assertEqual(out["saved"].splitlines(), [
            "date=2026-12-20", "seconds=100", "history=2026-12-19=150"])

    def test_multi_midnight_session_records_full_days_in_history(self):
        out = self._run(r'''
at(0, '2026-12-19', 22*3600)          -- 22:00:00, boundary in 7200 s
q.watch_start()
at(93700000, '2026-12-21', 100)      -- 7200 s + 86400 s + 100 s
local w = q.watch_week_seconds()
q.watch_stop()
return { w = w, saved = saved[#saved] }
''')
        self.assertEqual(out["w"], 93700, "all elapsed time is inside the 7-day window")
        self.assertEqual(out["saved"].splitlines(), [
            "date=2026-12-21", "seconds=100",
            "history=2026-12-19=7200", "history=2026-12-20=86400"])

    def test_watch_week_seconds_includes_live_started_seconds_and_saves_history(self):
        initial = ("date=2026-12-19\nseconds=300\n"
                   "history=2026-12-18=600\n"
                   "history=2026-12-13=100\n")
        out = self._run(r'''
at(0, '2026-12-19', 12*3600)
local before = q.watch_week_seconds()
q.watch_start()
at(30000, nil, nil)                  -- 30 s of live playback
local mid_w = q.watch_week_seconds()
local mid_t = q.watch_seconds()
at(45000, nil, nil)                  -- 15 s more
local after = q.watch_week_seconds()
q.watch_stop()
return { before = before, mid_w = mid_w, mid_t = mid_t, after = after, saved = saved[#saved] }
''', initial=initial)
        self.assertEqual(out["before"], 1000)
        self.assertEqual(out["mid_w"], 1030, "live 30 s included in the week total")
        self.assertEqual(out["mid_t"], 330)
        self.assertEqual(out["after"], 1045)
        self.assertEqual(out["saved"].splitlines(), [
            "date=2026-12-19", "seconds=345",
            "history=2026-12-13=100", "history=2026-12-18=600"])

    def test_rolling_window_across_a_year_boundary(self):
        initial = ("date=2026-01-02\nseconds=0\n"
                   "history=2025-12-27=600\n"   # today-6: included
                   "history=2025-12-26=500\n")  # today-7: excluded
        out = self._run(r'''
local w = q.watch_week_seconds()
q.watch_add(10)
return { w = w, saved = saved[#saved] }
''', initial=initial, today='2026-01-02')
        self.assertEqual(out["w"], 600)
        self.assertEqual(out["saved"].splitlines(), [
            "date=2026-01-02", "seconds=10", "history=2025-12-27=600"])


class TestWatchStatsAboutText(unittest.TestCase):
    def test_watch_text_today_and_week_with_fallbacks(self):
        lua = runtime()
        out = lua_to_py(lua.execute(r'''
local A = require('about')
local ctx = { state = { watchSeconds = 3000 }, settings = { theme = 'modern' },
  Config = { HOME = '/nonexistent-watch-home', W = 1024, H = 768 } }
local o = {}
o.fallback = A.watch_text(ctx)
o.fallback_week = A.watch_week_seconds(ctx)
ctx.Quit = { watch_seconds = function() return 3660 end,
  watch_week_seconds = function() return 18000 end }
o.week_text = A.watch_text(ctx)
o.week = A.watch_week_seconds(ctx)
ctx.Quit = { watch_seconds = function() return 60 end,
  watch_week_seconds = function() error('week boom') end }
o.error_text = A.watch_text(ctx)
return o
'''))
        self.assertEqual(out["fallback"], "今天 50 分 · 本周 50 分",
                         "without a week API the week falls back to today")
        self.assertEqual(out["fallback_week"], 3000)
        self.assertEqual(out["week_text"], "今天 1 小时 1 分 · 本周 5 小时 0 分")
        self.assertEqual(out["week"], 18000)
        self.assertEqual(out["error_text"], "今天 1 分 · 本周 1 分",
                         "a failing week API falls back to today's time")


class TestWatchStatsAboutUI(AuditTestCase):
    def test_overview_run_row_shows_today_and_rolling_week(self):
        today = datetime.date.today()
        today_s = today.strftime("%Y-%m-%d")
        yday_s = (today - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={"TERN_TODAY": today_s},
                      home_files={"watch_time.txt":
                                  "date=%s\nseconds=300\nhistory=%s=600\n" % (today_s, yday_s)})
        self.addCleanup(h.cleanup)
        self.assertEqual(test_api(h).Quit.watch_seconds(), 300)
        self.assertEqual(test_api(h).Quit.watch_week_seconds(), 900)
        h.press("START"); h.press("DOWN", 4); h.press("A")  # About
        text = plain(h.screen)
        self.assertIn("今天 5 分 · 本周 15 分", text, "watch stats are shown in 概览")
        self.assertIn("观看", text)
        h.press("R1")  # 系统 tab keeps the 运行 row too
        text = plain(h.screen)
        self.assertIn("今天 5 分 · 本周 15 分", text)
        self.assertIn("运行", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
