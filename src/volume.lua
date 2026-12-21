-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV volume + mute (LAUNCH-ABOUT-MUTE.md section 3; AUDIT-11 follow-up ALSA).
--
-- L2 + R2 within 200 ms is the mute chord: the first half already changed the
-- volume, so the second half restores the pre-chord level and toggles mpv's
-- `mute` from the state recorded before the chord.  A single L2/R2 while muted
-- unmutes and then changes the level, like the volume keys on a TV.  Mute is an
-- mpv property only: it is never saved, so every launch starts with sound.
--
-- Volume master: on Tern TV the real hardware master is ALSA's Master control
-- (amixer -c 0, parsed with LC_ALL=C).  The app mirrors it in settings.volume
-- and keeps mpv at 100 so mpv's own volume is not a second attenuator.  The
-- card's softvol floor is only -40 dB, so at Master 0% (true silence) mpv is
-- set to volume 0 as a digital-zero floor; any Master >0 sets mpv back to 100
-- (startup, every volume step and chord restore).  Boot/quit clips use
-- sound_volume() (100 under ALSA, their own 60% scale is applied once) and are
-- gated by is_audible() (fresh ALSA read in ALSA mode); the listen-only sleep
-- fade still moves mpv's volume only (so it starts from 0 when ALSA is 0).
-- TERN_VOLUME_BACKEND:
-- "mpv" forces the legacy mpv-software path (no probe), "alsa" tries ALSA,
-- unset/empty = auto probe at startup.  A failed probe falls back to mpv.
--
-- Loadable on its own: require("volume").new(env).  Call volume_key(k) for the
-- raw volume keys k="v" (L2) and k="b" (R2); change_volume(delta) is the plain
-- step shared by both halves.  No tv.lua code is required beyond those calls
-- and apply_startup() at boot.  Backends may be exercised through env hooks
-- (TERN_ALSA_CARD, TERN_AMIXER); the test harness fakes io.popen.
local M = {}

