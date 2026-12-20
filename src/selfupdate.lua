-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV in-app app updates (check, download, stage, restart, trial, rollback).
-- Not to be confused with autoupdate.lua, which updates channel sources.
-- Loadable on its own: require("selfupdate"); the caller hands in the shared
-- context via .new(env).  Code lives in a slot (Config.APP_DIR); state, logs,
-- settings and the staged update files stay in Config.HOME.
local M = {}

function M.new(env)
  local state, settings, Config, Util, log = env.state, env.settings, env.Config, env.Util, env.log
  local utils = {}
  do
    local ok, mod = pcall(require, "mp.utils")
    if ok and type(mod) == "table" then utils = mod
    elseif type(mp) == "table" and type(mp.utils) == "table" then utils = mp.utils end
  end
  local SU = Config.HOME .. "/.selfupdate"
  local APPS = Config.HOME .. "/app"
  local api = {}
  local su = { phase = "idle", msg = "", dialog = false, index = 1, buttons = {}, lines = {} }
  state.selfUpdate = su
  local check_seq, dl_seq = 0, 0

  local function read_file(path)
    local f = io.open(path, "r")
    if not f then return nil end
    local raw = f:read("*a") or ""
    f:close()
    return raw
  end
  -- VERSION carries the release build id (flight: tern-tv-26.12.20; legacy:
  -- tern-tv-beta-...-uiux18).  For flight versions the canonical id is
  -- tern-tv-<APP_VERSION> (dev copies report the same id; seq stays the cut
  -- seq).  Old versions fall back to the running copy's VERSION build id.
  local function current_build_id()
    -- VERSIONING.md: flight build ids are canonical tern-tv-<version>.  Dev
    -- builds also report that id (seq stays the cut seq), so trial/bad/resume
    -- and What's New matching stay stable for a working-tree copy.
    if Util.flight_info and Util.flight_info(Config.APP_VERSION) then
      return "tern-tv-" .. tostring(Config.APP_VERSION)
    end
    local raw = read_file(tostring(Config.APP_DIR or Config.HOME) .. "/VERSION")
    return raw and raw:match("build=([^\r\n]+)") or Config.APP_BUILD
  end
  -- Current version shown to the user: flight -> 26.12.20 (+dev when the
  -- running copy is not a matching release), old -> 2027.01.07 (uiux36).
  local function display_version()
    if Util and Util.display_version then return Util.display_version(Config) end
    return Config.APP_VERSION or Config.APP_BUILD or ""
  end
  -- Target version from the manifest: the new update.json has label=version
  -- (26.12.20b); old manifests keep their old label (uiux19) and old style.
  local function target_label(info)
    if type(info) ~= "table" then return "" end
    local l = info.label
    if l ~= nil and l ~= "" then return tostring(l) end
    if info.version ~= nil and info.version ~= "" then
      if Util.flight_info and Util.flight_info(info.version) then return tostring(info.version) end
    end
    return tostring(info.build or info.version or "")
  end
  local function render() if env.render then env.render() end end
  local function su_log(msg) log("selfupdate: " .. tostring(msg)) end
  local function toast(msg) if env.toast then env.toast(msg) else render() end end
  local function ensure_dir(path)
    os.execute("mkdir -p '" .. tostring(path):gsub("'", "'\\''") .. "' 2>/dev/null")
  end
  local function write_su(name, content)
    local path = SU .. "/" .. name
    if Util.write_atomic(path, content) then return true end
    ensure_dir(SU)
    return Util.write_atomic(path, content)
  end
  local function write_app(name, content)
    local path = APPS .. "/" .. name
    if Util.write_atomic(path, content) then return true end
    ensure_dir(APPS)
    return Util.write_atomic(path, content)
  end
  local function remove_tree(path)
    os.execute("rm -rf '" .. tostring(path):gsub("'", "'\\''") .. "' 2>/dev/null")
  end

  -- T2: if stage-app fails after stage-bundle already staged gate3a-mpv.new,
  -- remove both the staged bundle and its stashed full SOURCE so nothing can
  -- be swapped in on the next launch and the failure message stays true.
  local function cleanup_staged_bundle()
    remove_tree(Config.HOME .. "/gate3a-mpv.new")
    os.remove(SU .. "/SOURCE-full.staged")
  end

  -- AUDIT-6 T4/T5 follow-up (uiux25 -> new): an old updater could leave its
  -- downloaded archives/parts behind and copy the base build's SOURCE.txt into
  -- the new slot.  Fix both on the first successful start of the new build.
  local function legacy_update_leftover(name)
    if name == "app.zip" or name == "full.zip" or name == "update.json.part"
      or name == "app.zip.part" or name == "full.zip.part" then return true end
    return name:match("^app%-[%w]+%.zip%.part$") ~= nil
      or name:match("^full%-[%w]+%.zip%.part$") ~= nil
  end
  -- AUDIT-7 U5: boot-time cleanup must not block the first frame.  The old
  -- bundle can be tens of MB on exFAT and the legacy list is a subprocess too;
  -- both run asynchronously and log their result.  Failure-path cleanup in
  -- cleanup_staged_bundle() stays synchronous (it must finish before the error).
  local function async_error_text(res, err, status)
    if err ~= nil and tostring(err) ~= "" then return tostring(err) end
    if res and res.stderr and tostring(res.stderr) ~= "" then return tostring(res.stderr) end
    return "status=" .. tostring(status)
  end
  local function cleanup_old_bundle_async(path)
    Util.run_subprocess_async({ "rm", "-rf", "--", tostring(path) }, function(ok, res, err, success, status)
      if ok then
        su_log("old bundle cleanup OK: removed old bundle " .. tostring(path))
      else
        su_log("old bundle cleanup failed: " .. async_error_text(res, err, status))
      end
    end, log)
  end
  local function cleanup_legacy_update_files_async()
    Util.run_subprocess_async({ "ls", "-1", SU }, function(ok, res, err, success, status)
      if not ok then
        su_log("legacy update cleanup list failed: " .. async_error_text(res, err, status))
        return
      end
      local raw = tostring(res and res.stdout or "")
      local removed = 0
      for name in raw:gmatch("[^\r\n]+") do
        name = name:gsub("\r$", "")
        if name ~= "" and legacy_update_leftover(name) then
          os.remove(SU .. "/" .. name)
          removed = removed + 1
        end
      end
      su_log("cleaned legacy update leftovers: " .. tostring(removed))
    end, log)
  end
  -- AUDIT-8 V3: an interrupted stage-bundle can leave gate3a-mpv.new/.staged
  -- (and its stashed SOURCE) behind.  At start no update is in flight, so drop
  -- only that leftover tree asynchronously.  A .ready tree belongs to the stub,
  -- and gate3a-mpv.old is handled by the trial-success cleanup above.
  local function cleanup_leftover_staged_async()
    local newdir = Config.HOME .. "/gate3a-mpv.new"
    local src = SU .. "/SOURCE-full.staged"
    if not Util.file_exists(newdir .. "/.staged") and not Util.file_exists(src) then return end
    if Util.file_exists(newdir .. "/.ready") then return end
    Util.run_subprocess_async({ "rm", "-rf", "--", newdir, src }, function(ok, res, err, success, status)
      if ok then
        os.remove(src)
        -- On device the async rm has already removed the tree, so this guard is
        -- false.  In the off-device harness the fake subprocess does not delete;
        -- this makes the success path observable there too (and repairs any
        -- filesystem where rm reported success but left .staged).
        if Util.file_exists(newdir .. "/.staged") then remove_tree(newdir) end
        su_log("leftover staged bundle cleanup OK: removed gate3a-mpv.new and SOURCE-full.staged")
      else
        su_log("leftover staged bundle cleanup failed: " .. async_error_text(res, err, status))
      end
    end, log)
  end
  local function source_is_current_full(text, cb)
    if type(text) ~= "string" or text == "" or cb == "" then return false end
    if not text:find("Variant: full", 1, true) then return false end
    for line in text:gmatch("[^\r\n]+") do
      local rest = line:match("^%s*Build:%s*(.+)$")
      if rest then
        if rest == cb then return true end
        if rest:sub(1, #cb) == cb then
          local nxt = rest:sub(#cb + 1, #cb + 1)
          if nxt == "" or nxt:match("%s") then return true end
        end
      end
    end
    return false
  end
  local function migrate_full_source(cb)
    -- The UI calls a build 完整版 whenever TERN_HWDEC_BUNDLE is not exactly 0;
    -- a lean install (0) must never get a full SOURCE.txt.
    if os.getenv("TERN_HWDEC_BUNDLE") == "0" then return end
    if env.EDITION_LABEL ~= nil and tostring(env.EDITION_LABEL) ~= "完整版" then return end
    local app = tostring(Config.APP_DIR or Config.HOME):gsub("/+$", "")
    local full = read_file(app .. "/SOURCE-full.txt")
    if not full or not source_is_current_full(full, cb) then return end
    local cur = read_file(app .. "/SOURCE.txt") or ""
    if source_is_current_full(cur, cb) then return end
    if Util.write_atomic(app .. "/SOURCE.txt", full) then
      su_log("promoted SOURCE-full.txt for " .. tostring(cb))
    end
  end

  local function script(args, cb)
    local cmd = { "sh", Config.APP_DIR .. "/selfupdate.sh" }
    for _, a in ipairs(args) do cmd[#cmd + 1] = tostring(a) end
    Util.run_subprocess_async(cmd, function(ok, res, err)
      local so = tostring(res and res.stdout or "")
      local se = tostring(res and res.stderr or "")
      local out = so .. "\n" .. se
      local last, last_out, last_err = "", "", ""
      for l in out:gmatch("[^\r\n]+") do last = l end
      for l in so:gmatch("[^\r\n]+") do last_out = l end
      for l in se:gmatch("[^\r\n]+") do last_err = l end
      -- AUDIT-6 update fix: success is the script's stdout OK line, not the very
      -- last line of combined stdout+stderr.  A benign stderr warning from the
      -- shell (e.g. cmp) used to turn a committed stage-app into a false error.
      local success = last_out:match("^OK") ~= nil
      local detail = success and last_out or ((last_err ~= "" and last_err) or last or last_out)
      cb(success, detail)
    end, log)
  end

  local function edition() return os.getenv("TERN_HWDEC_BUNDLE") == "1" and "full" or "lean" end

  local function valid_asset(a)
    return type(a) == "table" and type(a.url) == "string" and a.url ~= ""
      and type(a.size) == "number" and a.size > 0
      and type(a.sha256) == "string" and a.sha256 ~= ""
  end
  local function make_plan(info)
    local assets = type(info.assets) == "table" and info.assets or {}
    local app_asset = assets.lean
    if not valid_asset(app_asset) then return nil end
    local p = { app = app_asset }
    if edition() == "full" and info.bundle_id and tostring(info.bundle_id) ~= tostring(os.getenv("TERN_BUNDLE_ID") or "") then
      local bundle = assets.full
      if not valid_asset(bundle) then return nil end
      p.bundle = bundle
    end
    return p
  end
  local function plan_bytes(p)
    return (p and p.app and p.app.size or 0) + (p and p.bundle and p.bundle.size or 0)
  end
  local function dialog_fields(title, lines, buttons, index)
    su.title = title
    su.lines = lines or {}
    su.buttons = buttons or {}
    su.index = index or 1
    su.dialog = true
  end
  local function show_available_dialog()
    local info, p = su.info, su.plan
    local lines = {}
    if type(info.notes_zh) == "table" then
      for i = 1, math.min(3, #info.notes_zh) do lines[#lines + 1] = tostring(info.notes_zh[i]) end
    end
    lines[#lines + 1] = string.format("下载 %.1f MB", plan_bytes(p) / 1048576)
    if p and p.bundle then lines[#lines + 1] = "包含硬件解码组件更新" end
    dialog_fields("新版本 " .. target_label(info), lines, { "稍后", "下载并安装" }, 1)
  end
  local function show_error_dialog(msg)
    dialog_fields("更新未完成", { tostring(msg) }, { "关闭" }, 1)
  end

  function api.slot_label()
    local d = tostring(Config.APP_DIR or Config.HOME):gsub("/+$", "")
    local slot = d:match("/app/([ab])$")
    if slot then return "app/" .. slot end
    return "base"
  end
  su.slot = api.slot_label()
  function api.has_update_badge()
    return su.phase == "available" or su.phase == "ready"
  end
  -- About has the same check action as Settings -> 维护.  It stays on About while
  -- checking and shows the outcome there; an available/ready update opens the
  -- same dialog as the maintenance row (so closing it returns to About).
  function api.about_hint()
    local phase = su.phase or "idle"
    if phase == "checking" then return "正在检查新版本…" end
    if phase == "available" then
      local label = su.info and target_label(su.info) or ""
      return "有新版本 " .. tostring(label) .. " · 按 A 查看"
    end
    if phase == "ready" then return "新版本已就绪 · 按 A 查看" end
    if phase == "downloading" then return "正在下载新版本…" end
    if (phase == "latest" or phase == "error") and su.msg and su.msg ~= "" then return su.msg end
    return "检查新版本：A"
  end
  function api.check_value()
    local phase = su.phase or "idle"
    if phase == "checking" then return "检查中…" end
    if phase == "downloading" then return "下载中…" end
    if phase == "available" then return "有新版本 " .. tostring(su.info and target_label(su.info) or "") end
    if phase == "ready" then return "已就绪 · 重启" end
    if phase == "latest" then return "已是最新 · " .. display_version() end
    return "检查"
  end

  -- AUDIT-6 §5.1: the notes_zh from the release's tern-update.json are what
  -- the user just updated to.  Only the current build's own notes qualify;
  -- the dedicated dialog shows the same first three lines as the available
  -- dialog (the rest remain in the release notes / GitHub).
  local function whats_new_from(raw)
    if not raw or raw == "" then return nil end
    local ok, info = pcall(function() return utils.parse_json(raw) end)
    if not ok or type(info) ~= "table" then return nil end
    if tostring(info.build or "") ~= tostring(current_build_id()) then return nil end
    local src = info.notes_zh
    if type(src) ~= "table" then return nil end
    local notes = {}
    for i = 1, math.min(3, #src) do
      local s = tostring(src[i] or "")
      if s ~= "" then notes[#notes + 1] = s end
    end
    if #notes == 0 then return nil end
    local label = target_label(info)
    if label == "" then label = display_version() end
    return { build = tostring(info.build), label = label, notes = notes }
  end
  -- AUDIT-7 U7: stage-app copies the notes into the new slot as WHATS_NEW.json.
  -- Prefer that per-build copy so a later check (which overwrites update.json)
  -- cannot erase the running build's notes.  Older-updater transitions have no
  -- slot copy yet, so keep the .selfupdate/update.json fallback.
  function api.whats_new()
    local app = tostring(Config.APP_DIR or Config.HOME):gsub("/+$", "")
    local own = whats_new_from(read_file(app .. "/WHATS_NEW.json"))
    if own then return own end
    return whats_new_from(read_file(SU .. "/update.json"))
  end

  -- AUDIT-7 U7 bootstrap: updaters up to uiux30 do not copy WHATS_NEW.json into
  -- the new slot.  Snapshot the matching update.json into the running copy on
  -- first start, before a newer check can overwrite it.  (uiux31+ stage-app
  -- already writes the slot copy; this closes the one-transition gap.)
  local function migrate_slot_whats_new()
    local app = tostring(Config.APP_DIR or Config.HOME):gsub("/+$", "")
    if Util.file_exists(app .. "/WHATS_NEW.json") then return end
    local raw = read_file(SU .. "/update.json")
    if not whats_new_from(raw) then return end
    if Util.write_atomic(app .. "/WHATS_NEW.json", raw) then
      su_log("saved slot whats new for " .. display_version())
    end
  end

  local function whats_new_already_seen(cb)
    for l in (read_file(SU .. "/whats_new_seen") or ""):gmatch("[^\r\n]+") do
      if l:match("^%s*(.-)%s*$") == cb then return true end
    end
    return false
  end

  -- About -> overview / the Y shortcut calls this to re-open the notes at any
  -- time.  It deliberately ignores whats_new_seen; that marker only stops the
  -- automatic one-time dialog after an update restart.
  function api.show_whats_new()
    local wn = api.whats_new()
    if not wn then return false end
    local label = wn.label ~= "" and wn.label or display_version()
    local title = "更新内容 · " .. label
    dialog_fields(title, wn.notes, { "关闭" }, 1)
    su.phase = "whats_new"
    su.msg = title
    render()
    return true
  end

  function api.pending_restart()
    return Util.file_exists(SU .. "/resume_once")
  end

  function api.older_copy()
    local curdir = tostring(Config.APP_DIR or Config.HOME):gsub("/+$", "")
    local cur_seq = tonumber(Config.APP_SEQ) or 0
    local bad = {}
    for l in (read_file(APPS .. "/bad") or ""):gmatch("[^\r\n]+") do bad[l] = true end
    local best = nil
    for _, d in ipairs({ APPS .. "/a", APPS .. "/b", Config.HOME }) do
      local norm = tostring(d):gsub("/+$", "")
      if norm ~= curdir then
        local raw = read_file(d .. "/VERSION")
        local build = raw and raw:match("build=([^\r\n]+)")
        local seq = raw and tonumber(raw:match("seq=(%d+)")) or nil
        if build and seq and seq < cur_seq and build ~= current_build_id() and not bad[build]
          and Util.file_exists(d .. "/run.sh") and Util.file_exists(d .. "/src/tv.lua") then
          if not best or seq > best.seq then
            -- VERSIONING.md: flight rollback targets display their version;
            -- old copies keep label=uiuxNN (old style) as before.
            local rlabel = raw:match("label=([^\r\n]+)") or build
            local rver = raw:match("version=([^\r\n]+)")
            if rver and Util.flight_info and Util.flight_info(rver) then rlabel = rver end
            best = { seq = seq, build = build, label = rlabel }
          end
        end
      end
    end
    return best and best.label or nil
  end

  function api.check(manual, from_about)
    if su.phase == "checking" or su.phase == "downloading" then return end
    check_seq = check_seq + 1
    local seq = check_seq
    su.phase, su.msg, su.dialog = "checking", "正在检查新版本…", false
    su.info, su.plan = nil, nil
    render()
    script({ "check", SU .. "/update.json" }, function(ok, last)
      if seq ~= check_seq then return end
      Util.write_atomic(SU .. "/last_check", tostring(os.time()))
      if not ok then
        su.phase = "error"
        su.msg = "无法连接更新服务器。请检查网络后重试；当前版本不受影响。"
        su_log("check failed: " .. tostring(last))
        if manual then
          show_error_dialog(su.msg)
          if not (from_about and state.about) and state.settings then state.settingsMsg = su.msg end
        end
        render(); return
      end
      local raw = read_file(SU .. "/update.json") or ""
      local parse_ok, info = pcall(function() return utils.parse_json(raw) end)
      if not parse_ok or type(info) ~= "table" or info.schema ~= 1 or type(info.seq) ~= "number"
        or info.seq ~= math.floor(info.seq) then
        su.phase = "error"
        su.msg = "更新信息无法读取。请稍后再试。"
        su_log("bad update json")
        if manual then
          show_error_dialog(su.msg)
          if not (from_about and state.about) and state.settings then state.settingsMsg = su.msg end
        end
        render(); return
      end
      local cur = tonumber(Config.APP_SEQ) or 0
      if info.seq <= cur then
        su.phase = "latest"
        su.msg = "已是最新版本 · " .. display_version()
        su_log("latest build=" .. tostring(info.build))
        if manual then
          if from_about and state.about then render()
          else
            if state.settings then state.settingsMsg = su.msg end
            toast(su.msg)
          end
        else render() end
        return
      end
      if type(info.min_seq) == "number" and cur < info.min_seq then
        su.phase = "latest"
        su.msg = "新版本需要先手动安装一次（见 GitHub 发布页）。"
        su_log("min_seq " .. tostring(info.min_seq) .. " > " .. tostring(cur))
        if manual then
          if from_about and state.about then render()
          else
            if state.settings then state.settingsMsg = su.msg end
            toast(su.msg)
          end
        else render() end
        return
      end
      local p = make_plan(info)
      if not p then
        su.phase = "error"
        su.msg = "更新信息无法读取。请稍后再试。"
        su_log("invalid assets in update json")
        if manual then
          show_error_dialog(su.msg)
          if not (from_about and state.about) and state.settings then state.settingsMsg = su.msg end
        end
        render(); return
      end
      su.info, su.plan = info, p
      su.phase = "available"
      su.msg = string.format("新版本 %s · 下载 %.1f MB", target_label(info), plan_bytes(p) / 1048576)
      if manual then show_available_dialog() else su.dialog = false end
      su_log("available build=" .. tostring(info.build) .. " bytes=" .. tostring(plan_bytes(p)))
      render()
    end)
  end

  function api.manual_check(from_about)
    if su.phase == "checking" then return end
    if su.phase == "available" then show_available_dialog(); su.index = 1; render(); return end
    if su.phase == "ready" then
      dialog_fields("新版本 " .. target_label(su.info) .. " 已就绪", { su.msg }, { "下次启动时", "立即重启" }, 1)
      render(); return
    end
    if su.phase == "downloading" then su.dialog = true; render(); return end
    api.check(true, from_about == true)
  end

  function api.cancel()
    if su.phase ~= "downloading" then return end
    local f = io.open(SU .. "/cancel", "w")
    if f then f:write("cancel\n"); f:close() end
    su_log("cancel requested")
  end

  function api.download()
    if su.phase ~= "available" or not su.info or not su.plan then return end
    local info, p = su.info, su.plan
    dl_seq = dl_seq + 1
    local seq = dl_seq
    su.phase = "downloading"
    dialog_fields("新版本 " .. target_label(info), { "正在准备下载…" }, {}, 1)
    su.msg = "正在准备下载…"
    os.remove(SU .. "/cancel")
    render()
    local function finish_ok()
      if seq ~= dl_seq or su.phase ~= "downloading" then return end
      su.phase = "ready"
      su.msg = "新版本已准备好。重启 Tern TV 即可使用（约 1 秒，会回到当前频道）。"
      dialog_fields("新版本 " .. target_label(info) .. " 已就绪", { su.msg }, { "下次启动时", "立即重启" }, 1)
      su_log("ready build=" .. tostring(info.build))
      render()
    end
    local function finish_err(last)
      if seq ~= dl_seq or su.phase ~= "downloading" then return end
      local msg
      last = tostring(last or "")
      if last:find("cancelled", 1, true) then msg = "已取消下载。"
      elseif last:find("space", 1, true) then
        local need, have = last:match("need=(%d+)KB have=(%d+)KB")
        if need and have then
          msg = string.format("存储空间不足：需要 %d MB，可用 %d MB。",
            math.ceil(tonumber(need) / 1024), math.floor(tonumber(have) / 1024))
        else msg = "存储空间不足，无法安装新版本。" end
      else msg = "下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。" end
      su.phase = "error"
      su.msg = msg
      show_error_dialog(msg)
      su_log(last ~= "" and last or "download failed")
      render()
    end
    local function poll()
      if seq ~= dl_seq or su.phase ~= "downloading" then return end
      local raw = read_file(SU .. "/progress") or ""
      local line = ""
      for l in raw:gmatch("[^\r\n]+") do line = l end
      local done, total = line:match("^BYTES (%d+) (%d+)")
      if done and tonumber(total) > 0 then
        su.msg = string.format("正在下载 %d%% · B 取消", math.floor(tonumber(done) * 100 / tonumber(total)))
        su.lines = { su.msg }
      elseif line:match("^STEP") then
        su.msg = "正在校验和安装…"
        su.lines = { su.msg }
      end
      render()
      mp.add_timeout(0.5, poll)
    end
    mp.add_timeout(0.5, poll)
    local function stage_app()
      local expect_bundle = p.bundle and tostring(info.bundle_id or "") or ""
      script({ "stage-app", SU .. "/app.zip", tostring(info.build), tostring(info.seq), expect_bundle }, function(ok2, last2)
        if seq ~= dl_seq or su.phase ~= "downloading" then return end
        if not ok2 then
          if p.bundle then cleanup_staged_bundle() end
          finish_err(last2); return
        end
        finish_ok()
      end)
    end
    script({ "fetch", p.app.url, tostring(p.app.size), p.app.sha256, SU .. "/app.zip" }, function(ok, last)
      if seq ~= dl_seq or su.phase ~= "downloading" then return end
      if not ok then finish_err(last); return end
      if not p.bundle then stage_app(); return end
      -- T2 commit-last: fetch both archives and stage the bundle BEFORE the
      -- slot is committed/trial written. A bundle or stage failure then leaves
      -- the old build in charge (and cleanup_staged_bundle removes .new).
      script({ "fetch", p.bundle.url, tostring(p.bundle.size), p.bundle.sha256, SU .. "/full.zip" }, function(ok3, last3)
        if seq ~= dl_seq or su.phase ~= "downloading" then return end
        if not ok3 then finish_err(last3); return end
        script({ "stage-bundle", SU .. "/full.zip", tostring(info.bundle_id) }, function(ok4, last4)
          if seq ~= dl_seq or su.phase ~= "downloading" then return end
          if not ok4 then cleanup_staged_bundle(); finish_err(last4); return end
          stage_app()
        end)
      end)
    end)
  end

  function api.restart_now()
    local cur = state.playing and state.playRow or nil
    local cb = current_build_id()
    local out = { "build=" .. tostring(cb) }
    if cur and cur.key then
      out[#out + 1] = "key=" .. tostring(cur.key)
      if cur.group then out[#out + 1] = "group=" .. tostring(cur.group) end
      out[#out + 1] = "line=" .. tostring(state.lineIdx or 1)
    else
      out[#out + 1] = "list"
    end
    write_su("resume_once", table.concat(out, "\n") .. "\n")
    if env.save_playback_state then env.save_playback_state() end
    if env.save_settings then env.save_settings() end
    su_log("restart requested -> quit 75")
    mp.command("quit 75")
  end

  function api.rollback()
    local path = APPS .. "/bad"
    local cb = current_build_id()
    local prev = api.older_copy()
    local old = read_file(path) or ""
    local already = false
    for l in old:gmatch("[^\r\n]+") do if l == cb then already = true end end
    if not already then
      if old ~= "" and old:sub(-1) ~= "\n" then old = old .. "\n" end
      old = old .. cb .. "\n"
      write_app("bad", old)
    end
    -- UX-Z: a manual rollback restarts to an older copy. Leave a separate
    -- marker with that copy's label so its first start can show 已回退到 <label>
    -- once; the automatic rolled_back path/message is untouched.
    if prev then write_app("rolled_back_manual", tostring(prev) .. "\n") end
    if env.save_settings then env.save_settings() end
    su_log("manual rollback from " .. display_version())
    mp.command("quit 75")
  end

  function api.on_started()
    local cb = current_build_id()
    migrate_full_source(cb)
    migrate_slot_whats_new()
    cleanup_leftover_staged_async()
    local trial = read_file(APPS .. "/trial")
    local trial_match = false
    if trial then
      local first = trial:match("^([^\r\n]+)")
      if first == cb then trial_match = true; os.remove(APPS .. "/trial") end
    end
    local rb = read_file(APPS .. "/rolled_back")
    local auto_from = nil
    local rolled = false
    if rb then
      auto_from = rb:match("^([^\r\n]+)") or ""
      os.remove(APPS .. "/rolled_back")
      rolled = true
    end
    local manual = read_file(APPS .. "/rolled_back_manual")
    local manual_label = nil
    if manual then
      os.remove(APPS .. "/rolled_back_manual")
      manual_label = (manual:match("^([^\r\n]+)") or ""):match("^%s*(.-)%s*$")
      if manual_label == "" then manual_label = nil end
      if manual_label then rolled = true end
    end
    if auto_from then su_log("rolled back from " .. tostring(auto_from)) end
    if manual_label then
      su_log("rolled back to " .. tostring(manual_label) .. " (manual rollback)")
      toast("已回退到 " .. tostring(manual_label))
    elseif auto_from then
      toast("新版本启动失败，已恢复到 " .. display_version() .. "。")
    end
    -- T4: gate3a-mpv.old is only disposable after a freshly trialled build has
    -- reached its first render. A rolled-back or untrialled start keeps it.
    if trial_match and not rolled then
      cleanup_old_bundle_async(Config.HOME .. "/gate3a-mpv.old")
      cleanup_legacy_update_files_async()
    end
    local ro = read_file(SU .. "/resume_once")
    if ro then
      os.remove(SU .. "/resume_once")
      if not rolled then
        local build = ro:match("build=([^\r\n]+)")
        -- The previous build writes its own VERSION build id into resume_once
        -- (uiux18 wrote ...uiux18 here).  A freshly trialled copy must honor it:
        -- the build string is the *old* copy, not the one now running.  Without
        -- a matching trial (a stray old file) keep the build guard.
        if (not build) or build == cb or trial_match then
          local key = ro:match("key=([^\r\n]+)")
          local group = ro:match("group=([^\r\n]+)")
          local line = tonumber(ro:match("line=(%d+)")) or 1
          local update_title = "已更新到 Tern TV " .. display_version()
          local wn = api.whats_new()
          local show_notes = wn ~= nil and not whats_new_already_seen(cb)
          if show_notes then
            -- §5.1: one-time notes dialog replaces the plain update toast.  The
            -- title is the update message; the lines are the release notes.
            dialog_fields(update_title, wn.notes, { "关闭" }, 1)
            su.phase = "whats_new"
            su.msg = update_title
            write_su("whats_new_seen", cb .. "\n")
            if key and env.play_by_key then
              -- Keep the dialog visible first: play_by_key sets state.playing and
              -- the renderer would then draw only the playback overlay.  Resume
              -- the saved channel once A/B has closed the notes dialog.
              local rkey, rgroup, rline = key, group, line
              local function resume_after_notes()
                if su.dialog and su.phase == "whats_new" then mp.add_timeout(0.1, resume_after_notes); return end
                local played = env.play_by_key(rkey, rline, rgroup)
                su_log("started updated build " .. display_version() .. (played and " resumed after notes" or ""))
              end
              mp.add_timeout(0.1, resume_after_notes)
              su_log("started updated build " .. display_version() .. " (notes; resume pending)")
            else
              su_log("started updated build " .. display_version() .. " (notes)")
            end
            render()
          else
            local played = false
            if key and env.play_by_key then played = env.play_by_key(key, line, group) end
            toast(update_title)
            su_log("started updated build " .. display_version() .. (played and " resumed" or ""))
          end
        end
      end
    end
  end

  function api.maybe_auto_check()
    if not settings.app_update_check then return false end
    if state.updateBusy or state.playing then return false end
    if su.phase == "checking" or su.phase == "downloading" or su.phase == "available" or su.phase == "ready" then return false end
    local raw = read_file(SU .. "/last_check") or ""
    local t = tonumber(raw:match("^%s*(%d+)")) or 0
    local age = os.time() - t
    if age >= 0 and age < 24 * 3600 then return false end
    api.check(false)
    return true
  end

  return api
end

return M
