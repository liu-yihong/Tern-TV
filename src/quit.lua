-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV quit flow: calm quit dialog text, today's real watch time, themed
-- goodbye (<=1s, any key quits), sleep/dark silent paths and sign-off copy.
local M = {}

local WATCH_FILE = 'watch_time.txt'
local GOODBYE_MS = 1000
local WATCH_DAYS = 7

-- Days since 1970-01-01 for a YYYY-MM-DD day string.  Pure civil date math so
-- the rolling 7-day window never depends on the host timezone or DST.
local function date_days(d)
  local y, m, dd = tostring(d or ''):match('^(%d%d%d%d)-(%d%d)-(%d%d)$')
  if not y then return nil end
  y, m, dd = tonumber(y), tonumber(m), tonumber(dd)
  if not y or m < 1 or m > 12 or dd < 1 or dd > 31 then return nil end
  local a = math.floor((14 - m) / 12)
  local yy = y + 4800 - a
  local mm = m + 12 * a - 3
  return dd + math.floor((153 * mm + 2) / 5) + 365 * yy
    + math.floor(yy / 4) - math.floor(yy / 100) + math.floor(yy / 400) - 32045
end

-- Date arithmetic for a multi-midnight session (YYYY-MM-DD + n days).  Noon
-- avoids local DST transitions; returns nil for an invalid input date.
local function date_add(d, n)
  local y, m, dd = tostring(d or ''):match('^(%d%d%d%d)-(%d%d)-(%d%d)$')
  if not y then return nil end
  local t = os.time({ year = tonumber(y), month = tonumber(m), day = tonumber(dd), hour = 12, min = 0, sec = 0 })
  if not t then return nil end
  return os.date('%Y-%m-%d', t + (tonumber(n) or 0) * 86400)
end