function M.new(env)
  local state, settings, Config, Util, log = env.state, env.settings, env.Config, env.Util, env.log
  local CHORD_MS = tonumber(env.CHORD_MS or env.chord_ms or Config.VOLUME_CHORD_MS) or 200
  local api = {}
  local last = nil   -- first half of a possible chord: { key, at, volume, muted }

  -- AUDIT-11 follow-up: ALSA Master backend selection.  Read once at module
  -- construction; apply_startup() does the actual probe/sync at boot.
  local requested = tostring(os.getenv("TERN_VOLUME_BACKEND") or ""):lower():match("^%s*(.-)%s*$") or ""
  if requested ~= "mpv" and requested ~= "alsa" then requested = "auto" end
  local backend = "mpv"
  local amixer = tostring(os.getenv("TERN_AMIXER") or "amixer")
  if amixer == "" then amixer = "amixer" end
  local card = tostring(os.getenv("TERN_ALSA_CARD") or "0")
  if card == "" then card = "0" end

  local function now_ms()
    local clock = env.now_ms or env.now
    if type(clock) == "function" then return tonumber(clock()) or 0 end
    return Util.uptime_ms()
  end

  local function clamp(v)
    v = tonumber(v) or 0
    return math.max(0, math.min(100, math.floor(v + 0.5)))
  end

  -- Shell-quote an env-provided command/card.  The default "amixer" and "0"
  -- stay unquoted so the default commands are the familiar
  -- `amixer -c 0 sget Master` / `amixer -c 0 sset Master <v>%`.
  local function shq(s)
    s = tostring(s or "")
    if s ~= "" and s:match("^[%w_%./%-]+$") then return s end
    return "'" .. s:gsub("'", "'\\''") .. "'"
  end
  local amixer_q, card_q = shq(amixer), shq(card)

  -- Run a command for its stdout only; never let a missing/broken tool throw.
  local function run_capture(cmd)
    local ok, handle = pcall(io.popen, cmd, "r")
    if not ok or not handle then return nil end
    local rok, out = pcall(function() return handle:read("*a") or "" end)
    pcall(function() handle:close() end)
    if not rok then return nil end
    return tostring(out)
  end

  -- Parse the first "Front Left: Playback <raw> [<pct>%]" line.  The percent
  -- value is what the OSD and settings mirror; raw is ignored (0..255 vs 0..100
  -- varies by card).  Clamp defensively in case a weird driver reports >100%.
  local function parse_alsa(out)
    if type(out) ~= "string" then return nil end
    local _, pct = out:match("Front Left:%s*Playback%s+([%d%.%-]+)%s*%[(%d+)%%%]")
    local v = tonumber(pct)
    if v == nil then return nil end
    return clamp(v)
  end

  -- LC_ALL=C keeps "Front Left"/"Playback" parseable even on a translated host.
  local function read_alsa()
    return parse_alsa(run_capture("LC_ALL=C " .. amixer_q .. " -c " .. card_q .. " sget Master"))
  end

  -- Write then read back.  A write only counts as successful if the control
  -- really moved to within 1% of the target (covers rounding and broken tools).
  local function write_alsa(target)
    target = clamp(target)
    run_capture("LC_ALL=C " .. amixer_q .. " -c " .. card_q .. " sset Master " .. tostring(target) .. "%")
    local got = read_alsa()
    if got ~= nil and math.abs(got - target) <= 1 then return true, got end
    return false, got
  end

  -- The card softvol at Master 0 is only -40 dB on this hardware, not silence.
  -- ALSA mode therefore uses mpv volume 0 as a digital-zero floor at Master 0%
  -- and returns mpv to 100 for every Master >0.  (mpv mute remains independent.)
  local function sync_mpv_floor(v)
    mp.set_property_number("volume", (tonumber(v) or 0) <= 0 and 0 or 100)
  end

  local function read_volume()
    if backend == "alsa" then
      local v = read_alsa()
      if v ~= nil then return v end
      -- A transient read failure must not leak mpv's fixed 100 into the UI;
      -- the settings mirror is the last known ALSA level.
      return clamp(tonumber(settings.volume) or 0)
    end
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

  local function notify_level(v)
    local msg = "音量 " .. string.format("%d%%", v)
    local show = state.playing or settings.volume_scope == "both"
    if show then
      show_level_osd(v)
      log("play message: " .. msg .. " update=true")
    else
      toast(msg)
    end
  end

  -- AUDIT-11 follow-up: startup sync.  ALSA Master is the single master: mirror
  -- it into settings.volume (no save here) and hold mpv at 100, except Master 0
  -- which uses mpv 0 as the true-silence floor.  Forced mpv or a failed probe
  -- keeps the old mpv-software behavior with settings.volume.
  function api.apply_startup()
    local saved = tonumber(settings.volume) or 0
    if requested == "mpv" then
      backend = "mpv"
      mp.set_property_number("volume", saved)
      return backend
    end
    local v = read_alsa()
    if v ~= nil then
      backend = "alsa"
      settings.volume = v
      sync_mpv_floor(v)
      log("volume master: ALSA Master=" .. tostring(v) .. "% (mpv " .. tostring(v <= 0 and 0 or 100) .. "%)")
      return backend
    end
    backend = "mpv"
    mp.set_property_number("volume", saved)
    log("volume master: ALSA probe failed; using mpv volume=" .. tostring(saved))
    return backend
  end

  function api.backend() return backend end

  -- Boot/quit clips: under ALSA pass 100 so only the hardware master attenuates
  -- (BootSound itself applies its 60% clip scale once); mpv fallback keeps the
  -- old settings.volume argument.  Audibility uses a fresh ALSA read in ALSA
  -- mode, so an external mixer change while running is seen by the boot/quit
  -- gates; in mpv fallback it is the settings mirror as before.
  function api.sound_volume()
    if backend == "alsa" then return 100 end
    return tonumber(settings.volume) or 0
  end

  function api.is_audible()
    if backend == "alsa" then return read_volume() > 0 end
    return (tonumber(settings.volume) or 0) > 0
  end

  -- Plain volume step.  ALSA mode writes Master (never mpv volume); failure
  -- keeps the existing level and does not show a false OSD/save.  mpv mode is
  -- the old add/clamp behavior exactly.
  function api.change_volume(delta)
    delta = tonumber(delta) or 0
    if backend == "alsa" then
      local cur = read_volume()
      local target = clamp(cur + delta)
      local ok, got = write_alsa(target)
      if not ok then
        local detail = got ~= nil and (" (readback " .. tostring(got) .. "%)") or ""
        log("volume master: ALSA sset Master " .. tostring(target) .. "% failed" .. detail .. "; keeping " .. tostring(cur) .. "%")
        return cur
      end
      settings.volume = got
      sync_mpv_floor(got)  -- Master 0 -> mpv 0 true silence; >0 -> mpv 100
      schedule_save()
      notify_level(got)
      return got
    end
    mp.commandv("add", "volume", tostring(delta))
    local v = clamp(mp.get_property_number("volume") or 0)
    mp.set_property_number("volume", v)
    settings.volume = v
    schedule_save()
    notify_level(v)
    return v
  end

  function api.volume_key(k)
    local now = now_ms()
    if last and last.key ~= k and (now - last.at) <= CHORD_MS then
      -- Chord: undo the first half's volume step (ALSA Master in ALSA mode, mpv
      -- in fallback), then toggle `mute` from the state before the chord began.
      if backend == "alsa" then
        local target = clamp(last.volume)
        local ok, got = write_alsa(target)
        if not ok then
          -- A failed restore must not silently turn mute on at the wrong level:
          -- log, consume the chord and leave mute/level untouched.
          log("volume master: ALSA sset Master " .. tostring(target) .. "% failed; keeping " .. tostring(settings.volume) .. "%")
          last = nil
          return "error", clamp(tonumber(settings.volume) or 0)
        end
        settings.volume = got
        sync_mpv_floor(got)
      else
        mp.set_property_number("volume", last.volume)
        settings.volume = last.volume
      end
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
  api.read_volume = read_volume
  api.CHORD_MS = CHORD_MS

  return api
end

return M
