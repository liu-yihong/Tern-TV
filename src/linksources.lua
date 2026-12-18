-- SPDX-License-Identifier: GPL-3.0-or-later
-- Link-source registry for sources added from http(s) URLs (AUDIT-5 S2).
-- The app records each link source as `name<TAB>url` in $HOME/sources_links.txt
-- (Config.LINKS_PATH).  deploy/update_sources.sh reads the same file, so the
-- recorded name is always a bare, safe file name inside Config.TV_DIR.
-- Pure helpers only: no tv.lua state, no UI side effects.  Loadable on its own:
-- require("linksources").
local Config = require("config")
local Util = require("util")
local M = {}

-- A safe link-source file name: no path separators, no tabs/newlines, no '..',
-- not hidden / option-like, and one of the accepted playlist extensions.
function M.safe_name(name)
  if type(name) ~= "string" then return false end
  local n = #name
  if n == 0 or n > 120 then return false end
  if not name:match("^[%w%._%-]+$") then return false end
  if name:match("^[%.%-]") then return false end
  if name:find("..", 1, true) then return false end
  local lower = name:lower()
  return lower:match("%.m3u$") ~= nil or lower:match("%.m3u8$") ~= nil or lower:match("%.txt$") ~= nil
end

function M.filename(path)
  local s = tostring(path or "")
  return s:match("([^/]+)$") or s
end

-- Built-in protection is by file name, case-insensitively, so a stray
-- GUOVIN_API.M3U on a case-insensitive host is protected just like the real one.
function M.is_builtin(path_or_name)
  local fname = M.filename(path_or_name):lower()
  for _, b in ipairs(Config.BUILTIN_SOURCES or {}) do
    if b:lower() == fname then return true end
  end
  return false
end

-- Names new link sources must avoid: every other URL's record plus the eight
-- built-ins.  `except_url` is the URL being (re)added; its own record name is
-- reusable so re-adding a known URL replaces its file instead of making _2.
function M.reserved_names(records, except_url)
  local set = {}
  for _, r in ipairs(records or {}) do
    if r.url ~= except_url then set[r.name:lower()] = true end
  end
  for _, b in ipairs(Config.BUILTIN_SOURCES or {}) do set[b:lower()] = true end
  return set
end

