-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV Phase 2b — pixel-exact retro bitmap canvas using overlay-add BGRA.
-- Virtual canvas 512x384, nearest x2 to 1024x768. Glyphs: generated 16px Unifont.
local bit = require("bit")
local ffi = require("ffi")
local UNIFONT = require("glyphs_unifont")
local FUSION = nil
do local ok, mod = pcall(require, "glyphs_fusion"); if ok then FUSION = mod end end
local FALLBACK = nil
local fallback_tried = false
local function fallback_glyph(cp)
  if not fallback_tried then
    fallback_tried = true
    local ok, mod = pcall(require, "glyphs_fallback")
    if ok then
      FALLBACK = mod
      if mp and mp.msg then mp.msg.info("bitmap: fallback glyph atlas loaded") end
    end
  end
  return FALLBACK and FALLBACK[cp] or nil
end

local W, H = 1024, 768
local VW, VH = 512, 384

local PAL = {
  -- UI-UX.md §7: raised weak colours (DOS danger FFAAAA, amber dim C88200, green dim 6EC86E).
  dos386 = { bg={0,0,170}, panel={0,0,170}, panel2={0,0,140}, frame={170,170,170}, text={255,255,255}, dim={170,170,170}, accent={0,170,170}, title={255,255,85}, focusBg={0,170,170}, focusFg={0,0,0}, warn={255,255,85}, danger={255,170,170}, ok={85,255,85} },
  amber = { bg={18,9,0}, panel={24,12,0}, panel2={36,18,0}, frame={255,176,0}, text={255,200,64}, dim={200,130,0}, accent={255,176,0}, title={255,214,100}, focusBg={255,176,0}, focusFg={24,12,0}, warn={255,214,100}, danger={255,120,60}, ok={255,200,64} },
  green = { bg={0,12,0}, panel={0,20,0}, panel2={0,32,0}, frame={85,255,85}, text={160,255,160}, dim={110,200,110}, accent={85,255,85}, title={200,255,200}, focusBg={85,255,85}, focusFg={0,20,0}, warn={220,255,140}, danger={255,120,120}, ok={140,255,140} },
  mono = { bg={255,255,255}, panel={255,255,255}, panel2={255,255,255}, frame={0,0,0}, text={0,0,0}, dim={64,64,64}, accent={0,0,0}, title={0,0,0}, focusBg={0,0,0}, focusFg={255,255,255}, warn={0,0,0}, danger={0,0,0}, ok={0,0,0} },
}

pcall(ffi.cdef, [[
int open(const char *pathname, int flags, ...);
long write(int fd, const void *buf, unsigned long count);
int close(int fd);
]])

local M = { W = W, H = H, VW = VW, VH = VH, PAL = PAL }

local Canvas = {}
Canvas.__index = Canvas

-- N11: every retro frame used to allocate a new 0.75 MB pix buffer and a new
-- 3.15 MB output buffer (3.9 MB per key press).  Rendering is strictly
-- one-frame-at-a-time, so reuse one pair of module-level buffers instead.
local SHARED_PIX, SHARED_OUT = nil, nil
local function shared_buffers()
  if not SHARED_PIX then
    SHARED_PIX = ffi.new("uint32_t[?]", VW * VH)
    SHARED_OUT = ffi.new("uint32_t[?]", W * H)
  end
  return SHARED_PIX, SHARED_OUT
end

local function c32(rgb)
  return bit.bor(rgb[3], bit.lshift(rgb[2], 8), bit.lshift(rgb[1], 16), bit.lshift(255, 24))
end

function M.new(theme, opts)
  local pal = PAL[theme] or PAL.dos386
  local self = setmetatable({ pal = pal, theme = theme or "dos386",
    glyphs = ((theme == "mono" and FUSION) or UNIFONT),
    scanlines = (opts and opts.scanlines) or false }, Canvas)
  self.pix, self.out = shared_buffers()
  local cols = {}
  for k, v in pairs(pal) do cols[k] = c32(v) end
  self.cols = cols
  self:clear()
  return self
