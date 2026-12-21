-- tests/mp_stub.lua — deterministic off-device stub of the mpv Lua API for Tern TV.
-- Executed by tests/lua_harness.py inside a fresh LuaJIT 2.1 state before src/tv.lua.
-- It captures overlays, key bindings, events, property observers, timers, commands,
-- async subprocess calls and filesystem operations; nothing here talks to mpv.
local CFG = __HARNESS_CONFIG or {}

local H = {
  now = 0,
  timers = {},
  seq = 0,
  bindings = {},
  binding_by_name = {},
  held_complex = nil,
  events = {},
  observers = {},
  props = {},
  overlays = {},
  overlay_history = {},
  msgs = {},
  commands = {},
  async = {},
  next_async_id = 0,
  opens = {},
  renames = {},
  removes = {},
  executes = {},
  popens = {},
  tv_names = {},
  current_entry_id = 0,
  load_seq = 0,
  exit_requests = 0,
  quit_code = 0,
  update_stdout = "",
  config = CFG,
  env = CFG.env or {},
}

local real_open = io.open
local real_popen = io.popen
local real_rename = os.rename
local real_remove = os.remove
local real_getenv = os.getenv

local TV_PREFIX = "/storage/roms/TV/"
local TV_DIR = CFG.tv_dir or "/tmp/tern-tv-storage"

