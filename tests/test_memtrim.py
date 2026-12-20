# SPDX-License-Identifier: GPL-3.0-or-later
r"""Memory-efficiency P0: guarded malloc_trim(0) after playback returns to list.

Unit tests drive src/memtrim.lua with a pure-Lua fake env (timers, log, trim
impl / fake ffi).  Harness tests boot the real tv.lua, inject Ctx.trim_impl via
the testapi, and verify the finish_stop / terminal fail_list hooks, the 1 s
delay, the quick-replay skip, TERN_MEM_TRIM=0, unavailable logging, and that
zap/failover never trim.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_memtrim -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SRC_DIR = PROJECT / "src"
LUPA_DIR = PROJECT.parent / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lupa.luajit21 import LuaRuntime  # noqa: E402
from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, m3u  # noqa: E402

TV_LUA = SRC_DIR / "tv.lua"
MEMTRIM_LUA = SRC_DIR / "memtrim.lua"


def _q(s):
    return '"' + str(s).replace("\\", "/").replace('"', '\\"') + '"'


def _runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path = " + _q(str(SRC_DIR) + "/?.lua;") + " .. package.path")
    return lua


def _stats(d):
    return (int(d["scheduled"]), int(d["skipped"]), int(d["trimmed"]), int(d["unavailable"]))


class TestMemTrimUnit(unittest.TestCase):
    """Pure module tests with fake timers/env (no mpv/tv.lua)."""

    def setUp(self):
        self.lua = _runtime()

    def _run(self, body):
        return lua_to_py(self.lua.execute(body))

    def test_schedule_default_delay_success_logs_once_and_stats(self):
        out = self._run(r"""
