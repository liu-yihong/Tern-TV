-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV power features: backlight control, listen-only screen state machine,
-- sleep timer (warning, extend, fade, end action), the one-minute warning key
-- handling, and the header clock/battery text.
-- Extracted from tv.lua (AUDIT-4 R2).  Loadable on its own: require("power").
-- The caller hands in the shared context via .new(env); callbacks in env are
-- looked up at call time so definitions may appear later in tv.lua.
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}

  -- AUDIT-9 W4: listen-only and the one-shot radio START screen-off share the
  -- same warning/dark/dim-peek state machine.  state.radioDark is the radio
  -- flag (armed by START, cleared by listen_leave / stop / restore); listen-only
  -- keeps working from settings.listen_only exactly as before.
  local function screen_off_enabled()
    return settings.listen_only or state.radioDark == true
  end

  -- ---------------------------------------------------------------- backlight
  -- Listen-only mode saves the exact backlight brightness at load and restores
  -- that value when playback stops (or on shutdown).
  -- AUDIT-3 P1: a crash while the screen is off must never turn 0 into the
  -- "original" brightness on the next boot.  Before blanking we persist the real
  -- value to $HOME/.backlight_saved; the next start (or the launcher EXIT trap)
  -- restores it and removes the file.  0/missing is never accepted as an
  -- original: fall back to max_brightness/2 so the screen stays usable.
  local backlight_path = os.getenv("TERN_BACKLIGHT_PATH") or "/sys/class/backlight/backlight/brightness"
  local backlight_saved_path = Config.HOME .. "/.backlight_saved"
  local backlight_max_path = os.getenv("TERN_BACKLIGHT_MAX_PATH")
    or (backlight_path:gsub("/brightness$", "/max_brightness"))
  local backlight_original = nil
  api.backlight_off = false
  -- AUDIT-5 UX-U: a listen-only peek lights the screen dimly while
  -- .backlight_saved still holds the full original; see set_backlight_peek.
  api.backlight_peek = false
  local PEEK_PERCENT = 30

  local function read_line(path)
    local f = io.open(path, "r")
    if not f then return nil end
    local s = f:read("*l")
    f:close()
    return s
  end
  local function backlight_value(path)
    local raw = read_line(path)
    local v = tonumber((tostring(raw or "")):match("^%s*(%d+)"))
    if v and v > 0 then return v end
    return nil, raw
  end
  local function backlight_write(v)
    local f = io.open(backlight_path, "w")
    if not f then return false end
    f:write(tostring(v) .. "\n"); f:close()
    return true
  end

  -- AUDIT-5 UX-U: a listen-only peek is ~30% of the saved brightness, floored
  -- and never below 1: 204 -> 61 (30% of 204 is 61.2).  The full value stays in
  -- .backlight_saved for the whole peek so a crash recovers full brightness.
  local function peek_brightness()
    return math.max(1, math.floor(backlight_original * PEEK_PERCENT / 100))
  end

  -- End a dim peek: write 0 again and mark the backlight off, but keep
  -- .backlight_saved (and backlight_original) so a crash still recovers the full
  -- value and a later full restore still writes it.
  local function backlight_peek_end()
    if not backlight_write(0) then return false end
    api.backlight_off = true
    api.backlight_peek = false
    log("listen-only: peek off; backlight 0 again (saved " .. tostring(backlight_original) .. " kept)")
    return true
  end

  -- AUDIT-5 UX-U: enter/leave the dim listen-only peek.  It can only start from
  -- the blanked state (or another peek), where .backlight_saved already holds
  -- the original.  Leaving it writes 0 again without consuming that marker; a
  -- full restore always goes through api.set_backlight_off(false).
  function api.set_backlight_peek(on)
    if not backlight_original then return end
    if on then
      if not (api.backlight_off or api.backlight_peek) then return end
      local peek = peek_brightness()
      if backlight_write(peek) then
        api.backlight_off = false
        api.backlight_peek = true
        log("listen-only: peek backlight " .. tostring(peek) .. " (" .. tostring(PEEK_PERCENT) .. "% of " .. tostring(backlight_original) .. ")")
      end
    elseif api.backlight_peek then
      backlight_peek_end()
    end
  end

  function api.init_backlight()
    local saved, saved_raw = backlight_value(backlight_saved_path)
    if saved then
      -- Previous run blanked the screen and never restored it (crash/kill):
      -- put the real brightness back and consume the marker.
      if backlight_write(saved) then os.remove(backlight_saved_path) end
      backlight_original = saved
      log("listen-only: recovered saved backlight " .. tostring(saved) .. " after unclean exit")
      return
    end
    if saved_raw ~= nil then
      -- An invalid marker (0/blank/garbage) is never used as the original.
      os.remove(backlight_saved_path)
      log("listen-only: ignored invalid .backlight_saved")
    end
    local cur = backlight_value(backlight_path)
    if cur then backlight_original = cur; return end
    -- Brightness 0 or missing with no saved value: the old code would treat 0 as
    -- the original forever.  Use max_brightness/2 and write it now so the screen
    -- is usable.
    local mx = backlight_value(backlight_max_path)
    local mx_known = mx ~= nil
    mx = mx or 255
    local fb = math.max(1, math.floor(mx / 2))
    if not backlight_write(fb) then
      log("listen-only: cannot write backlight fallback " .. tostring(fb))
    end
    backlight_original = fb
    log("listen-only: brightness 0/missing; fallback to max_brightness/2=" .. tostring(fb) .. (mx_known and "" or " (max_brightness unreadable; assumed 255)"))
  end

  function api.set_backlight_off(off)
    -- A full restore (stop, quit, shutdown, leaving screen-off) also ends any
    -- radio screen-off session; blanking (off=true, incl. peek-end) keeps it.
    if not off then state.radioDark = false end
    if not backlight_original then return end
    if off and not api.backlight_off then
      -- AUDIT-5 UX-U: ending a dim peek just blanks again.  The marker written
      -- when the screen first went off is still on disk and stays untouched.
      if api.backlight_peek then
        backlight_peek_end()
        return
      end
      -- Persist the original first: if that fails, do not blank the screen.
      if not Util.write_atomic(backlight_saved_path, tostring(backlight_original) .. "\n") then
        log("listen-only: cannot write .backlight_saved; screen left on")
        return
      end
      if backlight_write(0) then
        api.backlight_off = true
        log("listen-only: backlight off (was " .. tostring(backlight_original) .. ")")
      else
        os.remove(backlight_saved_path)
        log("listen-only: cannot write backlight; screen left on")
      end
    elseif (not off) and (api.backlight_off or api.backlight_peek) then
      -- AUDIT-5 UX-U: a full restore (stop, leaving listen-only, shutdown, quit)
      -- writes the saved full brightness even from a dim peek, then consumes
      -- the marker; the peek itself never deleted it.
      local was_peek = api.backlight_peek
      if backlight_write(backlight_original) then
        os.remove(backlight_saved_path)
        api.backlight_off = false
        api.backlight_peek = false
        log("listen-only: backlight restored " .. tostring(backlight_original) .. (was_peek and " (full, from peek)" or ""))
      end
    end
  end

  -- ---------------------------------------------------------- header clock/battery
  -- Quick win: clock + battery in the list header (uiux10).  Paths can be
  -- redirected for tests/hosts with different power-supply names.  Kept in one
  -- table to respect LuaJIT's 200-locals-per-function limit.
  local capacity_path = os.getenv("TERN_BATTERY_CAPACITY_PATH") or "/sys/class/power_supply/battery/capacity"
  local battery_path = os.getenv("TERN_BATTERY_STATUS_PATH") or "/sys/class/power_supply/battery/status"
  local ac_path = os.getenv("TERN_AC_STATUS_PATH") or "/sys/class/power_supply/ac/status"
  local cache_at, cache_text = nil, ""
  function api.clock_battery_text()
    local now = Util.uptime_ms()
    if cache_at ~= nil and now >= cache_at and now - cache_at < 10000 then return cache_text end
    local text = os.date("%H:%M")
    local cap = tonumber((read_line(capacity_path) or ""):match("(%d+)"))
    if cap then
      cap = math.max(0, math.min(100, cap))
      text = text .. "  " .. string.format("%d%%", cap)
      local bst = tostring(read_line(battery_path) or "")
      local acst = tostring(read_line(ac_path) or "")
      if bst == "Charging" or acst == "Charging" then text = text .. " 充电" end
    end
    cache_at = now
    cache_text = text
    return text
  end

  -- ---------------------------------------------------------------- listen-only
  -- AUDIT-3 UX-F: listen-only screen state machine.  A fresh listen-only start
  -- shows a warning for 3 s before the backlight is blanked.  AUDIT-4 UX-K: while
  -- the screen is off the first key only wakes it for 5 s (channel banner + hints)
  -- and is consumed (B stops at once); presses during the peek act normally.
  -- AUDIT-5 UX-U: that 5 s peek is dim (~30% of the saved brightness) and keeps
  -- .backlight_saved so a crash restores the full value; a full restore consumes it.
  --   state.listenPending  the initial 3 s warning/delay is running
  --   state.listenDark     the screen is blanked for listen-only
  --   state.listenPeek     the screen is temporarily awake (5 s)
  --   state.sleepDark      after a sleep-timer stop the list stays dark until a key
  function api.listen_wake()
    if not (state.playing and screen_off_enabled()) then return end
    state.listenSeq = state.listenSeq + 1
    local seq = state.listenSeq
    state.listenPending = false
    state.listenDark = false
    state.listenPeek = true
    -- AUDIT-5 UX-U: the 5 s peek is dim (~30% of the saved brightness) and
    -- leaves .backlight_saved intact; only a full restore consumes it.
    api.set_backlight_peek(true)
    state.help = true
    log("listen-only: screen woken for 5 s")
    if settings.channel_banner then env.overlays.show_channel_banner() else env.overlays.draw_play_overlay() end
    mp.add_timeout(5.0, function()
      if state.listenSeq ~= seq or not state.listenPeek then return end
      if not state.playing or state.stopping then return end
      if not screen_off_enabled() then
        -- AUDIT-5 UX-U: listen-only/screen-off was left during the peek: that is
        -- a full restore, not a return to the dark state.
        state.listenPeek = false; state.listenDark = false
        api.set_backlight_off(false)
        env.overlays.draw_play_overlay()
        return
      end
      state.listenPeek = false
      state.listenDark = true
      -- Ends the dim peek by writing 0 again and keeping the saved marker; if
      -- the initial blank had failed, this also retries it like before.
      api.set_backlight_off(true)
      log("listen-only: peek ended; screen off again")
      env.overlays.draw_play_overlay()
    end)
  end

  function api.listen_enter()
    if state.listenDark or state.listenPeek or state.listenPending then return end
    state.listenPending = true
    state.listenSeq = state.listenSeq + 1
    local seq = state.listenSeq
    log("listen-only: warning shown; screen off in 3 s")
    env.overlays.draw_play_overlay()
    mp.add_timeout(3.0, function()
      if state.listenSeq ~= seq or not state.listenPending then return end
      state.listenPending = false
      if not state.playing or state.stopping or not screen_off_enabled() then return end
      state.listenDark = true
      api.set_backlight_off(true)
      log("listen-only: screen off after 3 s warning")
      env.overlays.draw_play_overlay()
    end)
  end

  function api.listen_leave()
    state.listenSeq = state.listenSeq + 1
    state.listenPending = false; state.listenDark = false; state.listenPeek = false
    state.radioDark = false
    -- AUDIT-4 UX-L: leaving listen-only ends any sleep volume fade.
    api.sleep_restore_volume()
  end

  -- AUDIT-9 W4: START on the radio screen.  One-shot per playback: the first
  -- press arms the same 3 s warning -> dark -> 5 s dim peek cycle as listen-only.
  -- START while pending/dark is a consumed no-op (never play_previous, never a
  -- second warning/timer).  A dark screen's first key is the normal 5 s wake in
  -- ambient_key; START during that dim peek immediately re-blacks the screen
  -- (seq++/peek->dark, backlight 0) without another 3 s warning.  AUDIT-11 Y3:
  -- radio + listen-only no longer enters this START path: start_key_event's
  -- normal predicate excludes listen-only, so START there is immediate
  -- play_previous (TV-like; pending warning and peek both switch).  The guards
  -- below remain defensive for any direct/radioDark call.
  function api.radio_screen_off()
    if not (state.playing and state.radioMode and not state.stopping) then return false end
    if state.listenPending or state.listenDark then return true end
    if state.radioDark and state.listenPeek and not settings.listen_only then
      state.listenSeq = state.listenSeq + 1
      state.listenPeek = false
      state.listenDark = true
      api.set_backlight_off(true)
      log("radio screen-off: re-dark during peek")
      env.overlays.draw_play_overlay()
      return true
    end
    if settings.listen_only or state.radioDark then return true end
    state.radioDark = true
    api.listen_enter()
    return true
  end

  -- AUDIT-10 X1 (device-check redesign): HW mpv only delivers complex `press`
  -- for q, so START uses a tap-only double-tap: in normal radio playback the
  -- first press arms a 0.35 s timer; a second press inside it calls
  -- radio_screen_off() directly; if the timer expires the one press is a tap
  -- (key_handler("q") -> play_previous).  TV / list / dialog / dark wake /
  -- sleep-warn / radioDark (pending, peek, dark) / listen-only act immediately
  -- on every press.  The timer is session-bound (watchSeq): stop/B/sleep/EOF
  -- discards it instead of opening a menu or switching channel.
  function api.start_key_event(e, handle)
    handle = handle or env.key_handler
    if type(handle) ~= "function" then return end
    local s = state.startHold
    local function cancel(t)
      if t and t.timer then pcall(mp.cancel_timer, t.timer); t.timer = nil end
    end
    local normal = state.radioMode and state.playing and not state.stopping
      and not state.listenDark and not state.sleepWarn and not state.radioDark
      and not settings.listen_only
    if not normal then
      if s then cancel(s) end
      state.startHold = nil
      handle("q")
      return
    end
    if s then
      cancel(s); state.startHold = nil
      if s.watchSeq == state.watchSeq then
        api.radio_screen_off()
        return
      end
    end
    local seq = ((s and s.seq) or 0) + 1
    local tap = { timer = nil, watchSeq = state.watchSeq, seq = seq }
    state.startHold = tap
    tap.timer = mp.add_timeout(0.35, function()
      local cur = state.startHold
      if not cur or cur ~= tap or cur.seq ~= seq then return end
      state.startHold = nil; tap.timer = nil
      if not (state.radioMode and state.playing and not state.stopping
        and not state.listenDark and not state.sleepWarn and not state.radioDark
        and not settings.listen_only and state.watchSeq == tap.watchSeq) then return end
      handle("q")
    end)
  end

  -- ---------------------------------------------------------------- sleep timer
  -- AUDIT-3 UX-J: remaining sleep time for the info card and channel banner.
  -- Derived from state.sleepDeadline every draw (no extra timer); hidden when
  -- unset or not playing.
  function api.sleep_remaining_text()
    if not state.playing or not state.sleepDeadline then return nil end
    local remain = state.sleepDeadline - Util.uptime_ms()
    if remain <= 0 then return nil end
    local mins = math.max(1, math.ceil(remain / 60000))
    return string.format("睡眠 %d 分钟", mins)
  end

  -- AUDIT-4 UX-L: during the last minute in listen-only the volume fades from
  -- the current level to 0 in ten steps, one every 6 s.  The fade only changes
  -- mpv's volume property; settings.volume is never touched.  The original
  -- level is restored whenever the fade ends for any reason: extend, stop,
  -- timer fire, leaving listen-only, or the timer being disarmed/re-armed.
  function api.sleep_restore_volume()
    local f = state.sleepFade
    if not f then return end
    state.sleepFade = nil
    pcall(mp.set_property_number, "volume", f.orig)
    log("sleep fade: volume restored to " .. tostring(f.orig))
  end
  function api.sleep_start_fade(seq)
    api.sleep_restore_volume()
    if state.sleepSeq ~= seq then return end
    local cur = mp.get_property_number("volume")
    cur = tonumber(cur) or tonumber(settings.volume) or 0
    cur = math.max(0, math.min(100, math.floor(cur + 0.5)))
    local f = { seq = seq, orig = cur }
    state.sleepFade = f
    log("sleep fade: starting at volume " .. tostring(cur))
    local function fade_step(n)
      if state.sleepFade ~= f or state.sleepSeq ~= seq then return end
      if not state.playing or state.stopping then return end
      local v = math.floor(cur * (10 - n) / 10 + 0.5)
      if n >= 10 then v = 0 end
      pcall(mp.set_property_number, "volume", v)
      log(string.format("sleep fade: volume %d -> %d (step %d/10)", cur, v, n))
      if n < 10 then mp.add_timeout(6.0, function() fade_step(n + 1) end) end
    end
    fade_step(1)
  end

  -- Sleep timer: starts when playback begins from the list (not on zapping or a
  -- line switch); repeated starts replace the previous deadline.  The setting is
  -- the viewing-session length, so the next session counts the full value again.
  -- AUDIT-3 P4: one minute before the end the 即将停止 warning is shown.
  -- AUDIT-4 R1: a key during that warning extends the timer by the chosen length
  -- (it no longer cancels it for good; use 设置 → 播放 → 睡眠定时 → 关).
  -- AUDIT-4 UX-L: in listen-only the warning never wakes the dark screen and the
  -- volume fades over the final minute.  sleep_end=exit quits to EmulationStation;
  -- otherwise playback stops and, in listen-only, the screen stays dark.
  function api.arm_sleep_timer()
    state.sleepSeq = state.sleepSeq + 1
    local seq = state.sleepSeq
    state.sleepDeadline = nil
    state.sleepWarn = false
    api.sleep_restore_volume()
    local mins = tonumber(settings.sleep_timer) or 0
    if mins <= 0 then return end
    state.sleepDeadline = Util.uptime_ms() + mins * 60000
    log("sleep timer armed: " .. tostring(mins) .. " min")
    local warn_after = mins * 60 - 60
    if warn_after > 0 then
      mp.add_timeout(warn_after, function()
        if state.sleepSeq ~= seq then return end
        if not state.playing or state.stopping then return end
        state.sleepWarn = true
        log("sleep timer warning: 1 min left")
        if settings.listen_only then
          -- AUDIT-4 UX-L: no backlight flash in listen-only; fade the volume.
          api.sleep_start_fade(seq)
        elseif state.listenDark then
          api.listen_wake()
        end
        env.overlays.draw_play_overlay()
      end)
    end
    mp.add_timeout(mins * 60, function()
      if state.sleepSeq ~= seq then return end
      state.sleepSeq = state.sleepSeq + 1
      state.sleepDeadline = nil
      state.sleepWarn = false
      api.sleep_restore_volume()
      if not state.playing or state.stopping then return end
      if settings.sleep_end == "exit" then
        log("sleep timer fired: exiting Tern TV")
        state.listenSeq = state.listenSeq + 1
        state.listenPending = false; state.listenDark = false; state.listenPeek = false; state.radioDark = false
        if env.quit_app then env.quit_app("sleep") else
          env.save_settings()
          api.set_backlight_off(false)
          mp.command("quit")
        end
        return
      end
      log("sleep timer fired: stopping playback")
      env.overlays.set_toast("睡眠定时已到，已停止播放")
      if settings.listen_only then
        state.sleepDark = true
        if not api.backlight_off then api.set_backlight_off(true) end
      end
      env.stop_playback()
    end)
  end

  -- ---------------------------------------------------------------- key handling
  -- Keys handled before the normal screen dispatch: waking the dark list after a
  -- sleep stop, extending the one-minute warning (AUDIT-4 R1) and the listen-only
  -- first-press-only wake (AUDIT-4 UX-K).  Returns true when the key is consumed.
  function api.ambient_key(k)
    -- AUDIT-3 P4: after a sleep-timer stop in listen-only the list stays dark
    -- until the user deliberately wakes the screen with any key.
    if state.sleepDark and not state.playing then
      state.sleepDark = false
      api.set_backlight_off(false)
      log("sleep timer: screen woken by key")
      env.render()
      return true
    end
    -- AUDIT-4 R1: a key while the one-minute warning is active EXTENDS the
    -- timer by the chosen sleep_timer length; it never cancels it for good
    -- (设置 → 播放 → 睡眠定时 → 关 is the way to cancel).  The key is consumed;
    -- in listen-only dark it also wakes the screen for the following 5 s peek.
    if state.sleepWarn and state.playing and not state.stopping then
      local mins = tonumber(settings.sleep_timer) or 0
      log("sleep timer extended by key: " .. tostring(k) .. " -> " .. tostring(mins) .. " min")
      -- Re-arm first so sleepWarn is already cleared (and the faded volume is
      -- restored) before waking the screen and showing the extension message.
      api.arm_sleep_timer()
      if state.listenDark then api.listen_wake() end
      if mins > 0 then
        env.overlays.show_play_message("睡眠已延长 " .. tostring(mins) .. " 分钟")
      else
        env.overlays.show_play_message("已关闭睡眠定时")
      end
      return true
    end
    -- AUDIT-4 UX-K: in listen-only with the screen off, the first key press only
    -- wakes the screen for 5 s (banner + hints) and is consumed; presses during
    -- the following peek take the normal path below.  AUDIT-5 S1: key_handler
    -- drops the raw stick keys i/k/j/m while playing before calling this, so a
    -- drifting stick can neither wake this peek nor extend the sleep warning.
    if state.playing and screen_off_enabled() and state.listenDark then
      api.listen_wake()
      return true
    end
    return false
  end

  return api
end

return M
