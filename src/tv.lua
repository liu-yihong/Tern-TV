-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV — mpv-hosted Lua live-TV UI (modern ASS + retro bitmap renderers).
-- Entry point: list ↔ playback, with settings, line picker, dialogs, five themes,
-- source switching/updating, add-source and logs. Hardware decode is opt-in.
-- AUDIT-4 R2: configuration lives in config.lua, pure/file helpers in util.lua
-- and the power, line-check, search, auto-update and overlay features in their
-- own modules under src/.  This chunk only wires them and holds the screens.
package.path = (os.getenv("TERN_APP_DIR") or os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv") .. "/src/?.lua;" .. package.path

local Config = require("config")
local Util = require("util")
local HiddenLines = require("hiddenlines")
local Links = require("linksources")

-- N13: keep one append handle instead of opening the log once per line.
-- Every line is flushed immediately so crash logs and tests see it at once.
local log = Util.make_log(Config.HOME)
Util.trim_log(Config.HOME)
-- ARM64 stability workaround (uiux12). LuaJIT on ARM64 has had JIT miscompiles
-- that surface as impossible Lua type errors (a numeric local reported as a
-- string/function) and, rarely, crashes. The hardware-decode bundle (mpv 0.42)
-- embeds the old LuaJIT 2.1.0-beta3; stock mpv embeds 2.1.2. For the old
-- bundle only, disable JIT for the tv.lua render entry points (and their
-- nested functions) below while leaving Canvas/bitmap loops JIT-compiled:
-- startup render stayed ~40 ms and stop-to-list ~110 ms (vs 50 ms full JIT)
-- on the NGP45HT; global jit.off() made startup render ~370 ms.
-- Reference: LuaJIT ARM64 LDP/STP fusion bug, PR #1075, and Kong's report
-- "Troubleshooting an Intermittent Failure in CI Tests on ARM64".
local status = {}
if jit and jit.arch == "arm64" and jit.version == "LuaJIT 2.1.0-beta3" then
  status.jit_off = true
  status.jit_version = tostring(jit.version or "")
end

local sourceName = Util.basename(Config.PLAYLIST)

local function source_file(path)
  local info = {}
  local utils = nil
  local ok = pcall(function() utils = require("mp.utils") end)
  if not ok and type(mp) == "table" and type(mp.utils) == "table" then utils = mp.utils end
  if utils and utils.file_info then
    local ok2, got = pcall(utils.file_info, path)
    if ok2 and type(got) == "table" then info = got end
  end
  return { name = Util.basename(path), file = path, real = path,
    mtime = info.mtime or 0, size = info.size or 0 }
end

local data = require("data").new({ log = log, getCwd = function() return Config.HOME end, CACHE_VERSION = Config.CACHE_VERSION, SKIP_GROUP_MARK = "更新时间" })
local lib = require("library").new({ log = log, getCwd = function() return Config.HOME end, sanitizeLine = data.sanitizeLine })
lib.loadFavorites(); lib.loadRecents()
local U = require("ui")
local Bitmap = nil
do local ok, mod = pcall(require, "bitmap"); if ok then Bitmap = mod else log("bitmap module unavailable: " .. tostring(mod)) end end
local Mascot = nil
do local ok, mod = pcall(require, "mascot"); if ok then Mascot = mod else log("mascot module unavailable: " .. tostring(mod)) end end
local bitmap_present = false
local function bitmap_remove()
  if bitmap_present then pcall(mp.commandv, "overlay-remove", Config.BITMAP_ID); bitmap_present = false end
end

local function load_channels_from(sf, force)
  if not force then
    local ok, cached = pcall(data.loadCache, sf)
    if ok and cached then return cached end
    if not ok then log("cache read failed: " .. tostring(cached)) end
  end
  local f = io.open(sf.file, "r")
  if not f then return nil, "missing" end
  local content = f:read("*a"); f:close()
  local ok, parsed = pcall(data.parsePlaylist, content or "")
  if not ok then
    log("playlist parse failed: " .. tostring(parsed))
    return nil, "parse"
  end
  if type(parsed) ~= "table" then return nil, "parse" end
  pcall(data.saveCache, sf, parsed)
  log("loaded playlist " .. sf.file .. " (" .. #parsed .. " channels)")
  return parsed
end

local channels, boot_error = {}, nil
-- AUDIT-5 F1: allChannels is the raw parsed source; channels is the visible
-- list every row/picker/failover lookup indexes into. Hidden-line records live
-- in their own file (hidden_lines.txt), so playlist updates and reset-defaults
-- never erase them.
local allChannels = {}
do
  local sf = source_file(Config.PLAYLIST)
  local boot_channels, boot_result = load_channels_from(sf, false)
  if boot_channels then
    allChannels = boot_channels
  else
    if boot_result == "parse" then boot_error = "节目源解析失败，请检查文件或更换节目源"
    elseif boot_result ~= "missing" then boot_error = "无法读取节目源，请检查文件或更换节目源" end
    if boot_result ~= "missing" then log("playlist load error: " .. tostring(boot_result))
    else log("playlist not found: " .. Config.PLAYLIST) end
  end
end
local hiddenLines = HiddenLines.load(Config.HIDDEN_LINES_PATH)
channels = HiddenLines.filter(allChannels, hiddenLines)
local allRows = lib.buildRows(channels, false)
local tabs = lib.tabs(allRows)
local state = { tab = tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id), row = 1, top = 1,
  playing = false, stopping = false, playRow = nil, lineIdx = 1, toast = nil, toastSeq = 0,
  picker = nil, tried = nil, loaded = false, watchSeq = 0, entryId = nil,
  buffering = false, bufferSeq = 0, retrySameLine = false, loadError = boot_error,
  lastKey = nil, tabPicker = nil, sourceUpdate = nil, playList = nil, playListIndex = nil,
  bufferTimerSeq = 0, volumeSaveSeq = 0, sourceAddSeq = 0,
  firstRun = nil, sourceDraft = nil, sourceShortcut = 1, bufferStarted = nil, bufferingVisible = false,
  bufferGiveUpAt = nil, bufferAnchor = nil,
  zapPending = nil, zapStarting = false, zapSeq = 0, zapAt = 0, zapBurst = false,
  menu = nil, settings = nil, sourcePicker = nil, about = nil, settingsMsg = nil,
  confirm = nil, fail = nil, splash = false, splashStarted = 0, splashMs = 0, groups = nil, auto_start = false,
  banner = nil, playMsg = nil, bannerSeq = 0, playMsgSeq = 0,
  paused = false, connecting = nil, connectingSeq = 0, volumeOsd = nil, volumeSeq = 0,
  help = false, help_pending = false, logView = nil, sourceAdd = nil,
  stats = false, statsData = nil, lastRow = nil, prevPlay = nil, sleepSeq = 0, sleepDeadline = nil,
  listenSeq = 0, listenPending = false, listenDark = false, listenPeek = false, radioDark = false, startHold = nil,
  sleepWarn = false, sleepDark = false, sleepFade = nil,
  autoUpdateSeq = 0, updateBusy = false, autoReloadPending = false,
  search = nil, lineCheck = nil, lineCheckSeq = 0, lineTimes = {}, lineTimesDisk = nil,
  searchLast = "", searchLastPath = Config.HOME .. "/search_last.txt", radioMode = Util.is_radio_source(Config.PLAYLIST) }

local function currentRows() return lib.filterRows(allRows, state.tab) end
local ov = mp.create_osd_overlay("ass-events")
ov.res_x = Config.W; ov.res_y = Config.H; ov.z = 10
local vol_ov = mp.create_osd_overlay("ass-events")
vol_ov.res_x = Config.W; vol_ov.res_y = Config.H; vol_ov.z = 12
local settings = { theme = "modern", timeout = 20, goodlines = true, show_numbers = true, row_mode = "channel", scanlines = false, splash = true, splash_seconds = 1, splash_detail = true, hide_groups = "", start_mode = "resume", channel_banner = true, play_hints = "on", volume_scope = "play", auto_failover = true, aspect = "keep", bitrate = 0, decode = "quality", play_info = "off", hwdec = false, sleep_timer = 0, auto_update = false, volume_level = false, listen_only = false, sleep_end = "stop", app_update_check = true, boot_anim = "anim", boot_speed = "standard", boot_freq = "always", quit_anim = true, boot_sound = "off", volume = 80, source = "" }
local saw_splash, saw_splash_detail, saw_splash_seconds, saw_boot_anim = false, false, false, false
do
  local f = io.open(Config.SETTINGS_PATH, "r")
  if f then
    for line in (f:read("*a") or ""):gmatch("[^\r\n]+") do
      local k, v = line:match("^([^=]+)=(.*)$")
      if k == "theme" then settings.theme = v
      elseif k == "volume" then settings.volume = tonumber(v) or settings.volume
      elseif k == "source" then settings.source = v
      elseif k == "timeout" then settings.timeout = tonumber(v) or settings.timeout
      elseif k == "goodlines" then settings.goodlines = (v == "1" or v == "true")
      elseif k == "show_numbers" then settings.show_numbers = (v == "1" or v == "true")
      elseif k == "row_mode" then settings.row_mode = v
      elseif k == "scanlines" then settings.scanlines = (v == "1" or v == "true")
      elseif k == "splash" then settings.splash = (v == "1" or v == "true"); saw_splash = true
      elseif k == "splash_seconds" then settings.splash_seconds = tonumber(v) or settings.splash_seconds; saw_splash_seconds = true
      elseif k == "splash_detail" then settings.splash_detail = (v == "1" or v == "true"); saw_splash_detail = true
      elseif k == "boot_anim" then settings.boot_anim = v; saw_boot_anim = true
      elseif k == "boot_speed" then settings.boot_speed = v
      elseif k == "boot_freq" then settings.boot_freq = v
      elseif k == "quit_anim" then settings.quit_anim = (v == "1" or v == "true")
      elseif k == "boot_sound" then settings.boot_sound = v
      elseif k == "hide_groups" then settings.hide_groups = v
      elseif k == "start_mode" then settings.start_mode = v
      elseif k == "channel_banner" then settings.channel_banner = (v == "1" or v == "true")
      elseif k == "volume_scope" then settings.volume_scope = v
      elseif k == "play_hints" then settings.play_hints = (v == "off") and "off" or "on"
      elseif k == "auto_failover" then settings.auto_failover = (v == "1" or v == "true")
      elseif k == "aspect" then settings.aspect = v
      elseif k == "bitrate" then settings.bitrate = tonumber(v) or 0
      elseif k == "decode" then settings.decode = v
      elseif k == "play_info" then settings.play_info = (v == "on") and "on" or "off"
      elseif k == "hwdec" then settings.hwdec = (v == "1" or v == "true")
      elseif k == "sleep_timer" then settings.sleep_timer = tonumber(v) or 0
      elseif k == "auto_update" then settings.auto_update = (v == "1" or v == "true")
      elseif k == "volume_level" then settings.volume_level = (v == "1" or v == "true")
      elseif k == "listen_only" then settings.listen_only = (v == "1" or v == "true")
      elseif k == "app_update_check" then settings.app_update_check = (v == "1" or v == "true")
      elseif k == "sleep_end" then settings.sleep_end = v end
    end
    f:close()
  end
end
if os.getenv("TERN_TIMEOUT") then settings.timeout = tonumber(os.getenv("TERN_TIMEOUT")) or settings.timeout end
if not Config.THEMES[settings.theme] then settings.theme = "modern" end
if settings.row_mode ~= "line" then settings.row_mode = "channel" end
if settings.start_mode ~= "resume" and settings.start_mode ~= "auto" and settings.start_mode ~= "first" then settings.start_mode = "resume" end
if settings.volume_scope ~= "play" and settings.volume_scope ~= "both" then settings.volume_scope = "play" end
if settings.play_hints ~= "on" and settings.play_hints ~= "off" then settings.play_hints = "on" end
if settings.aspect ~= "keep" and settings.aspect ~= "panscan" and settings.aspect ~= "stretch" then settings.aspect = "keep" end
if settings.bitrate ~= 0 and settings.bitrate ~= 1000000 and settings.bitrate ~= 2500000 and settings.bitrate ~= 5000000 then settings.bitrate = 0 end
if settings.decode ~= "quality" and settings.decode ~= "smooth" then settings.decode = "quality" end
if settings.play_info ~= "on" and settings.play_info ~= "off" then settings.play_info = "off" end
if settings.hwdec ~= true then settings.hwdec = false end
-- AUDIT-5 F2: the launcher always exports TERN_HWDEC_BUNDLE=1/0. Only an
-- explicit "0" (lean zip / gate3a-mpv missing) disables hardware decode in the UI.
local HWDEC_BUNDLE_ABSENT = (os.getenv("TERN_HWDEC_BUNDLE") == "0")
local EDITION_LABEL = HWDEC_BUNDLE_ABSENT and "精简版" or "完整版"
require("bootconfig").apply(settings, { boot_anim = saw_boot_anim, splash = saw_splash, splash_detail = saw_splash_detail, splash_seconds = saw_splash_seconds })
local render, SettingsKit, ModernUI, SelfUpdate, BootAnim, Quit, BootSeq, BootSound, BootModern, Volume, MemTrim

-- AUDIT-4 R2: shared context for the feature modules.  Tables are shared;
-- callbacks are attached after their definitions below (late-bound via Ctx).
-- Each module lives in its own file and is require()-able on its own.
local Ctx = {
  state = state, settings = settings, U = U, Mascot = Mascot, Bitmap = Bitmap,
  Config = Config, Util = Util, log = log, ov = ov, vol_ov = vol_ov,
  get_channels = function() return channels end,
  get_rows = function() return allRows end,
  get_tabs = function() return tabs end,
  get_all_channels = function() return allChannels end,
  get_hidden_lines = function() return hiddenLines end,
  get_source_name = function() return sourceName end, is_radio = function() return state.radioMode == true end,
  current_rows = currentRows,
  on_bitmap_presented = function()
    bitmap_present = true
    pcall(function() ov:remove() end)
  end,
}
local Power = require("power").new(Ctx)
local LineCheck = require("linecheck").new(Ctx)
local Search = require("search").new(Ctx)
local AutoUpdate = require("autoupdate").new(Ctx)
local Overlays = require("overlays").new(Ctx)
Ctx.power = Power
Ctx.overlays = Overlays
Power.init_backlight()
LineCheck.load_times()
Search.load_last()

-- Backwards-compatible state.* entry points.  The implementations now live in
-- the feature modules; keeping the old names on the shared state table means
-- existing callers and tests (reached through the src/testapi.lua interface)
-- work unchanged.
state.line_probeable = LineCheck.probeable
state.save_line_times = LineCheck.save_times
state.line_time_for = LineCheck.time_for
state.line_time_text = LineCheck.time_text
state.fastest_line_index = LineCheck.fastest_line_index
state.line_order = LineCheck.line_order
state.url_host = LineCheck.url_host
state.start_line_check = LineCheck.start
state.find_channels = Search.find_channels
state.open_search = Search.open
state.remember_search = Search.remember
state.forget_search = Search.forget
state.search_key = Search.key
state.listen_warn_text = Config.LISTEN_WARN_TEXT
state.listen_wake = Power.listen_wake; state.radio_screen_off = Power.radio_screen_off
state.listen_enter = Power.listen_enter
state.listen_leave = Power.listen_leave
state.sleep_remaining_text = Power.sleep_remaining_text
state.sleep_restore_volume = Power.sleep_restore_volume
state.sleep_start_fade = Power.sleep_start_fade
state.arm_sleep_timer = Power.arm_sleep_timer
state.ambient_key = Power.ambient_key
state.clock_battery_text = Power.clock_battery_text

local function group_names()
  local out, seen = {}, {}
  for _, r in ipairs(lib.buildRows(channels, false)) do
    local g = r.group or "未分组"
    if not seen[g] then seen[g] = true; out[#out + 1] = g end
  end
  return out
end
-- UX10: visible groups keep their order; hidden groups move to the end.
local function ordered_group_names()
  local hs = Util.hidden_set(settings.hide_groups)
  local vis, hid = {}, {}
  for _, g in ipairs(group_names()) do
    if hs[g] then hid[#hid + 1] = g else vis[#vis + 1] = g end
  end
  for _, g in ipairs(hid) do vis[#vis + 1] = g end
  return vis
end
local function filter_hidden(rows)
  local hs = Util.hidden_set(settings.hide_groups)
  if not next(hs) then return rows end
  local out = {}
  for _, r in ipairs(rows) do if not hs[r.group or "未分组"] then out[#out + 1] = r end end
  return out
end
local function rebuild_row_mode()
  local oldtab = state.tab
  allRows = filter_hidden(lib.buildRows(channels, settings.row_mode == "line"))
  tabs = lib.tabs(allRows)
  local found = false
  for _, t in ipairs(tabs) do if t.id == oldtab then found = true; break end end
  state.tab = found and oldtab or (tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id))
  state.row = 1; state.top = 1
end
local function save_settings()
  local lines = {
    "theme=" .. tostring(settings.theme), "timeout=" .. tostring(settings.timeout),
    "goodlines=" .. (settings.goodlines and "1" or "0"), "show_numbers=" .. (settings.show_numbers and "1" or "0"),
    "row_mode=" .. tostring(settings.row_mode), "scanlines=" .. (settings.scanlines and "1" or "0"),
    "splash=" .. (settings.splash and "1" or "0"), "splash_seconds=" .. tostring(settings.splash_seconds or 1),
    "splash_detail=" .. (settings.splash_detail and "1" or "0"), "hide_groups=" .. tostring(settings.hide_groups or ""),
    "start_mode=" .. tostring(settings.start_mode or "resume"), "channel_banner=" .. (settings.channel_banner and "1" or "0"),
    "play_hints=" .. tostring(settings.play_hints or "on"), "volume_scope=" .. tostring(settings.volume_scope or "play"),
    "auto_failover=" .. (settings.auto_failover and "1" or "0"), "aspect=" .. tostring(settings.aspect or "keep"),
    "bitrate=" .. tostring(settings.bitrate or 0), "decode=" .. tostring(settings.decode or "quality"),
    "play_info=" .. tostring(settings.play_info or "off"), "hwdec=" .. (settings.hwdec and "1" or "0"),
    "sleep_timer=" .. tostring(tonumber(settings.sleep_timer) or 0),
    "auto_update=" .. (settings.auto_update and "1" or "0"),
    "volume_level=" .. (settings.volume_level and "1" or "0"),
    "listen_only=" .. (settings.listen_only and "1" or "0"),
    "app_update_check=" .. (settings.app_update_check and "1" or "0"),
    "sleep_end=" .. tostring(settings.sleep_end or "stop"),
    "boot_anim=" .. tostring(settings.boot_anim or "anim"), "boot_speed=" .. tostring(settings.boot_speed or "standard"),
    "boot_freq=" .. tostring(settings.boot_freq or "always"), "quit_anim=" .. (settings.quit_anim and "1" or "0"),
    "boot_sound=" .. tostring(settings.boot_sound or "off"),
    "volume=" .. tostring(settings.volume), "source=" .. tostring(settings.source or ""),
  }
  return Util.write_atomic(Config.SETTINGS_PATH, table.concat(lines, "\n") .. "\n")
end
-- Modern-theme ASS chrome: flat ASS vector shapes behind the existing text.
-- Retro themes have their bitmap frames; this is only for settings.theme == modern.
local goodlines = {}
local goodlines_disk = nil
do
  local f = io.open(Config.GOOD_PATH, "r")
  if f then
    local raw = f:read("*a") or ""
    goodlines_disk = raw
    for line in raw:gmatch("[^\r\n]+") do
      local k, u = line:match("^([^\t]+)\t(.+)$")
      if k and u and k ~= "" then goodlines[k] = u end
    end
    f:close()
  end
end
local function save_goodlines()
  local lines = {}
  for k, u in pairs(goodlines) do lines[#lines + 1] = k .. "\t" .. u end
  table.sort(lines)
  local content = table.concat(lines, "\n") .. (#lines > 0 and "\n" or "")
  -- N13: every playback-restart calls this; do not rewrite an unchanged file.
  if content == goodlines_disk then return end
  if Util.write_atomic(Config.GOOD_PATH, content) then goodlines_disk = content end
end
-- AUDIT-5 F1: a remembered line that is already hidden must not linger in
-- goodlines.txt (e.g. a record written by hand or a crash between the files).
do
  local dirty = false
  for k, g in pairs(goodlines) do
    if HiddenLines.is_hidden(hiddenLines, k, g) then
      goodlines[k] = nil; dirty = true
      log("goodline removed (line is hidden): " .. tostring(k))
    end
  end
  if dirty then save_goodlines() end
end
local function goodline_index(row)
  if not settings.goodlines then return nil end
  if not row then return nil end
  local u = goodlines[row.key]; if not u then return nil end
  for i, ci in ipairs(row.lines) do
    local c = channels[ci]
    if c and c.url == u then return i end
  end
  return nil
end
-- AUDIT-5 F1: the line-picker title counts the channel's raw source lines and
-- names how many are hidden: visible 9 + hidden 1 -> "10 条线路 · 已隐藏 1".
local function picker_line_title(pr)
  local n = #((pr and pr.lines) or {})
  local total = (pr and HiddenLines.count_all(allChannels, pr.key)) or n
  if total < n then total = n end
  local text = tostring(total) .. (state.radioMode and " 个地址" or " 条线路")
  local hidden = total - n
  if hidden > 0 then text = text .. " · 已隐藏 " .. tostring(hidden) end
  return text
end
-- Restore-list row label: channel display name + host, e.g. CCTV-5 · 112.30.73.119.
local function hidden_line_label(entry)
  local name
  for _, c in ipairs(allChannels) do
    if HiddenLines.key_of(c) == entry.key then name = c.name or c.key; break end
  end
  name = ModernUI.display_name(name or entry.key or "")
  return name .. " · " .. LineCheck.url_host(entry.url or "")
end
-- UX-A: search is the first START-menu item (START, A).  This one table drives
-- both the modern list and the retro bitmap menu; menu_key dispatches by label
-- so reordering cannot silently change what A activates.

local function list_sources()
  local list, seen = {}, {}
  local p = io.popen("ls -1 \"" .. Config.TV_DIR .. "\"/*.m3u \"" .. Config.TV_DIR .. "\"/*.m3u8 \"" .. Config.TV_DIR .. "\"/*.txt 2>/dev/null")
  if p then
    for line in p:lines() do
      line = line:gsub("\r", "")
      if line ~= "" and not seen[line] and not line:match("tern%-diagnostics%-[^/]*%.txt$") then seen[line] = true; list[#list + 1] = line end  -- diagnostics .txt is not a source
    end
    p:close()
  end
  -- After the last source is removed Config.PLAYLIST is cleared to ""; do not
  -- add an empty entry to the picker (AUDIT-5 S2).
  if Config.PLAYLIST ~= "" and not seen[Config.PLAYLIST] then list[#list + 1] = Config.PLAYLIST end
  return list
end

local function load_source(path, force)
  local nsf = source_file(path)
  local ok, c, reason = pcall(load_channels_from, nsf, force)
  if not ok or not c then
    if not ok then reason = "parse" end
    log("source load failed: " .. tostring(path) .. " reason=" .. tostring(reason) .. " error=" .. tostring(c))
    if reason == "missing" then return false end
    -- A malformed playlist must not lock the app: fall back to an empty list
    -- and show the parse error (audit F3).
    sourceName = Util.basename(path); state.radioMode = Util.is_radio_source(path); Config.PLAYLIST = path
    allChannels = {}; channels = {}; allRows = {}; tabs = lib.tabs({})
    state.tab = tabs[1] and tabs[1].id or "fav"; state.row = 1; state.top = 1
    state.loadError = "节目源解析失败，请更换节目源"
    return true
  end
  sourceName = Util.basename(path); state.radioMode = Util.is_radio_source(path); Config.PLAYLIST = path
  allChannels = c or {}
  channels = HiddenLines.filter(allChannels, hiddenLines)
  state.loadError = nil
  allRows = filter_hidden(lib.buildRows(channels, settings.row_mode == "line"))
  tabs = lib.tabs(allRows)
  state.tab = tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id)
  state.row = 1; state.top = 1
  settings.source = path; save_settings()
  log("source switched: " .. path .. " (" .. #channels .. " channels)")
  return true
end

local function clamp_view(rows)
  local n = #rows
  if n == 0 then state.row = 1; state.top = 1; return end
  if state.row < 1 then state.row = 1 elseif state.row > n then state.row = n end
  local show = Config.THEMES[settings.theme] and Config.SHOW or 13
  local maxtop = math.max(1, n - show + 1)
  if state.top < 1 then state.top = 1 elseif state.top > maxtop then state.top = maxtop end
  if state.row < state.top then state.top = state.row
  elseif state.row > state.top + show - 1 then state.top = state.row - show + 1 end
end

-- AUDIT-5 F1: the hidden set changed -> re-derive the visible channels from
-- the raw source, rebuild every row/tab, and keep the list selection if the
-- channel is still there.  All rows (list, pickers, failover) use `channels`.
local function rebuild_after_hidden_change()
  local focus = state.capture_list_focus and state.capture_list_focus() or nil
  channels = HiddenLines.filter(allChannels, hiddenLines)
  allRows = filter_hidden(lib.buildRows(channels, settings.row_mode == "line"))
  tabs = lib.tabs(allRows)
  local oldtab = (focus and focus.tab) or state.tab
  local found = false
  for _, t in ipairs(tabs) do if t.id == oldtab then found = true; break end end
  state.tab = found and oldtab or (tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id))
  state.row = 1; state.top = 1
  local ok = false
  if focus and state.restore_list_focus then ok = state.restore_list_focus(focus) end
  if not ok and focus then state.row = math.min(focus.row or 1, math.max(1, #currentRows())); state.top = focus.top or 1 end
  clamp_view(currentRows())
end

local function read_resume()
  local f = io.open(Config.HOME .. "/resume.txt", "r")
  if not f then return nil end
  local raw = f:read("*a") or ""; f:close()
  local r = {}
  for line in raw:gmatch("[^\r\n]+") do
    local k, v = line:match("^([%w_]+)=(.*)$")
    if k == "key" then r.key = v
    elseif k == "group" then r.group = v
    elseif not k and not r.url then r.url = line end
  end
  return r
end

local function save_resume(ch, row)
  if not ch then return end
  local key = row and row.key or data.sanitizeLine(ch.key or ch.name or "")
  local group = row and row.group or ch.group or "未分组"
  local content = data.sanitizeLine(ch.url or "") .. "\nkey=" .. data.sanitizeLine(key) .. "\ngroup=" .. data.sanitizeLine(group) .. "\n"
  if content ~= state.resumeContent then
    if Util.write_atomic(Config.HOME .. "/resume.txt", content) then state.resumeContent = content end
  end
  state.lastKey = key
  log("resume saved: " .. tostring(row and row.name or ch.name or ""))
end

local function resume_apply()
  local r = read_resume()
  if not r then return end
  if r.key and r.key ~= "" then state.lastKey = r.key end
  local idx
  if r.url and r.url ~= "" then
    for i, c in ipairs(channels) do if c.url == r.url then idx = i; break end end
  end
  if not idx and r.key and r.key ~= "" then
    -- Addresses rotate; fall back to key + group, then key alone (audit F11).
    for i, c in ipairs(channels) do
      if data.sanitizeLine(c.key or c.name or "") == r.key and (not r.group or r.group == "" or (c.group or "未分组") == r.group) then idx = i; break end
    end
    if not idx then
      for i, c in ipairs(channels) do if data.sanitizeLine(c.key or c.name or "") == r.key then idx = i; break end end
    end
    if idx then log("resume URL rotated; matched key/group: " .. tostring(r.key)) end
  end
  if not idx then log("resume channel not found in current source"); return end
  local c = channels[idx]
  if not state.lastKey then state.lastKey = data.sanitizeLine(c.key or c.name or "") end
  local row = lib.rowAtChannel(allRows, idx, r.group)
  if not row then log("resume row not found"); return end
  local hasTab = false
  for _, t in ipairs(tabs) do if t.id == row.group then hasTab = true; break end end
  if not hasTab then log("resume tab not found: " .. tostring(row.group)); return end
  state.tab = row.group
  local rows = currentRows()
  state.row = 1; state.top = 1; state.lineIdx = 1
  for i, rr in ipairs(rows) do
    local has = false
    for _, ci in ipairs(rr.lines) do if ci == idx then has = true; break end end
    if has then state.row = i; break end
  end
  for i, ci in ipairs(row.lines) do if ci == idx then state.lineIdx = i; break end end
  clamp_view(rows)
  log("resumed selection: tab=" .. tostring(state.tab) .. " row=" .. tostring(state.row) .. " " .. tostring(row.name or ""))
end

SettingsKit = (function()
local SETTINGS_TAB_ORDER = { "play", "list", "appearance", "maint" }
local SETTINGS_TAB_NAMES = { play = "播放", list = "列表", appearance = "外观", maint = "维护" }
local SLEEP_END_ORDER = { "stop", "exit" }
local SLEEP_END_NAMES = { stop = "停止播放", exit = "退出 Tern TV" }

local function settings_rows(tab)
  local rows = {}
  local function add(id, label, value, desc, action)
    rows[#rows + 1] = { id = id, label = label, value = value, desc = desc, action = action or false }
  end
  if tab == "play" then
    add("auto_failover", "自动换线", settings.auto_failover and "开" or "关", "线路打不开或缓冲超时后，自动尝试下一条线路。")
    add("timeout", "连接超时", tostring(settings.timeout) .. " 秒", "连接等待超过这个时间会换到下一条线路。")
    add("aspect", "画面比例", Config.ASPECT_NAMES[settings.aspect] or "原始（留黑边）", "原始保留完整画面；填满裁切会放大到无黑边。")
    add("bitrate", "码率上限", Config.BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限", "限制多码率 HLS 的最大带宽；单码率源不受影响。")
    add("decode", "卡顿时降低画质", Config.DECODE_NAMES[settings.decode] or "关", "关：不跳过；开：跳过部分画面解码运算，适合卡顿设备。")
    -- AUDIT-5 F2: in a lean zip (no gate3a-mpv bundle) the hardware-decode row
    -- stays in place but is dimmed/unavailable; the saved setting is untouched.
    if HWDEC_BUNDLE_ABSENT then
      add("hwdec", "硬件解码（实验）", "不可用", "精简版不含硬件解码组件；需要时请安装完整版。")
      rows[#rows].dim = true
    else
      add("hwdec", "硬件解码（实验）", settings.hwdec and "开" or "关", "重启后生效；当前解码：" .. Overlays.decoder_label() .. "。")
    end
    add("sleep_timer", "睡眠定时", Config.SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] or "关", "开始播放后计时，到点自动停止；每次从列表播放重新计时。")
    add("volume_level", "音量均衡", settings.volume_level and "开" or "关", "平衡不同频道的音量（mpv dynaudnorm）。")
    add("listen_only", "只听模式", settings.listen_only and "开" or "关", "只听声音：关闭视频并熄灭屏幕，按 B 停止恢复。")
    add("sleep_end", "睡眠结束后", SLEEP_END_NAMES[settings.sleep_end] or "停止播放", "到点停止或退出；退出会回到 ES 并亮屏。")
    -- UX-R: keep the row and its position/behaviour, but mark it muted while the
    -- sleep timer is off; the note is appended to the row label by both renderers.
    if (tonumber(settings.sleep_timer) or 0) == 0 then
      local r = rows[#rows]
      r.dim = true
      r.note = "（需开启睡眠定时）"
    end
  elseif tab == "list" then
    add("row_mode", "列表模式", settings.row_mode == "line" and "每条线路一行" or "每频道一行", "每条线路一行时，同一频道的线路会分别列出。")
    add("show_numbers", "显示序号", settings.show_numbers and "开" or "关", "在频道前显示当前列表的序号。")
    add("hide_groups", "隐藏分组", Util.hidden_count(settings.hide_groups) > 0 and (tostring(Util.hidden_count(settings.hide_groups)) .. " 组") or "无", "选择不想在分组切换里看到的分组。", true)
    add("start_mode", "启动时", Config.START_MODE_NAMES[settings.start_mode] or settings.start_mode, "选择启动后回到上次频道、直接播放，还是从第一个频道开始。")
    add("goodlines", "记忆可用线路", settings.goodlines and "开" or "关", "播放成功后记住该频道优先使用的线路。")
  elseif tab == "appearance" then
    add("theme", "主题", Config.THEME_NAMES[settings.theme] or tostring(settings.theme), "切换现代或复古界面；复古主题使用像素字体。")
    if Config.THEMES[settings.theme] then
      add("scanlines", "扫描线", settings.scanlines and "开" or "关", "在复古画面上叠加扫描线效果。")
    end
    add("boot_anim", "启动画面", Config.BOOT_ANIM_NAMES[settings.boot_anim] or "开机动画", "启动时播放主题开机动画；简洁为原启动画面。")
    if settings.boot_anim == "anim" then
      add("boot_speed", "开机动画速度", Config.BOOT_SPEED_NAMES[settings.boot_speed] or "标准", "开机动画速度：快 / 标准 / 怀旧。")
      add("boot_freq", "开机动画频率", Config.BOOT_FREQ_NAMES[settings.boot_freq] or "每次", "开机动画频率：每次或每天第一次。")
    elseif settings.boot_anim == "simple" then
      add("splash_seconds", "启动画面时长", Config.SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or "1 秒", "启动画面停留的时间；按任意键可以立即进入，无需等待。")
      add("splash_detail", "启动画面详情", settings.splash_detail and "开" or "关", "在启动画面显示读取设置、节目源、频道和恢复步骤。")
    end
    add("quit_anim", "退出动画", settings.quit_anim and "开" or "关", "退出时播放主题告别动画。")
    add("boot_sound", "开关机音效", Config.BOOT_SOUND_NAMES[settings.boot_sound] or "关", "开关机音效：仅在本主题动画播放时发声。")
    if settings.boot_anim == "off" and not settings.quit_anim then
      rows[#rows].dim = true
      rows[#rows].note = "（需先开启动画）"
    end
    add("channel_banner", "频道名牌", settings.channel_banner and "开" or "关", "切换频道时在左上角短暂显示频道名和线路。")
    add("play_hints", "操作提示", Config.HINT_MODE_NAMES[settings.play_hints] or "开", "播放时在底部显示按钮提示；SELECT 也会控制它。")
    add("play_info", "播放信息", settings.play_info == "on" and "开" or "关", "播放时显示实时画面、码率和缓冲信息。")
    add("volume_scope", "音量显示", Config.VOLUME_SCOPE_NAMES[settings.volume_scope] or "仅播放", "选择只在播放时还是列表里也显示音量条。")
  else
    add("clear_goodlines", state.radioMode and "清除记忆地址" or "清除记忆线路", "执行", state.radioMode and "下次播放会从第 1 个地址开始。" or "下次播放会从第 1 条线路开始。", true)
    add("view_logs", "查看运行日志", "执行", "查看应用和启动器的最近日志。", true)
    add("reset_defaults", "恢复默认设置", "执行", "收藏和播放记录会保留。", true)
    add("auto_update", "自动更新节目源", settings.auto_update and "开" or "关", "开启后最多每 6 小时自动更新全部节目源；失败保留原内容。")
    add("hidden_lines", state.radioMode and "已隐藏地址" or "已隐藏线路", tostring(#hiddenLines) .. (state.radioMode and " 个" or " 条"), state.radioMode and "查看并恢复已隐藏的地址。" or "查看并恢复已隐藏的线路。", true)
    -- In-app app updates (selfupdate.lua): appended after the original five rows so
    -- existing maintenance indices/press counts stay stable.
    local update_val = (SelfUpdate and SelfUpdate.check_value) and SelfUpdate.check_value() or "检查"
    add("check_update", "检查新版本", update_val, "从 GitHub 发布页检查 Tern TV 新版本。", true)
    add("app_update_check", "自动检查新版本", settings.app_update_check and "开" or "关", "每天最多检查一次，只下载你确认的更新。")
    local older = (SelfUpdate and SelfUpdate.older_copy) and SelfUpdate.older_copy() or nil
    if older then add("rollback_update", "回退到上一版本", older, "当前版本将不再自动启动，重启后使用上一版本。", true) end
  end
  return rows
end

local function settings_change(id, dir)
  -- AUDIT-5 F2: a lean zip has no hardware-decode bundle. ←/→ (and A) show
  -- why it is unavailable and return without saving or changing settings.hwdec,
  -- so installing a full zip later restores the previous choice.
  if id == "hwdec" and HWDEC_BUNDLE_ABSENT then
    state.settingsMsg = "精简版不支持硬件解码"
    return false
  end
  local changed = true
  if id == "auto_failover" then settings.auto_failover = not settings.auto_failover; state.settingsMsg = "自动换线: " .. (settings.auto_failover and "开" or "关")
  elseif id == "timeout" then settings.timeout = Util.settings_cycle(Config.TIMEOUT_VALUES, settings.timeout, dir); state.settingsMsg = "连接超时: " .. tostring(settings.timeout) .. " 秒"
  elseif id == "aspect" then settings.aspect = Util.settings_cycle(Config.ASPECT_ORDER, settings.aspect, dir); state.settingsMsg = "画面比例: " .. (Config.ASPECT_NAMES[settings.aspect] or settings.aspect)
    elseif id == "bitrate" then settings.bitrate = Util.settings_cycle(Config.BITRATE_ORDER, settings.bitrate, dir); state.settingsMsg = "码率上限: " .. (Config.BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限")
  elseif id == "decode" then settings.decode = Util.settings_cycle(Config.DECODE_ORDER, settings.decode, dir); state.settingsMsg = "卡顿时降低画质: " .. (Config.DECODE_NAMES[settings.decode] or "关")
  elseif id == "hwdec" then settings.hwdec = not settings.hwdec; state.settingsMsg = "硬件解码: " .. (settings.hwdec and "开" or "关") .. "（重新打开 Tern TV 后生效）"; log("hardware decode setting: " .. (settings.hwdec and "on" or "off") .. " (restart required)")
  elseif id == "row_mode" then settings.row_mode = (settings.row_mode == "line") and "channel" or "line"; rebuild_row_mode(); state.settingsMsg = "列表模式: " .. ((settings.row_mode == "line") and "每条线路一行" or "每频道一行")
  elseif id == "show_numbers" then settings.show_numbers = not settings.show_numbers; state.settingsMsg = "显示序号: " .. (settings.show_numbers and "开" or "关")
  elseif id == "start_mode" then settings.start_mode = Util.settings_cycle(Config.START_MODE_ORDER, settings.start_mode, dir); state.settingsMsg = "启动时: " .. tostring(Config.START_MODE_NAMES[settings.start_mode]) .. "（重启生效）"
  elseif id == "goodlines" then settings.goodlines = not settings.goodlines; state.settingsMsg = "记忆可用线路: " .. (settings.goodlines and "开" or "关")
  elseif id == "theme" then settings.theme = Util.settings_cycle(Config.THEME_ORDER, settings.theme, dir); state.settingsMsg = "主题: " .. tostring(Config.THEME_NAMES[settings.theme])
  elseif id == "scanlines" then settings.scanlines = not settings.scanlines; state.settingsMsg = "扫描线: " .. (settings.scanlines and "开" or "关")
  elseif id == "boot_anim" then settings.boot_anim = Util.settings_cycle(Config.BOOT_ANIM_ORDER, settings.boot_anim, dir); settings.splash = settings.boot_anim ~= "off"; state.settingsMsg = "启动画面: " .. tostring(Config.BOOT_ANIM_NAMES[settings.boot_anim] or settings.boot_anim)
  elseif id == "boot_speed" then settings.boot_speed = Util.settings_cycle(Config.BOOT_SPEED_ORDER, settings.boot_speed, dir); state.settingsMsg = "开机动画速度: " .. tostring(Config.BOOT_SPEED_NAMES[settings.boot_speed])
  elseif id == "boot_freq" then settings.boot_freq = Util.settings_cycle(Config.BOOT_FREQ_ORDER, settings.boot_freq, dir); state.settingsMsg = "开机动画频率: " .. tostring(Config.BOOT_FREQ_NAMES[settings.boot_freq])
  elseif id == "quit_anim" then settings.quit_anim = not settings.quit_anim; state.settingsMsg = "退出动画: " .. (settings.quit_anim and "开" or "关")
  elseif id == "boot_sound" then settings.boot_sound = Util.settings_cycle(Config.BOOT_SOUND_ORDER, settings.boot_sound, dir); state.settingsMsg = "开关机音效: " .. tostring(Config.BOOT_SOUND_NAMES[settings.boot_sound])
  elseif id == "splash" then settings.splash = not settings.splash; settings.boot_anim = settings.splash and ((settings.splash_detail == false) and "simple" or "anim") or "off"; state.settingsMsg = "启动画面: " .. (settings.splash and "开" or "关")
  elseif id == "splash_seconds" then settings.splash_seconds = Util.settings_cycle(Config.SPLASH_SECONDS_ORDER, settings.splash_seconds, dir); state.settingsMsg = "启动画面时长: " .. (Config.SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or tostring(settings.splash_seconds) .. " 秒")
  elseif id == "splash_detail" then settings.splash_detail = not settings.splash_detail; state.settingsMsg = "启动画面详情: " .. (settings.splash_detail and "开" or "关")
  elseif id == "channel_banner" then settings.channel_banner = not settings.channel_banner; state.settingsMsg = "频道名牌: " .. (settings.channel_banner and "开" or "关")
  elseif id == "play_hints" then settings.play_hints = Util.settings_cycle(Config.HINT_MODE_ORDER, settings.play_hints, dir); state.settingsMsg = "操作提示: " .. tostring(Config.HINT_MODE_NAMES[settings.play_hints])
  elseif id == "play_info" then settings.play_info = (settings.play_info == "on") and "off" or "on"; state.settingsMsg = "播放信息: " .. (settings.play_info == "on" and "开" or "关")
  elseif id == "volume_scope" then settings.volume_scope = Util.settings_cycle(Config.VOLUME_SCOPE_ORDER, settings.volume_scope, dir); state.settingsMsg = "音量显示: " .. tostring(Config.VOLUME_SCOPE_NAMES[settings.volume_scope])
  elseif id == "sleep_timer" then settings.sleep_timer = Util.settings_cycle(Config.SLEEP_TIMER_ORDER, tonumber(settings.sleep_timer) or 0, dir); state.settingsMsg = "睡眠定时: " .. tostring(Config.SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] or "关") .. (tonumber(settings.sleep_timer) ~= 0 and "（开始播放后计时）" or "")
  elseif id == "auto_update" then settings.auto_update = not settings.auto_update; state.settingsMsg = "自动更新节目源: " .. (settings.auto_update and "开（最多每 6 小时一次）" or "关")
  elseif id == "app_update_check" then settings.app_update_check = not settings.app_update_check; state.settingsMsg = "自动检查新版本: " .. (settings.app_update_check and "开（每天最多一次）" or "关")
  elseif id == "volume_level" then settings.volume_level = not settings.volume_level; state.settingsMsg = "音量均衡: " .. (settings.volume_level and "开" or "关")
  elseif id == "listen_only" then settings.listen_only = not settings.listen_only; state.settingsMsg = "只听模式: " .. (settings.listen_only and "开（下次播放生效）" or "关")
  elseif id == "sleep_end" then settings.sleep_end = Util.settings_cycle(SLEEP_END_ORDER, settings.sleep_end, dir); state.settingsMsg = "睡眠结束后: " .. tostring(SLEEP_END_NAMES[settings.sleep_end] or "停止播放")
  else changed = false end
  if not changed then return false end
  save_settings(); log("setting changed")
  if id == "auto_update" and settings.auto_update and AutoUpdate.run then AutoUpdate.run() end
  return true
end

return { order = SETTINGS_TAB_ORDER, names = SETTINGS_TAB_NAMES, rows = settings_rows, change = settings_change }
end)()

-- AUDIT-5 follow-up: renderer modules receive the shared context through Ctx.
-- Every field below is assigned before the first render; the late-bound Ctx
-- assignments near the end of the chunk only repeat equivalent callbacks.
Ctx.lib = lib
Ctx.Power = Power
Ctx.LineCheck = LineCheck
Ctx.Search = Search
Ctx.SettingsKit = SettingsKit
Ctx.Overlays = Overlays
Ctx.EDITION_LABEL = EDITION_LABEL
Ctx.clamp_view = clamp_view
Ctx.goodline_index = goodline_index
Ctx.hidden_line_label = hidden_line_label
Ctx.picker_line_title = picker_line_title
Ctx.list_sources = list_sources
Ctx.source_file = source_file
Ctx.data = data
Ctx.bitmap_remove = bitmap_remove

-- AUDIT-5 follow-up: modern list/modal rendering lives in src/modernview.lua.
ModernUI = require("modernview").new(Ctx)
Ctx.ModernUI = ModernUI

-- AUDIT-5 follow-up: retro bitmap screens live in src/retroview.lua.
local draw_bitmap_volume, draw_bitmap_list, draw_bitmap_modal, draw_bitmap_splash
do
  local retroview = require("retroview").new(Ctx)
  draw_bitmap_volume = retroview.draw_bitmap_volume
  draw_bitmap_list = retroview.draw_bitmap_list
  draw_bitmap_modal = retroview.draw_bitmap_modal
  draw_bitmap_splash = retroview.draw_bitmap_splash
end

render = function()
  if state.goodbye and Quit and Quit.draw_goodbye() then return end
  if state.bootanim and BootAnim and BootAnim.draw() then return end
  if state.playing then
    bitmap_remove()
    pcall(function() ov:remove() end)
    return
  end
  if state.splash and Bitmap and Config.THEMES[settings.theme] then
    if draw_bitmap_splash() then return end
  end
  if Bitmap and Config.THEMES[settings.theme] then
    if ((state.selfUpdate and state.selfUpdate.dialog) or state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.hiddenLines or state.logView or state.sourceAdd or state.search or state.tabPicker) then
      if draw_bitmap_modal() then return end
    elseif draw_bitmap_list() then
      return
    end
  end
  if not Config.THEMES[settings.theme] then ModernUI.render(); return end
  -- N8: if a retro bitmap renderer fails, fall back to the modern renderer
  -- instead of the removed pre-redesign ASS screens.  Remove ALL stale
  -- overlays and playback-overlay state first: an old amber bitmap/ASS frame
  -- left under/over the modern list looked like a mixed theme.
  pcall(function() ov:remove() end)
  pcall(mp.commandv, "overlay-remove", Config.BITMAP_ID)
  bitmap_present = false
  state.stats = false; state.statsData = nil; state.help = false
  state.banner = nil; state.playMsg = nil
  if jit and jit.flush then pcall(jit.flush) end
  if not state.bitmap_fallback_logged then
    state.bitmap_fallback_logged = true
    log("retro bitmap render unavailable; falling back to modern renderer (overlays cleared)")
  end
  ModernUI.render()
end

-- AUDIT-4 R2: the overlay/status-card implementation lives in src/overlays.lua.
-- AUDIT-5 S3: these wrappers are locals; tests reach them through the harness
-- interface (src/testapi.lua, registered near the end of this chunk).
Ctx.render = render
local function overlay_style(...) return Overlays.overlay_style(...) end
local function add_overlay_box(...) return Overlays.add_overlay_box(...) end
local function play_help_text(...) return Overlays.play_help_text(...) end
local function draw_play_stats(...) return Overlays.draw_play_stats(...) end
local function draw_modern_overlay() return Overlays.draw_modern_overlay() end
local function draw_play_overlay()
  if not state.playing then return end
  return Overlays.draw_play_overlay()
end
local function toggle_play_info() return Overlays.toggle_play_info() end
local function show_channel_banner() return Overlays.show_channel_banner() end
local function toggle_play_help() return Overlays.toggle_play_help() end
local function draw_modern_volume_osd() return Overlays.draw_modern_volume_osd() end
local function draw_volume_osd() return Overlays.draw_volume_osd() end
local function show_volume_osd(v) return Overlays.show_volume_osd(v) end

local function move_row(d)
  local rows = currentRows(); local n = #rows
  if n == 0 then return end
  state.row = ((state.row - 1 + d) % n) + 1
  render()
end

local function page_move(dir)
  local rows = currentRows(); local n = #rows
  if n == 0 then return end
  -- 13 is the modern channel-list window (UI-UX.md §5.1); SHOW is the retro 15.
  local show = Config.THEMES[settings.theme] and Config.SHOW or 13
  state.row = math.max(1, math.min(n, state.row + dir * show))
  clamp_view(rows); render()
end

local function switch_tab(dir)
  if #tabs == 0 then return end
  local idx = 1
  for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
  idx = ((idx - 1 + dir) % #tabs) + 1
  state.tab = tabs[idx].id
  state.row = 1; state.top = 1
  log("tab " .. tostring(state.tab))
  render()
end

local function toggle_fav()
  local r
  if state.playing then r = state.playRow else r = currentRows()[state.row] end
  if not r then return end
  local now = lib.toggleFavorite(r.key)
  local msg = (now and "已收藏 " or "已取消收藏 ") .. ModernUI.display_name(r.name or r.key or "")
  if state.playing then Overlays.show_play_message(msg); return end
  local rows2 = currentRows(); clamp_view(rows2); render()
  Overlays.toast(msg)
end

-- Apply per-channel HTTP metadata parsed from #EXTVLCOPT / #EXTHTTP. Old TVLive
-- passed --user-agent (default Mozilla/5.0) and optional --referrer to mpv; Tern now
-- sets the equivalent mpv options before each loadfile.
local function apply_http_options(ch)
  local ua = ch and ch.ua or ""
  if ua == "" then ua = Config.DEFAULT_USER_AGENT end
  local ok, err = pcall(mp.set_property, "user-agent", ua)
  if not ok then log("set user-agent failed: " .. tostring(err)) end
  local ref = ch and ch.ref or ""
  local ok2, err2 = pcall(mp.set_property, "referrer", ref)
  if not ok2 then log("set referrer failed: " .. tostring(err2)) end
  log("http options: custom_ua=" .. tostring(ch ~= nil and (ch.ua or "") ~= "") .. " custom_ref=" .. tostring(ref ~= ""))
end

local function apply_playback_options()
  local ok1, e1 = pcall(mp.set_property_bool, "keepaspect", settings.aspect ~= "stretch")
  local ok2, e2 = pcall(mp.set_property_number, "panscan", (settings.aspect == "panscan") and 1.0 or 0.0)
  local bitrate = tonumber(settings.bitrate) or 0
  local ok3, e3 = pcall(mp.set_property, "hls-bitrate", bitrate > 0 and tostring(bitrate) or "max")
  local ok4, e4 = pcall(mp.set_property, "vd-lavc-skiploopfilter", settings.decode == "smooth" and "nonref" or "default")
  local ok5, e5 = pcall(mp.set_property, "af", settings.volume_level and "dynaudnorm" or "")
  local listen = state.playing and (settings.listen_only or state.radioDark == true)
  local ok6, e6 = pcall(mp.set_property, "vid", (listen or state.radioMode == true) and "no" or "auto")
  if not ok1 then log("set keepaspect failed: " .. tostring(e1)) end
  if not ok2 then log("set panscan failed: " .. tostring(e2)) end
  if not ok3 then log("set hls-bitrate failed: " .. tostring(e3)) end
  if not ok4 then log("set vd-lavc-skiploopfilter failed: " .. tostring(e4)) end
  if not ok5 then log("set af failed: " .. tostring(e5)) end
  if not ok6 then log("set vid failed: " .. tostring(e6)) end
  if listen then
    Power.listen_enter()
  else
    Power.listen_leave()
    if not state.sleepDark then Power.set_backlight_off(false) end
  end
  log(string.format("playback options: aspect=%s bitrate=%s decode=%s failover=%s volume_level=%s listen_only=%s", tostring(settings.aspect), bitrate > 0 and tostring(bitrate) or "max", tostring(settings.decode), settings.auto_failover and "on" or "off", settings.volume_level and "on" or "off", (state.playing and settings.listen_only) and "on" or "off"))
end

local play_line, try_next_line

local function failure_reason_text(reason)
  if reason == "timeout" then return "连接超时（无响应）" end
  if reason == "eof" then return "直播流中断" end
  if reason == "stall" then return "缓冲超时" end
  if reason == "error" then return "连接失败" end
  return "播放失败"
end

local function failover_message(reason, prev, li, total)
  local from = tonumber(prev) or 1
  if reason == "timeout" then return string.format("线路 %d 没有响应，正在换到线路 %d", from, li) end
  if reason == "error" then return string.format("线路 %d 无法打开，正在换到线路 %d", from, li) end
  if reason == "stall" then return string.format("线路 %d 缓冲超时，正在换到线路 %d", from, li) end
  if reason == "eof" then return string.format("线路 %d 播放中断，正在换到线路 %d", from, li) end
  return string.format("线路 %d 播放失败，正在换到线路 %d", from, li)
end

local function fail_list(msg, reason)
  local row = state.playRow
  state.playing = false; state.stopping = false; state.loaded = false
  if Quit then Quit.watch_stop() end
  state.sleepSeq = state.sleepSeq + 1
  state.sleepDeadline = nil
  state.sleepWarn = false
  Power.sleep_restore_volume()
  state.playRow = nil; state.tried = nil; state.watchSeq = state.watchSeq + 1
  state.entryId = nil
  state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
  state.zapPending = nil; state.zapStarting = false
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.bufferGiveUpAt = nil; state.bufferAnchor = nil
  state.banner = nil; state.playMsg = nil; state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.help = false; state.help_pending = false
  apply_playback_options()
  local name = row and (ModernUI.display_name(row.name or row.key or "") ) or "频道"
  local n = row and #(row.lines or {}) or 0
  local title = name .. " 暂时无法播放"
  local lines, hint = {}, "如果多个频道都打不开，请到“节目源”更新。"
  local why_ok = (reason == "timeout" or reason == "error" or reason == "stall")
  local why = (reason == "timeout" and "没有响应") or (reason == "error" and "无法打开") or (reason == "stall" and "缓冲超时") or "没有响应"
  if n <= 0 then
    lines = { "没有可用的线路。" }
  elseif not settings.auto_failover then
    lines = { string.format("线路 %d %s。", tonumber(state.lineIdx) or 1, why), "自动换线已关闭。" }
  elseif n == 1 then
    lines = { string.format("这一条线路%s。", why), "可能是网络不稳定，或这个节目源已失效。" }
  else
    lines = { string.format("%d 条线路%s。", n, (reason == "error" and "都无法打开" or "都没有响应")), "可能是网络不稳定，或这个节目源已失效。" }
  end
  state.fail = { row = row, msg = msg or "播放失败", title = title, lines = lines, hint = hint, reason = reason, index = 1 }
  render(); if MemTrim then MemTrim.schedule() end
end

try_next_line = function(reason)
  if not settings.auto_failover then
    log("auto-failover disabled reason=" .. tostring(reason))
    fail_list("播放失败：" .. failure_reason_text(reason), reason)
    return false
  end
  local row = state.playRow
  if not row then fail_list("播放失败：" .. failure_reason_text(reason), reason); return false end
  local prevLine = state.lineIdx
  local ci = row.lines[state.lineIdx]
  local fch = ci and channels[ci]
  if fch and goodlines[row.key] == fch.url then
    goodlines[row.key] = nil; save_goodlines()
    log("goodline removed after failure: " .. tostring(row.key))
  end
  local tried = state.tried or {}
  state.tried = tried
  for li = 1, #row.lines do
    if not tried[li] then
      tried[li] = true
      log("failover next line " .. tostring(li) .. " reason=" .. tostring(reason))
      play_line(row, li)
      Overlays.show_play_message(failover_message(reason, prevLine, li, #row.lines))
      return true
    end
  end
  fail_list("所有线路均无法播放（" .. failure_reason_text(reason) .. "）", reason)
  return false
end

play_line = function(row, li, isSameLineRetry)
  local ci = row.lines[li]; local ch = ci and channels[ci]
  if not ch then fail_list("没有可用线路", "error"); return end
  local was_playing = state.playing
  if Quit and not was_playing then Quit.watch_start() end
  state.lineIdx = li; state.playRow = row
  state.playing = true; state.stopping = false; state.loaded = false
  state.retrySameLine = isSameLineRetry and true or false
  state.watchSeq = state.watchSeq + 1
  local seq = state.watchSeq
  -- Clear the previous entry id before loading: any end-file for the old entry
  -- is then ignored while the new start-file supplies the matching id (F5).
  state.entryId = nil
  state.banner = nil; state.playMsg = nil
  state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.bufferGiveUpAt = nil; state.bufferAnchor = nil
  if not was_playing then state.stats = (settings.play_info == "on") end
  state.statsData = nil
  state.paused = false
  state.connectingSeq = state.connectingSeq + 1
  local cseq = state.connectingSeq
  -- UX-H: the zap timer sets zapStarting just before play_row: keep the pending
  -- banner/cover for this load until the connecting card is allowed to show.
  local zap_load = state.zapStarting == true
  state.zapStarting = false
  state.connecting = { name = ModernUI.display_name(row.name or row.key or ""), tick = 0, seq = cseq, started = Util.uptime_ms(), visible = false, li = li, count = #row.lines, zap = zap_load, zapSeq = zap_load and state.zapSeq or nil }
  if not zap_load then state.zapPending = nil end
  mp.set_property_bool("pause", false)
  state.bench_play = Util.uptime_ms()
  log("play " .. tostring(row.name) .. " line " .. tostring(li) .. "/" .. tostring(row.count) .. " " .. tostring(ch.url))
  apply_http_options(ch)
  apply_playback_options()
  mp.commandv("loadfile", ch.url, "replace")
  mp.add_timeout(settings.timeout, function()
    if state.playing and not state.stopping and not state.loaded and state.watchSeq == seq then
      log("watchdog timeout line " .. tostring(li) .. " after " .. tostring(settings.timeout) .. "s")
      state.watchSeq = state.watchSeq + 1
      mp.command("stop")
      try_next_line("timeout")
    end
  end)
  render()
  draw_play_overlay()
  -- UI-UX.md §5.4: don't flash the connecting card for channels that open fast.
  mp.add_timeout(0.3, function()
    if state.playing and not state.stopping and state.connecting and state.connecting.seq == cseq then
      state.connecting.visible = true
      -- UX-H: the card now shows the channel name; drop the pending zap banner.
      if state.connecting.zap and state.connecting.zapSeq == state.zapSeq then state.zapPending = nil end
      draw_play_overlay()
    end
  end)
  local function tick_connect()
    if state.playing and state.connecting and state.connecting.seq == cseq then
      state.connecting.tick = state.connecting.tick + 1
      draw_play_overlay()
      mp.add_timeout(1.0, tick_connect)
    end
  end
  mp.add_timeout(1.0, tick_connect)
  -- Flap the glide loader at ~10 fps while the connecting card is visible.
  local function loader_tick()
    if state.playing and not state.stopping and state.connecting and state.connecting.seq == cseq then
      if state.connecting.visible then draw_play_overlay() end
      mp.add_timeout(0.10, loader_tick)
    end
  end
  mp.add_timeout(0.10, loader_tick)
end

local function play_row(row, idx, keepList, forcedLi)
  if not row then return end
  local was_playing = state.playing
  local listRow = row
  local logical = row
  if settings.row_mode == "line" and lib.logicalRow then
    logical = lib.logicalRow(allRows, row) or row
  end
  -- Previous-channel toggle: remember the channel being left.  state.playRow is
  -- the channel on screen (or the pending one); after a stop it is nil, so fall
  -- back to the last successfully loaded channel.  Line/failover switches call
  -- play_line directly and never overwrite this.
  local leaving = state.playRow or state.lastRow
  if leaving and leaving.key ~= logical.key then
    state.prevPlay = { key = leaving.key, group = leaving.group }
  end
  if not keepList then
    state.playList = currentRows()
    state.playListIndex = idx or state.row
  elseif idx then
    state.playListIndex = idx
  end
  state.playRow = logical; state.row = idx or state.row
  state.tried = {}
  local li = forcedLi
  if not li then
    if row.perLine and row.first then
      for i, ci in ipairs(logical.lines) do if ci == row.first then li = i; break end end
    end
    li = li or goodline_index(logical) or LineCheck.fastest_line_index(logical) or 1
  end
  state.tried[li] = true
  state.lastKey = logical.key or row.key
  lib.pushRecent(logical.key or row.key)
  play_line(logical, li)
  if not was_playing then Power.arm_sleep_timer() end
end

local function play_previous()
  local p = state.prevPlay
  if not p or not p.key then Overlays.toast("没有上一台"); return end
  local function matches(r) return r and r.key == p.key and (r.group or "") == (p.group or "") end
  local rows = state.playList or currentRows()
  local found, idx
  for i, r in ipairs(rows) do if matches(r) then found = r; idx = i; break end end
  local keep = state.playList ~= nil
  if not found then
    rows = currentRows()
    for i, r in ipairs(rows) do if matches(r) then found = r; idx = i; break end end
    keep = false
  end
  if not found then Overlays.toast("上一台不在当前分组"); return end
  -- play_row remembers the channel we are leaving, so START toggles back again.
  play_row(found, idx, keep)
end

local function play_selected()
  local rows = currentRows(); local r = rows[state.row]
  if r then play_row(r, state.row) end
end

-- In-app update restart: remember the current channel/line and save the resume
-- state.  These callbacks are handed to selfupdate.lua through Ctx.
local function save_playback_state()
  local r = state.playRow
  if not r then return end
  local ch = channels[r.lines[state.lineIdx or 0] or 0] or channels[r.first]
  if ch then save_resume(ch, r) end
end
local function play_by_key(key, line, group)
  if not key then return false end
  local function match(r)
    return r and r.key == key and (not group or group == "" or (r.group or "") == group)
  end
  local row, idx
  for i, r in ipairs(allRows) do if match(r) then row = r; idx = i; break end end
  if not row and group and group ~= "" then
    for i, r in ipairs(allRows) do if r.key == key then row = r; idx = i; break end end
  end
  if not row then return false end
  local hasTab = false
  for _, t in ipairs(tabs) do if t.id == row.group then hasTab = true; break end end
  if not hasTab then return false end
  state.tab = row.group
  state.row = 1; state.top = 1
  local rows = currentRows()
  for i, rr in ipairs(rows) do if rr.key == key and (rr.group or "") == (row.group or "") then state.row = i; break end end
  clamp_view(rows)
  local li = tonumber(line) or 1
  if li < 1 or li > #(row.lines or {}) then li = 1 end
  play_row(row, state.row, false, li)
  return true
end

local function maybe_auto_start(force)
  if not state.auto_start then return end
  if not force and (state.playing or state.splash or (state.selfUpdate and state.selfUpdate.dialog) or state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.tabPicker or state.sourceAdd or state.search) then return end
  state.auto_start = false
  local rows = currentRows()
  if #rows > 0 then
    log("auto-start last channel: " .. tostring(rows[state.row] and rows[state.row].name or ""))
    Overlays.arm_play_help()
    play_selected()
  end
end

-- P6: an automatic reload must not drop the list back to row 1.  Capture the
-- focused row (tab, index, top, key+group) before load_source and restore the
-- same channel afterwards; resume uses the same key+group identity.  In
-- per-line mode lineNo disambiguates rows that share one key.
state.capture_list_focus = function()
  local rows = currentRows()
  local r = rows[state.row]
  return { tab = state.tab, row = state.row, top = state.top or 1,
    key = r and r.key or nil, group = r and r.group or nil,
    lineNo = r and r.lineNo or nil, id = r and r.id or nil }
end

state.restore_list_focus = function(f)
  if not f then return false end
  local hasTab = false
  for _, t in ipairs(tabs) do if t.id == f.tab then hasTab = true; break end end
  if hasTab then state.tab = f.tab end
  local rows = currentRows()
  local idx, fallback
  if f.key ~= nil then
    for i, r in ipairs(rows) do
      if r.key == f.key and (r.group or "") == (f.group or "") then
        if f.lineNo == nil or r.lineNo == nil or r.lineNo == f.lineNo then idx = i; break end
        fallback = fallback or i
      end
    end
    idx = idx or fallback
  end
  if not idx and f.id ~= nil then
    for i, r in ipairs(rows) do if r.id == f.id then idx = i; break end end
  end
  if idx then state.row = idx else state.row = math.min(f.row or 1, math.max(1, #rows)) end
  state.top = f.top or 1
  clamp_view(rows)
  return idx ~= nil
end

-- AUDIT-6 T6: auto-check when the list returns after playback (auto-play users); 24 h stamp gates repeats.
local function auto_check_on_list() if os.getenv("TERN_SELFUPDATE_AUTOCHECK") ~= "0" and SelfUpdate and SelfUpdate.maybe_auto_check then SelfUpdate.maybe_auto_check() end end
local function finish_stop()
  if not state.playing and not state.stopping then return end
  state.playing = false; state.stopping = false; state.loaded = false
  if Quit then Quit.watch_stop() end
  state.sleepSeq = state.sleepSeq + 1
  state.sleepDeadline = nil
  state.sleepWarn = false
  Power.sleep_restore_volume()
  apply_playback_options()
  state.playRow = nil; state.tried = nil; state.entryId = nil
  state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.bufferGiveUpAt = nil; state.bufferAnchor = nil
  state.zapSeq = state.zapSeq + 1; state.zapPending = nil; state.zapBurst = false
  state.banner = nil; state.playMsg = nil
  state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.help = false; state.help_pending = false
  state.stats = false; state.statsData = nil
  state.playList = nil; state.playListIndex = nil
  if state.autoReloadPending then
    state.autoReloadPending = false
    local focus = state.capture_list_focus()
    if load_source(Config.PLAYLIST, true) then
      local preserved = state.restore_list_focus(focus)
      log("auto update: deferred source reload applied")
      log("auto update: focus " .. (preserved and "preserved" or "row not found; clamped") .. " tab=" .. tostring(state.tab) .. " row=" .. tostring(state.row))
    end
  end
  -- In 最近 the played channel moved to the top; follow it on return.
  local rows = currentRows()
  if state.lastKey then
    for i, r in ipairs(rows) do if r.key == state.lastKey then state.row = i; break end end
  end
  clamp_view(rows)
  render(); auto_check_on_list(); if MemTrim then MemTrim.schedule() end
  if state.bench_stop then
    log(string.format("[bench] stop-to-list: %d ms", Util.uptime_ms() - state.bench_stop))
    state.bench_stop = nil
  end
end

local function stop_playback()
  if state.playing or state.connecting then
    state.stopping = true; state.watchSeq = state.watchSeq + 1
    state.listenSeq = state.listenSeq + 1
    state.listenPending = false; state.listenDark = false; state.listenPeek = false; state.radioDark = false
    Power.sleep_restore_volume()
    if not state.sleepDark then Power.set_backlight_off(false) end
    state.bench_stop = Util.uptime_ms()
    state.banner = nil; state.playMsg = nil
    state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
    state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
    state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.bufferGiveUpAt = nil; state.bufferAnchor = nil
    state.zapSeq = state.zapSeq + 1; state.zapPending = nil
    state.help = false; state.help_pending = false
    state.stats = false; state.statsData = nil
    log("stop requested")
    mp.command("stop")
    local idle = false
    pcall(function() idle = mp.get_property_bool("idle-active") end)
    if idle then finish_stop(); return end
    -- If the load had not reached start-file yet, end-file can belong to the
    -- previous entry; the idle state is then the reliable completion signal.
    local function poll_idle(attempt)
      if not state.stopping then return end
      local now_idle = false
      pcall(function() now_idle = mp.get_property_bool("idle-active") end)
      if now_idle then finish_stop(); return end
      if attempt < 20 then mp.add_timeout(0.1, function() poll_idle(attempt + 1) end) end
    end
    mp.add_timeout(0.1, function() poll_idle(1) end)
  end
end

local function switch_line(dir)
  local r = state.playRow
  if not r then return end
  local count = #r.lines
  if count <= 1 then Overlays.toast(state.radioMode and "这个电台只有 1 个地址" or "这个频道只有 1 条线路"); return end
  dir = dir or 1
  local li = ((state.lineIdx - 1 + dir) % count) + 1
  state.tried = { [li] = true }
  if state.radioDark then Power.listen_leave() end; play_line(r, li)
  Overlays.show_play_message((state.radioMode and "地址 " or "线路 ") .. tostring(li) .. "/" .. tostring(count))
end

local function zap(dir)
  local rows = state.playList or currentRows(); local n = #rows
  if n <= 1 then Overlays.toast("仅 1 个频道"); return end
  local cur = state.playListIndex or state.row
  local idx = ((cur - 1 + dir) % n) + 1
  state.row = idx
  state.playListIndex = idx
  if not state.playList then clamp_view(rows) end
  local r = rows[idx]
  state.zapSeq = state.zapSeq + 1
  local zseq = state.zapSeq
  state.zapPending = { idx = idx, row = r }
  -- N5: update the banner on every press, but do not open a stream until no
  -- press has arrived for 0.4 s.  A held D-pad/2x now makes exactly one load
  -- instead of one every 0.5 s; the last press's timer is the only one that fires.
  if settings.channel_banner and r then
    local lr = (settings.row_mode == "line" and lib.logicalRow) and (lib.logicalRow(allRows, r) or r) or r
    state.banner = { name = ModernUI.display_name(lr.name or lr.key or ""), line = 1, count = #(lr.lines or { 1 }) }
    state.bannerSeq = state.bannerSeq + 1
    local bseq = state.bannerSeq
    draw_play_overlay()
    mp.add_timeout(3.0, function()
      if state.bannerSeq == bseq then state.banner = nil; if state.playing then draw_play_overlay() end end
    end)
  end
  mp.add_timeout(0.4, function()
    if state.zapSeq ~= zseq or not state.playing or state.stopping then return end
    local p = state.zapPending
    if not p then return end
    local rows2 = state.playList or currentRows()
    local target = rows2[p.idx] or p.row
    if target then
      -- UX-H: keep state.zapPending (cover + pending banner) through the 0.3 s
      -- window before the connecting card appears; play_line consumes the flag.
      state.zapStarting = true; if state.radioDark then Power.listen_leave() end
      play_row(target, p.idx, state.playList ~= nil)
      state.zapStarting = false
    else
      state.zapPending = nil
    end
  end)
end

local function toggle_pause()
  local p = mp.get_property_bool("pause")
  mp.set_property_bool("pause", not p)
  state.paused = not p
  log("pause " .. tostring(not p))
  if state.playing then draw_play_overlay() end
end

local function open_picker()
  local rows = currentRows(); local r = rows[state.row]
  if not r then return end
  local logical = (settings.row_mode == "line" and lib.logicalRow) and (lib.logicalRow(allRows, r) or r) or r
  local count = #logical.lines
  -- AUDIT-5 F1: the picker also opens on the last remaining line so that line
  -- can be hidden too (the confirmation warns the channel will leave the list).
  if count < 1 then return end
  local idx = goodline_index(logical)
  if not idx and logical.key == state.lastKey and state.lineIdx and state.lineIdx <= count then idx = state.lineIdx end
  idx = idx or LineCheck.fastest_line_index(logical) or 1
  -- UX-C: the picker is drawn in line-check order, so `index` is a display
  -- position. Map the remembered/good/fastest original line onto it.
  local order = LineCheck.line_order(logical)
  local index = 1
  for d, oi in ipairs(order) do if oi == idx then index = d; break end end
  local show = (settings.theme == "modern") and 13 or 12
  local top = math.max(1, math.min(index - math.floor(show / 2), math.max(1, count - show + 1)))
  state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
  state.picker = { row = logical, sourceRow = r, index = index, top = top }
  render()
end

-- AUDIT-5 F1: confirm + hide the focused picker line.  On confirm: add the
-- channel key <TAB> URL record, save hidden_lines.txt atomically, clear a
-- matching remembered goodline, rebuild every row without the line, and keep
-- the picker on the next line (close it when the channel's last line went).
local function ask_hide_picker_line(p)
  local order = LineCheck.line_order(p.row)
  local li = order[p.index] or p.index
  local ch = channels[p.row.lines[li]]
  if not ch then return end
  local name = ModernUI.display_name(p.row.name or p.row.key or "")
  local host = LineCheck.url_host(ch.url)
  local text = host .. (state.radioMode and " · 以后不再显示，也不会自动换到这条地址。可在 设置 → 维护 → 已隐藏地址 恢复。" or " · 以后不再显示，也不会自动换到这条线路。可在 设置 → 维护 → 已隐藏线路 恢复。")
  if #p.row.lines <= 1 then
    text = text .. (state.radioMode and " 这是最后一条地址，隐藏后 " or " 这是最后一条线路，隐藏后 ") .. name .. " 会从列表中消失。"
  end
  local key, url = p.row.key, ch.url
  local group = (p.sourceRow and p.sourceRow.group) or p.row.group
  state.confirm = { title = "隐藏 " .. name .. (state.radioMode and " 的地址 " or " 的线路 ") .. tostring(li) .. "？", text = text,
    cancel_label = "取消", ok_label = "隐藏", index = 1, on_ok = function()
      local entry = HiddenLines.add(hiddenLines, key, url)
      if entry then
        local g = goodlines[key]
        if g and HiddenLines.matches(entry, key, g) then
          goodlines[key] = nil; save_goodlines()
          log("goodline removed after hide: " .. tostring(key))
        end
        HiddenLines.save(Config.HIDDEN_LINES_PATH, hiddenLines, Util)
        log("hidden line: " .. tostring(key) .. " line " .. tostring(li) .. " " .. Util.redact_url(url))
      end
      -- The next line is the following picker row, or the previous one when
      -- the last visible line was hidden.
      local nextLi = order[p.index + 1] or order[p.index - 1]
      local nextUrl = nextLi and channels[p.row.lines[nextLi]] and channels[p.row.lines[nextLi]].url
      state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
      rebuild_after_hidden_change()
      local base
      for _, r in ipairs(allRows) do
        if r.key == key and ((r.group or "未分组") == (group or "未分组")) then base = r; break end
      end
      if not base then for _, r in ipairs(allRows) do if r.key == key then base = r; break end end end
      local logical = base
      if base and settings.row_mode == "line" and lib.logicalRow then logical = lib.logicalRow(allRows, base) or base end
      if not logical or #logical.lines == 0 then
        state.picker = nil
        Overlays.toast((state.radioMode and "已隐藏地址 " or "已隐藏线路 ") .. tostring(li) .. (state.radioMode and "，还剩 0 个" or "，还剩 0 条"))
        return
      end
      local newLi
      if nextUrl then
        for j, ci in ipairs(logical.lines) do
          local c2 = channels[ci]
          if c2 and (c2.url == nextUrl or HiddenLines.base_url(c2.url) == HiddenLines.base_url(nextUrl)) then newLi = j; break end
        end
      end
      local count = #logical.lines
      local newOrder = LineCheck.line_order(logical)
      local newIndex
      if newLi then for d, oi in ipairs(newOrder) do if oi == newLi then newIndex = d; break end end end
      newIndex = math.max(1, math.min(count, newIndex or p.index))
      local show = (settings.theme == "modern") and 13 or 12
      local newTop = math.max(1, math.min(newIndex - math.floor(show / 2), math.max(1, count - show + 1)))
      state.picker = { row = logical, sourceRow = base, index = newIndex, top = newTop }
      Overlays.toast((state.radioMode and "已隐藏地址 " or "已隐藏线路 ") .. tostring(li) .. "，还剩 " .. tostring(count) .. (state.radioMode and " 个" or " 条"))
    end }
  render()
end

local function picker_key(k)
  local p = state.picker; local n = #p.row.lines
  local function move(d)
    p.index = math.max(1, math.min(n, p.index + d))
    local show = (settings.theme == "modern") and 13 or 12
    local top = p.top or 1
    if p.index < top then top = p.index end
    if p.index > top + show - 1 then top = p.index - show + 1 end
    p.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
    render()
  end
  if k == "UP" then move(-1)
  elseif k == "DOWN" then move(1)
  elseif k == "l" then move(-13)
  elseif k == "r" then move(13)
  elseif k == "f" then
    LineCheck.start(p)
  elseif k == "c" or k == "ENTER" then
    -- UX-C: p.index is a display position in the sorted picker; convert it back
    -- to the original row.lines index (row.lines itself is never reordered).
    local order = LineCheck.line_order(p.row)
    local li = order[p.index] or p.index
    local row = p.sourceRow or p.row
    state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
    state.picker = nil
    Overlays.arm_play_help()
    play_row(row, state.row, false, li)
  elseif k == "z" then
    ask_hide_picker_line(p)
  elseif k == "x" or k == "q" or k == "p" then
    state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
    state.picker = nil; render()
  end
end

local function on_play_key(k)
  if k == "c" or k == "ENTER" then toggle_pause(); return true end
  if k == "UP" then state.bench_zap = Util.uptime_ms(); zap(-1); return true end
  if k == "DOWN" then state.bench_zap = Util.uptime_ms(); zap(1); return true end
  if k == "LEFT" then switch_line(-1); return true end
  if k == "RIGHT" then switch_line(1); return true end
  if k == "z" then Overlays.cycle_play_overlay(); return true end
  if k == "x" then stop_playback(); return true end
  if k == "q" then if state.radioMode and state.radioDark then Power.radio_screen_off(); return true end; if state.radioMode and settings.listen_only then return true end; play_previous(); return true end
  if k == "p" then switch_line(1); return true end
  if k == "l" or k == "r" then
    state.bench_zap = Util.uptime_ms()
    zap(k == "l" and -1 or 1); return true end
  if k == "f" then toggle_fav(); return true end
  if k == "v" then Volume.volume_key("v"); return true end
  if k == "b" then Volume.volume_key("b"); return true end
  return false
end

local function build_log_view(source)
  source = source or "tern.log"
  local records = {}
  local f = io.open(Config.HOME .. "/" .. source, "r")
  if f then
    local raw = f:read("*a") or ""
    f:close()
    raw = raw:gsub("\r", "")
    if #raw > 240000 then
      raw = raw:sub(-240000)
      local nl = raw:find("\n")
      if nl then raw = raw:sub(nl + 1) end
    end
    local is_launcher = (source == "launcher.log")
    local section_time = ""
    for line in raw:gmatch("[^\n]+") do
      if is_launcher then
        local trimmed = line:gsub("^%s+", ""):gsub("%s+$", ""):gsub("\t", " ")
        if trimmed ~= "" then
          local lts, rest = trimmed:match("^(%d%d%-%d%d%s+%d%d:%d%d:%d%d)%s+(.*)$")
          if lts then trimmed = rest end
          if trimmed:match("^=== Tern TV Start") or trimmed:match("^%-%-%- mpv start") then
            section_time = Util.launcher_stamp(trimmed) or lts or section_time
          end
          records[#records + 1] = { time = lts or section_time, msg = trimmed }
        end
      else
        local ts, msg = line:match("^(%d%d%-%d%d%s+%d%d:%d%d:%d%d)%s+(.*)$")
        if not msg then msg = line end
        if msg ~= "" then records[#records + 1] = { time = ts or "", msg = msg } end
      end
    end
  end
  local maxu = (settings.theme == "modern") and 33 or 23
  local lines = {}
  for ri = #records, 1, -1 do
    local rec = records[ri]
    local kind = Util.classify_log(rec.msg)
    local chunks = Util.wrap_log_text(rec.msg, maxu)
    for j, chunk in ipairs(chunks) do
      lines[#lines + 1] = { time = (j == 1) and rec.time or "", msg = chunk, kind = kind }
    end
  end
  return { lines = lines, top = 1, count = #lines, source = source }
end

local function log_key(k)
  local lv = state.logView
  if not lv then return end
  local maxTop = math.max(1, #lv.lines - Config.LOG_ROWS + 1)
  if k == "x" or k == "q" or k == "z" then
    state.logView = nil; render(); return
  elseif k == "UP" then lv.top = math.max(1, (lv.top or 1) - 1)
  elseif k == "DOWN" then lv.top = math.min(maxTop, (lv.top or 1) + 1)
  elseif k == "LEFT" or k == "l" then lv.top = math.max(1, (lv.top or 1) - Config.LOG_ROWS)
  elseif k == "RIGHT" or k == "r" then lv.top = math.min(maxTop, (lv.top or 1) + Config.LOG_ROWS)
  elseif k == "c" or k == "ENTER" then
    local newlv = build_log_view(lv.source); newlv.top = 1; state.logView = newlv
  elseif k == "f" then
    local nextSource = (lv.source == "launcher.log") and "tern.log" or "launcher.log"
    state.logView = build_log_view(nextSource)
    log("log source: " .. nextSource)
  else
    return
  end
  local cur = state.logView
  if cur then cur.top = math.max(1, math.min(cur.top or 1, math.max(1, #cur.lines - Config.LOG_ROWS + 1))) end
  render()
end

local function new_settings_state(tab)
  state.settings = { tab = tab or "play", index = 1, top = 1 }
  state.settingsMsg = nil
end

local function settings_key(k)
  local sc = state.settings
  local tab = sc.tab or "play"
  if k == "l" or k == "r" then
    local idx = 1
    for i, id in ipairs(SettingsKit.order) do if id == tab then idx = i; break end end
    local dir = (k == "r") and 1 or -1
    idx = ((idx - 1 + dir) % #SettingsKit.order) + 1
    sc.tab = SettingsKit.order[idx]
    sc.index = 1; sc.top = 1; state.settingsMsg = nil
    render(); return
  end
  local rows = SettingsKit.rows(tab)
  local n = #rows
  if n == 0 then state.settings = nil; render(); return end
  if sc.index < 1 or sc.index > n then sc.index = 1 end
  if k == "UP" then sc.index = ((sc.index - 2) % n) + 1; state.settingsMsg = nil; render(); return end
  if k == "DOWN" then sc.index = (sc.index % n) + 1; state.settingsMsg = nil; render(); return end
  local row = rows[sc.index]
  if k == "LEFT" or k == "RIGHT" then
    if row.action then return end
    SettingsKit.change(row.id, k == "RIGHT" and 1 or -1)
    render(); return
  end
  if k == "c" or k == "ENTER" then
    if row.id == "hide_groups" then
      local names = ordered_group_names()
      if #names == 0 then state.settingsMsg = "没有可选分组"; render()
      else state.groups = { index = 1, top = 1, list = names }; render() end
    elseif row.id == "clear_goodlines" then
      state.confirm = { title = state.radioMode and "清除所有记忆地址？" or "清除所有记忆线路？", text = state.radioMode and "下次播放会从第 1 个地址开始。" or "下次播放会从第 1 条线路开始。", cancel_label = "保留", ok_label = "清除", index = 1, on_ok = function()
        goodlines = {}; save_goodlines(); state.settingsMsg = state.radioMode and "已清除记忆地址" or "已清除记忆线路"; log("goodlines cleared")
      end }
      render()
    elseif row.id == "view_logs" then
      state.settingsMsg = nil
      state.logView = build_log_view()
      render()
    elseif row.id == "reset_defaults" then
      state.confirm = { title = "恢复默认设置？", text = "收藏和播放记录会保留。", cancel_label = "取消", ok_label = "恢复默认", index = 1, on_ok = function()
        settings.theme = "modern"; settings.timeout = 20; settings.goodlines = true; settings.show_numbers = true; settings.row_mode = "channel"; settings.scanlines = false; settings.splash = true; settings.splash_seconds = 1; settings.splash_detail = true
        settings.hide_groups = ""; settings.start_mode = "resume"; settings.channel_banner = true; settings.play_hints = "on"; settings.volume_scope = "play"
        settings.auto_failover = true; settings.aspect = "keep"; settings.bitrate = 0; settings.decode = "quality"; settings.play_info = "off"; settings.hwdec = false; settings.sleep_timer = 0; settings.auto_update = false; settings.volume_level = false; settings.listen_only = false; settings.sleep_end = "stop"; settings.app_update_check = true
        settings.boot_anim = "anim"; settings.boot_speed = "standard"; settings.boot_freq = "always"; settings.quit_anim = true; settings.boot_sound = "off"
        state.help = false; state.help_pending = false; state.stats = false; state.statsData = nil
        rebuild_row_mode(); save_settings(); apply_playback_options(); state.settingsMsg = "已恢复默认设置"; log("settings reset")
        if state.settings then state.settings.tab = "play"; state.settings.index = 1; state.settings.top = 1 end
      end }
      render()
    elseif row.id == "hidden_lines" then
      state.settingsMsg = nil
      state.hiddenLines = { index = 1, top = 1 }
      render()
    elseif row.id == "check_update" then
      state.settingsMsg = nil
      SelfUpdate.manual_check()
    elseif row.id == "rollback_update" then
      local target = SelfUpdate.older_copy()
      if target then
        state.confirm = { title = "回退到 " .. target .. "？", text = "当前版本 " .. (Util.display_version and Util.display_version(Config) or Config.APP_BUILD) .. " 将不再自动启动。", cancel_label = "取消", ok_label = "回退并重启", index = 1, on_ok = function() SelfUpdate.rollback() end }
        render()
      end
    else
      SettingsKit.change(row.id, 1)
      render()
    end
    return
  end
  if k == "x" or k == "q" then state.settings = nil; state.settingsMsg = nil; render() end
end

-- AUDIT-5 F1: 设置 → 维护 → 已隐藏线路, built like the 隐藏分组 screen.
-- A restores the selected record, brings its line back and saves the file.
local function hidden_lines_key(k)
  local hl = state.hiddenLines
  local n = #hiddenLines
  if k == "x" or k == "q" then state.hiddenLines = nil; render(); return end
  if n == 0 then return end
  if k == "UP" then hl.index = ((hl.index - 2) % n) + 1
  elseif k == "DOWN" then hl.index = (hl.index % n) + 1
  elseif k == "c" or k == "ENTER" then
    local entry = hiddenLines[hl.index]
    if not entry then return end
    local label = hidden_line_label(entry)
    HiddenLines.remove_at(hiddenLines, hl.index)
    HiddenLines.save(Config.HIDDEN_LINES_PATH, hiddenLines, Util)
    log("restored hidden line: " .. tostring(entry.key) .. " " .. Util.redact_url(entry.url))
    rebuild_after_hidden_change()
    state.settingsMsg = (state.radioMode and "已恢复地址：" or "已恢复线路：") .. label
    n = #hiddenLines
    if n == 0 then hl.index = 1; hl.top = 1
    else
      if hl.index > n then hl.index = n end
      local show = 12
      local top = hl.top or 1
      if hl.index < top then top = hl.index end
      if hl.index > top + show - 1 then top = hl.index - show + 1 end
      hl.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
    end
    render(); return
  else
    return
  end
  local show = 12
  local top = hl.top or 1
  if hl.index < top then top = hl.index end
  if hl.index > top + show - 1 then top = hl.index - show + 1 end
  hl.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
  render()
end

local function refresh_current_source()
  local oldtab = state.tab
  if not load_source(Config.PLAYLIST, true) then return false end
  for _, t in ipairs(tabs) do if t.id == oldtab then state.tab = oldtab; break end end
  state.row = 1; state.top = 1
  return true
end

local function menu_key(k)
  local m = state.menu
  if k == "UP" then m.index = ((m.index - 2) % #Config.MENU_ITEMS) + 1; render(); return end
  if k == "DOWN" then m.index = (m.index % #Config.MENU_ITEMS) + 1; render(); return end
  if k == "c" or k == "ENTER" then
    local item = Config.MENU_ITEMS[m.index]
    if item == "搜索频道" then
      state.menu = nil
      Search.open()
    elseif item == "节目源" then
      state.sourcePicker = { index = 1, top = 1, list = list_sources() }; render()
    elseif item == "重新读取当前源" then
      state.menu = nil
      if refresh_current_source() then Overlays.toast("已重新读取当前源（" .. #channels .. " 个频道）") else Overlays.toast("重新读取失败：无法读取节目源") end
    elseif item == "设置" then
      new_settings_state("play"); render()
    elseif item == "关于" then
      require("about").open(Ctx); render()
    elseif item == "退出" then
      Quit.open_dialog("menu")
      render()
    end
    return
  end
  if k == "x" or k == "q" then state.menu = nil; render() end
end

local function group_key(k)
  local grp = state.groups
  local n = #grp.list
  if n == 0 then state.groups = nil; render(); return end
  if k == "UP" then grp.index = ((grp.index - 2) % n) + 1
  elseif k == "DOWN" then grp.index = (grp.index % n) + 1
  elseif k == "c" or k == "ENTER" then
    local g = grp.list[grp.index]
    local hs = Util.hidden_set(settings.hide_groups)
    if hs[g] then hs[g] = nil else hs[g] = true end
    local names = {}
    for _, g2 in ipairs(group_names()) do if hs[g2] then names[#names + 1] = g2 end end
    settings.hide_groups = Util.encode_hidden(names)
    save_settings(); log("hidden groups: " .. settings.hide_groups)
    rebuild_row_mode()
    state.settingsMsg = (hs[g] and "已隐藏分组: " or "已显示分组: ") .. tostring(g)
    -- UX10: reorder in place and keep focus on the group just toggled.
    grp.list = ordered_group_names()
    n = #grp.list
    for i, g2 in ipairs(grp.list) do if g2 == g then grp.index = i; break end end
  elseif k == "x" or k == "q" then
    state.groups = nil; render(); return
  else
    return
  end
  local top = grp.top or 1
  if grp.index < top then top = grp.index end
  if grp.index > top + Config.GROUP_SHOW - 1 then top = grp.index - Config.GROUP_SHOW + 1 end
  top = math.max(1, math.min(top, math.max(1, n - Config.GROUP_SHOW + 1)))
  grp.top = top
  render()
end

local function validate_source_file(path)
  local f = io.open(path, "r")
  if not f then return false, "文件不存在或不可读" end
  local content = f:read("*a") or ""; f:close()
  local head = content:sub(1, 256):lower()
  if head:match("^%s*<!doctype") or head:match("^%s*<html") then
    return false, "收到的是网页，不是节目源"
  end
  local ok, parsed = pcall(data.parsePlaylist, content)
  if not ok or type(parsed) ~= "table" then return false, "节目源解析失败" end
  if #parsed == 0 then return false, "节目源中没有可用频道" end
  return true, #parsed
end

-- AUDIT-5 S2: a new link source never clobbers an existing file or a name that
-- another link record / one of the eight built-ins already owns.  `reserved`
-- holds lower-cased names (linksources.reserved_names).
local function source_add_unique_dest(name, reserved)
  local base, ext = name:match("^(.*)(%.[%w]+)$")
  if not base then base = name; ext = "" end
  local function taken(candidate)
    return Util.file_exists(Config.TV_DIR .. "/" .. candidate)
      or (reserved ~= nil and reserved[candidate:lower()] == true)
  end
  local candidate = name
  local n = 1
  while taken(candidate) do
    n = n + 1; candidate = base .. "_" .. tostring(n) .. ext
  end
  return Config.TV_DIR .. "/" .. candidate
end

local function source_add_finish(dest, message)
  state.sourceAdd = nil
  state.sourceDraft = nil
  local was_current = (dest == Config.PLAYLIST)
  if state.firstRun and #allChannels == 0 then
    if load_source(dest, true) then
      state.sourcePicker = nil; state.firstRun = nil
      log("source added: " .. tostring(dest))
      render(); return
    end
  end
  -- Re-adding the URL of the current source replaces its file in place; re-read
  -- it (forced, ignoring the old cache) so the list cannot keep stale channels.
  if was_current and not state.playing then load_source(dest, true) end
  local sp = state.sourcePicker or { index = 1 }
  sp.list = list_sources(); sp.index = 1; sp.top = 1; sp.busy = false
  local found = false
  for i, p in ipairs(sp.list) do if p == dest then sp.index = i; found = true; break end end
  if not found then sp.list[#sp.list + 1] = dest; sp.index = #sp.list end
  if sp.index > 13 then sp.top = sp.index - 12 end
  if message and message ~= "" then sp.msg = message end
  state.sourcePicker = sp
  log("source added: " .. tostring(dest))
  render()
end

local function source_add_submit()
  local ad = state.sourceAdd
  if not ad or ad.busy then return end
  local txt = tostring(ad.text or "")
  if txt == "" then ad.error = "请先输入路径或链接"; render(); return end
  if txt:match("^https?://") then
    local existing_links = Links.read(Config.LINKS_PATH)
    local known = Links.find_url(existing_links, txt)
    local name, dest
    if known then
      -- Re-adding a known URL reuses its recorded destination and replaces the
      -- file in place (validated .part -> rename), never name_2 / name_3.
      name = known.name
      dest = Config.TV_DIR .. "/" .. name
    else
      local pathPart = txt:gsub("[?#].*$", ""):match("/([^/]+)$") or ""
      local candidate = nil
      if Links.safe_name(pathPart) then candidate = pathPart end
      if not candidate then candidate = "net_" .. tostring(os.time()) .. ".m3u" end
      -- Unknown URL: keep the old unique-destination rule, also avoiding an
      -- existing manual file, another link record or a built-in name.
      dest = source_add_unique_dest(candidate, Links.reserved_names(existing_links, txt))
      name = Links.filename(dest)
    end
    ad.seq = (ad.seq or 0) + 1
    local seq = ad.seq
    local part = dest .. ".part." .. tostring(seq)
    os.remove(part)
    ad.busy = true; ad.error = ""; ad.msg = "正在下载节目源…"
    render()
    local function is_current() return state.sourceAdd == ad and ad.seq == seq end
    local function fail(msg, remove_part)
      if is_current() then
        ad.busy = false; ad.msg = nil; ad.error = msg; render()
      end
      if remove_part ~= false then os.remove(part) end
    end
    local finish_download
    local try_wget
    finish_download = function()
      if not is_current() then os.remove(part); return end
      local valid, detail = validate_source_file(part)
      if not valid then fail(detail or "文件不是有效的节目源"); return end
      local okr = os.rename(part, dest)
      if not okr then fail("保存节目源失败"); return end
      log("source add validated: " .. tostring(dest) .. " channels=" .. tostring(detail))
      -- AUDIT-5 S2: only a validated, installed download becomes a link source.
      local okrec, recerr = Links.record(Config.LINKS_PATH, name, txt)
      local message
      if okrec then
        message = (known and "已更新链接源：" or "已添加链接源：") .. name
      else
        log("source link record failed: " .. tostring(recerr))
        message = (known and "已更新链接源：" or "已添加节目源：") .. name .. "（链接记录写入失败）"
      end
      source_add_finish(dest, message)
    end
    try_wget = function()
      if not is_current() then os.remove(part); return end
      ad.msg = "正在下载节目源（备用方式）…"; render()
      Util.run_subprocess_async({ "wget", "-q", "-T", "20", "-O", part, txt }, function(ok)
        if not is_current() then os.remove(part); return end
        if not ok then fail("没有下载成功。请检查网络和地址，再按 START 重试。"); return end
        finish_download()
      end, log)
    end
    Util.run_subprocess_async({ "curl", "-fsSL", "--connect-timeout", "8", "--max-time", "30", "-o", part, txt }, function(ok)
      if not is_current() then os.remove(part); return end
      if ok and Util.file_exists(part) then finish_download() else try_wget() end
    end, log)
    return
  end
  if txt:sub(1, 1) ~= "/" then ad.error = "请输入绝对路径或 http(s) 链接"; render(); return end
  if not Util.file_exists(txt) then ad.error = "文件不存在或不可读"; render(); return end
  local fname = txt:match("([^/]+)$") or ""
  if fname == "" then ad.error = "路径缺少文件名"; render(); return end
  local lower = fname:lower()
  if not (lower:match("%.m3u8?$") or lower:match("%.txt$")) then ad.error = "仅支持 .m3u / .m3u8 / .txt 文件"; render(); return end
  local valid, detail = validate_source_file(txt)
  if not valid then ad.error = detail or "节目源无效"; render(); return end
  if txt:match("^" .. Config.TV_DIR:gsub("([^%w])", "%%%1") .. "/") then source_add_finish(txt); return end
  -- A copied local file must not take a destination that a link record (or a
  -- built-in) already owns either (AUDIT-5 S2).
  local dest = source_add_unique_dest(fname, Links.reserved_names(Links.read(Config.LINKS_PATH), nil))
  ad.seq = (ad.seq or 0) + 1
  local seq = ad.seq
  ad.busy = true; ad.error = ""; ad.msg = "正在复制节目源…"
  render()
  Util.run_subprocess_async({ "cp", txt, dest }, function(ok)
    if state.sourceAdd ~= ad or ad.seq ~= seq then
      if ok then os.remove(dest) end
      return
    end
    ad.busy = false; ad.msg = nil
    if not ok or not Util.file_exists(dest) then ad.error = "复制节目源失败"; render(); return end
    source_add_finish(dest)
  end, log)
end

local function source_add_key(k)
  local ad = state.sourceAdd
  if not ad then return end
  if k == "x" then
    state.sourceDraft = ad.text or ""
    state.sourceShortcut = ad.shortcut or 1
    if ad.busy then
      ad.cancelled = true; ad.seq = (ad.seq or 0) + 1
      if state.sourcePicker then state.sourcePicker.msg = "已取消添加" end
    end
    state.sourceAdd = nil; render(); return
  end
  if ad.busy then return end
  if k == "UP" then ad.row = ((ad.row - 2) % #Config.SOURCE_KB_ROWS) + 1; render(); return end
  if k == "DOWN" then ad.row = (ad.row % #Config.SOURCE_KB_ROWS) + 1; render(); return end
  if k == "LEFT" then ad.col = ((ad.col - 2) % 10) + 1; render(); return end
  if k == "RIGHT" then ad.col = (ad.col % 10) + 1; render(); return end
  if k == "l" or k == "r" then
    local n = #Config.SOURCE_SHORTCUTS
    ad.shortcut = ((ad.shortcut or 1) - 1 + (k == "r" and 1 or -1)) % n + 1
    state.sourceShortcut = ad.shortcut
    local sc = Config.SOURCE_SHORTCUTS[ad.shortcut]
    if #(ad.text or "") < 220 then ad.text = (ad.text or "") .. sc end
    ad.error = ""; render(); return
  end
  if k == "f" then ad.shift = not ad.shift; render(); return end
  if k == "p" then
    local cs = Util.utf8chars(ad.text or ""); table.remove(cs); ad.text = table.concat(cs); ad.error = ""; render(); return
  end
  if k == "z" then ad.text = ""; ad.error = ""; render(); return end
  if k == "q" then source_add_submit(); return end
  if k == "c" or k == "ENTER" then
    local ch = Config.SOURCE_KB_ROWS[ad.row][ad.col]
    if ad.shift then ch = ch:upper() end
    if #(ad.text or "") < 220 then ad.text = (ad.text or "") .. ch end
    ad.error = ""; render()
  end
end

local function update_all_sources() return AutoUpdate.update_all_sources() end

local open_add_source

local function source_key(k)
  local sp = state.sourcePicker
  local n = #sp.list
  if sp.busy then
    if k == "x" or k == "q" then AutoUpdate.cancel_source_update() end
    return
  end
  if k == "f" then AutoUpdate.update_all_sources(); return end
  if k == "p" then
    open_add_source(); return
  end
  if n == 0 then state.sourcePicker = nil; render(); return end
  local show = (settings.theme == "modern") and 13 or 11
  local function keep_visible()
    local top = sp.top or 1
    if sp.index < top then top = sp.index end
    if sp.index > top + show - 1 then top = sp.index - show + 1 end
    sp.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
  end
  if k == "UP" then sp.index = ((sp.index - 2) % n) + 1; keep_visible(); render()
  elseif k == "DOWN" then sp.index = (sp.index % n) + 1; keep_visible(); render()
  elseif k == "l" then sp.index = math.max(1, sp.index - show); keep_visible(); render()
  elseif k == "r" then sp.index = math.min(n, sp.index + show); keep_visible(); render()
  elseif k == "c" or k == "ENTER" then
    local path = sp.list[sp.index]
    state.sourcePicker = nil
    if path and load_source(path) then
      state.menu = nil; state.picker = nil; state.tried = nil
      state.row = 1; state.top = 1
      render()
    else
      render()
    end
  elseif k == "z" then
    -- AUDIT-5 S2: SELECT removes a user-added source after confirmation.
    local path = sp.list[sp.index]
    if path then
      local fname = Links.filename(path)
      local tvdir = Config.TV_DIR:gsub("/+$", "")
      local in_tv = (path:sub(1, #tvdir + 1) == tvdir .. "/") and not fname:find("/", 1, true)
      if Links.is_builtin(fname) then
        sp.msg = "内置节目源不能删除"; render()
      elseif not in_tv then
        sp.msg = "无法删除：不在节目源目录中"; render()
      else
        state.confirm = { title = "删除节目源？", text = "将删除节目源文件：" .. fname .. "。删除后无法恢复。",
          cancel_label = "取消", ok_label = "删除", index = 1, on_ok = function() Links.delete_source(Ctx, path) end }
        render()
      end
    end
  elseif k == "x" or k == "q" then state.sourcePicker = nil; render() end
end

local function confirm_key(k)
  local cf = state.confirm
  if k == "LEFT" or k == "RIGHT" or k == "UP" or k == "DOWN" then cf.index = 3 - cf.index; render()
  elseif k == "c" or k == "ENTER" then
    local idx = cf.index; local fn = cf.on_ok
    state.confirm = nil
    if idx == 2 and fn then fn() end
    render()
  elseif k == "x" or k == "q" then state.confirm = nil; render() end
end

local function fail_key(k)
  local f = state.fail
  if k == "LEFT" or k == "RIGHT" or k == "UP" or k == "DOWN" then
    local dir = (k == "RIGHT" or k == "DOWN") and 1 or -1
    f.index = ((f.index - 1 + dir) % 3) + 1
    render()
  elseif k == "c" or k == "ENTER" then
    local idx = f.index; local row = f.row
    state.fail = nil
    if idx == 1 and row then
      local li = 1  -- UI-UX.md §5.5: 重新连接 retries from the first line
      state.playRow = row; state.tried = { [li] = true }; state.retrySameLine = false
      Overlays.arm_play_help()
      play_line(row, li)
    elseif idx == 2 then
      -- Next channel in the frozen playback order, not the mutated 最近 order.
      local rows = state.playList or currentRows()
      local cur = state.playListIndex or state.row
      if #rows > 1 then
        local ni = (cur % #rows) + 1
        Overlays.arm_play_help()
        play_row(rows[ni], ni, state.playList ~= nil)
      else
        render(); auto_check_on_list()
      end
    else
      render(); auto_check_on_list()
    end
  elseif k == "x" or k == "q" then state.fail = nil; render(); auto_check_on_list() end
end
local function open_tab_picker()
  local gtabs = ModernUI.group_tabs()
  if #gtabs == 0 then return end
  local idx = 1
  for i, t in ipairs(gtabs) do if t.id == state.tab then idx = i; break end end
  local show = 12
  local top = math.max(1, math.min(idx - math.floor(show / 2), math.max(1, #gtabs - show + 1)))
  state.tabPicker = { index = idx, top = top }
  render()
end

local function tab_picker_key(k)
  local tp = state.tabPicker
  if not tp then return end
  local gtabs = ModernUI.group_tabs()
  local n = #gtabs
  if n == 0 then state.tabPicker = nil; render(); return end
  local show = 12
  local function keep_visible()
    local top = tp.top or 1
    if tp.index < top then top = tp.index end
    if tp.index > top + show - 1 then top = tp.index - show + 1 end
    tp.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
  end
  if k == "UP" then tp.index = ((tp.index - 2) % n) + 1; keep_visible(); render()
  elseif k == "DOWN" then tp.index = (tp.index % n) + 1; keep_visible(); render()
  elseif k == "l" then tp.index = math.max(1, tp.index - show); keep_visible(); render()
  elseif k == "r" then tp.index = math.min(n, tp.index + show); keep_visible(); render()
  elseif k == "c" or k == "ENTER" then
    state.tab = gtabs[tp.index].id
    state.row = 1; state.top = 1
    state.tabPicker = nil
    log("tab " .. tostring(state.tab))
    render()
  elseif k == "x" or k == "q" then
    state.tabPicker = nil; render()
  end
end

open_add_source = function()
  local draft = state.sourceDraft
  if draft == nil or draft == "" then draft = os.getenv("TERN_SOURCE_ADD_PREFILL") or "https://" end
  state.sourceAdd = { text = draft, row = 1, col = 1, shift = false, error = "", shortcut = state.sourceShortcut or 1 }
  render()
end

-- In-app update dialogs: available (稍后 / 下载并安装), downloading (B cancel),
-- ready (下次启动时 / 立即重启) and error (关闭).  Kept separate from state.confirm
-- because the download must keep polling and B means cancel, not "close".
local function selfupdate_key(k)
  local su = state.selfUpdate
  if not su or not su.dialog then return end
  if su.phase == "downloading" then
    if k == "x" or k == "q" then SelfUpdate.cancel() end
    return
  end
  if su.phase == "available" or su.phase == "ready" then
    if k == "LEFT" or k == "RIGHT" or k == "UP" or k == "DOWN" then
      su.index = 3 - (su.index or 1); render(); return
    end
    if k == "c" or k == "ENTER" then
      local idx = su.index or 1
      if su.phase == "available" then
        if idx == 2 then SelfUpdate.download() else su.dialog = false; render() end
      else
        if idx == 2 then SelfUpdate.restart_now() else su.dialog = false; render() end
      end
      return
    end
  elseif k == "c" or k == "ENTER" then
    su.dialog = false; render(); return
  end
  if k == "x" or k == "q" then su.dialog = false; render() end
end

local function key_handler(k)
  if state.goodbye then if Quit then Quit.goodbye_key(k) end; return end
  if state.bootanim and BootAnim and BootAnim.key(k) then return end
  -- AUDIT-4 UX-K: B remains the one immediate action while the listen-only
  -- screen is dark (and while the sleep warning is showing): stopping is safe
  -- and its stop path restores the screen.  Every other key is consumed below.
  if state.playing and not state.stopping and k == "x" then
    stop_playback()
    return
  end
  -- AUDIT-5 S1: analog sticks use separate raw keys (i/k/j/m).  While playing
  -- they are dropped here, BEFORE Power.ambient_key: a drifting stick must not
  -- wake a dark listen-only screen or extend the sleep warning (nor zap or
  -- touch any overlay).  Outside playback they map to the D-pad (UI-UX.md §4).
  local analog = ({ i = "UP", k = "DOWN", j = "LEFT", m = "RIGHT" })[k]
  if analog and state.playing then return end
  -- Sleep-dark wake (AUDIT-3 P4), the one-minute warning extend (AUDIT-4 R1)
  -- and listen-only wake (AUDIT-4 UX-K) live in power.lua.  Hardware volume
  -- VOLUME_UP/DOWN = R2/L2 via Volume.volume_key in every screen, before dispatch.
  if Power.ambient_key(k) then return end
  if k == "VOLUME_UP" or k == "VOLUME_DOWN" then Volume.volume_key(k == "VOLUME_UP" and "b" or "v"); return end
  if analog then k = analog end
  if state.splash then state.splash = false; render(); maybe_auto_start(); return end
  if state.auto_start then state.auto_start = false end
  if state.selfUpdate and state.selfUpdate.dialog then selfupdate_key(k); return end
  if state.confirm then confirm_key(k); return end
  if state.fail then fail_key(k); return end
  if state.groups then group_key(k); return end
  if state.hiddenLines then hidden_lines_key(k); return end
  if state.logView then log_key(k); return end
  if state.sourceAdd then source_add_key(k); return end
  if state.search then Search.key(k); return end
  if state.settings then settings_key(k); return end
  if state.sourcePicker then source_key(k); return end
  if state.about then
    require("about").key(Ctx, k)
    return
  end
  if state.menu then menu_key(k); return end
  if state.tabPicker then tab_picker_key(k); return end
  if state.picker then picker_key(k); return end
  if state.playing then
    if on_play_key(k) then return end
    return
  end
  if #allChannels == 0 then
    local fr = state.firstRun or { index = 1 }
    state.firstRun = fr
    if k == "LEFT" or k == "UP" then fr.index = ((fr.index - 2) % 3) + 1; render()
    elseif k == "RIGHT" or k == "DOWN" then fr.index = (fr.index % 3) + 1; render()
    elseif k == "c" or k == "ENTER" then
      if fr.index == 1 then AutoUpdate.start_recommended_download()
      elseif fr.index == 2 then open_add_source()
      else Quit.open_dialog("firstrun"); render() end
    elseif k == "p" then open_add_source()
    end
    return
  end
  if k == "UP" then move_row(-1)
  elseif k == "DOWN" then move_row(1)
  elseif k == "LEFT" then switch_tab(-1)
  elseif k == "RIGHT" then switch_tab(1)
  elseif k == "c" or k == "ENTER" then
    local rr = currentRows()
    if #rr == 0 then
      -- UX6: A on an empty 收藏/最近 jumps to the first real group.
      local gt = ModernUI.group_tabs()
      if #gt > 0 then
        state.tab = gt[1].id; state.row = 1; state.top = 1
        log("empty list -> group " .. tostring(state.tab))
        render()
      end
    else
      Overlays.arm_play_help(); play_selected()
    end
  elseif k == "f" then toggle_fav()
  elseif k == "l" then page_move(-1)
  elseif k == "r" then page_move(1)
  elseif k == "p" then open_picker()
  elseif k == "v" then Volume.volume_key("v")
  elseif k == "b" then Volume.volume_key("b")
  elseif k == "q" then state.menu = { index = 1 }; log("menu open"); render()
  elseif k == "z" then open_tab_picker()
  elseif k == "x" then -- B on the root list: no-op
  end
end

for _, k in ipairs(Config.ALL_KEYS) do
  if k == "q" then mp.add_forced_key_binding("q", "tern_q", function() Power.start_key_event({ event = "press" }, key_handler) end) else mp.add_forced_key_binding(k, "tern_" .. k, function() key_handler(k) end) end
end

-- Events carry the id of the playlist entry that produced them.  A late event
-- from the previous channel/line must never touch the new stream (audit F5).
local function event_current(e)
  local eid = e and e.playlist_entry_id
  -- Real mpv only populates playlist_entry_id on start-file/end-file. The
  -- file-loaded and playback-restart events carry no id, but are ordered after
  -- their own start-file; accept them only once a current entry id exists.
  if eid ~= nil then return state.entryId ~= nil and eid == state.entryId end
  return state.entryId ~= nil
end

local function handle_stream_failure(reason)
  if not state.playing or state.stopping then return end
  state.loaded = false
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.bufferGiveUpAt = nil; state.bufferAnchor = nil
  state.connecting = nil; state.connectingSeq = state.connectingSeq + 1
  state.zapPending = nil; state.zapStarting = false
  state.paused = false
  local row = state.playRow
  if reason == "eof" and row and not state.retrySameLine then
    log("eof reconnect same line " .. tostring(state.lineIdx))
    play_line(row, state.lineIdx, true)
    Overlays.show_play_message("播放中断，正在重连…")
    return
  end
  try_next_line(reason)
end

mp.register_event("start-file", function(e)
  if not state.playing or state.stopping then return end
  local eid = e and e.playlist_entry_id
  if eid ~= nil then
    state.entryId = eid
    log("start-file entry=" .. tostring(eid))
  end
end)

mp.register_event("file-loaded", function(e)
  if not state.playing or state.stopping then return end
  if not event_current(e) then log("ignoring stale file-loaded entry=" .. tostring(e and e.playlist_entry_id)); return end
  -- file-loaded only means the file was opened; playback-restart is the first
  -- point where a picture exists, so all 'opened' work happens there (F6).
  log("file-loaded")
end)

mp.register_event("playback-restart", function(e)
  if not state.playing or state.stopping then return end
  if not event_current(e) then log("ignoring stale playback-restart entry=" .. tostring(e and e.playlist_entry_id)); return end
  if state.loaded then return end
  state.loaded = true
  state.connecting = nil; state.connectingSeq = state.connectingSeq + 1
  state.zapPending = nil; state.zapStarting = false
  state.buffering = false; state.bufferSeq = state.bufferSeq + 1
  log("playback-restart")
  -- N1: after a stable period, forget earlier failed lines and allow the next
  -- normal EOF to reconnect in place again.  Without this, a few ordinary drops
  -- over an evening exhaust every line and produce a false 'can't play' screen.
  local stableSeq = state.watchSeq
  mp.add_timeout(Config.STABLE_RESET_SECONDS, function()
    if state.playing and not state.stopping and state.loaded and state.watchSeq == stableSeq then
      state.tried = { [state.lineIdx] = true }
      state.retrySameLine = false
      log("stable playback " .. tostring(Config.STABLE_RESET_SECONDS) .. "s; line-try memory reset to line " .. tostring(state.lineIdx))
    end
  end)
  local r = state.playRow
  if r then
    state.lastRow = r
    local ch = channels[r.lines[state.lineIdx] or 0] or channels[r.first]
    if ch and settings.goodlines then goodlines[r.key] = ch.url; save_goodlines() end
    if ch then save_resume(ch, r) end
  end
  if state.bench_play then
    log(string.format("[bench] play-to-loaded: %d ms", Util.uptime_ms() - state.bench_play))
    state.bench_play = nil
  end
  if state.bench_zap then
    log(string.format("[bench] zap-to-loaded: %d ms", Util.uptime_ms() - state.bench_zap))
    state.bench_zap = nil
  end
  if state.stats then Overlays.sample_play_stats() end
  show_channel_banner()
  if state.help_pending then
    state.help_pending = false
    Overlays.show_play_help()
  end
  if BootAnim then BootAnim.on_playback_restart() end
end)

mp.observe_property("paused-for-cache", "bool", function(_, val)
  if not state.playing or state.stopping or not state.loaded then return end
  local seq = state.watchSeq
  if val then
    if state.buffering then return end
    state.buffering = true
    state.bufferingVisible = false
    state.bufferStarted = Util.uptime_ms()
    state.bufferSeq = state.bufferSeq + 1
    local bseq = state.bufferSeq
    log("buffer stall line " .. tostring(state.lineIdx) .. " after playback started")
    -- UI-UX.md §5.4: show the buffering card after 1 s without data.
    mp.add_timeout(1.0, function()
      if state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq then
        state.bufferingVisible = true
        draw_play_overlay()
      end
    end)
    local r = state.playRow
    local count = r and #(r.lines or {}) or 0
    local can = settings.auto_failover and count > 1
    if can then
      state.bufferGiveUpAt = nil
      mp.add_timeout(Config.BUFFER_SWITCH_SECONDS, function()
        if state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq then
          log("buffer timeout after " .. tostring(Config.BUFFER_SWITCH_SECONDS) .. "s; trying next line")
          state.buffering = false; state.bufferSeq = state.bufferSeq + 1
          state.bufferGiveUpAt = nil; state.bufferAnchor = nil
          try_next_line("stall")
        end
      end)
    else
      -- N4: there is no other line to try.  Do not show a 12 s promise and then
      -- fail; wait up to BUFFER_LONG_SECONDS and extend whenever the demuxer
      -- cache is actually growing (data is still arriving, just slowly).
      state.bufferAnchor = tonumber(mp.get_property("demuxer-cache-duration")) or 0
      state.bufferGiveUpAt = Util.uptime_ms() + Config.BUFFER_LONG_SECONDS * 1000
      local function poll_long_wait()
        if not (state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq) then return end
        local buf = tonumber(mp.get_property("demuxer-cache-duration")) or 0
        if buf > (state.bufferAnchor or 0) + 0.2 then
          state.bufferAnchor = buf
          state.bufferGiveUpAt = Util.uptime_ms() + Config.BUFFER_LONG_SECONDS * 1000
          log("buffer wait extended; cache growing to " .. string.format("%.1f", buf) .. "s")
          if state.bufferingVisible then draw_play_overlay() end
        end
        if Util.uptime_ms() >= (state.bufferGiveUpAt or 0) then
          log("buffer wait limit after " .. tostring(Config.BUFFER_LONG_SECONDS) .. "s; trying next line")
          state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil
          state.bufferGiveUpAt = nil; state.bufferSeq = state.bufferSeq + 1
          try_next_line("stall")
        else
          mp.add_timeout(5.0, poll_long_wait)
        end
      end
      mp.add_timeout(5.0, poll_long_wait)
    end
  elseif state.buffering then
    state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
    state.bufferGiveUpAt = nil; state.bufferAnchor = nil
    log("buffer recovered")
    draw_play_overlay()
  end
end)

mp.register_event("end-file", function(e)
  local reason = tostring(e.reason or "")
  -- AUDIT-3 log clarity: mpv's empty error field is not an error.  Say so
  -- explicitly and mark app-requested stops as normal, instead of printing
  -- `error=` (which reads like "stop=error").
  local err = tostring(e.error or "")
  if err == "" then err = "none" end
  if reason == "stop" then
    log("end-file reason=stop error=" .. err .. " (stop requested; normal)")
  else
    log("end-file reason=" .. reason .. " error=" .. err)
  end
  if state.stopping then finish_stop(); return end
  if not state.playing then return end
  if not event_current(e) then
    log("ignoring stale end-file entry=" .. tostring(e and e.playlist_entry_id) .. " reason=" .. reason)
    return
  end
  if reason == "error" or reason == "eof" then
    handle_stream_failure(reason)
  end
end)

-- AUDIT-4 R2: late-bound module callbacks.  Every function referenced by the
-- feature modules is defined by this point; modules look them up at call time.
Ctx.render = render; Ctx.key_handler = key_handler
Ctx.save_settings = save_settings
Ctx.list_sources = list_sources
Ctx.load_source = load_source
Ctx.play_row = play_row
Ctx.stop_playback = stop_playback
Ctx.toast = Overlays.toast
Ctx.play_by_key = play_by_key
Ctx.save_playback_state = save_playback_state
-- In-app app updates: after every late-bound callback above, before testapi and
-- the first render.  The module owns state.selfUpdate and the staged update files.
SelfUpdate = require("selfupdate").new(Ctx)
Ctx.SelfUpdate = SelfUpdate
-- LAUNCH-ABOUT-MUTE: boot animation, quit/goodbye and mute wiring.  These are
-- constructed after every late-bound callback above and before the first render.
BootSeq = require("bootseq").new(Ctx)
BootModern = require("bootmodern").new(Ctx)
BootSound = require("bootsound").new(Ctx)
BootAnim = require("bootanim").new(Ctx)
Quit = require("quit").new(Ctx)
Volume = require("volume").new(Ctx); MemTrim = require("memtrim").new(Ctx)
Ctx.BootSeq, Ctx.BootModern, Ctx.BootSound, Ctx.BootAnim, Ctx.Quit, Ctx.volume = BootSeq, BootModern, BootSound, BootAnim, Quit, Volume
Ctx.quit_app = function(reason) return Quit.quit_app(reason) end
Ctx.boot_setup = function() new_settings_state("play"); render() end
Ctx.start_auto_play = function() maybe_auto_start(true) end
Ctx.after_reveal = function() if state.playing then draw_play_overlay() end end
-- AUDIT-5 S2: clear the list when the last source is deleted (linksources).
Ctx.clear_channels = function()
  allChannels = {}; channels = {}; allRows = {}; tabs = lib.tabs({})
  state.tab = tabs[1] and tabs[1].id or "fav"; state.row = 1; state.top = 1
  state.loadError = nil; state.radioMode = false; sourceName = Util.basename("")
end

-- AUDIT-5 S3: harness-only test interface (src/testapi.lua); no UI code reads it.
require("testapi").register({ state = state, settings = settings, SettingsKit = SettingsKit, ModernUI = ModernUI, render = render,
  draw_bitmap_list = draw_bitmap_list, draw_bitmap_modal = draw_bitmap_modal, draw_bitmap_splash = draw_bitmap_splash, draw_bitmap_volume = draw_bitmap_volume, draw_play_overlay = draw_play_overlay, draw_modern_overlay = draw_modern_overlay,
  draw_play_stats = draw_play_stats, draw_modern_volume_osd = draw_modern_volume_osd, draw_volume_osd = draw_volume_osd, show_volume_osd = show_volume_osd, overlay_style = overlay_style, add_overlay_box = add_overlay_box, play_help_text = play_help_text, toggle_play_info = toggle_play_info, toggle_play_help = toggle_play_help,
  show_channel_banner = show_channel_banner, toggle_fav = toggle_fav, play_line = play_line, try_next_line = try_next_line, fail_list = fail_list, build_log_view = build_log_view, source_add_submit = source_add_submit, update_all_sources = update_all_sources, open_add_source = open_add_source,
  Overlays = Overlays, AutoUpdate = AutoUpdate, SelfUpdate = SelfUpdate, BootAnim = BootAnim, Quit = Quit, Volume = Volume, Power = Power, MemTrim = MemTrim, Ctx = Ctx,
  BootSeq = BootSeq, BootModern = BootModern, BootSound = BootSound, list_sources = list_sources, load_source = load_source, get_channels = function() return channels end, get_rows = function() return allRows end, currentRows = currentRows })

mp.set_property_number("volume", settings.volume)
apply_playback_options()
mp.register_event("shutdown", function() Power.set_backlight_off(false) end)
if settings.source and settings.source ~= "" and settings.source ~= Config.PLAYLIST then
  local sfh = io.open(settings.source, "r")
  if sfh then sfh:close(); load_source(settings.source); log("restored saved source " .. settings.source)
  else settings.source = ""; save_settings(); log("saved source missing; using " .. Config.PLAYLIST) end
end
rebuild_row_mode()
if settings.start_mode == "first" then
  local firstTab = nil
  for _, tt in ipairs(tabs) do if not tt.virtual then firstTab = tt; break end end
  if firstTab then state.tab = firstTab.id; state.row = 1; state.top = 1; state.lineIdx = 1 end
  log("start mode: first channel")
else
  resume_apply()
end
log("Tern TV " .. (Util.display_version and Util.display_version(Config) or (Config.APP_VERSION .. " (" .. Config.APP_BUILD .. ")")) .. " start — source=" .. Config.PLAYLIST .. " channels=" .. #channels .. " rows=" .. #allRows .. " tabs=" .. #tabs .. " timeout=" .. tostring(settings.timeout) .. " theme=" .. tostring(settings.theme))
-- An update restart skips the splash and resumes the channel after the first render.
local update_restart = SelfUpdate.pending_restart()
local boot_mode = (not update_restart) and BootAnim.want_boot() or "off"
if boot_mode == "simple" and settings.theme ~= "modern" then
  -- Legacy 简洁 card (retro themes; TERN_SPLASH_MS=0 is handled by want_boot).
  local env_splash_ms = os.getenv("TERN_SPLASH_MS")
  local splash_ms = tonumber(env_splash_ms) or ((tonumber(settings.splash_seconds) or 1) * 1000)
  state.splash = true
  state.splashStarted = Util.uptime_ms()
  state.splashMs = math.max(0, splash_ms)
  log("splash: duration=" .. tostring(math.max(0, splash_ms)) .. "ms detail=" .. (settings.splash_detail and "on" or "off"))
  mp.add_timeout(math.max(0, splash_ms) / 1000, function()
    if state.splash then state.splash = false; if not state.playing then render() end; maybe_auto_start() end
  end)
  -- Repaint the splash (~12 fps) so its mascot idle animation stays alive; the
  -- checklist/progress itself is static and real (all complete, UX-E).
  local function splash_tick()
    if not state.splash then return end
    if not state.playing then render() end
    mp.add_timeout(0.08, splash_tick)
  end
  mp.add_timeout(0.08, splash_tick)
elseif boot_mode == "anim" or boot_mode == "simple" then
  BootAnim.start(boot_mode, { auto = settings.start_mode == "auto" and not update_restart })
end
state.auto_start = (settings.start_mode == "auto")
if status.jit_off then
  -- Selective: keep JIT for Canvas/bitmap loops, disable it for the tv.lua
  -- render entry points.  Scoped in a function to stay under the main-chunk
  -- 200-local limit (uiux11 hit it once already).
  (function()
    local offs = { draw_bitmap_volume, draw_bitmap_list, draw_bitmap_modal, draw_bitmap_splash,
      draw_play_stats, draw_modern_overlay, draw_play_overlay, draw_modern_volume_osd, draw_volume_osd, render,
      Overlays.draw_play_stats, Overlays.draw_modern_overlay, Overlays.draw_play_overlay,
      Overlays.draw_modern_volume_osd, Overlays.draw_volume_osd }
    for _, f in ipairs(offs) do if type(f) == "function" then pcall(jit.off, f, true) end end
    log("LuaJIT " .. tostring(status.jit_version) .. " arm64: JIT disabled for UI render functions (ARM64 miscompile workaround)")
  end)()
end
do
  local boot_render_t0 = Util.uptime_ms()
  render()
  state.boot_ms = math.floor(Util.uptime_ms() - Util.BOOT_UPTIME_MS)
  log(string.format("[bench] startup: %d ms since script load; render %d ms", state.boot_ms, Util.uptime_ms() - boot_render_t0))
end
SelfUpdate.on_started()
if BootAnim.active() then BootAnim.after_first_frame() end
if settings.start_mode == "auto" and not BootAnim.active() then mp.add_timeout(0.35, maybe_auto_start) end
if settings.auto_update then mp.add_timeout(1.5, AutoUpdate.run) end
if os.getenv("TERN_SELFUPDATE_AUTOCHECK") ~= "0" then mp.add_timeout(15, SelfUpdate.maybe_auto_check) end
