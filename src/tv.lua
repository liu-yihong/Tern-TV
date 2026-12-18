-- Tern TV — mpv-hosted Lua live-TV UI (modern ASS + retro bitmap renderers).
-- Entry point: list ↔ playback, with settings, line picker, dialogs, five themes,
-- source switching/updating, add-source and logs. Hardware decode is opt-in.
local HOME = os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv"
local PLAYLIST = os.getenv("TERN_PLAYLIST") or "/storage/roms/TV/guovin2.m3u"
local TV_DIR = os.getenv("TERN_TV_DIR") or "/storage/roms/TV"
local W, H = 1024, 768
local SHOW = 15
local BUFFER_SWITCH_SECONDS = tonumber(os.getenv("TERN_BUFFER_TIMEOUT")) or 12
local APP_VERSION = "2026.12.18"
local APP_BUILD = "uiux14"
local BUFFER_LONG_SECONDS = tonumber(os.getenv("TERN_BUFFER_LONG_TIMEOUT")) or 60
local STABLE_RESET_SECONDS = tonumber(os.getenv("TERN_STABLE_RESET_SECONDS")) or 30
package.path = HOME .. "/src/?.lua;" .. package.path

-- State files are written through a temp file + rename so a power loss cannot
-- leave a truncated settings/favorites/resume file behind (audit F10).
-- N7: sync the temp file to the card before rename; /storage/roms is exfat and has
-- no journal, so rename alone does not protect against a power cut.
local ok_ffi, ffi = pcall(require, "ffi")
if ok_ffi then
  pcall(ffi.cdef, [[int open(const char *pathname, int flags, ...); int fsync(int fd); int close(int fd);]])
end
local function fsync_path(path)
  if not ok_ffi then return end
  pcall(function()
    local fd = ffi.C.open(path, 0) -- O_RDONLY
    if fd and fd >= 0 then
      pcall(function() ffi.C.fsync(fd) end)
      pcall(function() ffi.C.close(fd) end)
    end
  end)
end
local function write_atomic(path, content)
  local tmp = path .. ".tmp"
  local f = io.open(tmp, "wb")
  if not f then return false end
  local ok = f:write(content)
  f:close()
  if not ok then os.remove(tmp); return false end
  fsync_path(tmp)
  local okr = os.rename(tmp, path)
  if not okr then
    -- Windows rejects rename-over-existing; the device is Linux and uses the
    -- atomic path above.  This fallback only keeps off-device tests working.
    os.remove(path)
    okr = os.rename(tmp, path)
  end
  if not okr then os.remove(tmp); return false end
  return true
end

local function redact_url(u)
  u = tostring(u or "")
  u = u:gsub("^([%a][%w+.-]*://)[^/@]+@", "%1***@")
  local base = u:match("^([^?#]+)") or u
  if u:find("[?#]", 1) then return base .. "?[redacted]" end
  return base
end

local function redact_text(s)
  return (tostring(s or ""):gsub("([%a][%w+.-]*://[^%s\"'<>]+)", function(u) return redact_url(u) end))
end

-- Keep tern.log bounded.  At startup keep the newest ~32 KiB when it grew past
-- 64 KiB, dropping a partial first line (audit F10).
local LOG_MAX_BYTES, LOG_KEEP_BYTES = 65536, 32768
local function trim_log()
  local path = HOME .. "/tern.log"
  local f = io.open(path, "rb")
  if not f then return end
  local size = f:seek("end") or 0
  if size <= LOG_MAX_BYTES then f:close(); return end
  f:seek("set", size - LOG_KEEP_BYTES)
  local tail = f:read("*a") or ""
  f:close()
  local nl = tail:find("\n")
  if nl then tail = tail:sub(nl + 1) end
  write_atomic(path, tail)
end
trim_log()

-- N13: keep one append handle instead of opening the log once per line.
-- Every line is flushed immediately so crash logs and tests see it at once.
local log_fh = nil
local function log(s)
  if not log_fh then
    log_fh = io.open(HOME .. "/tern.log", "a")
  end
  if log_fh then
    log_fh:write(os.date("%m-%d %H:%M:%S ") .. redact_text(s) .. "\n")
    log_fh:flush()
  end
end
local function uptime_ms()
  local f = io.open("/proc/uptime", "r")
  if not f then return 0 end
  local s = f:read("*l") or ""
  f:close()
  return math.floor((tonumber(s:match("^([%d%.]+)")) or 0) * 1000 + 0.5)
end
local BOOT_UPTIME_MS = uptime_ms()
-- Quick win: clock + battery in the list header (uiux10).  Paths can be
-- redirected for tests/hosts with different power-supply names.
-- Quick win: clock + battery in the list header (uiux10).  Kept in one table
-- to respect LuaJIT's 200-locals-per-function limit.  Paths can be redirected
-- for tests/hosts with different power-supply names.
local status = {
  capacity_path = os.getenv("TERN_BATTERY_CAPACITY_PATH") or "/sys/class/power_supply/battery/capacity",
  battery_path = os.getenv("TERN_BATTERY_STATUS_PATH") or "/sys/class/power_supply/battery/status",
  ac_path = os.getenv("TERN_AC_STATUS_PATH") or "/sys/class/power_supply/ac/status",
  cache_at = nil, cache_text = "",
}
status.read_line = function(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local s = f:read("*l")
  f:close()
  return s
end
-- Listen-only mode saves the exact backlight brightness at load and restores
-- that value when playback stops (or on shutdown).
-- AUDIT-3 P1: a crash while the screen is off must never turn 0 into the
-- "original" brightness on the next boot.  Before blanking we persist the real
-- value to $HOME/.backlight_saved; the next start (or the launcher EXIT trap)
-- restores it and removes the file.  0/missing is never accepted as an
-- original: fall back to max_brightness/2 so the screen stays usable.
status.backlight_path = os.getenv("TERN_BACKLIGHT_PATH") or "/sys/class/backlight/backlight/brightness"
status.backlight_saved_path = HOME .. "/.backlight_saved"
status.backlight_max_path = os.getenv("TERN_BACKLIGHT_MAX_PATH")
  or (status.backlight_path:gsub("/brightness$", "/max_brightness"))
status.backlight_original = nil
status.backlight_off = false
status.backlight_value = function(path)
  local raw = status.read_line(path)
  local v = tonumber((tostring(raw or "")):match("^%s*(%d+)"))
  if v and v > 0 then return v end
  return nil, raw
end
status.backlight_write = function(v)
  local f = io.open(status.backlight_path, "w")
  if not f then return false end
  f:write(tostring(v) .. "\n"); f:close()
  return true
end
status.init_backlight = function()
  local saved, saved_raw = status.backlight_value(status.backlight_saved_path)
  if saved then
    -- Previous run blanked the screen and never restored it (crash/kill):
    -- put the real brightness back and consume the marker.
    if status.backlight_write(saved) then os.remove(status.backlight_saved_path) end
    status.backlight_original = saved
    log("listen-only: recovered saved backlight " .. tostring(saved) .. " after unclean exit")
    return
  end
  if saved_raw ~= nil then
    -- An invalid marker (0/blank/garbage) is never used as the original.
    os.remove(status.backlight_saved_path)
    log("listen-only: ignored invalid .backlight_saved")
  end
  local cur = status.backlight_value(status.backlight_path)
  if cur then status.backlight_original = cur; return end
  -- Brightness 0 or missing with no saved value: the old code would treat 0 as
  -- the original forever.  Use max_brightness/2 and write it now so the screen
  -- is usable.
  local mx = status.backlight_value(status.backlight_max_path)
  local mx_known = mx ~= nil
  mx = mx or 255
  local fb = math.max(1, math.floor(mx / 2))
  if not status.backlight_write(fb) then
    log("listen-only: cannot write backlight fallback " .. tostring(fb))
  end
  status.backlight_original = fb
  log("listen-only: brightness 0/missing; fallback to max_brightness/2=" .. tostring(fb) .. (mx_known and "" or " (max_brightness unreadable; assumed 255)"))
end
status.init_backlight()
status.set_backlight_off = function(off)
  if not status.backlight_original then return end
  if off and not status.backlight_off then
    -- Persist the original first: if that fails, do not blank the screen.
    if not write_atomic(status.backlight_saved_path, tostring(status.backlight_original) .. "\n") then
      log("listen-only: cannot write .backlight_saved; screen left on")
      return
    end
    if status.backlight_write(0) then
      status.backlight_off = true
      log("listen-only: backlight off (was " .. tostring(status.backlight_original) .. ")")
    else
      os.remove(status.backlight_saved_path)
      log("listen-only: cannot write backlight; screen left on")
    end
  elseif (not off) and status.backlight_off then
    if status.backlight_write(status.backlight_original) then
      os.remove(status.backlight_saved_path)
      status.backlight_off = false
      log("listen-only: backlight restored " .. tostring(status.backlight_original))
    end
  end
end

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
if jit and jit.arch == "arm64" and jit.version == "LuaJIT 2.1.0-beta3" then
  status.jit_off = true
  status.jit_version = tostring(jit.version or "")
end
status.clock_battery_text = function()
  local now = uptime_ms()
  if status.cache_at ~= nil and now >= status.cache_at and now - status.cache_at < 10000 then return status.cache_text end
  local text = os.date("%H:%M")
  local cap = tonumber((status.read_line(status.capacity_path) or ""):match("(%d+)"))
  if cap then
    cap = math.max(0, math.min(100, cap))
    text = text .. "  " .. string.format("%d%%", cap)
    local bst = tostring(status.read_line(status.battery_path) or "")
    local acst = tostring(status.read_line(status.ac_path) or "")
    if bst == "Charging" or acst == "Charging" then text = text .. " 充电" end
  end
  status.cache_at = now
  status.cache_text = text
  return text
end
local function basename(path)
  local b = tostring(path or "?"):match("([^/]+)$") or "?"
  return (b:gsub("%.[%w]+$", ""))
end
local sourceName = basename(PLAYLIST)

local function source_file(path)
  local info = {}
  local utils = nil
  local ok = pcall(function() utils = require("mp.utils") end)
  if not ok and type(mp) == "table" and type(mp.utils) == "table" then utils = mp.utils end
  if utils and utils.file_info then
    local ok2, got = pcall(utils.file_info, path)
    if ok2 and type(got) == "table" then info = got end
  end
  return { name = basename(path), file = path, real = path,
    mtime = info.mtime or 0, size = info.size or 0 }
end

local Data = require("data")
local Library = require("library")
local U = require("ui")
local CACHE_VERSION = 2
local data = Data.new({ log = log, getCwd = function() return HOME end, CACHE_VERSION = CACHE_VERSION, SKIP_GROUP_MARK = "更新时间" })
local lib = Library.new({ log = log, getCwd = function() return HOME end, sanitizeLine = data.sanitizeLine })
lib.loadFavorites(); lib.loadRecents()
local Bitmap = nil
do local ok, mod = pcall(require, "bitmap"); if ok then Bitmap = mod else log("bitmap module unavailable: " .. tostring(mod)) end end
local Mascot = nil
do local ok, mod = pcall(require, "mascot"); if ok then Mascot = mod else log("mascot module unavailable: " .. tostring(mod)) end end
local bitmap_present = false
local BITMAP_ID = 55
local BITMAP_RAW = os.getenv("TERN_FRAME_PATH") or "/tmp/tern_frame.raw"
local function bitmap_remove()
  if bitmap_present then pcall(mp.commandv, "overlay-remove", BITMAP_ID); bitmap_present = false end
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

local sf = source_file(PLAYLIST)
local boot_channels, boot_result = load_channels_from(sf, false)
local channels = boot_channels or {}
local boot_error = nil
if not boot_channels then
  if boot_result == "parse" then boot_error = "节目源解析失败，请检查文件或更换节目源"
  elseif boot_result ~= "missing" then boot_error = "无法读取节目源，请检查文件或更换节目源" end
  if boot_result ~= "missing" then log("playlist load error: " .. tostring(boot_result))
  else log("playlist not found: " .. PLAYLIST) end
end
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
  sleepWarn = false, sleepDark = false,
  autoUpdateSeq = 0, updateBusy = false, autoReloadPending = false,
  search = nil, lineCheck = nil, lineCheckSeq = 0, lineTimes = {}, lineTimesDisk = nil,
  searchLast = "", searchLastPath = HOME .. "/search_last.txt" }
do
  local f = io.open(HOME .. "/line_times.txt", "r")
  if f then
    local raw = f:read("*a") or ""; f:close()
    state.lineTimesDisk = raw
    for line in raw:gmatch("[^\r\n]+") do
      local ms, at, url = line:match("^(-?%d+)\t(%d+)\t(.+)$")
      if ms and at and url then state.lineTimes[url] = { ms = tonumber(ms), at = tonumber(at) } end
    end
  end
end

-- UX-A: the last search query is remembered across closing/reopening search
-- and app restarts (a small file in HOME; queries are keyboard letters only).
state.load_last_search = function()
  local f = io.open(state.searchLastPath, "r")
  if not f then return end
  local raw = (f:read("*a") or ""):gsub("[%r%n]", ""); f:close()
  if #raw > 0 and #raw <= 40 then state.searchLast = raw end
end
state.load_last_search()

local SETTINGS_COUNT = 16
local SETTINGS_SHOW = 13
local LOG_ROWS = 14

local function currentRows() return lib.filterRows(allRows, state.tab) end
local function esc(s)
  s = tostring(s or ""):gsub("[\r\n\t]", " ")
  s = s:gsub("%{", "｛"):gsub("%}", "｝"):gsub("\\", "／")
  return s
end
local function utf8chars(s)
  local out = {}
  s = tostring(s or "")
  local i = 1
  while i <= #s do
    local b = s:byte(i)
    local n = 1
    if b >= 0xF0 then n = 4 elseif b >= 0xE0 then n = 3 elseif b >= 0xC0 then n = 2 end
    out[#out + 1] = s:sub(i, i + n - 1)
    i = i + n
  end
  return out
end
local function uth(s, maxn)
  local cs = utf8chars(tostring(s or ""))
  if #cs <= maxn then return tostring(s or "") end
  local out = {}
  for i = 1, maxn - 1 do out[i] = cs[i] end
  return table.concat(out) .. "…"
end

local ov = mp.create_osd_overlay("ass-events")
ov.res_x = W; ov.res_y = H; ov.z = 10
local vol_ov = mp.create_osd_overlay("ass-events")
vol_ov.res_x = W; vol_ov.res_y = H; vol_ov.z = 12
local SETTINGS_PATH = HOME .. "/settings.txt"
local THEME_ORDER = { "modern", "dos386", "amber", "green", "mono" }
local THEME_NAMES = { modern = "现代", dos386 = "DOS 386", amber = "琥珀终端", green = "绿色终端", mono = "经典黑白" }
-- Modern palette is defined once as RGB and converted to ASS's BGR order by C().
-- Keeping the values in RGB makes the five historic R/B swaps impossible to repeat.
local MODERN = {
  font = "Noto Sans SC",
  bg = "05090D", header = "0E1820", border = "35586A", divider = "35586A", selection = "1B2D39",
  fg = "F0F3F5", accent = "9CD7FF", highlight = "9CD7FF", warn = "FFD54A", dim = "AAB8C2", dim2 = "AAB8C2", danger = "FF9999",
  focusBg = "FFD54A", focusFg = "10181F", keyBg = "1B2D39", keyBorder = "35586A", empty = "35586A", placeholder = "AAB8C2",
}
local function rgb_bgr(hex)
  hex = tostring(hex or ""):gsub("#", "")
  if #hex ~= 6 then return hex:upper() end
  return (hex:sub(5, 6) .. hex:sub(3, 4) .. hex:sub(1, 2)):upper()
end
local function C(hex) return rgb_bgr(hex) end
local function rgb_table_bgr(t)
  return string.format("%02X%02X%02X", t[3] or 0, t[2] or 0, t[1] or 0)
end
local function theme_from_pal(name, font, scale)
  local pal = Bitmap and Bitmap.PAL and Bitmap.PAL[name]
  if not pal then return nil end
  return { font = font, scale = scale, bg = rgb_table_bgr(pal.bg), fg = rgb_table_bgr(pal.text),
    accent = rgb_table_bgr(pal.accent), highlight = rgb_table_bgr(pal.focusBg), warn = rgb_table_bgr(pal.warn),
    dim = rgb_table_bgr(pal.dim), dim2 = rgb_table_bgr(pal.dim), danger = rgb_table_bgr(pal.danger) }
end

-- UI-UX.md §7: retro palettes are generated from Bitmap.PAL (one source of truth).
local THEMES = {
  dos386 = theme_from_pal("dos386", "Unifont", 0.68),
  amber = theme_from_pal("amber", "Unifont", 0.68),
  green = theme_from_pal("green", "Unifont", 0.68),
  mono = theme_from_pal("mono", "Unifont", 0.75),
}
local settings = { theme = "modern", timeout = 20, goodlines = true, show_numbers = true, row_mode = "channel", scanlines = false, splash = true, splash_seconds = 1, splash_detail = true, hide_groups = "", start_mode = "resume", channel_banner = true, play_hints = "on", volume_scope = "play", auto_failover = true, aspect = "keep", bitrate = 0, decode = "quality", play_info = "off", hwdec = false, sleep_timer = 0, auto_update = false, volume_level = false, listen_only = false, sleep_end = "stop", volume = 80, source = "" }
do
  local f = io.open(SETTINGS_PATH, "r")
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
if not THEMES[settings.theme] then settings.theme = "modern" end
if settings.row_mode ~= "line" then settings.row_mode = "channel" end
if settings.start_mode ~= "resume" and settings.start_mode ~= "auto" and settings.start_mode ~= "first" then settings.start_mode = "resume" end
if settings.volume_scope ~= "play" and settings.volume_scope ~= "both" then settings.volume_scope = "play" end
if settings.play_hints ~= "on" and settings.play_hints ~= "off" then settings.play_hints = "on" end
if settings.aspect ~= "keep" and settings.aspect ~= "panscan" and settings.aspect ~= "stretch" then settings.aspect = "keep" end
if settings.bitrate ~= 0 and settings.bitrate ~= 1000000 and settings.bitrate ~= 2500000 and settings.bitrate ~= 5000000 then settings.bitrate = 0 end
if settings.decode ~= "quality" and settings.decode ~= "smooth" then settings.decode = "quality" end
if settings.play_info ~= "on" and settings.play_info ~= "off" then settings.play_info = "off" end
if settings.hwdec ~= true then settings.hwdec = false end
if settings.splash_seconds ~= 1 and settings.splash_seconds ~= 2 and settings.splash_seconds ~= 3 and settings.splash_seconds ~= 5 then settings.splash_seconds = 1 end
if settings.splash_detail ~= true then settings.splash_detail = false end
local SLEEP_TIMER_ORDER = { 0, 15, 30, 60, 90, 120 }
local SLEEP_TIMER_NAMES = { [0] = "关", [15] = "15 分钟", [30] = "30 分钟", [60] = "60 分钟", [90] = "90 分钟", [120] = "120 分钟" }
if not SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] then settings.sleep_timer = 0 else settings.sleep_timer = tonumber(settings.sleep_timer) end
if settings.auto_update ~= true then settings.auto_update = false end
if settings.volume_level ~= true then settings.volume_level = false end
if settings.listen_only ~= true then settings.listen_only = false end
if settings.sleep_end ~= "stop" and settings.sleep_end ~= "exit" then settings.sleep_end = "stop" end
settings.volume = math.max(0, math.min(100, tonumber(settings.volume) or 80))
local START_MODE_ORDER = { "resume", "auto", "first" }
local TIMEOUT_VALUES = { 10, 15, 20, 30 }
local START_MODE_NAMES = { resume = "回到上次频道", auto = "直接播放上次频道", first = "从第一个频道" }
local VOLUME_SCOPE_ORDER = { "play", "both" }
local VOLUME_SCOPE_NAMES = { play = "仅播放", both = "播放和列表" }
local HINT_MODE_ORDER = { "on", "off" }
local HINT_MODE_NAMES = { on = "开", off = "关" }
local ASPECT_ORDER = { "keep", "panscan", "stretch" }
local ASPECT_NAMES = { keep = "原始（留黑边）", panscan = "填满裁切", stretch = "拉伸" }
local BITRATE_ORDER = { 1000000, 2500000, 5000000, 0 }
local BITRATE_NAMES = { [1000000] = "1 Mbps", [2500000] = "2.5 Mbps", [5000000] = "5 Mbps", [0] = "不限" }
local DECODE_ORDER = { "quality", "smooth" }
local DECODE_NAMES = { quality = "画质优先", smooth = "流畅优先" }
local SETTINGS_TOGGLE_IDS = { auto_failover = true, show_numbers = true, goodlines = true, scanlines = true, splash = true, splash_detail = true, channel_banner = true, play_info = true, hwdec = true, play_hints = true, auto_update = true, volume_level = true, listen_only = true }
local SPLASH_SECONDS_ORDER = { 1, 2, 3, 5 }
local SPLASH_SECONDS_NAMES = { [1] = "1 秒", [2] = "2 秒", [3] = "3 秒", [5] = "5 秒" }
local SOURCE_KB_ROWS = {
  { "a", "b", "c", "d", "e", "f", "g", "h", "i", "j" },
  { "k", "l", "m", "n", "o", "p", "q", "r", "s", "t" },
  { "u", "v", "w", "x", "y", "z", "0", "1", "2", "3" },
  { "4", "5", "6", "7", "8", "9", ".", "/", ":", "_" },
  { "-", "?", "=", "&", "%", "+", "@", "#", "~", "," },
}

