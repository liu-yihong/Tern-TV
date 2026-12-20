-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV memory-efficiency P0: guarded glibc malloc_trim(0) about 1 s after
-- playback returns to the list (finish_stop) or a terminal fail_list.
--
-- Design rules (reports/memory-efficiency/README.md section 6.1):
--   * Only called from finish_stop/fail_list; never from zap/failover paths.
--   * The timer callback re-checks live state: a replay inside the 1 s window
--     skips the trim; the next stop schedules a fresh one-shot timer.
--   * TERN_MEM_TRIM=0 disables scheduling (field diagnosis / rollback).
--   * FFI is resolved lazily at call time; missing ffi / cdef / symbol or a
--     pcall failure is a no-op with one concise log line, never an error.
--   * No Lua GC call, no allocator env tuning, no UI work.
local M = {}

local DEFAULT_DELAY = 1.0

function M.new(env)
  env = env or {}
  local state = env.state or {}
  local stats = { scheduled = 0, skipped = 0, trimmed = 0, unavailable = 0 }
  local generation = 0  -- stale timers from an earlier stop are superseded by a newer stop

  local function log_line(msg)
    local fn = env.log
    if type(fn) == "function" then fn(msg) end
  end
  local function getenv(name)
    local fn = env.getenv
    if type(fn) == "function" then return fn(name) end
    return os.getenv(name)
  end
  local function add_timeout()
    if type(env.add_timeout) == "function" then return env.add_timeout end
    if type(mp) == "table" and type(mp.add_timeout) == "function" then return mp.add_timeout end
    return nil
  end

  -- Resolve on every call (never cached across calls): tests inject env.trim_impl
  -- at any time, and a libc without malloc_trim must stay a clean no-op.
  -- env.trim_impl == false forces the unavailable path deterministically in tests.
  local function resolve_impl()
    if env.trim_impl == false then return nil end
    if type(env.trim_impl) == "function" then return env.trim_impl end
    local ok, ffi = pcall(require, "ffi")
    if not ok or type(ffi) ~= "table" then return nil end
    if ffi.os ~= nil and ffi.os ~= "Linux" then return nil end
    pcall(ffi.cdef, "int malloc_trim(size_t pad);")
    local okf, fn = pcall(function() return ffi.C and ffi.C.malloc_trim end)
    if not okf or fn == nil then return nil end
    return fn
  end

  local api = {}
  api.stats = stats
  api.counters = stats
  function api.enabled()
    local v = getenv("TERN_MEM_TRIM")
    return not (v == false or v == 0 or tostring(v) == "0")
  end
  function api.available()
    return resolve_impl() ~= nil
  end
  function api.reset_stats()
    stats.scheduled, stats.skipped, stats.trimmed, stats.unavailable = 0, 0, 0, 0
  end
  function api.get_stats()
    return { scheduled = stats.scheduled, skipped = stats.skipped,
             trimmed = stats.trimmed, unavailable = stats.unavailable }
  end
  function api.schedule(delay)
    if not api.enabled() then return false end
    local add = add_timeout()
    if not add then return false end
    if not api.available() then
      stats.unavailable = stats.unavailable + 1
      log_line("heap trim: unavailable")
      return false
    end
    local d = tonumber(delay)
    if d == nil then d = DEFAULT_DELAY end
    stats.scheduled = stats.scheduled + 1
    generation = generation + 1
    local gen = generation
    add(d, function()
      if gen ~= generation then
        stats.skipped = stats.skipped + 1
        return
      end
      local live = env.state or state
      if live.playing or live.connecting or live.stopping then
        stats.skipped = stats.skipped + 1
        return
      end
      local impl = resolve_impl()
      if impl == nil then
        stats.unavailable = stats.unavailable + 1
        log_line("heap trim: unavailable")
        return
      end
      local ok, freed = pcall(impl, 0)
      if ok and freed ~= false then
        stats.trimmed = stats.trimmed + 1
        log_line("heap trim: ok freed=" .. tostring(freed))
      else
        stats.unavailable = stats.unavailable + 1
        log_line("heap trim: unavailable")
      end
    end)
    return true
  end
  -- Test-friendly aliases: api.scheduled/... read the live counters, and
  -- api.stats() returns the same live table as api.stats.scheduled.
  setmetatable(api, { __index = stats })
  setmetatable(stats, { __call = function(self) return self end })
  return api
end

return M
