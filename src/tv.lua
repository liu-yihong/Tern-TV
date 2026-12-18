-- Tern TV — Phase 1 foundation (mpv-hosted Lua UI, stock mpv 0.34, software decode).
-- State machine: idle list (ASS overlay) → loadfile → playback (overlay removed) → stop → list again.
-- Not yet: settings screen, line picker, dialogs, retro themes, source switching, hwdec.
local HOME = os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv"
local PLAYLIST = os.getenv("TERN_PLAYLIST") or "/storage/roms/TV/guovin2.m3u"
local TV_DIR = os.getenv("TERN_TV_DIR") or "/storage/roms/TV"
local W, H = 1024, 768
local SHOW = 15
local BUFFER_SWITCH_SECONDS = tonumber(os.getenv("TERN_BUFFER_TIMEOUT")) or 12
package.path = HOME .. "/src/?.lua;" .. package.path

-- State files are written through a temp file + rename so a power loss cannot
-- leave a truncated settings/favorites/resume file behind (audit F10).
local function write_atomic(path, content)
  local tmp = path .. ".tmp"
  local f = io.open(tmp, "wb")
  if not f then return false end
  local ok = f:write(content)
  f:close()
  if not ok then os.remove(tmp); return false end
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

local function log(s)
  local f = io.open(HOME .. "/tern.log", "a")
  if f then f:write(os.date("%m-%d %H:%M:%S ") .. redact_text(s) .. "\n"); f:close() end
end
local function uptime_ms()
  local f = io.open("/proc/uptime", "r")
  if not f then return 0 end
  local s = f:read("*l") or ""
  f:close()
  return math.floor((tonumber(s:match("^([%d%.]+)")) or 0) * 1000 + 0.5)
end
local BOOT_UPTIME_MS = uptime_ms()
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
local data = Data.new({ log = log, getCwd = function() return HOME end, CACHE_VERSION = 2, SKIP_GROUP_MARK = "更新时间" })
local lib = Library.new({ log = log, getCwd = function() return HOME end, sanitizeLine = data.sanitizeLine })
lib.loadFavorites(); lib.loadRecents()
local Bitmap = nil
do local ok, mod = pcall(require, "bitmap"); if ok then Bitmap = mod else log("bitmap module unavailable: " .. tostring(mod)) end end
local bitmap_present = false
local BITMAP_ID = 55
local BITMAP_RAW = "/tmp/tern_frame.raw"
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
  zapPending = nil, zapSeq = 0, zapAt = 0, zapBurst = false,
  menu = nil, settings = nil, sourcePicker = nil, about = nil, settingsMsg = nil,
  confirm = nil, fail = nil, splash = false, groups = nil, auto_start = false,
  banner = nil, playMsg = nil, bannerSeq = 0, playMsgSeq = 0,
  paused = false, connecting = nil, connectingSeq = 0, volumeOsd = nil, volumeSeq = 0,
  help = false, help_pending = false, logView = nil, playSettings = nil, sourceAdd = nil,
  stats = false, statsData = nil }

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
local CMAP_KEYS = {
  ["FFFFFF"] = "fg", ["9CD7FF"] = "accent", ["00FFFF"] = "highlight", ["FFFF66"] = "warn",
  ["CCCCCC"] = "dim", ["AAAAAA"] = "dim2", ["FF9999"] = "danger",
  ["1B2A31"] = "dim", ["3A4E5C"] = "dim", ["3A4D56"] = "dim", ["6666FF"] = "danger", ["7F8E9B"] = "dim",
  [C("F0F3F5")] = "fg", [C("9CD7FF")] = "accent", [C("FFD54A")] = "highlight",
  [C("FF9999")] = "danger", [C("AAB8C2")] = "dim", [C("10181F")] = "highlight",
}
-- Historical modern-literal -> deliberate RGB palette (still ASS BGR).  The
-- render code used to mix RGB literals into BGR fields; remapping at the
-- output boundary fixes all of them without leaving two colour systems behind.
local MODERN_REMAP = {
  ["140E08"] = C(MODERN.bg), ["362A12"] = C(MODERN.header), ["5F4E2D"] = C(MODERN.border),
  ["52441C"] = C(MODERN.divider), ["3A300F"] = C(MODERN.selection), ["FFFFFF"] = C(MODERN.fg),
  ["9CD7FF"] = C(MODERN.accent), ["00FFFF"] = C(MODERN.highlight), ["FFFF66"] = C(MODERN.warn),
  ["FF9999"] = C(MODERN.danger), ["CCCCCC"] = C(MODERN.dim), ["AAAAAA"] = C(MODERN.dim2),
  ["1B2A31"] = C(MODERN.keyBg), ["3A4E5C"] = C(MODERN.keyBorder), ["3A4D56"] = C(MODERN.empty),
  ["6666FF"] = C(MODERN.danger), ["7F8E9B"] = C(MODERN.placeholder),
}
local settings = { theme = "modern", timeout = 20, goodlines = true, show_numbers = true, row_mode = "channel", scanlines = false, splash = true, hide_groups = "", start_mode = "resume", channel_banner = true, play_hints = "on", volume_scope = "play", auto_failover = true, aspect = "keep", bitrate = 0, decode = "quality", play_info = "off", hwdec = false, volume = 80, source = "" }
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
      elseif k == "hwdec" then settings.hwdec = (v == "1" or v == "true") end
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
function hwdec_setting_label()
  local on = hw_active()
  if settings.hwdec and on then return "开(已启用)" end
  if settings.hwdec and not on then return "开(需重启)" end
  if (not settings.hwdec) and on then return "关(需重启)" end
  return "关"