local function hw_active()
  local cur = nil
  pcall(function() cur = mp.get_property("hwdec-current") end)
  if state and state.playing and state.loaded and cur and cur ~= "" then
    return cur ~= "no" and cur ~= "nil", tostring(cur)
  end
  local opt = nil
  pcall(function() opt = mp.get_property("hwdec") end)
  if opt and opt ~= "" and opt ~= "no" and opt ~= "nil" then return true, tostring(opt) end
  if cur and cur ~= "" and cur ~= "no" and cur ~= "nil" then return true, tostring(cur) end
  return false, "no"
end
local function decoder_label()
  local on, mode = hw_active()
  if on then return "硬件解码 (" .. mode .. ")" end
  return "软件解码"
end
local function parse_hidden(s)
  s = tostring(s or "")
  local out, cur, i = {}, {}, 1
  while i <= #s do
    local ch = s:sub(i, i)
    if ch == "\\" and i < #s then
      local nxt = s:sub(i + 1, i + 1)
      cur[#cur + 1] = (nxt == "|" or nxt == "\\") and nxt or nxt
      i = i + 2
    elseif ch == "|" then
      local g = table.concat(cur)
      if g ~= "" then out[#out + 1] = g end
      cur = {}; i = i + 1
    else
      cur[#cur + 1] = ch; i = i + 1
    end
  end
  local g = table.concat(cur)
  if g ~= "" then out[#out + 1] = g end
  return out
end
local function encode_hidden(list)
  local out = {}
  for i, g in ipairs(list or {}) do out[i] = tostring(g):gsub("\\", "\\\\"):gsub("|", "\\|") end
  return table.concat(out, "|")
end
local function hidden_set()
  local out = {}
  for _, g in ipairs(parse_hidden(settings.hide_groups)) do out[g] = true end
  return out
end
local function hidden_count()
  return #parse_hidden(settings.hide_groups)
end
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
  local hs = hidden_set()
  local vis, hid = {}, {}
  for _, g in ipairs(group_names()) do
    if hs[g] then hid[#hid + 1] = g else vis[#vis + 1] = g end
  end
  for _, g in ipairs(hid) do vis[#vis + 1] = g end
  return vis
end
local function filter_hidden(rows)
  local hs = hidden_set()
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
  write_atomic(SETTINGS_PATH, table.concat(lines, "\n") .. "\n")
end
local function schedule_settings_save(delay)
  state.volumeSaveSeq = state.volumeSaveSeq + 1
  local seq = state.volumeSaveSeq
  mp.add_timeout(delay or 2.0, function()
    if state.volumeSaveSeq == seq then save_settings() end
  end)
end
local function chrome_rect(out, x, y, w, h, color)
  out[#out + 1] = string.format([[{\an7\pos(0,0)\p1\bord0\shad0\1c&H%s&}m %d %d l %d %d %d %d %d %d]], color, x, y, x + w, y, x + w, y + h, x, y + h)
end

local function chrome_frame(out, x, y, w, h, color, t)
  t = t or 2
  chrome_rect(out, x, y, w, t, color)
  chrome_rect(out, x, y + h - t, w, t, color)
  chrome_rect(out, x, y, t, h, color)
  chrome_rect(out, x + w - t, y, t, h, color)
end

-- Modern-theme ASS chrome: flat ASS vector shapes behind the existing text.
-- Retro themes have their bitmap frames; this is only for settings.theme == modern.
local GOOD_PATH = HOME .. "/goodlines.txt"
local goodlines = {}
local goodlines_disk = nil
do
  local f = io.open(GOOD_PATH, "r")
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
  if write_atomic(GOOD_PATH, content) then goodlines_disk = content end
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
-- Line-check result sentinels stored in lt.ms (negative; healthy results are
-- milliseconds >= 0). They persist and age out like real measurements, and
-- fastest_line_index ignores them.
state.LINE_TIMEOUT = -1
state.LINE_FAILED = -2
state.LINE_UNSUPPORTED = -3
state.LINE_TTL = 7 * 24 * 60 * 60

-- P5: curl can only time HTTP(S); other allowed schemes (rtmp, rtsp, udp, ...)
-- are reported as 不支持测速 instead of a meaningless failure.
state.line_probeable = function(url)
  local scheme = tostring(url or ""):match("^(%a[%w+.-]*)://")
  scheme = scheme and scheme:lower()
  return scheme == "http" or scheme == "https"
end
state.save_line_times = function()
  local now = os.time()
  local lines = {}
  for url, lt in pairs(state.lineTimes or {}) do
    local ms = type(lt) == "table" and tonumber(lt.ms) or nil
    local at = type(lt) == "table" and tonumber(lt.at) or nil
    -- P8: drop entries past the same 7-day TTL that line_time_for enforces, so
    -- rotating-token URLs cannot grow line_times.txt without limit.
    if ms and at and now - at <= state.LINE_TTL then
      lines[#lines + 1] = string.format("%d\t%d\t%s", ms, at, url)
    else
      state.lineTimes[url] = nil
    end
  end
  table.sort(lines)
  local content = table.concat(lines, "\n") .. (#lines > 0 and "\n" or "")
  if content == state.lineTimesDisk then return end
  if write_atomic(HOME .. "/line_times.txt", content) then state.lineTimesDisk = content end
end
state.line_time_for = function(url)
  local lt = url and state.lineTimes[url]
  if type(lt) ~= "table" then return nil end
  local at = tonumber(lt.at) or 0; local ms = tonumber(lt.ms)
  if not ms or os.time() - at > state.LINE_TTL then return nil end
  return lt
end
state.line_time_text = function(url)
  local lt = state.line_time_for(url)
  if lt then
    local ms = tonumber(lt.ms) or 0
    -- UX-C: differentiate a real timeout (curl exit 28) from other failures.
    if ms == state.LINE_UNSUPPORTED then return "不支持测速" end
    if ms == state.LINE_FAILED then return "失败" end
    if ms < 0 then return "超时" end
    return string.format("%.1f 秒", ms / 1000)
  end
  -- Non-HTTP(S) lines are never probed: say so even before a check runs.
  if url and url ~= "" and url:match("^(%a[%w+.-]*)://") and not state.line_probeable(url) then return "不支持测速" end
  return ""
end
state.fastest_line_index = function(row)
  local best, bestms = nil, nil
  for i, ci in ipairs(row.lines or {}) do
    local ch = channels[ci]; local lt = state.line_time_for(ch and ch.url)
    local ms = lt and tonumber(lt.ms)
    -- Only healthy measurements can be the fastest line; -1/-2/-3 are sentinels.
    if ms and ms >= 0 then
      if not bestms or ms < bestms then best = i; bestms = ms end
    end
  end
  return best
end
-- UX-C: display order for the line picker once line-check data exists. Healthy
-- lines come first (fastest first); failed/unsupported/unmeasured lines keep
-- their original order behind them. The values stay original row.lines indices;
-- row.lines itself is never reordered and the picker stores a display position.
state.line_order = function(row)
  local n = #(row and row.lines or {})
  local order, msBy, any = {}, {}, false
  for i = 1, n do
    order[i] = i
    local ch = channels[row.lines[i]]
    local lt = state.line_time_for(ch and ch.url)
    local ms = lt and tonumber(lt.ms)
    if ms then
      any = true
      if ms >= 0 then msBy[i] = ms end
    end
  end
  if any and n > 1 then
    table.sort(order, function(a, b)
      local ma, mb = msBy[a], msBy[b]
      if ma and mb then if ma ~= mb then return ma < mb end
      elseif ma then return true
      elseif mb then return false end
      return a < b
    end)
  end
  return order
end
-- UX-C: line-picker host. Bracketed IPv6 literals must not be cut at their
-- first ':' (the old pattern showed [2409 instead of [2409:...]:port).
state.url_host = function(url)
  local s = tostring(url or "")
  local rest = s:match("^%a[%w+.-]*://(.*)$")
  if not rest then return s end
  if rest:sub(1, 1) == "[" then
    local host = rest:match("^(%[[^%]]+%])")
    if host then
      local port = rest:match("^%[[^%]]+%]:(%d+)")
      return port and (host .. ":" .. port) or host
    end
  end
  return rest:match("^([^/:]+)") or s
end
-- Channel search across all visible groups (English or pinyin; see src/pinyin.lua).
state.find_channels = function(query)
  local q = tostring(query or "")
  if q:match("^%s*$") then return {} end
  if not state.pinyin then
    local ok, mod = pcall(require, "pinyin")
    if not ok then log("search: pinyin module unavailable: " .. tostring(mod)); return {} end
    state.pinyin = mod
  end
  local P = state.pinyin
  local matches = {}
  for i, row in ipairs(allRows) do
    local score = P.match(row.name or row.key or "", q)
    if score > 0 then matches[#matches + 1] = { row = row, score = score, order = i } end
  end
  table.sort(matches, function(a, b)
    if a.score ~= b.score then return a.score > b.score end
    return a.order < b.order
  end)
  local out = {}
  for i, m in ipairs(matches) do out[i] = m.row end
  return out
end

local render
local auto_update = {}

-- UX-A: search is the first START-menu item (START, A).  This one table drives
-- both the modern list and the retro bitmap menu; menu_key dispatches by label
-- so reordering cannot silently change what A activates.
local MENU_ITEMS = { "搜索频道", "节目源", "重新读取当前源", "设置", "关于", "退出" }

local function list_sources()
  local list, seen = {}, {}
  local p = io.popen("ls -1 \"" .. TV_DIR .. "\"/*.m3u \"" .. TV_DIR .. "\"/*.m3u8 \"" .. TV_DIR .. "\"/*.txt 2>/dev/null")
  if p then
    for line in p:lines() do
      line = line:gsub("\r", "")
      if line ~= "" and not seen[line] then seen[line] = true; list[#list + 1] = line end
    end
    p:close()
  end
  if not seen[PLAYLIST] then list[#list + 1] = PLAYLIST end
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
    sourceName = basename(path); PLAYLIST = path
    channels = {}; allRows = {}; tabs = lib.tabs({})
    state.tab = tabs[1] and tabs[1].id or "fav"; state.row = 1; state.top = 1
    state.loadError = "节目源解析失败，请更换节目源"
    return true
  end
  sourceName = basename(path); PLAYLIST = path
  channels = c or {}
  state.loadError = nil
  allRows = filter_hidden(lib.buildRows(channels, settings.row_mode == "line"))
  tabs = lib.tabs(allRows)
  state.tab = tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id)
  state.row = 1; state.top = 1
  settings.source = path; save_settings()
  log("source switched: " .. path .. " (" .. #channels .. " channels)")
  return true
end

local function set_toast(msg)
  state.toast = msg
  state.toastSeq = state.toastSeq + 1
  local seq = state.toastSeq
  mp.add_timeout(2.5, function()
    if state.toastSeq == seq then state.toast = nil; if render then render() end end
  end)
end

local function clamp_view(rows)
  local n = #rows
  if n == 0 then state.row = 1; state.top = 1; return end
  if state.row < 1 then state.row = 1 elseif state.row > n then state.row = n end
  local show = THEMES[settings.theme] and SHOW or 13
  local maxtop = math.max(1, n - show + 1)
  if state.top < 1 then state.top = 1 elseif state.top > maxtop then state.top = maxtop end
  if state.row < state.top then state.top = state.row
  elseif state.row > state.top + show - 1 then state.top = state.row - show + 1 end
end

local function read_resume()
  local f = io.open(HOME .. "/resume.txt", "r")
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
    if write_atomic(HOME .. "/resume.txt", content) then state.resumeContent = content end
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

function draw_bitmap_list()
  if not Bitmap then return false end
  local ok, err = xpcall(function()
    local rows = currentRows(); clamp_view(rows)
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D: channel names that miss the mono 12 px atlas are drawn whole in the
    -- 16 px fallback face, so fit/measure them with the same atlas choice.
    local function fit_name(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX5: retro first run is the same card as modern: no tab strip, no empty
    -- side panel, title once, the 需要联网 and /storage/roms/TV/ lines, same buttons.
    if #channels == 0 then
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
      local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
      if not pok then error(perr or "present failed") end
      return
    end
    -- UI-UX.md §7: same content and wording as modern, pixel look retained.
    local gtabs = ModernUI.group_tabs()
    local gidx, gtotal = 0, #gtabs
    for i, t in ipairs(gtabs) do if t.id == state.tab then gidx = i end end
    local right = (gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local headTitle = sourceName
    if #channels == 0 then headTitle = state.loadError and "无法读取节目源" or "还没有节目源"; right = "" end
    local clocktext = status.clock_battery_text()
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
      if gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      c:text(16, 68, fit(msg, 480), "dim")
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", uptime_ms())
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 512 - 16 - mw, 190, 4)
      end
    else
      local last = math.min(#rows, state.top + SHOW - 1)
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
        for _, ch in ipairs(utf8chars(ModernUI.display_name(r.name or r.key or ""))) do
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
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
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
function draw_bitmap_modal()
  if not Bitmap then return false end
  local ok, err = xpcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D: fit a channel name with the same font decision name_text() uses
    -- (whole-name 16 px fallback in mono when any glyph misses the 12 px atlas).
    local function fit_name(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local function shell(title, hint)
      c:fill(4, 4, 504, 376, "panel")
      c:frame(4, 4, 504, 376, "frame")
      c:text(12, 8, fit(title, 490), "title")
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
        shell("搜索频道", "A 输入  X 删除  Y 大小写  SELECT 清空  START 查看  B 返回")
        local shown = s.text ~= "" and s.text or "输入英文或拼音：cctv5 / chongqing / cq"
        local chars = utf8chars(shown)
        while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
        c:text(16, 38, table.concat(chars), s.text ~= "" and "text" or "dim")
        local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
        for r, row in ipairs(SOURCE_KB_ROWS) do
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
        local cnt = #state.find_channels(s.text)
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
      if cf.text and cf.text ~= "" then c:text(16, 44, fit(cf.text, 480), "text") end
      button(30, 90, 110, cf.cancel_label or "取消", cf.index == 1)
      button(160, 90, 110, cf.ok_label or "确定", cf.index == 2)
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
      local hs = hidden_set()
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
      c:text(16, 330, string.format("已隐藏 %d / %d 组", hidden_count(), n), "accent")
    elseif state.logView then
      local lv = state.logView
      local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - LOG_ROWS + 1)))
      local last = math.min(#lv.lines, top + LOG_ROWS - 1)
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
    elseif state.settings then
      local sc = state.settings
      local tab = sc.tab or "play"
      if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
      local rows = SettingsKit.rows(tab)
      if sc.index < 1 or sc.index > #rows then sc.index = 1 end
      local currow = rows[sc.index]
      local ahint = currow and currow.action and "A 确定" or (currow and SETTINGS_TOGGLE_IDS[currow.id] and "A 切换" or nil)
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
        local val = sel and ("← " .. row.value .. " →") or row.value
        c:text(16, y, fit(row.label, 300), sel and "focusFg" or "text")
        c:text(500 - c:width(val), y, val, sel and "focusFg" or "accent")
      end
      local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
      c:text(16, 318, fit(desc, 480), state.settingsMsg and "accent" or "dim")
    elseif state.sourceAdd then
      local ad = state.sourceAdd
      shell("添加节目源", "A 输入  X 删除  Y 大小写  SELECT 清空  START 确定  B 返回")
      local shown = ad.text ~= "" and ad.text or "（输入本地路径或 http(s) 链接）"
      local chars = utf8chars(shown)
      while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
      c:text(16, 38, table.concat(chars), ad.text ~= "" and "text" or "dim")
      local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
      for r, row in ipairs(SOURCE_KB_ROWS) do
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
      shell("节目源   共 " .. tostring(n) .. " 个", "↑↓ 选择  L1/R1 翻页  A 使用  X 添加  Y 全部更新  B 返回")
      local show = 11
      local top = math.max(1, math.min(sp.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for i = top, last do
        local path = sp.list[i]
        local y = 42 + (i - top) * 24
        local sel = (i == sp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = ((path == PLAYLIST) and "► " or "") .. fit(basename(path), 260)
        c:text(16, y, fit(label, 478), sel and "focusFg" or "text")
      end
      if sp.msg and sp.msg ~= "" then c:text(16, 340, fit(sp.msg, 478), "warn") end
    elseif state.about then
      shell("关于 Tern TV", "A / B 返回")
      local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
      local mpvshort = tostring(mpvver or ""):match("(%d+%.%d+)")
      c:text(16, 44, fit("Tern TV " .. APP_VERSION .. " (" .. APP_BUILD .. ")", 480), "accent")
      c:text(16, 68, fit("播放器 mpv" .. (mpvshort and (" " .. mpvshort) or "") .. " · Lua UI · 1024×768", 480), "text")
      c:text(16, 92, fit("当前解码: " .. decoder_label(), 480), "text")
      c:text(16, 116, "数据目录: " .. fit(HOME, 360), "text")
      c:text(16, 140, fit("节目源 " .. tostring(#list_sources()) .. " 个 · 频道 " .. tostring(#channels) .. " 个", 480), "text")
      c:text(16, 164, "开源许可见 THIRD_PARTY.md", "dim")
      if Mascot then
        local f = Mascot.frame("idle_sleek", uptime_ms())
        local mw, mh = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 500 - mw, 340 - mh, 4)
      end
    elseif state.menu then
      shell("Tern TV 菜单", "↑↓ 选择   A 确定   B 返回")
      local items = MENU_ITEMS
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
      local phint = "↑↓ 选择  A 播放  Y 测线  B 返回  L1/R1 翻页"
      if lc and lc.row == pr and lc.busy then phint = "测线 " .. tostring(lc.done) .. "/" .. tostring(lc.total) .. "  " .. phint end
      shell("线路选择 — " .. fit_name(ModernUI.display_name(pr.name or ""), 60), phint)
      local gi = goodline_index(pr)
      local fastest = state.fastest_line_index(pr)
      local order = state.line_order(pr)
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
        local host = state.url_host(ch and ch.url or "")
        local tm = state.line_time_text(ch and ch.url)
        local prefix = ((gi == i) and "► " or "") .. "线路 " .. tostring(i) .. (tm ~= "" and (" · " .. tm) or "") .. ((i == fastest) and " · 最快" or "")
        local gap = "    "
        local text = prefix .. gap .. fit(host, math.max(40, 480 - c:width(prefix .. gap)))
        c:text(16, y, fit(text, 480), sel and "focusFg" or "text")
      end
    else
      error("draw_bitmap_modal called without a modal state")
    end
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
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

function draw_bitmap_splash()
  if not Bitmap then return false end
  local ok, err = pcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local started = state.splashStarted or uptime_ms()
    local ms = tonumber(state.splashMs) or 1000
    local elapsed = math.max(0, uptime_ms() - started)
    local detail = settings.splash_detail and true or false -- Lua: 0 is truthy; use a real boolean
    local rowsNow = currentRows()
    local sel = rowsNow[state.row]
    local selname = sel and ModernUI.display_name(sel.name or sel.key or "") or "-"
    local tlabel = state.tab or ""
    for _, t in ipairs(tabs) do if t.id == state.tab then tlabel = t.label or t.id; break end end
    tlabel = ModernUI.display_group(tlabel)
    local resumeText
    if #channels == 0 then resumeText = "等待添加节目源"
    elseif settings.start_mode == "first" then resumeText = "从第一个频道开始"
    elseif settings.start_mode == "auto" then resumeText = "自动播放 · " .. selname
    else resumeText = (tlabel ~= "" and (tlabel .. " · ") or "") .. selname end
    local checks = {
      { "读取设置", THEME_NAMES[settings.theme] or tostring(settings.theme) },
      { "读取节目源", sourceName or "?" },
      { "载入频道", (#channels > 0) and string.format("%d 个 · %d 行", #channels, #allRows) or (state.loadError or "还没有节目源") },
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
    if detail then
      -- Brand block at the top, then the real (already completed) boot checklist
      -- and a full progress bar. Colours follow the active pixel theme.
      c:text(math.floor((512 - c:width(t)) / 2), 44, t, "title")
      c:fill(160, 66, 192, 1, "dim")
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 504 - mw, 34, 4)
      end
      c:text(math.floor((512 - c:width(headline)) / 2), 78, fit(headline, 480), "accent")
      local px, py, pw, ph = 24, 104, 464, 140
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
      c:text(24, 256, "启动进度", "dim")
      local pct = "100%"
      c:text(488 - c:width(pct), 256, pct, "accent")
      c:frame(24, 276, 464, 14, "frame")
      c:fill(28, 280, 456, 6, "accent")
    else
      -- Splash detail off: the original compact brand card, but with the new
      -- duration and stage wording.
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 5)
        Mascot.bitmap(c, settings.theme, f, math.floor((512 - mw) / 2), 30, 5)
      end
      c:text(math.floor((512 - c:width(t)) / 2), 128, t, "title")
      c:fill(160, 154, 192, 1, "dim")
      local sub = (stage > #checks) and "准备就绪" or headline
      c:text(math.floor((512 - c:width(sub)) / 2), 170, fit(sub, 480), "text")
      local s = string.format("源: %s   %d 个频道   %d 行", sourceName, #channels, #allRows)
      if c:width(s) > 480 then s = string.format("源: %s   %d 个频道", sourceName, #channels) end
      c:text(math.floor((512 - c:width(s)) / 2), 198, fit(s, 480), "accent")
    end
    c:text(math.floor((512 - c:width(foot)) / 2), 352, foot, "dim")
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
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

local function settings_cycle(order, current, dir)
  local idx = 1
  for i, v in ipairs(order) do if v == current then idx = i; break end end
  idx = ((idx - 1 + (dir or 1)) % #order) + 1
  return order[idx]
end

local function settings_rows(tab)
  local rows = {}
  local function add(id, label, value, desc, action)
    rows[#rows + 1] = { id = id, label = label, value = value, desc = desc, action = action or false }
  end
  if tab == "play" then
    add("auto_failover", "自动换线", settings.auto_failover and "开" or "关", "线路打不开或缓冲超时后，自动尝试下一条线路。")
    add("timeout", "连接超时", tostring(settings.timeout) .. " 秒", "连接等待超过这个时间会换到下一条线路。")
    add("aspect", "画面比例", ASPECT_NAMES[settings.aspect] or "原始（留黑边）", "原始保留完整画面；填满裁切会放大到无黑边。")
    add("bitrate", "码率上限", BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限", "限制多码率 HLS 的最大带宽；单码率源不受影响，不限表示不限制。")
    add("decode", "卡顿时降低画质", DECODE_NAMES[settings.decode] or "画质优先", "流畅优先会跳过部分画面运算，适合卡顿的设备；画质优先不跳过。")
    add("hwdec", "硬件解码（实验）", settings.hwdec and "开" or "关", "降低处理器占用。重新打开 Tern TV 后生效，当前使用：" .. decoder_label() .. "。")
    add("sleep_timer", "睡眠定时", SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] or "关", "开始播放后计时，到点自动停止播放；每次从列表开始播放重新计时。")
    add("volume_level", "音量均衡", settings.volume_level and "开" or "关", "平衡不同频道的音量（mpv dynaudnorm）。")
    add("listen_only", "只听模式", settings.listen_only and "开" or "关", "只听声音：关闭视频并熄灭屏幕，按 B 停止恢复。")
    add("sleep_end", "睡眠结束后", SLEEP_END_NAMES[settings.sleep_end] or "停止播放", "睡眠定时到点后：停止播放并保留列表，或退出 Tern TV 回到 EmulationStation。")
  elseif tab == "list" then
    add("row_mode", "列表模式", settings.row_mode == "line" and "每条线路一行" or "每频道一行", "每条线路一行时，同一频道的线路会分别列出。")
    add("show_numbers", "显示序号", settings.show_numbers and "开" or "关", "在频道前显示当前列表的序号。")
    add("hide_groups", "隐藏分组", hidden_count() > 0 and (tostring(hidden_count()) .. " 组") or "无", "选择不想在分组切换里看到的分组。", true)
    add("start_mode", "启动时", START_MODE_NAMES[settings.start_mode] or settings.start_mode, "选择启动后回到上次频道、直接播放，还是从第一个频道开始。")
    add("goodlines", "记忆可用线路", settings.goodlines and "开" or "关", "播放成功后记住该频道优先使用的线路。")
  elseif tab == "appearance" then
    add("theme", "主题", THEME_NAMES[settings.theme] or tostring(settings.theme), "切换现代或复古界面；复古主题使用像素字体。")
    if THEMES[settings.theme] then
      add("scanlines", "扫描线", settings.scanlines and "开" or "关", "在复古画面上叠加扫描线效果。")
    end
    if THEMES[settings.theme] and settings.theme ~= "mono" then
      add("splash", "启动画面", settings.splash and "开" or "关", "启动时先显示 Tern TV 画面，按任意键可立即进入。")
      add("splash_seconds", "启动画面时长", SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or "1 秒", "启动画面停留的时间；按任意键可以立即进入，无需等待。")
      add("splash_detail", "启动画面详情", settings.splash_detail and "开" or "关", "在启动画面上显示读取设置、节目源、频道和恢复步骤的进度。")
    end
    add("channel_banner", "频道名牌", settings.channel_banner and "开" or "关", "切换频道时在左上角短暂显示频道名和线路。")
    add("play_hints", "操作提示", HINT_MODE_NAMES[settings.play_hints] or "开", "播放时在底部显示按钮提示；SELECT 也会控制它。")
    add("play_info", "播放信息", settings.play_info == "on" and "开" or "关", "播放时显示实时画面、码率和缓冲信息。")
    add("volume_scope", "音量显示", VOLUME_SCOPE_NAMES[settings.volume_scope] or "仅播放", "选择只在播放时还是列表里也显示音量条。")
  else
    add("clear_goodlines", "清除记忆线路", "执行", "下次播放会从第 1 条线路开始。", true)
    add("view_logs", "查看运行日志", "执行", "查看应用和启动器的最近日志。", true)
    add("reset_defaults", "恢复默认设置", "执行", "收藏和播放记录会保留。", true)
    add("auto_update", "自动更新节目源", settings.auto_update and "开" or "关", "开启后最多每 6 小时自动更新全部节目源；失败保留原内容。")
  end
  return rows
end

local function settings_change(id, dir)
  local changed = true
  if id == "auto_failover" then settings.auto_failover = not settings.auto_failover; state.settingsMsg = "自动换线: " .. (settings.auto_failover and "开" or "关")
  elseif id == "timeout" then settings.timeout = settings_cycle(TIMEOUT_VALUES, settings.timeout, dir); state.settingsMsg = "连接超时: " .. tostring(settings.timeout) .. " 秒"
  elseif id == "aspect" then settings.aspect = settings_cycle(ASPECT_ORDER, settings.aspect, dir); state.settingsMsg = "画面比例: " .. (ASPECT_NAMES[settings.aspect] or settings.aspect)
    elseif id == "bitrate" then settings.bitrate = settings_cycle(BITRATE_ORDER, settings.bitrate, dir); state.settingsMsg = "码率上限: " .. (BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限")
  elseif id == "decode" then settings.decode = settings_cycle(DECODE_ORDER, settings.decode, dir); state.settingsMsg = "卡顿时降低画质: " .. (DECODE_NAMES[settings.decode] or settings.decode)
  elseif id == "hwdec" then settings.hwdec = not settings.hwdec; state.settingsMsg = "硬件解码: " .. (settings.hwdec and "开" or "关") .. "（重新打开 Tern TV 后生效）"; log("hardware decode setting: " .. (settings.hwdec and "on" or "off") .. " (restart required)")
  elseif id == "row_mode" then settings.row_mode = (settings.row_mode == "line") and "channel" or "line"; rebuild_row_mode(); state.settingsMsg = "列表模式: " .. ((settings.row_mode == "line") and "每条线路一行" or "每频道一行")
  elseif id == "show_numbers" then settings.show_numbers = not settings.show_numbers; state.settingsMsg = "显示序号: " .. (settings.show_numbers and "开" or "关")
  elseif id == "start_mode" then settings.start_mode = settings_cycle(START_MODE_ORDER, settings.start_mode, dir); state.settingsMsg = "启动时: " .. tostring(START_MODE_NAMES[settings.start_mode]) .. "（重启生效）"
  elseif id == "goodlines" then settings.goodlines = not settings.goodlines; state.settingsMsg = "记忆可用线路: " .. (settings.goodlines and "开" or "关")
  elseif id == "theme" then settings.theme = settings_cycle(THEME_ORDER, settings.theme, dir); state.settingsMsg = "主题: " .. tostring(THEME_NAMES[settings.theme])
  elseif id == "scanlines" then settings.scanlines = not settings.scanlines; state.settingsMsg = "扫描线: " .. (settings.scanlines and "开" or "关")
  elseif id == "splash" then settings.splash = not settings.splash; state.settingsMsg = "启动画面: " .. (settings.splash and "开" or "关")
  elseif id == "splash_seconds" then settings.splash_seconds = settings_cycle(SPLASH_SECONDS_ORDER, settings.splash_seconds, dir); state.settingsMsg = "启动画面时长: " .. (SPLASH_SECONDS_NAMES[tonumber(settings.splash_seconds) or 1] or tostring(settings.splash_seconds) .. " 秒")
  elseif id == "splash_detail" then settings.splash_detail = not settings.splash_detail; state.settingsMsg = "启动画面详情: " .. (settings.splash_detail and "开" or "关")
  elseif id == "channel_banner" then settings.channel_banner = not settings.channel_banner; state.settingsMsg = "频道名牌: " .. (settings.channel_banner and "开" or "关")
  elseif id == "play_hints" then settings.play_hints = settings_cycle(HINT_MODE_ORDER, settings.play_hints, dir); state.settingsMsg = "操作提示: " .. tostring(HINT_MODE_NAMES[settings.play_hints])
  elseif id == "play_info" then settings.play_info = (settings.play_info == "on") and "off" or "on"; state.settingsMsg = "播放信息: " .. (settings.play_info == "on" and "开" or "关")
  elseif id == "volume_scope" then settings.volume_scope = settings_cycle(VOLUME_SCOPE_ORDER, settings.volume_scope, dir); state.settingsMsg = "音量显示: " .. tostring(VOLUME_SCOPE_NAMES[settings.volume_scope])
  elseif id == "sleep_timer" then settings.sleep_timer = settings_cycle(SLEEP_TIMER_ORDER, tonumber(settings.sleep_timer) or 0, dir); state.settingsMsg = "睡眠定时: " .. tostring(SLEEP_TIMER_NAMES[tonumber(settings.sleep_timer) or 0] or "关") .. (tonumber(settings.sleep_timer) ~= 0 and "（开始播放后计时）" or "")
  elseif id == "auto_update" then settings.auto_update = not settings.auto_update; state.settingsMsg = "自动更新节目源: " .. (settings.auto_update and "开（最多每 6 小时一次）" or "关")
  elseif id == "volume_level" then settings.volume_level = not settings.volume_level; state.settingsMsg = "音量均衡: " .. (settings.volume_level and "开" or "关")
  elseif id == "listen_only" then settings.listen_only = not settings.listen_only; state.settingsMsg = "只听模式: " .. (settings.listen_only and "开（下次播放生效）" or "关")
  elseif id == "sleep_end" then settings.sleep_end = settings_cycle(SLEEP_END_ORDER, settings.sleep_end, dir); state.settingsMsg = "睡眠结束后: " .. tostring(SLEEP_END_NAMES[settings.sleep_end] or "停止播放")
  else changed = false end
  if not changed then return false end
  save_settings(); log("setting changed")
  if id == "auto_update" and settings.auto_update and auto_update.run then auto_update.run() end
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
      local chars = utf8chars(shown)
      while #chars > 1 and U.width(table.concat(chars), 30) > 900 do table.remove(chars, 1) end
      U.text(out, 64, 125, table.concat(chars), 30, s.text ~= "" and T.text or T.dim, 4, false)
      local cnt = #state.find_channels(s.text)
      local msg = s.text == "" and "支持英文、全拼 (chongqing) 和首字母 (cq)；空格和标点自动忽略"
        or (cnt > 0 and ("找到 " .. tostring(cnt) .. " 个频道 · 按 START 查看结果") or "没有找到匹配的频道")
      U.text(out, 48, 176, msg, 26, cnt > 0 and T.accent or T.dim, 4, false)
      local x0, y0, kw, kh, gap = 48, 210, 84, 48, 8
      for r, row in ipairs(SOURCE_KB_ROWS) do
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
      m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "Y", "大小写" }, { "B", "返回" }, { "SELECT", "清空" }, { "START", "查看结果" } })
    end
  elseif state.confirm then
    local cf = state.confirm
    m_title(out, cf.title or "确认")
    local clines = {}
    if cf.text and cf.text ~= "" then clines = U.wrap(cf.text, 30, 920, 2) end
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
    local hs = hidden_set()
    m_title(out, "隐藏分组", string.format("已隐藏 %d 组", hidden_count()))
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
    local chars = utf8chars(shown)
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
    for r, row in ipairs(SOURCE_KB_ROWS) do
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
    for i, r in ipairs(rows) do items[i] = { label = r.label, value = r.value } end
    -- P4 adds a 10th play-tab row: tighten the pitch so all rows stay above the divider.
    sc.top = U.list(out, 24, 118, 976, (#rows > 9) and 50 or 52, #rows, items, sc.index, sc.top or 1, { arrows = true })
    U.rect(out, 26, 636, 972, 2, T.line)
    local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
    U.text(out, 34, 668, U.fit(desc, 26, 936), 26, state.settingsMsg and T.accent or T.dim, 4, false)
    -- UX12: A 执行/确定 only on rows that open a dialog; toggles use A 切换;
    -- value rows only need ←→ (A currently also cycles, but the hint stays quiet).
    local currow = rows[sc.index]
    local ahint = nil
    if currow and currow.action then ahint = "确定" elseif currow and SETTINGS_TOGGLE_IDS[currow.id] then ahint = "切换" end
    local shints = { { "↑↓", "选择" }, { "←→", "修改" }, { "L1/R1", "切换分类" } }
    if ahint then shints[#shints + 1] = { "A", ahint } end
    shints[#shints + 1] = { "B", "返回" }
    m_footer(out, shints)
  elseif state.sourcePicker and state.sourcePicker.firstRun and #channels == 0 then
    render_firstrun(out)
  elseif state.sourcePicker then
    local sp = state.sourcePicker
    local n = #sp.list
    m_title(out, "节目源", string.format("共 %d 个", n))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, path in ipairs(sp.list) do
      local cnt = source_channel_count(path)
      items[i] = { label = basename(path), value = cnt and (tostring(cnt) .. " 个频道") or "—", mark = (path == PLAYLIST) and "playing" or nil }
    end
    if sp.index < 1 or sp.index > math.max(1, n) then sp.index = 1 end
    sp.top = U.list(out, 24, 80, 976, 46, 13, items, sp.index, sp.top or 1, {})
    if sp.msg and sp.msg ~= "" then m_message_box(out, sp.msg) end
    m_footer(out, { { "A", "使用" }, { "X", "添加" }, { "Y", "全部更新" }, { "L1/R1", "翻页" }, { "B", "返回" } })
  elseif state.about then
    -- UX7: app build first, player version clearly labelled, real decoder + data.
    m_title(out, "关于 Tern TV")
    m_panel(out, 24, 80, 976, 300)
    local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
    local mpvshort = tostring(mpvver or ""):match("(%d+%.%d+)")
    local player = "播放器 mpv" .. (mpvshort and (" " .. mpvshort) or "") .. " · Lua UI · 1024×768"
    local rows = {
      { "Tern TV " .. APP_VERSION .. " (" .. APP_BUILD .. ")", 30, T.accent, true },
      { player, 28, T.text, false },
      { "当前解码: " .. decoder_label(), 28, T.text, false },
      { "数据目录: " .. HOME, 28, T.text, false },
      { "节目源 " .. tostring(#list_sources()) .. " 个 · 频道 " .. tostring(#channels) .. " 个", 28, T.text, false },
      { "开源许可见 THIRD_PARTY.md", 28, T.dim, false },
    }
    local ay = 122
    for _, row in ipairs(rows) do U.text(out, 48, ay, U.fit(row[1], row[2], 920), row[2], row[3], 4, row[4]); ay = ay + 44 end
    if Mascot then
      local f = Mascot.frame("idle_sleek", uptime_ms())
      local mw, mh = Mascot.size(settings.theme, f, 4)
      Mascot.ass(out, settings.theme, f, 976 - mw, 356 - mh, 4)
    end
    m_footer(out, { { "A / B", "返回" } })
  elseif state.menu then
    m_title(out, "Tern TV 菜单")
    m_panel(out, 24, 80, 976, 430)
    local items = {}
    for i, label in ipairs(MENU_ITEMS) do items[i] = { label = label, value = "" } end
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
    local title_right = tostring(#pr.lines) .. " 条线路"
    if lc and lc.row == pr and lc.busy then title_right = "测线 " .. tostring(lc.done) .. "/" .. tostring(lc.total) .. " · " .. title_right end
    m_title(out, "线路选择 — " .. U.fit(ModernUI.display_name(pr.name or pr.key or ""), 36, 720), title_right)
    m_panel(out, 24, 80, 976, 618)
    local gi = goodline_index(pr)
    local fastest = state.fastest_line_index(pr)
    local order = state.line_order(pr)
    local items = {}
    for d, oi in ipairs(order) do
      local ch = channels[pr.lines[oi]]
      local label = "线路 " .. tostring(oi)
      local tm = state.line_time_text(ch and ch.url)
      if tm ~= "" then label = label .. " · " .. tm end
      if oi == fastest then label = label .. " · 最快" end
      items[d] = { label = label, value = state.url_host(ch and ch.url or ""), mark = (oi == gi) and "playing" or nil }
    end
    p.top = U.list(out, 24, 80, 976, 44, 13, items, p.index, p.top or 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "Y", "测线" }, { "A", "播放此线路" }, { "B", "返回" } })
  elseif #channels == 0 then
    render_firstrun(out)
  else
    local rows = currentRows()
    local gidx, gtotal = 0, 0
    for i, t in ipairs(tabs) do if not t.virtual then gtotal = gtotal + 1; if t.id == state.tab then gidx = gtotal end end end
    local right = (gtotal > 0 and gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local clocktext = status.clock_battery_text()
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
      if gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      -- UI-UX.md §5.6/§6: each empty state is one line; size to fit the list pane.
      U.text(out, 48, 200, U.fit(msg, 26, 600), 26, T.dim, 4, false)
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", uptime_ms())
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

-- UX-D: mono fallback name metrics.  The curated 12 px Fusion atlas covers all UI
-- strings but not every channel-name glyph (e.g. U+7762).  Without this a missing
-- glyph falls back to the 16 px Unifont per character and mixes two font sizes
-- inside one name.  For a name that misses the atlas, draw the whole name in
-- the 16 px face and measure it with the same atlas so fit() stays exact.
local MONO_ATLAS = nil
local function mono_atlases()
  if MONO_ATLAS == nil then
    local ok1, fusion = pcall(require, "glyphs_fusion")
    local ok2, unifont = pcall(require, "glyphs_unifont")
    MONO_ATLAS = { fusion = ok1 and fusion or false, unifont = ok2 and unifont or false }
  end
  return MONO_ATLAS.fusion or nil, MONO_ATLAS.unifont or nil
end
local function utf8cp(ch)
  local b1 = ch:byte(1)
  if not b1 then return nil end
  if b1 < 0x80 then return b1 end
  if b1 < 0xE0 then return (b1 - 0xC0) * 64 + (ch:byte(2) or 0x80) - 0x80 end
  if b1 < 0xF0 then return ((b1 - 0xE0) * 64 + (ch:byte(2) or 0x80) - 0x80) * 64 + (ch:byte(3) or 0x80) - 0x80 end
  return ((b1 - 0xF0) * 64 + (ch:byte(2) or 0x80) - 0x80) * 4096 + ((ch:byte(3) or 0x80) - 0x80) * 64 + (ch:byte(4) or 0x80) - 0x80
end
local function mono_needs_fallback(s)
  if settings.theme ~= "mono" then return false end
  local fusion, unifont = mono_atlases()
  if not fusion or not unifont then return false end
  for _, ch in ipairs(utf8chars(s)) do
    local cp = utf8cp(ch)
    if cp and not fusion[cp] then return true end
  end
  return false
end
local function name_width(c, s)
  if mono_needs_fallback(s) then
    local _, unifont = mono_atlases()
    local saved = c.glyphs; c.glyphs = unifont
    local w = c:width(s)
    c.glyphs = saved
    return w
  end
  return c:width(s)
end
local function name_text(c, x, y, s, key)
  if mono_needs_fallback(s) then
    local _, unifont = mono_atlases()
    local saved = c.glyphs; c.glyphs = unifont
    local ex = c:text(x, y, s, key)
    c.glyphs = saved
    return ex
  end
  return c:text(x, y, s, key)
end
  return { render = render_modern, display_name = display_name, display_group = display_group, group_resolution = group_resolution, message_box = m_message_box, group_tabs = content_group_tabs, row_value = row_value, group_counts = group_counts, active_tab_index = active_tab_index, name_width = name_width, name_text = name_text }
end)()
render = function()
  if state.playing then
    bitmap_remove()
    pcall(function() ov:remove() end)
    return
  end
  if state.splash and Bitmap and THEMES[settings.theme] then
    if draw_bitmap_splash() then return end
  end
  if Bitmap and THEMES[settings.theme] then
    if (state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.logView or state.sourceAdd or state.search or state.tabPicker) then
      if draw_bitmap_modal() then return end
    elseif draw_bitmap_list() then
      return
    end
  end
  if not THEMES[settings.theme] then ModernUI.render(); return end
  -- N8: if a retro bitmap renderer fails, fall back to the modern renderer
  -- instead of the removed pre-redesign ASS screens.  Remove ALL stale
  -- overlays and playback-overlay state first: an old amber bitmap/ASS frame
  -- left under/over the modern list looked like a mixed theme.
  pcall(function() ov:remove() end)
  pcall(mp.commandv, "overlay-remove", BITMAP_ID)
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

local show_play_message
local function toast_render(msg)
  if state.playing then show_play_message(msg); return end
  set_toast(msg)
  render()
end

local function ass_text_units(s, fs)
  local w = 0
  for _, ch in ipairs(utf8chars(s)) do
    if ch:byte() < 128 then w = w + fs * 0.58 else w = w + fs end
  end
  return math.floor(w + 0.5)
end

function overlay_style()
  local th = THEMES[settings.theme]
  if th then
    return { bg = th.bg, border = th.accent or th.fg, fg = th.fg,
      accent = th.highlight or th.accent or th.fg, dim = th.dim or th.fg,
      key = th.accent or th.highlight or th.fg, empty = th.dim or th.fg, font = th.font or "Unifont" }
  end
  return { bg = C(MODERN.bg), border = C(MODERN.border), fg = C(MODERN.fg),
    accent = C(MODERN.highlight), key = C(MODERN.focusBg), dim = C(MODERN.dim),
    empty = C(MODERN.empty), font = MODERN.font }
end

function add_overlay_box(lines, x, y, w, h, st)
  local sh = {}
  chrome_rect(sh, x, y, w, h, st.bg)
  chrome_frame(sh, x, y, w, h, st.border, 2)
  for _, l in ipairs(sh) do lines[#lines + 1] = l end
end

-- UX1: one entry per action, shared by both playback renderers.  The old list
-- duplicated 换台/换线, which pushed L2/R2 音量 off every screen.
local function play_hint_items()
  return {
    { "↑↓ L1/R1", "换台" }, { "←→ X", "换线" }, { "A", state.paused and "继续" or "暂停" },
    { "Y", "收藏" }, { "B", "返回" }, { "SELECT", state.stats and "隐藏" or "信息" },
    { "L2/R2", "音量" },
  }
end
local function play_help_fits(items)
  local function plain(gs)
    local p = {}
    for _, kv in ipairs(gs) do p[#p + 1] = kv[1] .. kv[2] end
    return table.concat(p, "  ")
  end
  return ass_text_units(plain(items), 24) <= 930
end
function play_help_text(st)
  -- UI-UX.md §5.3/§7: same hint set as modern.
  local groups = play_hint_items()
  local function plain(gs)
    local p = {}
    for _, kv in ipairs(gs) do p[#p + 1] = kv[1] .. kv[2] end
    return table.concat(p, "  ")
  end
  while #groups > 4 and ass_text_units(plain(groups), 24) > 930 do table.remove(groups) end
  local parts = {}
  for _, kv in ipairs(groups) do
    parts[#parts + 1] = string.format("{\\c&H%s&}%s{\\c&H%s&}%s", st.key or st.accent, kv[1], st.fg, kv[2])
  end
  return table.concat(parts, "  ")
end
local CODEC_SHORT = { h264 = "H.264", hevc = "H.265", vp9 = "VP9", av1 = "AV1", mpeg2video = "MPEG-2", mpeg4 = "MPEG-4", vc1 = "VC-1" }
local AUDIO_SHORT = { aac = "AAC", mp3 = "MP3", ac3 = "AC3", eac3 = "EAC3", opus = "Opus", flac = "FLAC", vorbis = "Vorbis" }
local function fmt_bytes_rate(v)
  v = tonumber(v)
  if not v or v <= 0 then return "-" end
  if v >= 1048576 then return string.format("%.2f MB/s", v / 1048576) end
  if v >= 1024 then return string.format("%.0f KB/s", v / 1024) end
  return string.format("%d B/s", math.floor(v + 0.5))
end
local function fmt_bits(v)
  v = tonumber(v)
  if not v or v <= 0 then return "-" end
  if v >= 1000000 then return string.format("%.2f Mbps", v / 1000000) end
  if v >= 1000 then return string.format("%.0f kbps", v / 1000) end
  return string.format("%d bps", math.floor(v + 0.5))
end
-- Ordered by family priority: a long mpv description such as
-- `H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10` contains both h.264 and mpeg-4,
-- so the first matching family must be the specific one. No hash-order pairs().
local CODEC_ALIASES = {
  { "h.264", "H.264" }, { "h264", "H.264" }, { "avc", "H.264" },
  { "h.265", "H.265" }, { "h265", "H.265" }, { "hevc", "H.265" },
  { "vp9", "VP9" }, { "av1", "AV1" },
  { "mpeg-2", "MPEG-2" }, { "mpeg2video", "MPEG-2" }, { "mpeg2", "MPEG-2" },
  { "mpeg-4", "MPEG-4" }, { "mpeg4", "MPEG-4" },
  { "vc-1", "VC-1" }, { "vc1", "VC-1" },
  { "aac", "AAC" }, { "mp3", "MP3" }, { "eac3", "EAC3" }, { "ac-3", "AC3" }, { "ac3", "AC3" },
  { "opus", "Opus" }, { "flac", "FLAC" }, { "vorbis", "Vorbis" },
}
local function short_codec(v, map)
  local raw = tostring(v or "")
  local s = raw:match("^([%w_%-]+)") or ""
  if s ~= "" and map[s] then return map[s] end
  -- UX2 fallback for mpv's long description.
  local low = raw:lower()
  for _, pair in ipairs(CODEC_ALIASES) do
    if low:find(pair[1], 1, true) then return pair[2] end
  end
  if s == "" then return "" end
  return map[s] or s:upper()
end
local function pnum(name)
  local v = mp.get_property(name)
  return tonumber(v)
end
local function pstr(name)
  local v = mp.get_property(name)
  return v
end
local function sample_play_stats()
  local d = {}
  d.net = fmt_bytes_rate(pnum("cache-speed"))
  local buf = pnum("demuxer-cache-duration")
  d.buf = (buf and buf >= 0) and string.format("%.1f s", buf) or "-"
  local w = pnum("width") or pnum("dwidth")
  local h = pnum("height") or pnum("dheight")
  d.res = (w and h and w > 0 and h > 0) and string.format("%d×%d", w, h) or "-"
  local fps = pnum("estimated-vf-fps") or 0
  if fps <= 0 then fps = pnum("container-fps") or 0 end
  d.fps = (fps > 0) and string.format("%.1f fps", fps) or "-"
  -- UX2: video-format/audio-codec-name hold the short names (h264, aac).
  -- Older mpv/stubs only expose the long descriptions; fall back safely.
  local vc = short_codec(pstr("video-format"), CODEC_SHORT)
  if vc == "" then vc = short_codec(pstr("video-codec"), CODEC_SHORT) end
  local hw = tostring(pstr("hwdec-current") or "no")
  local dec = (hw == "no" or hw == "" or hw == "nil") and "软解" or "硬解"
  d.codec = (vc ~= "") and (vc .. " · " .. dec) or "-"
  local vb = pnum("video-bitrate") or 0
  if vb <= 0 then vb = (pnum("packet-video-bitrate") or 0) * 1000 end
  d.vbr = fmt_bits(vb)
  local ac = short_codec(pstr("audio-codec-name"), AUDIO_SHORT)
  if ac == "" then ac = short_codec(pstr("audio-codec"), AUDIO_SHORT) end
  local ab = pnum("audio-bitrate") or 0
  if ab <= 0 then ab = (pnum("packet-audio-bitrate") or 0) * 1000 end
  local abtxt = fmt_bits(ab)
  if abtxt == "-" then abtxt = "" end
  if ac ~= "" and abtxt ~= "" then d.audio = ac .. " · " .. abtxt
  elseif ac ~= "" then d.audio = ac
  elseif abtxt ~= "" then d.audio = abtxt
  else d.audio = "-" end
  local vbcompact = "-"
  if vb >= 1000000 then vbcompact = string.format("%.1fM", vb / 1000000)
  elseif vb >= 1000 then vbcompact = string.format("%.0fk", vb / 1000)
  elseif vb > 0 then vbcompact = string.format("%db", vb) end
  local abcompact = "-"
  if ab >= 1000000 then abcompact = string.format("%.1fM", ab / 1000000)
  elseif ab >= 1000 then abcompact = string.format("%.0fk", ab / 1000)
  elseif ab > 0 then abcompact = string.format("%db", ab) end
  local fpsi = fps
  d.resline = (d.res ~= "-") and ((fpsi > 0) and string.format("%s %d 帧", d.res, math.floor(fpsi + 0.5)) or d.res) or "-"
  -- N12: before the codec is known show just '-', never the misleading '- 软解'.
  d.videoline = (vc ~= "") and (vc .. " " .. dec .. ((vbcompact ~= "-") and (" " .. vbcompact) or "")) or "-"
  d.audioline = ((ac ~= "") and ac or "-") .. ((abcompact ~= "-") and (" " .. abcompact) or "")
  d.bufline = (buf and buf >= 0) and string.format("%.1f 秒", buf) or "-"
  local drops = pnum("drop-frame-count")
  if not drops then drops = (pnum("frame-drop-count") or 0) + (pnum("decoder-frame-drop-count") or 0) end
  d.drops = string.format("%d", math.floor(drops + 0.5))
  local av = pnum("avsync")
  d.sync = av and string.format("%+.3f s", av) or "-"
  d.syncline = av and string.format("%+.3f 秒", av) or "-"
  local r = state.playRow
  if r then
    d.line = uth(r.name or r.key or "", 10) .. " · " .. tostring(state.lineIdx or 1) .. "/" .. tostring(tonumber(r.count) or 1)
  else
    d.line = "-"
  end
  state.statsData = d
end
function draw_play_stats(lines, st)
  -- Retro info card: same seven rows and wording as the modern card (UI-UX §5.3/§7),
  -- painted through the legacy ASS/Unifont overlay path to keep the pixel look.
  local d = state.statsData or {}
  local sleep_txt = state.sleep_remaining_text()
  local x, y, w, h = 598, 24, 402, sleep_txt and 332 or 296
  add_overlay_box(lines, x, y, w, h, st)
  lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}播放信息]], x + 18, y + 24, st.font, st.fg)
  chrome_rect(lines, x + 16, y + 54, w - 32, 1, st.border)
  local rows = {
    { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
    { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" },
    { "音画同步", d.syncline or "-" },
  }
  local ry = y + 62
  for _, r in ipairs(rows) do
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, ry, st.font, st.fg, esc(r[1]))
    lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + w - 18, ry, st.font, st.accent, esc(r[2]))
    ry = ry + 31
  end
  if sleep_txt then
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, ry, st.font, st.accent, esc(sleep_txt))
  end
end
function draw_modern_overlay()
  local T = U.T
  local out = {}
  local connecting_shown = state.connecting and state.connecting.visible
  -- UX-H: state.zapPending is set from the zap press until the connecting card
  -- appears (or playback starts).  Cover the old picture and keep a pending
  -- banner up for that whole window, not just after the card becomes visible.
  local zap_wait = state.zapPending ~= nil
  -- UX3: do not leave the previous channel's picture under the new name while
  -- connecting; cover the video with the canvas colour first.  The banner and
  -- the connecting card are drawn afterwards and stay on top.
  if connecting_shown or zap_wait then U.rect(out, 0, 0, W, H, T.canvas) end
  if state.stats and state.loaded and not connecting_shown and not zap_wait then
    local d = state.statsData or {}
    local sleep_txt = state.sleep_remaining_text()
    local x, y, w, h = 598, 24, 402, sleep_txt and 332 or 296
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, x + 18, y + 24, "播放信息", 30, T.text, 4, true)
    local rows = {
      { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
      { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" }, { "音画同步", d.syncline or "-" },
    }
    local ry = y + 62
    for _, r in ipairs(rows) do
      U.text(out, x + 18, ry, r[1], 26, T.text, 4, false)
      U.text(out, x + w - 18, ry, r[2], 26, T.accent, 6, false)
      ry = ry + 31
    end
    if sleep_txt then U.text(out, x + 18, ry, sleep_txt, 26, T.accent, 4, false) end
  end
  -- UX-H: during the zap wait/load-start window draw a pending banner (→ name)
  -- even though play_line has already cleared the normal channel banner.
  local pv = state.banner
  if not pv and zap_wait and settings.channel_banner and state.connecting and not state.connecting.visible then
    pv = { name = state.connecting.name or "", line = state.connecting.li or 1, count = state.connecting.count or 1 }
  end
  if pv and settings.channel_banner then
    local bx, by, bw = 24, 24, 400
    local sleep_txt = state.sleep_remaining_text()
    local bh = sleep_txt and 84 or 58
    U.box(out, bx, by, bw, bh, T.panel, T.line)
    local bname = ModernUI.display_name(pv.name or "")
    if zap_wait then bname = "→ " .. bname end
    U.text(out, bx + 18, by + 29, U.fit(bname, 28, 236), 28, T.text, 4, true)
    U.text(out, bx + bw - 18, by + 29, string.format("线路 %d/%d", tonumber(pv.line) or 1, tonumber(pv.count) or 1), 24, T.accent, 6, false)
    if sleep_txt then U.text(out, bx + 18, by + 60, sleep_txt, 24, T.accent, 4, false) end
  end
  -- START is the previous-channel button.  It has its own top-centre chip (the
  -- 7-item hint bar is already full); it obeys the hint visibility toggle.
  if state.prevPlay and state.help and not connecting_shown and not zap_wait then
    U.box(out, 432, 30, 160, 46, T.panel, T.line)
    U.text(out, 512, 53, "START 上一台", 24, T.accent, 5, false)
  end
  if connecting_shown then
    local c = state.connecting
    local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
    local count = tonumber(c.count) or 1
    -- Mascot rule: the connecting card is the only playback place for the art;
    -- use the animated glide loader above the title (card grows to make room).
    local w, h = 620, 212
    local x, y = math.floor((1024 - w) / 2), 246
    U.box(out, x, y, w, h, T.panel, T.line)
    if Mascot then
      local f = Mascot.frame("loader", uptime_ms())
      local lw = Mascot.size(settings.theme, f, 3)
      Mascot.ass(out, settings.theme, f, 512 - math.floor(lw / 2), y + 8, 3)
    end
    U.text(out, 512, y + 92, "正在连接 " .. U.fit(c.name or "", 30, 520), 30, T.text, 5, true)
    U.text(out, 512, y + 134, string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20), 26, T.dim, 5, false)
    local hints = { { "B", "返回列表" } }
    if count > 1 then hints[#hints + 1] = { "→", "换下一条线路" } end
    U.hints(out, x + 60, y + 176, w - 120, hints, true)
  end
  local buffering_shown = state.buffering and state.bufferingVisible and not connecting_shown
  if buffering_shown then
    local r = state.playRow
    local count = r and #(r.lines or {}) or 0
    local nextli = ((tonumber(state.lineIdx) or 1) % math.max(1, count)) + 1
    local can = settings.auto_failover and count > 1
    local w, h = 620, 148
    local x, y = math.floor((1024 - w) / 2), 286
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, 512, y + 34, "网络较慢，正在缓冲", 30, T.text, 5, true)
    local detail
    if can then
      local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
      local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
      detail = string.format("%d 秒后自动换到线路 %d", remain, nextli)
    else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
    U.text(out, 512, y + 78, detail, 26, T.dim, 5, false)
    local hints = { { "B", "返回列表" } }
    if can then hints[#hints + 1] = { "→", "现在换线" } end
    U.hints(out, x + 80, y + 118, w - 160, hints, true)
  end
  if state.paused and not connecting_shown and not buffering_shown then
    local w, h = 460, 112
    local x, y = math.floor((1024 - w) / 2), 286
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, 512, y + 36, "已暂停", 30, T.text, 5, true)
    U.hints(out, x + 100, y + 78, w - 200, { { "A", "继续" }, { "B", "返回" } }, true)
  end
  if state.listenPending and state.playing then
    local w, h = 620, 58
    local x, y = math.floor((W - w) / 2), 124
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, 512, y + 29, state.listen_warn_text, 28, T.text, 5, true)
  end
  if state.sleepWarn and state.playing then
    local w, h = 520, 58
    local x, y = math.floor((W - w) / 2), 124
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, 512, y + 29, "即将停止 · 按任意键继续", 28, T.text, 5, true)
  end
  if state.playMsg then ModernUI.message_box(out, state.playMsg) end
  -- UX-G: the connecting card carries its own B/→ hints; hide the bottom hint
  -- bar while it is up so the two rows cannot disagree.
  if state.help and not connecting_shown then
    -- N3: the hint bar needs a panel behind it; bare text disappeared on bright
    -- video (yellow key names on yellow picture).  The info/volume boxes are above.
    U.box(out, 24, 704, 976, 52, T.panel, T.line)
    U.hints(out, 24, 732, 976, play_hint_items(), false)
  end
  if #out == 0 then pcall(function() ov:remove() end)
  else
    ov.data = table.concat(out, "\n")
    pcall(function() ov:update() end)
  end
end

function draw_play_overlay()
  if not state.playing then return end
  if not THEMES[settings.theme] then return draw_modern_overlay() end
  -- UI-UX.md §5.3-§5.5/§7: retro keeps the ASS/Unifont pixel overlay but uses
  -- the same zones, content, hints and wording as the modern cards.
  local lines = {}
  local st = overlay_style()
  local c = state.connecting
  local cshow = c and c.visible
  local bshow = state.buffering and state.bufferingVisible and not cshow
  -- UX-H: cover and pending banner stay up from the zap press until the
  -- connecting card appears (state.zapPending covers both windows).
  local zap_wait = state.zapPending ~= nil
  -- UX3: cover the previous channel's picture with the canvas first; banner/card follow.
  if cshow or zap_wait then chrome_rect(lines, 0, 0, W, H, st.bg) end
  if state.stats and state.loaded and not cshow and not zap_wait then draw_play_stats(lines, st) end
  local pv = state.banner
  if not pv and zap_wait and settings.channel_banner and c and not c.visible then
    pv = { name = c.name or "", line = c.li or 1, count = c.count or 1 }
  end
  if pv and settings.channel_banner then
    local suffix = string.format("   线路 %d/%d", tonumber(pv.line) or 1, tonumber(pv.count) or 1)
    local full = ModernUI.display_name(pv.name or "")
    if zap_wait then full = "→ " .. full end
    local n = 18
    while n > 1 and ass_text_units(uth(full, n), 28) + ass_text_units(suffix, 28) > 350 do n = n - 1 end
    local name = uth(full, n)
    local fs = 28
    local sleep_txt = state.sleep_remaining_text()
    local x, y, w, h = 24, 24, 400, sleep_txt and 84 or 58
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs%d\b1\bord0\shad0\fn%s\c&H%s&}%s{\c&H%s&}%s]], x + 18, y + 14, fs, st.font, st.fg, esc(name), st.accent, esc(suffix))
    if sleep_txt then
      lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, y + 56, st.font, st.accent, esc(sleep_txt))
    end
  end
  if state.prevPlay and state.help and not cshow and not zap_wait then
    add_overlay_box(lines, 432, 30, 160, 46, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,53)\fs24\b1\bord0\shad0\fn%s\c&H%s&}START 上一台]], st.font, st.accent)
  end
  if cshow then
    local count = tonumber(c.count) or 1
    local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
    local title = "正在连接 " .. uth(ModernUI.display_name(c.name or ""), 18)
    local detail = string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20)
    local kc = st.key or st.accent
    local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
    if count > 1 then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} 换下一条线路", kc, st.fg) end
    local w, h = 620, 212; local x = math.floor((W - w) / 2); local y = 246
    add_overlay_box(lines, x, y, w, h, st)
    if Mascot then
      local f = Mascot.frame("loader", uptime_ms())
      local lw = Mascot.size(settings.theme, f, 3)
      Mascot.ass(lines, settings.theme, f, 512 - math.floor(lw / 2), y + 8, 3)
    end
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 92, st.font, st.fg, esc(title))
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 134, st.font, st.accent, esc(detail))
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 176, st.font, hint)
  end
  if bshow then
    local r = state.playRow
    local count = r and #(r.lines or {}) or 0
    local nextli = ((tonumber(state.lineIdx) or 1) % math.max(1, count)) + 1
    local can = settings.auto_failover and count > 1
    local detail
    if can then
      local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
      local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
      detail = string.format("%d 秒后自动换到线路 %d", remain, nextli)
    else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
    local kc = st.key or st.accent
    local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
    if can then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} 现在换线", kc, st.fg) end
    local w, h = 620, 148; local x = math.floor((W - w) / 2); local y = 286
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}网络较慢，正在缓冲]], y + 34, st.font, st.fg)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 78, st.font, st.accent, esc(detail))
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 118, st.font, hint)
  end
  if state.paused and not cshow and not bshow then
    local w, h = 460, 112; local x = math.floor((W - w) / 2); local y = 286
    local kc = st.key or st.accent
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}已暂停]], y + 36, st.font, st.fg)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s}{\c&H%s&}A{\c&H%s&} 继续    {\c&H%s&}B{\c&H%s&} 返回列表]], y + 78, st.font, kc, st.fg, kc, st.fg)
  end
  if state.listenPending and state.playing then
    local w, h = 620, 58
    local x, y = math.floor((W - w) / 2), 124
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 29, st.font, st.fg, esc(state.listen_warn_text))
  end
  if state.sleepWarn and state.playing then
    local w, h = 520, 58
    local x, y = math.floor((W - w) / 2), 124
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}即将停止 · 按任意键继续]], y + 29, st.font, st.fg)
  end
  -- UX-G: hide the bottom hint bar while the connecting card (with its own
  -- B/→ hints) is up, same as the modern overlay.
  if state.help and not cshow then
    add_overlay_box(lines, 26, 710, 972, 46, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,733)\fs24\b1\bord0\shad0\fn%s}%s]], st.font, play_help_text(st))
  end
  if state.playMsg then
    local msg = state.playMsg
    local w = math.min(920, math.max(240, ass_text_units(msg, 30) + 64))
    local x = math.floor((1024 - w) / 2); local y = 628
    add_overlay_box(lines, x, y, w, 60, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 30, st.font, st.fg, esc(msg))
  end
  if #lines == 0 then
    pcall(function() ov:remove() end)
  else
    ov.data = table.concat(lines, "\n")
    pcall(function() ov:update() end)
  end
