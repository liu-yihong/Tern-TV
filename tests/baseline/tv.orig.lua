-- Tern TV — Phase 1 foundation (mpv-hosted Lua UI, stock mpv 0.34, software decode).
-- State machine: idle list (ASS overlay) → loadfile → playback (overlay removed) → stop → list again.
-- Not yet: settings screen, line picker, dialogs, retro themes, source switching, hwdec.
local HOME = os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv"
local PLAYLIST = os.getenv("TERN_PLAYLIST") or "/storage/roms/TV/guovin2.m3u"
local W, H = 1024, 768
local SHOW = 15
package.path = HOME .. "/src/?.lua;" .. package.path

local function log(s)
  local f = io.open(HOME .. "/tern.log", "a")
  if f then f:write(os.date("%m-%d %H:%M:%S ") .. tostring(s) .. "\n"); f:close() end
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

local Data = require("data")
local Library = require("library")
local data = Data.new({ log = log, getCwd = function() return HOME end, CACHE_VERSION = 1, SKIP_GROUP_MARK = "更新时间" })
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

local sf = { name = sourceName, file = PLAYLIST, real = PLAYLIST }
local channels = data.loadCache(sf)
if not channels then
  local f = io.open(PLAYLIST, "r")
  if f then
    local content = f:read("*a"); f:close()
    channels = data.parsePlaylist(content or "")
    data.saveCache(sf, channels)
    log("loaded playlist " .. PLAYLIST .. " (" .. #channels .. " channels)")
  else
    channels = {}
    log("playlist not found: " .. PLAYLIST)
  end
end
channels = channels or {}
local allRows = lib.buildRows(channels, false)
local tabs = lib.tabs(allRows)
local state = { tab = tabs[3] and tabs[3].id or (tabs[1] and tabs[1].id), row = 1, top = 1,
  playing = false, stopping = false, playRow = nil, lineIdx = 1, toast = nil, toastSeq = 0,
  picker = nil, tried = nil, loaded = false, watchSeq = 0,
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
local THEMES = {
  dos386 = { font = "Unifont", scale = 0.68, bg = "AA0000", fg = "FFFFFF", accent = "FFFF00", highlight = "00FFFF", warn = "00FFFF", dim = "AAAAAA", dim2 = "AAAAAA", danger = "FF5555" },
  amber = { font = "Unifont", scale = 0.68, bg = "000912", fg = "40C8FF", accent = "00B0FF", highlight = "A0F0FF", warn = "40C8FF", dim = "40C8FF", dim2 = "40C8FF", danger = "0080FF" },
  green = { font = "Unifont", scale = 0.68, bg = "001200", fg = "A0FFA0", accent = "55FF55", highlight = "A0FFA0", warn = "55FF55", dim = "55FF55", dim2 = "55FF55", danger = "55FF55" },
  mono = { font = "Unifont", scale = 0.75, bg = "FFFFFF", fg = "000000", accent = "000000", highlight = "000000", warn = "000000", dim = "404040", dim2 = "404040", danger = "000000" },
}
local CMAP_KEYS = { ["FFFFFF"] = "fg", ["9CD7FF"] = "accent", ["00FFFF"] = "highlight", ["FFFF66"] = "warn", ["CCCCCC"] = "dim", ["AAAAAA"] = "dim2", ["FF9999"] = "danger" }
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
local START_MODE_NAMES = { resume = "回到上次频道", auto = "直接播放上次频道", first = "从第一个频道" }
local VOLUME_SCOPE_ORDER = { "play", "both" }
local VOLUME_SCOPE_NAMES = { play = "仅播放", both = "播放和列表" }
local HINT_MODE_ORDER = { "on", "off" }
local HINT_MODE_NAMES = { on = "开", off = "关" }
local ASPECT_ORDER = { "keep", "panscan", "stretch" }
local ASPECT_NAMES = { keep = "原始(黑边)", panscan = "填满裁切", stretch = "拉伸" }
local BITRATE_ORDER = { 1000000, 2500000, 5000000, 0 }
local BITRATE_NAMES = { [1000000] = "省流 1M", [2500000] = "标准 2.5M", [5000000] = "高 5M", [0] = "最高" }
local DECODE_ORDER = { "quality", "smooth" }
local DECODE_NAMES = { quality = "画质优先", smooth = "流畅优先" }
local SOURCE_KB_ROWS = {
  { "a", "b", "c", "d", "e", "f", "g", "h", "i", "j" },
  { "k", "l", "m", "n", "o", "p", "q", "r", "s", "t" },
  { "u", "v", "w", "x", "y", "z", "0", "1", "2", "3" },
  { "4", "5", "6", "7", "8", "9", ".", "/", ":", "_" },
  { "-", "?", "=", "&", "%", "+", "@", "#", "~", "," },
}

local function playback_settings_items()
  return {
    { "自动换线", settings.auto_failover and "开" or "关" },
    { "画面比例", ASPECT_NAMES[settings.aspect] or "原始(黑边)" },
    { "清晰度上限", BITRATE_NAMES[tonumber(settings.bitrate) or 0] or "最高" },
    { "解码策略", DECODE_NAMES[settings.decode] or "画质优先" },
    { "播放信息", settings.play_info == "on" and "开" or "关" },
    { "硬件解码(实验)", settings.hwdec and "开(重启)" or "关" },
  }
end
local function hidden_set()
  local out = {}
  for g in tostring(settings.hide_groups or ""):gmatch("[^|]+") do out[g] = true end
  return out
end
local function hidden_count()
  local n = 0; for _ in tostring(settings.hide_groups or ""):gmatch("[^|]+") do n = n + 1 end; return n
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
  local f = io.open(SETTINGS_PATH, "w"); if not f then return end
  f:write("theme=" .. tostring(settings.theme) .. "\n")
  f:write("timeout=" .. tostring(settings.timeout) .. "\n")
  f:write("goodlines=" .. (settings.goodlines and "1" or "0") .. "\n")
  f:write("show_numbers=" .. (settings.show_numbers and "1" or "0") .. "\n")
  f:write("row_mode=" .. tostring(settings.row_mode) .. "\n")
  f:write("scanlines=" .. (settings.scanlines and "1" or "0") .. "\n")
  f:write("splash=" .. (settings.splash and "1" or "0") .. "\n")
  f:write("hide_groups=" .. tostring(settings.hide_groups or "") .. "\n")
  f:write("start_mode=" .. tostring(settings.start_mode or "resume") .. "\n")
  f:write("channel_banner=" .. (settings.channel_banner and "1" or "0") .. "\n")
  f:write("play_hints=" .. tostring(settings.play_hints or "on") .. "\n")
  f:write("volume_scope=" .. tostring(settings.volume_scope or "play") .. "\n")
  f:write("auto_failover=" .. (settings.auto_failover and "1" or "0") .. "\n")
  f:write("aspect=" .. tostring(settings.aspect or "keep") .. "\n")
  f:write("bitrate=" .. tostring(settings.bitrate or 0) .. "\n")
  f:write("decode=" .. tostring(settings.decode or "quality") .. "\n")
  f:write("play_info=" .. tostring(settings.play_info or "off") .. "\n")
  f:write("hwdec=" .. (settings.hwdec and "1" or "0") .. "\n")
  f:write("volume=" .. tostring(settings.volume) .. "\n")
  f:write("source=" .. tostring(settings.source or "") .. "\n")
  f:close()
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
  local modal = state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.logView or state.playSettings or state.sourceAdd
  if modal then
    chrome_rect(shapes, 14, 8, 996, 748, "140E08")
    chrome_rect(shapes, 14, 8, 996, 50, "362A12")
    chrome_frame(shapes, 14, 8, 996, 748, "5F4E2D", 2)
    chrome_rect(shapes, 14, 58, 996, 1, "52441C")
  else
    chrome_rect(shapes, 22, 8, 980, 60, "362A12")
    chrome_frame(shapes, 22, 8, 980, 60, "5F4E2D", 2)
    chrome_rect(shapes, 22, 68, 980, 1, "52441C")
    chrome_rect(shapes, 22, 123, 648, 575, "140E08")
    chrome_frame(shapes, 22, 123, 648, 575, "5F4E2D", 2)
    chrome_rect(shapes, 674, 123, 344, 575, "140E08")
    chrome_frame(shapes, 674, 123, 344, 575, "5F4E2D", 2)
    if state.row >= state.top and state.row < state.top + SHOW then
      local sy = 132 + (state.row - state.top) * 36
      chrome_rect(shapes, 27, sy - 3, 638, 34, "3A300F")
    end
    chrome_rect(shapes, 22, 701, 996, 1, "5F4E2D")
  end
  local final = {}
  for i = 1, #shapes do final[#final + 1] = shapes[i] end
  for i = 1, #out do final[#final + 1] = out[i] end
  return final
end

local function themed_data(out)
  local th = THEMES[settings.theme]
  if not th then
    out = modern_chrome(out)
    return table.concat(out, "\n")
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
  local f = io.open(GOOD_PATH, "w"); if not f then return end
  for k, u in pairs(goodlines) do f:write(k .. "\t" .. u .. "\n") end
  f:close()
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
  local p = io.popen("ls -1 /storage/roms/TV/*.m3u 2>/dev/null")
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
  local f = io.open(path, "r"); if not f then return false end
  local content = f:read("*a"); f:close()
  sourceName = basename(path); PLAYLIST = path
  local nsf = { name = sourceName, file = path, real = path }
  local c = nil
  if not force then c = data.loadCache(nsf) end
  if not c then
    c = data.parsePlaylist(content or "")
    data.saveCache(nsf, c)
    log("loaded playlist " .. path .. " (" .. #c .. " channels)")
  end
  channels = c or {}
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
  local maxtop = math.max(1, n - SHOW + 1)
  if state.top < 1 then state.top = 1 elseif state.top > maxtop then state.top = maxtop end
  if state.row < state.top then state.top = state.row
  elseif state.row > state.top + SHOW - 1 then state.top = state.row - SHOW + 1 end
end

local function resume_apply()
  local f = io.open(HOME .. "/resume.txt", "r"); if not f then return end
  local url = (f:read("*a") or ""):match("[^\r\n]+"); f:close()
  if not url or url == "" then return end
  local idx
  for i, c in ipairs(channels) do if c.url == url then idx = i; break end end
  if not idx then log("resume URL not found in current source"); return end
  local row = lib.rowAtChannel(allRows, idx)
  if not row then log("resume row not found"); return end
  local hasTab = false
  for _, t in ipairs(tabs) do if t.id == row.group then hasTab = true; break end end
  if not hasTab then log("resume tab not found: " .. tostring(row.group)); return end
  state.tab = row.group
  local rows = currentRows()
  state.row = 1; state.top = 1; state.lineIdx = 1
  for i, r in ipairs(rows) do if r.first == row.first and r.last == row.last then state.row = i; break end end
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
    if i == idx then label = [[{\c&H00FFFF&\b1}]] .. label .. [[{\c&H9CD7FF&\b0}]]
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

local function draw_bitmap_list()
  if not Bitmap then return false end
  local ok, err = pcall(function()
    local rows = currentRows(); clamp_view(rows)
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    c:fill(0, 0, 512, 26, "panel2")
    c:frame(0, 0, 512, 26, "frame")
    c:text(4, 5, "Tern TV", "title")
    local tn = THEME_NAMES[settings.theme] or tostring(settings.theme)
    c:text(508 - c:width(tn), 5, tn, "accent")
    c:text(66, 5, "│", "dim")
    c:text(88, 5, string.format("源: %s   %d 个频道   %d 行", fit(sourceName, 80), #channels, #allRows), "text")
    local idx = 1
    for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
    if #tabs > 0 then
      local first = math.max(1, idx - 2); local last = math.min(#tabs, idx + 2)
      local x = 4
      if first > 1 then c:text(x, 30, "<", "accent"); x = x + c:width("<") + 8 end
      for i = first, last do
        local lab = fit(tabs[i].label, 140)
        if i == idx then
          c:fill(x - 2, 27, c:width(lab) + 4, 20, "focusBg")
          c:text(x, 30, lab, "focusFg")
        else
          c:text(x, 30, lab, "accent")
        end
        x = x + c:width(lab) + 10
      end
      if last < #tabs then c:text(x, 30, ">", "accent") end
    end
    c:fill(4, 49, 504, 1, "dim")
    c:frame(2, 52, 310, 300, "frame")
    c:frame(316, 52, 194, 300, "frame")
    if #channels == 0 then
      c:text(8, 64, "未找到直播源。请把 .m3u 放到 /storage/roms/TV/", "danger")
    elseif #rows == 0 then
      c:text(8, 64, "此标签没有频道", "dim")
    else
      local last = math.min(#rows, state.top + SHOW - 1)
      for i = state.top, last do
        local r = rows[i]
        local y = 57 + (i - state.top) * 19
        local sel = (i == state.row)
        if sel then c:fill(3, y - 1, 308, 18, "focusBg") end
        local fg = sel and "focusFg" or "text"
        local badge = ""
        if r.count and r.count > 1 then badge = " ►" .. tostring(r.count) end
        if lib.isFavorite(r.key) then badge = badge .. " ♦" end
        local bw = c:width(badge)
        local tx = settings.show_numbers and 46 or 6
        local name = fit(r.name or r.key or "", 300 - tx - bw)
        if settings.show_numbers then
          local ns = tostring(i)
          c:text(38 - c:width(ns), y, ns, fg)
        end
        c:text(tx, y, name, fg)
        if badge ~= "" then c:text(306 - bw, y, badge, sel and "focusFg" or "accent") end
      end
      local r = rows[state.row]
      if r then
        c:text(324, 58, fit(r.name or r.key or "", 176), "title")
        c:text(324, 86, "分组: " .. fit(r.group or "未分组", 130), "text")
        c:text(324, 108, "线路: " .. tostring(tonumber(r.count) or 1) .. " 条", "text")
        c:text(324, 130, string.format("序号: %d / %d", state.row, #rows), "text")
        c:fill(324, 154, 178, 1, "dim")
        local gi = goodline_index(r)
        local li = gi or 1
        c:text(324, 162, string.format("首选线路: 第 %d / %d 条", li, tonumber(r.count) or 1), "accent")
        c:text(324, 184, "按 A 播放", "dim")
        c:text(324, 206, gi and "● 记忆线路" or "未记忆线路", gi and "warn" or "dim")
        c:text(324, 228, "收藏: " .. (lib.isFavorite(r.key) and "是" or "否"), "text")
        c:text(324, 250, "线路地址:", "accent")
        local ci = r.lines[li]
        local ch = channels[ci]
        c:text(324, 268, fit(ch and ch.url or "-", 178), "text")
        c:text(324, 290, "Y 收藏   X 线路选单", "dim")
      end
    end
    c:fill(0, 364, 512, 20, "panel2")
    c:frame(0, 364, 512, 20, "frame")
    if state.toast then
      c:text(4, 367, fit(state.toast, 504), "warn")
    else
      local hint = "↑↓ 选择   A 播放   X 线路   Y 收藏   ←→ 分组   L1/R1 翻页   START 菜单"
      if c:width(hint) > 504 then hint = "↑↓ 选择   A 播放   X 线路   Y 收藏   ←→ 分组   START 菜单" end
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

local function draw_bitmap_modal()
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
      shell("确认", "←→ 选择   A 确定   B 取消")
      c:text(16, 44, fit(cf.text, 480), "text")
      button(30, 80, 90, "取消", cf.index == 1)
      button(140, 80, 90, "确定", cf.index == 2)
    elseif state.fail then
      local f = state.fail
      shell("播放失败", "←→ 选择   A 确定   B 返回")
      c:text(16, 42, fit(f.msg, 480), "text")
      if f.row then
        c:text(16, 64, "频道: " .. fit(f.row.name or "", 100) .. "   (" .. tostring(tonumber(f.row.count) or 0) .. " 条线路)", "accent")
      end
      button(30, 100, 80, "重试", f.index == 1)
      button(130, 100, 80, "返回", f.index == 2)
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
      local top = math.max(1, math.min(state.settings.index - SETTINGS_SHOW + 1, SETTINGS_COUNT - SETTINGS_SHOW + 1))
      local last = math.min(SETTINGS_COUNT, top + SETTINGS_SHOW - 1)
      local title = string.format("设置  %d-%d / %d", top, last, SETTINGS_COUNT)
      shell(title, "↑↓ 选择   ←→ 修改   A 执行   B 返回")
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
        { "扫描线", settings.scanlines and "开" or "关" },
        { "启动画面", settings.splash and "开" or "关" },
        { "清除记忆线路", "执行" },
        { "查看运行日志", "执行" },
        { "恢复默认设置", "执行" },
      }
      for i = top, last do
        local it = items[i]
        local y = 38 + (i - top) * 22
        local sel = (i == state.settings.index)
        if sel then c:fill(10, y - 2, 492, 18, "focusBg") end
        c:text(16, y, it[1], sel and "focusFg" or "text")
        c:text(504 - c:width(it[2]), y, it[2], sel and "focusFg" or "accent")
      end
      if state.settingsMsg then c:text(16, 326, fit(state.settingsMsg, 480), "warn") end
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
      c:text(16, 256, "本地绝对路径 .m3u，或 http(s):// 链接", "dim")
      if ad.shift then c:text(504 - c:width("大写"), 256, "大写", "accent") end
      if ad.error and ad.error ~= "" then c:text(16, 284, fit(ad.error, 480), "warn") end
    elseif state.sourcePicker then
      local sp = state.sourcePicker
      shell("节目源", "↑↓ 选择  A 切换  X 添加  Y 更新  B 返回")
      for i, path in ipairs(sp.list) do
        local y = 42 + (i - 1) * 24
        local sel = (i == sp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = fit(basename(path), 260) .. ((path == PLAYLIST) and "   ● 当前" or "")
        c:text(16, y, fit(label, 478), sel and "focusFg" or "text")
      end
      if sp.msg and sp.msg ~= "" then c:text(16, 328, fit(sp.msg, 478), "warn") end
    elseif state.about then
      shell("关于 Tern TV", "A / B 返回")
      c:text(16, 44, fit("Tern TV — 单进程 mpv 电视界面", 480), "accent")
      c:text(16, 68, "mpv 0.34 · Lua UI · 软件解码 · 1024×768", "text")
      c:text(16, 92, "数据目录: " .. fit(HOME, 360), "text")
    elseif state.menu then
      shell("Tern TV 菜单", "↑↓ 选择   A 确定   B 返回")
      local items = { "节目源", "刷新当前源", "设置", "关于", "退出" }
      for i, label in ipairs(items) do
        local y = 44 + (i - 1) * 34
        local sel = (i == state.menu.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        c:text(28, y, label, sel and "focusFg" or "text")
      end
    elseif state.picker then
      local pr = state.picker.row
      shell("线路选择 — " .. fit(pr.name or "", 60), "A 播放   B 返回   ↑↓ 选择线路")
      local gi = goodline_index(pr)
      for i, ci in ipairs(pr.lines) do
        local ch = channels[ci]
        local y = 38 + (i - 1) * 24
        local sel = (i == state.picker.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local text = string.format("%d/%d   %s%s", i, #pr.lines, fit(ch and ch.url or "", 380), (gi == i) and "  ● 记忆" or "")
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

local function draw_bitmap_splash()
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
    local sub = "正在加载直播源..."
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
    if (state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups or state.logView or state.playSettings or state.sourceAdd) then
      if draw_bitmap_modal() then return end
    elseif draw_bitmap_list() then
      return
    end
  end
  bitmap_remove()
  if state.confirm then
    local cf = state.confirm
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}确认]]
    out[#out + 1] = string.format([[{\an7\pos(36,90)\fs35\c&HFFFFFF&}%s]], esc(cf.text))
    out[#out + 1] = string.format([[{\an7\pos(60,190)\fs35\c&H%s&\b%s}取消]], cf.index == 1 and "00FFFF" or "FFFFFF", cf.index == 1 and "1" or "0")
    out[#out + 1] = string.format([[{\an7\pos(420,190)\fs35\c&H%s&\b%s}确定]], cf.index == 2 and "00FFFF" or "FFFFFF", cf.index == 2 and "1" or "0")
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}{\fnUnifont}←→{\fnLiberation Sans} 选择   A 确定   B 取消]]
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
    out[#out + 1] = string.format([[{\an7\pos(60,230)\fs35\c&H%s&\b%s}重试]], f.index == 1 and "00FFFF" or "FFFFFF", f.index == 1 and "1" or "0")
    out[#out + 1] = string.format([[{\an7\pos(420,230)\fs35\c&H%s&\b%s}返回]], f.index == 2 and "00FFFF" or "FFFFFF", f.index == 2 and "1" or "0")
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}{\fnUnifont}←→{\fnLiberation Sans} 选择   A 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.groups then
    local grp = state.groups
    local hs = hidden_set()
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}隐藏分组]]
    out[#out + 1] = [[{\an7\pos(36,58)\fs28\c&H9CD7FF&}↑↓ 选择   A 隐藏/显示   B 返回]]
    local top = grp.top or 1
    local last = math.min(#grp.list, top + 11)
    for i = top, last do
      local y = 100 + (i - top) * 40
      local sel = (i == grp.index)
      local style = sel and [[{\an7\pos(34,%d)\fs30\b1\c&H00FFFF&}]] or [[{\an7\pos(34,%d)\fs30\c&HFFFFFF&}]]
      local mark = hs[grp.list[i]] and "[x]" or "[ ]"
      out[#out + 1] = string.format(style, y) .. esc(mark .. " " .. tostring(grp.list[i]))
    end
    out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&H9CD7FF&}已隐藏 %d / %d 组]], hidden_count(), #grp.list)
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   A 隐藏/显示   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.logView then
    local lv = state.logView
    local out = {}
    local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}运行日志 · %s]], sourceLabel)
    out[#out + 1] = [[{\an7\pos(36,58)\fs25\c&H9CD7FF&}最新在前 · ↑↓ 滚动   L1/R1 翻页   Y 切换   A 刷新   B 返回]]
    local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - LOG_ROWS + 1)))
    local last = math.min(#lv.lines, top + LOG_ROWS - 1)
    local pal = { normal = "FFFFFF", play = "9CD7FF", ui = "CCCCCC", bench = "83949E", warn = "66D7FF", danger = "6666FF" }
    for i = top, last do
      local row = lv.lines[i]
      local y = 100 + (i - top) * 36
      if row.time ~= "" then
        out[#out + 1] = string.format([[{\an7\pos(36,%d)\fs20\c&H7F8E9B&}%s]], y + 3, esc(row.time))
      end
      out[#out + 1] = string.format([[{\an7\pos(218,%d)\fs22\c&H%s&}%s]], y, pal[row.kind] or "FFFFFF", esc(row.msg))
    end
    if #lv.lines == 0 then
      out[#out + 1] = [[{\an7\pos(36,110)\fs30\c&HFFFFFF&}暂无运行日志]]
      out[#out + 1] = [[{\an7\pos(36,650)\fs28\c&H9CD7FF&}共 0 行]]
    else
      out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&H9CD7FF&}第 %d-%d 行 / 共 %d 行]], top, last, #lv.lines)
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 滚动   L1/R1 翻页   Y 切换   A 刷新   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.playSettings then
    local out = {}
    local items = playback_settings_items()
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}播放设置]]
    out[#out + 1] = [[{\an7\pos(36,58)\fs28\c&H9CD7FF&}↑↓ 选择   ←→ 修改   B 返回]]
    for i, it in ipairs(items) do
      local y = 120 + (i - 1) * 52
      local sel = (i == state.playSettings.index)
      local style = sel and [[{\an7\pos(34,%d)\fs33\b1\c&H00FFFF&}]] or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. it[1]
      out[#out + 1] = string.format([[{\an7\pos(690,%d)\fs32\c&H9CD7FF&}%s]], y, it[2])
    end
    out[#out + 1] = [[{\an7\pos(36,520)\fs26\c&HCCCCCC&}更改后立即保存；画面/清晰度/解码在下次播放生效。]]
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   ←→ 修改   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.settings then
    local out = {}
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
        { "扫描线", settings.scanlines and "开" or "关" },
        { "启动画面", settings.splash and "开" or "关" },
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
      local style = sel and [[{\an7\pos(34,%d)\fs33\b1\c&H00FFFF&}]] or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. it[1]
      out[#out + 1] = string.format([[{\an7\pos(700,%d)\fs33\c&H9CD7FF&}%s]], y, it[2])
    end
    if state.settingsMsg then
      out[#out + 1] = string.format([[{\an7\pos(36,650)\fs30\c&HFFFF66&}%s]], esc(state.settingsMsg))
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   {\fnUnifont}←→{\fnLiberation Sans} 修改   A 执行   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.sourceAdd then
    local ad = state.sourceAdd
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}添加节目源]]
    out[#out + 1] = [[{\an7\pos(36,58)\fs26\c&H9CD7FF&}输入本地 .m3u 路径，或 http(s):// 链接]]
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
          chrome_rect(out, x, y, kw, kh, "00FFFF")
        else
          chrome_rect(out, x, y, kw, kh, "1B2A31")
          chrome_frame(out, x, y, kw, kh, "3A4E5C", 2)
        end
        local tcol = sel and "140E08" or "FFFFFF"
        out[#out + 1] = string.format([[{\an5\pos(%d,%d)\fs28\b1\bord0\shad0\fnLiberation Sans\c&H%s&}%s]], x + math.floor(kw / 2), y + math.floor(kh / 2), tcol, esc(ch))
      end
    end
    if ad.error and ad.error ~= "" then out[#out + 1] = string.format([[{\an7\pos(36,496)\fs26\c&H6666FF&}%s]], esc(ad.error)) end
    out[#out + 1] = [[{\an7\pos(36,532)\fs25\c&HCCCCCC&}本地绝对路径 .m3u，或 http(s):// 链接；Y 可切换大小写。]]
    out[#out + 1] = [[{\an7\pos(36,716)\fs23\c&HCCCCCC&}方向选择   A 输入   X 删除   Y 大小写   SELECT 清空   START 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.sourcePicker then
    local sp = state.sourcePicker
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}节目源]]
    out[#out + 1] = [[{\an7\pos(36,58)\fs28\c&H9CD7FF&}↑↓ 选择  A 切换  X 添加  Y 更新  B 返回]]
    for i, path in ipairs(sp.list) do
      local y = 110 + (i - 1) * 36
      local sel = (i == sp.index)
      local style = sel and [[{\an7\pos(34,%d)\fs33\b1\c&H00FFFF&}]] or [[{\an7\pos(34,%d)\fs33\c&HFFFFFF&}]]
      local suffix = (path == PLAYLIST) and "   ● 当前" or ""
      out[#out + 1] = string.format(style, y) .. esc(basename(path)) .. suffix
    end
    if sp.msg and sp.msg ~= "" then out[#out + 1] = string.format([[{\an7\pos(36,650)\fs28\c&HFFFF66&}%s]], esc(sp.msg)) end
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择  A 切换  X 添加  Y 更新  B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.about then
    local out = {}
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}关于 Tern TV]]
    out[#out + 1] = [[{\an7\pos(36,70)\fs30\c&H9CD7FF&}Tern TV — 单进程 mpv 电视界面（Phase 14）]]
    out[#out + 1] = [[{\an7\pos(36,110)\fs28\c&HFFFFFF&}mpv 0.34 · Lua UI · 软件解码 · 1024×768]]
    out[#out + 1] = [[{\an7\pos(36,150)\fs28\c&HFFFFFF&}数据目录: ]] .. esc(HOME)
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}A / B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.menu then
    local out = {}
    local items = { "节目源", "刷新当前源", "设置", "关于", "退出" }
    out[#out + 1] = [[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}Tern TV 菜单]]
    for i, label in ipairs(items) do
      local y = 120 + (i - 1) * 52
      local sel = (i == state.menu.index)
      local style = sel and [[{\an7\pos(36,%d)\fs38\b1\c&H00FFFF&}]] or [[{\an7\pos(36,%d)\fs38\c&HFFFFFF&}]]
      out[#out + 1] = string.format(style, y) .. label
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   A 确定   B 返回]]
    ov.data = themed_data(out); pcall(function() ov:update() end); return
  end
  if state.picker then
    local pr = state.picker.row
    local out = {}
    out[#out + 1] = string.format([[{\an7\pos(36,18)\fs38\b1\c&HFFFFFF&}线路选择 — %s]], esc(uth(pr.name or "", 20)))
    out[#out + 1] = [[{\an7\pos(36,58)\fs28\c&H9CD7FF&}A 播放   B 返回   ↑↓ 选择线路]]
    for i, ci in ipairs(pr.lines) do
      local ch = channels[ci]
      local y = 100 + (i - 1) * 36
      local sel = (i == state.picker.index)
      local style = sel and [[{\an7\pos(34,%d)\fs30\b1\c&H00FFFF&}]] or [[{\an7\pos(34,%d)\fs30\c&HFFFFFF&}]]
      local tag = ((goodline_index(pr) == i) and "   ● 记忆" or "")
      out[#out + 1] = string.format(style, y) .. string.format("%d/%d   %s%s", i, #pr.lines, esc(uth(ch and ch.url or "", 70)), tag)
    end
    out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   A 播放此线路   B 返回]]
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
    out[#out + 1] = [[{\an7\pos(36,160)\fs33\c&HFF9999&}未找到直播源。请把 .m3u 放到 /storage/roms/TV/]]
  else
    local last = math.min(#rows, state.top + SHOW - 1)
    for i = state.top, last do
      local r = rows[i]
      local y = 132 + (i - state.top) * 36
      local sel = (i == state.row)
      local col = sel and "00FFFF" or "FFFFFF"
      local wt = sel and "\\b1" or ""
      local name = esc(uth(r.name or r.key or "", settings.show_numbers and 26 or 30))
      local badge = ""
      if r.count and r.count > 1 then badge = "  ►" .. tostring(r.count) end
      if lib.isFavorite(r.key) then badge = badge .. "  ♦" end
      if settings.show_numbers then
        out[#out + 1] = string.format([[{\an9\pos(84,%d)\fs30%s\c&H%s&}%d]], y, wt, col, i)
      end
      local tx = settings.show_numbers and 96 or 34
      out[#out + 1] = string.format([[{\an7\pos(%d,%d)\fs30%s\c&H%s&}]], tx, y, wt, col) .. name .. badge
    end
    if #rows == 0 then
      out[#out + 1] = [[{\an7\pos(36,160)\fs30\c&HAAAAAA&}此标签没有频道]]
    end
    local selRow = rows[state.row]
    if selRow then
      out[#out + 1] = string.format([[{\an7\pos(690,138)\fs35\b1\c&HFFFFFF&}%s]], esc(uth(selRow.name or "", 16)))
      out[#out + 1] = string.format([[{\an7\pos(690,190)\fs28\c&H9CD7FF&}分组: %s]], esc(selRow.group or "未分组"))
      out[#out + 1] = string.format([[{\an7\pos(690,224)\fs28\c&HFFFFFF&}线路: %d 条]], tonumber(selRow.count) or 1)
      out[#out + 1] = string.format([[{\an7\pos(690,258)\fs28\c&HFFFFFF&}序号: %d / %d]], state.row, #rows)
      local gi = goodline_index(selRow)
      local li = gi or 1
      out[#out + 1] = string.format([[{\an7\pos(690,306)\fs26\c&H9CD7FF&}首选线路: 第 %d / %d 条]], li, tonumber(selRow.count) or 1)
      local ci = selRow.lines[li]
      local ch = channels[ci]
      out[#out + 1] = string.format([[{\an7\pos(690,346)\fs24\c&HFFFFFF&}地址: %s]], esc(uth(ch and ch.url or "-", 20)))
      out[#out + 1] = string.format([[{\an7\pos(690,384)\fs26\c&H9CD7FF&}%s]], gi and ("记忆线路: 第 " .. tostring(li) .. " 条") or "记忆线路: 无")
      out[#out + 1] = string.format([[{\an7\pos(690,420)\fs26\c&HFFFFFF&}收藏: %s]], lib.isFavorite(selRow.key) and "是" or "否")
      out[#out + 1] = [[{\an7\pos(690,470)\fs26\c&HFFFFFF&}按 A 播放]]
      out[#out + 1] = [[{\an7\pos(690,506)\fs24\c&HCCCCCC&}Y 收藏   X 线路选单]]
      out[#out + 1] = [[{\an7\pos(690,538)\fs24\c&HCCCCCC&}{\fnUnifont}←→{\fnLiberation Sans} 切换分组]]
    end
  end
  if state.toast then
    out[#out + 1] = string.format([[{\an7\pos(36,680)\fs30\c&HFFFF66&}%s]], esc(state.toast))
  end
  out[#out + 1] = [[{\an7\pos(36,716)\fs25\c&HCCCCCC&}↑↓ 选择   A 播放   X 线路   Y 收藏   {\fnUnifont}←→{\fnLiberation Sans} 分组   L1/R1 翻页   START 菜单]]
  ov.data = themed_data(out)
  local ok, err = pcall(function() ov:update() end)
  if not ok then log("overlay update error: " .. tostring(err)) end
end

local function toast_render(msg)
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

local function overlay_style()
  local th = THEMES[settings.theme]
  if th then
    return { bg = th.bg, border = th.accent or th.fg, fg = th.fg,
      accent = th.highlight or th.accent or th.fg, dim = th.dim or th.fg, font = th.font or "Unifont" }
  end
  return { bg = "140E08", border = "5F4E2D", fg = "FFFFFF", accent = "00FFFF", dim = "3A4D56", font = "Liberation Sans" }
end

local function add_overlay_box(lines, x, y, w, h, st)
  local sh = {}
  chrome_rect(sh, x, y, w, h, st.bg)
  chrome_frame(sh, x, y, w, h, st.border, 2)
  for _, l in ipairs(sh) do lines[#lines + 1] = l end
end

local function play_help_text(st)
  local groups = {
    { "A", " 暂停/继续" }, { "B/START", " 返回" }, { "X", " 换线" }, { "Y", " 收藏" },
    { "L1/R1", " 换台" }, { "L2/R2", " 音量" }, { "SELECT", " 提示" },
    { "↑", state.stats and " 隐藏" or " 信息" },
  }
  local parts = {}
  for _, kv in ipairs(groups) do
    parts[#parts + 1] = string.format("{\\c&H%s&}%s{\\c&H%s&}%s", st.accent, kv[1], st.fg, kv[2])
  end
  return table.concat(parts, " ")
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
  local drops = pnum("drop-frame-count")
  if not drops then drops = (pnum("frame-drop-count") or 0) + (pnum("decoder-frame-drop-count") or 0) end
  d.drops = string.format("%d", math.floor(drops + 0.5))
  local av = pnum("avsync")
  d.sync = av and string.format("%+.3f s", av) or "-"
  local r = state.playRow
  if r then
    d.line = uth(r.name or r.key or "", 10) .. " · " .. tostring(state.lineIdx or 1) .. "/" .. tostring(tonumber(r.count) or 1)
  else
    d.line = "-"
  end
  state.statsData = d
end
local function draw_play_stats(lines, st)
  local d = state.statsData or {}
  local x, y, w, h = 642, 24, 356, 306
  add_overlay_box(lines, x, y, w, h, st)
  lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}实时信息]], x + 16, y + 10, st.font, st.fg)
  lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs19\b1\bord0\shad0\fn%s\c&H%s&}↑ 隐藏]], x + w - 16, y + 14, st.font, st.accent)
  chrome_rect(lines, x + 14, y + 40, w - 28, 1, st.border)
  local rows = {
    { "网速", d.net or "-" }, { "缓冲", d.buf or "-" }, { "画面", d.res or "-" }, { "帧率", d.fps or "-" },
    { "编码", d.codec or "-" }, { "视频码率", d.vbr or "-" }, { "音频", d.audio or "-" }, { "丢帧", d.drops or "-" },
    { "音画同步", d.sync or "-" }, { "线路", d.line or "-" },
  }
  local ry = y + 48
  for _, r in ipairs(rows) do
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs20\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 16, ry, st.font, st.fg, esc(r[1]))
    lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs20\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + w - 16, ry, st.font, st.accent, esc(r[2]))
    ry = ry + 25
  end
end

local function draw_play_overlay()
  if not state.playing then return end
  local lines = {}
  local st = overlay_style()
  if state.stats and not state.connecting then draw_play_stats(lines, st) end
  if state.banner and settings.channel_banner then
    local name = uth(state.banner.name or "", state.stats and 12 or 20)
    local suffix = string.format("   线路 %d/%d", tonumber(state.banner.line) or 1, tonumber(state.banner.count) or 1)
    local fs = 28
    local tw = ass_text_units(name, fs) + ass_text_units(suffix, fs)
    local x, y, h = 26, 24, 52
    local w = math.min(state.stats and 590 or 800, math.max(140, tw + 44))
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs%d\b1\bord0\shad0\fn%s\c&H%s&}%s{\c&H%s&}%s]], x + 18, y + 12, fs, st.font, st.fg, esc(name), st.accent, esc(suffix))
  end
  if state.connecting then
    local label = "正在连接 " .. uth(state.connecting.name or "", 18) .. string.rep(".", (state.connecting.tick % 3) + 1)
    local tw = ass_text_units(label, 26)
    local w = math.min(640, math.max(260, tw + 48))
    local x = math.floor((W - w) / 2); local y, h = 120, 52
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 24, y + 12, st.font, st.fg, esc(label))
  end
  if state.paused then
    local label = "已暂停   A 继续"
    local tw = ass_text_units(label, 28)
    local w = math.max(220, tw + 48)
    local x = math.floor((W - w) / 2); local y = state.connecting and 186 or 120; local h = 52
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 24, y + 12, st.font, st.fg, esc(label))
  end
  if state.help then
    add_overlay_box(lines, 26, 714, 972, 42, st)
    lines[#lines + 1] = string.format([[{\an5\pos(512,735)\fs21\b1\bord0\shad0\fn%s}%s]], st.font, play_help_text(st))
  end
  if state.playMsg then
    lines[#lines + 1] = string.format([[{\an2\pos(512,700)\fs32\c&H00FFFF&\bord2\shad0}%s]], esc(state.playMsg))
  end
  if #lines == 0 then
    pcall(function() ov:remove() end)
  else
    ov.data = table.concat(lines, "\n")
    pcall(function() ov:update() end)
  end
end
mp.add_periodic_timer(1.0, function()
  if state.playing and state.stats then
    sample_play_stats()
    if not state.connecting then draw_play_overlay() end
  end
end)

local function toggle_play_info()
  local on = not state.stats
  state.stats = on
  settings.play_info = on and "on" or "off"
  save_settings()
  if on then sample_play_stats() else state.statsData = nil end
  log("play info: " .. settings.play_info)
  draw_play_overlay()
end
local function show_channel_banner()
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

local function show_play_message(msg)
  if not state.playing then toast_render(msg); return end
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

local function toggle_play_help()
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

local function draw_volume_osd()
  if not state.volumeOsd then
    pcall(function() vol_ov:remove() end)
    return
  end
  local st = overlay_style()
  local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
  local w, h = 380, 52
  local x, y = W - 26 - w, 24
  local lines = {}
  add_overlay_box(lines, x, y, w, h, st)
  local shapes = {}
  chrome_rect(shapes, x + 18, y + 22, 8, 16, st.fg)
  shapes[#shapes + 1] = string.format([[{\an7\pos(0,0)\p1\bord0\shad0\1c&H%s&}m %d %d l %d %d l %d %d l %d %d]], st.fg, x + 26, y + 25, x + 40, y + 16, x + 40, y + 44, x + 26, y + 35)
  for _, l in ipairs(shapes) do lines[#lines + 1] = l end
  lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs22\b1\bord0\shad0\fn%s\c&H%s&}音量]], x + 52, y + 15, st.font, st.fg)
  local blocks, bw, gap, bx, by, bh = 20, 8, 2, x + 100, y + 17, 18
  local fill = math.min(blocks, math.floor((v + 2.5) / 5))
  for i = 1, blocks do
    local col = (i <= fill) and st.accent or st.dim
    chrome_rect(lines, bx + (i - 1) * (bw + gap), by, bw, bh, col)
  end
  lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%d%%]], x + w - 16, y + 14, st.font, st.fg, v)
  vol_ov.data = table.concat(lines, "\n")
  pcall(function() vol_ov:update() end)
end

local function show_volume_osd(v)
  state.volumeOsd = v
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
  state.row = math.max(1, math.min(n, state.row + dir * SHOW))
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
  local rows = currentRows(); local r = rows[state.row]
  if not r then return end
  local now = lib.toggleFavorite(r.key)
  toast_render(now and ("已收藏: " .. (r.name or r.key)) or ("已取消收藏: " .. (r.name or r.key)))
  local rows2 = currentRows(); clamp_view(rows2); render()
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
  if ch and (ch.ua or "") ~= "" then log("user-agent set: " .. tostring(ch.ua)) end
  if ref ~= "" then log("referrer set: " .. tostring(ref)) end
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

local function fail_list(msg)
  local row = state.playRow
  state.playing = false; state.stopping = false; state.loaded = false
  state.playRow = nil; state.tried = nil; state.watchSeq = state.watchSeq + 1
  state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
  state.help = false; state.help_pending = false
  state.fail = { row = row, msg = msg or "播放失败", index = 2 }
  render()
end

try_next_line = function(reason)
  if not settings.auto_failover then
    log("auto-failover disabled reason=" .. tostring(reason))
    fail_list(reason == "timeout" and "播放超时" or "播放失败")
    return false
  end
  local row = state.playRow
  if not row then fail_list("播放失败"); return false end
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
      show_play_message(string.format("线路 %d 无响应，正在尝试 %d/%d", tonumber(prevLine) or 1, li, #row.lines))
      return true
    end
  end
  fail_list("所有线路均无法播放")
  return false
end

play_line = function(row, li)
  local ci = row.lines[li]; local ch = ci and channels[ci]
  if not ch then fail_list("没有可用线路"); return end
  state.lineIdx = li; state.playRow = row
  state.playing = true; state.stopping = false; state.loaded = false
  state.watchSeq = state.watchSeq + 1
  local seq = state.watchSeq
  state.banner = nil; state.playMsg = nil
  state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
  state.stats = (settings.play_info == "on"); state.statsData = nil
  state.paused = false
  state.connectingSeq = state.connectingSeq + 1
  local cseq = state.connectingSeq
  state.connecting = { name = row.name or row.key or "", tick = 0, seq = cseq }
  mp.set_property_bool("pause", false)
  state.bench_play = uptime_ms()
  log("play " .. tostring(row.name) .. " line " .. tostring(li) .. "/" .. tostring(row.count) .. " " .. tostring(ch.url))
  apply_http_options(ch)
  apply_playback_options()
  mp.commandv("loadfile", ch.url, "replace")
  mp.add_timeout(settings.timeout, function()
    if state.playing and not state.loaded and state.watchSeq == seq then
      log("watchdog timeout line " .. tostring(li) .. " after " .. tostring(settings.timeout) .. "s")
      state.watchSeq = state.watchSeq + 1
      mp.command("stop")
      try_next_line("timeout")
    end
  end)
  render()
  draw_play_overlay()
  local function tick_connect()
    if state.playing and state.connecting and state.connecting.seq == cseq then
      state.connecting.tick = state.connecting.tick + 1
      draw_play_overlay()
      mp.add_timeout(0.4, tick_connect)
    end
  end
  mp.add_timeout(0.4, tick_connect)
end

local function play_row(row, idx)
  if not row then return end
  state.playRow = row; state.row = idx or state.row
  state.tried = {}
  local li = goodline_index(row) or 1
  state.tried[li] = true
  lib.pushRecent(row.key)
  play_line(row, li)
end

local function play_selected()
  local rows = currentRows(); local r = rows[state.row]
  if r then play_row(r, state.row) end
end

local function maybe_auto_start()
  if not state.auto_start then return end
  if state.playing or state.splash or state.confirm or state.fail or state.settings or state.sourcePicker or state.about or state.menu or state.picker or state.groups then return end
  state.auto_start = false
  local rows = currentRows()
  if #rows > 0 then
    log("auto-start last channel: " .. tostring(rows[state.row] and rows[state.row].name or ""))
    arm_play_help()
    play_selected()
  end
end

local function stop_playback()
  if state.playing then
    state.stopping = true; state.watchSeq = state.watchSeq + 1
    state.bench_stop = uptime_ms()
    state.banner = nil; state.playMsg = nil
    state.bannerSeq = state.bannerSeq + 1; state.playMsgSeq = state.playMsgSeq + 1
    state.connecting = nil; state.paused = false; state.connectingSeq = state.connectingSeq + 1
    state.help = false; state.help_pending = false
    log("stop requested"); mp.command("stop")
  end
end

local function next_line()
  local r = state.playRow
  if not r then return end
  if (r.count or 1) <= 1 then toast_render("此频道仅 1 条线路"); return end
  local li = (state.lineIdx % (r.count or 1)) + 1
  state.tried = { [li] = true }
  play_line(r, li)
  show_play_message("线路 " .. tostring(li) .. " / " .. tostring(r.count or 1))
end

local function zap(dir)
  local rows = currentRows(); local n = #rows
  if n <= 1 then toast_render("仅 1 个频道"); return end
  local idx = ((state.row - 1 + dir) % n) + 1
  state.row = idx
  clamp_view(rows)
  play_row(rows[idx], idx)
end

local function change_volume(delta)
  mp.commandv("add", "volume", tostring(delta))
  local v = mp.get_property_number("volume") or 0
  v = math.max(0, math.min(100, math.floor(v + 0.5)))
  mp.set_property_number("volume", v)
  settings.volume = v; save_settings()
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
  if (r.count or 1) <= 1 then toast_render("此频道仅 1 条线路"); return end
  state.picker = { row = r, index = 1 }
  render()
end

local function picker_key(k)
  local p = state.picker; local n = #p.row.lines
  if k == "UP" then p.index = ((p.index - 2) % n) + 1; render()
  elseif k == "DOWN" then p.index = (p.index % n) + 1; render()
  elseif k == "c" or k == "ENTER" then
    local li = p.index; local row = p.row
    state.picker = nil
    state.tried = { [li] = true }
    arm_play_help()
    play_line(row, li)
  elseif k == "x" or k == "q" or k == "p" then
    state.picker = nil; render()
  end
end

local function on_play_key(k)
  if k == "c" or k == "ENTER" then toggle_pause(); return true end
  if k == "UP" then toggle_play_info(); return true end
  if k == "z" then toggle_play_help(); return true end
  if k == "x" or k == "q" then stop_playback(); return true end
  if k == "p" then next_line(); return true end
  if k == "l" or k == "r" then
    state.bench_zap = uptime_ms()
    zap(k == "l" and -1 or 1); return true end
  if k == "f" then toggle_fav(); return true end
  if k == "v" then change_volume(-5); return true end
  if k == "b" then change_volume(5); return true end
  return false
end

local TIMEOUT_VALUES = { 10, 15, 20, 30 }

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

local function build_log_view(source)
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

local function play_settings_key(k)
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

local function settings_key(k)
  local sc = state.settings
  if k == "UP" then sc.index = ((sc.index - 2) % SETTINGS_COUNT) + 1; render(); return end
  if k == "DOWN" then sc.index = (sc.index % SETTINGS_COUNT) + 1; render(); return end
  if k == "LEFT" or k == "RIGHT" then
    local dir = (k == "RIGHT") and 1 or -1
    if sc.index == 1 then
      local idx = 1
      for i, n in ipairs(THEME_ORDER) do if n == settings.theme then idx = i; break end end
      idx = ((idx - 1 + dir) % #THEME_ORDER) + 1
      settings.theme = THEME_ORDER[idx]
      state.settingsMsg = "主题: " .. tostring(THEME_NAMES[settings.theme])
    elseif sc.index == 2 then
      local idx = 1
      for i, v in ipairs(TIMEOUT_VALUES) do if v == settings.timeout then idx = i; break end end
      idx = ((idx - 1 + dir) % #TIMEOUT_VALUES) + 1
      settings.timeout = TIMEOUT_VALUES[idx]
      state.settingsMsg = "连接超时: " .. tostring(settings.timeout) .. " 秒"
    elseif sc.index == 3 then
      settings.goodlines = not settings.goodlines
      state.settingsMsg = "记忆可用线路: " .. (settings.goodlines and "开" or "关")
    elseif sc.index == 4 then
      settings.show_numbers = not settings.show_numbers
      state.settingsMsg = "显示序号: " .. (settings.show_numbers and "开" or "关")
    elseif sc.index == 5 then
      settings.row_mode = (settings.row_mode == "line") and "channel" or "line"
      rebuild_row_mode()
      state.settingsMsg = "列表模式: " .. ((settings.row_mode == "line") and "每条线路一行" or "每频道一行")
    elseif sc.index == 6 then
      local names = group_names()
      if #names == 0 then state.settingsMsg = "没有可选分组"; render()
      else state.groups = { index = 1, top = 1, list = names }; render() end
      return
    elseif sc.index == 7 then
      local idx = 1
      for i, n in ipairs(START_MODE_ORDER) do if n == settings.start_mode then idx = i; break end end
      idx = ((idx - 1 + dir) % #START_MODE_ORDER) + 1
      settings.start_mode = START_MODE_ORDER[idx]
      state.settingsMsg = "启动时: " .. tostring(START_MODE_NAMES[settings.start_mode]) .. "（重启生效）"
    elseif sc.index == 8 then
      settings.channel_banner = not settings.channel_banner
      state.settingsMsg = "频道名牌: " .. (settings.channel_banner and "开" or "关")
    elseif sc.index == 9 then
      local idx = 1
      for i, n in ipairs(HINT_MODE_ORDER) do if n == settings.play_hints then idx = i; break end end
      idx = ((idx - 1 + dir) % #HINT_MODE_ORDER) + 1
      settings.play_hints = HINT_MODE_ORDER[idx]
      state.settingsMsg = "操作提示: " .. tostring(HINT_MODE_NAMES[settings.play_hints])
    elseif sc.index == 10 then
      local idx = 1
      for i, n in ipairs(VOLUME_SCOPE_ORDER) do if n == settings.volume_scope then idx = i; break end end
      idx = ((idx - 1 + dir) % #VOLUME_SCOPE_ORDER) + 1
      settings.volume_scope = VOLUME_SCOPE_ORDER[idx]
      state.settingsMsg = "音量显示: " .. tostring(VOLUME_SCOPE_NAMES[settings.volume_scope])
    elseif sc.index == 11 then
      state.playSettings = { index = 1 }
      render()
      return
    elseif sc.index == 12 then
      settings.scanlines = not settings.scanlines
      state.settingsMsg = "扫描线: " .. (settings.scanlines and "开" or "关")
    elseif sc.index == 13 then
      settings.splash = not settings.splash
      state.settingsMsg = "启动画面: " .. (settings.splash and "开" or "关")
    else
      return
    end
    save_settings(); log("setting changed"); render(); return
  end
  if k == "c" or k == "ENTER" then
    if sc.index == 6 then
      local names = group_names()
      if #names == 0 then state.settingsMsg = "没有可选分组"; render()
      else state.groups = { index = 1, top = 1, list = names }; render() end
    elseif sc.index == 11 then
      state.playSettings = { index = 1 }
      render()
    elseif sc.index == 14 then
      state.confirm = { text = "确定清除记忆线路？", index = 1, on_ok = function()
        goodlines = {}; save_goodlines(); state.settingsMsg = "已清除记忆线路"; log("goodlines cleared")
      end }
      render()
    elseif sc.index == 15 then
      state.settingsMsg = nil
      state.logView = build_log_view()
      render()
    elseif sc.index == 16 then
      state.confirm = { text = "确定恢复默认设置？", index = 1, on_ok = function()
        settings.theme = "modern"; settings.timeout = 20; settings.goodlines = true; settings.show_numbers = true; settings.row_mode = "channel"; settings.scanlines = false; settings.splash = true
        settings.hide_groups = ""; settings.start_mode = "resume"; settings.channel_banner = true; settings.play_hints = "on"; settings.volume_scope = "play"
        settings.auto_failover = true; settings.aspect = "keep"; settings.bitrate = 0; settings.decode = "quality"; settings.play_info = "off"; settings.hwdec = false
        state.help = false; state.help_pending = false; state.stats = false; state.statsData = nil
        rebuild_row_mode(); save_settings(); apply_playback_options(); state.settingsMsg = "已恢复默认设置"; log("settings reset")
      end }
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

local MENU_ITEMS = { "节目源", "刷新当前源", "设置", "关于", "退出" }
local function menu_key(k)
  local m = state.menu
  if k == "UP" then m.index = ((m.index - 2) % #MENU_ITEMS) + 1; render(); return end
  if k == "DOWN" then m.index = (m.index % #MENU_ITEMS) + 1; render(); return end
  if k == "c" or k == "ENTER" then
    if m.index == 1 then
      state.sourcePicker = { index = 1, list = list_sources() }; render()
    elseif m.index == 2 then
      state.menu = nil
      if refresh_current_source() then toast_render("已刷新节目源（" .. #channels .. " 个频道）") else toast_render("刷新失败：无法读取节目源") end
    elseif m.index == 3 then
      state.settings = { index = 1 }; state.settingsMsg = nil; render()
    elseif m.index == 4 then
      state.about = true; render()
    elseif m.index == 5 then
      state.confirm = { text = "确定退出 Tern TV？", index = 1, on_ok = function() log("quit from menu"); mp.command("quit") end }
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
    for g2, on in pairs(hs) do if on then names[#names + 1] = g2 end end
    table.sort(names)
    settings.hide_groups = table.concat(names, "|")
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

local function shq(s)
  return "'" .. tostring(s):gsub("'", "'\\''") .. "'"
end

local function source_file_exists(p)
  local f = io.open(p, "r")
  if f then f:close(); return true end
  return false
end

local function source_add_unique_dest(name)
  local base, ext = name:match("^(.*)(%.[%w]+)$")
  if not base then base = name; ext = "" end
  local dest = "/storage/roms/TV/" .. name
  local n = 1
  while source_file_exists(dest) do
    n = n + 1; dest = "/storage/roms/TV/" .. base .. "_" .. tostring(n) .. ext
  end
  return dest
end

local function source_add_finish(dest)
  state.sourceAdd = nil
  local sp = state.sourcePicker or { index = 1 }
  sp.list = list_sources(); sp.index = 1
  for i, p in ipairs(sp.list) do if p == dest then sp.index = i; break end end
  state.sourcePicker = sp
  log("source added: " .. tostring(dest))
  render()
end

local function source_add_submit()
  local ad = state.sourceAdd
  if not ad then return end
  local txt = tostring(ad.text or "")
  if txt == "" then ad.error = "请先输入路径或链接"; render(); return end
  if txt:match("^https?://") then
    local pathPart = txt:gsub("[?#].*$", ""):match("/([^/]+)$") or ""
    local name = nil
    if pathPart:match("^[%w%._%-]+$") and pathPart:match("%.[Mm]3[Uu]8?$") then name = pathPart end
    if not name then name = "net_" .. tostring(os.time()) .. ".m3u" end
    local dest = source_add_unique_dest(name)
    local part = dest .. ".part"
    os.execute("rm -f " .. shq(part))
    os.execute("curl -fsSL --connect-timeout 8 --max-time 30 -o " .. shq(part) .. " " .. shq(txt) .. " >/dev/null 2>&1")
    if not (source_file_exists(part) and (function() local f = io.open(part, "r"); if not f then return false end; local n = f:seek("end") or 0; f:close(); return n > 0 end)()) then
      os.execute("wget -q -T 30 -O " .. shq(part) .. " " .. shq(txt) .. " >/dev/null 2>&1")
    end
    local sz = 0
    local fh = io.open(part, "r")
    if fh then sz = fh:seek("end") or 0; fh:close() end
    if sz <= 0 then
      os.execute("rm -f " .. shq(part))
      ad.error = "链接下载失败，请检查地址"; render(); return
    end
    os.rename(part, dest)
    if not source_file_exists(dest) then
      os.execute("rm -f " .. shq(part))
      ad.error = "保存节目源失败"; render(); return
    end
    source_add_finish(dest); return
  end
  if txt:sub(1, 1) ~= "/" then ad.error = "请输入绝对路径或 http(s) 链接"; render(); return end
  if not source_file_exists(txt) then ad.error = "文件不存在或不可读"; render(); return end
  local fname = txt:match("([^/]+)$") or ""
  if fname == "" then ad.error = "路径缺少文件名"; render(); return end
  if txt:match("^/storage/roms/TV/") then source_add_finish(txt); return end
  local dest = source_add_unique_dest(fname)
  os.execute("cp " .. shq(txt) .. " " .. shq(dest))
  if not source_file_exists(dest) then ad.error = "复制节目源失败"; render(); return end
  source_add_finish(dest)
end

local function source_add_key(k)
  local ad = state.sourceAdd
  if not ad then return end
  if k == "x" then state.sourceAdd = nil; render(); return end
  if k == "UP" then ad.row = ((ad.row - 2) % #SOURCE_KB_ROWS) + 1; render(); return end
  if k == "DOWN" then ad.row = (ad.row % #SOURCE_KB_ROWS) + 1; render(); return end
  if k == "LEFT" then ad.col = ((ad.col - 2) % 10) + 1; render(); return end
  if k == "RIGHT" then ad.col = (ad.col % 10) + 1; render(); return end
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

local function update_all_sources()
  local sp = state.sourcePicker
  if not sp then return end
  sp.msg = "正在更新节目源…"
  render()
  log("source update: start")
  local out = ""
  local p = io.popen("sh " .. shq(HOME .. "/update_sources.sh") .. " 2>&1", "r")
  if p then out = p:read("*a") or ""; p:close() end
  local okn, failn = out:match("SUMMARY ok=(%d+) fail=(%d+)")
  okn = tonumber(okn) or 0; failn = tonumber(failn)
  for line in out:gmatch("[^\n]+") do
    if line:match("^OK ") or line:match("^FAIL ") then log("source update: " .. line) end
  end
  if not failn then
    log("source update: failed (no summary from updater)")
    sp.msg = "更新失败：脚本或网络错误（原节目源已保留）"
    render(); return
  end
  log(string.format("source update: ok=%d fail=%d", okn, failn))
  local current = basename(PLAYLIST)
  local refreshed = false
  for line in out:gmatch("[^\n]+") do
    local okname = line:match("^OK ([^%s]+)")
    if okname and (okname:gsub("%.[%w]+$", "") == current) then refreshed = true end
  end
  sp.list = list_sources()
  if sp.index > #sp.list then sp.index = math.max(1, #sp.list) end
  if sp.index < 1 then sp.index = 1 end
  if refreshed then
    local keepi = sp.index
    load_source(PLAYLIST, true)
    state.sourcePicker = sp
    sp.index = math.min(keepi, math.max(1, #sp.list))
  end
  if failn == 0 then
    sp.msg = string.format("已更新 %d 个节目源", okn)
  elseif okn > 0 then
    sp.msg = string.format("已更新 %d 个，%d 个失败（原文件保留）", okn, failn)
  else
    sp.msg = "更新失败：不可用或网络错误（原节目源已保留）"
  end
  render()
end

local function source_key(k)
  local sp = state.sourcePicker
  local n = #sp.list
  if k == "f" then update_all_sources(); return end
  if k == "p" then
    state.sourceAdd = { text = os.getenv("TERN_SOURCE_ADD_PREFILL") or "", row = 1, col = 1, shift = false, error = "" }
    render(); return
  end
  if n == 0 then state.sourcePicker = nil; render(); return end
  if k == "UP" then sp.index = ((sp.index - 2) % n) + 1; render()
  elseif k == "DOWN" then sp.index = (sp.index % n) + 1; render()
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
  if k == "LEFT" or k == "RIGHT" or k == "UP" or k == "DOWN" then f.index = 3 - f.index; render()
  elseif k == "c" or k == "ENTER" then
    local idx = f.index; local row = f.row
    state.fail = nil
    if idx == 1 and row then
      state.playRow = row; state.tried = { [1] = true }; play_line(row, 1)
    else
      render()
    end
  elseif k == "x" or k == "q" then state.fail = nil; render() end
end

local function key_handler(k)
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
  if state.picker then picker_key(k); return end
  if state.playing then
    if on_play_key(k) then return end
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
  elseif k == "x" then -- B on the root list: no-op (root)
  end
end

local ALL_KEYS = { "UP", "DOWN", "LEFT", "RIGHT", "ENTER", "c", "x", "f", "p", "q", "l", "r", "v", "b", "z" }
for _, k in ipairs(ALL_KEYS) do
  mp.add_forced_key_binding(k, "tern_" .. k, function() key_handler(k) end)
end

mp.register_event("file-loaded", function()
  state.playing = true; state.stopping = false; state.loaded = true
  state.watchSeq = state.watchSeq + 1
  state.connecting = nil
  log("file-loaded")
  local r = state.playRow
  if r then
    local ch = channels[r.lines[state.lineIdx] or 0] or channels[r.first]
    if ch and settings.goodlines then goodlines[r.key] = ch.url; save_goodlines() end
    if ch then
      local rf = io.open(HOME .. "/resume.txt", "w")
      if rf then rf:write((tostring(ch.url or ""):gsub("[\r\n\t]", "")) .. "\n"); rf:close()
        log("resume saved: " .. tostring(r.name or ""))
      end
    end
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
mp.register_event("end-file", function(e)
  local reason = tostring(e.reason or "")
  log("end-file reason=" .. reason .. " error=" .. tostring(e.error or ""))
  if not state.playing then return end
  if state.stopping then
    state.playing = false; state.stopping = false; state.loaded = false
    state.playRow = nil; state.tried = nil
    state.connecting = nil; state.paused = false
    state.help = false
    render()
    if state.bench_stop then
      log(string.format("[bench] stop-to-list: %d ms", uptime_ms() - state.bench_stop))
      state.bench_stop = nil
    end
  elseif reason == "error" then
    state.loaded = false
    try_next_line("error")
  elseif reason == "eof" then
    state.playing = false; state.loaded = false; state.playRow = nil; state.tried = nil
    state.connecting = nil; state.paused = false
    state.help = false
    render()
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
local splash_ms = tonumber(os.getenv("TERN_SPLASH_MS")) or 550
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
