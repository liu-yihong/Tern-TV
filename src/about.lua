-- SPDX-License-Identifier: GPL-3.0-or-later
-- About: four tabs (概览 / 系统 / 许可 / 致谢), license + source viewer,
-- diagnostics export, update/replay hooks and small watch-time helpers.
-- State lives in state.about = { tab, scroll, viewer, msg }; the views draw it.
local M = {}

M.TABS = {
  { id = "overview", label = "概览" },
  { id = "system", label = "系统" },
  { id = "license", label = "许可" },
  { id = "credits", label = "致谢" },
}

local function trim(s) return (tostring(s or ""):gsub("^%s+", ""):gsub("%s+$", "")) end

local function utf8chars(s)
  local out, i = {}, 1
  s = tostring(s or "")
  while i <= #s do
    local b = s:byte(i)
    local n = b >= 0xF0 and 4 or b >= 0xE0 and 3 or b >= 0xC0 and 2 or 1
    out[#out + 1] = s:sub(i, i + n - 1); i = i + n
  end
  return out
end

local function wrap_words(text, maxu)
  -- Word-aware wrapping for the licence viewer: fixed character chunks split
  -- indented licence lines mid-word (e.g. "GNU GE / NERAL").  Trim indentation,
  -- break at spaces where possible, and split only a single overlong word.
  local out = {}
  for raw in (tostring(text or "") .. "\n"):gmatch("([^\n]*)\n") do
    local line = raw:gsub("\r$", ""):gsub("^%s+", ""):gsub("%s+$", "")
    if line == "" then out[#out + 1] = ""
    else
      local cur = ""
      for word in line:gmatch("%S+") do
        local w = word
        while #utf8chars(w) > maxu do
          if cur ~= "" then out[#out + 1] = cur; cur = "" end
          local cs = utf8chars(w)
          out[#out + 1] = table.concat(cs, "", 1, maxu)
          w = table.concat(cs, "", maxu + 1)
        end
        if cur == "" then cur = w
        elseif #utf8chars(cur) + 1 + #utf8chars(w) <= maxu then cur = cur .. " " .. w
        else out[#out + 1] = cur; cur = w end
      end
      if cur ~= "" then out[#out + 1] = cur end
    end
  end
  return out
end

local function cfg_of(ctx) return (ctx and ctx.Config) or {} end
local function state_of(ctx) return ctx and ctx.state end

-- VERSIONING.md: display identity for About/diagnostics.  Flight versions show
-- the version (with +dev for working-tree/hand-copied builds); old versions
-- keep their "version (uiuxNN)" label for rollback targets.  ctx.Util is used
-- when present; standalone previews require util directly.
local function util_of(ctx)
  if ctx and ctx.Util then return ctx.Util end
  local ok, U = pcall(require, "util")
  if ok and type(U) == "table" then return U end
  return nil
end
local function version_view(ctx, info)
  info = info or {}
  local c = cfg_of(ctx)
  if c.APP_VERSION == nil then
    -- Some callers (harness/testapi) pass a reduced context; fall back to the
    -- module config so diagnostics still carry the full version identity.
    local ok, C = pcall(require, "config")
    if ok and type(C) == "table" then c = C end
  end
  local U = util_of(ctx)
  local version = tostring(info.version or c.APP_VERSION or "?")
  local build = tostring(info.build or c.APP_BUILD or "?")
  local f = (U and U.flight_info and U.flight_info(version)) or nil
  local dev = false
  if f and U.is_dev_build then dev = U.is_dev_build(c) and true or false end
  local label
  if U and U.version_display then label = U.version_display(version, build, dev)
  elseif build ~= "" and build ~= "?" and build ~= version then label = version .. " (" .. build .. ")"
  else label = version end
  return { version = version, build = build, flight = f, dev = dev, label = label, util = U, cfg = c }
end

function M.info(ctx, opts)
  -- Bootinfo reads /proc, /sys and shells out for fallback facts.  About
  -- redraws on every scroll key, so keep one snapshot per About visit; without
  -- this the credits page became laggy after reaching the bottom (DOWN at the
  -- end still re-rendered even though the visible row did not change).
  local a = state_of(ctx) and state_of(ctx).about
  local use_cache = type(opts) ~= "table" and type(a) == "table"
  if use_cache and a._info then return a._info end
  local ok, B = pcall(require, "bootinfo")
  if ok and B and B.read then
    local o = {}
    if type(opts) == "table" then for k, v in pairs(opts) do o[k] = v end end
    local st = state_of(ctx)
    if o.boot_ms == nil and st and st.boot_ms ~= nil then o.boot_ms = st.boot_ms end
    local ok2, info = pcall(B.read, ctx, o)
    if ok2 and type(info) == "table" then if use_cache then a._info = info end; return info end
  end
  local c = cfg_of(ctx)
  return { version = c.APP_VERSION, build = c.APP_BUILD, home = c.HOME, app_dir = c.APP_DIR }
end

function M.open(ctx, tab)
  ctx.state.about = { tab = tab or "overview", scroll = 1, viewer = nil, msg = nil }
  return ctx.state.about
end

function M.ensure(ctx)
  local a = ctx.state.about
  if not a then return nil end
  if type(a) ~= "table" then a = M.open(ctx); return a end
  local valid = false
  for _, t in ipairs(M.TABS) do if t.id == a.tab then valid = true end end
  if not valid then a.tab = "overview" end
  a.scroll = math.max(1, tonumber(a.scroll) or 1)
  return a
end

function M.close(ctx)
  ctx.state.about = nil
  return true
end

local function tab_index(tab)
  for i, t in ipairs(M.TABS) do if t.id == tab then return i end end
  return 1
end
M.tab_index = tab_index

local function is_full(ctx, info)
  info = info or M.info(ctx)
  return (info.edition == "完整版") or (ctx and ctx.EDITION_LABEL == "完整版")
end
M.is_full = is_full

local function fmt_ms(ms)
  ms = tonumber(ms)
  if not ms then return nil end
  if ms >= 1000 then return string.format("%.2f s", ms / 1000) end
  return string.format("%d ms", math.floor(ms + 0.5))
end

local function fmt_bytes(b)
  b = tonumber(b)
  if not b then return nil end
  if b >= 1073741824 then return string.format("%.1f GB", b / 1073741824) end
  if b >= 1048576 then return string.format("%.1f MB", b / 1048576) end
  if b >= 1024 then return string.format("%.0f KB", b / 1024) end
  return string.format("%d B", b)
end

local function fmt_dur(s)
  s = math.max(0, math.floor(tonumber(s) or 0))
  if s >= 3600 then return string.format("%d 小时 %d 分", math.floor(s / 3600), math.floor((s % 3600) / 60)) end
  if s >= 60 then return string.format("%d 分", math.floor(s / 60)) end
  return string.format("%d 秒", s)
end

function M.watch_seconds(ctx)
  if ctx and ctx.Quit and type(ctx.Quit.watch_seconds) == "function" then
    local ok, v = pcall(ctx.Quit.watch_seconds)
    if ok and tonumber(v) then return tonumber(v) end
  end
  local st = state_of(ctx) or {}
  local s = tonumber(st.watchSeconds)
  if s and s > 0 then return s end
  local c = cfg_of(ctx)
  local f = io.open(tostring(c.HOME or "") .. "/watch_time.txt", "r")
  if f then
    local raw = f:read("*a") or ""; f:close()
    local d = raw:match("date=([^\r\n]+)")
    local v = tonumber(raw:match("seconds=(%d+)"))
    local today = os.getenv("TERN_TODAY") or os.date("%Y-%m-%d")
    if v and (not d or d == today) then return v end
  end
  return s or 0
end

function M.watch_week_seconds(ctx)
  if ctx and ctx.Quit and type(ctx.Quit.watch_week_seconds) == "function" then
    local ok, v = pcall(ctx.Quit.watch_week_seconds)
    if ok and tonumber(v) then return tonumber(v) end
  end
  -- Older Quit modules do not have the weekly API: show today's time twice
  -- rather than hiding the week figure.
  return M.watch_seconds(ctx)
end

function M.watch_text(ctx)
  return "今天 " .. fmt_dur(M.watch_seconds(ctx)) .. " · 本周 " .. fmt_dur(M.watch_week_seconds(ctx))
end

-- AUDIT-8 hygiene: SelfUpdate.whats_new() reads and parses JSON files.  Cache
-- the result once per About visit (M.open creates a fresh state.about) so the
-- overview row and both renderers' footer do not re-read it on every redraw.
function M.whats_new(ctx)
  local a = state_of(ctx) and state_of(ctx).about
  if type(a) == "table" then
    if a._whats_new_loaded then return a._whats_new end
    a._whats_new_loaded = true
    local wn = nil
    if ctx.SelfUpdate and type(ctx.SelfUpdate.whats_new) == "function" then
      local ok, w = pcall(ctx.SelfUpdate.whats_new)
      if ok and type(w) == "table" and type(w.notes) == "table" and #w.notes > 0 then wn = w end
    end
    a._whats_new = wn
    return wn
  end
  -- Standalone callers without an open About state: probe directly, no cache.
  if ctx.SelfUpdate and type(ctx.SelfUpdate.whats_new) == "function" then
    local ok, w = pcall(ctx.SelfUpdate.whats_new)
    if ok and type(w) == "table" and type(w.notes) == "table" and #w.notes > 0 then return w end
  end
  return nil
end

local function set_msg(ctx, a, msg)
  a.msg = msg
end

function M.overview_rows(ctx, info)
  info = info or M.info(ctx)
  local c = cfg_of(ctx)
  local rows = {}
  local function add(label, tone, bold)
    if label ~= nil and label ~= "" then rows[#rows + 1] = { label = tostring(label), tone = tone, bold = bold or false } end
  end
  local edition = info.edition or (ctx and ctx.EDITION_LABEL) or "完整版"
  local vv = version_view(ctx, info)
  add("Tern TV " .. vv.label .. " · " .. tostring(edition), "accent", true)
  if vv.flight then
    -- New scheme: publish date (and "当天第 N 版" for b..z).  A dev build is
    -- not published: show its version date plus 开发版 · 尚未发布.
    local fl = vv.flight
    local extra = (fl.flight and fl.flight > 1) and (" · 当天第 " .. tostring(fl.flight) .. " 版") or ""
    if vv.dev then add("版本日期 " .. tostring(fl.date) .. extra .. " · 开发版 · 尚未发布", "dim")
    else add("发布于 " .. tostring(fl.date) .. extra, "dim") end
  end
  add("程序: " .. tostring(info.slot or "base") .. " · " .. (vv.flight and vv.label or tostring(info.build or c.APP_BUILD or "?")))
  local mpv = tostring(info.mpv_version or "")
  local short = mpv:match("(%d+%.%d+)")
  add("播放器 mpv" .. (short and (" " .. short) or "") .. " · Lua UI · " .. tostring(c.W or 1024) .. "×" .. tostring(c.H or 768))
  local dec = "未知"
  if ctx.Overlays and type(ctx.Overlays.decoder_label) == "function" then
    local ok, d = pcall(ctx.Overlays.decoder_label); if ok and d then dec = d end
  end
  add("当前解码: " .. tostring(dec))
  add("数据目录: " .. tostring(info.home or c.HOME or "?"))
  local sc = tonumber(info.sources) or 0
  local cc = tonumber(info.channels) or 0
  local counts = "节目源 " .. tostring(sc) .. " 个 · 频道 " .. tostring(cc) .. " 个"
  if info.groups then counts = counts .. " · 分组 " .. tostring(info.groups) .. " 组" end
  add(counts)
  if info.boot_ms then add("本次启动 " .. fmt_ms(info.boot_ms)) end
  -- §5.3 watch stats: rolling 7-day history from watch_time.txt, shown in 概览
  -- (the 系统 运行 row keeps the same 今天 · 本周 text).  AUDIT-8 V5: radio
  -- listening time is 收听, not 观看.
  add((ctx.is_radio and ctx.is_radio() and "收听: " or "观看: ") .. M.watch_text(ctx), "dim")
  local hint = "检查新版本：A"
  if ctx.SelfUpdate and type(ctx.SelfUpdate.about_hint) == "function" then
    local ok, h = pcall(ctx.SelfUpdate.about_hint); if ok and h and h ~= "" then hint = tostring(h) end
  end
  add(hint, "accent")
  -- AUDIT-6 §5.1: after an update (or any time the current build's notes are in
  -- .selfupdate/update.json), offer a re-show line from 概览.  Y opens the same
  -- dialog as the one-time post-update notes screen.
  local wn = M.whats_new(ctx)
  if wn then add("查看更新内容：Y", "accent") end
  -- AUDIT-6 UX-Z: the 许可 tab is the licence home now; point there instead
  -- of at THIRD_PARTY.md, which is not shown in the app.
  add("许可：GPL-3.0-or-later · 见“许可”", "dim")
  return rows
end

-- AUDIT-6 follow-up: the bundled mpv is a custom hbiyik/mpv build from a pinned
-- commit tarball; without .git history mpv reports the git-describe suffix as
-- `-UNKNOWN` (e.g. "mpv v0.42.0-UNKNOWN").  That is build provenance, not an
-- error.  Show it as a custom build while keeping the raw string in diagnostics.
local function mpv_label(raw)
  local mv = tostring(raw or "")
  if mv == "" then return nil end
  if not mv:match("^mpv[%s%-]") then mv = "mpv " .. mv end
  if mv:match("%-UNKNOWN$") then mv = mv:gsub("%-UNKNOWN$", "") .. " (custom build)" end
  return mv
end

function M.system_rows(ctx, info)
  info = info or M.info(ctx)
  local rows = {}
  local function add(label, value, tone)
    if value ~= nil and value ~= "" then rows[#rows + 1] = { label = label, value = tostring(value), tone = tone } end
  end
  add("设备", info.model)
  add("SoC", info.soc)
  add("核心", info.cores and (tostring(info.cores) .. " 核") or nil)
  if info.mem_total_kb then
    local total = tonumber(info.mem_total_kb) or 0
    local avail = tonumber(info.mem_avail_kb)
    local v = avail and string.format("%d MB 可用 / %d MB", math.floor(avail / 1024), math.floor(total / 1024))
      or string.format("%d MB", math.floor(total / 1024))
    add("内存", v)
  elseif info.mem_avail_kb then add("内存", string.format("%d MB 可用", math.floor(tonumber(info.mem_avail_kb) / 1024))) end
  if info.storage_mount then
    local parts = { tostring(info.storage_mount) }
    if info.storage_fs then parts[#parts + 1] = tostring(info.storage_fs) end
    local fb, tb = fmt_bytes(info.storage_free_b), fmt_bytes(info.storage_total_b)
    if fb and tb then parts[#parts + 1] = fb .. " 可用 / " .. tb
    elseif fb then parts[#parts + 1] = fb .. " 可用" end
    add("存储", table.concat(parts, " · "))
  end
  add("显示", info.display)
  add("网络", info.network)
  add("电量", info.battery)
  if info.mpv_version then add("播放器", mpv_label(info.mpv_version)) end
  local comps = {}
  if info.ffmpeg_version and info.ffmpeg_version ~= "" then
    local fv = tostring(info.ffmpeg_version):gsub("^ffmpeg%s+version%s+", "")
    comps[#comps + 1] = "FFmpeg " .. fv
  end
  if info.luajit and info.luajit ~= "" then comps[#comps + 1] = tostring(info.luajit) end
  if #comps > 0 then add("组件", table.concat(comps, " · ")) end
  add("手柄", info.gptokeyb)
  if info.slot or info.build then
    local vv = version_view(ctx, info)
    local s = tostring(info.slot or "base") .. " · " .. (vv.flight and vv.label or tostring(info.build or "?"))
    if info.edition then s = s .. " · " .. tostring(info.edition) end
    if info.bundle_id then s = s .. " · 硬件解码包 " .. tostring(info.bundle_id) end
    add("程序", s)
  end
  add("数据", info.home)
  local run = {}
  if info.uptime_s then run[#run + 1] = "本次 " .. fmt_dur(info.uptime_s) end
  run[#run + 1] = M.watch_text(ctx)
  add("运行", table.concat(run, " · "))
  add("上次运行", info.last_run)
  if info.boot_ms then add("开机", fmt_ms(info.boot_ms)) end
  return rows
end

function M.credit_rows(ctx, info)
  info = info or M.info(ctx)
  local rows = {}
  local ok, C = pcall(require, "credits")
  if not ok or type(C) ~= "table" then
    return { { label = "致谢数据不可用", tone = "dim" } }
  end
  -- AUDIT-6 UX-X: two-line rows.  Line 1 is the name plus a readable licence
  -- (SIL OFL is shortened so it fits a 480 px bitmap row); line 2 is the
  -- dimmed version/file.  Previously name · version · licence ran off the
  -- bitmap canvas and cut the licence mid-word.
  local LICENCE_SHORT = {
    ["SIL Open Font License 1.1"] = "SIL OFL 1.1",
    ["SIL Open Font License 1.1 (as shipped)"] = "SIL OFL 1.1 (as shipped)",
    ["Apache License 2.0"] = "Apache-2.0",
  }
  local function add_entry(e)
    local name = tostring(e.name or "?")
    local license = tostring(e.license or "")
    local short = LICENCE_SHORT[license] or license
    rows[#rows + 1] = {
      label = name .. (short ~= "" and (" · " .. short) or ""),
      sub = tostring(e.version or ""), name = name, license = license, license_short = short,
      version = tostring(e.version or ""), note = e.note, tone = "text",
    }
  end
  rows[#rows + 1] = { label = "组件与字体", section = true, tone = "accent" }
  -- AUDIT-6 UX-X: with two-line rows the retro page holds 8 rows, so keep the
  -- lean notice on the first page (right under the section header) instead of
  -- burying it after the 10 base entries where it would need extra scrolling.
  if not is_full(ctx, info) then
    rows[#rows + 1] = { label = "精简版不含硬件解码包；硬件组件与运行时库见完整版。", tone = "dim" }
  end
  for _, e in ipairs(C.base or {}) do add_entry(e) end
  if is_full(ctx, info) then
    rows[#rows + 1] = { label = "硬件解码组件（完整版）", section = true, tone = "accent" }
    for _, e in ipairs(C.full or {}) do add_entry(e) end
  end
  return rows
end

-- AUDIT-6 UX-X: fit line 1 without ever sacrificing the licence.  The name
-- is shortened with the view's fit helper first, and the licence stays whole.
function M.credit_line(row, maxw, measure, fit)
  local label = tostring(row.label or "")
  if not measure or not fit or measure(label) <= maxw then return label end
  local name, lic = row.name, row.license_short
  if name and lic and lic ~= "" then
    local suffix = " · " .. lic
    local room = maxw - measure(suffix)
    if room > 0 then return fit(name, room) .. suffix end
  end
  return fit(label, maxw)
end
-- Visible credit rows: modern has room for two 46 px rows; the bitmap canvas
-- uses a 34 px two-line pitch, so 8 rows fit between the tabs and the hint rule.
function M.credit_show(theme) return (theme == "modern") and 12 or 8 end

function M.license_rows(ctx, info)
  info = info or M.info(ctx)
  local rows = {}
  local function add(label, tone) rows[#rows + 1] = { label = label, tone = tone or "text" } end
  local vv = version_view(ctx, info)
  add("Tern TV " .. vv.label .. " · " .. tostring(info.edition or (ctx and ctx.EDITION_LABEL) or "完整版"), "accent")
  add("Copyright (C) 2026 liu-yihong 及贡献者")
  add("本程序是自由软件：你可以依据 GNU 通用公共许可证第 3 版或（按你的选择）更高版本重新发布和修改它。")
  add("本程序不提供任何担保。")
  add("源代码  github.com/liu-yihong/Tern-TV")
  add("字形 SIL OFL 1.1 · 拼音数据 MIT", "dim")
  add("节目源来自第三方公开列表。", "dim")
  add("Tern TV 不提供、不托管任何直播内容。", "dim")
  if is_full(ctx, info) then add("源码与书面提供：见 SOURCE.txt", "dim") end
  return rows
end

function M.rows(ctx, info)
  info = info or M.info(ctx)
  local a = M.ensure(ctx)
  local tab = a and a.tab or "overview"
  if tab == "system" then return M.system_rows(ctx, info) end
  if tab == "license" then return M.license_rows(ctx, info) end
  if tab == "credits" then return M.credit_rows(ctx, info) end
  return M.overview_rows(ctx, info)
end

function M.qr_runs(ctx)
  local ok, qr = pcall(require, "qr_repo")
  if not ok or type(qr) ~= "table" or type(qr.rows) ~= "table" then return nil, nil end
  local runs = {}
  local n = qr.modules or #qr.rows
  for r = 1, n do
    local row = tostring(qr.rows[r] or "")
    local k = 1
    while k <= #row do
      if row:sub(k, k) == "X" then
        local e = k
        while e + 1 <= #row and row:sub(e + 1, e + 1) == "X" do e = e + 1 end
        runs[#runs + 1] = { row = r - 1, col = k - 1, len = e - k + 1 }
        k = e + 1
      else k = k + 1 end
    end
  end
  return qr, runs
end

local function read_file(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local d = f:read("*a"); f:close(); return d
end

function M.license_text(ctx, name, opts)
  name = name or "LICENSE"
  local c = cfg_of(ctx)
  local dirs = {}
  if opts and opts.dir then dirs[#dirs + 1] = tostring(opts.dir) end
  if c.APP_DIR then dirs[#dirs + 1] = tostring(c.APP_DIR); dirs[#dirs + 1] = tostring(c.APP_DIR) .. "/ports/tern-tv" end
  if c.HOME then dirs[#dirs + 1] = tostring(c.HOME); dirs[#dirs + 1] = tostring(c.HOME) .. "/ports/tern-tv" end
  if opts and opts.extra_dirs then for _, d in ipairs(opts.extra_dirs) do dirs[#dirs + 1] = tostring(d) end end
  for _, d in ipairs(dirs) do
    local text = read_file(d .. "/" .. name)
    if text then
      -- A full-edition install receiving a lean app stage can keep a lean
      -- SOURCE.txt in the slot (the staging updater may predate the copy fix).
      -- Prefer the full-edition copy at the shared HOME when available.
      if name == "SOURCE.txt" and text:find("Variant: lean", 1, true) and is_full(ctx) then
        local home = cfg_of(ctx).HOME
        local full = home and read_file(tostring(home) .. "/SOURCE.txt")
        if full and full:find("Variant: full", 1, true) then return full end
      end
      return text
    end
  end
  if name == "SOURCE.txt" then
    for _, d in ipairs(dirs) do
      local text = read_file(d .. "/assets/SOURCE.txt")
      if text then return text end
    end
  end
  return nil
end

function M.build_viewer(ctx, name, opts)
  local text = M.license_text(ctx, name, opts)
  if not text then return nil, "未找到 " .. tostring(name) .. " 文件" end
  local theme = (ctx.settings and ctx.settings.theme) or "modern"
  local maxu = (theme == "modern") and 44 or 26
  local raw = wrap_words(text, maxu)
  -- Drop a trailing empty line introduced by the final newline.
  while #raw > 0 and raw[#raw] == "" do table.remove(raw) end
  local lines = {}
  for i, s in ipairs(raw) do lines[i] = { msg = s } end
  local title = (name == "LICENSE") and "许可证全文" or "源代码提供说明"
  return { title = title, source = name, lines = lines, top = 1 }
end

local function redact(ctx, s)
  -- AUDIT-6 T3: diagnostics use the stronger scheme+host+port+extension
  -- reduction (Util.redact_diagnostics_text), never the log redactor: that one
  -- keeps Xtream /live/<user>/<pass>/<id>.ts path credentials.
  local fn = ctx.Util and ctx.Util.redact_diagnostics_text
  if type(fn) ~= "function" then
    local ok, mod = pcall(require, "util")
    if ok and type(mod) == "table" and type(mod.redact_diagnostics_text) == "function" then
      fn = mod.redact_diagnostics_text
    end
  end
  if type(fn) == "function" then
    local ok, out = pcall(fn, s); if ok then return out end
  end
  -- Last-resort fallback if util is unavailable: the same reduction inline.
  return (tostring(s or ""):gsub("([%a][%w+.-]*://[^%s\"'<>]+)", function(u)
    local scheme, rest = u:match("^(%a[%w+.-]*://)(.*)$")
    if not scheme then return u end
    local auth = (rest:match("^([^/?#]*)") or ""):gsub("^.*@", "")
    local path = ((rest:match("^[^/?#]*(.*)") or ""):match("^([^?#]*)") or "")
    local ext = (path:match("([^/]+)/*$") or ""):match("%.([%w]+)[^%w]*$")
    if ext then return scheme .. auth .. "/…/*." .. ext:lower() end
    return scheme .. auth .. "/…"
  end))
end

local function serialize(v, indent)
  indent = indent or ""
  if type(v) == "table" then
    local keys = {}; for k in pairs(v) do keys[#keys + 1] = tostring(k) end; table.sort(keys)
    local out = { "{" }
    for _, k in ipairs(keys) do out[#out + 1] = indent .. "  " .. tostring(k) .. "=" .. serialize(v[k], indent .. "  ") .. "," end
    out[#out + 1] = indent .. "}"
    return table.concat(out, "\n")
  end
  if type(v) == "string" then return string.format("%q", v) end
  return tostring(v)
end

function M.diagnostics_path(ctx, opts)
  opts = opts or {}
  local dir = opts.dir or ctx.DIAG_DIR or (cfg_of(ctx).DIAG_DIR) or os.getenv("TERN_DIAG_DIR") or "/storage/roms/TV"
  local date = opts.date or os.getenv("TERN_DIAG_DATE") or os.date("%Y%m%d-%H%M%S")
  return tostring(dir):gsub("/+$", "") .. "/tern-diagnostics-" .. tostring(date) .. ".txt"
end

function M.diagnostics_text(ctx, info)
  info = info or M.info(ctx)
  local c = cfg_of(ctx)
  local out = {}
  local function add(s) out[#out + 1] = tostring(s) end
  add("Tern TV 诊断信息")
  add("生成时间: " .. os.date("%Y-%m-%d %H:%M:%S"))
  add("只读诊断；URL 已缩短为协议+主机+端口+扩展名，查询参数与 userinfo 已隐藏。")
  add("")
  add("[关于 / 系统]")
  for _, r in ipairs(M.overview_rows(ctx, info)) do add(r.label) end
  for _, r in ipairs(M.system_rows(ctx, info)) do add(tostring(r.label) .. ": " .. tostring(r.value)) end
  local vv = version_view(ctx, info)
  if vv.flight then
    -- VERSIONING.md: diagnostics keep the full machine identity (version, seq,
    -- canonical build id and the VERSION commit), even though the UI is short.
    local meta = (vv.util and vv.util.version_meta and vv.util.version_meta(vv.cfg)) or {}
    local seq = tostring((vv.cfg and vv.cfg.APP_SEQ) or meta.seq or "?")
    local bid = tostring(meta.build_id or ("tern-tv-" .. vv.version))
    local detail = "版本详情: " .. vv.label .. " · seq " .. seq .. " · 构建 " .. bid
    if meta.commit and meta.commit ~= "" then detail = detail .. " · commit " .. tostring(meta.commit) end
    if vv.dev then detail = detail .. " · 开发版" end
    add(detail)
  end
  if info.mpv_version and tostring(info.mpv_version):match("%-UNKNOWN$") then
    add("播放器原始版本: " .. tostring(info.mpv_version))
  end
  add("")
  add("[设置]")
  local stext = read_file(tostring(c.SETTINGS_PATH or (tostring(c.HOME or "") .. "/settings.txt")))
  if not stext and ctx.settings then stext = serialize(ctx.settings, "") end
  if stext and stext ~= "" then add(redact(ctx, stext)) else add("(无设置)") end
  local logs = { "tern.log", "launcher.log" }
  for _, name in ipairs(logs) do
    add("")
    add("[最后 200 行 · " .. name .. "，URL 已缩短为协议+主机+端口+扩展名]")
    local raw = read_file(tostring(c.HOME or "") .. "/" .. name) or ""
    raw = raw:gsub("\r", "")
    local lines = {}
    for line in (raw .. "\n"):gmatch("([^\n]*)\n") do lines[#lines + 1] = line end
    local first = math.max(1, #lines - 199)
    if #lines == 0 then add("(无日志)") end
    for i = first, #lines do add(redact(ctx, lines[i])) end
  end
  return table.concat(out, "\n") .. "\n"
end

function M.export_diagnostics(ctx, opts)
  opts = opts or {}
  local path = M.diagnostics_path(ctx, opts)
  local text = M.diagnostics_text(ctx, opts.info)
  local dir = path:match("^(.*)/[^/]+$")
  if dir and dir ~= "" then pcall(function() os.execute("mkdir -p '" .. dir:gsub("'", "'\\''") .. "'") end) end
  local ok, err
  if ctx.Util and type(ctx.Util.write_atomic) == "function" then
    local okw, e = pcall(ctx.Util.write_atomic, path, text); ok, err = okw, e
  else
    ok, err = pcall(function() local f = assert(io.open(path, "w")); f:write(text); f:close() end)
  end
  if not ok then return nil, tostring(err) end
  return path
end

function M.cycle_tab(ctx, dir)
  local a = M.ensure(ctx); if not a then return end
  local i = tab_index(a.tab)
  i = ((i - 1 + (dir or 1)) % #M.TABS) + 1
  a.tab = M.TABS[i].id; a.scroll = 1; a.msg = nil; a.viewer = nil
  return a.tab
end

local function replay(ctx, a)
  local ba = ctx.BootAnim or ctx.bootanim
  if ba and type(ba.replay) == "function" then
    local ok, err = pcall(ba.replay)
    if ok then return true end
    set_msg(ctx, a, "重播开机动画失败：" .. tostring(err))
    return false
  end
  set_msg(ctx, a, "未找到开机动画" )
  return false
end

local function toast(ctx, msg)
  if ctx.Overlays and type(ctx.Overlays.toast) == "function" then pcall(ctx.Overlays.toast, msg) end
end

function M.key(ctx, k)
  local a = M.ensure(ctx); if not a then return false end
  local render = ctx.render or function() end
  k = tostring(k or "")
  local function done() pcall(render); return true end
  -- AUDIT-6 T7: 'b' is R2 (volume up), not "close".  L2/R2 reach the same
  -- Volume.volume_key path as the list/playback in every About view (including
  -- the licence/source viewer); only the B button ('x') and START/SELECT close.
  if k == "v" or k == "b" then
    local vol = ctx.Volume or ctx.volume
    if vol and type(vol.volume_key) == "function" then pcall(vol.volume_key, k) end
    return true
  end
  if a.viewer then
    local v = a.viewer
    local n = #(v.lines or {})
    if k == "UP" then v.top = math.max(1, (v.top or 1) - 1)
    elseif k == "DOWN" then v.top = math.min(math.max(1, n - 13), (v.top or 1) + 1)
    elseif k == "l" or k == "LEFT" then v.top = math.max(1, (v.top or 1) - 14)
    elseif k == "r" or k == "RIGHT" then v.top = math.min(math.max(1, n - 13), (v.top or 1) + 14)
    elseif k == "x" or k == "q" or k == "z" or k == "p" then a.viewer = nil; a.msg = nil
    else return done() end
    v.top = math.max(1, math.min(v.top or 1, math.max(1, n - 13)))
    return done()
  end
  if k == "l" or k == "LEFT" then M.cycle_tab(ctx, -1); return done() end
  if k == "r" or k == "RIGHT" then M.cycle_tab(ctx, 1); return done() end
  -- Key names: harness/controller B -> "x" (also START q, SELECT z); physical X -> "p", Y -> "f".
  if k == "x" or k == "q" or k == "z" then M.close(ctx); return done() end
  local tab = a.tab or "overview"
  if k == "UP" or k == "DOWN" then
    -- Only the scrollable tabs move, and never past the last page.  At the
    -- end, ignore the key without re-rendering (and re-running bootinfo).
    if tab ~= "system" and tab ~= "credits" then return true end
    local old = a.scroll or 1
    local new = old
    if k == "UP" then new = math.max(1, old - 1) else
      local theme = (ctx.settings and ctx.settings.theme) or "modern"
      local show = (tab == "credits") and M.credit_show(theme) or ((theme == "modern") and 12 or 11)
      new = math.min(math.max(1, #M.rows(ctx) - show + 1), old + 1)
    end
    a.scroll = new
    if new == old then return true end
    return done()
  end
  if k == "c" or k == "ENTER" then
    if tab == "overview" then
      if ctx.SelfUpdate and type(ctx.SelfUpdate.manual_check) == "function" then
        local ok, err = pcall(ctx.SelfUpdate.manual_check, true)
        if not ok then set_msg(ctx, a, "检查失败：" .. tostring(err)) end
      else set_msg(ctx, a, "更新检查不可用") end
      return done()
    end
    return done()
  end
  if k == "p" then
    if tab == "overview" then replay(ctx, a)
    elseif tab == "license" then
      local v, err = M.build_viewer(ctx, "LICENSE")
      if v then a.viewer = v; a.msg = nil else a.msg = err end
    end
    return done()
  end
  if k == "f" or k == "y" then
    if tab == "overview" then
      if ctx.SelfUpdate and type(ctx.SelfUpdate.show_whats_new) == "function" then
        pcall(ctx.SelfUpdate.show_whats_new)
      end
    elseif tab == "system" then
      local path, err = M.export_diagnostics(ctx, { info = M.info(ctx) })
      if path then
        -- One-line screen space is narrow: show the filename in the message and
        -- toast (the full /storage/roms/TV/ folder is the known diagnostics dir;
        -- the path was also logged); the old full path was fitted with an ellipsis.
        local base = tostring(path):match("([^/]+)$") or tostring(path)
        a.msg = "已导出诊断信息：" .. base
        toast(ctx, "诊断已导出：" .. base)
        if ctx.log then pcall(ctx.log, "diagnostics exported: " .. tostring(path)) end
      else a.msg = "诊断导出失败：" .. tostring(err) end
    elseif tab == "license" then
      if is_full(ctx) then
        local v, err = M.build_viewer(ctx, "SOURCE.txt")
        if v then a.viewer = v; a.msg = nil else a.msg = err end
      else a.msg = "精简版不含 SOURCE.txt" end
    end
    return done()
  end
  return true
end

return M