end
mp.add_periodic_timer(1.0, function()
  if state.playing then
    if state.stats then sample_play_stats() end
    draw_play_overlay()
  end
end)
-- Idle mascot animation: About, the first-run card and empty 收藏/最近 repaint
-- their idle frame (~6 fps) while they are the visible screen.  Nothing is
-- animated over playing video (mascot rule); the splash/loader have their own
-- faster tickers.
mp.add_periodic_timer(0.16, function()
  if state.playing or state.splash then return end
  if state.about then render(); return end
  if state.confirm or state.fail or state.settings or state.sourcePicker or state.menu or state.picker or state.groups or state.logView or state.sourceAdd or state.search or state.tabPicker then return end
  if #channels == 0 then return end -- first-run card uses a static perch_cute
  local rows = currentRows()
  if #rows == 0 and (state.tab == "fav" or state.tab == "recent") then render() end
end)
-- Clock/battery tick: the list header clock only needs a repaint when the
-- minute (or battery) changes.  Skip playback, splash and every modal state; the
-- same conditions as the idle mascot timer, but also covers the normal list.
mp.add_periodic_timer(30.0, function()
  if state.playing or state.splash or state.about then return end
  if state.confirm or state.fail or state.settings or state.sourcePicker or state.menu or state.picker or state.groups or state.logView or state.sourceAdd or state.search or state.tabPicker then return end
  if #channels == 0 then return end
  render()
end)

