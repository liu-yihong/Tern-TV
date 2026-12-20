-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV shared helpers: pure formatting/text utilities plus the small
-- file, log and subprocess helpers used by tv.lua and the feature modules.
-- Extracted from tv.lua (AUDIT-4 R2) so helpers live in one testable place
-- and the main chunk stays below LuaJIT's 200-local limit.  No module here
-- requires tv.lua; mp is only touched inside functions called at runtime.
local Config = require("config")
local M = {}

-- ---------------------------------------------------------------- files
-- State files are written through a temp file + rename so a power loss cannot
-- leave a truncated settings/favorites/resume file behind (audit F10).
-- N7: sync the temp file to the card before rename; /storage/roms is exfat and
-- has no journal, so rename alone does not protect against a power cut.
local ok_ffi, ffi = pcall(require, "ffi")
if ok_ffi then
  pcall(ffi.cdef, [[int open(const char *pathname, int flags, ...); int fsync(int fd); int close(int fd);]])
end
local function fsync_path(path)
  if not ok_ffi then return end
  pcall(function()
    local fd = ffi.C.open(path, 0) -- O_RDONLY
    if fd and fd >= 0 then
      pcall(function() ffi.C.fsync(fd) end)
      pcall(function() ffi.C.close(fd) end)
    end
  end)
end

function M.write_atomic(path, content)
  local tmp = path .. ".tmp"
  local f = io.open(tmp, "wb")
  if not f then return false end
  local ok = f:write(content)
  f:close()
  if not ok then os.remove(tmp); return false end
  fsync_path(tmp)
  local okr = os.rename(tmp, path)
  if not okr then
    -- Windows rejects rename-over-existing; the device is Linux and uses the
    -- atomic path above.  This fallback only keeps off-device tests working.
    os.remove(path)
    okr = os.rename(tmp, path)
  end
  if not okr then os.remove(tmp); return false end
  return true
end

function M.file_exists(p)
  local f = io.open(p, "r")
  if f then f:close(); return true end
  return false
end

-- ---------------------------------------------------------------- logging
function M.redact_url(u)
  u = tostring(u or "")
  u = u:gsub("^([%a][%w+.-]*://)[^/@]+@", "%1***@")
  local base = u:match("^([^?#]+)") or u
  if u:find("[?#]", 1) then return base .. "?[redacted]" end
  return base
end
function M.redact_text(s)
  return (tostring(s or ""):gsub("([%a][%w+.-]*://[^%s\"'<>]+)", function(u) return M.redact_url(u) end))
end

-- AUDIT-6 T3: the diagnostics export must not leak Xtream-style path
-- credentials (/live/<user>/<pass>/<id>.ts, /movie/..., /series/...).  For
-- diagnostics only, reduce every absolute URL to scheme + host + port and the
-- file extension: http://line.example.tv:8080/…/*.ts.  redact_url / redact_text
-- stay unchanged for the live log and other non-diagnostic uses.
local function diagnostics_ext(path)
  -- The URL pattern below can swallow trailing punctuation from a log line;
  -- ignore that while looking for the final extension.
  local seg = tostring(path or ""):match("([^/]+)/*$") or ""
  local ext = seg:match("%.([%w]+)[^%w]*$")
  if ext then return ext:lower() end
  return nil
end

function M.redact_url_path(u)
  u = tostring(u or "")
  local scheme, rest = u:match("^(%a[%w+.-]*://)(.*)$")
  if not scheme then return u end
  local authority = rest:match("^([^/?#]*)") or ""
  local path = rest:match("^[^/?#]*(.*)") or ""
  authority = authority:gsub("^.*@", "")  -- drop userinfo (everything before the last @)
  path = path:match("^([^?#]*)") or ""
  local ext = diagnostics_ext(path)
  if ext then return scheme .. authority .. "/…/*." .. ext end
  return scheme .. authority .. "/…"
end

function M.redact_diagnostics_text(s)
  return (tostring(s or ""):gsub("([%a][%w+.-]*://[^%s\"'<>]+)", function(u)
    return M.redact_url_path(u)
  end))
end
M.redact_diagnostics_url = M.redact_url_path

-- Keep tern.log bounded.  At startup keep the newest ~32 KiB when it grew past
-- 64 KiB, dropping a partial first line (audit F10).
local LOG_MAX_BYTES, LOG_KEEP_BYTES = 65536, 32768
function M.trim_log(home)
  local path = home .. "/tern.log"
  local f = io.open(path, "rb")
  if not f then return end
  local size = f:seek("end") or 0
  if size <= LOG_MAX_BYTES then f:close(); return end
  f:seek("set", size - LOG_KEEP_BYTES)
  local tail = f:read("*a") or ""
  f:close()
  local nl = tail:find("\n")
  if nl then tail = tail:sub(nl + 1) end
  M.write_atomic(path, tail)
end

