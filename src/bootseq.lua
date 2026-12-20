-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV themed boot and quit animations for the four retro bitmap themes.
-- Pure frame painters: draw_boot(theme, ctx, t_ms) / draw_quit(theme, ctx, t_ms)
-- return a Bitmap canvas; the caller presents it. Adapted from the
-- LAUNCH-ABOUT-MUTE prototype (bootproto.lua / quitproto.lua).
local M = {}

local function bitops()
  local ok, bit = pcall(require, 'bit')
  if ok and bit then return bit end
  return nil
end
local bit = bitops()
local function rgb(hex)
  local r = tonumber(tostring(hex):sub(1, 2), 16) or 0
  local g = tonumber(tostring(hex):sub(3, 4), 16) or 0
  local b = tonumber(tostring(hex):sub(5, 6), 16) or 0
  if bit then return bit.bor(b, bit.lshift(g, 8), bit.lshift(r, 16), bit.lshift(255, 24)) end
  return b + g * 256 + r * 65536 + 255 * 16777216
end
local function clamp(v, a, b) return math.max(a, math.min(b, v)) end
local function trim(s) return (tostring(s or ''):gsub('^%s+', ''):gsub('%s+$', '')) end
local function typed(s, t, at, cps)
  if t < at then return nil end
  local n = math.floor((t - at) * cps / 1000)
  local chars = {}
  for ch in tostring(s or ''):gmatch('[%z\1-\127\194-\244][\128-\191]*') do chars[#chars + 1] = ch end
  if n >= #chars then return s, true end
  if n <= 0 then return '', false end
  return table.concat(chars, '', 1, n), false
end
local function blink(t) return math.floor(t / 400) % 2 == 0 end
local function set_col(c, key, hex) c.cols[key] = rgb(hex) end
local function bg(c, hex)
  local v = rgb(hex)
  for i = 0, 512 * 384 - 1 do c.pix[i] = v end
end
local function dither(c, x, y, w, h)
  local b, wc = rgb('000000'), rgb('FFFFFF')
  for yy = math.max(0, y), math.min(383, y + h - 1) do
    for xx = math.max(0, x), math.min(511, x + w - 1) do
      c.pix[yy * 512 + xx] = ((xx + yy) % 2 == 0) and wc or b
    end
  end
end
local function fill_all(c, hex)
  local v = rgb(hex)
  for i = 0, 512 * 384 - 1 do c.pix[i] = v end
end

-- 16x16 1-bit icons for the mono 'extension parade' (own designs).
local ICONS = {
  gear = { '......XXXX......', '......X..X......', '..XX.XX..XX.XX..', '..X.XX....XX.X..', '...X........X...', '..XX..XXXX..XX..', 'XXX..X....X..XXX', 'X....X....X....X', 'X....X....X....X', 'XXX..X....X..XXX', '..XX..XXXX..XX..', '...X........X...', '..X.XX....XX.X..', '..XX.XX..XX.XX..', '......X..X......', '......XXXX......' },
  antenna = { 'X..............X', '.X............X.', '..X..........X..', '...X........X...', '....X......X....', '.....X....X.....', '......X..X......', '.......XX.......', '..XXXXXXXXXXXX..', '..X..........X..', '..X.XXXXXXXX.X..', '..X.X......X.X..', '..X.X......X.X..', '..X.XXXXXXXX.X..', '..X..........X..', '..XXXXXXXXXXXX..' },
  list = { '................', 'XXXXXXXXXXXXXXXX', 'X..............X', 'X.XX.XXXXXXXXX.X', 'X..............X', 'X.XX.XXXXXXX...X', 'X..............X', 'X.XX.XXXXXXXXX.X', 'X..............X', 'X.XX.XXXXX.....X', 'X..............X', 'X.XX.XXXXXXXX..X', 'X..............X', 'XXXXXXXXXXXXXXXX', '................', '................' },
  star = { '.......XX.......', '.......XX.......', '......X..X......', '......X..X......', 'XXXXXXX..XXXXXXX', '.X............X.', '..X..........X..', '...X........X...', '....X......X....', '...X........X...', '...X...XX...X...', '..X...X..X...X..', '..X..X....X..X..', '.X..X......X..X.', '.XXX........XXX.', '................' },
  chip = { '...X.X.X.X.X....', '..XXXXXXXXXXX...', 'XXX.........XXX.', '..X.XXXXXXX.X...', 'XXX.X.....X.XXX.', '..X.X.....X.X...', 'XXX.X.....X.XXX.', '..X.X.....X.X...', 'XXX.XXXXXXX.XXX.', '..X.........X...', '..XXXXXXXXXXX...', '...X.X.X.X.X....', '................', '................', '................', '................' },
  pad = { '................', '................', '..XXXXXXXXXXXX..', '.X............X.', 'X...X......X...X', 'X..XXX....X.X..X', 'X...X......X...X', 'X..........X...X', 'X.....XXXX.....X', '.X...X....X...X.', '..XXX......XXX..', '................', '................', '................', '................', '................' },
  font = { '................', '......XXXX......', '.....XX..XX.....', '.....X....X.....', '....XX....XX....', '....X......X....', '...XXXXXXXXXX...', '...X........X...', '..XX........XX..', '..X..........X..', '.XXX........XXX.', '................', '................', '................', '................', '................' },
}
local function icon(c, name, x, y, crossed)
  local rows = ICONS[name]
  if not rows then return end
  local blk, wht = rgb('000000'), rgb('FFFFFF')
  for r = 1, 16 do
    local s = rows[r]
    for col = 1, 16 do
      local on = s:sub(col, col) == 'X'
      c.pix[(y + r - 1) * 512 + x + col - 1] = on and blk or wht
    end
  end
  if crossed then for i = 0, 15 do c.pix[(y + i) * 512 + x + i] = blk; c.pix[(y + i) * 512 + x + 15 - i] = blk end end
end
local function rounded_box(c, x, y, w, h)
  c:fill(x + 2, y + 2, w, h, 'frame')
  c:fill(x, y, w, h, 'bg'); c:frame(x, y, w, h, 'frame')
  for _, p in ipairs({ { x, y }, { x + w - 1, y }, { x, y + h - 1 }, { x + w - 1, y + h - 1 } }) do c.pix[p[2] * 512 + p[1]] = rgb('FFFFFF') end
end

function M.new(env)
  env = env or {}
  local Bitmap = env.Bitmap or require('bitmap')
  local Mascot = env.Mascot
  if Mascot == nil then local ok, m = pcall(require, 'mascot'); if ok then Mascot = m end end
  local api = {}
  local function new_canvas(theme) return Bitmap.new(theme, {}) end

  local S = {}
  S.dos386 = function(c, x, t)
    local version = trim(x.version_label or x.version)
    if t < 1500 then
      fill_all(c, '000000'); set_col(c, 'post', 'AAAAAA'); set_col(c, 'hi', 'FFFFFF'); set_col(c, 'ylw', 'FFFF55')
      if Mascot then local f = Mascot.frame('idle_sleek', t); local mw = Mascot.size('dos386', f, 2); Mascot.bitmap(c, 'dos386', f, 504 - mw, 6, 2) end
      c:text(8, 8, 'TernBIOS' .. (version ~= '' and (' v' .. version) or '') .. '  (C) 2026 Tern TV Project', 'hi')
      if x.cpu and x.cpu ~= '' then c:text(8, 24, tostring(x.cpu), 'post') end
      if x.mem_kb then
        local mem = math.floor(x.mem_kb * clamp((t - 150) / 650, 0, 1))
        if t >= 150 then c:text(8, 56, string.format('Memory Test : %8dK %s', mem, (t > 800) and 'OK' or ''), 'post') end
      end
      local rows = {
        { 850, x.storage and ('Detecting Storage .. ' .. x.storage) or nil },
        { 980, x.display and ('Detecting Display .. ' .. x.display) or nil },
        { 1110, x.pad and ('Detecting Gamepad .. ' .. x.pad) or nil },
        { 1240, x.net and ('Detecting Network .. ' .. x.net) or nil },
      }
      for i, r in ipairs(rows) do if r[2] and t >= r[1] then c:text(8, 72 + i * 16, r[2], 'post') end end
      c:text(8, 352, 'Press any key to skip  ·  SELECT = SETUP', 'ylw')
    elseif t < 2700 then
      fill_all(c, '000000'); set_col(c, 'post', 'AAAAAA')
      c:text(8, 8, 'Starting TERN-DOS...', 'post')
      local lines = {}
      lines[#lines + 1] = { 1650, 'C:\\>TYPE CONFIG.SYS' }
      lines[#lines + 1] = { 1830, 'DEVICE=MPV.SYS /HWDEC=' .. tostring(x.hwdec_dos or 'OFF') }
      lines[#lines + 1] = { 1900, 'DEVICE=FONTS.SYS UNIFONT FUSION' }
      if x.sources then lines[#lines + 1] = { 1970, 'SOURCES=' .. tostring(x.sources) } end
      if x.source and x.source ~= '' then lines[#lines + 1] = { 2040, 'C:\\>TERNTV /SOURCE=' .. x.source:upper() } end
      if x.channels and x.groups then lines[#lines + 1] = { 2380, 'Loading ' .. x.channels .. ' channels in ' .. x.groups .. ' groups ...... OK' } end
      if x.resume and x.resume ~= '' then lines[#lines + 1] = { 2540, 'Resuming ' .. x.resume } end
      local y = 40
      for _, l in ipairs(lines) do
        if t >= l[1] then
          local s, done = typed(l[2], t, l[1], (l[2]:sub(1, 3) == 'C:\\') and 100 or 400)
          c:text(8, y, s .. ((not done and blink(t)) and '_' or ''), 'post')
        end
        y = y + 16
      end
    else
      fill_all(c, '000000')
      local rows = math.floor(clamp((t - 2700) / 300, 0, 1) * 24)
      c:fill(0, 0, 512, rows * 16, 'bg')
      if rows >= 2 then c:fill(4, 4, 504, 24, 'panel2'); c:frame(4, 4, 504, 24, 'frame'); c:text(10, 8, 'Tern TV', 'title') end
    end
  end

  S.amber = function(c, x, t)
    bg(c, '120900')
    if t < 350 then
      local w = math.floor(512 * clamp(t / 300, 0.02, 1))
      c:fill(math.floor((512 - w) / 2), 190, w, 2, 'accent')
      return
    end
    local lvl = clamp((t - 350) / 300, 0.35, 1)
    set_col(c, 'ph', string.format('%02X%02X%02X', math.floor(255 * lvl), math.floor(200 * lvl), math.floor(64 * lvl)))
    set_col(c, 'phh', string.format('%02X%02X%02X', math.floor(255 * lvl), math.floor(214 * lvl), math.floor(100 * lvl)))
    local L = {}
    L[#L + 1] = { 400, 'TERN TERMINAL VT-512        SELF TEST OK', 0 }
    local romline = 'ROM' .. (x.version and (' ' .. tostring(x.version_label or x.version)) or '') .. (x.mem_mb and ('   ' .. x.mem_mb .. ' MB') or '') .. (x.display and ('   ' .. x.display) or '')
    L[#L + 1] = { 520, romline, 0 }
    L[#L + 1] = { 700, 'CONNECTING TO HOST ............ OK', 0 }
    L[#L + 1] = { 900, 'login: tern', 12 }
    if x.last_run and x.last_run ~= '' then L[#L + 1] = { 1350, 'Last login: ' .. x.last_run .. ' on tty1', 0 } end
    if x.source and x.source ~= '' then L[#L + 1] = { 1500, '$ terntv --source ' .. x.source .. ' --resume', 60 } end
    if x.channels and x.groups and x.sources then L[#L + 1] = { 2330, '  ' .. x.channels .. ' channels · ' .. x.groups .. ' groups · ' .. x.sources .. ' sources', 0 } end
    if x.resume and x.resume ~= '' then L[#L + 1] = { 2450, '  resume: ' .. x.resume, 0 } end
    local y = 24
    for i, l in ipairs(L) do
      if t >= l[1] then
        local s, done = l[2], true
        if l[3] > 0 then
          local pre = l[2]:match('^(.-: )') or l[2]:match('^(%$ )') or ''
          local body = l[2]:sub(#pre + 1)
          local typedb; typedb, done = typed(body, t, l[1] + 150, l[3])
          s = pre .. (typedb or '')
        end
        local cur = (not done or (i == #L and t > 2500)) and blink(t)
        c:text(16, y, s .. (cur and '█' or ''), (i <= 2) and 'phh' or 'ph')
      end
      y = y + 20
    end
    if t > 2650 then
      local k = clamp((t - 2650) / 350, 0, 1)
      c:fill(0, 384 - math.floor(384 * k), 512, math.floor(384 * k), 'bg')
    end
  end

  S.green = function(c, x, t)
    bg(c, '000C00'); set_col(c, 'okc', '55FF55'); set_col(c, 'lg', 'A0FFA0'); set_col(c, 'dm', '6EC86E')
    local tb = tonumber(x.t_boot) or 0
    local L = {}
    if x.version then L[#L + 1] = { 0, string.format('[%12.6f] Booting Tern TV %s', tb, tostring(x.version_label or x.version)), 'lg' } end
    if x.stack then L[#L + 1] = { 120, string.format('[%12.6f] %s', tb + 0.0041, x.stack), 'dm' } end
    if x.mem_mb then L[#L + 1] = { 240, string.format('[%12.6f] Memory: %dM available', tb + 0.0105, x.mem_mb), 'dm' } end
    if x.pad then L[#L + 1] = { 360, string.format('[%12.6f] input: %s', tb + 0.0127, x.pad), 'dm' } end
    if x.fs then L[#L + 1] = { 520, '[  OK  ] Mounted /storage/roms (' .. x.fs .. ').', 'ok' } end
    if x.theme_name then L[#L + 1] = { 720, '[  OK  ] Loaded settings: theme ' .. x.theme_name .. '.', 'ok' } end
    if x.sources then L[#L + 1] = { 920, '[  OK  ] Loaded ' .. x.sources .. ' channel sources.', 'ok' } end
    if x.channels then L[#L + 1] = { 1120, '[  OK  ] Reached target ' .. x.channels .. ' channels.', 'ok' } end
    if x.hwdec_txt then L[#L + 1] = { 1320, '[  OK  ] Started hardware decode: ' .. x.hwdec_txt .. '.', 'ok' } end
    if x.resume and x.resume ~= '' then L[#L + 1] = { 2100, '[  OK  ] Started 恢复频道 ' .. x.resume .. '.', 'ok' } end
    local y, shown = 10, 0
    for _, l in ipairs(L) do if t >= l[1] then shown = shown + 1 end end
    for i = 1, shown do
      local l = L[i]
      if l[3] == 'ok' then
        local nx = c:text(8, y, '[', 'lg'); nx = c:text(nx, y, '  OK  ', 'okc'); c:text(nx, y, ']' .. l[2]:sub(9), 'lg')
      else c:text(8, y, l[2], l[3]) end
      y = y + 18
    end
    if t >= 1520 and t < 2100 then
      local sp = ({ '*     ', ' *    ', '  *   ', '   *  ', '    * ', '     *', '    * ', '   *  ', '  *   ', ' *    ' })[math.floor(t / 80) % 10 + 1]
      local nx = c:text(8, y, '[', 'lg'); nx = c:text(nx, y, sp, 'okc')
      c:text(nx, y, string.format('] A start job is running for %s (%.1fs)', tostring(x.resume or '准备就绪'), (t - 1520) / 1000), 'lg')
    end
    if t > 2300 then c:text(8, y + 8, 'Tern TV login: (自动) 准备就绪' .. (blink(t) and '█' or ''), 'lg') end
  end

  S.mono = function(c, x, t)
    dither(c, 0, 0, 512, 384)
    if t < 700 then
      if Mascot then local f = 'perch_sleek'; local mw, mh = Mascot.size('mono', f, 3); c:fill(math.floor((512 - mw) / 2) - 6, 150 - 6, mw + 12, mh + 12, 'bg'); c:frame(math.floor((512 - mw) / 2) - 6, 150 - 6, mw + 12, mh + 12, 'frame'); Mascot.bitmap(c, 'mono', f, math.floor((512 - mw) / 2), 150, 3) end
      return
    end
    local bx, by, bw, bh = 136, 132, 240, 96
    rounded_box(c, bx, by, bw, bh)
    local title = '欢迎使用 Tern TV'
    c:text(bx + math.floor((bw - c:width(title)) / 2), by + 18, title, 'text')
    if x.channels and x.source then
      local sub = x.channels .. ' 个频道 · ' .. x.source
      c:text(bx + math.floor((bw - c:width(sub)) / 2), by + 40, sub, 'dim')
    end
    local icons = { { 'gear', false }, { 'antenna', false }, { 'list', false }, { 'star', false }, { 'font', false }, { 'pad', false }, { 'chip', not x.hwdec_on } }
    local n = clamp(math.floor((t - 900) / 220) + 1, 0, #icons)
    c:frame(bx + 30, by + 66, bw - 60, 10, 'frame')
    c:fill(bx + 32, by + 68, math.floor((bw - 64) * n / #icons), 6, 'frame')
    for i = 1, n do icon(c, icons[i][1], 8 + (i - 1) * 22, 384 - 24, icons[i][2]) end
    if t > 2600 then
      c:fill(0, 0, 512, 20, 'bg'); c:fill(0, 20, 512, 1, 'frame')
      c:text(10, 2, 'Tern TV   频道   线路   设置', 'text')
    end
  end

  -- Goodbye frames (times are ms after A on 退出; no speed scaling).
  local function crt_off(c, t, t0, hexdot)
    local pix = c.pix
    local okffi, ffi = pcall(require, 'ffi')
    local u = clamp((t - t0) / 220, 0, 1)
    local copy = {}
    if okffi then copy = ffi.new('uint32_t[?]', 512 * 384); ffi.copy(copy, pix, 512 * 384 * 4) end
    local bgc = rgb('000000')
    local hgt = math.max(2, math.floor(384 * (1 - u)))
    for y = 0, 383 do
      local yy = y - math.floor((384 - hgt) / 2)
      for x = 0, 511 do
        if yy >= 0 and yy < hgt then pix[y * 512 + x] = copy[math.floor(yy * 384 / hgt) * 512 + x] or bgc else pix[y * 512 + x] = bgc end
      end
    end
    if u >= 1 then
      local v = clamp((t - t0 - 220) / 180, 0, 1)
      for i = 0, 512 * 384 - 1 do pix[i] = bgc end
      local wl = math.floor(512 * (1 - v)); local cy = 192
      c:fill_hex(math.floor((512 - wl) / 2), cy - 1, math.max(4, wl), 2, hexdot)
      if v >= 1 then
        local k = clamp((t - t0 - 400) / 250, 0, 1)
        if k < 1 then local s = math.floor(4 * (1 - k)) + 1; c:fill_hex(256 - s, cy - s, 2 * s, 2 * s, hexdot) end
      end
    end
  end
  local function dither_level(c, level)
    local b = rgb('000000')
    for y = 0, 383 do for x = 0, 511 do
      local m = (level >= 3) or (level == 2 and (x + y) % 2 == 0) or (level == 1 and x % 2 == 0 and y % 2 == 0)
      if m then c.pix[y * 512 + x] = b end
    end end
  end
  local Q = {}
  -- AUDIT-7 U1: the DOS 386 goodbye used to wipe 'bg' (the theme's own blue)
  -- over an empty blue canvas, so the first 250 ms was a frozen blue screen.
  -- Paint the list screen that was on display first (header, tabs, both panes,
  -- channel rows, side panel and footer in the DOS palette), then wipe it
  -- top-down with black so the transition visibly closes the list.
  local function draw_dos_list(c, x)
    -- AUDIT-8 V6: wipe the real list captured by retroview.draw_bitmap_list,
    -- not the old hard-coded 频道 01..15 snapshot.  The fallback below is only
    -- used when no DOS list frame was ever captured (standalone previews/tests).
    local snap = env.last_list_pix
    if snap and env.last_list_theme == 'dos386' then
      local ok, ffi = pcall(require, 'ffi')
      if ok and ffi then
        local copied = pcall(function() ffi.copy(c.pix, snap, 512 * 384 * 4) end)
        if copied then return end
      end
    end
    x = x or {}
    c:fill(0, 0, 512, 384, 'bg')
    c:fill(0, 0, 512, 52, 'panel2')
    local headX = 4
    if Mascot then
      local mw, mh = Mascot.size('dos386', 'sleek', 1)
      Mascot.bitmap(c, 'dos386', 'sleek', 4, math.floor(5 + (16 - mh) / 2), 1)
      headX = 4 + mw + 5
    end
    c:text(headX, 5, 'Tern TV', 'title')
    local right = '第 1 / 4 组'
    c:text(508 - c:width(right), 5, right, 'accent')
    local tx = 4
    for i, label in ipairs({ '收藏', '最近', '分组' }) do
      if i == 3 then c:text(tx, 29, label, 'title'); c:fill(tx - 2, 46, c:width(label) + 4, 2, 'accent')
      else c:text(tx, 29, label, 'accent') end
      tx = tx + c:width(label) + 10
    end
    c:fill(4, 49, 504, 1, 'dim')
    c:frame(2, 52, 310, 300, 'frame')
    c:frame(316, 52, 194, 300, 'frame')
    for i = 1, 15 do
      local y = 57 + (i - 1) * 19
      local sel = (i == 1)
      if sel then c:fill(3, y - 1, 308, 18, 'focusBg') end
      local fg = sel and 'focusFg' or 'text'
      local num = i < 10 and ('0' .. tostring(i)) or tostring(i)
      c:text(8, y, num, sel and 'focusFg' or 'dim')
      c:text(28, y, '频道 ' .. num, fg)
      if i == 1 then c:text(300 - c:width('1 条线路'), y, '1 条线路', fg) end
    end
    c:text(322, 58, '频道 01', 'title')
    c:text(322, 80, '分组', 'accent')
    c:text(322, 100, '1 条线路', 'text')
    c:text(322, 120, '上次播放', 'accent')
    c:fill(0, 364, 512, 20, 'panel2'); c:frame(0, 364, 512, 20, 'frame')
    c:text(4, 367, 'A 播放  X 线路  Y 收藏  ←→ 分组  L1/R1 翻页  START 菜单', 'text')
  end
  Q.dos386 = function(c, x, t)
    if t < 250 then
      -- AUDIT-7 U1: list first, then black wipe (was bg-on-blue = invisible).
      draw_dos_list(c, x)
      c:fill_hex(0, 0, 512, math.floor(384 * t / 250), '000000')
      return
    end
    fill_all(c, '000000'); set_col(c, 'g', 'AAAAAA')
    c:text(8, 8, x.saved and 'Saving settings ............ OK' or 'Saving settings ............ 保存失败', 'g')
    if t >= 350 then local s = typed('C:\\>EXIT', t, 350, 40); c:text(8, 24, s, 'g') end
    if t >= 650 then c:text(8, 48, tostring(x.bye or '晚安') .. '。下次见。', 'g') end
    if t >= 650 and math.floor(t / 300) % 2 == 0 then c:fill(8, 80, 8, 2, 'g') end
  end
  Q.amber = function(c, x, t)
    fill_all(c, '120900'); set_col(c, 'ph', 'FFC840')
    c:text(16, 24, '$ ' .. (typed('logout', t, 0, 30) or ''), 'ph')
    if t >= 260 then c:text(16, 44, x.saved and 'settings saved.' or '保存失败', 'ph') end
    if t >= 340 then c:text(16, 64, 'Connection closed. ' .. tostring(x.bye or '晚安') .. '。', 'ph') end
    if t >= 520 then crt_off(c, t, 520, 'FFD664') end
  end
  Q.green = function(c, x, t)
    fill_all(c, '000C00'); set_col(c, 'okc', '55FF55'); set_col(c, 'lg', 'A0FFA0')
    local L = { { 0, x.saved and 'Saved settings.' or '保存失败。' }, { 110, 'Stopped 频道列表.' }, { 220, 'Reached target 关机 · ' .. tostring(x.bye or '晚安') .. '.' } }
    for i, l in ipairs(L) do
      if t >= l[1] then local y = 10 + (i - 1) * 18; local nx = c:text(8, y, '[', 'lg'); nx = c:text(nx, y, '  OK  ', 'okc'); c:text(nx, y, '] ' .. l[2], 'lg') end
    end
    if t >= 420 then crt_off(c, t, 420, 'A0FFA0') end
  end
  Q.mono = function(c, x, t)
    for y = 0, 383 do for xx = 0, 511 do c.pix[y * 512 + xx] = ((xx + y) % 2 == 0) and rgb('FFFFFF') or rgb('000000') end end
    local bx, by, bw, bh = 156, 150, 200, 70
    c:fill(bx + 2, by + 2, bw, bh, 'frame'); c:fill(bx, by, bw, bh, 'bg'); c:frame(bx, by, bw, bh, 'frame')
    local msg = (t < 300) and (x.saved and '正在保存设置…' or '保存失败') or (tostring(x.bye or '晚安') .. '，回头见。')
    c:text(bx + math.floor((bw - c:width(msg)) / 2), by + 26, msg, 'text')
    if t >= 500 then dither_level(c, math.min(3, 1 + math.floor((t - 500) / 120))) end
  end

  function api.draw_boot(theme, ctx, t_ms, opts)
    local c = new_canvas(theme)
    local fn = S[theme] or S.dos386
    fn(c, ctx or {}, tonumber(t_ms) or 0)
    return c
  end
  function api.draw_quit(theme, ctx, t_ms)
    local c = new_canvas(theme)
    local fn = Q[theme] or Q.dos386
    fn(c, ctx or {}, tonumber(t_ms) or 0)
    return c
  end
  api.duration = 3000
  api.quit_duration = 1000
  return api
end

return M
