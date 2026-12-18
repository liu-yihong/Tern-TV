-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV pinyin search matcher (uiux11).
-- Data: pinyin_data.lua, generated from pypinyin 0.55.0 pinyin_dict.json (MIT).
-- Matching supports:
--   * plain names/ASCII (case-insensitive, punctuation/space ignored);
--   * full pinyin of consecutive Han characters: chongqing / zhongyang;
--   * pinyin initials: cq / zy;
--   * a mix: chongq / c q (initials with a partial final syllable);
--   * polyphonic characters via all pypinyin readings (重庆 => chongqing or zhongqing).
-- Matching starts at a character boundary (not inside a syllable), like pinyin-match.
local data = require("pinyin_data")
local M = {}

local split_cache = {}
local function readings_for(cp)
  local raw = data[cp]
  if not raw then return nil end
  local r = split_cache[cp]
  if not r then
    r = {}
    for item in raw:gmatch("[^,]+") do r[#r + 1] = item end
    split_cache[cp] = r
  end
  return r
end

-- Normalize a name/query for direct substring comparison and ASCII pinyin.
local function cp_len(b)
  if b < 0x80 then return 1 elseif b < 0xE0 then return 2 elseif b < 0xF0 then return 3 else return 4 end
end
local function norm(s)
  s = tostring(s or ""):lower()
  local out, i = {}, 1
  while i <= #s do
    local b = s:byte(i); local n = cp_len(b)
    local chunk = s:sub(i, i + n - 1)
    if b < 0x80 then
      if (b >= 48 and b <= 57) or (b >= 97 and b <= 122) then out[#out + 1] = chunk end
    else out[#out + 1] = chunk end
    i = i + n
  end
  return table.concat(out)
end

-- Token list: ASCII letters/digits are literal tokens; Han chars carry readings.
local function tokenize(name)
  name = tostring(name or ""):lower()
  local toks, i = {}, 1
  while i <= #name do
    local b = name:byte(i); local n = cp_len(b)
    local chunk = name:sub(i, i + n - 1)
    if b < 0x80 then
      if (b >= 48 and b <= 57) or (b >= 97 and b <= 122) then toks[#toks + 1] = { lit = chunk } end
    else
      local cp = 0
      if n == 2 then cp = b - 192
      elseif n == 3 then cp = b - 224 elseif n == 4 then cp = b - 240 end
      for k = 1, n - 1 do cp = cp * 64 + (name:byte(i + k) - 128) end
      local rs = readings_for(cp)
      if rs then toks[#toks + 1] = { readings = rs } else toks[#toks + 1] = { lit = chunk } end
    end
    i = i + n
  end
  return toks
end

local function try_from(toks, start, q)
  local m = #q
  local memo = {}
  local function rec(i, qi)
    if qi > m then return true end
    if i > #toks then return false end
    local key = i * 4096 + qi
    local got = memo[key]; if got ~= nil then return got end
    local t = toks[i]; local ok = false
    if t.lit then
      if q:sub(qi, qi) == t.lit then ok = rec(i + 1, qi + 1) end
    else
      local rest = q:sub(qi); local restlen = #rest
      for _, r in ipairs(t.readings) do
        local rl = #r
        -- Complete syllable.
        if restlen >= rl and rest:sub(1, rl) == r then
          if rec(i + 1, qi + rl) then ok = true; break end
        end
        -- A partial final syllable is allowed (chongq -> chongqing).
        if restlen < rl and r:sub(1, restlen) == rest then ok = true; break end
        -- The initial letter (c/q); can continue into the next character.
        if restlen >= 1 and q:sub(qi, qi) == r:sub(1, 1) then
          if restlen == 1 then ok = true; break end
          if rec(i + 1, qi + 1) then ok = true; break end
        end
      end
    end
    memo[key] = ok
    return ok
  end
  return rec(start, 1)
end

--- Match a channel name against an ASCII/pinyin query.
--- Returns a positive score when matched (higher = more direct), or 0.
function M.match(name, query)
  local q = norm(query)
  if q == "" then return 0 end
  local n = norm(name)
  local pos = n:find(q, 1, true)
  if pos then return 10000 - pos end
  -- Pinyin matching needs a plain ASCII query (the on-screen keyboard);
  -- a Chinese query is handled by the direct substring check above.
  for i = 1, #q do if q:byte(i) >= 128 then return 0 end end
  local toks = tokenize(name)
  local best = nil
  for start = 1, #toks do
    if try_from(toks, start, q) then best = start; break end
  end
  if not best then return 0 end
  return 500 - best
end

function M.norm(s) return norm(s) end

return M
