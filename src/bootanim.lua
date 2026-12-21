-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV boot animation controller: mode/migration decisions, five-theme
-- frame ticking, auto-play behind the animation, sound start/abort and reveal.
-- Used by tv.lua's render/key/startup hooks (env callbacks are late-bound).
local M = {}

local SPEED_FACTOR = { fast = 0.5, standard = 1.0, retro = 2.0 }
local BASE_MS = 3000
local CAP_MS = 6000

function M.new(env)
  env = env or {}
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}
  local boot = state.bootanim

  local function get_bool(name)
    local ok, v = pcall(function() return mp.get_property_bool(name) end)
    if ok and v ~= nil then return v and true or false end
    return false
  end
  -- ALSA Master mode: boot clips pass 100 so the hardware master attenuates once
  -- (BootSound scales its own 60% on top); missing helper keeps the old value.
  local function sound_volume()
    local v = env.volume
    if v and type(v.sound_volume) == 'function' then
      local ok, n = pcall(v.sound_volume)
      if ok and tonumber(n) ~= nil then return tonumber(n) end
    end
    return tonumber(settings.volume) or 0
  end
  -- Audibility gate: ALSA mode uses a fresh master read (an external mixer
  -- change while running must silence/un-silence the clip); missing helper or
  -- mpv fallback uses the old settings.volume > 0 condition.
  local function sound_audible()
    local v = env.volume
    if v and type(v.is_audible) == 'function' then
      local ok, a = pcall(v.is_audible)
      if ok and a ~= nil then return a == true end
    end
    return (tonumber(settings.volume) or 0) > 0
  end
  local function today() return os.getenv('TERN_TODAY') or os.date('%Y-%m-%d') end
  local function day_file() return tostring(Config.HOME) .. '/.boot_anim_day' end
  local function read_day() local f = io.open(day_file(), 'r'); if f then local s = f:read('*l') or ''; f:close(); return s end return '' end
  local function write_day()
    if Util and Util.write_atomic then Util.write_atomic(day_file(), today() .. '\n') end
  end

  local function boot_info()
    local ok, bi = pcall(require, 'bootinfo')
    if ok and type(bi) == 'table' and type(bi.read) == 'function' then
      local ok2, v = pcall(bi.read, env, { boot_ms = state.boot_ms })
      if ok2 and type(v) == 'table' then return v end
    end
    return {}
  end

  local function fmt_free(b)
    if not b then return nil end
    local gb = b / (1024 ^ 3)
    return string.format('%.1fG', gb)
  end

  local function resume_and_source()
    local info = boot_info()
    local channels = (env.get_channels and env.get_channels()) or {}
    local all = (env.get_all_channels and env.get_all_channels()) or channels
    local rows = (env.current_rows and env.current_rows()) or {}
    local sel = rows[state.row]
    local selname = (sel and (sel.name or sel.key)) or state.lastKey or ''
    local tabs = (env.get_tabs and env.get_tabs()) or {}
    local tlabel = state.tab or ''
    for _, t in ipairs(tabs) do if t.id == state.tab then tlabel = t.label or t.id; break end end
    if env.ModernUI and env.ModernUI.display_group then tlabel = env.ModernUI.display_group(tlabel) end
    local resume
    if #all == 0 then resume = '等待添加节目源'
    elseif #channels == 0 then resume = '所有线路已隐藏'
    elseif settings.start_mode == 'first' then resume = '从第一个频道开始'
    elseif settings.start_mode == 'auto' then resume = '自动播放 · ' .. tostring(selname)
    else resume = ((tlabel ~= '' and (tlabel .. ' · ') or '') .. tostring(selname)) end
    local src = (env.get_source_name and env.get_source_name()) or Util.basename(Config.PLAYLIST or '')
    return resume, src, info
  end

  local function build_ctx()
    local resume, source, info = resume_and_source()
    local mem_mb = info.mem_total_kb and math.floor(info.mem_total_kb / 1024) or nil
    local hw_on = (os.getenv('TERN_HWDEC_BUNDLE') ~= '0') and settings.hwdec and true or false
    local ff = info.ffmpeg_version and tostring(info.ffmpeg_version):match('^([%w%.%-]+)') or nil
    local mpv = info.mpv_version and tostring(info.mpv_version):match('^([%w%.%-]+)') or nil
    local stack_parts = {}
    if mpv then stack_parts[#stack_parts + 1] = 'mpv ' .. mpv end
    if ff then stack_parts[#stack_parts + 1] = 'FFmpeg ' .. ff end
    if info.luajit then stack_parts[#stack_parts + 1] = tostring(info.luajit) end
    local cpu = info.soc or info.model
    if cpu and info.cores then cpu = tostring(cpu) .. ' · ' .. tostring(info.cores) .. ' cores' end
    local storage
    if info.storage_fs or info.storage_mount then
      storage = tostring(info.storage_fs or '') .. ' ' .. tostring(info.storage_mount or '') .. (fmt_free(info.storage_free_b) and ('  ' .. fmt_free(info.storage_free_b) .. ' free') or '')
    end
    local src_base = source and tostring(source):gsub('%.%w+$', '') or ''
    -- VERSIONING.md: one label for all boot screens: flight version (+dev unless
    -- a matching release VERSION is present) or the legacy "version (build)".
    local vversion, vbuild = info.version or Config.APP_VERSION, info.build or Config.APP_BUILD
    local vlabel = (Util.version_display and Util.version_display(vversion, vbuild, Util.is_dev_build and Util.is_dev_build(Config) or false))
      or tostring(vversion or '')
    return {
      version = vversion, build = vbuild, version_label = vlabel,
      edition = info.edition, model = info.model, soc = info.soc, cpu = cpu,
      mem_kb = info.mem_total_kb, mem_mb = mem_mb, storage = storage, fs = info.storage_fs,
      display = info.display, pad = info.gptokeyb, net = info.network, battery = info.battery,
      hwdec_on = hw_on, hwdec_dos = hw_on and 'RKMPP' or 'OFF', hwdec_txt = hw_on and 'rkmpp-copy' or 'off',
      sources = info.sources, channels = info.channels, groups = info.groups,
      source = src_base, source_name = src, resume = resume, last_run = info.last_run or '',
      t_boot = (tonumber(info.uptime_s) or (Util.uptime_ms() / 1000)), stack = #stack_parts > 0 and table.concat(stack_parts, ' · ') or nil,
      theme_name = Config.THEME_NAMES[settings.theme] or settings.theme,
    }
  end

  local function sound_allowed(kind)
    local m = settings.boot_sound or 'off'
    return m == 'both' or (kind == 'boot' and m == 'boot') or (kind == 'quit' and m == 'quit')
  end

  function api.want_boot()
    if os.getenv('TERN_SPLASH_MS') == '0' then return 'off' end
    local mode = settings.boot_anim or 'anim'
    if mode ~= 'anim' and mode ~= 'simple' then return 'off' end
    if mode == 'anim' and settings.boot_freq == 'daily' and read_day() == today() then return 'simple' end
    return mode
  end

  function api.active()
    boot = state.bootanim
    return boot ~= nil and boot.active == true
  end
  function api.elapsed_ms()
    boot = state.bootanim
    if not boot then return 0 end
    return math.max(0, Util.uptime_ms() - (boot.started or Util.uptime_ms()))
  end

  local tick
  local function stop_sound()
    boot = state.bootanim
    if boot and boot.sound_handle then
      if env.BootSound and env.BootSound.abort then env.BootSound.abort(boot.sound_handle) end
      boot.sound_handle = nil
    end
  end

  function api.finish(reason)
    boot = state.bootanim
    if not boot or not boot.active then return end
    local elapsed_log = api.elapsed_ms()
    boot.active = false
    stop_sound()
    if boot.mute_touched then
      pcall(function() mp.set_property_bool('mute', boot.prev_mute and true or false) end)
    end
    state.bootanim = nil
    state.splash = false
    log('bootanim: reveal (' .. tostring(reason or 'end') .. ', ' .. tostring(math.floor(elapsed_log)) .. 'ms)')
    if env.render then env.render() end
    if env.after_reveal then env.after_reveal() end
  end

  function api.skip() api.finish('skip') end

  function api.key(k)
    boot = state.bootanim
    if not boot or not boot.active then return false end
    local elapsed = api.elapsed_ms() / (boot.speed_factor or 1)
    if boot.theme == 'dos386' and boot.mode == 'anim' and k == 'z' and elapsed < 1500 then
      api.finish('setup')
      if env.boot_setup then env.boot_setup() end
      return true
    end
    api.finish('key')
    return true
  end

  function api.draw()
    boot = state.bootanim
    if not boot or not boot.active then return false end
    local elapsed = api.elapsed_ms()
    local scaled = elapsed / (boot.speed_factor or 1)
    local ctx = boot.ctx or build_ctx()
    if boot.theme == 'modern' then
      local lines
      if boot.mode == 'simple' then
        local remain = math.max(0, math.ceil(((boot.duration or 0) - elapsed) / 1000))
        ctx.splash_ms = boot.duration or 0
        lines = env.BootModern.simple_lines(ctx, scaled, remain)
      else
        lines = env.BootModern.boot_lines(ctx, scaled)
      end
      if env.bitmap_remove then env.bitmap_remove() end
      local ov = env.ov
      if not ov then return false end
      ov.data = table.concat(lines, '\n')
      local ok, err = pcall(function() ov:update() end)
      if not ok then log('boot animation overlay update error: ' .. tostring(err)); api.finish('error'); return false end
      return true
    end
    local ok, c = pcall(env.BootSeq.draw_boot, boot.theme, ctx, scaled, {})
    if not ok or not c then log('boot animation frame error: ' .. tostring(c)); api.finish('error'); return false end
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then log('boot animation present failed: ' .. tostring(perr)); api.finish('error'); return false end
    if env.on_bitmap_presented then env.on_bitmap_presented() end
    return true
  end

  tick = function()
    boot = state.bootanim
    if not boot or not boot.active then return end
    local elapsed = api.elapsed_ms()
    local scaled = elapsed / (boot.speed_factor or 1)
    local limit = boot.duration or BASE_MS
    local done = elapsed >= limit
    if boot.mode == 'anim' and boot.auto then
      if elapsed >= CAP_MS then done = true
      elseif done and not (state.loaded and state.playing) and state.playing and not state.fail then done = false end
    end
    if done then api.finish('end'); return end
    if not api.draw() then return end
    mp.add_timeout(0.08, tick)
  end

  function api.start(mode, opts)
    opts = opts or {}
    if state.bootanim and state.bootanim.active then return false end
    mode = mode or 'anim'
    local theme = settings.theme
    local speed = settings.boot_speed or 'standard'
    local sf = SPEED_FACTOR[speed] or 1
    local duration
    if mode == 'simple' then
      local env_ms = tonumber(os.getenv('TERN_SPLASH_MS'))
      duration = env_ms or ((tonumber(settings.splash_seconds) or 1) * 1000)
      duration = math.max(0, duration)
    else
      duration = BASE_MS * sf
    end
    local auto = (opts.auto ~= false) and (settings.start_mode == 'auto') and (not opts.replay)
    boot = { active = true, mode = mode, theme = theme, speed = speed, speed_factor = sf,
      started = Util.uptime_ms(), duration = duration, auto = auto, replay = opts.replay and true or false,
      prev_mute = get_bool('mute'), mute_touched = false, sound_handle = nil }
    boot.ctx = build_ctx()
    state.bootanim = boot
    state.splash = true
    if auto then
      boot.mute_touched = true
      pcall(function() mp.set_property_bool('mute', true) end)
    end
    if mode == 'anim' and not opts.replay then write_day() end
    if mode == 'anim' and sound_allowed('boot') and not boot.prev_mute and sound_audible() and env.BootSound then
      local sound_started = Util.uptime_ms()
      local ok, handle = pcall(env.BootSound.play, 'boot', theme, speed, {
        volume = sound_volume(), log = log, detach = false,
        on_done = function(ok2, result, err)
          local b = state.bootanim
          if b and b.active and not ok2 and (Util.uptime_ms() - sound_started) <= 300 then
            log('boot sound failed: ' .. tostring(err or (result and result.stderr) or 'rc'))
          end
        end,
      })
      if ok and handle then boot.sound_handle = handle end
    end
    mp.add_timeout(0.08, tick)
    return true
  end

  function api.after_first_frame()
    boot = state.bootanim
    if not boot or not boot.active then return end
    if boot.mode == 'anim' and boot.auto and not boot.auto_started then
      boot.auto_started = true
      if env.start_auto_play then env.start_auto_play() end
    end
  end

  function api.on_playback_restart()
    boot = state.bootanim
    if not boot or not boot.active then return end
    if boot.mode == 'anim' and api.elapsed_ms() >= (boot.duration or BASE_MS) then api.finish('loaded') end
  end

  function api.replay()
    if state.bootanim and state.bootanim.active then return false end
    if state.goodbye then return false end
    local ok = api.start('anim', { replay = true, auto = false })
    if ok and env.render then env.render() end
    return ok
  end

  function api.ctx() return build_ctx() end
  return api
end

return M
