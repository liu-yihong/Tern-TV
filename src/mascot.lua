-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV mascot: pixel sprites and theme palettes (generated; edit the art, not the colours, here).
-- Each sprite is a list of rows; '.' is transparent. Keys:
--   K cap  W white  G wing grey  D wing tips/tail  O bill  o bill shade  R feet  E eye
--   X antenna  C TV case  B TV bezel  S TV screen  n/a TV buttons  L outline (added by M.outlined)
-- Draw with integer scaling only (x2 on the 1024x768 screen = one retro pixel). No smoothing.
local M = {}

M.sprites = {
  sleek = {
    ".....KKKKKK..........",
    "...KKKKKKKKKK........",
    "..KKKKKKKKKKKK.......",
    ".KKKKKKKKKKKKKOO.....",
    "..KKKKKKKKEKKKOOOO...",
    ".KKKKKKKKKKKKKOOOOOOO",
    "...KKKKWWWWWWWoooo...",
    "...KKWWWWWWWWWoo.....",
    "...KWWWWWWWWWW.......",
    "...WWWWWWWWWW........",
    "...WWWWWWWWW.........",
    "..GGWWWWWWWW.........",
    ".GGGGWWWWWWW.........",
    ".GGGGGWWWWWW.........",
  },
  sleek_blink = {
    ".....KKKKKK..........",
    "...KKKKKKKKKK........",
    "..KKKKKKKKKKKK.......",
    ".KKKKKKKKKKKKKOO.....",
    "..KKKKKKKKKKKKOOOO...",
    ".KKKKKKKKKKKKKOOOOOOO",
    "...KKKKWWWWWWWoooo...",
    "...KKWWWWWWWWWoo.....",
    "...KWWWWWWWWWW.......",
    "...WWWWWWWWWW........",
    "...WWWWWWWWW.........",
    "..GGWWWWWWWW.........",
    ".GGGGWWWWWWW.........",
    ".GGGGGWWWWWW.........",
  },
  sleek_flick = {
    ".....KKKKKK..........",
    "...KKKKKKKKKK........",
    "K.KKKKKKKKKKKK.......",
    "..KKKKKKKKKKKKOO.....",
    "K.KKKKKKKKEKKKOOOO...",
    "..KKKKKKKKKKKKOOOOOOO",
    "...KKKKWWWWWWWoooo...",
    "...KKWWWWWWWWWoo.....",
    "...KWWWWWWWWWW.......",
    "...WWWWWWWWWW........",
    "...WWWWWWWWW.........",
    "..GGWWWWWWWW.........",
    ".GGGGWWWWWWW.........",
    ".GGGGGWWWWWW.........",
  },
  cute = {
    "......KKKKKK.......",
    "....KKKKKKKKKK.....",
    "...KKKKKKKKKKKK....",
    "..KKKKKKKKKKKKKK...",
    ".KKKKKKKKKKKKKKK...",
    "..KKKKKKKKEEKKKKOO.",
    ".KKKKKKKKKEEKKKOOOO",
    "..KKKKKKKKKKKKKoooo",
    "...KKKWWWWWWWWWoo..",
    "...KWWWWWWWWWWW....",
    "...WWWWWWWWWWWW....",
    "...WWWWWWWWWWW.....",
    "..GGWWWWWWWWWW.....",
    ".GGGGWWWWWWWWW.....",
    ".GGGGGWWWWWWWW.....",
  },
  cute_blink = {
    "......KKKKKK.......",
    "....KKKKKKKKKK.....",
    "...KKKKKKKKKKKK....",
    "..KKKKKKKKKKKKKK...",
    ".KKKKKKKKKKKKKKK...",
    "..KKKKKKKKEEKKKKOO.",
    ".KKKKKKKKEKKEKKOOOO",
    "..KKKKKKKKKKKKKoooo",
    "...KKKWWWWWWWWWoo..",
    "...KWWWWWWWWWWW....",
    "...WWWWWWWWWWWW....",
    "...WWWWWWWWWWW.....",
    "..GGWWWWWWWWWW.....",
    ".GGGGWWWWWWWWW.....",
    ".GGGGGWWWWWWWW.....",
  },
  cute_flick = {
    "......KKKKKK.......",
    "....KKKKKKKKKK.....",
    "...KKKKKKKKKKKK....",
    "K.KKKKKKKKKKKKKK...",
    "..KKKKKKKKKKKKKK...",
    "K.KKKKKKKKEEKKKKOO.",
    "..KKKKKKKKEEKKKOOOO",
    "..KKKKKKKKKKKKKoooo",
    "...KKKWWWWWWWWWoo..",
    "...KWWWWWWWWWWW....",
    "...WWWWWWWWWWWW....",
    "...WWWWWWWWWWW.....",
    "..GGWWWWWWWWWW.....",
    ".GGGGWWWWWWWWW.....",
    ".GGGGGWWWWWWWW.....",
  },
  glide_up = {
    ".....DD...........................",
    "......DGG.........................",
    ".......DGGG.......................",
    "........DGGGG.....................",
    ".........DGGGG....................",
    "..........GGGGG...................",
    "...........GGGGG..................",
    "D...........GGGGG.........KKK.....",
    ".D..........WGGGGG.......KKKEK....",
    "..DD.....WWWWWWWWWWWWWWWWKKKKKOOOO",
    "....DDDDWWWWWWWWWWWWWWWWWWWWWoo...",
    "..DD.........WWWWWWWWWW...........",
    ".D................................",
    "D.................................",
    "..................................",
    "..................................",
  },
  glide_mid = {
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    ".........DDG......................",
    "..........DGGGG...................",
    "D..........GGGGGG.........KKK.....",
    ".D..........WGGGGGG......KKKEK....",
    "..DD.....WWWWWWWWWWWWWWWWKKKKKOOOO",
    "....DDDDWWWWWWWWWWWWWWWWWWWWWoo...",
    "..DD.........WWWWWWWWWW...........",
    ".D................................",
    "D.................................",
    "..................................",
    "..................................",
  },
  glide_flat = {
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "D.........................KKK.....",
    ".D....DDGGGGGGGG.........KKKEK....",
    "..DD.....WWWWWWWWWWWWWWWWKKKKKOOOO",
    "....DDDDWWWWWWWWWWWWWWWWWWWWWoo...",
    "..DD.........WWWWWWWWWW...........",
    ".D................................",
    "D.................................",
    "..................................",
    "..................................",
  },
  glide_down = {
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "..................................",
    "D.........................KKK.....",
    ".D.......................KKKEK....",
    "..DD.....WWWWWWWWWWWWWWWWKKKKKOOOO",
    "....DDDDWWWWWGGGGGGWWWWWWWWWWoo...",
    "..DD........GGGGGGWWWWW...........",
    ".D.........GGGGG..................",
    "D.........DGGG....................",
    ".........DDG......................",
    "........DD........................",
  },
  perch_sleek = {
    "........................KKK....",
    ".......................KKKEKOOO",
    "......................KKKKWoo..",
    "................DGGGGGWWWW.....",
    "..............DDGGGGGGGWWW.....",
    ".............DD..GGGGGWWW......",
    "....................WWWW.......",
    "......................RR.......",
    "...X..................X........",
    "....X................X.........",
    ".....X..............X..........",
    "......X............X...........",
    ".......X..........X............",
    "........X........X.............",
    ".........X......X..............",
    "..........X....X...............",
    "...........XXXX................",
    ".CCCCCCCCCCCCCCCCCCCCCCCCCC....",
    "CBBBBBBBBBBBBBBBBBBBBBBBBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCnn...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCnn...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCaa...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBBBBBBBBBBBBBBBBBBBBBBBBC.....",
    ".CCCCCCCCCCCCCCCCCCCCCCCCCC....",
    "...CC..................CC......",
  },
  perch_cute = {
    "......................KKKKK....",
    ".....................KKKKKKK...",
    "....................KKKKKEEKOOO",
    "...................KKKKKKEKKooo",
    "....................KKWWWWWW...",
    "................DGGGGWWWWWWW...",
    "..............DDGGGGGGWWWWWW...",
    "................GGGGGGWWWWW....",
    "....................WWWWWW.....",
    "......................RRR......",
    "...X..................X........",
    "....X................X.........",
    ".....X..............X..........",
    "......X............X...........",
    ".......X..........X............",
    "........X........X.............",
    ".........X......X..............",
    "..........X....X...............",
    "...........XXXX................",
    ".CCCCCCCCCCCCCCCCCCCCCCCCCC....",
    "CBBBBBBBBBBBBBBBBBBBBBBBBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCnn...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCnn...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBSSSSSSSSSSSSSSSSSSSSSSBCaa...",
    "CBSSSSSSSSSSSSSSSSSSSSSSBC.....",
    "CBBBBBBBBBBBBBBBBBBBBBBBBC.....",
    ".CCCCCCCCCCCCCCCCCCCCCCCCCC....",
    "...CC..................CC......",
  },
}