end


function Canvas:clear()
  local pix, bg = self.pix, self.cols.bg
  for i = 0, VW * VH - 1 do pix[i] = bg end
end

function Canvas:fill(x, y, w, h, key)
  local c = self.cols[key or "panel"] or self.cols.text
  local x0 = math.max(0, x); local y0 = math.max(0, y)
  local x1 = math.min(VW - 1, x + w - 1); local y1 = math.min(VH - 1, y + h - 1)
  local pix = self.pix
  for yy = y0, y1 do
    local base = yy * VW
    for xx = x0, x1 do pix[base + xx] = c end
  end
end

-- Fill a rectangle with an arbitrary RRGGBB colour (used by mascot sprites).
function Canvas:fill_hex(x, y, w, h, hex)
  local r = tonumber(hex:sub(1, 2), 16) or 0
  local g = tonumber(hex:sub(3, 4), 16) or 0
  local b = tonumber(hex:sub(5, 6), 16) or 0
  local c = bit.bor(b, bit.lshift(g, 8), bit.lshift(r, 16), bit.lshift(255, 24))
  local x0 = math.max(0, x); local y0 = math.max(0, y)
  local x1 = math.min(VW - 1, x + w - 1); local y1 = math.min(VH - 1, y + h - 1)
  local pix = self.pix
  for yy = y0, y1 do
    local base = yy * VW
    for xx = x0, x1 do pix[base + xx] = c end
  end
end

function Canvas:frame(x, y, w, h, key)
  self:fill(x, y, w, 1, key)
  self:fill(x, y + h - 1, w, 1, key)
  self:fill(x, y, 1, h, key)
  self:fill(x + w - 1, y, 1, h, key)
end

local function next_cp(s, i)
  local b = s:byte(i)
  if not b then return nil end
  if b < 0x80 then return b, i + 1 end
  if b < 0xE0 then
    return bit.bor(bit.lshift(bit.band(b, 0x1F), 6), bit.band(s:byte(i + 1) or 0, 0x3F)), i + 2
  end
  if b < 0xF0 then
    return bit.bor(bit.lshift(bit.band(b, 0x0F), 12),
      bit.lshift(bit.band(s:byte(i + 1) or 0, 0x3F), 6),
      bit.band(s:byte(i + 2) or 0, 0x3F)), i + 3
  end
  return bit.bor(bit.lshift(bit.band(b, 0x07), 18),
    bit.lshift(bit.band(s:byte(i + 1) or 0, 0x3F), 12),
    bit.lshift(bit.band(s:byte(i + 2) or 0, 0x3F), 6),
    bit.band(s:byte(i + 3) or 0, 0x3F)), i + 4
end

-- Some full-height CJK glyphs end one pixel above the shared CJK baseline
-- (e.g. 组 row 14 while 分 row 15). Shift only tall CJK glyphs down to align
-- their ink bottom; do NOT touch thin strokes (一 / hyphen) - moving those
-- would turn a dash into an underscore.
local cjk_shift_cache = setmetatable({}, { __mode = "k" })
local function cjk_shift(cp, g)
  local sh = cjk_shift_cache[g]
  if sh ~= nil then return sh end
  if cp == 0x2190 or cp == 0x2192 then cjk_shift_cache[g] = -1; return -1 end
  if cp == 0x2191 then cjk_shift_cache[g] = -1; return -1 end
  if cp == 0x2193 then cjk_shift_cache[g] = 1; return 1 end
  local rows = g[2]; local top = nil; local bottom = 0
  for r = 0, 15 do
    if tonumber(rows:sub(r * 4 + 1, r * 4 + 4), 16) ~= 0 then
      if not top then top = r end
      bottom = r
    end
  end
  local h = top and (bottom - top + 1) or 0
  sh = 0
  if cp >= 0x2E80 and h >= 12 and bottom < 15 then sh = 15 - bottom end
  cjk_shift_cache[g] = sh
  return sh
