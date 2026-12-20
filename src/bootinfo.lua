-- SPDX-License-Identifier: GPL-3.0-or-later
-- Shared, cheap, pcall-safe facts reader for the boot animation and About.
-- bootinfo.read(env, opts) returns a flat table and omits anything unknown.
-- env is the normal shared Ctx (state/settings/Config/Util/get_channels/...);
-- direct env keys and opts supply test/build overrides. No file read errors escape.
local M = {}

local function trim(s)
  s = tostring(s or ""):gsub("%z", "")
  s = s:gsub("^%s+", ""):gsub("%s+$", "")
  return s
end

local function firstline(s)
  s = tostring(s or ""):gsub("\r", "")
  return trim((s:match("^[^\n]*") or s))
end

local function read_file(path, opts)
  -- opts.files / env.files let tests (and callers with cached reads) inject
  -- contents or false (missing) without touching /proc or /sys.
  local injected = opts and opts.files
  if type(injected) == "table" and injected[path] ~= nil then
    if injected[path] == false then return nil end
    return tostring(injected[path])
  end
  local ok, data = pcall(function()
    local f = io.open(path, "rb")
    if not f then return nil end
    local d = f:read("*a"); f:close(); return d
  end)
  if ok and data ~= nil then return data end
  return nil
end

-- AUDIT-6 hygiene: read storage with statvfs via LuaJIT FFI on the Linux
-- device instead of forking `df -kP` on the Lua thread at every launch/About.
-- Returns free_bytes, total_bytes or nil (caller keeps its safe fallbacks).
local function statvfs_bytes(mount)
  local ok, ffi = pcall(require, "ffi")
  if not ok or type(ffi) ~= "table" or ffi.os ~= "Linux" then return nil end
  pcall(ffi.cdef, [[
    struct tern_statvfs {
      unsigned long f_bsize, f_frsize;
      unsigned long f_blocks, f_bfree, f_bavail;
      unsigned long f_files, f_ffree, f_favail;
      unsigned long f_fsid, f_flag, f_namemax;
      int __tern_spare[6];
    };
    int statvfs(const char *path, struct tern_statvfs *buf);
  ]])
  local buf = ffi.new("struct tern_statvfs[1]")
  local rc = ffi.C.statvfs(tostring(mount), buf)
  if rc ~= 0 then return nil end
  local b = buf[0]
  local fr = tonumber(b.f_frsize) or 0
  return tonumber(b.f_bavail) * fr, tonumber(b.f_blocks) * fr
end

local function read_shell(cmd, opts)
  if opts and type(opts.shell) == "table" and opts.shell[cmd] ~= nil then
    return opts.shell[cmd] == false and nil or tostring(opts.shell[cmd])
  end
  -- On non-Linux hosts (tests) skip df/cat probes; missing facts are omitted.
  if package.config:sub(1, 1) ~= "/" then return nil end
  local ok, out = pcall(function()
    local p = io.popen(cmd .. " 2>/dev/null", "r")
    if not p then return nil end
    local d = p:read("*a"); p:close(); return d
  end)
  if ok then return out end
  return nil
end

local function meminfo(opts)
  local raw = read_file("/proc/meminfo", opts) or ""
  local total = tonumber(raw:match("MemTotal:%s*(%d+)"))
  local avail = tonumber(raw:match("MemAvailable:%s*(%d+)"))
  return total, avail
end

local function cpuinfo(opts)
  local raw = read_file("/proc/cpuinfo", opts) or ""
  local cores = 0
  for _ in raw:gmatch("processor%s*:") do cores = cores + 1 end
  if cores == 0 then cores = tonumber(trim(read_file("/sys/devices/system/cpu/online", opts) or ""):match("^0%-(%d+)$") or "") and cores or nil end
  local function nz(s) s = trim(s); if s == "" then return nil end; return s end
  local hw = nz(raw:match("Hardware%s*:%s*([^\n]+)"))
  local model = nz(raw:match("Model%s*:%s*([^\n]+)"))
  local part = nz(raw:match("CPU part%s*:%s*([^\n]+)"))
  return cores, hw, model, part
end

local function resolve_edition(env, cfg, getenv)
  local v = env.edition or env.EDITION_LABEL
  if v ~= nil then return v end
  local hw = env.TERN_HWDEC_BUNDLE
  if hw == nil then hw = getenv("TERN_HWDEC_BUNDLE") end
  return (tostring(hw) == "0") and "精简版" or "完整版"
end

local function count_of(v, opts)
  if type(v) == "number" then return v end
  if type(v) == "table" then return #v end
  return nil
end

local function safe_call(fn, ...)
  if type(fn) ~= "function" then return nil end
  local ok, a, b = pcall(fn, ...)
  if not ok then return nil end
  return a, b
end

