-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV — mpv-hosted Lua live-TV UI (modern ASS + retro bitmap renderers).
-- Entry point: list ↔ playback, with settings, line picker, dialogs, five themes,
-- source switching/updating, add-source and logs. Hardware decode is opt-in.
-- AUDIT-4 R2: configuration lives in config.lua, pure/file helpers in util.lua
-- and the power, line-check, search, auto-update and overlay features in their
-- own modules under src/.  This chunk only wires them and holds the screens.
package.path = (os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv") .. "/src/?.lua;" .. package.path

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
  listenSeq = 0, listenPending = false, listenDark = false, listenPeek = false,
  sleepWarn = false, sleepDark = false, sleepFade = nil,
  autoUpdateSeq = 0, updateBusy = false, autoReloadPending = false,
  search = nil, lineCheck = nil, lineCheckSeq = 0, lineTimes = {}, lineTimesDisk = nil,
  searchLast = "", searchLastPath = Config.HOME .. "/search_last.txt" }

local function currentRows() return lib.filterRows(allRows, state.tab) end
local ov = mp.create_osd_overlay("ass-events")
ov.res_x = Config.W; ov.res_y = Config.H; ov.z = 10
local vol_ov = mp.create_osd_overlay("ass-events")
vol_ov.res_x = Config.W; vol_ov.res_y = Config.H; vol_ov.z = 12
local settings = { theme = "modern", timeout = 20, goodlines = true, show_numbers = true, row_mode = "channel", scanlines = false, splash = true, splash_seconds = 1, splash_detail = true, hide_groups = "", start_mode = "resume", channel_banner = true, play_hints = "on", volume_scope = "play", auto_failover = true, aspect = "keep", bitrate = 0, decode = "quality", play_info = "off", hwdec = false, sleep_timer = 0, auto_update = false, volume_level = false, listen_only = false, sleep_end = "stop", volume = 80, source = "" }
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
      elseif k == "splash" then settings.splash = (v == "1" or v == "true")
      elseif k == "splash_seconds" then settings.splash_seconds = tonumber(v) or settings.splash_seconds
      elseif k == "splash_detail" then settings.splash_detail = (v == "1" or v == "true")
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
if settings.splash_seconds ~= 1 and settings.splash_seconds ~= 2 and settings.splash_seconds ~= 3 and settings.splash_seconds ~= 5 then settings.splash_seconds = 1 end
if settings.splash_detail ~= true then settings.splash_detail = false end
local render, SettingsKit, ModernUI

-- AUDIT-4 R2: shared context for the feature modules.  Tables are shared;
-- callbacks are attached after their definitions below (late-bound via Ctx).
-- Each module lives in its own file and is require()-able on its own.
local Ctx = {
  state = state, settings = settings, U = U, Mascot = Mascot, Bitmap = Bitmap,
  Config = Config, Util = Util, log = log, ov = ov, vol_ov = vol_ov,
  get_channels = function() return channels end,
  get_rows = function() return allRows end,
  get_tabs = function() return tabs end,
  current_rows = currentRows,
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
state.listen_wake = Power.listen_wake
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
    "sleep_end=" .. tostring(settings.sleep_end or "stop"),
    "volume=" .. tostring(settings.volume), "source=" .. tostring(settings.source or ""),
  }
  Util.write_atomic(Config.SETTINGS_PATH, table.concat(lines, "\n") .. "\n")