end
function playback_settings_items()
  return {
    { "自动换线", settings.auto_failover and "开" or "关" },
    { "画面比例", ASPECT_NAMES[settings.aspect] or "原始(黑边)" },
    { "码率上限", BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限" },
    { "解码策略", DECODE_NAMES[settings.decode] or "画质优先" },
    { "播放信息", settings.play_info == "on" and "开" or "关" },
    { "硬件解码(实验)", hwdec_setting_label() },
  }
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
    "splash=" .. (settings.splash and "1" or "0"), "hide_groups=" .. tostring(settings.hide_groups or ""),
    "start_mode=" .. tostring(settings.start_mode or "resume"), "channel_banner=" .. (settings.channel_banner and "1" or "0"),
    "play_hints=" .. tostring(settings.play_hints or "on"), "volume_scope=" .. tostring(settings.volume_scope or "play"),
    "auto_failover=" .. (settings.auto_failover and "1" or "0"), "aspect=" .. tostring(settings.aspect or "keep"),
    "bitrate=" .. tostring(settings.bitrate or 0), "decode=" .. tostring(settings.decode or "quality"),
    "play_info=" .. tostring(settings.play_info or "off"), "hwdec=" .. (settings.hwdec and "1" or "0"),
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
local function modern_chrome(out)
  local shapes = {}
  local modal = state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.logView or state.playSettings or state.sourceAdd or state.tabPicker
  if modal then
    chrome_rect(shapes, 14, 8, 996, 748, C(MODERN.bg))
    chrome_rect(shapes, 14, 8, 996, 50, C(MODERN.header))
    chrome_frame(shapes, 14, 8, 996, 748, C(MODERN.border), 2)
    chrome_rect(shapes, 14, 58, 996, 1, C(MODERN.divider))
  else
    chrome_rect(shapes, 22, 8, 980, 60, C(MODERN.header))
    chrome_frame(shapes, 22, 8, 980, 60, C(MODERN.border), 2)
    chrome_rect(shapes, 22, 68, 980, 1, C(MODERN.divider))
    chrome_rect(shapes, 22, 123, 648, 575, C(MODERN.bg))
    chrome_frame(shapes, 22, 123, 648, 575, C(MODERN.border), 2)
    chrome_rect(shapes, 674, 123, 344, 575, C(MODERN.bg))
    chrome_frame(shapes, 674, 123, 344, 575, C(MODERN.border), 2)
    if state.row >= state.top and state.row < state.top + SHOW then
      local sy = 132 + (state.row - state.top) * 36
      chrome_rect(shapes, 27, sy - 3, 638, 34, C(MODERN.focusBg))
    end
    chrome_rect(shapes, 22, 701, 996, 1, C(MODERN.border))
  end
  local final = {}
  for i = 1, #shapes do final[#final + 1] = shapes[i] end
  for i = 1, #out do final[#final + 1] = out[i] end
  return final
end

-- Every modern list/button uses this one opaque cyan bar with dark text.
local function focus_bar(out, x, y, w, h)
  if not THEMES[settings.theme] then chrome_rect(out, x, y, w, h, C(MODERN.focusBg)) end
end

local function themed_data(out)
  local th = THEMES[settings.theme]
  if not th then
    out = modern_chrome(out)
    local final = {}
    for _, raw in ipairs(out) do
      local line = raw:gsub("&H(%x+)&", function(h)
        local mapped = MODERN_REMAP[h:upper()]
        return "&H" .. (mapped or h) .. "&"
      end)
      if line:sub(1, 1) == "{" then
        line = line:gsub("^{%s*", "{\\fn" .. MODERN.font, 1)
      end
      final[#final + 1] = line
    end
    return table.concat(final, "\n")
  end
  local lines = {}
  lines[1] = string.format([[{\an7\pos(0,0)\p1\bord0\shad0\1c&H%s&}m 0 0 l 1024 0 1024 768 0 768]], th.bg)
  for _, raw in ipairs(out) do
    local line = raw:gsub("&H(%x+)&", function(h)
      local key = CMAP_KEYS[h:upper()]
      if key then return "&H" .. (th[key] or h) .. "&" end
      return "&H" .. h .. "&"
    end)
    line = line:gsub("\\fs(%d+)", function(n) return "\\fs" .. tostring(math.max(12, math.floor(tonumber(n) * th.scale + 0.5))) end)
    line = line:gsub("^{", "{\\bord0\\shad0\\fn" .. th.font, 1)
    lines[#lines + 1] = line
  end
  return table.concat(lines, "\n")
end

local GOOD_PATH = HOME .. "/goodlines.txt"
local goodlines = {}
do
  local f = io.open(GOOD_PATH, "r")
  if f then
    for line in (f:read("*a") or ""):gmatch("[^\r\n]+") do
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
  write_atomic(GOOD_PATH, table.concat(lines, "\n") .. (#lines > 0 and "\n" or ""))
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
local render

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
  write_atomic(HOME .. "/resume.txt", content)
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
  local row = lib.rowAtChannel(allRows, idx)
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

local function tab_strip()
  local idx = 1
  for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
  if #tabs == 0 then return "" end
  local first = math.max(1, idx - 2); local last = math.min(#tabs, idx + 2)
  local out = {}
  if first > 1 then out[#out + 1] = "<" end
  for i = first, last do
    local label = esc(tabs[i].label)
    if i == idx then label = [[{\c&H]] .. C(MODERN.highlight) .. [[&\b1}]] .. label .. [[{\c&H]] .. C(MODERN.accent) .. [[&\b0}]]
    end
    out[#out + 1] = label
  end
  if last < #tabs then out[#out + 1] = ">" end
  return table.concat(out, "   ")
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
  local ok, err = pcall(function()
    local rows = currentRows(); clamp_view(rows)
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UI-UX.md §7: same content and wording as modern, pixel look retained.
    local gtabs = ModernUI.group_tabs()
    local gidx, gtotal = 0, #gtabs
    for i, t in ipairs(gtabs) do if t.id == state.tab then gidx = i end end
    local right = (gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local headTitle = sourceName
    if #channels == 0 then headTitle = state.loadError and "无法读取节目源" or "还没有节目源"; right = "" end
    c:fill(0, 0, 512, 52, "panel2")
    c:text(4, 5, fit(headTitle, 300), "title")
    if right ~= "" then c:text(508 - c:width(right), 5, right, "accent") end
    local idx = 1
    for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
    if #tabs > 0 then
      -- UI-UX.md §7: underline the current tab and fit the strip to the 512 px
      -- virtual canvas; the glyph atlas has no heart, so retro uses its diamond.
      local maxw = 504
      local function tw(i) return c:width(fit(tabs[i].label or tabs[i].id, 110)) end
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
        local lab = fit(tabs[i].label or tabs[i].id, 110)
        local on = (i == idx)
        -- One virtual pixel higher than before leaves a visible row between
        -- the 16 px glyphs and the underline at y46..47.
        c:text(x, 29, lab, on and "title" or "accent")
        -- Keep the 4 screen-px underline below the 16 px glyph row: rows 44-46
        -- overlap the bottoms of the current group name on the pixel fonts.
        if on then c:fill(x - 2, 46, c:width(lab) + 4, 2, "accent") end
        x = x + c:width(lab) + 10
      end
      if last < #tabs then c:text(x, 30, ">", "accent") end
    end
    c:fill(4, 49, 504, 1, "dim")
    c:frame(2, 52, 310, 300, "frame")
    c:frame(316, 52, 194, 300, "frame")
    if #channels == 0 then
      local fr = state.firstRun or { index = 1 }; state.firstRun = fr
      if state.loadError then c:text(8, 64, fit(state.loadError, 290), "danger")
      else c:text(8, 68, "还没有节目源", "title") end
      c:text(8, 96, "下载推荐源后就可以开始看电视", "text")
      local sp = state.sourcePicker
      if sp and sp.msg and sp.msg ~= "" then c:text(8, 120, fit(sp.msg, 290), "accent") end
      local labels = { "下载推荐源", "输入链接", "退出" }
      local bx = 8
      for i, label in ipairs(labels) do
        local bw = c:width(label) + 16
        if i == fr.index then c:fill(bx, 164, bw, 22, "focusBg") else c:frame(bx, 164, bw, 22, "frame") end
        c:text(bx + 8, 168, label, i == fr.index and "focusFg" or "text")
        bx = bx + bw + 8
      end
    elseif #rows == 0 then
      local msg
      if gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      c:text(8, 68, fit(msg, 290), "dim")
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
        local name = fit(prefix .. ModernUI.display_name(r.name or r.key or ""), 306 - tx - vw)
        if settings.show_numbers then
          local ns = tostring(i)
          c:text(38 - c:width(ns), y, ns, sel and "focusFg" or "dim")
        end
        c:text(tx, y, name, fg)
        if value ~= "" then c:text(306 - c:width(value), y, value, sel and "focusFg" or "accent") end
      end
      local r = rows[state.row]
      if r then
        local nameLines, cur = {}, {}
        for _, ch in ipairs(utf8chars(ModernUI.display_name(r.name or r.key or ""))) do
          if #cur > 0 and c:width(table.concat(cur) .. ch) > 178 then
            nameLines[#nameLines + 1] = table.concat(cur); cur = {}
          end
          cur[#cur + 1] = ch
        end
        if #cur > 0 then nameLines[#nameLines + 1] = table.concat(cur) end
        if #nameLines == 0 then nameLines[1] = "" end
        if #nameLines > 4 then nameLines = { nameLines[1], nameLines[2], nameLines[3], fit(nameLines[4] .. "…", 178) } end
        local dy = 58
        for _, nl in ipairs(nameLines) do c:text(324, dy, nl, "title"); dy = dy + 22 end
        dy = dy + 8
        c:text(324, dy, fit(r.group or "未分组", 176), "accent"); dy = dy + 22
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
      end
    end
    c:fill(0, 364, 512, 20, "panel2")
    c:frame(0, 364, 512, 20, "frame")
    if state.toast then
      c:text(4, 367, fit(state.toast, 504), "warn")
    else
      local hint
      if #channels == 0 then
        local sp = state.sourcePicker
        hint = (sp and sp.busy) and "B 取消更新" or "←→ 选择  A 确定"
      else
        hint = "A 播放  X 线路  Y 收藏  ←→ 分组  SELECT 全部  START 菜单"
        if c:width(hint) > 504 then hint = "A 播放  X 线路  Y 收藏  SELECT 全部  START 菜单" end
      end
      c:text(4, 367, hint, "text")
    end
    draw_bitmap_volume(c)
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end)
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
  local ok, err = pcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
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
    if state.confirm then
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
        local mark = hs[g] and "[x]" or "[ ]"
        c:text(16, y, fit(mark .. " " .. g, 480), sel and "focusFg" or (hs[g] and "dim" or "text"))
      end
      c:text(16, 330, string.format("已隐藏 %d / %d 组", hidden_count(), n), "accent")
    elseif state.logView then
      local lv = state.logView
      local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - LOG_ROWS + 1)))
      local last = math.min(#lv.lines, top + LOG_ROWS - 1)
      local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
      shell("运行日志 · " .. sourceLabel .. "（最新在前）", "↑↓ 滚动 L1/R1 翻页 Y 切换 A 刷新 B 返回")
      local pal = { normal = "text", play = "title", ui = "accent", bench = "dim", warn = "warn", danger = "danger" }
      for i = top, last do
        local row = lv.lines[i]
        local y = 38 + (i - top) * 20
        if row.time ~= "" then c:text(8, y, row.time, "dim") end
        c:text(124, y, fit(row.msg, 380), pal[row.kind] or "text")
      end
      if #lv.lines == 0 then c:text(16, 44, "暂无运行日志", "dim") end
      c:text(16, 326, (#lv.lines == 0) and "共 0 行" or string.format("第 %d-%d 行 / 共 %d 行", top, last, #lv.lines), "accent")
    elseif state.playSettings then
      shell("播放设置", "↑↓ 选择   ←→ 修改   B 返回")
      local items = playback_settings_items()
      for i, it in ipairs(items) do
        local y = 44 + (i - 1) * 30
        local sel = (i == state.playSettings.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        c:text(16, y, it[1], sel and "focusFg" or "text")
        c:text(504 - c:width(it[2]), y, it[2], sel and "focusFg" or "accent")
      end
      c:text(16, 300, "更改后立即保存；硬件解码需重启 Tern 才生效", "dim")
    elseif state.settings then
      local sc = state.settings
      local tab = sc.tab or "play"
      if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
      shell("设置", "↑↓ 选择  ←→ 修改  L1/R1 切换分类  A 执行  B 返回")
      local tx = 12
      for i, id in ipairs(SettingsKit.order) do
        local on = (id == tab)
        local label = SettingsKit.names[id]
        c:text(tx, 32, label, on and "title" or "accent")
        if on then c:fill(tx - 1, 46, c:width(label) + 2, 2, "accent") end
        tx = tx + c:width(label) + 12
      end
      local rows = SettingsKit.rows(tab)
      if sc.index < 1 or sc.index > #rows then sc.index = 1 end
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
      c:text(16, 44, fit("Tern TV — 单进程 mpv 电视界面（Phase 16）", 480), "accent")
      c:text(16, 68, fit("Lua UI · 1024×768 · " .. decoder_label(), 480), "text")
      c:text(16, 92, "数据目录: " .. fit(HOME, 360), "text")
    elseif state.menu then
      shell("Tern TV 菜单", "↑↓ 选择   A 确定   B 返回")
      local items = { "节目源", "重新读取当前源", "设置", "关于", "退出" }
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
        local label = ((t.id == state.tab) and "► " or "") .. fit(t.label or t.id, 300)
        local val = tostring(counts[t.id] or 0) .. " 个"
        c:text(16, y, fit(label, 380), sel and "focusFg" or "text")
        c:text(504 - c:width(val), y, val, sel and "focusFg" or "accent")
      end
    elseif state.picker then
      local pr = state.picker.row
      shell("线路选择 — " .. fit(ModernUI.display_name(pr.name or ""), 60), "A 播放   B 返回   ↑↓ 选择  L1/R1 翻页")
      local gi = goodline_index(pr)
      local n = #pr.lines
      local show = 12
      local top = math.max(1, math.min(state.picker.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for i = top, last do
        local ci = pr.lines[i]
        local ch = channels[ci]
        local y = 38 + (i - top) * 24
        local sel = (i == state.picker.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local host = tostring(ch and ch.url or ""):match("^%a[%w+.-]*://([^/:]+)") or tostring(ch and ch.url or "")
        local text = ((gi == i) and "► " or "") .. "线路 " .. tostring(i) .. "    " .. fit(host, 300)
        c:text(16, y, fit(text, 480), sel and "focusFg" or "text")
      end
    else
      error("draw_bitmap_modal called without a modal state")
    end
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end)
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
    c:frame(0, 0, 512, 384, "frame")
    c:fill(4, 4, 504, 24, "panel2")
    c:frame(4, 4, 504, 24, "frame")
    c:text(10, 8, "Tern TV", "title")
    local tag = "启动中"
    c:text(508 - c:width(tag), 8, tag, "accent")
    local t = "Tern TV"
    c:text(math.floor((512 - c:width(t)) / 2), 128, t, "title")
    c:fill(160, 154, 192, 1, "dim")
    local sub = "准备就绪"
    c:text(math.floor((512 - c:width(sub)) / 2), 170, sub, "text")
    local s = string.format("源: %s   %d 个频道   %d 行", sourceName, #channels, #allRows)
    if c:width(s) > 480 then s = string.format("源: %s   %d 个频道", sourceName, #channels) end
    c:text(math.floor((512 - c:width(s)) / 2), 198, s, "accent")
    local foot = "按任意键继续"
    c:text(math.floor((512 - c:width(foot)) / 2), 352, foot, "dim")
    local pok, perr = c:present(BITMAP_RAW, BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end)
  if ok then bitmap_present = true; pcall(function() ov:remove() end); return true end
  log("bitmap splash render failed: " .. tostring(err)); return false
end

function measure_text(s, fs)
  local w = 0
  for _, ch in ipairs(utf8chars(s)) do
    w = w + ((ch:byte() < 128) and fs * 0.58 or fs)
  end
  return math.floor(w + 0.5)
end

function fit_text(s, fs, maxw)
  s = tostring(s or "")
  if measure_text(s, fs) <= maxw then return s end
  local cs = utf8chars(s)
  local out, w = {}, 0
  local ell = measure_text("…", fs)
  for _, ch in ipairs(cs) do
    local cw = (ch:byte() < 128) and fs * 0.58 or fs
    if w + cw + ell > maxw then break end
    out[#out + 1] = ch; w = w + cw
  end
  return table.concat(out) .. "…"
end

function wrap_text(s, fs, maxw, maxlines)
  s = tostring(s or "")
  local cs = utf8chars(s)
  local lines, cur, w = {}, {}, 0
  local function flush()
    lines[#lines + 1] = table.concat(cur)
    cur, w = {}, 0
  end
  for _, ch in ipairs(cs) do
    local cw = (ch:byte() < 128) and fs * 0.58 or fs
    if w + cw > maxw and #cur > 0 then flush() end
    cur[#cur + 1] = ch; w = w + cw
  end
  if #cur > 0 then flush() end
  if #lines == 0 then lines[1] = "" end
  if maxlines and #lines > maxlines then
    local kept = {}
    for i = 1, maxlines do kept[i] = lines[i] end
    kept[maxlines] = fit_text(kept[maxlines] .. "…", fs, maxw)
    lines = kept
  end
  return lines
end

SettingsKit = (function()
local SETTINGS_TAB_ORDER = { "play", "list", "appearance", "maint" }
local SETTINGS_TAB_NAMES = { play = "播放", list = "列表", appearance = "外观", maint = "维护" }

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
    add("decode", "解码策略", DECODE_NAMES[settings.decode] or "画质优先", "流畅优先会跳过部分画面运算，适合卡顿的设备。")
    add("hwdec", "硬件解码（实验）", settings.hwdec and "开" or "关", "降低处理器占用。重新打开 Tern TV 后生效，当前使用：" .. decoder_label() .. "。")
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
      add("splash", "启动画面", settings.splash and "开" or "关", "启动时先显示 Tern TV 画面，按任意键继续。")
    end
    add("channel_banner", "频道名牌", settings.channel_banner and "开" or "关", "切换频道时在左上角短暂显示频道名和线路。")
    add("play_hints", "操作提示", HINT_MODE_NAMES[settings.play_hints] or "开", "播放时在底部显示按钮提示；SELECT 也会控制它。")
    add("play_info", "播放信息", settings.play_info == "on" and "开" or "关", "播放时显示实时画面、码率和缓冲信息。")
    add("volume_scope", "音量显示", VOLUME_SCOPE_NAMES[settings.volume_scope] or "仅播放", "选择只在播放时还是列表里也显示音量条。")
  else
    add("clear_goodlines", "清除记忆线路", "执行", "下次播放会从第 1 条线路开始。", true)
    add("view_logs", "查看运行日志", "执行", "查看应用和启动器的最近日志。", true)
    add("reset_defaults", "恢复默认设置", "执行", "收藏和播放记录会保留。", true)
  end
  return rows
end

local function settings_change(id, dir)
  local changed = true
  if id == "auto_failover" then settings.auto_failover = not settings.auto_failover; state.settingsMsg = "自动换线: " .. (settings.auto_failover and "开" or "关")
  elseif id == "timeout" then settings.timeout = settings_cycle(TIMEOUT_VALUES, settings.timeout, dir); state.settingsMsg = "连接超时: " .. tostring(settings.timeout) .. " 秒"
  elseif id == "aspect" then settings.aspect = settings_cycle(ASPECT_ORDER, settings.aspect, dir); state.settingsMsg = "画面比例: " .. (ASPECT_NAMES[settings.aspect] or settings.aspect)
    elseif id == "bitrate" then settings.bitrate = settings_cycle(BITRATE_ORDER, settings.bitrate, dir); state.settingsMsg = "码率上限: " .. (BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "不限")
  elseif id == "decode" then settings.decode = settings_cycle(DECODE_ORDER, settings.decode, dir); state.settingsMsg = "解码策略: " .. (DECODE_NAMES[settings.decode] or settings.decode)
  elseif id == "hwdec" then settings.hwdec = not settings.hwdec; state.settingsMsg = "硬件解码: " .. (settings.hwdec and "开" or "关") .. "（重新打开 Tern TV 后生效）"; log("hardware decode setting: " .. (settings.hwdec and "on" or "off") .. " (restart required)")
  elseif id == "row_mode" then settings.row_mode = (settings.row_mode == "line") and "channel" or "line"; rebuild_row_mode(); state.settingsMsg = "列表模式: " .. ((settings.row_mode == "line") and "每条线路一行" or "每频道一行")
  elseif id == "show_numbers" then settings.show_numbers = not settings.show_numbers; state.settingsMsg = "显示序号: " .. (settings.show_numbers and "开" or "关")
  elseif id == "start_mode" then settings.start_mode = settings_cycle(START_MODE_ORDER, settings.start_mode, dir); state.settingsMsg = "启动时: " .. tostring(START_MODE_NAMES[settings.start_mode]) .. "（重启生效）"
  elseif id == "goodlines" then settings.goodlines = not settings.goodlines; state.settingsMsg = "记忆可用线路: " .. (settings.goodlines and "开" or "关")
  elseif id == "theme" then settings.theme = settings_cycle(THEME_ORDER, settings.theme, dir); state.settingsMsg = "主题: " .. tostring(THEME_NAMES[settings.theme])
  elseif id == "scanlines" then settings.scanlines = not settings.scanlines; state.settingsMsg = "扫描线: " .. (settings.scanlines and "开" or "关")
  elseif id == "splash" then settings.splash = not settings.splash; state.settingsMsg = "启动画面: " .. (settings.splash and "开" or "关")
  elseif id == "channel_banner" then settings.channel_banner = not settings.channel_banner; state.settingsMsg = "频道名牌: " .. (settings.channel_banner and "开" or "关")
  elseif id == "play_hints" then settings.play_hints = settings_cycle(HINT_MODE_ORDER, settings.play_hints, dir); state.settingsMsg = "操作提示: " .. tostring(HINT_MODE_NAMES[settings.play_hints])
  elseif id == "play_info" then settings.play_info = (settings.play_info == "on") and "off" or "on"; state.settingsMsg = "播放信息: " .. (settings.play_info == "on" and "开" or "关")
  elseif id == "volume_scope" then settings.volume_scope = settings_cycle(VOLUME_SCOPE_ORDER, settings.volume_scope, dir); state.settingsMsg = "音量显示: " .. tostring(VOLUME_SCOPE_NAMES[settings.volume_scope])
  else changed = false end
  if not changed then return false end
  save_settings(); log("setting changed"); return true
end


return { order = SETTINGS_TAB_ORDER, names = SETTINGS_TAB_NAMES, rows = settings_rows, change = settings_change }
end)()

local MENU_ITEMS = { "节目源", "重新读取当前源", "设置", "关于", "退出" }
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
local function source_channel_count(path)
  local sf = source_file(path)
  local key = path .. ":" .. tostring(sf.mtime) .. ":" .. tostring(sf.size)
  if SOURCE_COUNT_CACHE[key] ~= nil then return SOURCE_COUNT_CACHE[key] end
  local cached = nil
  local ok, got = pcall(data.loadCache, sf)
  if ok and got then cached = #got end
  if not cached then
    local f = io.open(path, "r")
    if f then
      local content = f:read("*a") or ""; f:close()
      local ok2, parsed = pcall(data.parsePlaylist, content)
      if ok2 and type(parsed) == "table" then cached = #parsed end
    end
  end
  SOURCE_COUNT_CACHE[key] = cached or false
  return cached
end
local function url_host(url)
  local s = tostring(url or "")
  return s:match("^%a[%w+.-]*://([^/:]+)") or s
end
local function content_group_tabs()
  local out = {}
  for _, t in ipairs(tabs) do if not t.virtual then out[#out + 1] = t end end
  return out
end
local function group_counts()
  local counts = {}
  for _, c in ipairs(channels) do
    local g = c.group or "未分组"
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
  local function tw(i) return U.width(tabs[i].label or tabs[i].id, 30) end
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
    local label = tabs[i].label or tabs[i].id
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
  m_panel(out, 24, 80, 976, 360)
  U.text(out, 48, 124, state.loadError or "下载推荐源后就可以开始看电视，需要联网。", 30, T.text, 4, false)
  U.text(out, 48, 170, "也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", 26, T.dim, 4, false)
  local sp = state.sourcePicker
  if sp and sp.msg and sp.msg ~= "" then
    local msg = sp.msg or "正在准备更新…"
    U.text(out, 48, 224, U.fit(msg, 30, 900), 30, T.accent, 4, true)
  end
  U.buttons(out, 48, 320, { "下载推荐源", "输入链接", "退出" }, fr.index)
  if sp and sp.busy then m_footer(out, { { "B", "取消更新" } })
  else m_footer(out, { { "←→", "选择" }, { "A", "确定" } }) end
  if state.toast then m_message_box(out, state.toast) end
end

local function render_modern()
  bitmap_remove()
  local T = U.T
  local out = {}
  if state.confirm then
    local cf = state.confirm
    m_title(out, cf.title or "确认")
    m_panel(out, 24, 80, 976, 360)
    local ty = 124
    if cf.text and cf.text ~= "" then
      for _, line in ipairs(U.wrap(cf.text, 30, 920, 2)) do U.text(out, 48, ty, line, 30, T.text, 4, false); ty = ty + 44 end
    end
    U.buttons(out, 48, 320, { cf.cancel_label or "取消", cf.ok_label or "确定" }, cf.index or 1)
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "取消" } })
  elseif state.fail then
    local f = state.fail
    m_title(out, f.title or "播放失败")
    m_panel(out, 24, 80, 976, 358)
    local ty = 126
    local lines = f.lines or { f.msg or "播放失败" }
    for _, line in ipairs(lines) do
      for _, part in ipairs(U.wrap(line, 30, 920, 2)) do U.text(out, 48, ty, part, 30, T.text, 4, false); ty = ty + 42 end
    end
    if f.hint then U.text(out, 48, ty + 4, U.fit(f.hint, 26, 920), 26, T.dim, 4, false) end
    U.buttons(out, 48, 318, { "重新连接", "播放下一个频道", "返回列表" }, f.index or 1)
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "返回列表" } })
  elseif state.groups then
    local grp = state.groups
    local hs = hidden_set()
    m_title(out, "隐藏分组", string.format("已隐藏 %d 组", hidden_count()))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, g in ipairs(grp.list) do items[i] = { label = g, value = hs[g] and "已隐藏" or "显示" } end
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
    m_footer(out, { { "↑↓", "滚动" }, { "L1/R1", "翻页" }, { "Y", "切换" }, { "A", "刷新" }, { "B", "返回" } })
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
    U.text(out, 48, 176, "快捷词", 24, T.dim, 4, false)
    local sx = 164
    for _, s in ipairs(shortcuts) do
      local w = math.floor(U.width(s, 24)) + 28
      U.box(out, sx, 156, w, 40, T.raised, T.line)
      U.text(out, sx + w / 2, 176, s, 24, T.text, 5, false)
      sx = sx + w + 10
    end
    local x0, y0, kw, kh, gap = 48, 210, 88, 48, 8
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
    m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "Y", "大小写" }, { "L1/R1", "快捷词" }, { "SELECT", "清空" }, { "START", "确定" }, { "B", "返回" } })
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
    sc.top = U.list(out, 24, 118, 976, 52, #rows, items, sc.index, sc.top or 1, { arrows = true })
    U.rect(out, 26, 636, 972, 2, T.line)
    local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
    U.text(out, 34, 668, U.fit(desc, 26, 936), 26, state.settingsMsg and T.accent or T.dim, 4, false)
    m_footer(out, { { "↑↓", "选择" }, { "←→", "修改" }, { "L1/R1", "切换分类" }, { "A", "执行" }, { "B", "返回" } })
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
      items[i] = { label = basename(path), value = cnt and (tostring(cnt) .. " 个频道") or "无法读取", mark = (path == PLAYLIST) and "playing" or nil }
    end
    if sp.index < 1 or sp.index > math.max(1, n) then sp.index = 1 end
    sp.top = U.list(out, 24, 80, 976, 46, 13, items, sp.index, sp.top or 1, {})
    if sp.msg and sp.msg ~= "" then m_message_box(out, sp.msg) end
    m_footer(out, { { "A", "使用" }, { "X", "添加" }, { "Y", "全部更新" }, { "L1/R1", "翻页" }, { "B", "返回" } })
  elseif state.about then
    m_title(out, "关于 Tern TV")
    m_panel(out, 24, 80, 976, 420)
    local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
    mpvver = tostring(mpvver or "mpv"):gsub("^mpv%s*", "")
    if mpvver == "" then mpvver = "mpv" end
    local lines = {
      "Tern TV — 单进程 mpv 电视界面（Phase 16）",
      mpvver .. " · Lua UI · 1024×768",
      "当前解码: " .. decoder_label(),
      "请求设置: " .. (settings.hwdec and "硬件解码" or "软件解码"),
      "数据目录: " .. HOME,
    }
    local ay = 122
    for i, line in ipairs(lines) do U.text(out, 48, ay, U.fit(line, i == 1 and 30 or 28, 920), i == 1 and 30 or 28, i == 1 and T.accent or T.text, 4, i == 1); ay = ay + 48 end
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
    for i, t in ipairs(gtabs) do items[i] = { label = t.label or t.id, value = tostring(counts[t.id] or 0) .. " 个", mark = (t.id == state.tab) and "playing" or nil } end
    if #gtabs == 0 then U.text(out, 48, 130, "没有可选分组", 30, T.dim, 4, false)
    else tp.top = U.list(out, 24, 80, 976, 46, 12, items, tp.index, tp.top or 1, {}) end
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "打开" }, { "B", "返回" } })
  elseif state.picker then
    local pr = state.picker.row
    local p = state.picker
    m_title(out, "线路选择 — " .. U.fit(ModernUI.display_name(pr.name or pr.key or ""), 36, 720), tostring(#pr.lines) .. " 条线路")
    m_panel(out, 24, 80, 976, 618)
    local gi = goodline_index(pr)
    local items = {}
    for i, ci in ipairs(pr.lines) do
      local ch = channels[ci]
      items[i] = { label = "线路 " .. tostring(i), value = url_host(ch and ch.url or ""), mark = (i == gi) and "playing" or nil }
    end
    p.top = U.list(out, 24, 80, 976, 44, 13, items, p.index, p.top or 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "播放此线路" }, { "B", "返回" } })
  elseif #channels == 0 then
    render_firstrun(out)
  else
    local rows = currentRows()
    local gidx, gtotal = 0, 0
    for i, t in ipairs(tabs) do if not t.virtual then gtotal = gtotal + 1; if t.id == state.tab then gidx = gtotal end end end
    local right = (gtotal > 0 and gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    m_title(out, sourceName, right)
    render_tab_strip(out)
    m_panel(out, 24, 114, 646, 584)
    m_panel(out, 682, 114, 318, 584)
    if #rows == 0 then
      local msg
      if gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = "还没有播放记录。看过的频道会出现在这里。"
      else msg = "这个分组没有频道。" end
      -- UI-UX.md §5.6/§6: each empty state is one line; size to fit the list pane.
      U.text(out, 48, 200, U.fit(msg, 26, 600), 26, T.dim, 4, false)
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
        U.text(out, sx, sy, U.fit(sel.group or "未分组", 26, 282), 26, T.accent, 4, false); sy = sy + 38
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
      end
    end
    if state.toast then m_message_box(out, state.toast) end
    m_footer(out, { { "A", "播放" }, { "X", "线路" }, { "Y", "收藏" }, { "←→", "分组" }, { "L1/R1", "翻页" }, { "SELECT", "全部分组" }, { "START", "菜单" } })
  end
  ov.data = table.concat(out, "\n")
  local ok, err = pcall(function() ov:update() end)
  if not ok then log("overlay update error: " .. tostring(err)) end
end

  return { render = render_modern, display_name = display_name, message_box = m_message_box, group_tabs = content_group_tabs, row_value = row_value, group_counts = group_counts, active_tab_index = active_tab_index }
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
    if (state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.logView or state.playSettings or state.sourceAdd or state.tabPicker) then
      if draw_bitmap_modal() then return end
    elseif draw_bitmap_list() then
      return
    end
  end
  if not THEMES[settings.theme] then ModernUI.render(); return end
  bitmap_remove()
  if state.confirm then
    local cf = state.confirm
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}确认]]
    out[#out + 1] = string.format([[{\an7\pos(36,90)\fs35\c&HFFFFFF&}%s]], esc(cf.text))
    if cf.index == 1 then focus_bar(out, 42, 176, 190, 58) else focus_bar(out, 392, 176, 190, 58) end
    out[#out + 1] = string.format([[{\an7\pos(60,190)\fs35\c&H%s&\b%s}取消]], cf.index == 1 and C(MODERN.focusFg) or C(MODERN.fg), cf.index == 1 and "1" or "0")
    out[#out + 1] = string.format([[{\an7\pos(420,190)\fs35\c&H%s&\b%s}确定]], cf.index == 2 and C(MODERN.focusFg) or C(MODERN.fg), cf.index == 2 and "1" or "0")
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}←→ 选择   A 确定   B 取消]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.fail then
    local f = state.fail
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}播放失败]]
    out[#out + 1] = string.format([[{\an7\pos(36,90)\fs35\c&HFFFFFF&}%s]], esc(f.msg))
    if f.row then
      out[#out + 1] = string.format([[{\an7\pos(36,136)\fs30\c&H9CD7FF&}频道: %s   (%d 条线路)]], esc(f.row.name or ""), tonumber(f.row.count) or 0)
    end
    if f.index == 1 then focus_bar(out, 42, 214, 176, 62)
    elseif f.index == 2 then focus_bar(out, 270, 214, 286, 62)
    else focus_bar(out, 716, 214, 176, 62) end
    out[#out + 1] = string.format([[{\an7\pos(70,230)\fs35\c&H%s&\b%s}重试]], f.index == 1 and C(MODERN.focusFg) or C(MODERN.fg), f.index == 1 and "1" or "0")
    out[#out + 1] = string.format([[{\an7\pos(300,230)\fs35\c&H%s&\b%s}下一个频道]], f.index == 2 and C(MODERN.focusFg) or C(MODERN.fg), f.index == 2 and "1" or "0")
    out[#out + 1] = string.format([[{\an7\pos(760,230)\fs35\c&H%s&\b%s}返回]], f.index == 3 and C(MODERN.focusFg) or C(MODERN.fg), f.index == 3 and "1" or "0")
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}←→ 选择   A 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.groups then
    local grp = state.groups
    local hs = hidden_set()
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}隐藏分组]]
    local top = grp.top or 1
    local last = math.min(#grp.list, top + 11)
    for i = top, last do
      local y = 100 + (i - top) * 40
      local sel = (i == grp.index)
      if sel then focus_bar(out, 28, y - 4, 960, 40) end
      local style = sel and ([[{\an7\pos(34,%d)\fs32\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs32\c&HFFFFFF&}]]
      local mark = hs[grp.list[i]] and "[x]" or "[ ]"
      out[#out + 1] = string.format(style, y) .. esc(mark .. " " .. tostring(grp.list[i]))
    end
    out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&H9CD7FF&}已隐藏 %d / %d 组]], hidden_count(), #grp.list)
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择   A 隐藏/显示   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.logView then
    local lv = state.logView
    local out = {}
    local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}运行日志 · %s]], sourceLabel)
    local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - LOG_ROWS + 1)))
    local last = math.min(#lv.lines, top + LOG_ROWS - 1)
    local pal = { normal = "FFFFFF", play = "9CD7FF", ui = "CCCCCC", bench = "83949E", warn = "66D7FF", danger = "6666FF" }
    for i = top, last do
      local row = lv.lines[i]
      local y = 100 + (i - top) * 36
      if row.time ~= "" then
        out[#out + 1] = string.format([[{\an7\pos(36,%d)\fs23\c&H7F8E9B&}%s]], y + 3, esc(row.time))
      end
      out[#out + 1] = string.format([[{\an7\pos(218,%d)\fs25\c&H%s&}%s]], y, pal[row.kind] or "FFFFFF", esc(row.msg))
    end
    if #lv.lines == 0 then
      out[#out + 1] = [[{\an7\pos(36,110)\fs30\c&HFFFFFF&}暂无运行日志]]
      out[#out + 1] = [[{\an7\pos(36,650)\fs28\c&H9CD7FF&}共 0 行]]
    else
      out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&H9CD7FF&}第 %d-%d 行 / 共 %d 行]], top, last, #lv.lines)
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}最新在前 · ↑↓ 滚动   L1/R1 翻页   Y 切换   A 刷新   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.playSettings then
    local out = {}
    local items = playback_settings_items()
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}播放设置]]
    for i, it in ipairs(items) do
      local y = 120 + (i - 1) * 52
      local sel = (i == state.playSettings.index)
      if sel then focus_bar(out, 28, y - 4, 960, 46) end
      local style = sel and ([[{\an7\pos(34,%d)\fs33\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. it[1]
      out[#out + 1] = string.format([[{\an7\pos(690,%d)\fs32\c&H%s&}%s]], y, sel and C(MODERN.focusFg) or C(MODERN.accent), it[2])
    end
  out[#out + 1] = [[{\an7\pos(36,510)\fs28\c&HCCCCCC&}更改后立即保存；画面/码率/解码在下次播放生效。]]
    out[#out + 1] = [[{\an7\pos(36,552)\fs28\c&HCCCCCC&}硬件解码需重启 Tern 才生效。]]
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择   ←→ 修改   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.settings then
    local out = {}
    local retro_theme = THEMES[settings.theme] ~= nil
    local items = {
      { "主题", THEME_NAMES[settings.theme] or tostring(settings.theme) },
      { "连接超时", tostring(settings.timeout) .. " 秒" },
      { "记忆可用线路", settings.goodlines and "开" or "关" },
      { "显示序号", settings.show_numbers and "开" or "关" },
        { "列表模式", settings.row_mode == "line" and "每条线路一行" or "每频道一行" },
        { "隐藏分组", hidden_count() > 0 and (tostring(hidden_count()) .. " 组") or "无" },
        { "启动时", START_MODE_NAMES[settings.start_mode] or settings.start_mode },
        { "频道名牌", settings.channel_banner and "开" or "关" },
        { "操作提示", HINT_MODE_NAMES[settings.play_hints] or "开" },
        { "音量显示", VOLUME_SCOPE_NAMES[settings.volume_scope] or "仅播放" },
        { "播放设置", "进入" },
        { "扫描线", retro_theme and (settings.scanlines and "开" or "关") or "仅复古主题" },
        { "启动画面", retro_theme and (settings.splash and "开" or "关") or "仅复古主题" },
      { "清除记忆线路", "执行" },
      { "查看运行日志", "执行" },
      { "恢复默认设置", "执行" },
    }
    local top = math.max(1, math.min(state.settings.index - SETTINGS_SHOW + 1, SETTINGS_COUNT - SETTINGS_SHOW + 1))
    local last = math.min(SETTINGS_COUNT, top + SETTINGS_SHOW - 1)
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}设置  %d-%d / %d]], top, last, SETTINGS_COUNT)
    for i = top, last do
      local it = items[i]
      local y = 84 + (i - top) * 42
      local sel = (i == state.settings.index)
      if sel then focus_bar(out, 28, y - 5, 960, 42) end
      local style = sel and ([[{\an7\pos(34,%d)\fs33\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. it[1]
      out[#out + 1] = string.format([[{\an7\pos(700,%d)\fs33\c&H%s&}%s]], y, sel and C(MODERN.focusFg) or C(MODERN.accent), it[2])
    end
    if state.settingsMsg then
      out[#out + 1] = string.format([[{\an7\pos(36,650)\fs30\c&HFFFF66&}%s]], esc(state.settingsMsg))
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择   ←→ 修改   A 执行   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.sourceAdd then
    local ad = state.sourceAdd
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}添加节目源]]
    out[#out + 1] = [[{\an7\pos(36,58)\fs28\c&H9CD7FF&}输入本地 .m3u/.m3u8/.txt 路径，或 http(s):// 链接]]
    chrome_rect(out, 36, 96, 952, 58, "140E08")
    chrome_frame(out, 36, 96, 952, 58, "5F4E2D", 2)
    local shown = ad.text ~= "" and ad.text or "（输入路径或链接）"
    local chars = utf8chars(shown)
    local function in_units(s)
      local u = 0
      for _, ch in ipairs(utf8chars(s)) do u = u + ((ch:byte() < 128) and 0.58 or 1.0) end
      return u
    end
    while #chars > 1 and in_units(table.concat(chars)) > 30 do table.remove(chars, 1) end
    out[#out + 1] = string.format([[{\an7\pos(56,112)\fs30\c&H%s&}%s]], ad.text ~= "" and "FFFFFF" or "7F8E9B", esc(table.concat(chars)))
    local x0, y0, kw, kh, gap = 56, 180, 84, 46, 8
    for r, row in ipairs(SOURCE_KB_ROWS) do
      for col, key in ipairs(row) do
        local ch = ad.shift and key:upper() or key
        local x = x0 + (col - 1) * (kw + gap)
        local y = y0 + (r - 1) * (kh + gap)
        local sel = (r == ad.row and col == ad.col)
        if sel then
          chrome_rect(out, x, y, kw, kh, C(MODERN.focusBg))
        else
          chrome_rect(out, x, y, kw, kh, C(MODERN.keyBg))
          chrome_frame(out, x, y, kw, kh, C(MODERN.keyBorder), 2)
        end
        local tcol = sel and C(MODERN.focusFg) or C(MODERN.fg)
        out[#out + 1] = string.format([[{\an5\pos(%d,%d)\fs28\b1\bord0\shad0\c&H%s&}%s]], x + math.floor(kw / 2), y + math.floor(kh / 2), tcol, esc(ch))
      end
    end
    if ad.error and ad.error ~= "" then out[#out + 1] = string.format([[{\an7\pos(36,496)\fs26\c&H6666FF&}%s]], esc(ad.error)) end
    if ad.msg and ad.msg ~= "" then
      out[#out + 1] = string.format([[{\an7\pos(36,532)\fs28\c&H9CD7FF&}%s]], esc(ad.msg))
    else
      out[#out + 1] = [[{\an7\pos(36,532)\fs26\c&HCCCCCC&}本地绝对路径或 http(s):// 链接；B 可取消下载。]]
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs26\c&HCCCCCC&}方向选择   A 输入   X 删除   Y 大小写   SELECT 清空   START 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.sourcePicker then
    local sp = state.sourcePicker
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}节目源]]
    local top = math.max(1, math.min(sp.top or 1, math.max(1, #sp.list - 12)))
    local last = math.min(#sp.list, top + 12)
    for i = top, last do
      local path = sp.list[i]
      local y = 110 + (i - top) * 36
      local sel = (i == sp.index)
      if sel then focus_bar(out, 28, y - 5, 960, 40) end
      local style = sel and ([[{\an7\pos(34,%d)\fs33\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      local suffix = (path == PLAYLIST) and "   ● 当前" or ""
      out[#out + 1] = string.format(style, y) .. esc(basename(path)) .. suffix
    end
    if sp.msg and sp.msg ~= "" then out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&HFFFF66&}%s]], esc(sp.msg)) end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择  L1/R1 翻页  A 切换  X 添加  Y 更新  B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.about then
    local out = {}
    local mpvver = nil; pcall(function() mpvver = mp.get_property("mpv-version") end)
    mpvver = tostring(mpvver or "mpv"):gsub("^mpv%s*", "")
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}关于 Tern TV]]
    out[#out + 1] = [[{\an7\pos(36,70)\fs30\c&H9CD7FF&}Tern TV — 单进程 mpv 电视界面（Phase 16）]]
    out[#out + 1] = string.format([[{\an7\pos(36,110)\fs28\c&HFFFFFF&}%s · Lua UI · 1024×768]], esc(mpvver))
    out[#out + 1] = string.format([[{\an7\pos(36,150)\fs28\c&HFFFFFF&}当前解码: %s]], esc(decoder_label()))
    out[#out + 1] = string.format([[{\an7\pos(36,190)\fs28\c&HFFFFFF&}请求设置: %s]], settings.hwdec and "硬件解码" or "软件解码")
    out[#out + 1] = [[{\an7\pos(36,236)\fs28\c&HFFFFFF&}数据目录: ]] .. esc(HOME)
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}A / B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.menu then
    local out = {}
    local items = { "节目源", "重新读取当前源", "设置", "关于", "退出" }
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}Tern TV 菜单]]
    for i, label in ipairs(items) do
      local y = 120 + (i - 1) * 52
      local sel = (i == state.menu.index)
      if sel then focus_bar(out, 28, y - 6, 960, 48) end
      local style = sel and ([[{\an7\pos(36,%d)\fs38\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(36,%d)\fs38\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. label
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择   A 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.tabPicker then
    local tp = state.tabPicker
    local out = {}
    local n = #tabs
    local show = 12
    local top = math.max(1, math.min(tp.top or 1, math.max(1, n - show + 1)))
    local last = math.min(n, top + show - 1)
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}选择分组  %d-%d / %d]], top, last, n)
    for i = top, last do
      local t = tabs[i]
      local y = 100 + (i - top) * 42
      local sel = (i == tp.index)
      if sel then focus_bar(out, 28, y - 5, 960, 44) end
      local style = sel and ([[{\an7\pos(34,%d)\fs33\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      local suffix = (t.id == state.tab) and "   ● 当前" or ""
      out[#out + 1] = string.format(style, y) .. esc(t.label or t.id) .. suffix
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择  L1/R1 翻页  A 跳转  B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.picker then
    local pr = state.picker.row
    local out = {}
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}线路选择 — %s]], esc(uth(pr.name or "", 20)))
    local top = math.max(1, math.min(state.picker.top or 1, math.max(1, #pr.lines - 13)))
    local last = math.min(#pr.lines, top + 13)
    for i = top, last do
      local ci = pr.lines[i]
      local ch = channels[ci]
      local y = 100 + (i - top) * 36
      local sel = (i == state.picker.index)
      if sel then focus_bar(out, 28, y - 5, 960, 40) end
      local style = sel and ([[{\an7\pos(34,%d)\fs30\b1\c&H]] .. C(MODERN.focusFg) .. [[&}]]) or [[{\an7\pos(34,%d)\fs30\c&HFFFFFF&}]]
      local tag = ((goodline_index(pr) == i) and "   ● 记忆" or "")
      out[#out + 1] = string.format(style, y) .. string.format("%d/%d   %s%s", i, #pr.lines, esc(uth(ch and ch.url or "", 70)), tag)
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs28\c&HCCCCCC&}↑↓ 选择  L1/R1 翻页  A 播放此线路  B 返回]]
    ov.data = themed_data(out)
    pcall(function() ov:update() end)
    return
  end
  local rows = currentRows()
  clamp_view(rows)
  local out = {}
  out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}Tern TV]]
  out[#out + 1] = string.format([[{\an9\pos(992,28)\fs27\c&H9CD7FF&}源: %s    %d 个频道    %d 行]], esc(sourceName), #channels, #allRows)
  out[#out + 1] = [[{\an7\pos(36,94)\fs28\c&H9CD7FF&}]] .. tab_strip()
  if #channels == 0 then
    if state.loadError then
      out[#out + 1] = string.format([[{\an7\pos(36,168)\fs36\b1\c&HFF9999&}%s]], esc(fit_text(state.loadError, 36, 930)))
      out[#out + 1] = [[{\an7\pos(36,238)\fs30\c&HFFFFFF&}按 A 下载推荐源，或按 X 添加链接]]
    else
      out[#out + 1] = [[{\an7\pos(36,170)\fs42\b1\c&HFFFFFF&}还没有节目源]]
      out[#out + 1] = [[{\an7\pos(36,244)\fs32\c&H9CD7FF&}按 A 下载推荐源，或按 X 添加链接]]
    end
  else
    local last = math.min(#rows, state.top + SHOW - 1)
    for i = state.top, last do
      local r = rows[i]
      local y = 132 + (i - state.top) * 36
      local sel = (i == state.row)
      local col = sel and C(MODERN.focusFg) or C(MODERN.fg)
      local wt = sel and "\\b1" or ""
      local badge = ""
      if r.count and r.count > 1 then badge = "  ▶" .. tostring(r.count) end
      if lib.isFavorite(r.key) then badge = badge .. "  ♦" end
      if state.lastKey and r.key == state.lastKey then badge = badge .. "  ●" end
      local tx = settings.show_numbers and 96 or 34
      local maxw = 650 - tx - measure_text(badge, 30)
      local name = esc(fit_text(r.name or r.key or "", 30, math.max(80, maxw)))
      if settings.show_numbers then
        out[#out + 1] = string.format([[{\an9\pos(84,%d)\fs30%s\c&H%s&}%d]], y, wt, col, i)
      end
      out[#out + 1] = string.format([[{\an7\pos(%d,%d)\fs30%s\c&H%s&}]], tx, y, wt, col) .. name .. badge
    end
    if #rows == 0 then
      out[#out + 1] = [[{\an7\pos(36,160)\fs30\c&HAAAAAA&}此标签没有频道]]
    end
    local selRow = rows[state.row]
    if selRow then
      local dy = 136
      local nameLines = wrap_text(selRow.name or selRow.key or "", 30, 304, 5)
      for _, nl in ipairs(nameLines) do
        out[#out + 1] = string.format([[{\an7\pos(690,%d)\fs30\b1\c&HFFFFFF&}%s]], dy, esc(nl))
        dy = dy + 34
      end
      dy = dy + 12
      local function detail(text, fs, color, gap, bold)
        out[#out + 1] = string.format([[{\an7\pos(690,%d)\fs%d%s\c&H%s&}%s]], dy, fs, bold and "\\b1" or "", color, text)
        dy = dy + (gap or 38)
      end
      detail("分组: " .. esc(fit_text(selRow.group or "未分组", 27, 250)), 27, "9CD7FF", 40)
      detail(string.format("线路: %d 条", tonumber(selRow.count) or 1), 27, "FFFFFF", 38)
      detail(string.format("序号: %d / %d", state.row, #rows), 27, "FFFFFF", 44)
      local gi = goodline_index(selRow)
      local li = gi or 1
      detail(string.format("首选线路: 第 %d / %d 条", li, tonumber(selRow.count) or 1), 27, "9CD7FF", 42)
      detail(gi and ("记忆线路: 第 " .. tostring(li) .. " 条") or "记忆线路: 无", 27, "9CD7FF", 40)
      detail("收藏: " .. (lib.isFavorite(selRow.key) and "是" or "否"), 27, "FFFFFF", 42)
      detail("按 A 播放", 28, "FFFFFF", 42, true)
      detail("Y 收藏   X 线路选单", 25, "CCCCCC", 36)
      detail("←→ 切换分组   SELECT 选组", 25, "CCCCCC", 36)
    end
  end
  if state.toast then
    out[#out + 1] = string.format([[{\an7\pos(36,680)\fs30\c&HFFFF66&}%s]], esc(state.toast))
  end
  if #channels == 0 then
    out[#out + 1] = [[{\an7\pos(36,716)\fs30\c&HCCCCCC&}A 下载推荐源   X 添加链接]]
  else
    local hint = "↑↓ 选择  A 播放  X 线路  Y 收藏  SELECT 分组  L1/R1 翻页  START 菜单"
    if measure_text(hint, 24) > 960 then hint = "↑↓ 选择  A 播放  X 线路  Y 收藏  SELECT 分组  START 菜单" end
    out[#out + 1] = string.format([[{\an7\pos(36,716)\fs24\c&HCCCCCC&}%s]], hint)
  end
  ov.data = themed_data(out)
  local ok, err = pcall(function() ov:update() end)
  if not ok then log("overlay update error: " .. tostring(err)) end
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

function play_help_text(st)
  -- UI-UX.md §5.3/§7: same hint set as modern, dropping from the end to fit.
  local groups = {
    { "↑↓", "换台" }, { "←→", "换线" }, { "A", state.paused and "继续" or "暂停" },
    { "Y", "收藏" }, { "B", "返回" }, { "SELECT", state.stats and "隐藏" or "信息" },
    { "L1/R1", "换台" }, { "X", "换线" }, { "L2/R2", "音量" },
  }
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
local function short_codec(v, map)
  local s = tostring(v or ""):match("^([%w_%-]+)") or ""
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
  local vc = short_codec(pstr("video-codec"), CODEC_SHORT)
  local hw = tostring(pstr("hwdec-current") or "no")
  local dec = (hw == "no" or hw == "" or hw == "nil") and "软解" or "硬解"
  d.codec = (vc ~= "") and (vc .. " · " .. dec) or "-"
  local vb = pnum("video-bitrate") or 0
  if vb <= 0 then vb = (pnum("packet-video-bitrate") or 0) * 1000 end
  d.vbr = fmt_bits(vb)
  local ac = short_codec(pstr("audio-codec"), AUDIO_SHORT)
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
  d.videoline = ((vc ~= "") and vc or "-") .. " " .. dec .. ((vbcompact ~= "-") and (" " .. vbcompact) or "")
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
  local x, y, w, h = 598, 24, 402, 326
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
end
function draw_modern_overlay()
  local T = U.T
  local out = {}
  local connecting_shown = state.connecting and state.connecting.visible
  if state.stats and state.loaded and not connecting_shown then
    local d = state.statsData or {}
    local x, y, w, h = 598, 24, 402, 326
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
  end
  if state.banner and settings.channel_banner then
    local bx, by, bw, bh = 24, 24, 400, 58
    U.box(out, bx, by, bw, bh, T.panel, T.line)
    U.text(out, bx + 18, by + 29, U.fit(ModernUI.display_name(state.banner.name or ""), 28, 236), 28, T.text, 4, true)
    U.text(out, bx + bw - 18, by + 29, string.format("线路 %d/%d", tonumber(state.banner.line) or 1, tonumber(state.banner.count) or 1), 24, T.accent, 6, false)
  end
  if connecting_shown then
    local c = state.connecting
    local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
    local count = tonumber(c.count) or 1
    local w, h = 620, 148
    local x, y = math.floor((1024 - w) / 2), 286
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, 512, y + 34, "正在连接 " .. U.fit(c.name or "", 30, 520), 30, T.text, 5, true)
    U.text(out, 512, y + 78, string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20), 26, T.dim, 5, false)
    local hints = { { "B", "取消" } }
    if count > 1 then hints[#hints + 1] = { "→", "换下一条线路" } end
    U.hints(out, x + 60, y + 118, w - 120, hints, true)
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
    else detail = "正在等待信号恢复" end
    U.text(out, 512, y + 78, detail, 26, T.dim, 5, false)
    local hints = { { "B", "返回" } }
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
  if state.playMsg then ModernUI.message_box(out, state.playMsg) end
  if state.help then
    local hints = {
      { "↑↓", "换台" }, { "←→", "换线" }, { "A", state.paused and "继续" or "暂停" },
      { "Y", "收藏" }, { "B", "返回" }, { "SELECT", state.stats and "隐藏" or "信息" },
      { "L1/R1", "换台" }, { "X", "换线" }, { "L2/R2", "音量" },
    }
    U.hints(out, 24, 732, 976, hints, false)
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
  if state.stats and state.loaded and not cshow then draw_play_stats(lines, st) end
  if state.banner and settings.channel_banner then
    local suffix = string.format("   线路 %d/%d", tonumber(state.banner.line) or 1, tonumber(state.banner.count) or 1)
    local full = ModernUI.display_name(state.banner.name or "")
    local n = 18
    while n > 1 and ass_text_units(uth(full, n), 28) + ass_text_units(suffix, 28) > 350 do n = n - 1 end
    local name = uth(full, n)
    local fs = 28
    local x, y, w, h = 24, 24, 400, 58
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs%d\b1\bord0\shad0\fn%s\c&H%s&}%s{\c&H%s&}%s]], x + 18, y + 14, fs, st.font, st.fg, esc(name), st.accent, esc(suffix))
  end
  if cshow then
    local count = tonumber(c.count) or 1
    local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
    local title = "正在连接 " .. uth(ModernUI.display_name(c.name or ""), 18)
    local detail = string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20)
    local kc = st.key or st.accent
    local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 取消", kc, st.fg)
    if count > 1 then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} 换下一条线路", kc, st.fg) end
    local w, h = 620, 148; local x = math.floor((W - w) / 2); local y = 286
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 34, st.font, st.fg, esc(title))
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 78, st.font, st.accent, esc(detail))
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 118, st.font, hint)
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
    else detail = "正在等待信号恢复" end
    local kc = st.key or st.accent
    local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回", kc, st.fg)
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
    lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s}{\c&H%s&}A{\c&H%s&} 继续    {\c&H%s&}B{\c&H%s&} 返回]], y + 78, st.font, kc, st.fg, kc, st.fg)
  end
  if state.help then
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
  if state.help and not state.stats then
    state.help = true; state.stats = true
    settings.play_hints = "on"; settings.play_info = "on"
    sample_play_stats()
  elseif state.stats then
    state.help = false; state.stats = false; state.statsData = nil
    settings.play_info = "off"; settings.play_hints = "off"
  else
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
  if not ok1 then log("set keepaspect failed: " .. tostring(e1)) end
  if not ok2 then log("set panscan failed: " .. tostring(e2)) end
  if not ok3 then log("set hls-bitrate failed: " .. tostring(e3)) end
  if not ok4 then log("set vd-lavc-skiploopfilter failed: " .. tostring(e4)) end
  log(string.format("playback options: aspect=%s bitrate=%s decode=%s failover=%s", tostring(settings.aspect), bitrate > 0 and tostring(bitrate) or "max", tostring(settings.decode), settings.auto_failover and "on" or "off"))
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
  state.playRow = nil; state.tried = nil; state.watchSeq = state.watchSeq + 1
  state.entryId = nil
  state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.banner = nil; state.playMsg = nil; state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.help = false; state.help_pending = false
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
  if not was_playing then state.stats = (settings.play_info == "on") end
  state.statsData = nil
  state.paused = false
  state.connectingSeq = state.connectingSeq + 1
  local cseq = state.connectingSeq
  state.connecting = { name = ModernUI.display_name(row.name or row.key or ""), tick = 0, seq = cseq, started = uptime_ms(), visible = false, li = li, count = #row.lines }
  state.zapPending = nil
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
end

local function play_row(row, idx, keepList, forcedLi)
  if not row then return end
  local listRow = row
  local logical = row
  if settings.row_mode == "line" and lib.logicalRow then
    logical = lib.logicalRow(allRows, row) or row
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
    li = li or goodline_index(logical) or 1
  end
  state.tried[li] = true
  state.lastKey = logical.key or row.key
  lib.pushRecent(logical.key or row.key)
  play_line(logical, li)
end

local function play_selected()
  local rows = currentRows(); local r = rows[state.row]
  if r then play_row(r, state.row) end
end

local function maybe_auto_start()
  if not state.auto_start then return end
  if state.playing or state.splash or state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.tabPicker or state.sourceAdd then return end
  state.auto_start = false
  local rows = currentRows()
  if #rows > 0 then
    log("auto-start last channel: " .. tostring(rows[state.row] and rows[state.row].name or ""))
    arm_play_help()
    play_selected()
  end
end

local function finish_stop()
  if not state.playing and not state.stopping then return end
  state.playing = false; state.stopping = false; state.loaded = false
  state.playRow = nil; state.tried = nil; state.entryId = nil
  state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
  state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
  state.zapSeq = state.zapSeq + 1; state.zapPending = nil; state.zapBurst = false
  state.banner = nil; state.playMsg = nil
  state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.help = false; state.help_pending = false
  state.playList = nil; state.playListIndex = nil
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
    state.bench_stop = uptime_ms()
    state.banner = nil; state.playMsg = nil
    state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
    state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
    state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
    state.zapSeq = state.zapSeq + 1; state.zapPending = nil
    state.help = false; state.help_pending = false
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
  local now = uptime_ms()
  state.row = idx
  state.playListIndex = idx
  if not state.playList then clamp_view(rows) end
  -- UI-UX.md §4 fast zapping: first press loads at once; further presses in
  -- the same 0.5 s burst only update the name and load the last one.
  if state.zapBurst and (now - state.zapAt) <= 500 then
    local r = rows[idx]
    state.zapPending = { idx = idx, row = r }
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
    return
  end
  state.zapAt = now
  state.zapBurst = true
  state.zapSeq = state.zapSeq + 1
  local zseq = state.zapSeq
  state.zapPending = nil
  play_row(rows[idx], idx, state.playList ~= nil)
  mp.add_timeout(0.5, function()
    if state.zapSeq == zseq then
      state.zapBurst = false
      if state.playing and not state.stopping and state.zapPending then
        local p = state.zapPending; state.zapPending = nil
        local rows2 = state.playList or currentRows()
        local target = rows2[p.idx] or p.row
        if target then play_row(target, p.idx, state.playList ~= nil) end
      end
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
  idx = idx or 1
  local show = (settings.theme == "modern") and 13 or 12
  local top = math.max(1, math.min(idx - math.floor(show / 2), math.max(1, count - show + 1)))
  state.picker = { row = logical, sourceRow = r, index = idx, top = top }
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
  elseif k == "c" or k == "ENTER" then
    local li = p.index; local row = p.sourceRow or p.row
    state.picker = nil
    arm_play_help()
    play_row(row, state.row, false, li)
  elseif k == "x" or k == "q" or k == "p" then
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
  if k == "x" or k == "q" then stop_playback(); return true end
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

function play_settings_key(k)
  local ps = state.playSettings
  if k == "UP" then ps.index = ((ps.index - 2) % #playback_settings_items()) + 1; render(); return end
  if k == "DOWN" then ps.index = (ps.index % #playback_settings_items()) + 1; render(); return end
  if k == "x" or k == "q" or k == "z" then state.playSettings = nil; render(); return end
  if k == "LEFT" or k == "RIGHT" then
    local dir = (k == "RIGHT") and 1 or -1
    if ps.index == 1 then
      settings.auto_failover = not settings.auto_failover
    elseif ps.index == 2 then
      local idx = 1
      for i, v in ipairs(ASPECT_ORDER) do if v == settings.aspect then idx = i; break end end
      idx = ((idx - 1 + dir) % #ASPECT_ORDER) + 1
      settings.aspect = ASPECT_ORDER[idx]
    elseif ps.index == 3 then
      local idx = 1
      for i, v in ipairs(BITRATE_ORDER) do if v == settings.bitrate then idx = i; break end end
      idx = ((idx - 1 + dir) % #BITRATE_ORDER) + 1
      settings.bitrate = BITRATE_ORDER[idx]
    elseif ps.index == 4 then
      local idx = 1
      for i, v in ipairs(DECODE_ORDER) do if v == settings.decode then idx = i; break end end
      idx = ((idx - 1 + dir) % #DECODE_ORDER) + 1
      settings.decode = DECODE_ORDER[idx]
    elseif ps.index == 5 then
      settings.play_info = (settings.play_info == "on") and "off" or "on"
    elseif ps.index == 6 then
      settings.hwdec = not settings.hwdec
      log("hardware decode setting: " .. (settings.hwdec and "on" or "off") .. " (restart required)")
    end
    save_settings(); apply_playback_options(); log("playback setting changed"); render(); return
  end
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
      local names = group_names()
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
        settings.theme = "modern"; settings.timeout = 20; settings.goodlines = true; settings.show_numbers = true; settings.row_mode = "channel"; settings.scanlines = false; settings.splash = true
        settings.hide_groups = ""; settings.start_mode = "resume"; settings.channel_banner = true; settings.play_hints = "on"; settings.volume_scope = "play"
        settings.auto_failover = true; settings.aspect = "keep"; settings.bitrate = 0; settings.decode = "quality"; settings.play_info = "off"; settings.hwdec = false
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

local function menu_key(k)
  local m = state.menu
  if k == "UP" then m.index = ((m.index - 2) % #MENU_ITEMS) + 1; render(); return end
  if k == "DOWN" then m.index = (m.index % #MENU_ITEMS) + 1; render(); return end
  if k == "c" or k == "ENTER" then
    if m.index == 1 then
      state.sourcePicker = { index = 1, top = 1, list = list_sources() }; render()
    elseif m.index == 2 then
      state.menu = nil
      if refresh_current_source() then toast_render("已重新读取当前源（" .. #channels .. " 个频道）") else toast_render("重新读取失败：无法读取节目源") end
    elseif m.index == 3 then
      new_settings_state("play"); render()
    elseif m.index == 4 then
      state.about = true; render()
    elseif m.index == 5 then
      state.confirm = { title = "退出 Tern TV？", text = "", cancel_label = "继续看", ok_label = "退出", index = 1, on_ok = function() log("quit from menu"); save_settings(); mp.command("quit") end }
      render()
    end
    return
  end
  if k == "x" or k == "q" then state.menu = nil; render() end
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
  sp.busy = true; sp.cancelRequested = false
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
    sp.busy = false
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
  if state.playSettings then play_settings_key(k); return end
  if state.sourceAdd then source_add_key(k); return end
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
  elseif k == "c" or k == "ENTER" then arm_play_help(); play_selected()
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
  state.connecting = nil; state.connectingSeq = state.connectingSeq + 1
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
  state.buffering = false; state.bufferSeq = state.bufferSeq + 1
  log("playback-restart")
  local r = state.playRow
  if r then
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
    mp.add_timeout(BUFFER_SWITCH_SECONDS, function()
      if state.playing and not state.stopping and state.loaded and state.buffering and state.bufferSeq == bseq and state.watchSeq == seq then
        log("buffer timeout after " .. tostring(BUFFER_SWITCH_SECONDS) .. "s; trying next line")
        state.buffering = false; state.bufferSeq = state.bufferSeq + 1
        try_next_line("stall")
      end
    end)
  elseif state.buffering then
    state.buffering = false; state.bufferingVisible = false; state.bufferStarted = nil; state.bufferSeq = state.bufferSeq + 1
    log("buffer recovered")
    draw_play_overlay()
  end
end)

mp.register_event("end-file", function(e)
  local reason = tostring(e.reason or "")
  log("end-file reason=" .. reason .. " error=" .. tostring(e.error or ""))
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
log("Tern TV Phase 1 start — source=" .. PLAYLIST .. " channels=" .. #channels .. " rows=" .. #allRows .. " tabs=" .. #tabs .. " timeout=" .. tostring(settings.timeout) .. " theme=" .. tostring(settings.theme))
local splash_ms = tonumber(os.getenv("TERN_SPLASH_MS")) or 250
if settings.splash and settings.theme ~= "modern" and settings.theme ~= "mono" then
  state.splash = true
  mp.add_timeout(splash_ms / 1000, function()
    if state.splash then state.splash = false; if not state.playing then render() end; maybe_auto_start() end
  end)
end
state.auto_start = (settings.start_mode == "auto")
local boot_render_t0 = uptime_ms()
render()
log(string.format("[bench] startup: %d ms since script load; render %d ms", uptime_ms() - BOOT_UPTIME_MS, uptime_ms() - boot_render_t0))
if settings.start_mode == "auto" then mp.add_timeout(0.35, maybe_auto_start) end
log(string.format("[bench] startup: %d ms since script load; render %d ms", uptime_ms() - BOOT_UPTIME_MS, uptime_ms() - boot_render_t0))