-- Parse the links file, keeping only valid, unique records.  Malformed lines
-- are ignored here (the updater reports them with a warning); the UI never
-- reuses an unsafe name from a hand-edited file.
function M.read(path)
  local out, seen_name, seen_url = {}, {}, {}
  local f = path and io.open(path, "r")
  if not f then return out end
  local raw = f:read("*a") or ""
  f:close()
  for line in raw:gmatch("[^\r\n]+") do
    local name, url = line:match("^([^\t]+)\t(.+)$")
    if name and url and M.safe_name(name) and not M.is_builtin(name)
        and not url:find("[%c%s]") and url:match("^https?://") then
      if not seen_name[name] and not seen_url[url] then
        seen_name[name] = true; seen_url[url] = true
        out[#out + 1] = { name = name, url = url }
      end
    end
  end
  return out
end

function M.find_url(records, url)
  for _, r in ipairs(records or {}) do if r.url == url then return r end end
  return nil
end

function M.find_name(records, name)
  for _, r in ipairs(records or {}) do if r.name == name then return r end end
  return nil
end

-- Insert or replace `name<TAB>url`, atomically.  Any existing record for the
-- same URL or the same name is replaced in place; there is never a duplicate
-- URL or a duplicate destination name in the file.
function M.record(path, name, url)
  if not M.safe_name(name) then return false, "unsafe link source name" end
  if M.is_builtin(name) then return false, "built-in source name" end
  if type(url) ~= "string" or not url:match("^https?://") or url:find("[%c%s]") then
    return false, "unsafe link URL"
  end
  local records = M.read(path)
  local out, wrote = {}, false
  for _, r in ipairs(records) do
    if r.url == url or r.name == name then
      if not wrote then out[#out + 1] = name .. "\t" .. url; wrote = true end
    else
      out[#out + 1] = r.name .. "\t" .. r.url
    end
  end
  if not wrote then out[#out + 1] = name .. "\t" .. url end
  if not Util.write_atomic(path, table.concat(out, "\n") .. "\n") then
    return false, "cannot write links file"
  end
  return true
end

-- Remove the record for `name` (if any), atomically.  The file is deleted when
-- its last valid record is gone.  Returns true when a record was removed.
function M.remove_name(path, name)
  local records = M.read(path)
  local out, removed = {}, false
  for _, r in ipairs(records) do
    if r.name == name then removed = true else out[#out + 1] = r.name .. "\t" .. r.url end
  end
  if not removed then return false end
  if #out == 0 then os.remove(path); return true end
  if not Util.write_atomic(path, table.concat(out, "\n") .. "\n") then return false end
  return true
end

-- AUDIT-5 S2: delete a user-added source (file in TV_DIR, not one of the eight
-- built-ins), its links-file record, and recover if it was the current source.
-- `env` is tv.lua's Ctx: state, settings, log, render, list_sources,
-- load_source(path, force), save_settings, toast(msg), clear_channels().
-- Kept in this module so tv.lua stays under the AUDIT-4 line-headroom guard.
function M.delete_source(env, path)
  local state, settings, log = env.state, env.settings, env.log
  local sp = state.sourcePicker
  local fname = M.filename(path)
  local was_current = (path == Config.PLAYLIST)
  local idx = 1
  if sp then
    for i, p in ipairs(sp.list) do if p == path then idx = i; break end end
  end
  os.remove(path)
  if Util.file_exists(path) then
    if sp then sp.msg = "删除节目源失败：" .. fname end
    log("source delete failed: " .. tostring(path))
    env.render(); return
  end
  local removed_record = M.remove_name(Config.LINKS_PATH, fname)
  log("source deleted: " .. tostring(path) .. " current=" .. tostring(was_current) .. " link_record=" .. tostring(removed_record))
  -- list_sources() trusts `ls`; drop stale/deleted names before choosing a
  -- fallback so a vanished file can never be picked as the next source.
  local list = {}
  for _, p in ipairs(env.list_sources()) do
    if p ~= path and Util.file_exists(p) then list[#list + 1] = p end
  end
  local show = (settings.theme == "modern") and 13 or 11
  if was_current then
    -- Prefer the next source in the list (the row now at the deleted index),
    -- then walk backwards, so the selection stays where the user was.
    local order = {}
    for i = idx, #list do order[#order + 1] = i end
    for i = idx - 1, 1, -1 do order[#order + 1] = i end
    local loaded_path = nil
    for _, i in ipairs(order) do
      if env.load_source(list[i], true) then loaded_path = list[i]; break end
    end
    if loaded_path then
      if sp then
        sp.list = list; sp.index = 1; sp.top = 1; sp.busy = false
        for i, p in ipairs(list) do if p == loaded_path then sp.index = i; break end end
        if sp.index > show then sp.top = sp.index - show + 1 end
        sp.msg = "已删除 " .. fname .. "，已切换到 " .. M.filename(loaded_path)
      end
      log("source delete fallback loaded: " .. tostring(loaded_path))
      env.render()
      return
    end
    -- No usable source left: clear the list and show the empty first-run card
    -- instead of keeping channels from the deleted file.
    env.clear_channels()
    Config.PLAYLIST = ""
    settings.source = ""
    env.save_settings()
    state.sourcePicker = nil; state.menu = nil; state.picker = nil
    log("source deleted: no source left; showing empty state")
    env.toast("已删除节目源：" .. fname)
    return
  end
  if sp then
    sp.list = list
    if sp.index > #list then sp.index = math.max(1, #list) end
    if sp.index < 1 then sp.index = 1 end
    sp.top = math.max(1, math.min(sp.top or 1, math.max(1, #list - show + 1)))
    if sp.index < sp.top then sp.top = sp.index end
    if sp.index > sp.top + show - 1 then sp.top = sp.index - show + 1 end
    sp.msg = "已删除节目源：" .. fname
  end
  env.render()
end

return M