local timers, logs, calls, pads = {}, {}, 0, {}
local env = {
  state = {},
  log = function(s) logs[#logs + 1] = s end,
  getenv = function() return nil end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
  trim_impl = function(pad) calls = calls + 1; pads[#pads + 1] = pad; return 1 end,
}
local M = require('memtrim').new(env)
local avail = M.available()
local ok = M.schedule()
local scheduled1 = M.stats.scheduled
local delay1 = timers[1] and timers[1].delay
local logs_before = #logs
timers[1].fn()
local ok2 = M.schedule(0.25)
local delay2 = timers[2] and timers[2].delay
return {
  avail = avail, ok = ok, ok2 = ok2, delay1 = delay1, delay2 = delay2,
  scheduled1 = scheduled1, calls = calls, pads = pads, logs = logs,
  logs_before = logs_before, stats = M.stats, get = M.get_stats(), ntimers = #timers,
  sched_after = M.stats.scheduled,
}
""")
        self.assertTrue(out["avail"])
        self.assertTrue(out["ok"])
        self.assertTrue(out["ok2"])
        self.assertEqual(out["delay1"], 1.0, "default schedule delay must be 1.0 s")
        self.assertEqual(out["delay2"], 0.25, "explicit delay must be passed through")
        self.assertEqual(out["scheduled1"], 1)
        self.assertEqual(out["logs_before"], 0)
        self.assertEqual(out["calls"], 1)
        self.assertEqual(out["pads"], [0], "malloc_trim(0) must be called with pad=0")
        self.assertEqual(out["logs"], ["heap trim: ok freed=1"], "exactly one concise log line per trim")
        self.assertEqual(_stats(out["stats"]), (2, 0, 1, 0))
        self.assertEqual(_stats(out["get"]), (2, 0, 1, 0))
        self.assertEqual(out["ntimers"], 2)

    def test_global_mp_add_timeout_fallback(self):
        out = self._run(r"""
local timers, logs = {}, {}
mp = { add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end }
local env = {
  state = {}, log = function(s) logs[#logs + 1] = s end,
  trim_impl = function() return 0 end,
}
local M = require('memtrim').new(env)
local ok = M.schedule(0.4)
timers[1].fn()
return { ok = ok, delay = timers[1] and timers[1].delay, logs = logs, stats = M.stats }
""")
        self.assertTrue(out["ok"])
        self.assertEqual(out["delay"], 0.4)
        self.assertEqual(out["logs"], ["heap trim: ok freed=0"], "int 0 is a successful malloc_trim result")
        self.assertEqual(_stats(out["stats"]), (1, 0, 1, 0))

    def test_guard_tern_mem_trim_zero_disables(self):
        out = self._run(r"""
local timers, logs, calls = {}, {}, 0
local flag = '0'
local env = {
  state = {},
  log = function(s) logs[#logs + 1] = s end,
  getenv = function(k) if k == 'TERN_MEM_TRIM' then return flag end end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
  trim_impl = function() calls = calls + 1; return 1 end,
}
local M = require('memtrim').new(env)
local enabled0 = M.enabled()
local avail0 = M.available()
local ok = M.schedule()
local n0 = #timers
local l0 = #logs
local s0 = { scheduled = M.stats.scheduled, skipped = M.stats.skipped,
             trimmed = M.stats.trimmed, unavailable = M.stats.unavailable }
flag = nil
local ok2 = M.schedule()
timers[1].fn()
return { enabled0 = enabled0, avail0 = avail0, ok = ok, n0 = n0, l0 = l0, s0 = s0,
         ok2 = ok2, calls = calls, logs = logs, stats = M.stats }
""")
        self.assertFalse(out["enabled0"])
        self.assertTrue(out["avail0"], "available() is capability; TERN_MEM_TRIM=0 only disables scheduling")
        self.assertFalse(out["ok"])
        self.assertEqual(out["n0"], 0, "disabled guard must not register a timer")
        self.assertEqual(out["l0"], 0)
        self.assertEqual(_stats(out["s0"]), (0, 0, 0, 0))
        self.assertTrue(out["ok2"])
        self.assertEqual(out["calls"], 1)
        self.assertEqual(out["logs"], ["heap trim: ok freed=1"])
        self.assertEqual(_stats(out["stats"]), (1, 0, 1, 0))

    def test_busy_live_state_skips_and_next_stop_trims(self):
        out = self._run(r"""
local function scenario(key)
  local timers, logs, calls = {}, {}, 0
  local state = { playing = false, connecting = nil, stopping = false }
  if key == 'connecting' then state.connecting = {} else state[key] = true end
  local env = {
    state = state, log = function(s) logs[#logs + 1] = s end,
    getenv = function() return nil end,
    add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
    trim_impl = function() calls = calls + 1; return 1 end,
  }
  local M = require('memtrim').new(env)
  M.schedule(); timers[1].fn()
  local before = { skipped = M.stats.skipped, trimmed = M.stats.trimmed, calls = calls,
                   logs = #logs, scheduled = M.stats.scheduled }
  state.playing, state.connecting, state.stopping = false, nil, false
  M.schedule(); timers[2].fn()
  local after = { skipped = M.stats.skipped, trimmed = M.stats.trimmed, calls = calls,
                  logs = #logs, scheduled = M.stats.scheduled }
  return { before = before, after = after }
end
return { playing = scenario('playing'), connecting = scenario('connecting'), stopping = scenario('stopping') }
""")
        for key in ("playing", "connecting", "stopping"):
            with self.subTest(state=key):
                b, a = out[key]["before"], out[key]["after"]
                self.assertEqual((b["scheduled"], b["skipped"], b["trimmed"], b["calls"], b["logs"]), (1, 1, 0, 0, 0),
                                 "%s must skip the pending trim and log nothing" % key)
                self.assertEqual((a["scheduled"], a["skipped"], a["trimmed"], a["calls"], a["logs"]), (2, 1, 1, 1, 1),
                                 "%s: a later stop after state clears must trim once" % key)

    def test_unavailable_schedule_returns_false_no_timer_then_late_impl(self):
        out = self._run(r"""
local timers, logs, calls = {}, {}, 0
local env = {
  state = {}, log = function(s) logs[#logs + 1] = s end,
  getenv = function() return nil end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
  trim_impl = false,
}
local M = require('memtrim').new(env)
local avail = M.available()
local ok = M.schedule()
local n0, u0, l0 = #timers, M.stats.unavailable, #logs
env.trim_impl = function(known) calls = calls + 1; return 2 end
local avail2 = M.available()
local ok2 = M.schedule()
timers[1].fn()
return { avail = avail, ok = ok, n0 = n0, u0 = u0, l0 = l0, avail2 = avail2, ok2 = ok2,
         calls = calls, logs = logs, stats = M.stats }
""")
        self.assertFalse(out["avail"])
        self.assertFalse(out["ok"], "unavailable must return false, not raise")
        self.assertEqual(out["n0"], 0, "unavailable must not register a timer")
        self.assertEqual(out["u0"], 1, "the failed schedule counts as unavailable")
        self.assertEqual(out["l0"], 1, "one concise unavailable line")
        self.assertTrue(out["avail2"], "impl is resolved at call time")
        self.assertTrue(out["ok2"])
        self.assertEqual(out["calls"], 1)
        self.assertEqual(out["logs"], ["heap trim: unavailable", "heap trim: ok freed=2"])
        self.assertEqual(_stats(out["stats"]), (1, 0, 1, 1))

    def test_ffi_lazy_cdef_symbol_and_os_checks(self):
        out = self._run(r"""
local timers, logs, calls, pads, cdefs = {}, {}, 0, {}, {}
local env = {
  state = {}, log = function(s) logs[#logs + 1] = s end,
  getenv = function() return nil end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
}
local oldffi = package.loaded.ffi
-- Linux fake: cdef errors are tolerated; missing symbol => unavailable.
package.loaded.ffi = { os = 'Linux', cdef = function(decl) cdefs[#cdefs + 1] = decl; error('cdef boom') end, C = {} }
local M = require('memtrim').new(env)
local avail1 = M.available()
local ok1 = M.schedule()
local n1 = #timers
-- Same instance: fake ffi with the symbol now resolves at call time and works.
package.loaded.ffi = { os = 'Linux', cdef = function(decl) cdefs[#cdefs + 1] = decl end,
  C = { malloc_trim = function(pad) calls = calls + 1; pads[#pads + 1] = pad; return 1 end } }
local avail2 = M.available()
local ok2 = M.schedule()
timers[1].fn()
local s2 = M.get_stats()
-- Non-Linux ffi is not used even if a symbol exists.
package.loaded.ffi = { os = 'Windows', cdef = function() end, C = { malloc_trim = function() return 1 end } }
local M3 = require('memtrim').new(env)
local avail3 = M3.available()
-- Non-table require('ffi') is also unavailable.
package.loaded.ffi = true
local M4 = require('memtrim').new(env)
local avail4 = M4.available()
package.loaded.ffi = oldffi
return { avail1 = avail1, ok1 = ok1, n1 = n1, avail2 = avail2, ok2 = ok2,
         calls = calls, pads = pads, logs = logs, cdefs = cdefs, s2 = s2,
         avail3 = avail3, avail4 = avail4 }
""")
        self.assertFalse(out["avail1"])
        self.assertFalse(out["ok1"])
        self.assertEqual(out["n1"], 0)
        self.assertTrue(out["avail2"], "fake Linux ffi with malloc_trim symbol must be usable")
        self.assertTrue(out["ok2"])
        self.assertEqual(out["calls"], 1)
        self.assertEqual(out["pads"], [0])
        self.assertEqual(out["logs"], ["heap trim: unavailable", "heap trim: ok freed=1"])
        self.assertTrue(any("int malloc_trim(size_t pad);" in s for s in out["cdefs"]), out["cdefs"])
        self.assertEqual(_stats(out["s2"]), (1, 0, 1, 1))
        self.assertFalse(out["avail3"], "non-Linux ffi must not be used")
        self.assertFalse(out["avail4"], "non-table require('ffi') must be unavailable")

    def test_pcall_failure_false_return_and_nil_result(self):
        out = self._run(r"""
local timers, logs = {}, {}
local env = {
  state = {}, log = function(s) logs[#logs + 1] = s end,
  getenv = function() return nil end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
  trim_impl = function() error('trim boom') end,
}
local M = require('memtrim').new(env)
local ok1 = M.schedule(); timers[1].fn()
local a = { unavailable = M.stats.unavailable, trimmed = M.stats.trimmed, logs = #logs }
env.trim_impl = function() return false end
local ok2 = M.schedule(); timers[2].fn()
local b = { unavailable = M.stats.unavailable, trimmed = M.stats.trimmed, logs = #logs }
env.trim_impl = function() return nil end
local ok3 = M.schedule(); timers[3].fn()
local c = { unavailable = M.stats.unavailable, trimmed = M.stats.trimmed, logs = #logs }
return { ok1 = ok1, ok2 = ok2, ok3 = ok3, a = a, b = b, c = c, logs = logs, stats = M.stats }
""")
        self.assertTrue(out["ok1"] and out["ok2"] and out["ok3"])
        self.assertEqual(out["a"], {"unavailable": 1, "trimmed": 0, "logs": 1})
        self.assertEqual(out["b"], {"unavailable": 2, "trimmed": 0, "logs": 2})
        self.assertEqual(out["c"], {"unavailable": 2, "trimmed": 1, "logs": 3}, "nil return is a successful call")
        self.assertEqual(out["logs"], ["heap trim: unavailable", "heap trim: unavailable", "heap trim: ok freed=nil"])
        self.assertEqual(_stats(out["stats"]), (3, 0, 1, 2))

    def test_resolve_at_call_time_and_reset_stats(self):
        out = self._run(r"""
local timers, logs = {}, {}
local old_calls, new_calls = 0, 0
local env = {
  state = {}, log = function(s) logs[#logs + 1] = s end,
  getenv = function() return nil end,
  add_timeout = function(delay, fn) timers[#timers + 1] = { delay = delay, fn = fn } end,
  trim_impl = function() old_calls = old_calls + 1; return 5 end,
}
local M = require('memtrim').new(env)
local ok = M.schedule()
env.trim_impl = function() new_calls = new_calls + 1; return 7 end
timers[1].fn()
local before = M.get_stats()
M.reset_stats()
local after = M.get_stats()
local fields = { M.stats.scheduled, M.stats.skipped, M.stats.trimmed, M.stats.unavailable }
return { ok = ok, old_calls = old_calls, new_calls = new_calls, logs = logs,
         before = before, after = after, fields = fields }
""")
        self.assertTrue(out["ok"])
        self.assertEqual(out["old_calls"], 0, "trim impl is resolved when the timer fires, not when scheduled")
        self.assertEqual(out["new_calls"], 1)
        self.assertEqual(out["logs"], ["heap trim: ok freed=7"])
        self.assertEqual(_stats(out["before"]), (1, 0, 1, 0))
        self.assertEqual(_stats(out["after"]), (0, 0, 0, 0))
        self.assertEqual(out["fields"], [0, 0, 0, 0])

    def test_missing_scheduler_returns_false_without_error(self):
        out = self._run(r"""
local logs = {}
local M = require('memtrim').new({ state = {}, log = function(s) logs[#logs + 1] = s end })
local ok = M.schedule()
return { ok = ok, logs = logs, stats = M.stats }
""")
        self.assertFalse(out["ok"])
        self.assertFalse(out["logs"])
        self.assertEqual(_stats(out["stats"]), (0, 0, 0, 0))


# ============================================================ harness tests ====
class TestMemTrimHarness(AuditTestCase):
    def _boot(self, playlist=DEFAULT_PLAYLIST):
        return self.boot(playlist, settings=dict(FAST), env={"TERN_SELFUPDATE_AUTOCHECK": "0"})

    def _inject(self, h, impl="function(pad) _TRIM_CALLS = _TRIM_CALLS + 1; _TRIM_PADS[#_TRIM_PADS + 1] = pad; return 1 end"):
        h.execute(r"""
local api = require('testapi').get()
_TRIM_CALLS = 0
_TRIM_PADS = {}
api.Ctx.trim_impl = %s
api.MemTrim.reset_stats()
""" % impl)
        h.execute("_TRIM_CALLS = _TRIM_CALLS or 0")

    def _stats(self, h):
        return _stats(lua_to_py(h.eval("require('testapi').get().MemTrim.stats")))

    def _calls(self, h):
        return int(h.eval("_TRIM_CALLS or 0"))

    def _pads(self, h):
        return list(lua_to_py(h.eval("_TRIM_PADS or {}")) or [])

    @staticmethod
    def _trim_logs(h):
        return [l.split("heap trim:", 1)[1].strip() for l in h.logs.splitlines() if "heap trim:" in l]

    def _play(self, h):
        h.press("A")
        h.finish_load()
        h.advance(0.2)
        self.assertTrue(bool(test_api(h).state.playing), "fixture: playback should be active")

    def test_boot_exposes_memtrim_ctx_fail_list_and_testapi(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self.assertEqual(h.eval("type(require('testapi').get().MemTrim)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().MemTrim.schedule)"), "function")
        self.assertEqual(h.eval("type(require('testapi').get().MemTrim.available)"), "function")
        self.assertEqual(h.eval("type(require('testapi').get().Ctx)"), "table")
        self.assertEqual(h.eval("type(require('testapi').get().fail_list)"), "function")
        self.assertEqual(h.eval("type(require('testapi').get().MemTrim.stats)"), "table")
        self.assertEqual(self._stats(h), (0, 0, 0, 0))

    def test_stop_schedules_one_second_trim_and_logs_stats(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        self.assertEqual(self._stats(h), (0, 0, 0, 0), "playing alone must not schedule a trim")
        h.press("B")
        self.assertFalse(bool(test_api(h).state.playing), "B returns to the list")
        self.assertEqual(self._stats(h), (1, 0, 0, 0), "finish_stop schedules one trim")
        h.advance(0.9)
        self.assertEqual(self._calls(h), 0, "no trim before the 1 s delay")
        self.assertEqual(self._stats(h), (1, 0, 0, 0))
        h.advance(0.2)
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._pads(h), [0])
        self.assertEqual(self._stats(h), (1, 0, 1, 0))
        self.assertEqual(self._trim_logs(h), ["ok freed=1"], "exactly one concise trim log line")
        h.advance(2.0)
        self.assertEqual(self._calls(h), 1, "one-shot timer must not fire again")
        self.assertEqual(self._stats(h), (1, 0, 1, 0))

    def test_quick_replay_skips_pending_trim_next_stop_trims(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.press("B")  # stop #1 at t0 -> timer due t0 + 1.0
        self.assertEqual(self._stats(h), (1, 0, 0, 0))
        h.advance(0.2)
        h.press("A"); h.finish_load()  # replay inside the 1 s window
        self.assertTrue(bool(test_api(h).state.playing))
        h.advance(0.1)  # t0 + 0.3
        self.assertEqual(self._calls(h), 0)
        h.advance(0.8)  # t0 + 1.1: pending trim fires while playing -> skipped
        self.assertEqual(self._calls(h), 0, "replay before 1 s must skip the pending trim")
        self.assertEqual(self._stats(h), (1, 1, 0, 0))
        h.press("B")  # stop #2 -> schedules a fresh timer at t0 + 1.1 + 1.0
        self.assertEqual(self._stats(h), (2, 1, 0, 0))
        h.advance(0.9)
        self.assertEqual(self._calls(h), 0, "next stop also waits the full 1 s")
        h.advance(0.2)
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._stats(h), (2, 1, 1, 0))
        self.assertEqual(self._trim_logs(h), ["ok freed=1"])

    def test_rapid_stop_replay_stop_supersedes_stale_timer(self):
        # stop #1 at t0, replay at t0+0.2, stop #2 at t0+0.4: the t0+1.0 timer
        # must be superseded (not trim early), and only the t0+1.4 timer trims.
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.press("B")
        h.advance(0.2)
        h.press("A"); h.finish_load()
        h.advance(0.2)
        h.press("B")
        self.assertEqual(self._stats(h), (2, 0, 0, 0))
        h.advance(0.7)  # t0 + 1.1: old timer due t0 + 1.0 is stale
        self.assertEqual(self._calls(h), 0, "a stale timer must not trim early after a newer stop")
        self.assertEqual(self._stats(h), (2, 1, 0, 0))
        h.advance(0.4)  # t0 + 1.5: new timer due t0 + 1.4 trims once
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._stats(h), (2, 1, 1, 0))
        self.assertEqual(self._trim_logs(h), ["ok freed=1"])

    def test_guard_tern_mem_trim_zero_from_boot_env(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST),
                      env={"TERN_SELFUPDATE_AUTOCHECK": "0", "TERN_MEM_TRIM": "0"})
        self.addCleanup(h.cleanup)
        self._inject(h)
        self.assertFalse(bool(h.eval("require('testapi').get().MemTrim.enabled()")))
        self._play(h)
        h.press("B")
        self.assertEqual(self._stats(h), (0, 0, 0, 0))
        h.advance(1.2)
        self.assertEqual(self._calls(h), 0)
        self.assertEqual(self._trim_logs(h), [])

    def test_stats_aliases_and_snapshot(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        h.press("A"); h.finish_load(); h.advance(0.2)
        h.press("B"); h.advance(1.1)
        self.assertEqual(int(h.eval("require('testapi').get().MemTrim.trimmed")), 1)
        self.assertEqual(int(h.eval("require('testapi').get().MemTrim.scheduled")), 1)
        self.assertEqual(int(h.eval("require('testapi').get().MemTrim.unavailable")), 0)
        self.assertEqual(int(h.eval("require('testapi').get().MemTrim.skipped")), 0)
        self.assertEqual(int(h.eval("#require('testapi').get().MemTrim.stats()")), 0,
                         "stats() __call returns the same table (no array entries)")
        self.assertEqual(int(h.eval("require('testapi').get().MemTrim.stats().trimmed")), 1)

    def test_guard_tern_mem_trim_zero_with_ctx_getenv_override(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        h.execute("""
local api = require('testapi').get()
api.Ctx.getenv = function(k) if k == 'TERN_MEM_TRIM' then return '0' end return nil end
""")
        self._play(h)
        h.press("B")
        self.assertEqual(self._stats(h), (0, 0, 0, 0), "TERN_MEM_TRIM=0 must not schedule")
        h.advance(1.2)
        self.assertEqual(self._calls(h), 0)
        self.assertEqual(self._trim_logs(h), [])
        self.assertFalse(bool(h.eval("require('testapi').get().MemTrim.enabled()")))
        self.assertFalse(bool(h.eval("require('testapi').get().MemTrim.schedule()")),
                         "schedule() returns false while disabled")
        self.assertEqual(self._stats(h), (0, 0, 0, 0))
        # Re-enabling via the override allows a fresh schedule (field rollback is reversible).
        h.execute("require('testapi').get().Ctx.getenv = function() return '1' end")
        self.assertTrue(bool(h.eval("require('testapi').get().MemTrim.schedule()")))
        h.advance(1.1)
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._stats(h), (1, 0, 1, 0))

    def test_unavailable_is_safe_false_no_timer_and_logs_once(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        h.execute("require('testapi').get().Ctx.trim_impl = false")
        h.execute("require('testapi').get().MemTrim.reset_stats()")
        self.assertFalse(bool(h.eval("require('testapi').get().MemTrim.available()")))
        self._play(h)
        h.press("B")
        self.assertEqual(self._stats(h), (0, 0, 0, 1), "unavailable stop returns false and counts unavailable")
        self.assertEqual(self._calls(h), 0)
        h.advance(1.2)
        self.assertEqual(self._calls(h), 0, "unavailable must not register a timer")
        self.assertEqual(self._stats(h), (0, 0, 0, 1))
        self.assertEqual(self._trim_logs(h), ["unavailable"], "one concise unavailable line")
        self.assertFalse(bool(h.eval("require('testapi').get().MemTrim.schedule()")),
                         "direct schedule() is also false when unavailable")
        self.assertEqual(self._stats(h), (0, 0, 0, 2))

    def test_terminal_fail_list_via_auto_failover_disabled_schedules_trim(self):
        only = m3u([("Only", "测试", "http://example.test/only.m3u8")])
        h = self._boot(only)
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.execute("require('testapi').get().settings.auto_failover = false")
        h.execute("require('testapi').get().try_next_line('error')")
        self.assertTrue(bool(h.eval("require('testapi').get().state.fail ~= nil")),
                        "terminal failure must show the fail_list screen")
        self.assertEqual(self._stats(h), (1, 0, 0, 0), "terminal fail_list schedules a trim (not finish_stop)")
        h.advance(0.9)
        self.assertEqual(self._calls(h), 0)
        h.advance(0.2)
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._stats(h), (1, 0, 1, 0))
        self.assertEqual(self._trim_logs(h), ["ok freed=1"])

    def test_terminal_fail_list_exposed_can_be_called_directly(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.execute("require('testapi').get().fail_list('测试失败', 'timeout')")
        self.assertTrue(bool(h.eval("require('testapi').get().state.fail ~= nil")))
        self.assertEqual(self._stats(h), (1, 0, 0, 0))
        h.advance(1.1)
        self.assertEqual(self._calls(h), 1)
        self.assertEqual(self._stats(h), (1, 0, 1, 0))
        self.assertEqual(self._trim_logs(h), ["ok freed=1"])

    def test_zap_does_not_schedule_or_trim(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.execute("require('testapi').get().MemTrim.reset_stats()")
        h.press("DOWN")  # zap to the next channel: play_line/stop_playback path, no finish_stop
        h.finish_load()
        h.advance(1.6)
        self.assertEqual(self._calls(h), 0, "zap must not trim")
        self.assertEqual(self._stats(h), (0, 0, 0, 0), "zap must not schedule a trim")
        self.assertEqual(self._trim_logs(h), [])
        self.assertTrue(bool(test_api(h).state.playing), "fixture: zapped channel is playing")

    def test_failover_does_not_schedule_or_trim_but_terminal_does(self):
        h = self._boot(MULTILINE_PLAYLIST)
        self.addCleanup(h.cleanup)
        self._inject(h)
        self._play(h)
        h.execute("require('testapi').get().MemTrim.reset_stats()")
        h.execute("require('testapi').get().try_next_line('error')")
        self.assertTrue(bool(h.eval("require('testapi').get().state.playing")),
                        "first try_next_line is a failover, not terminal failure")
        h.finish_load()
        h.advance(1.6)
        self.assertEqual(self._calls(h), 0, "failover must not trim")
        self.assertEqual(self._stats(h), (0, 0, 0, 0), "failover must not schedule a trim")
        self.assertIsNone(h.eval("require('testapi').get().state.fail"))
        self.assertEqual(self._trim_logs(h), [])

    def test_default_no_injection_never_raises(self):
        h = self._boot()
        self.addCleanup(h.cleanup)
        available = bool(h.eval("require('testapi').get().MemTrim.available()"))
        self._play(h)
        h.press("B")
        # On Linux this may perform the real ffi trim; on Windows/non-glibc there
        # is no symbol, so schedule returns false and logs one unavailable line.
        stats = self._stats(h)
        if available:
            self.assertEqual(stats[:3], (1, 0, 0), "scheduled and waiting for the 1 s timer")
            h.advance(1.2)
            stats = self._stats(h)
            self.assertEqual(stats[:3], (1, 0, 1), "real ffi trim completed")
            self.assertEqual(len(self._trim_logs(h)), 1)
            self.assertTrue(self._trim_logs(h)[0].startswith("ok freed="))
        else:
            self.assertEqual(stats, (0, 0, 0, 1), "unavailable: no timer, one unavailable counter")
            h.advance(1.2)
            self.assertEqual(self._stats(h), (0, 0, 0, 1))
            self.assertEqual(self._trim_logs(h), ["unavailable"])
        self.assertEqual(stats[1], 0)


class TestMemTrimStatic(unittest.TestCase):
    def test_tv_lua_exact_2400_lines_and_only_memtrim_local_added(self):
        src = TV_LUA.read_text(encoding="utf-8")
        lines = src.splitlines()
        self.assertEqual(len(lines), 2400, "tv.lua must remain exactly 2400 lines")
        self.assertIn("BootModern, Volume, MemTrim\n", src)
        self.assertIn("Volume = require(\"volume\").new(Ctx); MemTrim = require(\"memtrim\").new(Ctx)", src)
        self.assertIn("MemTrim = MemTrim, Ctx = Ctx,", src)
        self.assertIn("fail_list = fail_list,", src)

    def test_hooks_only_in_finish_stop_and_fail_list(self):
        src = TV_LUA.read_text(encoding="utf-8")
        calls = [l for l in src.splitlines() if "MemTrim.schedule()" in l]
        self.assertEqual(len(calls), 2, "exactly two schedule hooks expected (finish_stop + fail_list)")
        joined = "\n".join(calls)
        self.assertIn("render(); if MemTrim then MemTrim.schedule() end", joined)
        self.assertIn("render(); auto_check_on_list(); if MemTrim then MemTrim.schedule() end", joined)
        # No scheduling in stop_playback/play_line/handle_stream_failure/try_next_line bodies.
        for fn_name in ("local function stop_playback", "play_line = function", "try_next_line = function"):
            start = src.index(fn_name)
            nxt = src.find("\nlocal function ", start + 10)
            body = src[start:nxt if nxt != -1 else len(src)]
            self.assertNotIn("MemTrim", body, "MemTrim must not be called from %s" % fn_name)

    def test_memtrim_module_small_spdx_and_safe_ffi(self):
        src = MEMTRIM_LUA.read_text(encoding="utf-8")
        self.assertTrue(src.startswith("-- SPDX-License-Identifier: GPL-3.0-or-later"))
        self.assertLessEqual(len(src.splitlines()), 1200)
        self.assertIn("pcall(require, \"ffi\")", src)
        self.assertIn("int malloc_trim(size_t pad);", src)
        self.assertIn("pcall(impl, 0)", src)
        self.assertIn("TERN_MEM_TRIM", src)
        self.assertIn("heap trim: ok freed=", src)
        self.assertIn("heap trim: unavailable", src)
        self.assertNotIn("collectgarbage", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
