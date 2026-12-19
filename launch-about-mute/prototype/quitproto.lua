-- SPDX-License-Identifier: GPL-3.0-or-later
-- Prototype: themed quit dialog + short goodbye, on the real Tern TV canvas.
package.path = "./src/?.lua;../src/?.lua;../../src/?.lua;" .. package.path
local bit, ffi = require("bit"), require("ffi")
local Bitmap, Mascot = require("bitmap"), require("mascot")
local VW, VH = 512, 384
local function rgb(hex) return bit.bor(tonumber(hex:sub(5,6),16), bit.lshift(tonumber(hex:sub(3,4),16), 8), bit.lshift(tonumber(hex:sub(1,2),16), 16), bit.lshift(255, 24)) end
local function col(c, k, hex) c.cols[k] = rgb(hex) end
local function clamp(v, a, b) return math.max(a, math.min(b, v)) end
local function typed(s, t, at, cps)
  if t < at then return nil end
  local n, chars = math.floor((t - at) * cps / 1000), {}
  for ch in s:gmatch("[%z\1-\127\194-\244][\128-\191]*") do chars[#chars + 1] = ch end
  if n >= #chars then return s, true end
  return table.concat(chars, "", 1, n), false
end
local function blink(t) return math.floor(t / 300) % 2 == 0 end

-- Sample values (the app has them all: today's watch time, last channel, clock).
local X = { watched = "48 分钟", last = "CCTV-1 综合", bye = "晚安", saved = true }

-- A plain list screen for context (header + rows), in the theme's own palette.
local CH = { "CCTV-1 综合", "CCTV-2 财经", "CCTV-3 综艺", "CCTV-4 中文国际", "CCTV-5 体育", "CCTV-6 电影", "CCTV-7 国防军事", "CCTV-8 电视剧", "CCTV-9 纪录", "CCTV-10 科教", "CCTV-11 戏曲", "CCTV-12 社会与法", "CCTV-13 新闻" }
local function list(c)
  c:frame(0, 0, 512, 384, "frame"); c:fill(4, 4, 504, 24, "panel2"); c:frame(4, 4, 504, 24, "frame")
  c:text(10, 8, "Tern TV", "title"); c:text(508 - c:width("央视"), 8, "央视", "accent")
  for i, n in ipairs(CH) do
    local y = 36 + (i - 1) * 24
    if i == 1 then c:fill(8, y - 2, 496, 20, "focusBg"); c:text(14, y, n, "focusFg") else c:text(14, y, n, "text") end
  end
end
-- The quit dialog: title, one real line about today, buttons, mascot.
local function dialog(c, theme, sel)
  local x, y, w, h = 86, 120, 340, 132
  if theme == "dos386" then c:fill(x + 8, y + 8, w, h, "panel2"); col(c, "shadow", "000000"); c:fill(x + 8, y + 8, w, h, "shadow") end
  if theme == "mono" then c:fill(x + 3, y + 3, w, h, "frame") end
  c:fill(x, y, w, h, "panel"); c:frame(x, y, w, h, "frame"); c:frame(x + 2, y + 2, w - 4, h - 4, "frame")
  c:text(x + 16, y + 14, "退出 Tern TV？", "title")
  c:text(x + 16, y + 40, "今天看了 " .. X.watched .. " · 最后：" .. X.last, "dim")
  local function btn(bx, label, on)
    local bw = c:width(label) + 24
    if on then c:fill(bx, y + 82, bw, 24, "focusBg"); c:text(bx + 12, y + 86, label, "focusFg")
    else c:frame(bx, y + 82, bw, 24, "frame"); c:text(bx + 12, y + 86, label, "text") end
  end
  btn(x + 16, "继续看", sel == 1); btn(x + 112, "退出", sel == 2)
  if Mascot then local f = "perch_sleek"; local mw, mh = Mascot.size(theme, f, 2); Mascot.bitmap(c, theme, f, x + w - mw - 12, y + h - mh - 8, 2) end
end
-- CRT power-off: picture squeezes to a bright line, then a dot that fades.
local function crt_off(c, t, t0, hexdot)
  local pix = c.pix
  local u = clamp((t - t0) / 220, 0, 1)                  -- squeeze
  local copy = ffi.new("uint32_t[?]", VW * VH); ffi.copy(copy, pix, VW * VH * 4)
  local bgc = rgb("000000")
  local hgt = math.max(2, math.floor(VH * (1 - u)))
  for y = 0, VH - 1 do
    local yy = y - math.floor((VH - hgt) / 2)
    for x = 0, VW - 1 do
      if yy >= 0 and yy < hgt then pix[y * VW + x] = copy[math.floor(yy * VH / hgt) * VW + x] else pix[y * VW + x] = bgc end
    end
  end
  if u >= 1 then
    local v = clamp((t - t0 - 220) / 180, 0, 1)            -- line shrinks to a dot
    for i = 0, VW * VH - 1 do pix[i] = bgc end
    local wl = math.floor(VW * (1 - v)) ; local cy = VH / 2
    c:fill_hex(math.floor((VW - wl) / 2), cy - 1, math.max(4, wl), 2, hexdot)
    if v >= 1 then
      local k = clamp((t - t0 - 400) / 250, 0, 1)
      if k < 1 then local s = math.floor(4 * (1 - k)) + 1; c:fill_hex(VW / 2 - s, cy - s, 2 * s, 2 * s, hexdot) end
    end
  end
end
local function dither_level(c, level)                       -- 0 = none .. 3 = black
  local b = rgb("000000")
  for y = 0, VH - 1 do for x = 0, VW - 1 do
    local m = (level >= 3) or (level == 2 and (x + y) % 2 == 0) or (level == 1 and x % 2 == 0 and y % 2 == 0)
    if m then c.pix[y * VW + x] = b end
  end end
end

local S = {}
-- Times in ms after A on 退出 (standard speed). Settings are saved at t=0.
S.dos386 = function(c, t)
  if t < 250 then list(c); col(c, "blk", "000000"); c:fill(0, 0, VW, math.floor(VH * t / 250), "blk"); return end
  for i = 0, VW * VH - 1 do c.pix[i] = rgb("000000") end
  col(c, "g", "AAAAAA")
  c:text(8, 8, "Saving settings ............ OK", "g")
  if t >= 350 then local s = typed("C:\\>EXIT", t, 350, 40); c:text(8, 24, s, "g") end
  if t >= 650 then c:text(8, 48, X.bye .. "。下次见。", "g") end
  if t >= 650 and blink(t) then c:fill(8, 80, 8, 2, "g") end
end
S.amber = function(c, t)
  for i = 0, VW * VH - 1 do c.pix[i] = rgb("120900") end
  col(c, "ph", "FFC840")
  c:text(16, 24, "$ " .. (typed("logout", t, 0, 30) or ""), "ph")
  if t >= 260 then c:text(16, 44, "settings saved.", "ph") end
  if t >= 340 then c:text(16, 64, "Connection closed. " .. X.bye .. "。", "ph") end
  if t >= 520 then crt_off(c, t, 520, "FFD664") end
end
S.green = function(c, t)
  for i = 0, VW * VH - 1 do c.pix[i] = rgb("000C00") end
  col(c, "okc", "55FF55"); col(c, "lg", "A0FFA0")
  local L = { { 0, "Saved settings." }, { 110, "Stopped 频道列表." }, { 220, "Reached target 关机 · " .. X.bye .. "." } }
  for i, l in ipairs(L) do
    if t >= l[1] then local y = 10 + (i - 1) * 18; local nx = c:text(8, y, "[", "lg"); nx = c:text(nx, y, "  OK  ", "okc"); c:text(nx, y, "] " .. l[2], "lg") end
  end
  if t >= 420 then crt_off(c, t, 420, "A0FFA0") end
end
S.mono = function(c, t)
  for y = 0, VH - 1 do for x = 0, VW - 1 do c.pix[y * VW + x] = ((x + y) % 2 == 0) and rgb("FFFFFF") or rgb("000000") end end
  local x, y, w, h = 156, 150, 200, 70
  c:fill(x + 2, y + 2, w, h, "frame"); c:fill(x, y, w, h, "bg"); c:frame(x, y, w, h, "frame")
  local msg = (t < 300) and "正在保存设置…" or (X.bye .. "，回头见。")
  c:text(x + math.floor((w - c:width(msg)) / 2), y + 26, msg, "text")
  if t >= 500 then dither_level(c, math.min(3, 1 + math.floor((t - 500) / 120))) end
end

local function draw(theme, t, mode)
  local c = Bitmap.new(theme, {})
  if mode == "dialog" then list(c); dialog(c, theme, 1)
  elseif mode == "dialog2" then list(c); dialog(c, theme, 2)
  else S[theme](c, t) end
  return c
end
local theme, outdir = arg[1], arg[2]
local function dump(c, name) local f = io.open(outdir .. "/" .. name, "wb"); f:write(ffi.string(c.pix, VW * VH * 4)); f:close() end
dump(draw(theme, 0, "dialog"), theme .. "_dialog.raw")
local i = 0
-- 0.6 s of dialog (focus moves to 退出), then the goodbye at 12.5 fps
for k = 0, 4 do dump(draw(theme, 0, "dialog"), string.format("%s_q_%04d.raw", theme, i)); i = i + 1 end
for k = 0, 2 do dump(draw(theme, 0, "dialog2"), string.format("%s_q_%04d.raw", theme, i)); i = i + 1 end
for t = 0, 1000, 80 do dump(draw(theme, t), string.format("%s_q_%04d.raw", theme, i)); i = i + 1 end
print(theme, i)
