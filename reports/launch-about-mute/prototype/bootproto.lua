-- SPDX-License-Identifier: GPL-3.0-or-later
-- Prototype of a themed boot sequence on the real Tern TV bitmap canvas.
-- draw(theme, ctx, t_ms) is a pure function of elapsed time -> testable frames.
package.path = "./src/?.lua;../src/?.lua;../../src/?.lua;" .. package.path
local bit, ffi = require("bit"), require("ffi")
local Bitmap = require("bitmap")
local Mascot = require("mascot")
local VW, VH = 512, 384

local function rgb(hex)
  local r, g, b = tonumber(hex:sub(1,2),16), tonumber(hex:sub(3,4),16), tonumber(hex:sub(5,6),16)
  return bit.bor(b, bit.lshift(g, 8), bit.lshift(r, 16), bit.lshift(255, 24))
end
local function set_col(c, key, hex) c.cols[key] = rgb(hex) end
local function bg(c, hex) local v = rgb(hex); for i = 0, VW*VH-1 do c.pix[i] = v end end
local function dither(c, x, y, w, h)
  local b, wcol = rgb("000000"), rgb("FFFFFF")
  for yy = math.max(0,y), math.min(VH-1, y+h-1) do
    for xx = math.max(0,x), math.min(VW-1, x+w-1) do c.pix[yy*VW+xx] = ((xx+yy)%2==0) and wcol or b end
  end
