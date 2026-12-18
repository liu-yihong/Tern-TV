-- Tern TV source updates: the manual 全部更新 flow (progress/cancel files,
-- summary parsing, first-run recommended download) and the headless opt-in
-- background auto-update (max once per 6 h, deferred reload while playing).
-- Extracted from tv.lua (AUDIT-4 R2).  Loadable on its own: require("autoupdate");
-- the caller hands in the shared context via .new(env).
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}

  local function basename(path) return Util.basename(path) end
  local function source_file_exists(p) return Util.file_exists(p) end

  function api.cancel_source_update()
    local sp = state.sourcePicker
    if not sp or not sp.busy or sp.cancelRequested then return end
    sp.cancelRequested = true
    local f = io.open(Config.UPDATE_CANCEL, "w"); if f then f:write("cancel\n"); f:close() end
    sp.msg = "正在取消更新…"; env.render()
  end

  function api.update_all_sources()
    local sp = state.sourcePicker
    if not sp then return end
    if sp.busy then return end
    if state.updateBusy then
      -- P9: the automatic update owns the shared busy state; do not start a
      -- second updater.  Tell the user why Y did nothing.
      sp.msg = "正在自动更新…"
      log("source update: skipped (auto update in progress)")
      env.render()
      return
    end
    sp.busy = true; state.updateBusy = true; sp.cancelRequested = false
    sp.msg = "正在准备更新…"
    state.updateSeq = (state.updateSeq or 0) + 1
    local seq = state.updateSeq
    env.render()
    log("source update: start")
    os.remove(Config.UPDATE_PROGRESS); os.remove(Config.UPDATE_CANCEL)
    local function poll_progress()
      if state.updateSeq ~= seq or not sp.busy then return end
      local f = io.open(Config.UPDATE_PROGRESS, "r")
      if f then
        local raw = f:read("*a") or ""; f:close()
        -- The updater appends one line per event; the newest line is current.
        local line = ""
        for l in raw:gmatch("[^\r\n]+") do line = l end
        local i, total, rest = line:match("PROGRESS%s+(%d+)%s+(%d+)%s*(.-)%s*$")
        if i then
          if rest == "starting" then
            sp.msg = "正在准备更新…"
          else
            local name, status = (rest or ""):match("^(.-)%s+(%a+)%s*$")
            if name and (status == "ok" or status == "fail") then
              sp.msg = string.format("正在更新 %s/%s：%s", i, total, name)
            else
              name = rest or ""
              sp.msg = string.format("正在更新 %s/%s：%s", i, total, name)
            end
          end
          env.render()
        end
      end
      mp.add_timeout(0.25, poll_progress)
    end
    mp.add_timeout(0.25, poll_progress)
    Util.run_subprocess_async({ "sh", Config.HOME .. "/update_sources.sh", Config.UPDATE_PROGRESS, Config.UPDATE_CANCEL }, function(ok, result, err)
      if state.updateSeq ~= seq then return end
      sp.busy = false; state.updateBusy = false
      local out = tostring(result.stdout or "") .. "\n" .. tostring(result.stderr or "")
      for line in out:gmatch("[^\n]+") do
        if line:match("^OK ") or line:match("^FAIL ") then log("source update: " .. line) end
      end
      local okn, failn = out:match("SUMMARY ok=(%d+) fail=(%d+)")
      local cancelled = sp.cancelRequested or out:find("CANCELLED", 1, true) ~= nil
      if not failn then
        local cok, cfail = out:match("CANCELLED ok=(%d+) fail=(%d+)")
        if cok then okn, failn = cok, cfail; cancelled = true end
      end
      okn = tonumber(okn) or 0; failn = tonumber(failn)
      os.remove(Config.UPDATE_PROGRESS); os.remove(Config.UPDATE_CANCEL)
      if not failn then
        log("source update: failed (no summary from updater)" .. (err and (" error=" .. tostring(err)) or ""))
        sp.cancelRequested = false
        sp.msg = "更新失败：无法获取新列表。原节目源仍可使用"
        env.render(); return
      end
      log(string.format("source update: ok=%d fail=%d cancelled=%s", okn, failn, tostring(cancelled)))
      local current = basename(Config.PLAYLIST)
      local refreshed = false
      for line in out:gmatch("[^\n]+") do
        local okname = line:match("^OK ([^%s]+)")
        if okname and (okname:gsub("%.[%w]+$", "") == current) then refreshed = true end
      end
      sp.list = env.list_sources()
      if sp.index > #sp.list then sp.index = math.max(1, #sp.list) end
      if sp.index < 1 then sp.index = 1 end
      local stp = sp.top or 1
      if sp.index < stp then stp = sp.index end
      if sp.index > stp + 12 then stp = sp.index - 12 end
      sp.top = math.max(1, math.min(stp, math.max(1, #sp.list - 12)))
      local keepi = sp.index
      local first_run = sp.firstRun and #env.get_channels() == 0
      if refreshed then
        env.load_source(Config.PLAYLIST, true)
        state.sourcePicker = sp
        sp.index = math.min(keepi, math.max(1, #sp.list))
      elseif first_run and okn > 0 then
        -- First run: after the recommended download, open guovin_api specifically.
        local pick, pick_i = nil, nil
        for i, path in ipairs(sp.list) do
          if basename(path) == "guovin_api" and source_file_exists(path) then pick, pick_i = path, i; break end
        end
        if not pick then
          for i, path in ipairs(sp.list) do
            if path ~= Config.PLAYLIST and source_file_exists(path) then pick, pick_i = path, i; break end
          end
        end
        if pick and env.load_source(pick) then
          sp.index = pick_i; state.sourcePicker = nil; state.firstRun = nil
          if state.toast == nil then state.toast = nil end
        else state.sourcePicker = sp end
      end
      sp.cancelRequested = false
      if cancelled then
        if first_run then state.sourcePicker = nil; state.toast = "已取消更新"
        elseif okn > 0 then sp.msg = string.format("已取消更新（已更新 %d 个，%d 个失败）", okn, failn)
        else sp.msg = "已取消更新（原节目源已保留）" end
      elseif failn == 0 then
        if not first_run then sp.msg = string.format("已更新 %d 个节目源", okn) end
      elseif okn > 0 then
        sp.msg = string.format("已更新 %d 个节目源，%d 个未更新（保留原内容）", okn, failn)
      else
        sp.msg = "更新失败：无法获取新列表。原节目源仍可使用"
      end
      if state.sourcePicker ~= sp and state.settings == nil and state.sourceAdd == nil then state.sourcePicker = nil end
      env.render()
    end, log)
  end

  -- Quick win: opt-in background source refresh once per launch (max every 6 h).
  -- It is headless (no source picker), uses its own progress/cancel files so it
  -- never collides with the manual Y 全部更新 flow, and only reloads the current
  -- source when that same source was one of the OK files.  During playback the
  -- reload is deferred until the player stops.
  local stamp = Config.HOME .. "/.auto_update_last"
  local progress = Config.HOME .. "/.auto_update_progress"
  local cancel = Config.HOME .. "/.auto_update_cancel"
  local interval = 6 * 60 * 60
  function api.due()
    local f = io.open(stamp, "r")
    if not f then return true end
    local s = f:read("*a") or ""; f:close()
    local t = tonumber(s:match("%d+"))
    if t then local age = os.time() - t; if age >= 0 and age < interval then return false end end
    return true
  end
  function api.run()
    if state.updateBusy then
      -- P9: manual Y 全部更新 and automatic updates share one busy state.
      if state.sourcePicker and state.sourcePicker.busy then log("auto update: skipped (manual source update in progress)") end
      return
    end
    if not settings.auto_update then return end
    if #env.get_channels() == 0 then return end
    if not api.due() then log("auto update: skipped (last run within 6h)"); return end
    state.updateBusy = true
    state.autoUpdateSeq = state.autoUpdateSeq + 1
    local seq = state.autoUpdateSeq
    os.remove(progress); os.remove(cancel)
    log("auto update: start")
    Util.run_subprocess_async({ "sh", Config.HOME .. "/update_sources.sh", progress, cancel }, function(ok, result, err)
      if state.autoUpdateSeq ~= seq then return end
      state.updateBusy = false
      if state.sourcePicker and state.sourcePicker.msg == "正在自动更新…" then
        state.sourcePicker.msg = nil
        env.render()  -- do not leave the waiting message on screen after the auto update ends
      end
      local out = tostring(result.stdout or "") .. "\n" .. tostring(result.stderr or "")
      local okn, failn = out:match("SUMMARY ok=(%d+) fail=(%d+)")
      if not failn then
        local cok, cfail = out:match("CANCELLED ok=(%d+) fail=(%d+)")
        if cok then okn, failn = cok, cfail end
      end
      os.remove(progress); os.remove(cancel)
      if not failn then log("auto update: failed (no summary)" .. (err and (" error=" .. tostring(err)) or "")); return end
      okn = tonumber(okn) or 0; failn = tonumber(failn) or 0
      log(string.format("auto update: ok=%d fail=%d", okn, failn))
      if okn > 0 then Util.write_atomic(stamp, tostring(os.time()) .. "\n") end
      local current = basename(Config.PLAYLIST)
      local refreshed = false
      for line in out:gmatch("[^\n]+") do
        local okname = line:match("^OK ([^%s]+)")
        if okname and (okname:gsub("%.[%w]+$", "") == current) then refreshed = true end
      end
      if not refreshed then return end
      if state.playing or state.stopping then
        state.autoReloadPending = true
        log("auto update: current source updated; reload deferred until playback stops")
        return
      end
      local focus = state.capture_list_focus()
      if env.load_source(Config.PLAYLIST, true) then
        local preserved = state.restore_list_focus(focus)
        state.autoReloadPending = false
        log("auto update: current source reloaded (" .. tostring(#env.get_channels()) .. " channels)")
        log("auto update: focus " .. (preserved and "preserved" or "row not found; clamped") .. " tab=" .. tostring(state.tab) .. " row=" .. tostring(state.row))
        local quiet = not (state.settings or state.menu or state.sourcePicker or state.about or state.logView or state.groups or state.sourceAdd or state.search or state.tabPicker or state.confirm or state.fail)
        if quiet then env.overlays.set_toast("节目源已自动更新") end
        env.render()
      else
        log("auto update: current source reload failed"); env.render()
      end
    end, log)
  end

  function api.start_recommended_download()
    local sp = { index = 1, top = 1, list = env.list_sources(), firstRun = true }
    state.sourcePicker = sp
    state.firstRun = state.firstRun or { index = 1 }
    state.menu = nil
    env.render()
    api.update_all_sources()
  end

  return api
end

return M