end

-- Glyph lookup: active atlas, then the other bitmap atlas, then a lazily loaded
-- broad fallback atlas (Unifont CJK etc), then "?" from the active atlas.
local function glyph_for(self, cp)
  local g = self.glyphs[cp]
  if g then return g end
  if self.glyphs ~= UNIFONT then g = UNIFONT[cp]; if g then return g end end
  g = fallback_glyph(cp)
  if g then return g end
  return self.glyphs[63] or UNIFONT[63]
end

-- Draw a UTF-8 string at virtual pixel (x,y). Returns the x after the text.
function Canvas:text(x, y, s, key)
  local fg = self.cols[key or "text"] or self.cols.text
  local pix = self.pix
  local i = 1
  while i <= #s do
    local cp; cp, i = next_cp(s, i)
    local g = glyph_for(self, cp)
    local gw = g[1]; local rows = g[2]
    if x + gw > VW then break end
    local yy = y + cjk_shift(cp, g)
    local y0 = math.max(0, yy); local y1 = math.min(VH - 1, yy + 15)
    for r = y0 - yy, y1 - yy do
      local bits = tonumber(rows:sub(r * 4 + 1, r * 4 + 4), 16)
      if bits ~= 0 then
        local base = (yy + r) * VW + x
        for c = 0, gw - 1 do
          if bit.band(bits, bit.rshift(32768, c)) ~= 0 then pix[base + c] = fg end
        end
      end
    end
    x = x + gw
  end
  return x
end

function Canvas:width(s)
  local w = 0; local i = 1
  while i <= #s do local cp; cp, i = next_cp(s, i); local g = glyph_for(self, cp); w = w + g[1] end
  return w
end

-- Expand virtual buf (512x384) to 1024x768, write raw BGRA, then overlay-add.
function Canvas:present(path, id)
  local dst, src = self.out, self.pix
  local scanlines = self.scanlines
  for y = 0, VH - 1 do
    local sb = y * VW
    local d0 = (y * 2) * W
    local d1 = (y * 2 + 1) * W
    local scan = scanlines and (y % 2 == 1)
    if scan then
      for x = 0, VW - 1 do
        local v = src[sb + x]
        local a = bit.band(v, 0xFF000000)
        -- extract each channel to 0..255 before darkening, then restore its shift:
        -- subtracting a right-shifted masked field in place leaked low bits into adjacent channels (amber/green turned blue).
        local r = bit.band(bit.rshift(v, 16), 0xFF); r = r - bit.rshift(r, 3); r = bit.lshift(r, 16)
        local g = bit.band(bit.rshift(v, 8), 0xFF); g = g - bit.rshift(g, 3); g = bit.lshift(g, 8)
        local bl = bit.band(v, 0xFF); bl = bl - bit.rshift(bl, 3)
        v = bit.bor(a, r, g, bl)
        local o = d0 + x * 2
        dst[o] = v; dst[o + 1] = v
        dst[d1 + x * 2] = v; dst[d1 + x * 2 + 1] = v
      end
    else
      for x = 0, VW - 1 do
        local v = src[sb + x]
        local o = d0 + x * 2
        dst[o] = v; dst[o + 1] = v
        dst[d1 + x * 2] = v; dst[d1 + x * 2 + 1] = v
      end
    end
  end
  -- F19: the mode is a variadic argument, so pass it as C int (not a Lua double).
  local fd = ffi.C.open(path, 577, ffi.cast("int", 420)) -- O_WRONLY|O_CREAT|O_TRUNC, mode 0644
  if fd < 0 then return false, "open failed" end
  local n = ffi.C.write(fd, dst, W * H * 4)
  ffi.C.close(fd)
  if n ~= W * H * 4 then return false, "short write " .. tostring(n) end
  local ok, err = pcall(mp.commandv, "overlay-add", id or 57, 0, 0, path, 0, "bgra", W, H, W * 4)
  if not ok then return false, err end
  return true
end

M.Canvas = Canvas
return M