-- Animation timelines: { sprite, milliseconds }
M.anim = {
  idle_sleek = { {"sleek",2200},{"sleek_blink",110},{"sleek",1400},{"sleek_flick",140},{"sleek",160},{"sleek_flick",140},{"sleek",1600},{"sleek_blink",110},{"sleek",150},{"sleek_blink",110} },
  idle_cute  = { {"cute",2200},{"cute_blink",110},{"cute",1400},{"cute_flick",140},{"cute",160},{"cute_flick",140},{"cute",1600},{"cute_blink",110},{"cute",150},{"cute_blink",110} },
  loader     = { {"glide_up",110},{"glide_mid",90},{"glide_flat",80},{"glide_down",110},{"glide_flat",80},{"glide_mid",90} },
}

-- Colours as "RRGGBB". outline = nil means no outline in that theme. "dither" = 50% checkerboard of black/white.
M.palettes = {
  modern = { K = "10181F", W = "F0F3F5", G = "AAB8C2", D = "5E6E7A", O = "FF8C1A", o = "E8601A", R = "E8402F", E = "FFFFFF", X = "5E6E7A", C = "35586A", B = "1B2D39", S = "9CD7FF", n = "FFD54A", a = "E8402F", outline = "35586A" },
  amber = { K = "2E1700", W = "FFD664", G = "C88200", D = "7A4A00", O = "FFF2C8", o = "F0A01E", R = "FFF2C8", E = "FFF2C8", X = "C88200", C = "FFB000", B = "3C1E00", S = "7A4A00", n = "FFD664", a = "FFF2C8", outline = "8C5500" },
  green = { K = "062206", W = "A0FFA0", G = "55C855", D = "286E28", O = "E8FFE8", o = "96EB96", R = "E8FFE8", E = "E8FFE8", X = "55C855", C = "55FF55", B = "002800", S = "286E28", n = "A0FFA0", a = "E8FFE8", outline = "1E6E1E" },
  dos386 = { K = "000000", W = "FFFFFF", G = "AAAAAA", D = "555555", O = "FF5555", o = "AA0000", R = "AA0000", E = "FFFFFF", X = "AAAAAA", C = "AAAAAA", B = "555555", S = "00AAAA", n = "FFFF55", a = "FF5555", outline = nil },
  mono = { K = "000000", W = "FFFFFF", G = "dither", D = "000000", O = "FFFFFF", o = "000000", R = "000000", E = "FFFFFF", X = "000000", C = "000000", B = "000000", S = "dither", n = "FFFFFF", a = "FFFFFF", outline = "000000" },
  modern_dim = { K = "0E1820", W = "304A5A", G = "243A48", D = "1C2C38", O = "965A28", o = "78461E", R = "E8402F", E = "304A5A", X = "5E6E7A", C = "35586A", B = "1B2D39", S = "9CD7FF", n = "FFD54A", a = "E8402F", outline = nil },
  amber_dim = { K = "120900", W = "8C5600", G = "5F3A00", D = "422800", O = "C88200", o = "A06400", R = "FFF2C8", E = "8C5600", X = "C88200", C = "FFB000", B = "3C1E00", S = "7A4A00", n = "FFD664", a = "FFF2C8", outline = nil },
}