function toggle_play_info()
  local on = not state.stats
  state.stats = on
  settings.play_info = on and "on" or "off"
  save_settings()
  if on then sample_play_stats() else state.statsData = nil end
  log("play info: " .. settings.play_info)
  draw_play_overlay()
end
function show_channel_banner()
  if not settings.channel_banner then state.banner = nil; draw_play_overlay(); return end
  local r = state.playRow
  if not r then return end
  state.banner = { name = r.name or r.key or "", line = state.lineIdx or 1, count = tonumber(r.count) or 1 }
  state.bannerSeq = state.bannerSeq + 1
  local seq = state.bannerSeq
  draw_play_overlay()
  mp.add_timeout(3.0, function()
    if state.bannerSeq == seq then
      state.banner = nil
      if state.playing then draw_play_overlay() end
    end
  end)
end

show_play_message = function(msg)
  if not state.playing then toast_render(msg); return end
  -- Lower-centre zone is shared by volume and short messages: newest wins.
  state.volumeOsd = nil; state.volumeSeq = state.volumeSeq + 1
  pcall(function() vol_ov:remove() end)
  state.playMsg = msg
  state.playMsgSeq = state.playMsgSeq + 1
  local seq = state.playMsgSeq
  draw_play_overlay()
  log("play message: " .. tostring(msg) .. " update=true")
  mp.add_timeout(2.5, function()
    if state.playing and state.playMsgSeq == seq then
      state.playMsg = nil
      draw_play_overlay()
    end
  end)