-- N13: keep one append handle instead of opening the log once per line.  Every
-- line is flushed immediately so crash logs and tests see it at once.
function M.make_log(home)
  local log_fh = nil
  return function(s)
    if not log_fh then
      log_fh = io.open(home .. "/tern.log", "a")
    end
    if log_fh then
      log_fh:write(os.date("%m-%d %H:%M:%S ") .. M.redact_text(s) .. "\n")
      log_fh:flush()
    end
  end
end

function M.uptime_ms()
  local f = io.open("/proc/uptime", "r")
  if not f then return 0 end
  local s = f:read("*l") or ""
  f:close()
  return math.floor((tonumber(s:match("^([%d%.]+)")) or 0) * 1000 + 0.5)
end
M.BOOT_UPTIME_MS = M.uptime_ms()

-- ---------------------------------------------------------------- text
function M.basename(path)
  local b = tostring(path or "?"):match("([^/]+)$") or "?"
  return (b:gsub("%.[%w]+$", ""))
end

-- Radio-mode source convention (AUDIT-7 follow-up): a source file whose name
-- contains radio/电台/广播 (case-insensitive) enters the audio presentation.
function M.is_radio_source(path)
  local b = M.basename(path):lower()
  return b:find("radio", 1, true) ~= nil or b:find("电台", 1, true) ~= nil or b:find("广播", 1, true) ~= nil
end

-- AUDIT-8 V7: strict UTF-8 validation (LuaJIT has no utf8 library).  ICY
-- StreamTitle bytes reach Lua unchanged; many Chinese shoutcast/icecast
-- servers send GBK, which would render as mojibake in libass.  Reject lone
-- continuation bytes, truncated sequences, overlong forms, UTF-16 surrogates
-- (ED A0..BF) and code points above U+10FFFF (F4 90..BF).
function M.is_valid_utf8(s)
  if type(s) ~= "string" then return false end
  local i, n = 1, #s
  while i <= n do
    local b = s:byte(i)
    if b < 0x80 then i = i + 1
    elseif b >= 0xC2 and b <= 0xDF then
      local b2 = s:byte(i + 1)
      if not b2 or b2 < 0x80 or b2 > 0xBF then return false end
      i = i + 2
    elseif b >= 0xE0 and b <= 0xEF then
      local b2, b3 = s:byte(i + 1), s:byte(i + 2)
      if not b2 or not b3 or b3 < 0x80 or b3 > 0xBF then return false end
      if b == 0xE0 then
        if b2 < 0xA0 or b2 > 0xBF then return false end
      elseif b == 0xED then
        if b2 < 0x80 or b2 > 0x9F then return false end
      elseif b2 < 0x80 or b2 > 0xBF then return false end
      i = i + 3
    elseif b >= 0xF0 and b <= 0xF4 then
      local b2, b3, b4 = s:byte(i + 1), s:byte(i + 2), s:byte(i + 3)
      if not b2 or not b3 or not b4 or b3 < 0x80 or b3 > 0xBF or b4 < 0x80 or b4 > 0xBF then return false end
      if b == 0xF0 then
        if b2 < 0x90 or b2 > 0xBF then return false end
      elseif b == 0xF4 then
        if b2 < 0x80 or b2 > 0x8F then return false end
      elseif b2 < 0x80 or b2 > 0xBF then return false end
      i = i + 4
    else
      return false
    end
  end
  return true
end

-- ASS text escaping: line breaks/tabs to spaces and ASS override/backslash
-- characters to full-width lookalikes (UI strings must not break the overlay).
function M.esc(s)
  s = tostring(s or ""):gsub("[\r\n\t]", " ")
  s = s:gsub("%{", "｛"):gsub("%}", "｝"):gsub("\\", "／")
  return s
end
function M.utf8chars(s)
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
function M.uth(s, maxn)
  local cs = M.utf8chars(tostring(s or ""))
  if #cs <= maxn then return tostring(s or "") end
  local out = {}
  for i = 1, maxn - 1 do out[i] = cs[i] end
  return table.concat(out) .. "…"
end

-- ---------------------------------------------------------------- colours
function M.rgb_bgr(hex)
  hex = tostring(hex or ""):gsub("#", "")
  if #hex ~= 6 then return hex:upper() end
  return (hex:sub(5, 6) .. hex:sub(3, 4) .. hex:sub(1, 2)):upper()
end
function M.rgb_table_bgr(t)
  return string.format("%02X%02X%02X", t[3] or 0, t[2] or 0, t[1] or 0)
end