end
local function schedule_settings_save(delay)
  state.volumeSaveSeq = state.volumeSaveSeq + 1
  local seq = state.volumeSaveSeq
  mp.add_timeout(delay or 2.0, function()
    if state.volumeSaveSeq == seq then save_settings() end
  end)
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
  local text = tostring(total) .. " 条线路"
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
      if line ~= "" and not seen[line] then seen[line] = true; list[#list + 1] = line end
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
    sourceName = Util.basename(path); Config.PLAYLIST = path
    allChannels = {}; channels = {}; allRows = {}; tabs = lib.tabs({})
    state.tab = tabs[1] and tabs[1].id or "fav"; state.row = 1; state.top = 1
    state.loadError = "节目源解析失败，请更换节目源"
    return true
  end
  sourceName = Util.basename(path); Config.PLAYLIST = path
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

local function draw_bitmap_volume(c)
  if not state.volumeOsd or settings.volume_scope ~= "both" then return end
  local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
  local w, h = 190, 26
  local x, y = 512 - 13 - w, 12
  c:fill(x, y, w, h, "panel")
  c:frame(x, y, w, h, "accent")
  c:fill(x + 9, y + 9, 4, 8, "text")
  c:fill(x + 13, y + 8, 2, 10, "text")
  c:fill(x + 15, y + 6, 2, 14, "text")
  c:fill(x + 17, y + 4, 2, 18, "text")
  c:fill(x + 19, y + 3, 2, 20, "text")
  c:text(x + 26, y + 5, "音量", "text")
  local blocks, bw, gap, bx, by, bh = 20, 3, 1, x + 64, y + 9, 9
  local fill = math.min(blocks, math.floor((v + 2.5) / 5))
  for i = 1, blocks do
    c:fill(bx + (i - 1) * (bw + gap), by, bw, bh, (i <= fill) and "title" or "dim")
  end
  local pct = string.format("%d%%", v)
  c:text(x + w - 8 - c:width(pct), y + 5, pct, "text")
end

local function draw_bitmap_list()
  if not Bitmap then return false end
  local ok, err = xpcall(function()
    local rows = currentRows(); clamp_view(rows)
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D/UX-N: every mono channel name is drawn in the 16 px Unifont face,
    -- so fit/measure names with the same font choice as name_text().
    local function fit_name(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX5: retro first run is the same card as modern: no tab strip, no empty
    -- side panel, title once, the 需要联网 and /storage/roms/TV/ lines, same buttons.
    -- AUDIT-5 F1: first run means no source at all; hiding every line keeps the
    -- normal list (with its START menu) so 已隐藏线路 can be restored.
    if #allChannels == 0 then
      local fr = state.firstRun or { index = 1 }; state.firstRun = fr
      local err = state.loadError
      c:fill(0, 0, 512, 52, "panel2")
      c:text(4, 5, fit(err and "无法读取节目源" or "还没有节目源", 300), "title")
      c:frame(2, 52, 508, 300, "frame")
      if Mascot then Mascot.bitmap(c, settings.theme, "perch_cute", 364, 190, 4) end
      c:text(16, 68, fit(err or "下载推荐源后就可以开始看电视，需要联网。", 480), "text")
      c:text(16, 98, fit("也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", 480), "dim")
      local sp = state.sourcePicker
      if sp and sp.msg and sp.msg ~= "" then c:text(16, 130, fit(sp.msg, 480), "accent") end
      local labels = { "下载推荐源", "输入链接", "退出" }
      local bx = 16
      for i, label in ipairs(labels) do
        local bw = c:width(label) + 16
        if i == fr.index then c:fill(bx, 164, bw, 22, "focusBg") else c:frame(bx, 164, bw, 22, "frame") end
        c:text(bx + 8, 168, label, i == fr.index and "focusFg" or "text")
        bx = bx + bw + 8
      end
      c:fill(0, 364, 512, 20, "panel2"); c:frame(0, 364, 512, 20, "frame")
      if state.toast then c:text(4, 367, fit(state.toast, 504), "warn")
      elseif sp and sp.busy then c:text(4, 367, "B 取消更新", "text")
      else c:text(4, 367, "←→ 选择  A 确定", "text") end
      draw_bitmap_volume(c)
      local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
      if not pok then error(perr or "present failed") end
      return
    end
    -- UI-UX.md §7: same content and wording as modern, pixel look retained.
    local gtabs = ModernUI.group_tabs()
    local gidx, gtotal = 0, #gtabs
    for i, t in ipairs(gtabs) do if t.id == state.tab then gidx = i end end
    local right = (gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local headTitle = sourceName
    if #allChannels == 0 then headTitle = state.loadError and "无法读取节目源" or "还没有节目源"; right = "" end
    local clocktext = Power.clock_battery_text()
    if clocktext ~= "" then right = (right ~= "" and (right .. "   " .. clocktext)) or clocktext end
    -- Retro canvas pixels are doubled on the 1024x768 screen, so sleek x1 here
    -- is the same 46x32 screen size as modern's sleek x2 (user feedback: the
    -- retro corner logo must not be twice as large as modern).  With a 16 px
    -- logo the original 52 px header and tab positions fit again.
    c:fill(0, 0, 512, 52, "panel2")
    local headX = 4
    if Mascot then
      local mw, mh = Mascot.size(settings.theme, "sleek", 1)
      Mascot.bitmap(c, settings.theme, "sleek", 4, math.floor(5 + (16 - mh) / 2), 1)
      headX = 4 + mw + 5
    end
    local titleMax = 300 - (headX - 4)
    if right ~= "" then titleMax = math.min(titleMax, 508 - c:width(right) - headX - 8) end
    if titleMax < 60 then titleMax = 60 end
    c:text(headX, 5, fit(headTitle, titleMax), "title")
    if right ~= "" then c:text(508 - c:width(right), 5, right, "accent") end
    local idx = 1
    for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
    if #tabs > 0 then
      -- UI-UX.md §7: underline the current tab and fit the strip to the 512 px
      -- virtual canvas; the glyph atlas has no heart, so retro uses its diamond.
      local maxw = 504
      local function tw(i) return c:width(fit(ModernUI.display_group(tabs[i].label or tabs[i].id), 110)) end
      local function span_width(a, b)
        local total = 0
        for i = a, b do total = total + tw(i) + ((i < b) and 10 or 0) end
        if a > 1 then total = total + c:width("<") + 8 end
        if b < #tabs then total = total + c:width(">") + 8 end
        return total
      end
      local first, last = idx, idx
      local grew = true
      while grew do
        grew = false
        if first > 1 and span_width(first - 1, last) <= maxw then first = first - 1; grew = true end
        if last < #tabs and span_width(first, last + 1) <= maxw then last = last + 1; grew = true end
      end
      local x = 4
      if first > 1 then c:text(x, 30, "<", "accent"); x = x + c:width("<") + 8 end
      for i = first, last do
        local lab = fit(ModernUI.display_group(tabs[i].label or tabs[i].id), 110)
        local on = (i == idx)
        -- Original 52 px header geometry: glyph rows 29..44, clear row 45,
        -- underline 46..47, divider 49.
        c:text(x, 29, lab, on and "title" or "accent")
        if on then c:fill(x - 2, 46, c:width(lab) + 4, 2, "accent") end
        x = x + c:width(lab) + 10
      end
      if last < #tabs then c:text(x, 30, ">", "accent") end
    end
    c:fill(4, 49, 504, 1, "dim")
    -- UX6: empty favourites/recents use the full pane; no empty side panel.
    if #rows > 0 then
      c:frame(2, 52, 310, 300, "frame")
      c:frame(316, 52, 194, 300, "frame")
    else
      c:frame(2, 52, 508, 300, "frame")
    end
    if #rows == 0 then
      local msg
      if #allChannels > 0 and #channels == 0 then msg = "所有线路已隐藏。按 START → 设置 → 维护 恢复。"
      elseif gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      c:text(16, 68, fit(msg, 480), "dim")
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", Util.uptime_ms())
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 512 - 16 - mw, 190, 4)
      end
    else
      local last = math.min(#rows, state.top + Config.SHOW - 1)
      for i = state.top, last do
        local r = rows[i]
        local y = 57 + (i - state.top) * 19
        local sel = (i == state.row)
        if sel then c:fill(3, y - 1, 308, 18, "focusBg") end
        local fg = sel and "focusFg" or "text"
        local value = ModernUI.row_value(r)
        local vw = value ~= "" and (c:width(value) + 6) or 0
        local prefix = ""
        if state.lastKey and r.key == state.lastKey then prefix = prefix .. "► " end
        if lib.isFavorite(r.key) then prefix = prefix .. "♦ " end
        local tx = settings.show_numbers and 46 or 6
        local pw = c:width(prefix)
        local name = fit_name(ModernUI.display_name(r.name or r.key or ""), 306 - tx - vw - pw)
        if settings.show_numbers then
          local ns = tostring(i)
          c:text(38 - c:width(ns), y, ns, sel and "focusFg" or "dim")
        end
        if prefix ~= "" then c:text(tx, y, prefix, fg) end
        ModernUI.name_text(c, tx + pw, y, name, fg)
        if value ~= "" then c:text(306 - c:width(value), y, value, sel and "focusFg" or "accent") end
      end
      local r = rows[state.row]
      if r then
        local nameLines, cur = {}, {}
        for _, ch in ipairs(Util.utf8chars(ModernUI.display_name(r.name or r.key or ""))) do
          if #cur > 0 and ModernUI.name_width(c, table.concat(cur) .. ch) > 178 then
            nameLines[#nameLines + 1] = table.concat(cur); cur = {}
          end
          cur[#cur + 1] = ch
        end
        if #cur > 0 then nameLines[#nameLines + 1] = table.concat(cur) end
        if #nameLines == 0 then nameLines[1] = "" end
        if #nameLines > 4 then nameLines = { nameLines[1], nameLines[2], nameLines[3], fit_name(nameLines[4] .. "…", 178) } end
        local dy = 58
        for _, nl in ipairs(nameLines) do ModernUI.name_text(c, 324, dy, nl, "title"); dy = dy + 22 end
        dy = dy + 8
        local graw = r.group or "未分组"
        local gres = ModernUI.group_resolution(graw)
        if gres then
          c:text(324, dy, fit(ModernUI.display_group(graw), 176 - c:width(gres) - 6), "accent")
          c:text(508 - c:width(gres), dy, gres, "dim")
        else
          c:text(324, dy, fit(ModernUI.display_group(graw), 176), "accent")
        end
        dy = dy + 22
        local lineinfo = tostring(tonumber(r.count) or 1) .. " 条线路"
        local gi = goodline_index(r)
        if gi then lineinfo = lineinfo .. "，优先第 " .. tostring(gi) .. " 条" end
        c:text(324, dy, fit(lineinfo, 176), "text"); dy = dy + 22
        local rname = tostring(r.name or "")
        local geo, not24 = rname:find("[Geo-blocked]", 1, true) ~= nil, rname:find("[Not 24/7]", 1, true) ~= nil
        if geo then c:text(324, dy, "限地区", "danger"); dy = dy + 22 end
        if not24 then c:text(324, dy, "非全天播出", "text"); dy = dy + 22 end
        if lib.isFavorite(r.key) then c:text(324, dy, "已收藏", "accent"); dy = dy + 22 end
        if state.lastKey == r.key then c:text(324, dy, "上次播放", "accent"); dy = dy + 22 end
        if Mascot then
          local mw, mh = Mascot.size(settings.theme, "glide_up", 4, true)
          if dy <= 344 - mh - 6 then
            Mascot.bitmap(c, settings.theme, "glide_up", 504 - mw, 344 - mh, 4, true)
          end
        end
      end
    end
    c:fill(0, 364, 512, 20, "panel2")
    c:frame(0, 364, 512, 20, "frame")
    if state.toast then
      c:text(4, 367, fit(state.toast, 504), "warn")
    else
      local hint
      if #rows == 0 then
        local gt = ModernUI.group_tabs()
        if #gt > 0 then
          hint = "A 去看 " .. ModernUI.display_group(gt[1].label or gt[1].id) .. "  ←→ 分组  SELECT 全部分组  START 菜单"
        else hint = "←→ 分组  START 菜单" end
      else
        -- UX5: same hint set as modern, including L1/R1 翻页 and 全部分组.
        hint = "A 播放 X 线路 Y 收藏 ←→ 分组 L1/R1 翻页 SELECT 全部分组 START 菜单"
      end
      c:text(4, 367, fit(hint, 504), "text")
    end
    draw_bitmap_volume(c)
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end, function(e) return tostring(e) .. "\n" .. debug.traceback("", 2) end)
  if ok then
    bitmap_present = true
    pcall(function() ov:remove() end)
    return true
  end
  log("bitmap list render failed: " .. tostring(err))
  return false
end
local function draw_bitmap_modal()
  if not Bitmap then return false end
  local ok, err = xpcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D/UX-N: fit a channel name with the same font decision name_text()
    -- uses (all mono names use the 16 px Unifont face).
    local function fit_name(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local function shell(title, hint, name_title, right)
      c:fill(4, 4, 504, 376, "panel")
      c:frame(4, 4, 504, 376, "frame")
      -- AUDIT-5 F1: optional right-aligned count (picker line count / hidden count).
      local titleMax = 490
      if right and right ~= "" then
        local rw = c:width(right)
        c:text(500 - rw, 8, right, "accent")
        titleMax = math.max(120, 490 - rw - 12)
      end
      -- UX-N: a picker title contains a channel name, so in mono it is drawn
      -- and fitted in the same 16 px Unifont face as every other channel name.
      if name_title then
        ModernUI.name_text(c, 12, 8, fit_name(title, titleMax), "title")
      else
        c:text(12, 8, fit(title, titleMax), "title")
      end
      c:fill(12, 28, 488, 1, "frame")
      c:fill(12, 356, 488, 1, "frame")
      c:text(12, 362, fit(hint, 488), "text")
    end
    local function button(x, y, w, label, focused)
      if focused then c:fill(x, y, w, 20, "focusBg") else c:fill(x, y, w, 20, "panel2") end
      c:frame(x, y, w, 20, focused and "focusBg" or "frame")
      c:text(x + math.floor((w - c:width(label)) / 2), y + 2, label, focused and "focusFg" or "text")
    end
    if state.search then
      local s = state.search
      if s.results then
        shell("搜索结果 — " .. fit(s.text ~= "" and s.text or "?", 60), "↑↓ 选择  A 播放  B 返回搜索  L1/R1 翻页")
        local n = #s.results; local show = 12
        local top = math.max(1, math.min(s.top or 1, math.max(1, n - show + 1)))
        local last = math.min(n, top + show - 1)
        for i = top, last do
          local r = s.results[i]
          local y = 38 + (i - top) * 24
          local sel = (i == s.index)
          if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
          local nlines = tonumber(r.count) or #(r.lines or {})
          -- UX-D: the count column ends at x=496: 8 px of right padding inside the
          -- 504 px content area (the selected row band ends at x=501), so the last
          -- glyph is never clipped white-on-white at the frame.  Names keep a 28 px gap.
          local val = fit(ModernUI.display_group(r.group or "未分组") .. " · " .. tostring(nlines) .. " 条", 120)
          local vw = c:width(val)
          local pref = (state.lastRow and r.key == state.lastRow.key and (r.group or "") == (state.lastRow.group or "")) and "► " or ""
          local pw = c:width(pref)
          local nm = fit_name(ModernUI.display_name(r.name or r.key or ""), math.max(60, 452 - vw - pw))
          if pref ~= "" then c:text(16, y, pref, sel and "focusFg" or "text") end
          ModernUI.name_text(c, 16 + pw, y, nm, sel and "focusFg" or "text")
          c:text(496 - vw, y, val, sel and "focusFg" or "accent")
        end
        if n == 0 then c:text(16, 44, "没有找到匹配的频道", "dim") end
      else
        shell("搜索频道", "A 输入  X 删除  SELECT 清空  START 查看  B 返回")
        local shown = s.text ~= "" and s.text or "输入英文或拼音：cctv5 / chongqing / cq"
        local chars = Util.utf8chars(shown)
        while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
        c:text(16, 38, table.concat(chars), s.text ~= "" and "text" or "dim")
        local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
        for r, row in ipairs(Config.SOURCE_KB_ROWS) do
          for col, key in ipairs(row) do
            local ch = s.shift and key:upper() or key
            local x = x0 + (col - 1) * (kw + gap)
            local y = gridY + (r - 1) * (kh + gap)
            local sel = (r == s.row and col == s.col)
            if sel then c:fill(x, y, kw, kh, "focusBg") else c:fill(x, y, kw, kh, "panel2") end
            c:frame(x, y, kw, kh, sel and "focusBg" or "frame")
            c:text(x + math.floor((kw - c:width(ch)) / 2), y + math.floor((kh - 16) / 2), ch, sel and "focusFg" or "text")
          end
        end
        local cnt = #Search.find_channels(s.text)
        local msg = s.text == "" and "支持英文、全拼和拼音首字母，空格和标点自动忽略"
          or (cnt > 0 and ("找到 " .. tostring(cnt) .. " 个频道 · START 查看") or "没有找到匹配的频道")
        c:text(16, 256, fit(msg, 480), cnt > 0 and "accent" or "dim")
        -- UX-I: the same pinyin help line the modern search view shows, under the count.
        local pinyinHint = "拼音可输入全拼、首字母或混合缩写（如 chongqing / cq / chongq）。"
        local hintW = c:width(pinyinHint)
        if hintW > 496 then pinyinHint = fit(pinyinHint, 496); hintW = c:width(pinyinHint) end
        c:text(math.max(8, math.floor((512 - hintW) / 2)), 282, pinyinHint, "dim")
      end
    elseif state.confirm then
      local cf = state.confirm
      shell(cf.title or "确认", "←→ 选择   A 确定   B 取消")
      -- AUDIT-5 F1: wrap long confirmation text (and its last-line warning) over
      -- as many lines as it needs instead of truncating it to one bitmap line.
      local clines = {}
      if cf.text and cf.text ~= "" then
        local cur = ""
        for _, ch in ipairs(Util.utf8chars(cf.text)) do
          if cur ~= "" and c:width(cur .. ch) > 480 then clines[#clines + 1] = cur; cur = ch else cur = cur .. ch end
        end
        if cur ~= "" then clines[#clines + 1] = cur end
      end
      local ty = 44
      for _, line in ipairs(clines) do c:text(16, ty, line, "text"); ty = ty + 22 end
      -- Short confirmations keep the original button row at y=90.
      local by = (#clines > 1) and math.max(90, 44 + #clines * 22 + 8) or 90
      button(30, by, 110, cf.cancel_label or "取消", cf.index == 1)
      button(160, by, 110, cf.ok_label or "确定", cf.index == 2)
    elseif state.fail then
      local f = state.fail
      shell(f.title or "播放失败", "←→ 选择   A 确定   B 返回列表")
      local fy = 40
      for _, line in ipairs(f.lines or { f.msg or "播放失败" }) do c:text(16, fy, fit(line, 480), "text"); fy = fy + 22 end
      if f.hint then c:text(16, fy + 6, fit(f.hint, 480), "dim") end
      button(16, 150, 110, "重新连接", f.index == 1)
      button(136, 150, 164, "播放下一个频道", f.index == 2)
      button(310, 150, 112, "返回列表", f.index == 3)
    elseif state.groups then
      local grp = state.groups
      local hs = Util.hidden_set(settings.hide_groups)
      shell("隐藏分组", "↑↓ 选择   A 隐藏/显示   B 返回")
      local n = #grp.list
      local top = grp.top or 1
      local last = math.min(n, top + 11)
      for i = top, last do
        local g = grp.list[i]
        local y = 38 + (i - top) * 24
        local sel = (i == grp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local mark = hs[g] and "已隐藏" or "显示中"
        c:text(16, y, fit(mark .. " " .. ModernUI.display_group(g), 480), sel and "focusFg" or (hs[g] and "dim" or "text"))
      end
      c:text(16, 330, string.format("已隐藏 %d / %d 组", Util.hidden_count(settings.hide_groups), n), "accent")
    elseif state.logView then
      local lv = state.logView
      local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - Config.LOG_ROWS + 1)))
      local last = math.min(#lv.lines, top + Config.LOG_ROWS - 1)
      local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
      local toggleLabel = (lv.source == "launcher.log") and "应用日志" or "mpv 日志"
      shell("运行日志 · " .. sourceLabel .. "（最新在前）", "↑↓ 滚动 L1/R1 翻页 Y " .. toggleLabel .. " A 刷新 B 返回")
      local pal = { normal = "text", play = "title", ui = "accent", bench = "dim", warn = "warn", danger = "danger" }
      for i = top, last do
        local row = lv.lines[i]
        local y = 38 + (i - top) * 20
        if row.time ~= "" then c:text(8, y, row.time, "dim") end
        c:text(124, y, fit(row.msg, 380), pal[row.kind] or "text")
      end
      if #lv.lines == 0 then c:text(16, 44, "暂无运行日志", "dim") end
      c:text(16, 326, (#lv.lines == 0) and "共 0 行" or string.format("第 %d-%d 行 / 共 %d 行", top, last, #lv.lines), "accent")
    elseif state.hiddenLines then
      -- AUDIT-5 F1: restore screen, same shape as 隐藏分组.
      local hl = state.hiddenLines
      shell("已隐藏线路", "↑↓ 选择   A 恢复   B 返回", false, tostring(#hiddenLines) .. " 条")
      local n = #hiddenLines
      if n == 0 then c:text(16, 44, "没有已隐藏的线路", "dim")
      else
        local top = hl.top or 1
        local last = math.min(n, top + 11)
        for i = top, last do
          local y = 38 + (i - top) * 24
          local sel = (i == hl.index)
          if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
          c:text(16, y, fit(hidden_line_label(hiddenLines[i]), 480), sel and "focusFg" or "text")
        end
      end
    elseif state.settings then
      local sc = state.settings
      local tab = sc.tab or "play"
      if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
      local rows = SettingsKit.rows(tab)
      if sc.index < 1 or sc.index > #rows then sc.index = 1 end
      local currow = rows[sc.index]
      local ahint = currow and currow.action and "A 确定" or (currow and Config.SETTINGS_TOGGLE_IDS[currow.id] and "A 切换" or nil)
      local shint = "↑↓ 选择  ←→ 修改  L1/R1 切换分类  " .. (ahint and (ahint .. "  ") or "") .. "B 返回"
      shell("设置", shint)
      local tx = 12
      for i, id in ipairs(SettingsKit.order) do
        local on = (id == tab)
        local label = SettingsKit.names[id]
        -- Raise the tab label 2 virtual px (glyph rows 30-45) and put the 2-row
        -- underline at y47-48: row 46 is a clear gap, same rule as group tabs.
        c:text(tx, 30, label, on and "title" or "accent")
        if on then c:fill(tx - 1, 47, c:width(label) + 2, 2, "accent") end
        tx = tx + c:width(label) + 12
      end
      for i, row in ipairs(rows) do
        local y = 56 + (i - 1) * 27
        local sel = (i == sc.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        local muted = row.dim and not sel
        local label = row.label .. (row.dim and (row.note or "") or "")
        local val = sel and ("← " .. row.value .. " →") or row.value
        c:text(16, y, fit(label, 300), sel and "focusFg" or (muted and "dim" or "text"))
        c:text(500 - c:width(val), y, val, sel and "focusFg" or (muted and "dim" or "accent"))
      end
      local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
      -- UX-M: with 10 play rows the selected band ends at y318, so keep the
      -- description a clear 7 px below it instead of sharing that last row.
      local descY = (#rows >= 10) and 326 or 318
      c:text(16, descY, fit(desc, 480), state.settingsMsg and "accent" or "dim")
    elseif state.sourceAdd then
      local ad = state.sourceAdd
      shell("添加节目源", "A 输入  X 删除  Y 大小写  SELECT 清空  START 确定  B 返回")
      local shown = ad.text ~= "" and ad.text or "（输入本地路径或 http(s) 链接）"
      local chars = Util.utf8chars(shown)
      while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
      c:text(16, 38, table.concat(chars), ad.text ~= "" and "text" or "dim")
      local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
      for r, row in ipairs(Config.SOURCE_KB_ROWS) do
        for col, key in ipairs(row) do
          local ch = ad.shift and key:upper() or key
          local x = x0 + (col - 1) * (kw + gap)
          local y = gridY + (r - 1) * (kh + gap)
          local sel = (r == ad.row and col == ad.col)
          if sel then c:fill(x, y, kw, kh, "focusBg") else c:fill(x, y, kw, kh, "panel2") end
          c:frame(x, y, kw, kh, sel and "focusBg" or "frame")
          c:text(x + math.floor((kw - c:width(ch)) / 2), y + math.floor((kh - 16) / 2), ch, sel and "focusFg" or "text")
        end
      end
      if ad.msg and ad.msg ~= "" then
        c:text(16, 256, fit(ad.msg, 480), "accent")
      else
        c:text(16, 256, "本地 .m3u/.m3u8/.txt 路径，或 http(s):// 链接", "dim")
      end
      if ad.shift then c:text(504 - c:width("大写"), 256, "大写", "accent") end
      if ad.error and ad.error ~= "" then c:text(16, 284, fit(ad.error, 480), "warn") end
    elseif state.sourcePicker then
      local sp = state.sourcePicker
      local n = #sp.list
      shell("节目源   共 " .. tostring(n) .. " 个", "↑↓ 选择  A 使用  X 添加  SELECT 删除  Y 全部更新  L1/R1 翻页  B 返回")
      local show = 11
      local top = math.max(1, math.min(sp.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for i = top, last do
        local path = sp.list[i]
        local y = 42 + (i - top) * 24
        local sel = (i == sp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = ((path == Config.PLAYLIST) and "► " or "") .. fit(Util.basename(path), 260)
        c:text(16, y, fit(label, 478), sel and "focusFg" or "text")
      end
      if sp.msg and sp.msg ~= "" then c:text(16, 340, fit(sp.msg, 478), "warn") end
    elseif state.about then
      shell("关于 Tern TV", "A / B 返回")
      local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
      local mpvshort = tostring(mpvver or ""):match("(%d+%.%d+)")
      c:text(16, 44, fit("Tern TV " .. Config.APP_VERSION .. " (" .. Config.APP_BUILD .. ") · " .. EDITION_LABEL, 480), "accent")
      c:text(16, 68, fit("播放器 mpv" .. (mpvshort and (" " .. mpvshort) or "") .. " · Lua UI · 1024×768", 480), "text")
      c:text(16, 92, fit("当前解码: " .. Overlays.decoder_label(), 480), "text")
      c:text(16, 116, "数据目录: " .. fit(Config.HOME, 360), "text")
      c:text(16, 140, fit("节目源 " .. tostring(#list_sources()) .. " 个 · 频道 " .. tostring(#channels) .. " 个", 480), "text")
      c:text(16, 164, "开源许可见 THIRD_PARTY.md", "dim")
      if Mascot then
        local f = Mascot.frame("idle_sleek", Util.uptime_ms())
        local mw, mh = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 500 - mw, 340 - mh, 4)
      end
    elseif state.menu then
      shell("Tern TV 菜单", "↑↓ 选择   A 确定   B 返回")
      local items = Config.MENU_ITEMS
      for i, label in ipairs(items) do
        local y = 44 + (i - 1) * 34
        local sel = (i == state.menu.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        c:text(28, y, label, sel and "focusFg" or "text")
      end
    elseif state.tabPicker then
      local tp = state.tabPicker
      local gtabs = ModernUI.group_tabs()
      local counts = ModernUI.group_counts()
      shell("全部分组   " .. tostring(#gtabs) .. " 组", "↑↓ 选择  L1/R1 翻页  A 打开  B 返回")
      local show = 12
      local top = math.max(1, math.min(tp.top or 1, math.max(1, #gtabs - show + 1)))
      local last = math.min(#gtabs, top + show - 1)
      for i = top, last do
        local t = gtabs[i]
        local y = 38 + (i - top) * 24
        local sel = (i == tp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = ((t.id == state.tab) and "► " or "") .. fit(ModernUI.display_group(t.label or t.id), 300)
        local val = tostring(counts[t.id] or 0) .. " 个"
        c:text(16, y, fit(label, 380), sel and "focusFg" or "text")
        c:text(504 - c:width(val), y, val, sel and "focusFg" or "accent")
      end
    elseif state.picker then
      local pr = state.picker.row
      local lc = state.lineCheck
      local phint = "↑↓ 选择  A 播放  Y 测线  SELECT 隐藏线路  B 返回  L1/R1 翻页"
      if lc and lc.row == pr and lc.busy then phint = "测线 " .. tostring(lc.done) .. "/" .. tostring(lc.total) .. " " .. phint end
      shell("线路选择 — " .. ModernUI.display_name(pr.name or ""), phint, true, picker_line_title(pr))
      local gi = goodline_index(pr)
      local fastest = LineCheck.fastest_line_index(pr)
      local order = LineCheck.line_order(pr)
      local n = #pr.lines
      local show = 12
      local top = math.max(1, math.min(state.picker.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for d = top, last do
        local i = order[d]
        local ci = pr.lines[i]
        local ch = channels[ci]
        local y = 38 + (d - top) * 24
        local sel = (d == state.picker.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local host = LineCheck.url_host(ch and ch.url or "")
        local tm = LineCheck.time_text(ch and ch.url)
        local prefix = ((gi == i) and "► " or "") .. "线路 " .. tostring(i) .. (tm ~= "" and (" · " .. tm) or "") .. ((i == fastest) and " · 最快" or "")
        local gap = "    "
        local text = prefix .. gap .. fit(host, math.max(40, 480 - c:width(prefix .. gap)))
        c:text(16, y, fit(text, 480), sel and "focusFg" or "text")
      end
      -- AUDIT-5 F1: the hide toast sits under the 12 visible rows.
      if state.toast then c:text(16, 330, fit(tostring(state.toast), 480), "warn") end
    else
      error("draw_bitmap_modal called without a modal state")
    end
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end, function(e) return tostring(e) .. "\n" .. debug.traceback("", 2) end)
  if ok then
    bitmap_present = true
    pcall(function() ov:remove() end)
    return true
  end
  log("bitmap modal render failed: " .. tostring(err))
  return false
end

local function draw_bitmap_splash()
  if not Bitmap then return false end
  local ok, err = pcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local started = state.splashStarted or Util.uptime_ms()
    local ms = tonumber(state.splashMs) or 1000
    local elapsed = math.max(0, Util.uptime_ms() - started)
    local detail = settings.splash_detail and true or false -- Lua: 0 is truthy; use a real boolean
    local rowsNow = currentRows()
    local sel = rowsNow[state.row]
    local selname = sel and ModernUI.display_name(sel.name or sel.key or "") or "-"
    local tlabel = state.tab or ""
    for _, t in ipairs(tabs) do if t.id == state.tab then tlabel = t.label or t.id; break end end
    tlabel = ModernUI.display_group(tlabel)
    local resumeText
    if #allChannels == 0 then resumeText = "等待添加节目源"
    elseif #channels == 0 then resumeText = "所有线路已隐藏"
    elseif settings.start_mode == "first" then resumeText = "从第一个频道开始"
    elseif settings.start_mode == "auto" then resumeText = "自动播放 · " .. selname
    else resumeText = (tlabel ~= "" and (tlabel .. " · ") or "") .. selname end
    local checks = {
      { "读取设置", Config.THEME_NAMES[settings.theme] or tostring(settings.theme) },
      { "读取节目源", sourceName or "?" },
      { "载入频道", (#channels > 0) and string.format("%d 个 · %d 行", #channels, #allRows) or ((#allChannels > 0) and "所有线路已隐藏" or (state.loadError or "还没有节目源")) },
      { "恢复频道", resumeText },
    }
    -- UX-E: everything the checklist names is already loaded before the first
    -- frame is drawn.  Do not simulate a staged progress on a timer: all four
    -- checks are complete from the first frame and the configured duration is
    -- branding time only.
    local stage = #checks + 1
    local headline = "准备就绪"
    local remain = math.max(0, math.ceil((ms - elapsed) / 1000))
    local foot = (ms > 0) and string.format("按任意键立即进入 · %d 秒", remain) or "按任意键立即进入"
    -- Pixel frame + header, same chrome as the list/settings screens.
    c:frame(0, 0, 512, 384, "frame")
    c:fill(4, 4, 504, 24, "panel2")
    c:frame(4, 4, 504, 24, "frame")
    c:text(10, 8, "Tern TV", "title")
    local tag = (stage > #checks) and "准备就绪" or "启动中"
    c:text(508 - c:width(tag), 8, tag, "accent")
    local t = "Tern TV"
    local footY
    if detail then
      -- Brand block at the top, then the real (already completed) boot checklist.
      -- UX-P: no always-100% progress bar; the four ticks, real loaded values
      -- and the 按任意键立即进入 footer carry the state.
      -- AUDIT-5 UX-V: with the bar gone the footer follows the checklist card
      -- and the whole card sits centred vertically (58 px above and below on the
      -- 384 px canvas), so no empty band remains between checklist and footer.
      local brandY = 96
      c:text(math.floor((512 - c:width(t)) / 2), brandY, t, "title")
      c:fill(160, brandY + 22, 192, 1, "dim")
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 504 - mw, brandY - 10, 4)
      end
      c:text(math.floor((512 - c:width(headline)) / 2), brandY + 34, fit(headline, 480), "accent")
      local px, py, pw, ph = 24, brandY + 60, 464, 140
      footY = py + ph + 14
      c:fill(px, py, pw, ph, "panel")
      c:frame(px, py, pw, ph, "frame")
      for i, row in ipairs(checks) do
        local y = py + 12 + (i - 1) * 30
        local label, val = row[1], fit(row[2], 300)
        local vx = px + pw - 14 - c:width(val)
        if i < stage or stage > #checks then
          c:fill(px + 14, y + 5, 6, 6, "accent")
          c:text(px + 28, y, label, "text")
          c:text(vx, y, val, "accent")
        elseif i == stage then
          c:text(px + 12, y, "►", "title")
          c:text(px + 28, y, label, "title")
          c:text(vx, y, val, "title")
        else
          c:frame(px + 14, y + 5, 6, 6, "dim")
          c:text(px + 28, y, label, "dim")
          c:text(vx, y, val, "dim")
        end
      end
    else
      -- Splash detail off: the original compact brand card, but with the new
      -- duration and ready-state wording.
      -- AUDIT-5 UX-V: centre the compact card too, with the footer directly
      -- under the source line (14 px gap) instead of floating at the bottom.
      local topY = 99
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 5)
        Mascot.bitmap(c, settings.theme, f, math.floor((512 - mw) / 2), topY, 5)
      end
      c:text(math.floor((512 - c:width(t)) / 2), topY + 98, t, "title")
      c:fill(160, topY + 124, 192, 1, "dim")
      local sub = (stage > #checks) and "准备就绪" or headline
      c:text(math.floor((512 - c:width(sub)) / 2), topY + 140, fit(sub, 480), "text")
      local s = string.format("源: %s   %d 个频道   %d 行", sourceName, #channels, #allRows)
      if c:width(s) > 480 then s = string.format("源: %s   %d 个频道", sourceName, #channels) end
      c:text(math.floor((512 - c:width(s)) / 2), topY + 168, fit(s, 480), "accent")
      footY = topY + 198
    end
    c:text(math.floor((512 - c:width(foot)) / 2), footY, foot, "dim")
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end)
  if ok then bitmap_present = true; pcall(function() ov:remove() end); return true end
  log("bitmap splash render failed: " .. tostring(err)); return false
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
    if Config.THEMES[settings.theme] and settings.theme ~= "mono" then
      add("splash", "启动画面", settings.splash and "开" or "关", "启动时先显示 Tern TV 画面，按任意键可立即进入。")
      add("splash_seconds", "启动画面时长", Config.SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or "1 秒", "启动画面停留的时间；按任意键可以立即进入，无需等待。")
      add("splash_detail", "启动画面详情", settings.splash_detail and "开" or "关", "在启动画面显示读取设置、节目源、频道和恢复步骤。")
    end
    add("channel_banner", "频道名牌", settings.channel_banner and "开" or "关", "切换频道时在左上角短暂显示频道名和线路。")
    add("play_hints", "操作提示", Config.HINT_MODE_NAMES[settings.play_hints] or "开", "播放时在底部显示按钮提示；SELECT 也会控制它。")
    add("play_info", "播放信息", settings.play_info == "on" and "开" or "关", "播放时显示实时画面、码率和缓冲信息。")
    add("volume_scope", "音量显示", Config.VOLUME_SCOPE_NAMES[settings.volume_scope] or "仅播放", "选择只在播放时还是列表里也显示音量条。")
  else
    add("clear_goodlines", "清除记忆线路", "执行", "下次播放会从第 1 条线路开始。", true)
    add("view_logs", "查看运行日志", "执行", "查看应用和启动器的最近日志。", true)
    add("reset_defaults", "恢复默认设置", "执行", "收藏和播放记录会保留。", true)
    add("auto_update", "自动更新节目源", settings.auto_update and "开" or "关", "开启后最多每 6 小时自动更新全部节目源；失败保留原内容。")
    add("hidden_lines", "已隐藏线路", tostring(#hiddenLines) .. " 条", "查看并恢复已隐藏的线路。", true)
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
  elseif id == "splash" then settings.splash = not settings.splash; state.settingsMsg = "启动画面: " .. (settings.splash and "开" or "关")
  elseif id == "splash_seconds" then settings.splash_seconds = Util.settings_cycle(Config.SPLASH_SECONDS_ORDER, settings.splash_seconds, dir); state.settingsMsg = "启动画面时长: " .. (Config.SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or tostring(settings.splash_seconds) .. " 秒")
  elseif id == "splash_detail" then settings.splash_detail = not settings.splash_detail; state.settingsMsg = "启动画面详情: " .. (settings.splash_detail and "开" or "关")
  elseif id == "channel_banner" then settings.channel_banner = not settings.channel_banner; state.settingsMsg = "频道名牌: " .. (settings.channel_banner and "开" or "关")
  elseif id == "play_hints" then settings.play_hints = Util.settings_cycle(Config.HINT_MODE_ORDER, settings.play_hints, dir); state.settingsMsg = "操作提示: " .. tostring(Config.HINT_MODE_NAMES[settings.play_hints])
  elseif id == "play_info" then settings.play_info = (settings.play_info == "on") and "off" or "on"; state.settingsMsg = "播放信息: " .. (settings.play_info == "on" and "开" or "关")
  elseif id == "volume_scope" then settings.volume_scope = Util.settings_cycle(Config.VOLUME_SCOPE_ORDER, settings.volume_scope, dir); state.settingsMsg = "音量显示: " .. tostring(Config.VOLUME_SCOPE_NAMES[settings.volume_scope])
  elseif id == "sleep_timer" then settings.sleep_timer = Util.settings_cycle(Config.SLEEP_TIMER_ORDER, tonumber(settings.sleep_timer) or 0, dir); state.settingsMsg = "睡眠定时: " .. tostring(Config.SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] or "关") .. (tonumber(settings.sleep_timer) ~= 0 and "（开始播放后计时）" or "")
  elseif id == "auto_update" then settings.auto_update = not settings.auto_update; state.settingsMsg = "自动更新节目源: " .. (settings.auto_update and "开（最多每 6 小时一次）" or "关")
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

ModernUI = (function()
local MODERN_LIST_SHOW = 13
local function m_panel(out, x, y, w, h, fill, line)
  U.box(out, x, y, w, h, fill or U.T.panel, line or U.T.line)
end
local function m_title(out, title, right)
  U.text(out, 24, 38, U.fit(title or "", 36, 760), 36, U.T.text, 4, true)
  if right and right ~= "" then U.text(out, 1000, 38, right, 26, U.T.dim, 6, false) end
end
local function m_tabs(out, labels, active, x, y)
  local cx = x or 24; y = y or 86
  for i, label in ipairs(labels) do
    local on = (i == active)
    U.text(out, cx, y, label, 30, on and U.T.text or U.T.dim, 4, on)
    local tw = U.width(label, 30)
    if on then U.rect(out, cx - 2, y + 19, math.floor(tw) + 4, 4, U.T.accent) end
    cx = cx + tw + 32
  end
end
local function m_footer(out, hints)
  U.hints(out, 24, 732, 976, hints, false)
end
local function m_message_box(out, msg)
  if not msg or msg == "" then return end
  local text = U.fit(tostring(msg), 30, 900)
  local w = math.min(920, math.max(260, math.floor(U.width(text, 30) + 64)))
  local x = math.floor((1024 - w) / 2)
  U.box(out, x, 628, w, 60, U.T.panel, U.T.line)
  U.text(out, 512, 658, text, 30, U.T.text, 5, true)
end
local function display_name(name)
  local s = tostring(name or "")
  s = s:gsub("%s*%[Geo%-blocked%]", ""):gsub("%s*%[Not 24/7%]", "")
  s = s:gsub("%s*%[非全天%]", ""):gsub("%s*%[限地区%]", "")
  return s
end
-- UX9: playlist group names are raw tags.  Show a human label in tabs and
-- pickers, keep the raw string as the key for hidden-groups/resume.
local function display_group(raw)
  local s = tostring(raw or ""):gsub("^%s+", ""):gsub("%s+$", "")
  s = s:gsub("%s*%(%d+[pPiI]%)%s*$", "")
  if s == "" or s == "Undefined" or s == "undefined" then s = "未分类" end
  s = s:gsub("%s*;%s*", " · ")
  return s
end
local function group_resolution(raw)
  local r = tostring(raw or ""):match("%s*%((%d+[pPiI])%)%s*$")
  return r and r:lower() or nil
end
local function row_flags(r)
  local name = tostring(r and r.name or "")
  return name:find("[Geo-blocked]", 1, true) ~= nil or name:find("限地区", 1, true) ~= nil,
    name:find("[Not 24/7]", 1, true) ~= nil or name:find("非全天", 1, true) ~= nil
end
local function row_value(r)
  local geo, not24 = row_flags(r)
  if geo and not24 then return "限地区 · 非全天" end
  if geo then return "限地区" end
  if not24 then return "非全天" end
  if (tonumber(r.count) or 1) > 1 then return tostring(r.count) .. " 线路" end
  return ""
end
local SOURCE_COUNT_CACHE = {}
-- N6: never parse a playlist on the UI thread just to show its count.  The
-- parse cache stores the validated count on line 5; read only that header and
-- show — until the source has been opened once.  The full cache format checks
-- (version/path/mtime/size/count) still happen when the source is actually loaded.
local function source_channel_count(path)
  local sf = source_file(path)
  local key = path .. ":" .. tostring(sf.mtime) .. ":" .. tostring(sf.size)
  -- Do not cache a negative result: opening the source creates its cache in
  -- this same session, and the next picker open must show the real count.
  if SOURCE_COUNT_CACHE[key] ~= nil then return SOURCE_COUNT_CACHE[key] or nil end
  local count = nil
  if data.cacheCount then count = data.cacheCount(sf) end
  if count then SOURCE_COUNT_CACHE[key] = count end
  return count
end
local function content_group_tabs()
  local out = {}
  for _, t in ipairs(tabs) do if not t.virtual then out[#out + 1] = t end end
  return out
end
local function group_counts()
  -- N9: channel counts, not source-line counts (体育频道 17 channels, not 51 lines).
  if lib.groupCounts then return lib.groupCounts(allRows) end
  local counts = {}
  for _, r in ipairs(allRows) do
    local g = r.group or "未分组"
    counts[g] = (counts[g] or 0) + 1
  end
  return counts
end
local function active_tab_index()
  for i, t in ipairs(tabs) do if t.id == state.tab then return i end end
  return 1
end
local function render_tab_strip(out)
  local idx = active_tab_index()
  local y = 86
  local maxw = 976  -- 1024 screen minus the 24 px side margins (UI-UX §5.1)
  local function tab_label(i) return display_group(tabs[i].label or tabs[i].id) end
  local function tw(i) return U.width(tab_label(i), 30) end
  local function span_width(a, b)
    local total = 0
    for i = a, b do total = total + tw(i) + ((i < b) and 28 or 0) end
    if a > 1 then total = total + U.width("<", 30) + 20 end
    if b < #tabs then total = total + U.width(">", 30) + 20 end
    return total
  end
  -- Grow a window around the current tab only while its measured width fits.
  -- This keeps the current label visible and prevents a half-cut neighbour or
  -- an off-screen > arrow on the device's longer group names.
  local first, last = idx, idx
  local grew = true
  while grew do
    grew = false
    if first > 1 and span_width(first - 1, last) <= maxw then first = first - 1; grew = true end
    if last < #tabs and span_width(first, last + 1) <= maxw then last = last + 1; grew = true end
  end
  local cx = 24
  if first > 1 then U.text(out, cx, y, "<", 30, U.T.dim, 4, false); cx = cx + U.width("<", 30) + 20 end
  for i = first, last do
    local label = tab_label(i)
    local on = (i == idx)
    U.text(out, cx, y, label, 30, on and U.T.text or U.T.dim, 4, on)
    local w = tw(i)
    if on then U.rect(out, cx - 2, y + 19, math.floor(w) + 4, 4, U.T.accent) end
    cx = cx + w + 28
  end
  if last < #tabs then U.text(out, cx, y, ">", 30, U.T.dim, 4, false) end
end

local function render_firstrun(out)
  local T = U.T
  local fr = state.firstRun or { index = 1 }
  state.firstRun = fr
  if not fr.index or fr.index < 1 or fr.index > 3 then fr.index = 1 end
  m_title(out, state.loadError and "无法读取节目源" or "还没有节目源")
  local sp = state.sourcePicker
  local hasMsg = sp and sp.msg and sp.msg ~= ""
  -- UX8: first-run card sized to its text and buttons (no 360 px empty panel).
  local btnY = hasMsg and 263 or 207
  m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
  if Mascot then
    -- Mascot rule: cute perch for the friendliest screen (first run).
    local mw = Mascot.size(settings.theme, "perch_cute", 4)
    Mascot.ass(out, settings.theme, "perch_cute", 960 - mw, 112, 4)
  end
  U.text(out, 48, 124, U.fit(state.loadError or "下载推荐源后就可以开始看电视，需要联网。", 30, 920), 30, T.text, 4, false)
  U.text(out, 48, 170, "也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", 26, T.dim, 4, false)
  if hasMsg then
    local msg = sp.msg or "正在准备更新…"
    U.text(out, 48, 224, U.fit(msg, 30, 900), 30, T.accent, 4, true)
  end
  U.buttons(out, 48, btnY, { "下载推荐源", "输入链接", "退出" }, fr.index)
  if sp and sp.busy then m_footer(out, { { "B", "取消更新" } })
  else m_footer(out, { { "←→", "选择" }, { "A", "确定" } }) end
  if state.toast then m_message_box(out, state.toast) end
end

local function render_modern()
  bitmap_remove()
  local T = U.T
  local out = {}
  if state.search then
    local s = state.search
    if s.results then
      m_title(out, "搜索结果 — " .. U.fit(s.text ~= "" and s.text or "?", 36, 560), string.format("%d 个频道", #s.results))
      m_panel(out, 24, 80, 976, 618)
      local items = {}
      for i, r in ipairs(s.results) do
        local nlines = tonumber(r.count) or #(r.lines or {})
        items[i] = { label = ModernUI.display_name(r.name or r.key or ""),
          value = ModernUI.display_group(r.group or "未分组") .. " · " .. tostring(nlines) .. " 条线路",
          mark = (state.lastRow and r.key == state.lastRow.key and (r.group or "") == (state.lastRow.group or "")) and "playing" or nil }
      end
      if #items == 0 then U.text(out, 48, 130, "没有找到匹配的频道", 30, T.dim, 4, false) end
      s.top = U.list(out, 24, 80, 976, 44, 13, items, s.index, s.top or 1, {})
      m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "播放" }, { "B", "返回搜索" } })
    else
      m_title(out, "搜索频道")
      m_panel(out, 24, 80, 976, 618)
      U.box(out, 48, 96, 928, 58, T.raised, T.line)
      local shown = s.text ~= "" and s.text or "输入英文或拼音：cctv5 / chongqing / cq"
      local chars = Util.utf8chars(shown)
      while #chars > 1 and U.width(table.concat(chars), 30) > 900 do table.remove(chars, 1) end
      U.text(out, 64, 125, table.concat(chars), 30, s.text ~= "" and T.text or T.dim, 4, false)
      local cnt = #Search.find_channels(s.text)
      local msg = s.text == "" and "支持英文、全拼 (chongqing) 和首字母 (cq)；空格和标点自动忽略"
        or (cnt > 0 and ("找到 " .. tostring(cnt) .. " 个频道 · 按 START 查看结果") or "没有找到匹配的频道")
      U.text(out, 48, 176, msg, 26, cnt > 0 and T.accent or T.dim, 4, false)
      local x0, y0, kw, kh, gap = 48, 210, 84, 48, 8
      for r, row in ipairs(Config.SOURCE_KB_ROWS) do
        for col, key in ipairs(row) do
          local ch = s.shift and key:upper() or key
          local x = x0 + (col - 1) * (kw + gap)
          local y = y0 + (r - 1) * (kh + gap)
          local sel = (r == s.row and col == s.col)
          if sel then U.rect(out, x, y, kw, kh, T.focusBg) else U.box(out, x, y, kw, kh, T.raised, T.line) end
          U.text(out, x + kw / 2, y + kh / 2, ch, 28, sel and T.focusFg or T.text, 5, sel)
        end
      end
      U.text(out, 48, 516, "拼音可输入全拼、首字母或混合缩写（如 chongqing / cq / chongq）。", 26, T.dim, 4, false)
      m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "B", "返回" }, { "SELECT", "清空" }, { "START", "查看结果" } })
    end
  elseif state.confirm then
    local cf = state.confirm
    m_title(out, cf.title or "确认")
    local clines = {}
    if cf.text and cf.text ~= "" then clines = U.wrap(cf.text, 30, 920, 6) end
    local ty = 124
    for _, line in ipairs(clines) do ty = ty + 44 end
    -- UX8: title, text, 24 px, buttons, 24 px — no fixed 360 px empty card.
    local btnY = (#clines == 0) and 120 or (ty - 5)
    m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
    local y = 124
    for _, line in ipairs(clines) do U.text(out, 48, y, line, 30, T.text, 4, false); y = y + 44 end
    U.buttons(out, 48, btnY, { cf.cancel_label or "取消", cf.ok_label or "确定" }, cf.index or 1)
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "取消" } })
  elseif state.fail then
    local f = state.fail
    m_title(out, f.title or "播放失败")
    local lines = f.lines or { f.msg or "播放失败" }
    local parts = {}
    for _, line in ipairs(lines) do
      for _, part in ipairs(U.wrap(line, 30, 920, 2)) do parts[#parts + 1] = part end
    end
    local ty = 126
    local hintY = nil
    local btnY
    if f.hint then
      hintY = 126 + #parts * 42 + 2
      btnY = hintY + 38
    else
      btnY = 126 + #parts * 42 - 6
    end
    -- UX8: content-sized failure card.
    m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
    for _, part in ipairs(parts) do U.text(out, 48, ty, part, 30, T.text, 4, false); ty = ty + 42 end
    if f.hint then U.text(out, 48, hintY, U.fit(f.hint, 26, 920), 26, T.dim, 4, false) end
    U.buttons(out, 48, btnY, { "重新连接", "播放下一个频道", "返回列表" }, f.index or 1)
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "返回列表" } })
  elseif state.groups then
    local grp = state.groups
    local hs = Util.hidden_set(settings.hide_groups)
    m_title(out, "隐藏分组", string.format("已隐藏 %d 组", Util.hidden_count(settings.hide_groups)))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, g in ipairs(grp.list) do items[i] = { label = display_group(g), value = hs[g] and "已隐藏" or "显示中", dim = hs[g] and true or false } end
    grp.top = U.list(out, 24, 88, 976, 44, 12, items, grp.index, grp.top or 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "A", "隐藏/显示" }, { "B", "返回" } })
  elseif state.logView then
    local lv = state.logView
    local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
    m_title(out, "运行日志 · " .. sourceLabel, tostring(#lv.lines) .. " 行")
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, row in ipairs(lv.lines) do items[i] = { label = row.msg, value = row.time } end
    lv.top = U.list(out, 24, 84, 976, 40, 14, items, 0, lv.top or 1, {})
    if #lv.lines == 0 then U.text(out, 48, 130, "暂无运行日志", 30, T.dim, 4, false) end
    -- UX12: say what Y switches to, not just "切换".
    local toggleLabel = (lv.source == "launcher.log") and "应用日志" or "mpv 日志"
    m_footer(out, { { "↑↓", "滚动" }, { "L1/R1", "翻页" }, { "Y", toggleLabel }, { "A", "刷新" }, { "B", "返回" } })
  elseif state.sourceAdd then
    local ad = state.sourceAdd
    m_title(out, "添加节目源")
    m_panel(out, 24, 80, 976, 618)
    U.box(out, 48, 96, 928, 58, T.raised, T.line)
    local shown = ad.text ~= "" and ad.text or "https://"
    local chars = Util.utf8chars(shown)
    while #chars > 1 and U.width(table.concat(chars), 30) > 900 do table.remove(chars, 1) end
    U.text(out, 64, 125, table.concat(chars), 30, ad.text ~= "" and T.text or T.dim, 4, false)
    local shortcuts = { "https://", "www.", ".m3u", ".m3u8", "/storage/roms/TV/" }
    -- UX11: nothing below 26 px; the shortcut label/chips use the Small size.
    U.text(out, 48, 176, "快捷词", 26, T.dim, 4, false)
    local sx = 164
    for _, s in ipairs(shortcuts) do
      local w = math.floor(U.width(s, 26)) + 28
      U.box(out, sx, 154, w, 42, T.raised, T.line)
      U.text(out, sx + w / 2, 175, s, 26, T.text, 5, false)
      sx = sx + w + 10
    end
    -- UX11: 84 px keys leave real right padding (was 88 px, touching the panel).
    local x0, y0, kw, kh, gap = 48, 210, 84, 48, 8
    for r, row in ipairs(Config.SOURCE_KB_ROWS) do
      for col, key in ipairs(row) do
        local ch = ad.shift and key:upper() or key
        local x = x0 + (col - 1) * (kw + gap)
        local y = y0 + (r - 1) * (kh + gap)
        local sel = (r == ad.row and col == ad.col)
        if sel then U.rect(out, x, y, kw, kh, T.focusBg)
        else U.box(out, x, y, kw, kh, T.raised, T.line) end
        U.text(out, x + kw / 2, y + kh / 2, ch, 28, sel and T.focusFg or T.text, 5, sel)
      end
    end
    if ad.msg and ad.msg ~= "" then U.text(out, 48, 516, U.fit(ad.msg, 28, 900), 28, T.accent, 4, true)
    elseif ad.error and ad.error ~= "" then U.text(out, 48, 516, U.fit(ad.error, 26, 900), 26, T.danger, 4, false)
    else U.text(out, 48, 516, "输入本地 .m3u/.m3u8/.txt 路径，或 http(s) 链接。", 26, T.dim, 4, false) end
    if ad.shift then U.text(out, 1000, 516, "大写", 26, T.accent, 6, false) end
    -- UX1: B 返回 comes before the rarely-used keys; all eight fit with the 22 px hint gap.
    m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "Y", "大小写" }, { "B", "返回" }, { "L1/R1", "快捷词" }, { "SELECT", "清空" }, { "START", "确定" } })
  elseif state.hiddenLines then
    -- AUDIT-5 F1: restore screen, same shape as 隐藏分组.
    local hl = state.hiddenLines
    m_title(out, "已隐藏线路", tostring(#hiddenLines) .. " 条")
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, e in ipairs(hiddenLines) do items[i] = { label = hidden_line_label(e) } end
    if #items == 0 then U.text(out, 48, 130, "没有已隐藏的线路", 30, T.dim, 4, false)
    else hl.top = U.list(out, 24, 88, 976, 44, 12, items, hl.index, hl.top or 1, {}) end
    m_footer(out, { { "↑↓", "选择" }, { "A", "恢复" }, { "B", "返回" } })
  elseif state.settings then
    local sc = state.settings
    local tab = sc.tab or "play"
    if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
    local labels, active = {}, 1
    for i, id in ipairs(SettingsKit.order) do labels[i] = SettingsKit.names[id]; if id == tab then active = i end end
    m_title(out, "设置")
    m_tabs(out, labels, active)
    m_panel(out, 24, 114, 976, 584)
    local rows = SettingsKit.rows(tab)
    if sc.index < 1 or sc.index > #rows then sc.index = 1 end
    local items = {}
    for i, r in ipairs(rows) do
      items[i] = { label = r.label .. (r.dim and (r.note or "") or ""), value = r.value, dim = r.dim or false }
    end
    -- P4 adds a 10th play-tab row: tighten the pitch so all rows stay above the divider.
    sc.top = U.list(out, 24, 118, 976, (#rows > 9) and 50 or 52, #rows, items, sc.index, sc.top or 1, { arrows = true })
    U.rect(out, 26, 636, 972, 2, T.line)
    local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
    U.text(out, 34, 668, U.fit(desc, 26, 936), 26, state.settingsMsg and T.accent or T.dim, 4, false)
    -- UX12: A 执行/确定 only on rows that open a dialog; toggles use A 切换;
    -- value rows only need ←→ (A currently also cycles, but the hint stays quiet).
    local currow = rows[sc.index]
    local ahint = nil
    if currow and currow.action then ahint = "确定" elseif currow and Config.SETTINGS_TOGGLE_IDS[currow.id] then ahint = "切换" end
    local shints = { { "↑↓", "选择" }, { "←→", "修改" }, { "L1/R1", "切换分类" } }
    if ahint then shints[#shints + 1] = { "A", ahint } end
    shints[#shints + 1] = { "B", "返回" }
    m_footer(out, shints)
  elseif state.sourcePicker and state.sourcePicker.firstRun and #allChannels == 0 then
    render_firstrun(out)
  elseif state.sourcePicker then
    local sp = state.sourcePicker
    local n = #sp.list
    m_title(out, "节目源", string.format("共 %d 个", n))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, path in ipairs(sp.list) do
      local cnt = source_channel_count(path)
      items[i] = { label = Util.basename(path), value = cnt and (tostring(cnt) .. " 个频道") or "—", mark = (path == Config.PLAYLIST) and "playing" or nil }
    end
    if sp.index < 1 or sp.index > math.max(1, n) then sp.index = 1 end
    sp.top = U.list(out, 24, 80, 976, 46, 13, items, sp.index, sp.top or 1, {})
    if sp.msg and sp.msg ~= "" then m_message_box(out, sp.msg) end
    m_footer(out, { { "A", "使用" }, { "X", "添加" }, { "Y", "全部更新" }, { "SELECT", "删除" }, { "L1/R1", "翻页" }, { "B", "返回" } })
  elseif state.about then
    -- UX7: app build first, player version clearly labelled, real decoder + data.
    m_title(out, "关于 Tern TV")
    m_panel(out, 24, 80, 976, 300)
    local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
    local mpvshort = tostring(mpvver or ""):match("(%d+%.%d+)")
    local player = "播放器 mpv" .. (mpvshort and (" " .. mpvshort) or "") .. " · Lua UI · 1024×768"
    local rows = {
      { "Tern TV " .. Config.APP_VERSION .. " (" .. Config.APP_BUILD .. ") · " .. EDITION_LABEL, 30, T.accent, true },
      { player, 28, T.text, false },
      { "当前解码: " .. Overlays.decoder_label(), 28, T.text, false },
      { "数据目录: " .. Config.HOME, 28, T.text, false },
      { "节目源 " .. tostring(#list_sources()) .. " 个 · 频道 " .. tostring(#channels) .. " 个", 28, T.text, false },
      { "开源许可见 THIRD_PARTY.md", 28, T.dim, false },
    }
    local ay = 122
    for _, row in ipairs(rows) do U.text(out, 48, ay, U.fit(row[1], row[2], 920), row[2], row[3], 4, row[4]); ay = ay + 44 end
    if Mascot then
      local f = Mascot.frame("idle_sleek", Util.uptime_ms())
      local mw, mh = Mascot.size(settings.theme, f, 4)
      Mascot.ass(out, settings.theme, f, 976 - mw, 356 - mh, 4)
    end
    m_footer(out, { { "A / B", "返回" } })
  elseif state.menu then
    m_title(out, "Tern TV 菜单")
    m_panel(out, 24, 80, 976, 430)
    local items = {}
    for i, label in ipairs(Config.MENU_ITEMS) do items[i] = { label = label, value = "" } end
    U.list(out, 24, 80, 976, 52, #items, items, state.menu.index, 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "A", "确定" }, { "B", "返回" } })
  elseif state.tabPicker then
    local tp = state.tabPicker
    local gtabs = content_group_tabs()
    local counts = group_counts()
    m_title(out, "全部分组", tostring(#gtabs) .. " 组")
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, t in ipairs(gtabs) do items[i] = { label = display_group(t.label or t.id), value = tostring(counts[t.id] or 0) .. " 个", mark = (t.id == state.tab) and "playing" or nil } end
    if #gtabs == 0 then U.text(out, 48, 130, "没有可选分组", 30, T.dim, 4, false)
    else tp.top = U.list(out, 24, 80, 976, 46, 12, items, tp.index, tp.top or 1, {}) end
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "打开" }, { "B", "返回" } })
  elseif state.picker then
    local pr = state.picker.row
    local p = state.picker
    local lc = state.lineCheck
    local title_right = picker_line_title(pr)
    if lc and lc.row == pr and lc.busy then title_right = "测线 " .. tostring(lc.done) .. "/" .. tostring(lc.total) .. " · " .. title_right end
    m_title(out, "线路选择 — " .. U.fit(ModernUI.display_name(pr.name or pr.key or ""), 36, 720), title_right)
    m_panel(out, 24, 80, 976, 618)
    local gi = goodline_index(pr)
    local fastest = LineCheck.fastest_line_index(pr)
    local order = LineCheck.line_order(pr)
    local items = {}
    for d, oi in ipairs(order) do
      local ch = channels[pr.lines[oi]]
      local label = "线路 " .. tostring(oi)
      local tm = LineCheck.time_text(ch and ch.url)
      if tm ~= "" then label = label .. " · " .. tm end
      if oi == fastest then label = label .. " · 最快" end
      items[d] = { label = label, value = LineCheck.url_host(ch and ch.url or ""), mark = (oi == gi) and "playing" or nil }
    end
    p.top = U.list(out, 24, 80, 976, 44, 13, items, p.index, p.top or 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "Y", "测线" }, { "SELECT", "隐藏线路" }, { "A", "播放此线路" }, { "B", "返回" } })
    if state.toast then m_message_box(out, state.toast) end
  elseif #allChannels == 0 then
    render_firstrun(out)
  else
    local rows = currentRows()
    local gidx, gtotal = 0, 0
    for i, t in ipairs(tabs) do if not t.virtual then gtotal = gtotal + 1; if t.id == state.tab then gidx = gtotal end end end
    local right = (gtotal > 0 and gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local clocktext = Power.clock_battery_text()
    local rightfull = right
    if clocktext ~= "" then rightfull = (right ~= "" and (right .. "   " .. clocktext)) or clocktext end
    if Mascot then
      -- Brand: sleek mascot sits before the source name in the list header.
      Mascot.ass(out, settings.theme, "sleek", 24, 20, 2)
      -- Clock/battery share the right-hand cluster; fit the source title into the
      -- remaining space so neither can overlap the other.
      local rw = (rightfull ~= "" and U.width(rightfull, 26) or 0)
      U.text(out, 80, 38, U.fit(sourceName, 36, math.max(240, 1000 - 80 - rw - 24)), 36, T.text, 4, true)
      if rightfull ~= "" then U.text(out, 1000, 38, rightfull, 26, T.dim, 6, false) end
    else
      m_title(out, sourceName, rightfull)
    end
    render_tab_strip(out)
    m_panel(out, 24, 114, 646, 584)
    -- UX6: empty favourites/recents (or all-hidden) have no detail to show;
    -- keep the side panel out until there is a selected row.
    if #rows > 0 then m_panel(out, 682, 114, 318, 584) end
    if #rows == 0 then
      local msg
      if #allChannels > 0 and #channels == 0 then msg = "所有线路已隐藏。按 START → 设置 → 维护 恢复。"
      elseif gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      -- UI-UX.md §5.6/§6: each empty state is one line; size to fit the list pane.
      U.text(out, 48, 200, U.fit(msg, 26, 600), 26, T.dim, 4, false)
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", Util.uptime_ms())
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.ass(out, settings.theme, f, 646 - mw, 512, 4)
      end
    else
      local items = {}
      for i, r in ipairs(rows) do
        items[i] = { label = ModernUI.display_name(r.name or r.key or ""), value = row_value(r), mark = (state.lastKey and r.key == state.lastKey) and "playing" or nil, fav = lib.isFavorite(r.key) }
      end
      state.top = U.list(out, 24, 114, 646, 44, MODERN_LIST_SHOW, items, state.row, state.top or 1, { numbers = settings.show_numbers })
      local sel = rows[state.row]
      if sel then
        local sx, sy = 700, 146
        local name = ModernUI.display_name(sel.name or sel.key or "")
        for _, line in ipairs(U.wrap(name, 36, 282, 4)) do U.text(out, sx, sy, line, 36, T.text, 4, true); sy = sy + 44 end
        sy = sy + 12
        local graw = sel.group or "未分组"
        local gres = group_resolution(graw)
        if gres then
          U.text(out, sx, sy, U.fit(display_group(graw), 26, 210), 26, T.accent, 4, false)
          U.text(out, sx + 282, sy, gres, 26, T.dim, 6, false)
        else
          U.text(out, sx, sy, U.fit(display_group(graw), 26, 282), 26, T.accent, 4, false)
        end
        sy = sy + 38
        local gi = goodline_index(sel)
        local li = gi or 1
        local lineinfo = tostring(tonumber(sel.count) or 1) .. " 条线路"
        if gi then lineinfo = lineinfo .. "，优先第 " .. tostring(li) .. " 条" end
        U.text(out, sx, sy, U.fit(lineinfo, 26, 282), 26, T.text, 4, false); sy = sy + 38
        local geo, not24 = row_flags(sel)
        if geo then U.text(out, sx, sy, "限地区", 26, T.danger, 4, false); sy = sy + 38 end
        if not24 then U.text(out, sx, sy, "非全天播出", 26, T.text, 4, false); sy = sy + 38 end
        if lib.isFavorite(sel.key) then U.text(out, sx, sy, "已收藏", 26, T.accent, 4, false); sy = sy + 38 end
        if state.lastKey and sel.key == state.lastKey then U.text(out, sx, sy, "上次播放", 26, T.accent, 4, false); sy = sy + 38 end
        -- Decoration in the free bottom corner of the side panel, _dim palette.
        if Mascot then
          local mw, mh = Mascot.size(settings.theme, "glide_up", 4, true)
          if sy <= 682 - mh - 12 then
            Mascot.ass(out, settings.theme, "glide_up", 982 - mw, 682 - mh, 4, true)
          end
        end
      end
    end
    if state.toast then m_message_box(out, state.toast) end
    if #rows == 0 then
      -- UX6: only working actions; A jumps to the first real group so the empty
      -- screen has a way forward (e.g. A 去看 央视频道).
      local eh = {}
      local gtabs = content_group_tabs()
      if #gtabs > 0 then eh[#eh + 1] = { "A", "去看 " .. display_group(gtabs[1].label or gtabs[1].id) } end
      eh[#eh + 1] = { "←→", "分组" }
      if #gtabs > 0 then eh[#eh + 1] = { "SELECT", "全部分组" } end
      eh[#eh + 1] = { "START", "菜单" }
      m_footer(out, eh)
    else
      m_footer(out, { { "A", "播放" }, { "X", "线路" }, { "Y", "收藏" }, { "←→", "分组" }, { "L1/R1", "翻页" }, { "SELECT", "全部分组" }, { "START", "菜单" } })
    end
  end
  ov.data = table.concat(out, "\n")
  local ok, err = pcall(function() ov:update() end)
  if not ok then log("overlay update error: " .. tostring(err)) end
end

-- UX-N: in mono, every channel name uses the 16 px Unifont face, not just
-- names with a glyph missing from the curated 12 px Fusion atlas.  Measuring
-- and drawing both switch the canvas glyph table to Unifont so fit() stays
-- exact; generic UI chrome (labels, counts, hints) keeps the 12 px Fusion face.
local MONO_ATLAS = nil
local function mono_unifont()
  if MONO_ATLAS == nil then
    local ok, unifont = pcall(require, "glyphs_unifont")
    MONO_ATLAS = { unifont = ok and unifont or false }
  end
  return MONO_ATLAS.unifont or nil
end
local function mono_name_atlas(c)
  if not c or c.theme ~= "mono" then return nil end
  return mono_unifont()
end
local function name_width(c, s)
  local unifont = mono_name_atlas(c)
  if unifont then
    local saved = c.glyphs; c.glyphs = unifont
    local w = c:width(s)
    c.glyphs = saved
    return w
  end
  return c:width(s)
end
local function name_text(c, x, y, s, key)
  local unifont = mono_name_atlas(c)
  if unifont then
    local saved = c.glyphs; c.glyphs = unifont
    local ex = c:text(x, y, s, key)
    c.glyphs = saved
    return ex
  end
  return c:text(x, y, s, key)
end
  return { render = render_modern, display_name = display_name, display_group = display_group, group_resolution = group_resolution, message_box = m_message_box, group_tabs = content_group_tabs, row_value = row_value, group_counts = group_counts, active_tab_index = active_tab_index, name_width = name_width, name_text = name_text }
end)()
Ctx.ModernUI = ModernUI
render = function()
  if state.playing then
    bitmap_remove()
    pcall(function() ov:remove() end)
    return
  end
  if state.splash and Bitmap and Config.THEMES[settings.theme] then
    if draw_bitmap_splash() then return end
  end
  if Bitmap and Config.THEMES[settings.theme] then
    if (state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.hiddenLines or state.logView or state.sourceAdd or state.search or state.tabPicker) then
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
  local listen = state.playing and settings.listen_only
  local ok6, e6 = pcall(mp.set_property, "vid", listen and "no" or "auto")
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
  log(string.format("playback options: aspect=%s bitrate=%s decode=%s failover=%s volume_level=%s listen_only=%s", tostring(settings.aspect), bitrate > 0 and tostring(bitrate) or "max", tostring(settings.decode), settings.auto_failover and "on" or "off", settings.volume_level and "on" or "off", listen and "on" or "off"))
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
  render()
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

local function maybe_auto_start()
  if not state.auto_start then return end
  if state.playing or state.splash or state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.tabPicker or state.sourceAdd or state.search then return end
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

local function finish_stop()
  if not state.playing and not state.stopping then return end
  state.playing = false; state.stopping = false; state.loaded = false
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
  render()
  if state.bench_stop then
    log(string.format("[bench] stop-to-list: %d ms", Util.uptime_ms() - state.bench_stop))
    state.bench_stop = nil
  end
end

local function stop_playback()
  if state.playing or state.connecting then
    state.stopping = true; state.watchSeq = state.watchSeq + 1
    state.listenSeq = state.listenSeq + 1
    state.listenPending = false; state.listenDark = false; state.listenPeek = false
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
  if count <= 1 then Overlays.toast("这个频道只有 1 条线路"); return end
  dir = dir or 1
  local li = ((state.lineIdx - 1 + dir) % count) + 1
  state.tried = { [li] = true }
  play_line(r, li)
  Overlays.show_play_message("线路 " .. tostring(li) .. "/" .. tostring(count))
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
      state.zapStarting = true
      play_row(target, p.idx, state.playList ~= nil)
      state.zapStarting = false
    else
      state.zapPending = nil
    end
  end)
end

local function change_volume(delta)
  mp.commandv("add", "volume", tostring(delta))
  local v = mp.get_property_number("volume") or 0
  v = math.max(0, math.min(100, math.floor(v + 0.5)))
  mp.set_property_number("volume", v)
  settings.volume = v; schedule_settings_save(2.0)
  local msg = "音量 " .. string.format("%d%%", v)
  local show = state.playing or settings.volume_scope == "both"
  if show then
    show_volume_osd(v)
    log("play message: " .. msg .. " update=true")
  else
    Overlays.toast(msg)
  end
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
  local text = host .. " · 以后不再显示，也不会自动换到这条线路。可在 设置 → 维护 → 已隐藏线路 恢复。"
  if #p.row.lines <= 1 then
    text = text .. " 这是最后一条线路，隐藏后 " .. name .. " 会从列表中消失。"
  end
  local key, url = p.row.key, ch.url
  local group = (p.sourceRow and p.sourceRow.group) or p.row.group
  state.confirm = { title = "隐藏 " .. name .. " 的线路 " .. tostring(li) .. "？", text = text,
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
        Overlays.toast("已隐藏线路 " .. tostring(li) .. "，还剩 0 条")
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
      Overlays.toast("已隐藏线路 " .. tostring(li) .. "，还剩 " .. tostring(count) .. " 条")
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
  if k == "q" then play_previous(); return true end
  if k == "p" then switch_line(1); return true end
  if k == "l" or k == "r" then
    state.bench_zap = Util.uptime_ms()
    zap(k == "l" and -1 or 1); return true end
  if k == "f" then toggle_fav(); return true end
  if k == "v" then change_volume(-5); return true end
  if k == "b" then change_volume(5); return true end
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
      state.confirm = { title = "清除所有记忆线路？", text = "下次播放会从第 1 条线路开始。", cancel_label = "保留", ok_label = "清除", index = 1, on_ok = function()
        goodlines = {}; save_goodlines(); state.settingsMsg = "已清除记忆线路"; log("goodlines cleared")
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
        settings.auto_failover = true; settings.aspect = "keep"; settings.bitrate = 0; settings.decode = "quality"; settings.play_info = "off"; settings.hwdec = false; settings.sleep_timer = 0; settings.auto_update = false; settings.volume_level = false; settings.listen_only = false; settings.sleep_end = "stop"
        state.help = false; state.help_pending = false; state.stats = false; state.statsData = nil
        rebuild_row_mode(); save_settings(); apply_playback_options(); state.settingsMsg = "已恢复默认设置"; log("settings reset")
        if state.settings then state.settings.tab = "play"; state.settings.index = 1; state.settings.top = 1 end
      end }
      render()
    elseif row.id == "hidden_lines" then
      state.settingsMsg = nil
      state.hiddenLines = { index = 1, top = 1 }
      render()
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
    state.settingsMsg = "已恢复线路：" .. label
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
      state.about = true; render()
    elseif item == "退出" then
      state.confirm = { title = "退出 Tern TV？", text = "", cancel_label = "继续看", ok_label = "退出", index = 1, on_ok = function() log("quit from menu"); save_settings(); Power.set_backlight_off(false); mp.command("quit") end }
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
        render()
      end
    else
      render()
    end
  elseif k == "x" or k == "q" then state.fail = nil; render() end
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

local function key_handler(k)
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
  -- and the listen-only first-press-only wake (AUDIT-4 UX-K) live in power.lua;
  -- they consume the key they handle.
  if Power.ambient_key(k) then return end
  if analog then k = analog end
  if state.splash then state.splash = false; render(); maybe_auto_start(); return end
  if state.auto_start then state.auto_start = false end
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
    if k == "x" or k == "q" or k == "c" or k == "ENTER" then state.about = nil; render() end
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
      else state.confirm = { title = "退出 Tern TV？", text = "", cancel_label = "继续看", ok_label = "退出", index = 1, on_ok = function() log("quit from menu"); save_settings(); mp.command("quit") end }; render() end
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
  elseif k == "v" then change_volume(-5)
  elseif k == "b" then change_volume(5)
  elseif k == "q" then state.menu = { index = 1 }; log("menu open"); render()
  elseif k == "z" then open_tab_picker()
  elseif k == "x" then -- B on the root list: no-op
  end
end

for _, k in ipairs(Config.ALL_KEYS) do
  mp.add_forced_key_binding(k, "tern_" .. k, function() key_handler(k) end)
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
Ctx.render = render
Ctx.save_settings = save_settings
Ctx.list_sources = list_sources
Ctx.load_source = load_source
Ctx.play_row = play_row
Ctx.stop_playback = stop_playback
Ctx.toast = Overlays.toast
-- AUDIT-5 S2: clear the list when the last source is deleted (linksources).
Ctx.clear_channels = function()
  allChannels = {}; channels = {}; allRows = {}; tabs = lib.tabs({})
  state.tab = tabs[1] and tabs[1].id or "fav"; state.row = 1; state.top = 1
  state.loadError = nil; sourceName = Util.basename("")
end

-- AUDIT-5 S3: harness-only test interface (src/testapi.lua); no UI code reads it.
require("testapi").register({ state = state, settings = settings, SettingsKit = SettingsKit, ModernUI = ModernUI, render = render,
  draw_bitmap_list = draw_bitmap_list, draw_bitmap_modal = draw_bitmap_modal, draw_bitmap_splash = draw_bitmap_splash, draw_bitmap_volume = draw_bitmap_volume, draw_play_overlay = draw_play_overlay, draw_modern_overlay = draw_modern_overlay,
  draw_play_stats = draw_play_stats, draw_modern_volume_osd = draw_modern_volume_osd, draw_volume_osd = draw_volume_osd, show_volume_osd = show_volume_osd, overlay_style = overlay_style, add_overlay_box = add_overlay_box, play_help_text = play_help_text, toggle_play_info = toggle_play_info, toggle_play_help = toggle_play_help,
  show_channel_banner = show_channel_banner, toggle_fav = toggle_fav, play_line = play_line, try_next_line = try_next_line, build_log_view = build_log_view, source_add_submit = source_add_submit, update_all_sources = update_all_sources, open_add_source = open_add_source,
  Overlays = Overlays, AutoUpdate = AutoUpdate, get_channels = function() return channels end, get_rows = function() return allRows end, currentRows = currentRows })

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
log("Tern TV " .. Config.APP_VERSION .. " (" .. Config.APP_BUILD .. ") start — source=" .. Config.PLAYLIST .. " channels=" .. #channels .. " rows=" .. #allRows .. " tabs=" .. #tabs .. " timeout=" .. tostring(settings.timeout) .. " theme=" .. tostring(settings.theme))
-- Splash duration is a user setting (1/2/3/5 s; default 1 s).  TERN_SPLASH_MS
-- still overrides it for tests and device automation (0 = no visible wait).
do
local env_splash_ms = os.getenv("TERN_SPLASH_MS")
local splash_ms = tonumber(env_splash_ms) or ((tonumber(settings.splash_seconds) or 1) * 1000)
if settings.splash and settings.theme ~= "modern" and settings.theme ~= "mono" then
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
end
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
  log(string.format("[bench] startup: %d ms since script load; render %d ms", Util.uptime_ms() - Util.BOOT_UPTIME_MS, Util.uptime_ms() - boot_render_t0))
end
if settings.start_mode == "auto" then mp.add_timeout(0.35, maybe_auto_start) end
if settings.auto_update then mp.add_timeout(1.5, AutoUpdate.run) end
