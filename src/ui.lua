-- SPDX-License-Identifier: GPL-3.0-or-later
local U = {}
-- advance widths of ASCII 32-126 in Liberation Sans, per 1000 em
local ADV = { 278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,333,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584 }
local WIDE = { ["←"] = 1000, ["→"] = 1000, ["↑"] = 500, ["↓"] = 500, ["►"] = 990, ["♥"] = 593, ["…"] = 1000 }
local LATIN, CJK = "Liberation Sans", "Droid Sans Fallback"
local CJK_SCALE = 1.2

-- colours are written once, as RGB
function U.ass(rgb) return rgb:sub(5, 6) .. rgb:sub(3, 4) .. rgb:sub(1, 2) end

U.T = { canvas = "05090D", panel = "0E1820", raised = "1B2D39", line = "35586A", text = "F0F3F5", dim = "AAB8C2",
  accent = "9CD7FF", focusBg = "FFD54A", focusFg = "10181F", danger = "FF9999" }
U.SIZE = { title = 36, body = 30, small = 26 }

local function chars(s)
  local out, i = {}, 1
  while i <= #s do
    local b = s:byte(i)
    local n = b >= 0xF0 and 4 or b >= 0xE0 and 3 or b >= 0xC0 and 2 or 1
    out[#out + 1] = s:sub(i, i + n - 1); i = i + n
  end
  return out
end
-- true for characters that only the Chinese font has
local function is_cjk(ch)
  local b = ch:byte()
  return b >= 0xE3 and b <= 0xEF
end
local function esc(s) return (s:gsub("[\r\n\t]", " "):gsub("{", "｛"):gsub("}", "｝"):gsub("\\", "／")) end

function U.width(s, size)
  local w = 0
  for _, ch in ipairs(chars(s)) do
    if is_cjk(ch) then w = w + size * CJK_SCALE * 0.764
    else w = w + size * 0.895 * ((WIDE[ch] or ADV[ch:byte() - 31] or 600) / 1000) end
  end
  return w
end
function U.fit(s, size, maxw)
  if U.width(s, size) <= maxw then return s end
  local cs = chars(s)
  while #cs > 0 and U.width(table.concat(cs) .. "…", size) > maxw do table.remove(cs) end
  return table.concat(cs) .. "…"
end
function U.wrap(s, size, maxw, maxlines)
  local lines, cur = {}, ""
  for tok in (s:gsub("([\227-\239][\128-\191][\128-\191])", "\1%1\1"):gsub(" ", " \1")):gmatch("[^\1]+") do
    if cur ~= "" and U.width(cur .. tok, size) > maxw then lines[#lines + 1] = cur; cur = tok else cur = cur .. tok end
  end
  lines[#lines + 1] = cur
  if #lines > maxlines then lines[maxlines] = U.fit(table.concat(lines, "", maxlines), size, maxw); for i = #lines, maxlines + 1, -1 do lines[i] = nil end end
  return lines
end
-- one text call: switches font and size for Chinese runs so both scripts look the same size
function U.text(out, x, y, s, size, colour, align, bold)
  local parts, mode = {}, nil
  for _, ch in ipairs(chars(esc(s))) do
    local m = is_cjk(ch)
    if m ~= mode then
      mode = m
      parts[#parts + 1] = m and string.format("{\\fn%s\\fs%d}", CJK, math.floor(size * CJK_SCALE + 0.5)) or string.format("{\\fn%s\\fs%d}", LATIN, size)
    end
    parts[#parts + 1] = ch
  end
  -- y is the middle of the row
  out[#out + 1] = string.format("{\\an%d\\pos(%d,%d)\\bord0\\shad0\\b%d\\1c&H%s&}", align or 4, x, y, bold and 1 or 0, U.ass(colour)) .. table.concat(parts)
end
function U.rect(out, x, y, w, h, colour)
  out[#out + 1] = string.format("{\\an7\\pos(0,0)\\bord0\\shad0\\p1\\1c&H%s&}m %d %d l %d %d %d %d %d %d", U.ass(colour), x, y, x + w, y, x + w, y + h, x, y + h)
end
function U.box(out, x, y, w, h, fill, line)
  U.rect(out, x, y, w, h, line); U.rect(out, x + 2, y + 2, w - 4, h - 4, fill)
end
-- first visible row so that the focused row is always on screen.  A focus of
-- 0/nil/negative means "no selected row" (the modern log viewer): keep top and
-- only clamp it against the list length so UP/DOWN/L1/R1 paging is not reset.
function U.window(focus, top, count, show)
  top = top or 1
  if type(focus) == "number" and focus > 0 then
    if focus < top then top = focus elseif focus > top + show - 1 then top = focus - show + 1 end
  end
  return math.max(1, math.min(top, math.max(1, count - show + 1)))
end
-- every list in the app: items = { { label, value, mark = "playing" } }
function U.list(out, x, y, w, pitch, show, items, focus, top, opt)
  opt = opt or {}; local T = U.T
  top = U.window(focus, top or 1, #items, show)
  local bar = #items > show and 14 or 0
  for i = top, math.min(#items, top + show - 1) do
    local it, ry, on = items[i], y + (i - top) * pitch, i == focus
    if on then U.rect(out, x, ry, w - bar, pitch, T.focusBg) end
    local muted = (not on) and it.dim
    local fg = on and T.focusFg or (muted and T.dim or T.text)
    local vfg = on and T.focusFg or (muted and T.dim or (opt.arrows and T.accent or T.dim))
    local cy, tx, vw = ry + pitch / 2, x + 14, 0
    if opt.numbers then U.text(out, x + 62, cy, tostring(i), U.SIZE.small, on and T.focusFg or T.dim, 6); tx = x + 78 end
    local label = it.label or it[1] or ""
    local v = it.value or it[2]
    if v and v ~= "" then
      if on and opt.arrows then v = "← " .. v .. " →" end
      U.text(out, x + w - bar - 14, cy, v, U.SIZE.small, vfg, 6, on); vw = U.width(v, U.SIZE.small) + 20
    end
    if it.mark == "playing" then U.text(out, tx, cy, "►", U.SIZE.small, on and T.focusFg or T.accent, 4); tx = tx + 34 end
    if it.fav then U.text(out, tx, cy, "♥", U.SIZE.small, on and T.focusFg or T.accent, 4); tx = tx + 28 end
    U.text(out, tx, cy, U.fit(label, U.SIZE.body, x + w - bar - 14 - vw - tx), U.SIZE.body, fg, 4, on)
  end
  if bar > 0 then
    local h = show * pitch; local th = math.max(40, math.floor(h * show / #items))
    U.rect(out, x + w - 6, y, 4, h, T.raised)
    U.rect(out, x + w - 6, y + math.floor((h - th) * (top - 1) / math.max(1, #items - show)), 4, th, T.dim)
  end
  return top
end
-- hints = { { "A", "播放" }, ... }; drops from the end until the row fits
-- Optional gap lets the modern playback row keep its 8 px inner padding (x=20,
-- width=984, AUDIT-10 X4) while TV's 7 items still all fit: 18 px gap -> ~975.
function U.hints(out, x, y, w, hints, centre, gap)
  local S, T = U.SIZE.small, U.T
  local GAP = tonumber(gap) or 22 -- AUDIT-2 UX1: 28 px made the 8 add-source actions overflow 976 px.
  local function total(n) local t = 0; for i = 1, n do t = t + U.width(hints[i][1] .. " " .. hints[i][2], S) + (i > 1 and GAP or 0) end; return t end
  local n = #hints; while n > 1 and total(n) > w do n = n - 1 end
  -- Audit UX1: expose fit information so tests can fail if any hint bar cuts
  -- an action instead of silently dropping it.
  U.last_hints = { shown = n, requested = #hints, needed = total(#hints), width = w }
  local cx = centre and x + (w - total(n)) / 2 or x
  for i = 1, n do
    local k, v = hints[i][1], hints[i][2]
    U.text(out, cx, y, k, S, T.focusBg, 4, true); cx = cx + U.width(k .. " ", S)
    U.text(out, cx, y, v, S, T.text, 4); cx = cx + U.width(v, S) + GAP
  end
  return n, total(n)
end
function U.buttons(out, x, y, labels, focus)
  for i, l in ipairs(labels) do
    local w = math.floor(U.width(l, U.SIZE.body) + 56)
    if i == focus then U.rect(out, x, y, w, 60, U.T.focusBg) else U.box(out, x, y, w, 60, U.T.raised, U.T.line) end
    U.text(out, x + w / 2, y + 30, l, U.SIZE.body, i == focus and U.T.focusFg or U.T.text, 5, i == focus); x = x + w + 20
  end
end
return U