end


local function show_play_help()
  if not state.playing then return end
  state.help = true
  state.help_pending = false
  log("play hints shown")
  draw_play_overlay()
end

function toggle_play_help()
  state.help_pending = false
  local on = not state.help
  state.help = on
  settings.play_hints = on and "on" or "off"
  save_settings()
  log("play hints: " .. settings.play_hints)
  if state.playing then draw_play_overlay() end
end

local function arm_play_help()
  if settings.play_hints == "on" then state.help_pending = true end
end

-- SELECT in playback cycles hints -> hints + info -> hidden (UI-UX.md §4/§5.3).
local function cycle_play_overlay()
  if not state.playing then return end
  state.help_pending = false
  if state.stats then
    if state.help then
      -- both -> hidden
      state.help = false; state.stats = false; state.statsData = nil
      settings.play_info = "off"; settings.play_hints = "off"
    else
      -- N10: info-only -> both (adding hints), not straight to hidden.
      state.help = true; state.stats = true
      settings.play_hints = "on"; settings.play_info = "on"
      sample_play_stats()
    end
  elseif state.help then
    -- hints-only -> both
    state.help = true; state.stats = true
    settings.play_hints = "on"; settings.play_info = "on"
    sample_play_stats()
  else
    -- hidden -> hints
    state.help = true; state.stats = false; state.statsData = nil
    settings.play_hints = "on"; settings.play_info = "off"
  end
  save_settings()
  local mode = (state.help and state.stats) and "both" or (state.help and "hints" or (state.stats and "info" or "off"))
  log("play overlay: " .. mode)
  draw_play_overlay()
