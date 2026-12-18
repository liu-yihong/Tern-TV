-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV hidden lines (AUDIT-5 F1): persistent "never show this line again"
-- records, query-string-insensitive matching and channel filtering.
-- Loadable on its own: require("hiddenlines"); the caller passes the file
-- path and the current Util table, so no tv.lua state lives here.
local M = {}

local function clean(s)
  return (tostring(s or ""):gsub("[\r\n\t]", " "))
end

-- Channel identity exactly as library.keyOf() sees it: line-sanitised and trimmed.
function M.key_of(ch)
  local s = clean(ch and (ch.key or ch.name) or "")
  return (s:match("^%s*(.-)%s*$")) or ""
end

-- The URL without its query string: many IPTV lines rotate tokens after '?'.
function M.base_url(url)
  return (tostring(url or ""):gsub("%?.*$", ""))
end

-- One hidden record as { key = ..., url = ... }.
function M.matches(entry, key, url)
  if type(entry) ~= "table" or entry.key ~= key then return false end
  local eu, cu = tostring(entry.url or ""), tostring(url or "")
  if eu == cu then return true end
  return M.base_url(eu) == M.base_url(cu)
end

function M.parse(raw)
  local list, seen = {}, {}
  for line in tostring(raw or ""):gmatch("[^\r\n]+") do
    local k, u = line:match("^([^\t]+)\t(.+)$")
    if k and u and k ~= "" then
      local sig = k .. "\0" .. u
      if not seen[sig] then
        seen[sig] = true
        list[#list + 1] = { key = k, url = u }
      end
    end
  end
  return list
end

function M.load(path)
  local f = io.open(path, "r")
  if not f then return {} end
  local raw = f:read("*a") or ""
  f:close()
  return M.parse(raw)
end

-- One "channel key<TAB>URL" per line, in insertion order (the restore screen uses it).
function M.serialize(list)
  local lines, seen = {}, {}
  for _, e in ipairs(list or {}) do
    local k, u = clean(e.key), clean(e.url)
    if k ~= "" and u ~= "" then
      local sig = k .. "\0" .. u
      if not seen[sig] then
        seen[sig] = true
        lines[#lines + 1] = k .. "\t" .. u
      end
    end
  end
  return table.concat(lines, "\n") .. (#lines > 0 and "\n" or "")
end

-- Atomic write through Util.write_atomic (tmp + fsync + rename on the device).
function M.save(path, list, Util)
  local U = Util or require("util")
  return U.write_atomic(path, M.serialize(list)) and true or false
end

-- Add a hidden line; a key+URL (or key+base URL) already present is not duplicated.
function M.add(list, key, url)
  local k, u = clean(key), clean(url)
  if k == "" or u == "" then return nil end
  for _, e in ipairs(list or {}) do
    if M.matches(e, k, u) then return e end
  end
  local e = { key = k, url = u }
  list[#list + 1] = e
  return e
end

function M.remove_at(list, index)
  if not list or not index or index < 1 or index > #list then return nil end
  return table.remove(list, index)
end

function M.is_hidden(list, key, url)
  for _, e in ipairs(list or {}) do
    if M.matches(e, key, url) then return true end
  end
  return false
end

-- Filtered copy: the caller rebuilds rows from this, so indices into it and
-- channels[ci] lookups stay aligned.  The raw list is never modified.  Each
-- visible channel is a shallow copy whose lineNo/lineTotal count only the
-- visible lines, so row_mode=line's (n/N) labels and the picker agree after a
-- hide (e.g. 9 visible lines read 1/9..9/9, while the title still says
-- "10 条线路 · 已隐藏 1").
function M.filter(channels, list)
  local any = list and #list > 0
  local vis, counts = {}, {}
  for _, c in ipairs(channels or {}) do
    if not (any and M.is_hidden(list, M.key_of(c), c.url)) then
      vis[#vis + 1] = c
      local k = M.key_of(c)
      counts[k] = (counts[k] or 0) + 1
    end
  end
  local out, seenNo = {}, {}
  for i, c in ipairs(vis) do
    local k = M.key_of(c)
    seenNo[k] = (seenNo[k] or 0) + 1
    local copy = {}
    for kk, vv in pairs(c) do copy[kk] = vv end
    copy.lineNo = seenNo[k]
    copy.lineTotal = counts[k]
    out[i] = copy
  end
  return out
end

-- Raw source lines of a channel (visible + hidden), for the picker total.
function M.count_all(channels, key)
  local n = 0
  for _, c in ipairs(channels or {}) do
    if M.key_of(c) == key then n = n + 1 end
  end
  return n
end

-- Hidden records stored for a channel key (the settings row uses #list overall).
function M.count_for(list, key)
  local n = 0
  for _, e in ipairs(list or {}) do
    if e.key == key then n = n + 1 end
  end
  return n
end

return M