-- Returns the sprite with a 1-pixel outline ring (key "L") added around every filled pixel,
-- not around antennas ("X"). Use it for themes whose palette has an outline colour.
function M.outlined(rows)
  local h, w = #rows, 0
  for _, r in ipairs(rows) do if #r > w then w = #r end end
  local function at(x, y)
    if y < 1 or y > h then return "." end
    local r = rows[y]; if x < 1 or x > #r then return "." end
    return r:sub(x, x)
  end
  local out = {}
  for y = 0, h + 1 do
    local t = {}
    for x = 0, w + 1 do
      local c = at(x, y)
      if c == "." then
        for _, d in ipairs({ {1,0},{-1,0},{0,1},{0,-1} }) do
          local n = at(x + d[1], y + d[2])
          if n ~= "." and n ~= "X" then c = "L"; break end
        end
      end
      t[#t + 1] = c
    end
    out[#out + 1] = table.concat(t)
  end
  return out
end


-- ---------------------------------------------------------------------------
-- Runtime adoption layer (added for Tern TV uiux8).  The sprite rows, animation
-- timelines and palettes above are copied verbatim from mascot/mascot.lua.
-- Integer scaling only; outline is generated for themes that define one; the
-- _dim palettes are only for decoration behind content (side-panel glide).
-- ---------------------------------------------------------------------------
local BG_RGB = { modern={5,9,13}, amber={18,9,0}, green={0,12,0}, dos386={0,0,170}, mono={255,255,255} }
local DIM_CACHE = {}
local function hex_rgb(h) return tonumber(h:sub(1,2),16) or 0, tonumber(h:sub(3,4),16) or 0, tonumber(h:sub(5,6),16) or 0 end
local function rgb_hex(r,g,b) return string.format("%02X%02X%02X", r, g, b) end
function M.dim_palette(theme)
  local key = theme .. "_dim"
  if M.palettes[key] then return M.palettes[key] end
  if DIM_CACHE[theme] then return DIM_CACHE[theme] end
  local p = M.palettes[theme] or M.palettes.modern
  local bg = BG_RGB[theme] or { 0, 0, 0 }
  local out = {}
  for k, v in pairs(p) do
    if k == "outline" then
      -- UX-B: dropping the outline makes the mono side-panel glide fall apart:
      -- the dim palette leaves the body and bill white on the white background,
      -- so only the grey head/wing/tail remain.  Keep a light-grey (blended)
      -- outline for mono_dim; the other computed dim palettes keep no outline.
      if theme == "mono" then
        local r, g, b = hex_rgb(v)
        local f = 0.62
        out[k] = rgb_hex(math.floor(r + (bg[1] - r) * f + 0.5), math.floor(g + (bg[2] - g) * f + 0.5), math.floor(b + (bg[3] - b) * f + 0.5))
      else out[k] = nil end
    elseif v == "dither" then out[k] = "808080"
    else
      local r, g, b = hex_rgb(v)
      local f = 0.62
      out[k] = rgb_hex(math.floor(r + (bg[1] - r) * f + 0.5), math.floor(g + (bg[2] - g) * f + 0.5), math.floor(b + (bg[3] - b) * f + 0.5))
    end
  end
  DIM_CACHE[theme] = out
  return out
end
function M.palette(theme, dim)
  if dim then return M.dim_palette(theme) end
  return M.palettes[theme] or M.palettes.modern
end
local function get_rows(theme, frameName, dim)
  local pal = M.palette(theme, dim)
  local rows = M.sprites[frameName] or M.sprites.sleek
  if pal.outline then rows = M.outlined(rows) end
  return rows, pal
end
function M.size(theme, frameName, scale, dim)
  local rows = get_rows(theme, frameName, dim)
  local w = 0
  for _, r in ipairs(rows) do if #r > w then w = #r end end
  return w * (scale or 1), #rows * (scale or 1)
end
function M.frame(kind, t)
  local tl = M.anim[kind]
  if not tl then return kind end
  local total = 0
  for _, p in ipairs(tl) do total = total + p[2] end
  t = math.floor(tonumber(t) or 0) % total
  for _, p in ipairs(tl) do
    if t < p[2] then return p[1] end
    t = t - p[2]
  end
  return tl[1][1]
end
local function pixel_hex(pal, ch, px, py)
  if ch == "." then return nil end
  local col = (ch == "L") and pal.outline or pal[ch]
  if not col then return nil end
  if col == "dither" then return ((px + py) % 2 == 0) and "FFFFFF" or "000000" end
  return col
end
local function bgr(hex) return hex:sub(5, 6) .. hex:sub(3, 4) .. hex:sub(1, 2) end
-- Add mascot pixels to an ASS/overlay event list.  Every horizontal run is a
-- vector rectangle grouped by colour, so no bitmap OSD is needed for modern or
-- ASS playback overlays.  Returns the pixel bounds (scale applied).
function M.ass(out, theme, frameName, x, y, scale, dim)
  scale = scale or 1; x = math.floor(x or 0); y = math.floor(y or 0)
  local rows, pal = get_rows(theme, frameName, dim)
  local groups, order = {}, {}
  local w = 0
  for r = 1, #rows do
    local row = rows[r]; if #row > w then w = #row end
    local c, n = 1, #row
    while c <= n do
      local ch = row:sub(c, c)
      local hx = pixel_hex(pal, ch, c - 1, r - 1)
      if not hx then c = c + 1
      else
        local c2 = c
        while c2 < n do
          local ch2 = row:sub(c2 + 1, c2 + 1)
          local hx2 = pixel_hex(pal, ch2, c2, r - 1)
          if hx2 ~= hx then break end
          c2 = c2 + 1
        end
        if not groups[hx] then groups[hx] = {}; order[#order + 1] = hx end
        local rx, ry = x + (c - 1) * scale, y + (r - 1) * scale
        local rw, rh = (c2 - c + 1) * scale, scale
        groups[hx][#groups[hx] + 1] = string.format("m %d %d l %d %d %d %d %d %d ", rx, ry, rx + rw, ry, rx + rw, ry + rh, rx, ry + rh)
        c = c2 + 1
      end
    end
  end
  for _, hx in ipairs(order) do
    out[#out + 1] = string.format("{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&H%s&}%s", bgr(hx), table.concat(groups[hx]))
  end
  return w * scale, #rows * scale
end
-- Draw the same sprite into a retro Bitmap canvas (needs Canvas:fill_hex).
function M.bitmap(canvas, theme, frameName, x, y, scale, dim)
  scale = scale or 1; x = math.floor(x or 0); y = math.floor(y or 0)
  local rows, pal = get_rows(theme, frameName, dim)
  if not canvas.fill_hex then return 0, 0 end
  for r = 1, #rows do
    local row = rows[r]; local c, n = 1, #row
    while c <= n do
      local hx = pixel_hex(pal, row:sub(c, c), c - 1, r - 1)
      if not hx then c = c + 1
      else
        local c2 = c
        while c2 < n do
          local hx2 = pixel_hex(pal, row:sub(c2 + 1, c2 + 1), c2, r - 1)
          if hx2 ~= hx then break end
          c2 = c2 + 1
        end
        canvas:fill_hex(x + (c - 1) * scale, y + (r - 1) * scale, (c2 - c + 1) * scale, scale, hx)
        c = c2 + 1
      end
    end
  end
  local w = 0
  for _, row in ipairs(rows) do if #row > w then w = #row end end
  return w * scale, #rows * scale
end

return M