end
local function clamp(v, a, b) return math.max(a, math.min(b, v)) end
-- Typed text: characters appear at `cps` per second from `at`.
local function typed(s, t, at, cps)
  if t < at then return nil end
  local n = math.floor((t - at) * cps / 1000)
  local chars = {}
  for ch in s:gmatch("[%z\1-\127\194-\244][\128-\191]*") do chars[#chars+1] = ch end
  if n >= #chars then return s, true end
  return table.concat(chars, "", 1, n), false
end
local function blink(t) return math.floor(t / 400) % 2 == 0 end

local S = {}

-- DOS 386: BIOS self-test on black, then a TERN-DOS start, then the blue app.
S.dos386 = function(c, x, t)
  if t < 1500 then
    bg(c, "000000"); set_col(c, "post", "AAAAAA"); set_col(c, "hi", "FFFFFF"); set_col(c, "ylw", "FFFF55")
    if Mascot then local f = Mascot.frame("idle_sleek", t); local mw = Mascot.size("dos386", f, 2); Mascot.bitmap(c, "dos386", f, 504 - mw, 6, 2) end
    c:text(8, 8, "TernBIOS v" .. x.version .. "  (C) 2026 Tern TV Project", "hi")
    c:text(8, 24, x.cpu, "post")
    local mem = math.floor(x.mem_kb * clamp((t - 150) / 650, 0, 1))
    if t >= 150 then c:text(8, 56, string.format("Memory Test : %8dK %s", mem, (t > 800) and "OK" or ""), "post") end
    local rows = {
      { 850,  "Detecting Storage .. " .. x.storage },
      { 980,  "Detecting Display .. " .. x.display },
      { 1110, "Detecting Gamepad .. " .. x.pad },
      { 1240, "Detecting Network .. " .. x.net },
    }
    for i, r in ipairs(rows) do if t >= r[1] then c:text(8, 72 + i * 16, r[2], "post") end end
    c:text(8, 352, "Press any key to skip  ·  SELECT = SETUP", "ylw")
  elseif t < 2700 then
    bg(c, "000000"); set_col(c, "post", "AAAAAA")
    c:text(8, 8, "Starting TERN-DOS...", "post")
    local lines = {
      { 1650, "C:\\>TYPE CONFIG.SYS" },
      { 1830, "DEVICE=MPV.SYS /HWDEC=" .. x.hwdec_dos },
      { 1900, "DEVICE=FONTS.SYS UNIFONT FUSION" },
      { 1970, "SOURCES=" .. x.sources },
      { 2040, "C:\\>TERNTV /SOURCE=" .. x.source:upper() },
      { 2380, "Loading " .. x.channels .. " channels in " .. x.groups .. " groups ...... OK" },
      { 2540, "Resuming " .. x.resume },
    }
    local y = 40
    for _, l in ipairs(lines) do
      if t >= l[1] then
        local s, done = typed(l[2], t, l[1], (l[2]:sub(1,3) == "C:\\") and 100 or 400)
        c:text(8, y, s .. ((not done and blink(t)) and "_" or ""), "post")
      end
      y = y + 16
    end
  else
    -- Hand-over: the blue app screen is drawn top-down like a text UI.
    bg(c, "000000")
    local rows = math.floor(clamp((t - 2700) / 300, 0, 1) * 24)
    c:fill(0, 0, VW, rows * 16, "bg")
    if rows >= 2 then c:fill(4, 4, 504, 24, "panel2"); c:frame(4, 4, 504, 24, "frame"); c:text(10, 8, "Tern TV", "title") end
  end
end

-- Amber: CRT warm-up, terminal self-test, auto-typed login and command.
S.amber = function(c, x, t)
  bg(c, "120900")
  if t < 350 then
    local w = math.floor(VW * clamp(t / 300, 0.02, 1))
    c:fill(math.floor((VW - w) / 2), 190, w, 2, "accent")
    return
  end
  local lvl = clamp((t - 350) / 300, 0.35, 1)          -- phosphor brightening
  set_col(c, "ph", string.format("%02X%02X%02X", math.floor(255*lvl), math.floor(200*lvl), math.floor(64*lvl)))
  set_col(c, "phh", string.format("%02X%02X%02X", math.floor(255*lvl), math.floor(214*lvl), math.floor(100*lvl)))
  local L = {
    { 400,  "TERN TERMINAL VT-512        SELF TEST OK", 0 },
    { 520,  "ROM " .. x.version .. "   " .. x.mem_mb .. " MB   " .. x.display, 0 },
    { 700,  "CONNECTING TO HOST ............ OK", 0 },
    { 900,  "login: tern", 12 },
    { 1350, "Last login: " .. x.last_run .. " on tty1", 0 },
    { 1500, "$ terntv --source " .. x.source .. " --resume", 60 },
    { 2330, "  " .. x.channels .. " channels · " .. x.groups .. " groups · " .. x.sources .. " sources", 0 },
    { 2450, "  resume: " .. x.resume, 0 },
  }
  local y = 24
  for i, l in ipairs(L) do
    if t >= l[1] then
      local s, done = l[2], true
      if l[3] > 0 then
        local pre = l[2]:match("^(.-: )") or l[2]:match("^(%$ )")
        local body = l[2]:sub(#pre + 1)
        local typedb; typedb, done = typed(body, t, l[1] + 150, l[3])
        s = pre .. (typedb or "")
      end
      local cur = (not done or (i == #L and t > 2500)) and blink(t)
      c:text(16, y, s .. (cur and "█" or ""), (i <= 2) and "phh" or "ph")
    end
    y = y + 20
  end
  if t > 2650 then -- roll up into the app list
    local k = clamp((t - 2650) / 350, 0, 1)
    c:fill(0, VH - math.floor(VH * k), VW, math.floor(VH * k), "bg")
  end
end

-- Green: kernel-style log with timestamps and [ OK ] service lines.
S.green = function(c, x, t)
  bg(c, "000C00"); set_col(c, "okc", "55FF55"); set_col(c, "lg", "A0FFA0"); set_col(c, "dm", "6EC86E")
  local L = {
    { 0,    string.format("[%12.6f] Booting Tern TV %s (%s)", x.t_boot, x.version, x.build), "lg" },
    { 120,  string.format("[%12.6f] %s", x.t_boot + 0.0041, x.stack), "dm" },
    { 240,  string.format("[%12.6f] Memory: %dM available", x.t_boot + 0.0105, x.mem_mb), "dm" },
    { 360,  string.format("[%12.6f] input: %s", x.t_boot + 0.0127, x.pad), "dm" },
    { 520,  "[  OK  ] Mounted /storage/roms (" .. x.fs .. ").", "ok" },
    { 720,  "[  OK  ] Loaded settings: theme " .. x.theme_name .. ".", "ok" },
    { 920,  "[  OK  ] Loaded " .. x.sources .. " channel sources.", "ok" },
    { 1120, "[  OK  ] Reached target " .. x.channels .. " channels.", "ok" },
    { 1320, "[  OK  ] Started hardware decode: " .. x.hwdec_txt .. ".", "ok" },
    { 2100, "[  OK  ] Started 恢复频道 " .. x.resume .. ".", "ok" },
  }
  local y, shown = 10, 0
  for _, l in ipairs(L) do if t >= l[1] then shown = shown + 1 end end
  for i = 1, shown do
    local l = L[i]
    if l[3] == "ok" then
      local nx = c:text(8, y, "[", "lg"); nx = c:text(nx, y, "  OK  ", "okc"); c:text(nx, y, "]" .. l[2]:sub(9), "lg")
    else c:text(8, y, l[2], l[3]) end
    y = y + 18
  end
  if t >= 1520 and t < 2100 then -- a "start job" line that counts the real connect time
    local sp = ({ "*     ", " *    ", "  *   ", "   *  ", "    * ", "     *", "    * ", "   *  ", "  *   ", " *    " })[math.floor(t / 80) % 10 + 1]
    local nx = c:text(8, y, "[", "lg"); nx = c:text(nx, y, sp, "okc")
    c:text(nx, y, string.format("] A start job is running for %s (%.1fs)", x.resume, (t - 1520) / 1000), "lg")
  end
  if t > 2300 then c:text(8, y + 8, "Tern TV login: (自动) 准备就绪" .. (blink(t) and "█" or ""), "lg") end
end

-- 16x16 1-bit icons for the mono "extension parade" (own designs).
local ICONS = {
  gear =   { "......XXXX......", "......X..X......", "..XX.XX..XX.XX..", "..X.XX....XX.X..", "...X........X...", "..XX..XXXX..XX..", "XXX..X....X..XXX", "X....X....X....X", "X....X....X....X", "XXX..X....X..XXX", "..XX..XXXX..XX..", "...X........X...", "..X.XX....XX.X..", "..XX.XX..XX.XX..", "......X..X......", "......XXXX......" },
  antenna ={ "X..............X", ".X............X.", "..X..........X..", "...X........X...", "....X......X....", ".....X....X.....", "......X..X......", ".......XX.......", "..XXXXXXXXXXXX..", "..X..........X..", "..X.XXXXXXXX.X..", "..X.X......X.X..", "..X.X......X.X..", "..X.XXXXXXXX.X..", "..X..........X..", "..XXXXXXXXXXXX.." },
  list =   { "................", "XXXXXXXXXXXXXXXX", "X..............X", "X.XX.XXXXXXXXX.X", "X..............X", "X.XX.XXXXXXX...X", "X..............X", "X.XX.XXXXXXXXX.X", "X..............X", "X.XX.XXXXX.....X", "X..............X", "X.XX.XXXXXXXX..X", "X..............X", "XXXXXXXXXXXXXXXX", "................", "................" },
  star =   { ".......XX.......", ".......XX.......", "......X..X......", "......X..X......", "XXXXXXX..XXXXXXX", ".X............X.", "..X..........X..", "...X........X...", "....X......X....", "...X........X...", "...X...XX...X...", "..X...X..X...X..", "..X..X....X..X..", ".X..X......X..X.", ".XXX........XXX.", "................" },
  chip =   { "...X.X.X.X.X....", "..XXXXXXXXXXX...", "XXX.........XXX.", "..X.XXXXXXX.X...", "XXX.X.....X.XXX.", "..X.X.....X.X...", "XXX.X.....X.XXX.", "..X.X.....X.X...", "XXX.XXXXXXX.XXX.", "..X.........X...", "..XXXXXXXXXXX...", "...X.X.X.X.X....", "................", "................", "................", "................" },
  pad =    { "................", "................", "..XXXXXXXXXXXX..", ".X............X.", "X...X......X...X", "X..XXX....X.X..X", "X...X......X...X", "X..........X...X", "X.....XXXX.....X", ".X...X....X...X.", "..XXX......XXX..", "................", "................", "................", "................", "................" },
  font =   { "................", "......XXXX......", ".....XX..XX.....", ".....X....X.....", "....XX....XX....", "....X......X....", "...XXXXXXXXXX...", "...X........X...", "..XX........XX..", "..X..........X..", ".XXX........XXX.", "................", "................", "................", "................", "................" },
}
local function icon(c, name, x, y, crossed)
  local rows = ICONS[name]
  local blk, wht = rgb("000000"), rgb("FFFFFF")
  for r = 1, 16 do
    local s = rows[r]
    for col = 1, 16 do
      local on = s:sub(col, col) == "X"
      c.pix[(y + r - 1) * VW + x + col - 1] = on and blk or wht
    end
  end
  if crossed then for i = 0, 15 do c.pix[(y + i) * VW + x + i] = blk; c.pix[(y + i) * VW + x + 15 - i] = blk end end
end
local function rounded_box(c, x, y, w, h)
  c:fill(x + 2, y + 2, w, h, "frame")              -- 2 px drop shadow
  c:fill(x, y, w, h, "bg"); c:frame(x, y, w, h, "frame")
  for _, p in ipairs({ {x, y}, {x + w - 1, y}, {x, y + h - 1}, {x + w - 1, y + h - 1} }) do c.pix[p[2] * VW + p[1]] = rgb("FFFFFF") end
end

-- Mono: 1-bit desktop, the mascot-on-TV icon, a welcome box, the icon parade.
S.mono = function(c, x, t)
  dither(c, 0, 0, VW, VH)
  if t < 700 then
    if Mascot then local f = "perch_sleek"; local mw, mh = Mascot.size("mono", f, 3); c:fill(math.floor((VW-mw)/2) - 6, 150 - 6, mw + 12, mh + 12, "bg"); c:frame(math.floor((VW-mw)/2) - 6, 150 - 6, mw + 12, mh + 12, "frame"); Mascot.bitmap(c, "mono", f, math.floor((VW - mw) / 2), 150, 3) end
    return
  end
  local bx, by, bw, bh = 136, 132, 240, 96
  rounded_box(c, bx, by, bw, bh)
  local title = "欢迎使用 Tern TV"
  c:text(bx + math.floor((bw - c:width(title)) / 2), by + 18, title, "text")
  local sub = x.channels .. " 个频道 · " .. x.source
  c:text(bx + math.floor((bw - c:width(sub)) / 2), by + 40, sub, "dim")
  -- Progress bar driven by real milestones (here: the icon parade).
  local icons = { { "gear", false }, { "antenna", false }, { "list", false }, { "star", false }, { "font", false }, { "pad", false }, { "chip", not x.hwdec_on } }
  local n = clamp(math.floor((t - 900) / 220) + 1, 0, #icons)
  c:frame(bx + 30, by + 66, bw - 60, 10, "frame")
  c:fill(bx + 32, by + 68, math.floor((bw - 64) * n / #icons), 6, "frame")
  for i = 1, n do icon(c, icons[i][1], 8 + (i - 1) * 22, VH - 24, icons[i][2]) end
  if t > 2600 then -- menu bar slides in = hand-over to the app
    c:fill(0, 0, VW, 20, "bg"); c:fill(0, 20, VW, 1, "frame")
    c:text(10, 2, "Tern TV   频道   线路   设置", "text")
  end
end

local function draw(theme, ctx, t)
  local c = Bitmap.new(theme, {})
  S[theme](c, ctx, t)
  return c
end

-- Sample values for the mockup only (the app reads them from /proc, sysfs, mpv and its own state).
local ctx = {
  version = "2026.12.19", build = "uiux18", cpu = "Rockchip RK3562 Quad-Core Cortex-A53 @ 2.0GHz",
  mem_kb = 2048000, mem_mb = 2000, storage = "SD /storage/roms exFAT  41.2G free", fs = "exFAT",
  display = "1024x768 KMSDRM", pad = "gptokeyb (PortMaster)", net = "wlan0 up",
  hwdec_dos = "RKMPP", hwdec_txt = "rkmpp-copy", hwdec_on = true,
  sources = 8, source = "guovin_full", channels = 312, groups = 24, resume = "CCTV-1 综合",
  last_run = "12-18 22:41", t_boot = 0.274113, stack = "mpv 0.42 · FFmpeg 7.1 · LuaJIT 2.1",
  theme_name = "DOS 386",
}

local theme, outdir, fps, dur = arg[1], arg[2], tonumber(arg[3]) or 12, tonumber(arg[4]) or 3000
if theme == "green" then ctx.theme_name = "绿色终端" elseif theme == "amber" then ctx.theme_name = "琥珀终端" end
local i = 0
for t = 0, dur, math.floor(1000 / fps) do
  local c = draw(theme, ctx, t)
  local f = io.open(string.format("%s/%s_%04d.raw", outdir, theme, i), "wb")
  f:write(ffi.string(c.pix, VW * VH * 4)); f:close()
  i = i + 1
end
print(theme .. " frames " .. i)