-- Map the device's hard-coded source directory onto a temp dir so source-add and
-- the source picker can run on a Windows/Linux dev host.
local function map_path(p)
  if type(p) == "string" and p:sub(1, #TV_PREFIX) == TV_PREFIX then
    return TV_DIR .. "/" .. p:sub(#TV_PREFIX + 1)
  end
  return p
end
H.map_path = map_path

-- T4 cleanup uses rm -rf.  Emulate it so harness tests can assert the old
-- bundle/staged tree is really gone, not just that a command was recorded.
local function host_rm_rf(path)
  local p = map_path(path)
  if package.config:sub(1, 1) == "\\" then
    local h = real_popen('cmd /c rmdir /s /q "' .. p .. '" 2>nul', "r")
    if h then h:close() end
  else
    local h = real_popen("rm -rf '" .. p:gsub("'", "'\\''") .. "' 2>/dev/null", "r")
    if h then h:close() end
  end
end

-- ------------------------- Windows ffi.C compatibility ---------------------
-- The device (and Linux CI) expose POSIX open/write/close through ffi.C; on
-- Windows LuaJIT binds ffi.C to the UCRT, which only exports the underscore
-- CRT names (_open/_write/_close/_commit).  Without this adapter the real
-- frame write in bitmap.lua Canvas:present throws "cannot resolve symbol
-- 'open'" and tv.lua falls back to the modern renderer (AUDIT-3 P2), so the
-- retro tests would keep exercising the fallback here.  Map the POSIX names
-- onto the UCRT ones so both platforms run the same retro bitmap path.
do
  local okf, ffi = pcall(require, "ffi")
  if okf and ffi and ffi.os == "Windows" then
    pcall(ffi.cdef, [[
      int _open(const char *pathname, int flags, ...);
      int _write(int fd, const void *buf, unsigned int count);
      int _close(int fd);
      int _commit(int fd);
    ]])
    local bit = require("bit")
    local realC = ffi.C
    -- POSIX O_* flags used by bitmap.lua/tv.lua -> Windows _O_* values.
    local function win_flags(flags)
      local out = 0x8000 -- _O_BINARY (POSIX open has no text mode)
      local acc = bit.band(flags, 3) -- O_RDONLY 0 / O_WRONLY 1 / O_RDWR 2
      if acc ~= 0 then out = bit.bor(out, acc) end
      if bit.band(flags, 0x40) ~= 0 then out = bit.bor(out, 0x100) end -- O_CREAT -> _O_CREAT
      if bit.band(flags, 0x80) ~= 0 then out = bit.bor(out, 0x400) end -- O_EXCL -> _O_EXCL
      if bit.band(flags, 0x200) ~= 0 then out = bit.bor(out, 0x200) end -- O_TRUNC -> _O_TRUNC
      if bit.band(flags, 0x400) ~= 0 then out = bit.bor(out, 0x8) end -- O_APPEND -> _O_APPEND
      return out
    end
    ffi.C = setmetatable({}, { __index = function(_, k)
      if k == "open" then
        return function(path, flags, ...)
          local w = win_flags(tonumber(flags) or 0)
          local mode = ...
          if mode == nil then return realC._open(path, w) end
          return realC._open(path, w, mode)
        end
      elseif k == "write" then return realC._write
      elseif k == "close" then return realC._close
      elseif k == "fsync" then return realC._commit end
      return realC[k]
    end })
  end
end
-- ------------------------------ small helpers ------------------------------
function H.reader(text)
  text = tostring(text or "")
  local pos = 1
  local r = {}
  function r:read(fmt)
    fmt = fmt or "*l"
    if fmt == "*a" or fmt == "a" then
      local out = text:sub(pos)
      pos = #text + 1
      return out
    end
    if fmt == "*l" or fmt == "l" then
      if pos > #text then return nil end
      local nl = text:find("\n", pos, true)
      if not nl then
        local out = text:sub(pos)
        pos = #text + 1
        return out
      end
      local out = text:sub(pos, nl - 1)
      pos = nl + 1
      return out
    end
    return nil
  end
  function r:lines() return function() return r:read("*l") end end
  function r:close() return true end
  return r
end

function H.shell_words(s)
  local out = {}
  for word in tostring(s or ""):gmatch("'([^']*)'") do out[#out + 1] = word end
  return out
end

-- Replace invalid UTF-8 bytes so Python can safely decode captured screen text.
function H.safe_text(s)
  s = tostring(s or "")
  local out = {}
  local i = 1
  while i <= #s do
    local b = s:byte(i)
    local n = 0
    if b < 0x80 then n = 1
    elseif b >= 0xC2 and b <= 0xDF then n = 2
    elseif b >= 0xE0 and b <= 0xEF then n = 3
    elseif b >= 0xF0 and b <= 0xF4 then n = 4
    end
    if n > 0 and i + n - 1 <= #s then
      local ok = true
      for j = 1, n - 1 do
        local c = s:byte(i + j)
        if not c or c < 0x80 or c > 0xBF then ok = false end
      end
      if ok then
        out[#out + 1] = s:sub(i, i + n - 1)
        i = i + n
      else
        out[#out + 1] = "?"
        i = i + 1
      end
    else
      out[#out + 1] = "?"
      i = i + 1
    end
  end
  return table.concat(out)
end

-- ------------------------------ filesystem ------------------------------
io.open = function(path, mode, ...)
  H.opens[#H.opens + 1] = { path = tostring(path), mode = tostring(mode or "r") }
  -- Feed /proc/uptime from the deterministic timer clock so the connecting /
  -- buffering cards can show real elapsed seconds and a decreasing countdown.
  if path == "/proc/uptime" then
    return H.reader(string.format("%.2f 0.00\n", H.now))
  end
  return real_open(map_path(path), mode, ...)
end

io.popen = function(cmd, mode)
  cmd = tostring(cmd or "")
  H.popens[#H.popens + 1] = { cmd = cmd, mode = tostring(mode or "r") }
  if cmd:find("ls ", 1, true) and (cmd:find("/storage/roms/TV/", 1, true) or cmd:find("*.m3u", 1, true)) then
    local prefix = tostring(H.env["TERN_TV_DIR"] or "/storage/roms/TV"):gsub("/+$", "")
    local out = {}
    for _, name in ipairs(H.tv_names) do out[#out + 1] = prefix .. "/" .. name end
    return H.reader(table.concat(out, "\n") .. (#out > 0 and "\n" or ""))
  end
  if cmd:find("ls -1", 1, true) and cmd:find(".selfupdate", 1, true) then
    -- Linux product cleanup runs `ls -1 <SU_DIR>`; list the real temp dir so
    -- harness tests exercise the enumerated legacy app.zip/part removal.
    local dir = cmd:match("'([^']*)'") or cmd:match('"([^"]*)"')
    if dir and __py_listdir ~= nil then
      local out = tostring(__py_listdir(dir))
      return H.reader(out ~= "" and (out .. "\n") or "")
    end
  end
  if cmd:find("update_sources.sh", 1, true) then
    return H.reader(H.update_stdout or "")
  end
  if H.popen_handler then
    local ok, handled, out = pcall(H.popen_handler, cmd)
    if ok and handled then return H.reader(out or "") end
  end
  if H.allow_real_popen then return real_popen(cmd, mode) end
  return H.reader("")
end

os.execute = function(cmd)
  cmd = tostring(cmd or "")
  H.executes[#H.executes + 1] = { cmd = cmd }
  if H.execute_handler then
    local ok, res = pcall(H.execute_handler, cmd)
    if ok then return res end
  end
  local rmrfrest = cmd:match("^%s*rm%s+%-rf%s+(.+)$")
  if rmrfrest then
    for _, p in ipairs(H.shell_words(rmrfrest)) do host_rm_rf(p) end
    return 0
  end
  -- Emulate the simple rm/cp shell lines used by the app so baseline source flows
  -- do not silently fail on a host without those POSIX tools.
  local rmrest = cmd:match("^%s*rm%s+%-f%s+(.+)$")
  if rmrest then
    for _, p in ipairs(H.shell_words(rmrest)) do real_remove(map_path(p)) end
    return 0
  end
  local cprest = cmd:match("^%s*cp%s+(.+)$")
  if cprest then
    local words = H.shell_words(cprest)
    if #words >= 2 then
      local srcf = real_open(map_path(words[1]), "rb")
      if srcf then
        local data = srcf:read("*a")
        srcf:close()
        local dstf = real_open(map_path(words[2]), "wb")
        if dstf then
          dstf:write(data)
          dstf:close()
          return 0
        end
      end
    end
    return 1
  end
  return 0
end

os.rename = function(a, b)
  H.renames[#H.renames + 1] = { src = tostring(a), dst = tostring(b) }
  local ma, mb = map_path(a), map_path(b)
  local ok, err = real_rename(ma, mb)
  if not ok then
    -- POSIX rename replaces an existing destination; the Windows CRT does not.
    local probe = real_open(mb, "r")
    if probe then
      probe:close()
      real_remove(mb)
      ok, err = real_rename(ma, mb)
    end
  end
  if ok == nil then ok = true end
  return ok, err
end

os.remove = function(p)
  H.removes[#H.removes + 1] = { path = tostring(p) }
  return real_remove(map_path(p))
end

os.getenv = function(k)
  if H.env[k] ~= nil then return H.env[k] end
  return real_getenv(k)
end

-- ------------------------------ stat --------------------------------------
function H.stat(path)
  -- LuaJIT sees Python dicts as userdata, so get size from io and mtime as a number.
  local f = real_open(map_path(path), "rb")
  if not f then return nil end
  local size = f:seek("end") or 0
  f:close()
  local mtime = 0
  if __py_mtime then
    local ok, v = pcall(__py_mtime, tostring(path))
    if ok and type(v) == "number" then mtime = v end
  end
  return { is_file = true, size = size, mtime = mtime }
end

-- ------------------------------ utils -------------------------------------
local utils = {}
function utils.file_info(path)
  local st = H.stat(path)
  if not st then return nil end
  return { is_file = st.is_file ~= false, size = st.size or 0, mtime = st.mtime or 0 }
end
function utils.join_path(a, b)
  return tostring(a or "") .. "/" .. tostring(b or "")
end
function utils.split_path(p)
  p = tostring(p or "")
  local dir, name = p:match("^(.*)/([^/]*)$")
  if not dir then return ".", p end
  if dir == "" then dir = "/" end
  return dir, name
end
function utils.readdir(path)
  return nil, "unsupported in stub"
end
function utils.parse_json(text)
  if __py_parse_json ~= nil then
    return __py_parse_json(tostring(text or ""))
  end
  return nil, "parse_json unavailable"
end

-- ------------------------------ overlays ----------------------------------
function H.new_overlay()
  local o = { id = #H.overlays + 1, data = "", visible = false, updates = 0,
    removes = 0, res_x = 0, res_y = 0, z = 0 }
  function o:update()
    self.updates = self.updates + 1
    self.visible = true
    H.overlay_history[#H.overlay_history + 1] = { id = self.id, data = tostring(self.data or "") }
    if #H.overlay_history > 500 then table.remove(H.overlay_history, 1) end
    return true
  end
  function o:remove()
    self.removes = self.removes + 1
    self.visible = false
    self.data = ""
    return true
  end
  H.overlays[o.id] = o
  return o
end

-- ------------------------------ timers ------------------------------------
function H.add_timer(delay, fn, period)
  H.seq = H.seq + 1
  local t = { id = H.seq, due = H.now + (tonumber(delay) or 0), fn = fn, period = period,
    periodic = (period ~= nil), cancelled = false }
  H.timers[#H.timers + 1] = t
  return t
end

function H.advance(seconds)
  local target = H.now + (tonumber(seconds) or 0)
  local fired = 0
  local EPS = 1e-9
  while true do
    local best, bi = nil, nil
    for i, t in ipairs(H.timers) do
      if not t.cancelled and t.due <= target + EPS then
        if not best or t.due < best.due - EPS
          or (math.abs(t.due - best.due) <= EPS and t.id < best.id) then
          best = t; bi = i
        end
      end
    end
    if not best then break end
    H.now = best.due
    if best.periodic then
      best.due = best.due + (best.period or 1)
    else
      table.remove(H.timers, bi)
    end
    best.fn()
    fired = fired + 1
    if fired > 200000 then error("harness: timer runaway") end
  end
  H.now = target
  local alive = {}
  for _, t in ipairs(H.timers) do
    if not t.cancelled then alive[#alive + 1] = t end
  end
  H.timers = alive
  return fired
end

-- ------------------------------ commands ----------------------------------
function H.handle_command(args)
  local name = args[1]
  if name == "loadfile" then
    H.load_seq = H.load_seq + 1
    H.current_entry_id = H.load_seq
    H.last_loaded_url = args[2]
    H.props["idle-active"] = false
    H.props["core-idle"] = false
  elseif name == "stop" then
    H.stop_count = (H.stop_count or 0) + 1
    H.props["idle-active"] = true
    H.props["core-idle"] = true
  elseif name == "add" then
    local prop = args[2]
    local delta = tonumber(args[3]) or 0
    if prop == "volume" then
      H.props.volume = (tonumber(H.props.volume) or 0) + delta
    end
  elseif name == "set" then
    local prop, val = args[2], args[3]
    H.set_property(prop, tonumber(val) or val)
  elseif name == "quit" then
    H.exit_requests = H.exit_requests + 1
    H.quit_code = tonumber(args[2]) or 0
  end
end

function H.record_command(kind, name, args)
  H.commands[#H.commands + 1] = { kind = kind, name = name, args = args }
end

-- ------------------------------ properties --------------------------------
local function fire_observers(name, value)
  local list = H.observers[name]
  if not list then return end
  local copy = {}
  for i, ob in ipairs(list) do copy[i] = ob end
  for _, ob in ipairs(copy) do
    if not ob.removed then ob.fn(name, value) end
  end
end

function H.get_property(name)
  return H.props[name]
end

function H.set_property(name, value)
  H.props[name] = value
  if H._firing and H._firing[name] then return true end
  H._firing = H._firing or {}
  H._firing[name] = true
  local ok, err = pcall(fire_observers, name, value)
  H._firing[name] = nil
  if not ok then error(err, 0) end
  return true
end

H.default_props = { volume = 80, pause = false, ["paused-for-cache"] = false,
  ["idle-active"] = true, ["core-idle"] = true }
for k, v in pairs(H.default_props) do H.props[k] = v end

-- ------------------------------ bindings / events --------------------------
-- Simple bindings store { fn, complex=false }; complex bindings receive event
-- tables: down / repeat / up / press (+ canceled).  Current X1 q/START is a
-- simple press-only binding (double-tap in Power.start_key_event); the complex
-- machinery below is retained as generic harness support for probes.
-- H.press is always a synchronous tap (down then up, no time passes); hold
-- helpers call H.key_down, advance timers, then H.key_up.  Pressing another
-- key while a complex key is held cancels the held key like real mpv does.
local function key_event_table(key, event, extra)
  local ev = { event = event, canceled = false, key_name = key, key_text = "", is_mouse = false }
  if type(extra) == "table" then for k, v in pairs(extra) do ev[k] = v end end
  return ev
end
local function binding_fn(b)
  if type(b) == "table" then return b.fn end
  return b
end
function H.key_event(key, event, extra)
  local b = H.bindings[key]
  if not b then return false, "no key binding for " .. tostring(key) end
  local ev = tostring(event or "press")
  local complex = type(b) == "table" and b.complex
  if not complex then
    if ev == "down" or ev == "press" then binding_fn(b)() end
    return true
  end
  if ev == "down" then
    if H.held_complex and H.held_complex ~= key then H.cancel_key(H.held_complex) end
    if H.held_complex == key then return true end
    b.fn(key_event_table(key, "down", extra))
    H.held_complex = key
    return true
  elseif ev == "up" or ev == "cancel" or ev == "canceled" then
    local canceled = (ev ~= "up") or (type(extra) == "table" and extra.canceled == true)
    b.fn(key_event_table(key, "up", { canceled = canceled }))
    if H.held_complex == key then H.held_complex = nil end
    return true
  end
  b.fn(key_event_table(key, ev, extra))
  if ev == "press" and H.held_complex == key then H.held_complex = nil end
  return true
end
function H.key_down(key) return H.key_event(key, "down") end
function H.key_up(key) return H.key_event(key, "up") end
function H.cancel_key(key)
  local k = key or H.held_complex
  if not k or H.held_complex ~= k then return false end
  H.key_event(k, "up", { canceled = true })
  return true
end
function H.press(key)
  if H.held_complex and H.held_complex ~= key then H.cancel_key(H.held_complex) end
  local b = H.bindings[key]
  if not b then return false, "no key binding for " .. tostring(key) end
  if type(b) == "table" and b.complex then
    b.fn(key_event_table(key, "down"))
    b.fn(key_event_table(key, "up"))
    if H.held_complex == key then H.held_complex = nil end
    return true
  end
  binding_fn(b)()
  return true
end

function H.emit(name, props)
  props = props or {}
  if props.event == nil then props.event = name end
  local list = H.events[name]
  if not list then return 0 end
  local copy = {}
  for i, fn in ipairs(list) do copy[i] = fn end
  for _, fn in ipairs(copy) do fn(props) end
  return #copy
end

function H.complete_async(id, success, result, err)
  local rec
  for _, a in ipairs(H.async) do if a.id == id then rec = a end end
  if not rec then return false end
  if rec.aborted or rec.done then return false end
  rec.done = true
  if rec.cb then rec.cb(success and true or false, result, err) end
  return true
end

function H.screen()
  local o = H.overlays[1]
  if o and o.visible then return H.safe_text(o.data or "") end
  return ""
end
function H.volume_screen()
  local o = H.overlays[2]
  if o and o.visible then return H.safe_text(o.data or "") end
  return ""
end
function H.screen_visible()
  local o = H.overlays[1]
  return (o and o.visible) and true or false
end
function H.overlay_snapshot()
  local out = {}
  for _, o in ipairs(H.overlays) do
    out[#out + 1] = { id = o.id, visible = o.visible, updates = o.updates,
      removes = o.removes, data = H.safe_text(o.data or "") }
  end
  return out
end

-- ------------------------------ mp ----------------------------------------
mp = {}
mp.utils = utils

package.preload["mp.utils"] = function() return utils end

mp.create_osd_overlay = function(mode) return H.new_overlay() end

mp.add_timeout = function(delay, fn) return H.add_timer(delay, fn) end
mp.add_periodic_timer = function(interval, fn)
  return H.add_timer(interval, fn, tonumber(interval) or 1)
end
mp.cancel_timer = function(t)
  if type(t) == "table" then
    t.cancelled = true
  elseif type(t) == "number" then
    for _, x in ipairs(H.timers) do if x.id == t then x.cancelled = true end end
  end
end
mp.get_time = function() return H.now end

mp.add_forced_key_binding = function(key, name, fn, opts)
  if type(name) == "function" then fn = name; name = nil end
  local complex = type(opts) == "table" and opts.complex == true
  H.bindings[key] = { fn = fn, complex = complex, name = name, opts = opts }
  H.binding_by_name[name or key] = key
end
mp.add_key_binding = mp.add_forced_key_binding
mp.remove_key_binding = function(name)
  local key = H.binding_by_name[name]
  if key then
    if H.held_complex == key then H.cancel_key(key) end
    H.bindings[key] = nil; H.binding_by_name[name] = nil
  end
end

mp.register_event = function(name, fn)
  local list = H.events[name]
  if not list then list = {}; H.events[name] = list end
  list[#list + 1] = fn
end
mp.unregister_event = function(fn)
  for _, list in pairs(H.events) do
    for i = #list, 1, -1 do if list[i] == fn then table.remove(list, i) end end
  end
end

mp.observe_property = function(name, kind, fn)
  if type(kind) == "function" then fn = kind; kind = nil end
  local list = H.observers[name]
  if not list then list = {}; H.observers[name] = list end
  local ob = { name = name, kind = kind, fn = fn, removed = false }
  list[#list + 1] = ob
  -- mpv invokes the callback once with the current value at registration time.
  if H.props[name] ~= nil then fn(name, H.props[name]) end
  return ob
end
mp.unobserve_property = function(fn)
  for _, list in pairs(H.observers) do
    for _, ob in ipairs(list) do if ob.fn == fn then ob.removed = true end end
  end
end

mp.get_property = function(name, def)
  local v = H.props[name]
  if v == nil then return def end
  return v
end
mp.get_property_native = mp.get_property
mp.get_property_bool = function(name, def)
  local v = H.props[name]
  if v == nil then
    if def == nil then return false end
    return def
  end
  return v and true or false
end
mp.get_property_number = function(name, def)
  local v = tonumber(H.props[name])
  if v == nil then return def end
  return v
end
mp.get_property_string = function(name, def)
  local v = H.props[name]
  if v == nil then return def or "" end
  return tostring(v)
end
mp.set_property = function(name, value) return H.set_property(name, value) end
mp.set_property_bool = function(name, value) return H.set_property(name, value and true or false) end
mp.set_property_number = function(name, value) return H.set_property(name, tonumber(value)) end
mp.set_property_string = function(name, value) return H.set_property(name, tostring(value)) end

mp.commandv = function(...)
  local args = { ... }
  H.record_command("commandv", tostring(args[1]), args)
  H.handle_command(args)
end
mp.command = function(cmd)
  local args = {}
  if type(cmd) == "table" then
    for i, v in ipairs(cmd) do args[i] = v end
  else
    for w in tostring(cmd or ""):gmatch("%S+") do args[#args + 1] = w end
  end
  H.record_command("command", tostring(args[1]), args)
  H.handle_command(args)
end
mp.command_native = function(cmd)
  H.record_command("command_native", type(cmd) == "table" and tostring(cmd.name or cmd[1]) or tostring(cmd), cmd)
  return nil
end
mp.command_native_async = function(cmd, cb)
  H.next_async_id = H.next_async_id + 1
  local id = H.next_async_id
  H.async[#H.async + 1] = { id = id, args = cmd, cb = cb, done = false, aborted = false }
  return id
end
mp.abort_async_command = function(handle)
  for _, a in ipairs(H.async) do
    if a.id == handle then a.aborted = true end
  end
  H.abort_count = (H.abort_count or 0) + 1
  return true
end

mp.get_script_name = function() return "tv" end
mp.get_script_directory = function() return CFG.src_dir or "." end
mp.get_opt = function(name) return nil end
mp.register_script_message = function(name, fn)
  H.script_messages = H.script_messages or {}
  H.script_messages[name] = fn
end
mp.osd_message = function(text)
  H.msgs[#H.msgs + 1] = { level = "osd", text = tostring(text or "") }
end

local function logger(level)
  return function(...)
    local parts = {}
    local n = select("#", ...)
    for i = 1, n do parts[#parts + 1] = tostring(select(i, ...)) end
    H.msgs[#H.msgs + 1] = { level = level, text = table.concat(parts, " ") }
  end
end
mp.msg = {
  log = logger("log"), info = logger("info"), warn = logger("warn"),
  error = logger("error"), fatal = logger("fatal"), verbose = logger("verbose"),
  debug = logger("debug"),
}
mp.log = function(level, text)
  H.msgs[#H.msgs + 1] = { level = tostring(level), text = tostring(text or "") }
end

__H = H
return H