end

function draw_modern_volume_osd()
  if not state.volumeOsd then pcall(function() vol_ov:remove() end); return end
  local T = U.T
  local out = {}
  local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
  local w, h = 420, 60
  local x, y = math.floor((1024 - w) / 2), 628
  U.box(out, x, y, w, h, T.panel, T.line)
  U.text(out, x + 22, y + 30, "音量", 26, T.text, 4, false)
  local blocks, bw, gap, bx, by, bh = 20, 10, 2, x + 90, y + 21, 18
  local fill = math.min(blocks, math.floor((v + 2.5) / 5))
  for i = 1, blocks do
    U.rect(out, bx + (i - 1) * (bw + gap), by, bw, bh, (i <= fill) and T.accent or T.line)
  end
  U.text(out, x + w - 22, y + 30, tostring(v), 30, T.text, 6, true)
  vol_ov.data = table.concat(out, "\n")
  pcall(function() vol_ov:update() end)
end

local function draw_volume_osd()
  if not THEMES[settings.theme] then return draw_modern_volume_osd() end
  if not state.volumeOsd then
    pcall(function() vol_ov:remove() end)
    return
  end
  -- UI-UX.md §5.3/§7: lower-centre 420×60 zone, same content as modern volume.
  local st = overlay_style()
  local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
  local w, h = 420, 60
  local x, y = math.floor((W - w) / 2), 628
  local lines = {}
  add_overlay_box(lines, x, y, w, h, st)
  lines[#lines + 1] = string.format([[{\an4\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}音量]], x + 22, y + 30, st.font, st.fg)
  local blocks, bw, gap, bx, by, bh = 20, 10, 2, x + 90, y + 21, 18
  local fill = math.min(blocks, math.floor((v + 2.5) / 5))
  for i = 1, blocks do
    local col = (i <= fill) and st.accent or (st.empty or st.dim)
    chrome_rect(lines, bx + (i - 1) * (bw + gap), by, bw, bh, col)
  end
  lines[#lines + 1] = string.format([[{\an6\pos(%d,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%d]], x + w - 22, y + 30, st.font, st.fg, v)
  vol_ov.data = table.concat(lines, "\n")
  pcall(function() vol_ov:update() end)
end

function show_volume_osd(v)
  state.playMsg = nil; state.playMsgSeq = state.playMsgSeq + 1
  state.toast = nil
  state.volumeOsd = v
  log(string.format("play message: 音量 %d%%", math.max(0, math.min(100, math.floor(v + 0.5)))))
  state.volumeSeq = state.volumeSeq + 1
  local seq = state.volumeSeq
  draw_volume_osd()
  if not state.playing and settings.theme ~= "modern" then render() end
  mp.add_timeout(2.5, function()
    if state.volumeSeq == seq then
      state.volumeOsd = nil
      draw_volume_osd()
      if not state.playing and settings.theme ~= "modern" then render() end
    end
  end)
end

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
  local show = THEMES[settings.theme] and SHOW or 13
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

function toggle_fav()
  local r
  if state.playing then r = state.playRow else r = currentRows()[state.row] end
  if not r then return end
  local now = lib.toggleFavorite(r.key)
  local msg = (now and "已收藏 " or "已取消收藏 ") .. ModernUI.display_name(r.name or r.key or "")
  if state.playing then show_play_message(msg); return end
  local rows2 = currentRows(); clamp_view(rows2); render()
  toast_render(msg)
end

local DEFAULT_USER_AGENT = "Mozilla/5.0"

-- Apply per-channel HTTP metadata parsed from #EXTVLCOPT / #EXTHTTP. Old TVLive
-- passed --user-agent (default Mozilla/5.0) and optional --referrer to mpv; Tern now
-- sets the equivalent mpv options before each loadfile.
local function apply_http_options(ch)
  local ua = ch and ch.ua or ""
  if ua == "" then ua = DEFAULT_USER_AGENT end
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
    state.listen_enter()
  else
    state.listen_leave()
    if not state.sleepDark then status.set_backlight_off(false) end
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
      show_play_message(failover_message(reason, prevLine, li, #row.lines))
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
  state.connecting = { name = ModernUI.display_name(row.name or row.key or ""), tick = 0, seq = cseq, started = uptime_ms(), visible = false, li = li, count = #row.lines, zap = zap_load, zapSeq = zap_load and state.zapSeq or nil }
  if not zap_load then state.zapPending = nil end
  mp.set_property_bool("pause", false)
  state.bench_play = uptime_ms()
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

local arm_sleep_timer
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
    li = li or goodline_index(logical) or state.fastest_line_index(logical) or 1
  end
  state.tried[li] = true
  state.lastKey = logical.key or row.key
  lib.pushRecent(logical.key or row.key)
  play_line(logical, li)
  if not was_playing then arm_sleep_timer() end
end

local function play_previous()
  local p = state.prevPlay
  if not p or not p.key then toast_render("没有上一台"); return end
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
  if not found then toast_render("上一台不在当前分组"); return end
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
    arm_play_help()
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
    if load_source(PLAYLIST, true) then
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
    log(string.format("[bench] stop-to-list: %d ms", uptime_ms() - state.bench_stop))
    state.bench_stop = nil
  end
end

local function stop_playback()
  if state.playing or state.connecting then
    state.stopping = true; state.watchSeq = state.watchSeq + 1
    state.listenSeq = state.listenSeq + 1
    state.listenPending = false; state.listenDark = false; state.listenPeek = false
    if not state.sleepDark then status.set_backlight_off(false) end
    state.bench_stop = uptime_ms()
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

-- AUDIT-3 UX-F: listen-only screen state machine.  A fresh listen-only start
-- shows a warning for 3 s before the backlight is blanked; while the screen is
-- off any key wakes it for 5 s (channel banner + hints) before blanking again.
--   state.listenPending  the initial 3 s warning/delay is running
--   state.listenDark     the screen is blanked for listen-only
--   state.listenPeek     the screen is temporarily awake (5 s)
--   state.sleepDark      after a sleep-timer stop the list stays dark until a key
state.listen_warn_text = "只听模式 · 屏幕将在 3 秒后关闭 · B 停止"
state.listen_wake = function()
  if not (state.playing and settings.listen_only) then return end
  state.listenSeq = state.listenSeq + 1
  local seq = state.listenSeq
  state.listenPending = false
  state.listenDark = false
  state.listenPeek = true
  status.set_backlight_off(false)
  state.help = true
  log("listen-only: screen woken for 5 s")
  if settings.channel_banner then show_channel_banner() else draw_play_overlay() end
  mp.add_timeout(5.0, function()
    if state.listenSeq ~= seq or not state.listenPeek then return end
    if not state.playing or state.stopping or not settings.listen_only then return end
    state.listenPeek = false
    state.listenDark = true
    status.set_backlight_off(true)
    log("listen-only: peek ended; screen off again")
    draw_play_overlay()
  end)
end
state.listen_enter = function()
  if state.listenDark or state.listenPeek or state.listenPending then return end
  state.listenPending = true
  state.listenSeq = state.listenSeq + 1
  local seq = state.listenSeq
  log("listen-only: warning shown; screen off in 3 s")
  draw_play_overlay()
  mp.add_timeout(3.0, function()
    if state.listenSeq ~= seq or not state.listenPending then return end
    state.listenPending = false
    if not state.playing or state.stopping or not settings.listen_only then return end
    state.listenDark = true
    status.set_backlight_off(true)
    log("listen-only: screen off after 3 s warning")
    draw_play_overlay()
  end)
end
state.listen_leave = function()
  state.listenSeq = state.listenSeq + 1
  state.listenPending = false; state.listenDark = false; state.listenPeek = false
end

-- AUDIT-3 UX-J: remaining sleep time for the info card and channel banner.
-- Derived from state.sleepDeadline every draw (no extra timer); hidden when
-- unset or not playing.
state.sleep_remaining_text = function()
  if not state.playing or not state.sleepDeadline then return nil end
  local remain = state.sleepDeadline - uptime_ms()
  if remain <= 0 then return nil end
  local mins = math.max(1, math.ceil(remain / 60000))
  return string.format("睡眠 %d 分钟", mins)
end

-- Sleep timer: starts when playback begins from the list (not on zapping or a
-- line switch); repeated starts replace the previous deadline.  The setting is
-- the viewing-session length, so the next session counts the full value again.
-- AUDIT-3 P4: one minute before the end the 即将停止 warning is shown; any key
-- then cancels the pending stop.  sleep_end=exit quits to EmulationStation;
-- otherwise playback stops and, in listen-only, the screen stays dark.
arm_sleep_timer = function()
  state.sleepSeq = state.sleepSeq + 1
  local seq = state.sleepSeq
  state.sleepDeadline = nil
  state.sleepWarn = false
  local mins = tonumber(settings.sleep_timer) or 0
  if mins <= 0 then return end
  state.sleepDeadline = uptime_ms() + mins * 60000
  log("sleep timer armed: " .. tostring(mins) .. " min")
  local warn_after = mins * 60 - 60
  if warn_after > 0 then
    mp.add_timeout(warn_after, function()
      if state.sleepSeq ~= seq then return end
      if not state.playing or state.stopping then return end
      state.sleepWarn = true
      log("sleep timer warning: 1 min left")
      if state.listenDark then state.listen_wake() end
      draw_play_overlay()
    end)
  end
  mp.add_timeout(mins * 60, function()
    if state.sleepSeq ~= seq then return end
    state.sleepSeq = state.sleepSeq + 1
    state.sleepDeadline = nil
    state.sleepWarn = false
    if not state.playing or state.stopping then return end
    if settings.sleep_end == "exit" then
      log("sleep timer fired: exiting Tern TV")
      state.listenSeq = state.listenSeq + 1
      state.listenPending = false; state.listenDark = false; state.listenPeek = false
      save_settings()
      status.set_backlight_off(false)
      mp.command("quit")
      return
    end
    log("sleep timer fired: stopping playback")
    set_toast("睡眠定时已到，已停止播放")
    if settings.listen_only then
      state.sleepDark = true
      if not status.backlight_off then status.set_backlight_off(true) end
    end
    stop_playback()
  end)
end

local function switch_line(dir)
  local r = state.playRow
  if not r then return end
  local count = #r.lines
  if count <= 1 then toast_render("这个频道只有 1 条线路"); return end
  dir = dir or 1
  local li = ((state.lineIdx - 1 + dir) % count) + 1
  state.tried = { [li] = true }
  play_line(r, li)
  show_play_message("线路 " .. tostring(li) .. "/" .. tostring(count))
end

local function zap(dir)
  local rows = state.playList or currentRows(); local n = #rows
  if n <= 1 then toast_render("仅 1 个频道"); return end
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
    toast_render(msg)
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
  if count <= 1 then toast_render("这个频道只有 1 条线路"); return end
  local idx = goodline_index(logical)
  if not idx and logical.key == state.lastKey and state.lineIdx and state.lineIdx <= count then idx = state.lineIdx end
  idx = idx or state.fastest_line_index(logical) or 1
  -- UX-C: the picker is drawn in line-check order, so `index` is a display
  -- position. Map the remembered/good/fastest original line onto it.
  local order = state.line_order(logical)
  local index = 1
  for d, oi in ipairs(order) do if oi == idx then index = d; break end end
  local show = (settings.theme == "modern") and 13 or 12
  local top = math.max(1, math.min(index - math.floor(show / 2), math.max(1, count - show + 1)))
  state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
  state.picker = { row = logical, sourceRow = r, index = index, top = top }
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
    state.start_line_check(p)
  elseif k == "c" or k == "ENTER" then
    -- UX-C: p.index is a display position in the sorted picker; convert it back
    -- to the original row.lines index (row.lines itself is never reordered).
    local order = state.line_order(p.row)
    local li = order[p.index] or p.index
    local row = p.sourceRow or p.row
    state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
    state.picker = nil
    arm_play_help()
    play_row(row, state.row, false, li)
  elseif k == "x" or k == "q" or k == "p" then
    state.lineCheckSeq = state.lineCheckSeq + 1; state.lineCheck = nil
    state.picker = nil; render()
  end
end

local function on_play_key(k)
  if k == "c" or k == "ENTER" then toggle_pause(); return true end
  if k == "UP" then state.bench_zap = uptime_ms(); zap(-1); return true end
  if k == "DOWN" then state.bench_zap = uptime_ms(); zap(1); return true end
  if k == "LEFT" then switch_line(-1); return true end
  if k == "RIGHT" then switch_line(1); return true end
  if k == "z" then cycle_play_overlay(); return true end
  if k == "x" then stop_playback(); return true end
  if k == "q" then play_previous(); return true end
  if k == "p" then switch_line(1); return true end
  if k == "l" or k == "r" then
    state.bench_zap = uptime_ms()
    zap(k == "l" and -1 or 1); return true end
  if k == "f" then toggle_fav(); return true end
  if k == "v" then change_volume(-5); return true end
  if k == "b" then change_volume(5); return true end
  return false
end

local function log_units(s)
  local u = 0
  for _, ch in ipairs(utf8chars(s)) do u = u + ((ch:byte() < 128) and 0.58 or 1.0) end
  return u
end

local function wrap_log_text(s, maxu)
  local out, cur, w = {}, {}, 0
  for _, ch in ipairs(utf8chars(s)) do
    local cw = (ch:byte() < 128) and 0.58 or 1.0
    if w + cw > maxu and #cur > 0 then
      out[#out + 1] = table.concat(cur); cur = {}; w = 0
    end
    if not (#cur == 0 and ch == " ") then cur[#cur + 1] = ch; w = w + cw end
  end
  if #cur > 0 then out[#out + 1] = table.concat(cur) end
  if #out == 0 then out[1] = "" end
  return out
end

local function classify_log(msg)
  local m = tostring(msg):lower()
  if m:match("^failover") or m:match("goodline removed") then return "warn" end
  if m:match("^end%-file") then
    if m:match("reason=error") or m:match("error=%S") then return "danger" else return "play" end
  end
  if m:match("^play message") then
    if m:match("无响应") then return "warn" else return "play" end
  end
  if m:match("watchdog") or m:match("timeout line") or m:match("failed") or m:match("failure") or m:match("error") or m:match("无响应") or m:match("失败") or m:match("所有线路") or m:match("超时") then return "danger" end
  if m:match("^%[bench%]") then return "bench" end
  if m:match("^gptokeyb exited") then return "warn" end
  if m:match("^play ") or m:match("^file%-loaded") or m:match("^pause ") or m:match("^auto%-start") or m:match("^resume") or m:match("^stop requested") or m:match("^stop requested") then return "play" end
  if m:match("^tab ") or m:match("^menu ") or m:match("^quit ") or m:match("^setting") or m:match("^hidden") or m:match("^start mode") or m:match("^source ") or m:match("^loaded") or m:match("^缓存") or m:match("^tern tv") or m:match("^selected") or m:match("^goodlines") or m:match("^=== ") or m:match("^%-%-%- mpv start") or m:match("^gptokeyb started") then return "ui" end
  return "normal"
end
local LOG_MONTHS = { Jan = 1, Feb = 2, Mar = 3, Apr = 4, May = 5, Jun = 6, Jul = 7, Aug = 8, Sep = 9, Oct = 10, Nov = 11, Dec = 12 }
local function launcher_stamp(line)
  local mon, day, hms = line:match("(%d+)月%s+(%d+)%s+(%d%d:%d%d:%d%d)")
  if mon then return string.format("%02d-%02d %s", tonumber(mon), tonumber(day), hms) end
  local mname, day2, hms2 = line:match("(%a+)%s+(%d+)%s+(%d%d:%d%d:%d%d)")
  if mname and LOG_MONTHS[mname] then return string.format("%02d-%02d %s", LOG_MONTHS[mname], tonumber(day2), hms2) end
  return nil
end

function build_log_view(source)
  source = source or "tern.log"
  local records = {}
  local f = io.open(HOME .. "/" .. source, "r")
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
            section_time = launcher_stamp(trimmed) or lts or section_time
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
    local kind = classify_log(rec.msg)
    local chunks = wrap_log_text(rec.msg, maxu)
    for j, chunk in ipairs(chunks) do
      lines[#lines + 1] = { time = (j == 1) and rec.time or "", msg = chunk, kind = kind }
    end
  end
  return { lines = lines, top = 1, count = #lines, source = source }
end

local function log_key(k)
  local lv = state.logView
  if not lv then return end
  local maxTop = math.max(1, #lv.lines - LOG_ROWS + 1)
  if k == "x" or k == "q" or k == "z" then
    state.logView = nil; render(); return
  elseif k == "UP" then lv.top = math.max(1, (lv.top or 1) - 1)
  elseif k == "DOWN" then lv.top = math.min(maxTop, (lv.top or 1) + 1)
  elseif k == "LEFT" or k == "l" then lv.top = math.max(1, (lv.top or 1) - LOG_ROWS)
  elseif k == "RIGHT" or k == "r" then lv.top = math.min(maxTop, (lv.top or 1) + LOG_ROWS)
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
  if cur then cur.top = math.max(1, math.min(cur.top or 1, math.max(1, #cur.lines - LOG_ROWS + 1))) end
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
    else
      SettingsKit.change(row.id, 1)
      render()
    end
    return
  end
  if k == "x" or k == "q" then state.settings = nil; state.settingsMsg = nil; render() end
end

local function refresh_current_source()
  local oldtab = state.tab
  if not load_source(PLAYLIST, true) then return false end
  for _, t in ipairs(tabs) do if t.id == oldtab then state.tab = oldtab; break end end
  state.row = 1; state.top = 1
  return true
end

-- UX-A: open search with the last query prefilled; when one exists, show its
-- results immediately (B returns to the keyboard to edit it).  A fresh query
-- still opens on the keyboard exactly as before.
state.open_search = function()
  local q = state.searchLast or ""
  local s = { text = q, row = 1, col = 1, shift = false, index = 1, top = 1, results = nil }
  if q ~= "" then s.results = state.find_channels(q) end
  state.search = s
  log("search open" .. (q ~= "" and (" (last query " .. q .. ")") or ""))
  render()
end

state.remember_search = function(q)
  q = tostring(q or ""):gsub("[%r%n]", "")
  if q == "" then return end
  state.searchLast = q
  write_atomic(state.searchLastPath, q .. "\n")
end

state.forget_search = function()
  if (state.searchLast or "") == "" then return end
  state.searchLast = ""
  write_atomic(state.searchLastPath, "")
end

local function menu_key(k)
  local m = state.menu
  if k == "UP" then m.index = ((m.index - 2) % #MENU_ITEMS) + 1; render(); return end
  if k == "DOWN" then m.index = (m.index % #MENU_ITEMS) + 1; render(); return end
  if k == "c" or k == "ENTER" then
    local item = MENU_ITEMS[m.index]
    if item == "搜索频道" then
      state.menu = nil
      state.open_search()
    elseif item == "节目源" then
      state.sourcePicker = { index = 1, top = 1, list = list_sources() }; render()
    elseif item == "重新读取当前源" then
      state.menu = nil
      if refresh_current_source() then toast_render("已重新读取当前源（" .. #channels .. " 个频道）") else toast_render("重新读取失败：无法读取节目源") end
    elseif item == "设置" then
      new_settings_state("play"); render()
    elseif item == "关于" then
      state.about = true; render()
    elseif item == "退出" then
      state.confirm = { title = "退出 Tern TV？", text = "", cancel_label = "继续看", ok_label = "退出", index = 1, on_ok = function() log("quit from menu"); save_settings(); status.set_backlight_off(false); mp.command("quit") end }
      render()
    end
    return
  end
  if k == "x" or k == "q" then state.menu = nil; render() end
end

state.search_key = function(k)
  local s = state.search
  if not s then return end
  if s.results then
    local n = #s.results
    local show = (settings.theme == "modern") and 13 or 12
    local function keep_visible()
      local top = math.max(1, math.min(s.top or 1, math.max(1, n - show + 1)))
      if s.index < top then top = s.index end
      if s.index > top + show - 1 then top = s.index - show + 1 end
      s.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
    end
    if k == "UP" then s.index = math.max(1, s.index - 1); keep_visible(); render()
    elseif k == "DOWN" then s.index = math.min(math.max(1, n), s.index + 1); keep_visible(); render()
    elseif k == "l" then s.index = math.max(1, s.index - show); keep_visible(); render()
    elseif k == "r" then s.index = math.min(math.max(1, n), s.index + show); keep_visible(); render()
    elseif k == "c" or k == "ENTER" then
      local row = s.results[s.index]
      if row then
        state.remember_search(s.text)
        state.search = nil
        state.playList = s.results; state.playListIndex = s.index
        for _, t in ipairs(tabs) do if t.id == (row.group or "") then state.tab = t.id; break end end
        arm_play_help()
        play_row(row, s.index, true)
      end
    elseif k == "x" or k == "q" or k == "z" then
      s.results = nil; s.index = 1; s.top = 1; render()
    end
    return
  end
  if k == "UP" then s.row = ((s.row - 2) % #SOURCE_KB_ROWS) + 1; render()
  elseif k == "DOWN" then s.row = (s.row % #SOURCE_KB_ROWS) + 1; render()
  elseif k == "LEFT" then s.col = ((s.col - 2) % 10) + 1; render()
  elseif k == "RIGHT" then s.col = (s.col % 10) + 1; render()
  elseif k == "f" then s.shift = not s.shift; render()
  elseif k == "p" then
    local cs = utf8chars(s.text or ""); table.remove(cs); s.text = table.concat(cs); render()
  elseif k == "z" then s.text = ""; render()
  elseif k == "x" then
    -- UX-A: closing the keyboard remembers what was typed (or forgets an
    -- explicitly cleared query) so reopening search can prefill it.
    if (s.text or "") ~= "" then state.remember_search(s.text) else state.forget_search() end
    state.search = nil; render()
  elseif k == "q" then
    s.results = state.find_channels(s.text)
    s.index = 1; s.top = 1
    state.remember_search(s.text)
    log("search: " .. tostring(s.text) .. " -> " .. tostring(#s.results) .. " channels")
    render()
  elseif k == "c" or k == "ENTER" then
    local ch = SOURCE_KB_ROWS[s.row][s.col]
    if s.shift then ch = ch:upper() end
    if #(s.text or "") < 40 then s.text = (s.text or "") .. ch end
    render()
  end
end

local GROUP_SHOW = 12
local function group_key(k)
  local grp = state.groups
  local n = #grp.list
  if n == 0 then state.groups = nil; render(); return end
  if k == "UP" then grp.index = ((grp.index - 2) % n) + 1
  elseif k == "DOWN" then grp.index = (grp.index % n) + 1
  elseif k == "c" or k == "ENTER" then
    local g = grp.list[grp.index]
    local hs = hidden_set()
    if hs[g] then hs[g] = nil else hs[g] = true end
    local names = {}
    for _, g2 in ipairs(group_names()) do if hs[g2] then names[#names + 1] = g2 end end
    settings.hide_groups = encode_hidden(names)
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
  if grp.index > top + GROUP_SHOW - 1 then top = grp.index - GROUP_SHOW + 1 end
  top = math.max(1, math.min(top, math.max(1, n - GROUP_SHOW + 1)))
  grp.top = top
  render()
end

local function source_file_exists(p)
  local f = io.open(p, "r")
  if f then f:close(); return true end
  return false
end

local function run_subprocess_async(args, callback)
  local req = { name = "subprocess", args = args, playback_only = false,
    capture_stdout = true, capture_stderr = true, capture_size = 1048576 }
  local ok, err = pcall(mp.command_native_async, req, function(success, result, error)
    if type(result) ~= "table" then result = {} end
    local status = tonumber(result.status)
    if not status then status = success and 0 or -1 end
    callback(status == 0, result, error, success, status)
  end)
  if not ok then
    log("async subprocess launch failed: " .. tostring(err))
    callback(false, { status = -1 }, tostring(err), false, -1)
  end
end

-- Line check (测线): from the line picker press Y to probe every line of the
-- current channel with curl (small range, 8 s max) and show the startup
-- latency.  Results are persisted by URL and the fastest healthy line becomes
-- the initial choice when no goodline is remembered.
state.start_line_check = function(p)
  if not p or not p.row then return end
  local row = p.row
  local lc = state.lineCheck
  if lc and lc.busy and lc.row == row then return end
  state.lineCheckSeq = state.lineCheckSeq + 1
  local seq = state.lineCheckSeq
  lc = { seq = seq, row = row, busy = true, done = 0, total = #(row.lines or {}) }
  state.lineCheck = lc
  log("line check: start " .. tostring(lc.total) .. " lines")
  if lc.total == 0 then lc.busy = false; return end
  local function record(i, url, ms)
    state.lineTimes[url] = { ms = ms, at = os.time() }
    state.save_line_times()
    lc.done = i
    local label = (ms >= 0 and (tostring(ms) .. " ms"))
      or (ms == state.LINE_TIMEOUT and "timeout")
      or (ms == state.LINE_UNSUPPORTED and "unsupported") or "failed"
    log("line check: line " .. tostring(i) .. "/" .. tostring(lc.total) .. " " .. label)
    if state.picker and state.picker.row == row then render() end
  end
  local function next_probe(i)
    if state.lineCheckSeq ~= seq or state.lineCheck ~= lc then return end
    if i > lc.total then
      lc.busy = false
      log("line check: done")
      if state.picker and state.picker.row == row then render() end
      return
    end
    local ci = row.lines[i]; local ch = channels[ci]; local url = ch and ch.url or ""
    if url == "" then lc.done = i; next_probe(i + 1); return end
    if not state.line_probeable(url) then
      -- P5: curl cannot time rtmp/rtsp/udp/... lines; skip instead of failing.
      record(i, url, state.LINE_UNSUPPORTED)
      next_probe(i + 1)
      return
    end
    -- P5: probe with the same HTTP identity as playback (apply_http_options):
    -- channel UA, else Mozilla/5.0; channel Referer only when one is set.
    local ua = ch.ua or ""
    if ua == "" then ua = DEFAULT_USER_AGENT end
    local ref = ch.ref or ""
    local args = { "curl", "-fsSL", "--connect-timeout", "4", "--max-time", "8", "--range", "0-65535", "-o", "/dev/null", "-w", "%{time_starttransfer}", "-A", ua }
    if ref ~= "" then args[#args + 1] = "-e"; args[#args + 1] = ref end
    args[#args + 1] = url
    run_subprocess_async(args, function(ok, result, err, success, status)
      if state.lineCheckSeq ~= seq or state.lineCheck ~= lc then return end
      local out = tostring(result.stdout or "")
      local t = tonumber(out:match("([%d%.]+)"))
      local ms
      if ok and t then
        ms = math.floor(t * 1000 + 0.5)
      else
        -- UX-C: curl exit 28 is a timeout; refused/not-found/HTTP errors etc.
        -- are plain failures. error_string may carry a timeout wording.
        local st = tonumber(status) or tonumber(result.status) or -1
        local errs = tostring(result.error_string or err or ""):lower()
        if st == 28 or errs:find("timeout", 1, true) or errs:find("timed out", 1, true) then
          ms = state.LINE_TIMEOUT
        else
          ms = state.LINE_FAILED
        end
      end
      record(i, url, ms)
      next_probe(i + 1)
    end)
  end
  render()
  next_probe(1)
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

local function source_add_unique_dest(name)
  local base, ext = name:match("^(.*)(%.[%w]+)$")
  if not base then base = name; ext = "" end
  local dest = TV_DIR .. "/" .. name
  local n = 1
  while source_file_exists(dest) do
    n = n + 1; dest = TV_DIR .. "/" .. base .. "_" .. tostring(n) .. ext
  end
  return dest
end

local function source_add_finish(dest)
  state.sourceAdd = nil
  state.sourceDraft = nil
  if state.firstRun and #channels == 0 then
    if load_source(dest) then
      state.sourcePicker = nil; state.firstRun = nil
      log("source added: " .. tostring(dest))
      render(); return
    end
  end
  local sp = state.sourcePicker or { index = 1 }
  sp.list = list_sources(); sp.index = 1; sp.top = 1; sp.busy = false
  for i, p in ipairs(sp.list) do if p == dest then sp.index = i; break end end
  if sp.index > 13 then sp.top = sp.index - 12 end
  state.sourcePicker = sp
  log("source added: " .. tostring(dest))
  render()
end

function source_add_submit()
  local ad = state.sourceAdd
  if not ad or ad.busy then return end
  local txt = tostring(ad.text or "")
  if txt == "" then ad.error = "请先输入路径或链接"; render(); return end
  if txt:match("^https?://") then
    local pathPart = txt:gsub("[?#].*$", ""):match("/([^/]+)$") or ""
    local name = nil
    local lower = pathPart:lower()
    if pathPart:match("^[%w%._%-]+$") and (lower:match("%.m3u8?$") or lower:match("%.txt$")) then name = pathPart end
    if not name then name = "net_" .. tostring(os.time()) .. ".m3u" end
    local dest = source_add_unique_dest(name)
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
      source_add_finish(dest)
    end
    try_wget = function()
      if not is_current() then os.remove(part); return end
      ad.msg = "正在下载节目源（备用方式）…"; render()
      run_subprocess_async({ "wget", "-q", "-T", "20", "-O", part, txt }, function(ok)
        if not is_current() then os.remove(part); return end
        if not ok then fail("没有下载成功。请检查网络和地址，再按 START 重试。"); return end
        finish_download()
      end)
    end
    run_subprocess_async({ "curl", "-fsSL", "--connect-timeout", "8", "--max-time", "30", "-o", part, txt }, function(ok)
      if not is_current() then os.remove(part); return end
      if ok and source_file_exists(part) then finish_download() else try_wget() end
    end)
    return
  end
  if txt:sub(1, 1) ~= "/" then ad.error = "请输入绝对路径或 http(s) 链接"; render(); return end
  if not source_file_exists(txt) then ad.error = "文件不存在或不可读"; render(); return end
  local fname = txt:match("([^/]+)$") or ""
  if fname == "" then ad.error = "路径缺少文件名"; render(); return end
  local lower = fname:lower()
  if not (lower:match("%.m3u8?$") or lower:match("%.txt$")) then ad.error = "仅支持 .m3u / .m3u8 / .txt 文件"; render(); return end
  local valid, detail = validate_source_file(txt)
  if not valid then ad.error = detail or "节目源无效"; render(); return end
  if txt:match("^" .. TV_DIR:gsub("([^%w])", "%%%1") .. "/") then source_add_finish(txt); return end
  local dest = source_add_unique_dest(fname)
  ad.seq = (ad.seq or 0) + 1
  local seq = ad.seq
  ad.busy = true; ad.error = ""; ad.msg = "正在复制节目源…"
  render()
  run_subprocess_async({ "cp", txt, dest }, function(ok)
    if state.sourceAdd ~= ad or ad.seq ~= seq then
      if ok then os.remove(dest) end
      return
    end
    ad.busy = false; ad.msg = nil
    if not ok or not source_file_exists(dest) then ad.error = "复制节目源失败"; render(); return end
    source_add_finish(dest)
  end)
end

local SOURCE_SHORTCUTS = { "https://", "www.", ".m3u", ".m3u8", "/storage/roms/TV/" }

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
  if k == "UP" then ad.row = ((ad.row - 2) % #SOURCE_KB_ROWS) + 1; render(); return end
  if k == "DOWN" then ad.row = (ad.row % #SOURCE_KB_ROWS) + 1; render(); return end
  if k == "LEFT" then ad.col = ((ad.col - 2) % 10) + 1; render(); return end
  if k == "RIGHT" then ad.col = (ad.col % 10) + 1; render(); return end
  if k == "l" or k == "r" then
    local n = #SOURCE_SHORTCUTS
    ad.shortcut = ((ad.shortcut or 1) - 1 + (k == "r" and 1 or -1)) % n + 1
    state.sourceShortcut = ad.shortcut
    local sc = SOURCE_SHORTCUTS[ad.shortcut]
    if #(ad.text or "") < 220 then ad.text = (ad.text or "") .. sc end
    ad.error = ""; render(); return
  end
  if k == "f" then ad.shift = not ad.shift; render(); return end
  if k == "p" then
    local cs = utf8chars(ad.text or ""); table.remove(cs); ad.text = table.concat(cs); ad.error = ""; render(); return
  end
  if k == "z" then ad.text = ""; ad.error = ""; render(); return end
  if k == "q" then source_add_submit(); return end
  if k == "c" or k == "ENTER" then
    local ch = SOURCE_KB_ROWS[ad.row][ad.col]
    if ad.shift then ch = ch:upper() end
    if #(ad.text or "") < 220 then ad.text = (ad.text or "") .. ch end
    ad.error = ""; render()
  end
end

local UPDATE_PROGRESS = HOME .. "/.update_progress"
local UPDATE_CANCEL = HOME .. "/.update_cancel"

local function cancel_source_update()
  local sp = state.sourcePicker
  if not sp or not sp.busy or sp.cancelRequested then return end
  sp.cancelRequested = true
  local f = io.open(UPDATE_CANCEL, "w"); if f then f:write("cancel\n"); f:close() end
  sp.msg = "正在取消更新…"; render()
end

function update_all_sources()
  local sp = state.sourcePicker
  if not sp then return end
  if sp.busy then return end
  if state.updateBusy then
    -- P9: the automatic update owns the shared busy state; do not start a
    -- second updater.  Tell the user why Y did nothing.
    sp.msg = "正在自动更新…"
    log("source update: skipped (auto update in progress)")
    render()
    return
  end
  sp.busy = true; state.updateBusy = true; sp.cancelRequested = false
  sp.msg = "正在准备更新…"
  state.updateSeq = (state.updateSeq or 0) + 1
  local seq = state.updateSeq
  render()
  log("source update: start")
  os.remove(UPDATE_PROGRESS); os.remove(UPDATE_CANCEL)
  local function poll_progress()
    if state.updateSeq ~= seq or not sp.busy then return end
    local f = io.open(UPDATE_PROGRESS, "r")
    if f then
      local raw = f:read("*a") or ""; f:close()
      -- The updater appends one line per event; the newest line is current.
      local line = ""
      for l in raw:gmatch("[^\r\n]+") do line = l end
      local i, total, rest = line:match("PROGRESS%s+(%d+)%s+(%d+)%s*(.-)%s*$")
      if i then
        if rest == "starting" then
          sp.msg = "正在准备更新…"
        else
          local name, status = (rest or ""):match("^(.-)%s+(%a+)%s*$")
          if name and (status == "ok" or status == "fail") then
            sp.msg = string.format("正在更新 %s/%s：%s", i, total, name)
          else
            name = rest or ""
            sp.msg = string.format("正在更新 %s/%s：%s", i, total, name)
          end
        end
        render()
      end
    end
    mp.add_timeout(0.25, poll_progress)
  end
  mp.add_timeout(0.25, poll_progress)
  run_subprocess_async({ "sh", HOME .. "/update_sources.sh", UPDATE_PROGRESS, UPDATE_CANCEL }, function(ok, result, err)
    if state.updateSeq ~= seq then return end
    sp.busy = false; state.updateBusy = false
    local out = tostring(result.stdout or "") .. "\n" .. tostring(result.stderr or "")
    for line in out:gmatch("[^\n]+") do
      if line:match("^OK ") or line:match("^FAIL ") then log("source update: " .. line) end
    end
    local okn, failn = out:match("SUMMARY ok=(%d+) fail=(%d+)")
    local cancelled = sp.cancelRequested or out:find("CANCELLED", 1, true) ~= nil
    if not failn then
      local cok, cfail = out:match("CANCELLED ok=(%d+) fail=(%d+)")
      if cok then okn, failn = cok, cfail; cancelled = true end
    end
    okn = tonumber(okn) or 0; failn = tonumber(failn)
    os.remove(UPDATE_PROGRESS); os.remove(UPDATE_CANCEL)
    if not failn then
      log("source update: failed (no summary from updater)" .. (err and (" error=" .. tostring(err)) or ""))
      sp.cancelRequested = false
      sp.msg = "更新失败：无法获取新列表。原节目源仍可使用"
      render(); return
    end
    log(string.format("source update: ok=%d fail=%d cancelled=%s", okn, failn, tostring(cancelled)))
    local current = basename(PLAYLIST)
    local refreshed = false
    for line in out:gmatch("[^\n]+") do
      local okname = line:match("^OK ([^%s]+)")
      if okname and (okname:gsub("%.[%w]+$", "") == current) then refreshed = true end
    end
    sp.list = list_sources()
    if sp.index > #sp.list then sp.index = math.max(1, #sp.list) end
    if sp.index < 1 then sp.index = 1 end
    local stp = sp.top or 1
    if sp.index < stp then stp = sp.index end
    if sp.index > stp + 12 then stp = sp.index - 12 end
    sp.top = math.max(1, math.min(stp, math.max(1, #sp.list - 12)))
    local keepi = sp.index
    local first_run = sp.firstRun and #channels == 0
    if refreshed then
      load_source(PLAYLIST, true)
      state.sourcePicker = sp
      sp.index = math.min(keepi, math.max(1, #sp.list))
    elseif first_run and okn > 0 then
      -- First run: after the recommended download, open guovin_api specifically.
      local pick, pick_i = nil, nil
      for i, path in ipairs(sp.list) do
        if basename(path) == "guovin_api" and source_file_exists(path) then pick, pick_i = path, i; break end
      end
      if not pick then
        for i, path in ipairs(sp.list) do
          if path ~= PLAYLIST and source_file_exists(path) then pick, pick_i = path, i; break end
        end
      end
      if pick and load_source(pick) then
        sp.index = pick_i; state.sourcePicker = nil; state.firstRun = nil
        if state.toast == nil then state.toast = nil end
      else state.sourcePicker = sp end
    end
    sp.cancelRequested = false
    if cancelled then
      if first_run then state.sourcePicker = nil; state.toast = "已取消更新"
      elseif okn > 0 then sp.msg = string.format("已取消更新（已更新 %d 个，%d 个失败）", okn, failn)
      else sp.msg = "已取消更新（原节目源已保留）" end
    elseif failn == 0 then
      if not first_run then sp.msg = string.format("已更新 %d 个节目源", okn) end
    elseif okn > 0 then
      sp.msg = string.format("已更新 %d 个节目源，%d 个未更新（保留原内容）", okn, failn)
    else
      sp.msg = "更新失败：无法获取新列表。原节目源仍可使用"
    end
    if state.sourcePicker ~= sp and state.settings == nil and state.sourceAdd == nil then state.sourcePicker = nil end
    render()
  end)
end

-- Quick win: opt-in background source refresh once per launch (max every 6 h).
-- It is headless (no source picker), uses its own progress/cancel files so it
-- never collides with the manual Y 全部更新 flow, and only reloads the current
-- source when that same source was one of the OK files.  During playback the
-- reload is deferred until the player stops.
auto_update.stamp = HOME .. "/.auto_update_last"
auto_update.progress = HOME .. "/.auto_update_progress"
auto_update.cancel = HOME .. "/.auto_update_cancel"
auto_update.interval = 6 * 60 * 60
auto_update.due = function()
  local f = io.open(auto_update.stamp, "r")
  if not f then return true end
  local s = f:read("*a") or ""; f:close()
  local t = tonumber(s:match("%d+"))
  if t then local age = os.time() - t; if age >= 0 and age < auto_update.interval then return false end end
  return true
end
auto_update.run = function()
  if state.updateBusy then
    -- P9: manual Y 全部更新 and automatic updates share one busy state.
    if state.sourcePicker and state.sourcePicker.busy then log("auto update: skipped (manual source update in progress)") end
    return
  end
  if not settings.auto_update then return end
  if #channels == 0 then return end
  if not auto_update.due() then log("auto update: skipped (last run within 6h)"); return end
  state.updateBusy = true
  state.autoUpdateSeq = state.autoUpdateSeq + 1
  local seq = state.autoUpdateSeq
  os.remove(auto_update.progress); os.remove(auto_update.cancel)
  log("auto update: start")
  run_subprocess_async({ "sh", HOME .. "/update_sources.sh", auto_update.progress, auto_update.cancel }, function(ok, result, err)
    if state.autoUpdateSeq ~= seq then return end
    state.updateBusy = false
    if state.sourcePicker and state.sourcePicker.msg == "正在自动更新…" then
      state.sourcePicker.msg = nil
      render()  -- do not leave the waiting message on screen after the auto update ends
    end
    local out = tostring(result.stdout or "") .. "\n" .. tostring(result.stderr or "")
    local okn, failn = out:match("SUMMARY ok=(%d+) fail=(%d+)")
    if not failn then
      local cok, cfail = out:match("CANCELLED ok=(%d+) fail=(%d+)")
      if cok then okn, failn = cok, cfail end
    end
    os.remove(auto_update.progress); os.remove(auto_update.cancel)
    if not failn then log("auto update: failed (no summary)" .. (err and (" error=" .. tostring(err)) or "")); return end
    okn = tonumber(okn) or 0; failn = tonumber(failn) or 0
    log(string.format("auto update: ok=%d fail=%d", okn, failn))
    if okn > 0 then write_atomic(auto_update.stamp, tostring(os.time()) .. "\n") end
    local current = basename(PLAYLIST)
    local refreshed = false
    for line in out:gmatch("[^\n]+") do
      local okname = line:match("^OK ([^%s]+)")
      if okname and (okname:gsub("%.[%w]+$", "") == current) then refreshed = true end
    end
    if not refreshed then return end
    if state.playing or state.stopping then
      state.autoReloadPending = true
      log("auto update: current source updated; reload deferred until playback stops")
      return
    end
    local focus = state.capture_list_focus()
    if load_source(PLAYLIST, true) then
      local preserved = state.restore_list_focus(focus)
      state.autoReloadPending = false
      log("auto update: current source reloaded (" .. tostring(#channels) .. " channels)")
      log("auto update: focus " .. (preserved and "preserved" or "row not found; clamped") .. " tab=" .. tostring(state.tab) .. " row=" .. tostring(state.row))
      local quiet = not (state.settings or state.menu or state.sourcePicker or state.about or state.logView or state.groups or state.sourceAdd or state.search or state.tabPicker or state.confirm or state.fail)
      if quiet then set_toast("节目源已自动更新") end
      render()
    else
      log("auto update: current source reload failed"); render()
    end
  end)
end

local open_add_source

local function source_key(k)
  local sp = state.sourcePicker
  local n = #sp.list
  if sp.busy then
    if k == "x" or k == "q" then cancel_source_update() end
    return
  end
  if k == "f" then update_all_sources(); return end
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
      arm_play_help()
      play_line(row, li)
    elseif idx == 2 then
      -- Next channel in the frozen playback order, not the mutated 最近 order.
      local rows = state.playList or currentRows()
      local cur = state.playListIndex or state.row
      if #rows > 1 then
        local ni = (cur % #rows) + 1
        arm_play_help()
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

local function start_recommended_download()
  local sp = { index = 1, top = 1, list = list_sources(), firstRun = true }
  state.sourcePicker = sp
  state.firstRun = state.firstRun or { index = 1 }
  state.menu = nil
  render()
  update_all_sources()
end

open_add_source = function()
  local draft = state.sourceDraft
  if draft == nil or draft == "" then draft = os.getenv("TERN_SOURCE_ADD_PREFILL") or "https://" end
  state.sourceAdd = { text = draft, row = 1, col = 1, shift = false, error = "", shortcut = state.sourceShortcut or 1 }
  render()
end

local function key_handler(k)
  -- AUDIT-3 P4: after a sleep-timer stop in listen-only the list stays dark
  -- until the user deliberately wakes the screen with any key.
  if state.sleepDark and not state.playing then
    state.sleepDark = false
    status.set_backlight_off(false)
    log("sleep timer: screen woken by key")
    render()
    return
  end
  -- AUDIT-3 P4: any key while the one-minute warning is active cancels the
  -- pending stop and continues playback.
  if state.sleepWarn and state.playing and not state.stopping then
    state.sleepSeq = state.sleepSeq + 1
    state.sleepDeadline = nil
    state.sleepWarn = false
    log("sleep timer cancelled by key: " .. tostring(k))
    if state.listenDark then state.listen_wake() end
    show_play_message("已取消睡眠定时，继续播放")
    return
  end
  -- AUDIT-3 UX-F: in listen-only with the screen off, any key wakes it for 5 s.
  if state.playing and settings.listen_only and state.listenDark then
    state.listen_wake()
  end
  -- Analog sticks use separate raw keys (i/k/j/m) so drift cannot zap channels
  -- while playing; outside playback they behave like the D-pad (UI-UX.md §4).
  local analog = ({ i = "UP", k = "DOWN", j = "LEFT", m = "RIGHT" })[k]
  if analog then
    if state.playing then return end
    k = analog
  end
  if state.splash then state.splash = false; render(); maybe_auto_start(); return end
  if state.auto_start then state.auto_start = false end
  if state.confirm then confirm_key(k); return end
  if state.fail then fail_key(k); return end
  if state.groups then group_key(k); return end
  if state.logView then log_key(k); return end
  if state.sourceAdd then source_add_key(k); return end
  if state.search then state.search_key(k); return end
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
  if #channels == 0 then
    local fr = state.firstRun or { index = 1 }
    state.firstRun = fr
    if k == "LEFT" or k == "UP" then fr.index = ((fr.index - 2) % 3) + 1; render()
    elseif k == "RIGHT" or k == "DOWN" then fr.index = (fr.index % 3) + 1; render()
    elseif k == "c" or k == "ENTER" then
      if fr.index == 1 then start_recommended_download()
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
      arm_play_help(); play_selected()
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

local ALL_KEYS = { "UP", "DOWN", "LEFT", "RIGHT", "ENTER", "c", "x", "f", "p", "q", "l", "r", "v", "b", "z", "i", "j", "k", "m" }
for _, k in ipairs(ALL_KEYS) do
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
    show_play_message("播放中断，正在重连…")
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
  mp.add_timeout(STABLE_RESET_SECONDS, function()
    if state.playing and not state.stopping and state.loaded and state.watchSeq == stableSeq then
      state.tried = { [state.lineIdx] = true }
      state.retrySameLine = false
      log("stable playback " .. tostring(STABLE_RESET_SECONDS) .. "s; line-try memory reset to line " .. tostring(state.lineIdx))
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
    log(string.format("[bench] play-to-loaded: %d ms", uptime_ms() - state.bench_play))
    state.bench_play = nil
  end
  if state.bench_zap then
    log(string.format("[bench] zap-to-loaded: %d ms", uptime_ms() - state.bench_zap))
    state.bench_zap = nil
  end
  if state.stats then sample_play_stats() end
  show_channel_banner()
  if state.help_pending then
    state.help_pending = false
    show_play_help()
  end
end)

mp.observe_property("paused-for-cache", "bool", function(_, val)
  if not state.playing or state.stopping or not state.loaded then return end
  local seq = state.watchSeq
  if val then
    if state.buffering then return end
    state.buffering = true
    state.bufferingVisible = false
    state.bufferStarted = uptime_ms()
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
      mp.add_timeout(BUFFER_SWITCH_SECONDS, function()
        if state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq then
          log("buffer timeout after " .. tostring(BUFFER_SWITCH_SECONDS) .. "s; trying next line")
          state.buffering = false; state.bufferSeq = state.bufferSeq + 1
          state.bufferGiveUpAt = nil; state.bufferAnchor = nil
          try_next_line("stall")
        end
      end)
    else
      -- N4: there is no other line to try.  Do not show a 12 s promise and then
      -- fail; wait up to BUFFER_LONG_SECONDS and extend whenever the demuxer
      -- cache is actually growing (data is still arriving, just slowly).
      state.bufferAnchor = pnum("demuxer-cache-duration") or 0
      state.bufferGiveUpAt = uptime_ms() + BUFFER_LONG_SECONDS * 1000
      local function poll_long_wait()
        if not (state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq) then return end
        local buf = pnum("demuxer-cache-duration") or 0
        if buf > (state.bufferAnchor or 0) + 0.2 then
          state.bufferAnchor = buf
          state.bufferGiveUpAt = uptime_ms() + BUFFER_LONG_SECONDS * 1000
          log("buffer wait extended; cache growing to " .. string.format("%.1f", buf) .. "s")
          if state.bufferingVisible then draw_play_overlay() end
        end
        if uptime_ms() >= (state.bufferGiveUpAt or 0) then
          log("buffer wait limit after " .. tostring(BUFFER_LONG_SECONDS) .. "s; trying next line")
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

mp.set_property_number("volume", settings.volume)
apply_playback_options()
mp.register_event("shutdown", function() status.set_backlight_off(false) end)
if settings.source and settings.source ~= "" and settings.source ~= PLAYLIST then
  local sfh = io.open(settings.source, "r")
  if sfh then sfh:close(); load_source(settings.source); log("restored saved source " .. settings.source)
  else settings.source = ""; save_settings(); log("saved source missing; using " .. PLAYLIST) end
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
log("Tern TV " .. APP_VERSION .. " (" .. APP_BUILD .. ") start — source=" .. PLAYLIST .. " channels=" .. #channels .. " rows=" .. #allRows .. " tabs=" .. #tabs .. " timeout=" .. tostring(settings.timeout) .. " theme=" .. tostring(settings.theme))
-- Splash duration is a user setting (1/2/3/5 s; default 1 s).  TERN_SPLASH_MS
-- still overrides it for tests and device automation (0 = no visible wait).
local env_splash_ms = os.getenv("TERN_SPLASH_MS")
local splash_ms = tonumber(env_splash_ms) or ((tonumber(settings.splash_seconds) or 1) * 1000)
if settings.splash and settings.theme ~= "modern" and settings.theme ~= "mono" then
  state.splash = true
  state.splashStarted = uptime_ms()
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
state.auto_start = (settings.start_mode == "auto")
if status.jit_off then
  -- Selective: keep JIT for Canvas/bitmap loops, disable it for the tv.lua
  -- render entry points.  Scoped in a function to stay under the main-chunk
  -- 200-local limit (uiux11 hit it once already).
  (function()
    local offs = { draw_bitmap_volume, draw_bitmap_list, draw_bitmap_modal, draw_bitmap_splash,
      draw_play_stats, draw_modern_overlay, draw_play_overlay, draw_modern_volume_osd, draw_volume_osd, render }
    for _, f in ipairs(offs) do if type(f) == "function" then pcall(jit.off, f, true) end end
    log("LuaJIT " .. tostring(status.jit_version) .. " arm64: JIT disabled for UI render functions (ARM64 miscompile workaround)")
  end)()
end
local boot_render_t0 = uptime_ms()
render()
log(string.format("[bench] startup: %d ms since script load; render %d ms", uptime_ms() - BOOT_UPTIME_MS, uptime_ms() - boot_render_t0))
if settings.start_mode == "auto" then mp.add_timeout(0.35, maybe_auto_start) end
if settings.auto_update then mp.add_timeout(1.5, auto_update.run) end