function M.new(env)
  env = env or {}
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}
  local watch_day = ''
  local watch_sec = 0
  local watch_hist = {}       -- prior days: date -> seconds (never today)
  local watch_started = nil
  local watch_boundary = nil  -- uptime ms of the next local midnight for the active segment

  local function today()
    if type(env.today) == 'function' then return env.today() end
    return os.getenv('TERN_TODAY') or os.date('%Y-%m-%d')
  end
  -- Seconds since local midnight (for the midnight split).  env.seconds_today
  -- / env.today are optional injected clocks used by unit tests; the app uses
  -- the real local clock and the TERN_TODAY day override stays compatible.
  local function day_seconds()
    if type(env.seconds_today) == 'function' then
      return tonumber(env.seconds_today()) or 0
    end
    local ok, t = pcall(os.date, '*t')
    if ok and t then
      return (tonumber(t.hour) or 0) * 3600 + (tonumber(t.min) or 0) * 60 + (tonumber(t.sec) or 0)
    end
    return 0
  end
  local function arm_boundary(now)
    watch_boundary = now + math.max(0, 86400 - day_seconds()) * 1000
  end
  local function hour()
    local h = tonumber(os.getenv('TERN_HOUR'))
    if h then return h end
    local ok, t = pcall(os.date, '*t')
    return (ok and t and tonumber(t.hour)) or 12
  end
  local function watch_path() return tostring(Config.HOME) .. '/' .. WATCH_FILE end
  local function read_watch()
    local f = io.open(watch_path(), 'r')
    if not f then return '', 0, {} end
    local raw = f:read('*a') or ''; f:close()
    local d = raw:match('date=([^\r\n]+)') or ''
    local s = tonumber(raw:match('seconds=(%d+)')) or 0
    local hist = {}
    for line in (raw .. '\n'):gmatch('([^\r\n]*)\n') do
      line = line:gsub('^%s+', ''):gsub('%s+$', '')
      local hd, hs = line:match('^history=(%d%d%d%d%-%d%d%-%d%d)=(%d+)$')
      if hd and date_days(hd) then hist[hd] = (hist[hd] or 0) + (tonumber(hs) or 0) end
    end
    return d, s, hist
  end

  local function prune_history(td)
    td = td or date_days(today())
    if not td then return end
    for d in pairs(watch_hist) do
      local sd = date_days(d)
      if not sd or sd >= td or td - sd > WATCH_DAYS - 1 then watch_hist[d] = nil end
    end
  end

  local function save_watch()
    if not Util or not Util.write_atomic then return false end
    prune_history()
    local lines = { 'date=' .. tostring(watch_day), 'seconds=' .. tostring(math.floor(watch_sec)) }
    local td = date_days(today())
    if td then
      local dates = {}
      for d, sec in pairs(watch_hist) do
        local sd = date_days(d)
        if sd and sd < td and td - sd <= WATCH_DAYS - 1 and sec > 0 then dates[#dates + 1] = d end
      end
      table.sort(dates)
      for _, d in ipairs(dates) do
        lines[#lines + 1] = 'history=' .. d .. '=' .. tostring(math.floor(watch_hist[d]))
      end
    end
    return Util.write_atomic(watch_path(), table.concat(lines, '\n') .. '\n')
  end
  local function roll_day()
    local d = today()
    if watch_day == d then return end
    local now = Util.uptime_ms()
    local old_day = watch_day
    local old_total = watch_sec
    local carried = 0
    if watch_started then
      local elapsed = math.max(0, (now - watch_started) / 1000)
      if watch_boundary and watch_boundary > watch_started and now >= watch_boundary then
        -- AUDIT-6 hygiene: split the session at the midnight that ended the old
        -- TV day.  The part before the boundary belongs to the old day; the
        -- rest is today's and is retained (the old roll_day dropped it all).
        local pre = math.min(elapsed, (watch_boundary - watch_started) / 1000)
        old_total = old_total + pre
        carried = math.max(0, elapsed - pre)
      else
        -- No usable boundary (e.g. a test TERN_TODAY date flip without a
        -- matching clock): keep the running session instead of losing it.
        carried = elapsed
      end
      if carried >= 86400 then
        -- A session can span more than one midnight.  Credit each fully
        -- elapsed day to its date and keep only today's remainder on the clock.
        local extra = math.floor(carried / 86400)
        carried = carried % 86400
        if old_day ~= '' and date_days(old_day) then
          for i = 1, math.min(extra, WATCH_DAYS) do
            local hd = date_add(old_day, i)
            if hd then watch_hist[hd] = (watch_hist[hd] or 0) + 86400 end
          end
        end
      end
    end
    -- §5.3: move the finished day's total (existing seconds + pre-midnight
    -- part) into the 7-day history before switching to the new day.
    if old_day ~= '' and old_total > 0 and date_days(old_day) then
      watch_hist[old_day] = (watch_hist[old_day] or 0) + old_total
    end
    watch_day = d
    watch_sec = carried
    prune_history(date_days(d))
    if watch_started then
      watch_started = now
      arm_boundary(now)
      state.watchStarted = watch_started
    else
      watch_boundary = nil
    end
    state.watchSeconds = math.floor(watch_sec)
  end

  local loaded_day, loaded_sec, loaded_hist = read_watch()
  watch_hist = loaded_hist or {}
  local td = today()
  local td_serial = date_days(td)
  prune_history(td_serial)
  local migrated = false
  if loaded_day ~= '' and loaded_day ~= td then
    -- §5.3: a file from a previous day moves its old day's seconds into the
    -- rolling history (if still inside the 7-day window) and today starts at 0.
    if loaded_sec > 0 and date_days(loaded_day) and td_serial then
      local diff = td_serial - date_days(loaded_day)
      if diff >= 1 and diff <= WATCH_DAYS - 1 then
        watch_hist[loaded_day] = (watch_hist[loaded_day] or 0) + loaded_sec
      end
    end
    watch_day, watch_sec = td, 0
    migrated = true
  elseif loaded_day == td then
    watch_day, watch_sec = loaded_day, loaded_sec
  else
    watch_day, watch_sec = td, 0
  end
  prune_history(td_serial)
  state.watchSeconds = math.floor(watch_sec)
  state.watchStarted = nil
  if migrated then save_watch() end

  local function today_live()
    local s = watch_sec
    if watch_started then s = s + math.max(0, (Util.uptime_ms() - watch_started) / 1000) end
    return s
  end

  function api.watch_start()
    roll_day()
    if not watch_started then
      watch_started = Util.uptime_ms()
      arm_boundary(watch_started)
      state.watchStarted = watch_started
      state.watchSeconds = math.floor(watch_sec)
    end
  end
  function api.watch_stop()
    roll_day()
    if watch_started then
      local el = math.max(0, (Util.uptime_ms() - watch_started) / 1000)
      watch_sec = watch_sec + el
      watch_started = nil
      watch_boundary = nil
      state.watchStarted = nil
      state.watchSeconds = math.floor(watch_sec)
      save_watch()
    end
  end
  function api.watch_add(seconds)
    roll_day()
    watch_sec = watch_sec + (tonumber(seconds) or 0)
    state.watchSeconds = math.floor(watch_sec)
    save_watch()
  end
  function api.watch_seconds()
    roll_day()
    return today_live()
  end

  -- §5.3: today's live seconds + the previous six calendar days (rolling week).
  function api.watch_week_seconds()
    roll_day()
    local total = today_live()
    local tds = date_days(watch_day) or date_days(today())
    if tds then
      for d, sec in pairs(watch_hist) do
        local sd = date_days(d)
        if sd and sd < tds and tds - sd <= WATCH_DAYS - 1 then total = total + sec end
      end
    end
    return total
  end

  function api.signoff(h)
    h = tonumber(h) or hour()
    if h >= 5 and h <= 17 then return '回头见' end
    if h >= 18 and h <= 23 then return '晚安' end
    return '早点休息'
  end

  local function last_channel_name()
    local r = state.lastRow or state.playRow
    if r and (r.name or r.key) then return tostring(r.name or r.key) end
    if state.lastKey and state.lastKey ~= '' then return tostring(state.lastKey) end
    -- AUDIT-6 UX-Z: on a launch where the list is shown without resume_apply
    -- populating state.lastKey (e.g. 从第一个频道), still name the channel from
    -- resume.txt so 最后：… is shown right after launch.
    local f = io.open(tostring(Config.HOME) .. '/resume.txt', 'r')
    if f then
      local raw = f:read('*a') or ''; f:close()
      for line in raw:gmatch('[^\r\n]+') do
        local k, v = line:match('^([%w_]+)=(.*)$')
        if k == 'key' and v and v ~= '' then return v end
      end
    end
    return nil
  end
  function api.dialog_line()
    local parts = {}
    local sec = api.watch_seconds()
    -- AUDIT-8 V5: radio is listening, not watching.
    local radio = env.is_radio and env.is_radio() or false
    if sec >= 60 then parts[#parts + 1] = (radio and '今天听了 ' or '今天看了 ') .. tostring(math.floor(sec / 60)) .. ' 分钟'
    elseif sec > 0 then parts[#parts + 1] = radio and '今天听了不到 1 分钟' or '今天看了不到 1 分钟' end
    local nm = last_channel_name()
    if nm and nm ~= '' then parts[#parts + 1] = '最后：' .. nm end
    return table.concat(parts, ' · ')
  end

  function api.open_dialog(reason)
    local line = api.dialog_line()
    local radio = env.is_radio and env.is_radio() or false
    state.confirm = { kind = 'quit', title = '退出 Tern TV？', text = line, cancel_label = radio and '继续听' or '继续看', ok_label = '退出', index = 1,
      reason = reason or 'menu', on_ok = function() api.quit_app(reason or 'menu') end }
    return state.confirm
  end

  local function sound_allowed_quit()
    local m = settings.boot_sound or 'off'
    return m == 'both' or m == 'quit'
  end
  -- ALSA Master mode: pass 100 so the hardware master attenuates once; missing
  -- helper keeps the old settings.volume argument (mpv fallback unchanged).
  local function sound_volume()
    local v = env.volume
    if v and type(v.sound_volume) == 'function' then
      local ok, n = pcall(v.sound_volume)
      if ok and tonumber(n) ~= nil then return tonumber(n) end
    end
    return tonumber(settings.volume) or 0
  end
  -- ALSA mode: fresh master read for the audibility gate (external mixer changes
  -- while running are respected); missing helper/mpv fallback keeps settings.volume.
  local function sound_audible()
    local v = env.volume
    if v and type(v.is_audible) == 'function' then
      local ok, a = pcall(v.is_audible)
      if ok and a ~= nil then return a == true end
    end
    return (tonumber(settings.volume) or 0) > 0
  end
  local function maybe_quit_sound(g, muted)
    if muted or not sound_allowed_quit() or not sound_audible() then return nil end
    if not env.BootSound then return nil end
    -- Keep the quit sound as a normal (non-detached) async subprocess and hold
    -- the goodbye until it finishes.  Device check: with detach=true,
    -- mp.abort_async_command did not kill the child, so any-key skip let the
    -- clip keep playing to its end.  Non-detached abort works (boot skip).
    local ok, handle = pcall(env.BootSound.play, 'quit', g.theme, 'standard', {
      volume = sound_volume(), log = log, detach = false,
      on_done = function() g.sound_done = true end,
    })
    if ok and handle then return handle end
    return nil
  end

  local goodbye_tick
  function api.finish_goodbye(keep_sound)
    local g = state.goodbye
    if not g or not g.active then return end
    g.active = false
    -- Natural end normally waits until the non-detached quit sound has finished
    -- (goodbye_tick).  keep_sound is only a fallback for a straggling child so
    -- main exit does not cut its last few ms.  Any-key skip/error aborts it now
    -- and the non-detached subprocess actually dies with the abort.
    if not keep_sound and g.sound_handle and env.BootSound and env.BootSound.abort then
      pcall(env.BootSound.abort, g.sound_handle)
    end
    state.goodbye = nil
    mp.command('quit')
  end

  function api.goodbye_key(k)
    if state.goodbye then api.finish_goodbye(); return true end
    return false
  end

  function api.draw_goodbye()
    local g = state.goodbye
    if not g or not g.active then return false end
    local elapsed = math.max(0, Util.uptime_ms() - g.started)
    if g.theme == 'modern' then
      local lines = env.BootModern.quit_lines(g.ctx, elapsed)
      if env.bitmap_remove then env.bitmap_remove() end
      local ov = env.ov
      if not ov then return false end
      ov.data = table.concat(lines, '\n')
      local ok, err = pcall(function() ov:update() end)
      if not ok then log('goodbye overlay error: ' .. tostring(err)); api.finish_goodbye(); return false end
      return true
    end
    local ok, c = pcall(env.BootSeq.draw_quit, g.theme, g.ctx, elapsed)
    if not ok or not c then log('goodbye frame error: ' .. tostring(c)); api.finish_goodbye(); return false end
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then log('goodbye present failed: ' .. tostring(perr)); api.finish_goodbye(); return false end
    if env.on_bitmap_presented then env.on_bitmap_presented() end
    return true
  end

  goodbye_tick = function()
    local g = state.goodbye
    if not g or not g.active then return end
    local elapsed = Util.uptime_ms() - g.started
    local dur = g.duration or GOODBYE_MS
    if elapsed >= dur then
      -- Hold the goodbye for the quit clip's tail (mono 1.279 s vs 1.0 s) until
      -- its on_done fires; cap the extra hold so a stuck player cannot hang exit.
      if g.sound_handle and not g.sound_done and elapsed < dur + 600 then
        mp.add_timeout(0.05, goodbye_tick); return
      end
      api.finish_goodbye(true); return
    end
    -- AUDIT-6 T1: actually paint each frame.  Without this the goodbye timer
    -- only rescheduled and the screen stayed on the t=0 frame for the full second.
    -- draw_goodbye ends the goodbye itself on a paint error, so stop ticking then.
    api.draw_goodbye()
    if not state.goodbye then return end
    mp.add_timeout(0.08, goodbye_tick)
  end

  function api.quit_app(reason)
    reason = reason or 'menu'
    local saved = false
    if env.save_settings then
      local ok, r = pcall(env.save_settings)
      if ok then saved = (r == nil) or (r and true or false) end
    end
    api.watch_stop()
    if reason ~= 'sleep' then log('quit requested: ' .. tostring(reason)) end
    if env.power and env.power.set_backlight_off then env.power.set_backlight_off(false) end
    local silent = (reason == 'sleep') or state.listenDark or state.sleepDark or not settings.quit_anim
    state.confirm = nil
    state.bootanim = nil
    state.splash = false
    if silent then
      state.goodbye = nil
      if env.render then env.render() end
      mp.command('quit')
      return
    end
    local muted = false
    local ok, mv = pcall(function() return mp.get_property_bool('mute') end)
    if ok and mv ~= nil then muted = mv and true or false end
    local ctx = { bye = api.signoff(), saved = saved and true or false }
    local g = { active = true, theme = settings.theme, started = Util.uptime_ms(), duration = GOODBYE_MS, ctx = ctx, saved = saved and true or false }
    state.goodbye = g
    g.sound_handle = maybe_quit_sound(g, muted)
    if env.render then env.render() end
    mp.add_timeout(0.08, goodbye_tick)
  end

  api.GOODBYE_MS = GOODBYE_MS
  return api
end

return M