-- Modern-theme ASS chrome: flat ASS vector shapes behind the existing text.
function M.chrome_rect(out, x, y, w, h, color)
  out[#out + 1] = string.format([[{\an7\pos(0,0)\p1\bord0\shad0\1c&H%s&}m %d %d l %d %d %d %d %d %d]], color, x, y, x + w, y, x + w, y + h, x, y + h)
end
function M.chrome_frame(out, x, y, w, h, color, t)
  t = t or 2
  M.chrome_rect(out, x, y, w, t, color)
  M.chrome_rect(out, x, y + h - t, w, t, color)
  M.chrome_rect(out, x, y, t, h, color)
  M.chrome_rect(out, x + w - t, y, t, h, color)
end

-- ---------------------------------------------------------------- formatting
function M.ass_text_units(s, fs)
  local w = 0
  for _, ch in ipairs(M.utf8chars(s)) do
    if ch:byte() < 128 then w = w + fs * 0.58 else w = w + fs end
  end
  return math.floor(w + 0.5)
end
function M.fmt_bytes_rate(v)
  v = tonumber(v)
  if not v or v <= 0 then return "-" end
  if v >= 1048576 then return string.format("%.2f MB/s", v / 1048576) end
  if v >= 1024 then return string.format("%.0f KB/s", v / 1024) end
  return string.format("%d B/s", math.floor(v + 0.5))
end
function M.fmt_bits(v)
  v = tonumber(v)
  if not v or v <= 0 then return "-" end
  if v >= 1000000 then return string.format("%.2f Mbps", v / 1000000) end
  if v >= 1000 then return string.format("%.0f kbps", v / 1000) end
  return string.format("%d bps", math.floor(v + 0.5))
end
function M.short_codec(v, map)
  local raw = tostring(v or "")
  local s = raw:match("^([%w_%-]+)") or ""
  if s ~= "" and map[s] then return map[s] end
  -- UX2 fallback for mpv's long description.
  local low = raw:lower()
  for _, pair in ipairs(Config.CODEC_ALIASES) do
    if low:find(pair[1], 1, true) then return pair[2] end
  end
  if s == "" then return "" end
  return map[s] or s:upper()
end

-- ---------------------------------------------------------------- settings lists
function M.settings_cycle(order, current, dir)
  local idx = 1
  for i, v in ipairs(order) do if v == current then idx = i; break end end
  idx = ((idx - 1 + (dir or 1)) % #order) + 1
  return order[idx]
end

-- Hidden groups are stored as a '|'-separated string; '\|' and '\\' escape.
function M.parse_hidden(s)
  s = tostring(s or "")
  local out, cur, i = {}, {}, 1
  while i <= #s do
    local ch = s:sub(i, i)
    if ch == "\\" and i < #s then
      local nxt = s:sub(i + 1, i + 1)
      cur[#cur + 1] = (nxt == "|" or nxt == "\\") and nxt or nxt
      i = i + 2
    elseif ch == "|" then
      local g = table.concat(cur)
      if g ~= "" then out[#out + 1] = g end
      cur = {}; i = i + 1
    else
      cur[#cur + 1] = ch; i = i + 1
    end
  end
  local g = table.concat(cur)
  if g ~= "" then out[#out + 1] = g end
  return out
end
function M.encode_hidden(list)
  local out = {}
  for i, g in ipairs(list or {}) do out[i] = tostring(g):gsub("\\", "\\\\"):gsub("|", "\\|") end
  return table.concat(out, "|")
end
function M.hidden_set(hide_groups)
  local out = {}
  for _, g in ipairs(M.parse_hidden(hide_groups)) do out[g] = true end
  return out
end
function M.hidden_count(hide_groups)
  return #M.parse_hidden(hide_groups)
end

-- ---------------------------------------------------------------- log view
function M.log_units(s)
  local u = 0
  for _, ch in ipairs(M.utf8chars(s)) do u = u + ((ch:byte() < 128) and 0.58 or 1.0) end
  return u
end
function M.wrap_log_text(s, maxu)
  local out, cur, w = {}, {}, 0
  for _, ch in ipairs(M.utf8chars(s)) do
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
function M.classify_log(msg)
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
function M.launcher_stamp(line)
  local mon, day, hms = line:match("(%d+)月%s+(%d+)%s+(%d%d:%d%d:%d%d)")
  if mon then return string.format("%02d-%02d %s", tonumber(mon), tonumber(day), hms) end
  local mname, day2, hms2 = line:match("(%a+)%s+(%d+)%s+(%d%d:%d%d:%d%d)")
  if mname and Config.LOG_MONTHS[mname] then return string.format("%02d-%02d %s", Config.LOG_MONTHS[mname], tonumber(day2), hms2) end
  return nil
end

-- ---------------------------------------------------------------- subprocess
-- Shared mp.command_native_async subprocess wrapper: normalises mpv's result
-- shape and turns a launch failure into a callback, never a thrown error.
function M.run_subprocess_async(args, callback, log, opts)
  opts = opts or {}
  local req = { name = "subprocess", args = args, playback_only = false,
    capture_stdout = opts.capture ~= false, capture_stderr = opts.capture ~= false,
    capture_size = 1048576, detach = opts.detach and true or false }
  local ok, err = pcall(mp.command_native_async, req, function(success, result, error)
    if type(result) ~= "table" then result = {} end
    local status = tonumber(result.status)
    if not status then status = success and 0 or -1 end
    callback(status == 0, result, error, success, status)
  end)
  if not ok then
    if log then log("async subprocess launch failed: " .. tostring(err)) end
    callback(false, { status = -1 }, tostring(err), false, -1)
    return nil
  end
  return err
end

return M