function M.read(env, opts)
  env = env or {}
  opts = opts or {}
  local cfg = opts.Config or env.Config or {}
  local getenv = opts.getenv or function(k) return os.getenv(k) end
  local info = {}
  -- identity
  info.version = opts.version or env.version or cfg.APP_VERSION
  info.build = opts.build or env.build or cfg.APP_BUILD
  info.edition = resolve_edition(env, cfg, getenv)
  -- VERSIONING.md: display identity + dev detection for boot/About.  Old
  -- versions keep the legacy "version (build)" label; flight versions show
  -- the version and append +dev unless APP_DIR/VERSION is a matching release.
  local U = env.Util
  if type(U) ~= "table" then
    local ok, mod = pcall(require, "util")
    if ok and type(mod) == "table" then U = mod end
  end
  if type(U) == "table" and type(U.version_meta) == "function" then
    local meta = U.version_meta({
      APP_VERSION = info.version, APP_BUILD = info.build,
      APP_SEQ = cfg.APP_SEQ, APP_DIR = cfg.APP_DIR or env.app_dir,
      HOME = cfg.HOME or env.home,
    })
    info.dev = meta.dev and true or false
    info.version_label = (U.version_display and U.version_display(info.version, info.build, info.dev)) or info.version
    info.seq = meta.seq
    info.build_id = meta.build_id
    info.commit = meta.commit
  end
  -- device / SoC
  local cores, hw, cpu_model, part = cpuinfo(opts)
  local model = opts.model or env.model or trim(read_file("/proc/device-tree/model", opts) or "")
  if model == "" then model = cpu_model or hw or nil end
  if model == "" then model = nil end
  local soc = opts.soc or env.soc or hw or part
  if soc == "" then soc = nil end
  info.model = model
  info.soc = soc
  info.cores = opts.cores or env.cores or cores
  -- memory
  local mt, ma = meminfo(opts)
  info.mem_total_kb = opts.mem_total_kb or env.mem_total_kb or mt
  info.mem_avail_kb = opts.mem_avail_kb or env.mem_avail_kb or ma
  -- storage
  local mount = opts.storage_mount or env.storage_mount or "/storage/roms"
  info.storage_mount = mount
  local fs = opts.storage_fs or env.storage_fs
  if not fs then
    local mounts = read_file("/proc/mounts", opts) or ""
    for line in mounts:gmatch("[^\n]+") do
      local dev, mp, typ = line:match("^(%S+)%s+(%S+)%s+(%S+)")
      if mp and mp:gsub("\\040", " ") == mount then fs = typ; break end
    end
  end
  info.storage_fs = fs
  local free_b = opts.storage_free_b or env.storage_free_b
  local total_b = opts.storage_total_b or env.storage_total_b
  if (free_b == nil or total_b == nil) and type(opts.statvfs) == "function" then
    local ok, f, t = pcall(opts.statvfs, mount)
    if ok then free_b = free_b or f; total_b = total_b or t end
  end
  if free_b == nil or total_b == nil then
    local ok, f, t = pcall(statvfs_bytes, mount)
    if ok and f then free_b = free_b or f; total_b = total_b or t end
  end
  if (free_b == nil or total_b == nil) and type(opts.shell) == "table" and opts.shell.df then
    local f, t = tostring(opts.shell.df):match("%s*(%d+)%s+%d+%s+(%d+)%s+%d+%%%s+")
    -- opts.shell.df convention: "<free_bytes> <total_bytes>" is accepted below
    local fb, tb = tostring(opts.shell.df):match("^(%d+)%s+(%d+)$")
    if fb then free_b = free_b or tonumber(fb); total_b = total_b or tonumber(tb) end
  end
  if free_b == nil or total_b == nil then
    local quoted = "'" .. mount:gsub("'", "'\\''") .. "'"
    local out = read_shell("df -kP " .. quoted, opts)
    if out then
      local last
      for line in out:gmatch("[^\n]+") do last = line end
      -- df -kP columns: Filesystem 1024-blocks Used Available Capacity ...
      -- Capture total (2nd) and available (4th); the old pattern only had one
      -- capture so the documented df fallback never set free/total.
      local total_kb, avail_kb = (last or ""):match("^%S+%s+(%d+)%s+%d+%s+(%d+)%s+%d+%%%s+")
      if total_kb and avail_kb then
        if free_b == nil then free_b = tonumber(avail_kb) * 1024 end
        if total_b == nil then total_b = tonumber(total_kb) * 1024 end
      end
    end
  end
  info.storage_free_b = free_b
  info.storage_total_b = total_b
  -- display
  local w, h = cfg.W or 1024, cfg.H or 768
  local vo = getenv("TERN_VO") or opts.vo
  local mode = (vo and vo ~= "") and tostring(vo):upper() or "KMSDRM"
  info.display = opts.display or env.display or string.format("%d×%d · %s", w, h, mode)
  -- network
  local net = opts.network or env.network
  if not net then
    local state = trim(read_file("/sys/class/net/wlan0/operstate", opts) or "")
    if state == "up" then net = "wlan0 已连接" elseif state ~= "" then net = "wlan0 " .. state end
  end
  info.network = net
  -- battery (first power_supply with a capacity)
  local batt = opts.battery or env.battery
  if not batt then
    local function lines(raw)
      local out = {}
      for l in (tostring(raw or "") .. "\n"):gmatch("([^\n]*)\n") do out[#out + 1] = trim(l) end
      return out
    end
    -- Read capacity/status from the type=Battery node only.  ac/usb on the
    -- handheld have type lines but no capacity file (and capacity glob output
    -- can be shorter than the type/status lists), so index-aligned globs were
    -- wrong both ways: concatenated states and then a missing battery row.
    local function battery_field(field)
      local cmd = "for d in /sys/class/power_supply/*; do [ \"$(cat \"$d/type\" 2>/dev/null)\" = Battery ] && cat \"$d/" .. field .. "\" 2>/dev/null; done"
      local v = read_shell(cmd, opts)
      if v ~= nil and trim(v) ~= "" then return trim(v) end
      return nil
    end
    local c = tonumber((battery_field("capacity") or ""):match("^(%d+)") or "")
    local st = battery_field("status") or ""
    if not c then
      -- Fallback for injected/older shells: index by the parallel type list.
      local caps = lines(read_shell("cat /sys/class/power_supply/*/capacity", opts))
      local sts = lines(read_shell("cat /sys/class/power_supply/*/status", opts))
      local types = lines(read_shell("cat /sys/class/power_supply/*/type", opts))
      local idx = 1
      for j, t in ipairs(types) do if t:lower() == "battery" then idx = j; break end end
      c = tonumber((caps[idx] or ""):match("^(%d+)") or "")
      st = sts[idx] or sts[1] or ""
    end
    if c then
      local word = ({ Charging = "充电中", Discharging = "未充电", Full = "已充满", ["Not charging"] = "未充电" })[st] or st
      batt = word ~= "" and string.format("%d%% · %s", c, word) or (tostring(c) .. "%")
    end
  end
  info.battery = batt
  -- player/runtime versions
  local mpobj = opts.mp or env.mp or mp
  local function prop(name)
    if type(mpobj) == "table" or type(mpobj) == "userdata" then
      local ok, v = pcall(function() return mpobj.get_property(name) end)
      if ok then return v end
    end
    return nil
  end
  info.mpv_version = opts.mpv_version or env.mpv_version or prop("mpv-version")
  info.ffmpeg_version = opts.ffmpeg_version or env.ffmpeg_version or prop("ffmpeg-version")
  info.luajit = opts.luajit or env.luajit or (jit and jit.version) or _VERSION
  info.gptokeyb = opts.gptokeyb or env.gptokeyb or env.TERN_GPTOKEYB or getenv("TERN_GPTOKEYB")
  -- app location / data
  local app_dir = opts.app_dir or env.app_dir or cfg.APP_DIR
  info.app_dir = app_dir
  local slot = opts.slot or env.slot
  if not slot then
    local st = env.state
    slot = st and st.selfUpdate and st.selfUpdate.slot
  end
  if not slot and app_dir then
    slot = tostring(app_dir):match("/app/([A-Za-z0-9_-]+)/?$")
    slot = slot and ("app/" .. slot) or "base"
  end
  info.slot = slot
  info.bundle_id = opts.bundle_id or env.bundle_id or env.TERN_BUNDLE_ID or getenv("TERN_BUNDLE_ID")
  info.home = opts.home or env.home or cfg.HOME
  -- uptime / timing
  local util = opts.Util or env.Util
  if not util then local ok, u = pcall(require, "util"); if ok then util = u end end
  local up = opts.uptime_s or env.uptime_s
  if up == nil and util and type(util.uptime_ms) == "function" then
    local ok, ms = pcall(util.uptime_ms)
    if ok and ms then
      -- "本次" means this Tern TV session, not the handheld's system uptime:
      -- subtract the script-load baseline captured by Util.BOOT_UPTIME_MS.
      local base = tonumber(util.BOOT_UPTIME_MS) or 0
      up = math.max(0, math.floor((tonumber(ms) or 0) - base) / 1000)
    end
  end
  info.uptime_s = up
  info.last_run = opts.last_run or env.last_run or env.TERN_LAST_RUN or getenv("TERN_LAST_RUN")
  local boot = opts.boot_ms or env.boot_ms
  if boot == nil and env.state then boot = env.state.boot_ms end
  info.boot_ms = boot
  -- app state counts (omit when the caller cannot supply them)
  local sources = opts.sources or env.sources
  if sources == nil and type(env.list_sources) == "function" then local ok, v = pcall(env.list_sources); if ok then sources = v end end
  if sources == nil and type(env.get_sources) == "function" then local ok, v = pcall(env.get_sources); if ok then sources = v end end
  info.sources = count_of(sources, opts)
  local channels = opts.channels or env.channels
  if channels == nil and type(env.get_channels) == "function" then local ok, v = pcall(env.get_channels); if ok then channels = v end end
  info.channels = count_of(channels, opts)
  local groups = opts.groups or env.groups
  if groups == nil and type(env.get_tabs) == "function" then local ok, v = pcall(env.get_tabs); if ok then groups = v end end
  info.groups = count_of(groups, opts)
  if type(info.edition) == "nil" then info.edition = nil end
  return info
end

return M
