-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV volume + mute (LAUNCH-ABOUT-MUTE.md section 3).
--
-- L2 + R2 within 200 ms is the mute chord: the first half already changed the
-- volume, so the second half restores the pre-chord level and toggles mpv's
-- `mute` from the state recorded before the chord.  A single L2/R2 while muted
-- unmutes and then changes the level, like the volume keys on a TV.  Mute is an
-- mpv property only: it is never saved, so every launch starts with sound.
--
-- Loadable on its own: require("volume").new(env).  Call volume_key(k) for the
-- raw volume keys k="v" (L2) and k="b" (R2); change_volume(delta) is the plain
-- step shared by both halves.  No tv.lua code is required beyond those calls.
local M = {}

function M.new(env)
  local state, settings, Config, Util, log = env.state, env.settings, env.Config, env.Util, env.log
  local CHORD_MS = tonumber(env.CHORD_MS or env.chord_ms or Config.VOLUME_CHORD_MS) or 200
  local api = {}
  local last = nil   -- first half of a possible chord: { key, at, volume, muted }

  local function now_ms()
    local clock = env.now_ms or env.now
    if type(clock) == "function" then return tonumber(clock()) or 0 end
    return Util.uptime_ms()
  end

  local function clamp(v)
    v = tonumber(v) or 0
    return math.max(0, math.min(100, math.floor(v + 0.5)))
  end

  local function read_volume()
    local v = tonumber(mp.get_property_number("volume"))
    if v == nil then v = tonumber(settings.volume) or 0 end
    return clamp(v)
  end

  local function read_muted()
    local ok, m = pcall(mp.get_property_bool, "mute")
    return ok and m == true
  end

  local function overlays() return env.overlays or env.Overlays end

  -- Same 2 s debounce contract as the old local change_volume in tv.lua:
  -- state.volumeSaveSeq + mp.add_timeout + the late-bound env.save_settings.
  local function schedule_save()
    state.volumeSaveSeq = (tonumber(state.volumeSaveSeq) or 0) + 1
    local seq = state.volumeSaveSeq
    mp.add_timeout(2.0, function()
      if state.volumeSaveSeq == seq and type(env.save_settings) == "function" then env.save_settings() end
    end)
  end

  local function toast(msg)
    if type(env.toast) == "function" then env.toast(msg); return end
    local o = overlays()
    if o and type(o.toast) == "function" then o.toast(msg) end
  end

  local function show_level_osd(v)
    local o = overlays()
    if o and type(o.show_volume_osd) == "function" then o.show_volume_osd(v) end
  end

  local function show_mute_osd()
    local o = overlays()
    if o and type(o.show_mute_osd) == "function" then
      o.show_mute_osd()
    elseif type(env.show_volume_osd) == "function" then
      env.show_volume_osd(0)
    end
  end

  -- Plain volume step (the old tv.lua change_volume, unchanged semantics).
  function api.change_volume(delta)
    delta = tonumber(delta) or 0
    mp.commandv("add", "volume", tostring(delta))
    local v = clamp(mp.get_property_number("volume") or 0)
    mp.set_property_number("volume", v)
    settings.volume = v
    schedule_save()
    local msg = "音量 " .. string.format("%d%%", v)
    local show = state.playing or settings.volume_scope == "both"
    if show then
      show_level_osd(v)
      log("play message: " .. msg .. " update=true")
    else
      toast(msg)
    end
    return v
  end

  function api.volume_key(k)
    local now = now_ms()
    if last and last.key ~= k and (now - last.at) <= CHORD_MS then
      -- Chord: undo the first half's volume step, then toggle `mute` from the
      -- state that existed before the chord started.
      mp.set_property_number("volume", last.volume)
      settings.volume = last.volume
      mp.set_property_bool("mute", not last.muted)
      last = nil
      schedule_save()
      local muted = read_muted()
      if muted then show_mute_osd() else show_level_osd(settings.volume) end
      log("mute: " .. (muted and "on" or "off"))
      return "mute", muted
    end
    last = { key = k, at = now, volume = read_volume(), muted = read_muted() }
    if read_muted() then mp.set_property_bool("mute", false) end
    local v = api.change_volume(k == "v" and -5 or 5)
    return "volume", v
  end

  function api.is_muted() return read_muted() end
  function api.last_chord()
    if not last then return nil end
    return { key = last.key, at = last.at, volume = last.volume, muted = last.muted }
  end
  function api.reset_chord() last = nil end
  function api.set_muted(on) mp.set_property_bool("mute", on == true); return read_muted() end
  api.CHORD_MS = CHORD_MS

  return api
end

return M
