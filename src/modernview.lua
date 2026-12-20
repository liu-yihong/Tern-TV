-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV modern (ASS) UI renderer and its shared display helpers: the main
-- list/first-run/search/settings/source/add/log/hidden-line/confirm screens.
-- Extracted from tv.lua (post-AUDIT-5 renderer split); same public table shape.
-- Loadable on its own: require("modernview"); the caller hands in the shared
-- context via .new(env). Reassigned view data is read through env getters.
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local U, Config, Util = env.U, env.Config, env.Util
  local log, Mascot, ov, lib = env.log, env.Mascot, env.ov, env.lib
  local Power, LineCheck, Search = env.Power, env.LineCheck, env.Search
  local SettingsKit, Overlays = env.SettingsKit, env.Overlays
  local EDITION_LABEL = env.EDITION_LABEL
  local bitmap_remove = env.bitmap_remove
  local source_file, data = env.source_file, env.data
  local currentRows = env.current_rows
  local goodline_index = env.goodline_index
  local hidden_line_label = env.hidden_line_label
  local picker_line_title = env.picker_line_title
  local list_sources = env.list_sources
  local ModernUI
  ModernUI = (function()
local MODERN_LIST_SHOW = 13
local function m_panel(out, x, y, w, h, fill, line)
  U.box(out, x, y, w, h, fill or U.T.panel, line or U.T.line)
end
local function m_title(out, title, right)
  U.text(out, 24, 38, U.fit(title or "", 36, 760), 36, U.T.text, 4, true)
  if right and right ~= "" then U.text(out, 1000, 38, right, 26, U.T.dim, 6, false) end
end
local function m_tabs(out, labels, active, x, y)
  local cx = x or 24; y = y or 86
  for i, label in ipairs(labels) do
    local on = (i == active)
    U.text(out, cx, y, label, 30, on and U.T.text or U.T.dim, 4, on)
    local tw = U.width(label, 30)
    if on then U.rect(out, cx - 2, y + 19, math.floor(tw) + 4, 4, U.T.accent) end
    cx = cx + tw + 32
  end
end
local function m_footer(out, hints)
  U.hints(out, 24, 732, 976, hints, false)
end
local function m_message_box(out, msg)
  if not msg or msg == "" then return end
  local text = U.fit(tostring(msg), 30, 900)
  local w = math.min(920, math.max(260, math.floor(U.width(text, 30) + 64)))
  local x = math.floor((1024 - w) / 2)
  U.box(out, x, 628, w, 60, U.T.panel, U.T.line)
  U.text(out, 512, 658, text, 30, U.T.text, 5, true)
end
local function display_name(name)
  local s = tostring(name or "")
  s = s:gsub("%s*%[Geo%-blocked%]", ""):gsub("%s*%[Not 24/7%]", "")
  s = s:gsub("%s*%[非全天%]", ""):gsub("%s*%[限地区%]", "")
  return s
end
-- UX9: playlist group names are raw tags.  Show a human label in tabs and
-- pickers, keep the raw string as the key for hidden-groups/resume.
local function display_group(raw)
  local s = tostring(raw or ""):gsub("^%s+", ""):gsub("%s+$", "")
  s = s:gsub("%s*%(%d+[pPiI]%)%s*$", "")
  if s == "" or s == "Undefined" or s == "undefined" then s = "未分类" end
  s = s:gsub("%s*;%s*", " · ")
  return s
end
local function group_resolution(raw)
  local r = tostring(raw or ""):match("%s*%((%d+[pPiI])%)%s*$")
  return r and r:lower() or nil
end
local function row_flags(r)
  local name = tostring(r and r.name or "")
  return name:find("[Geo-blocked]", 1, true) ~= nil or name:find("限地区", 1, true) ~= nil,
    name:find("[Not 24/7]", 1, true) ~= nil or name:find("非全天", 1, true) ~= nil
end
local function row_value(r, radio)
  local geo, not24 = row_flags(r)
  if geo and not24 then return "限地区 · 非全天" end
  if geo then return "限地区" end
  if not24 then return "非全天" end
  if (tonumber(r.count) or 1) > 1 then return tostring(r.count) .. (radio and " 个地址" or " 线路") end
  return ""
end
local SOURCE_COUNT_CACHE = {}
-- N6: never parse a playlist on the UI thread just to show its count.  The
-- parse cache stores the validated count on line 5; read only that header and
-- show — until the source has been opened once.  The full cache format checks
-- (version/path/mtime/size/count) still happen when the source is actually loaded.
local function source_channel_count(path)
  local sf = source_file(path)
  local key = path .. ":" .. tostring(sf.mtime) .. ":" .. tostring(sf.size)
  -- Do not cache a negative result: opening the source creates its cache in
  -- this same session, and the next picker open must show the real count.
  if SOURCE_COUNT_CACHE[key] ~= nil then return SOURCE_COUNT_CACHE[key] or nil end
  local count = nil
  if data.cacheCount then count = data.cacheCount(sf) end
  if count then SOURCE_COUNT_CACHE[key] = count end
  return count
end
local function content_group_tabs()
  local tabs = env.get_tabs()
  local out = {}
  for _, t in ipairs(tabs) do if not t.virtual then out[#out + 1] = t end end
  return out
end
local function group_counts()
  local allRows = env.get_rows()
  -- N9: channel counts, not source-line counts (体育频道 17 channels, not 51 lines).
  if lib.groupCounts then return lib.groupCounts(allRows) end
  local counts = {}
  for _, r in ipairs(allRows) do
    local g = r.group or "未分组"
    counts[g] = (counts[g] or 0) + 1
  end
  return counts
end
local function active_tab_index()
  local tabs = env.get_tabs()
  for i, t in ipairs(tabs) do if t.id == state.tab then return i end end
  return 1
end
local function render_tab_strip(out)
  local tabs = env.get_tabs()
  local idx = active_tab_index()
  local y = 86
  local maxw = 976  -- 1024 screen minus the 24 px side margins (UI-UX §5.1)
  local function tab_label(i) return display_group(tabs[i].label or tabs[i].id) end
  local function tw(i) return U.width(tab_label(i), 30) end
  local function span_width(a, b)
    local total = 0
    for i = a, b do total = total + tw(i) + ((i < b) and 28 or 0) end
    if a > 1 then total = total + U.width("<", 30) + 20 end
    if b < #tabs then total = total + U.width(">", 30) + 20 end
    return total
  end
  -- Grow a window around the current tab only while its measured width fits.
  -- This keeps the current label visible and prevents a half-cut neighbour or
  -- an off-screen > arrow on the device's longer group names.
  local first, last = idx, idx
  local grew = true
  while grew do
    grew = false
    if first > 1 and span_width(first - 1, last) <= maxw then first = first - 1; grew = true end
    if last < #tabs and span_width(first, last + 1) <= maxw then last = last + 1; grew = true end
  end
  local cx = 24
  if first > 1 then U.text(out, cx, y, "<", 30, U.T.dim, 4, false); cx = cx + U.width("<", 30) + 20 end
  for i = first, last do
    local label = tab_label(i)
    local on = (i == idx)
    U.text(out, cx, y, label, 30, on and U.T.text or U.T.dim, 4, on)
    local w = tw(i)
    if on then U.rect(out, cx - 2, y + 19, math.floor(w) + 4, 4, U.T.accent) end
    cx = cx + w + 28
  end
  if last < #tabs then U.text(out, cx, y, ">", 30, U.T.dim, 4, false) end
end

local function render_firstrun(out)
  local T = U.T
  local fr = state.firstRun or { index = 1 }
  state.firstRun = fr
  if not fr.index or fr.index < 1 or fr.index > 3 then fr.index = 1 end
  m_title(out, state.loadError and "无法读取节目源" or "还没有节目源")
  local sp = state.sourcePicker
  local hasMsg = sp and sp.msg and sp.msg ~= ""
  -- UX8: first-run card sized to its text and buttons (no 360 px empty panel).
  local btnY = hasMsg and 263 or 207
  m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
  if Mascot then
    -- Mascot rule: cute perch for the friendliest screen (first run).
    local mw = Mascot.size(settings.theme, "perch_cute", 4)
    Mascot.ass(out, settings.theme, "perch_cute", 960 - mw, 112, 4)
  end
  U.text(out, 48, 124, U.fit(state.loadError or "下载推荐源后就可以开始看电视，需要联网。", 30, 920), 30, T.text, 4, false)
  U.text(out, 48, 170, "也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", 26, T.dim, 4, false)
  if hasMsg then
    local msg = sp.msg or "正在准备更新…"
    U.text(out, 48, 224, U.fit(msg, 30, 900), 30, T.accent, 4, true)
  end
  U.buttons(out, 48, btnY, { "下载推荐源", "输入链接", "退出" }, fr.index)
  if sp and sp.busy then m_footer(out, { { "B", "取消更新" } })
  else m_footer(out, { { "←→", "选择" }, { "A", "确定" } }) end
  if state.toast then m_message_box(out, state.toast) end
end

local function render_modern()
  local tabs = env.get_tabs()
  local allChannels = env.get_all_channels()
  local channels = env.get_channels()
  local sourceName = env.get_source_name()
  local hiddenLines = env.get_hidden_lines()
  bitmap_remove()
  local T = U.T
  local out = {}
  if state.search then
    local s = state.search
    if s.results then
      m_title(out, "搜索结果 — " .. U.fit(s.text ~= "" and s.text or "?", 36, 560), string.format("%d 个频道", #s.results))
      m_panel(out, 24, 80, 976, 618)
      local items = {}
      for i, r in ipairs(s.results) do
        local nlines = tonumber(r.count) or #(r.lines or {})
        items[i] = { label = ModernUI.display_name(r.name or r.key or ""),
          value = ModernUI.display_group(r.group or "未分组") .. " · " .. tostring(nlines) .. " 条线路",
          mark = (state.lastRow and r.key == state.lastRow.key and (r.group or "") == (state.lastRow.group or "")) and "playing" or nil }
      end
      if #items == 0 then U.text(out, 48, 130, "没有找到匹配的频道", 30, T.dim, 4, false) end
      s.top = U.list(out, 24, 80, 976, 44, 13, items, s.index, s.top or 1, {})
      m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "播放" }, { "B", "返回搜索" } })
    else
      m_title(out, "搜索频道")
      m_panel(out, 24, 80, 976, 618)
      U.box(out, 48, 96, 928, 58, T.raised, T.line)
      local shown = s.text ~= "" and s.text or "输入英文或拼音：cctv5 / chongqing / cq"
      local chars = Util.utf8chars(shown)
      while #chars > 1 and U.width(table.concat(chars), 30) > 900 do table.remove(chars, 1) end
      U.text(out, 64, 125, table.concat(chars), 30, s.text ~= "" and T.text or T.dim, 4, false)
      local cnt = #Search.find_channels(s.text)
      local msg = s.text == "" and "支持英文、全拼 (chongqing) 和首字母 (cq)；空格和标点自动忽略"
        or (cnt > 0 and ("找到 " .. tostring(cnt) .. " 个频道 · 按 START 查看结果") or "没有找到匹配的频道")
      U.text(out, 48, 176, msg, 26, cnt > 0 and T.accent or T.dim, 4, false)
      local x0, y0, kw, kh, gap = 48, 210, 84, 48, 8
      for r, row in ipairs(Config.SOURCE_KB_ROWS) do
        for col, key in ipairs(row) do
          local ch = s.shift and key:upper() or key
          local x = x0 + (col - 1) * (kw + gap)
          local y = y0 + (r - 1) * (kh + gap)
          local sel = (r == s.row and col == s.col)
          if sel then U.rect(out, x, y, kw, kh, T.focusBg) else U.box(out, x, y, kw, kh, T.raised, T.line) end
          U.text(out, x + kw / 2, y + kh / 2, ch, 28, sel and T.focusFg or T.text, 5, sel)
        end
      end
      U.text(out, 48, 516, "拼音可输入全拼、首字母或混合缩写（如 chongqing / cq / chongq）。", 26, T.dim, 4, false)
      m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "B", "返回" }, { "SELECT", "清空" }, { "START", "查看结果" } })
    end
  elseif state.selfUpdate and state.selfUpdate.dialog then
    local su = state.selfUpdate
    m_title(out, su.title or "应用更新")
    local lines = {}
    for _, raw in ipairs(su.lines or {}) do
      for _, part in ipairs(U.wrap(tostring(raw), 30, 920, 4)) do lines[#lines + 1] = part end
    end
    local ty = 124
    for _ = 1, #lines do ty = ty + 44 end
    local buttons = su.buttons or {}
    local btnY = (#lines == 0) and 120 or (ty - 5)
    m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
    local y = 124
    for _, line in ipairs(lines) do U.text(out, 48, y, line, 30, T.text, 4, false); y = y + 44 end
    if #buttons > 0 then U.buttons(out, 48, btnY, buttons, su.index or 1) end
    if su.phase == "downloading" then
      m_footer(out, { { "B", "取消" } })
    elseif #buttons > 1 then
      m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "关闭" } })
    elseif #buttons == 1 then
      m_footer(out, { { "A", "确定" }, { "B", "关闭" } })
    else
      m_footer(out, { { "B", "关闭" } })
    end
  elseif state.confirm then
    local cf = state.confirm
    m_title(out, cf.title or "确认")
    local clines = {}
    if cf.text and cf.text ~= "" then clines = U.wrap(cf.text, 30, 920, 6) end
    local ty = 124
    for _, line in ipairs(clines) do ty = ty + 44 end
    -- UX8: title, text, 24 px, buttons, 24 px — no fixed 360 px empty card.
    local btnY = (#clines == 0) and 120 or (ty - 5)
    m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
    local y = 124
    for _, line in ipairs(clines) do U.text(out, 48, y, line, 30, T.text, 4, false); y = y + 44 end
    U.buttons(out, 48, btnY, { cf.cancel_label or "取消", cf.ok_label or "确定" }, cf.index or 1)
    if cf.kind == "quit" and Mascot then
      local f = Mascot.frame("perch_sleek", Util.uptime_ms())
      local mw = Mascot.size(settings.theme, f, 2)
      -- AUDIT-6 UX-Y: the sprite used to straddle the card's top border (y=80).
      -- Keep the whole sprite inside the card, below the border.
      Mascot.ass(out, settings.theme, f, 950 - mw, 90, 2)
    end
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "取消" } })
  elseif state.fail then
    local f = state.fail
    m_title(out, f.title or "播放失败")
    local lines = f.lines or { f.msg or "播放失败" }
    local parts = {}
    for _, line in ipairs(lines) do
      for _, part in ipairs(U.wrap(line, 30, 920, 2)) do parts[#parts + 1] = part end
    end
    local ty = 126
    local hintY = nil
    local btnY
    if f.hint then
      hintY = 126 + #parts * 42 + 2
      btnY = hintY + 38
    else
      btnY = 126 + #parts * 42 - 6
    end
    -- UX8: content-sized failure card.
    m_panel(out, 24, 80, 976, btnY + 60 + 24 - 80)
    for _, part in ipairs(parts) do U.text(out, 48, ty, part, 30, T.text, 4, false); ty = ty + 42 end
    if f.hint then U.text(out, 48, hintY, U.fit(f.hint, 26, 920), 26, T.dim, 4, false) end
    U.buttons(out, 48, btnY, { "重新连接", "播放下一个频道", "返回列表" }, f.index or 1)
    m_footer(out, { { "←→", "选择" }, { "A", "确定" }, { "B", "返回列表" } })
  elseif state.groups then
    local grp = state.groups
    local hs = Util.hidden_set(settings.hide_groups)
    m_title(out, "隐藏分组", string.format("已隐藏 %d 组", Util.hidden_count(settings.hide_groups)))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, g in ipairs(grp.list) do items[i] = { label = display_group(g), value = hs[g] and "已隐藏" or "显示中", dim = hs[g] and true or false } end
    grp.top = U.list(out, 24, 88, 976, 44, 12, items, grp.index, grp.top or 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "A", "隐藏/显示" }, { "B", "返回" } })
  elseif state.logView then
    local lv = state.logView
    local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
    m_title(out, "运行日志 · " .. sourceLabel, tostring(#lv.lines) .. " 行")
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, row in ipairs(lv.lines) do items[i] = { label = row.msg, value = row.time } end
    lv.top = U.list(out, 24, 84, 976, 40, 14, items, 0, lv.top or 1, {})
    if #lv.lines == 0 then U.text(out, 48, 130, "暂无运行日志", 30, T.dim, 4, false) end
    -- UX12: say what Y switches to, not just "切换".
    local toggleLabel = (lv.source == "launcher.log") and "应用日志" or "mpv 日志"
    m_footer(out, { { "↑↓", "滚动" }, { "L1/R1", "翻页" }, { "Y", toggleLabel }, { "A", "刷新" }, { "B", "返回" } })
  elseif state.sourceAdd then
    local ad = state.sourceAdd
    m_title(out, "添加节目源")
    m_panel(out, 24, 80, 976, 618)
    U.box(out, 48, 96, 928, 58, T.raised, T.line)
    local shown = ad.text ~= "" and ad.text or "https://"
    local chars = Util.utf8chars(shown)
    while #chars > 1 and U.width(table.concat(chars), 30) > 900 do table.remove(chars, 1) end
    U.text(out, 64, 125, table.concat(chars), 30, ad.text ~= "" and T.text or T.dim, 4, false)
    local shortcuts = { "https://", "www.", ".m3u", ".m3u8", "/storage/roms/TV/" }
    -- UX11: nothing below 26 px; the shortcut label/chips use the Small size.
    U.text(out, 48, 176, "快捷词", 26, T.dim, 4, false)
    local sx = 164
    for _, s in ipairs(shortcuts) do
      local w = math.floor(U.width(s, 26)) + 28
      U.box(out, sx, 154, w, 42, T.raised, T.line)
      U.text(out, sx + w / 2, 175, s, 26, T.text, 5, false)
      sx = sx + w + 10
    end
    -- UX11: 84 px keys leave real right padding (was 88 px, touching the panel).
    local x0, y0, kw, kh, gap = 48, 210, 84, 48, 8
    for r, row in ipairs(Config.SOURCE_KB_ROWS) do
      for col, key in ipairs(row) do
        local ch = ad.shift and key:upper() or key
        local x = x0 + (col - 1) * (kw + gap)
        local y = y0 + (r - 1) * (kh + gap)
        local sel = (r == ad.row and col == ad.col)
        if sel then U.rect(out, x, y, kw, kh, T.focusBg)
        else U.box(out, x, y, kw, kh, T.raised, T.line) end
        U.text(out, x + kw / 2, y + kh / 2, ch, 28, sel and T.focusFg or T.text, 5, sel)
      end
    end
    if ad.msg and ad.msg ~= "" then U.text(out, 48, 516, U.fit(ad.msg, 28, 900), 28, T.accent, 4, true)
    elseif ad.error and ad.error ~= "" then U.text(out, 48, 516, U.fit(ad.error, 26, 900), 26, T.danger, 4, false)
    else U.text(out, 48, 516, "输入本地 .m3u/.m3u8/.txt 路径，或 http(s) 链接。", 26, T.dim, 4, false) end
    if ad.shift then U.text(out, 1000, 516, "大写", 26, T.accent, 6, false) end
    -- UX1: B 返回 comes before the rarely-used keys; all eight fit with the 22 px hint gap.
    m_footer(out, { { "方向", "选择" }, { "A", "输入" }, { "X", "删除" }, { "Y", "大小写" }, { "B", "返回" }, { "L1/R1", "快捷词" }, { "SELECT", "清空" }, { "START", "确定" } })
  elseif state.hiddenLines then
    -- AUDIT-5 F1: restore screen, same shape as 隐藏分组.
    local hl = state.hiddenLines
    local radio = env.is_radio and env.is_radio() or false
    m_title(out, radio and "已隐藏地址" or "已隐藏线路", tostring(#hiddenLines) .. (radio and " 个" or " 条"))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, e in ipairs(hiddenLines) do items[i] = { label = hidden_line_label(e) } end
    if #items == 0 then U.text(out, 48, 130, radio and "没有已隐藏的地址" or "没有已隐藏的线路", 30, T.dim, 4, false)
    else hl.top = U.list(out, 24, 88, 976, 44, 12, items, hl.index, hl.top or 1, {}) end
    m_footer(out, { { "↑↓", "选择" }, { "A", "恢复" }, { "B", "返回" } })
  elseif state.settings then
    local sc = state.settings
    local tab = sc.tab or "play"
    if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
    local labels, active = {}, 1
    for i, id in ipairs(SettingsKit.order) do labels[i] = SettingsKit.names[id]; if id == tab then active = i end end
    m_title(out, "设置")
    m_tabs(out, labels, active)
    m_panel(out, 24, 114, 976, 584)
    local rows = SettingsKit.rows(tab)
    if sc.index < 1 or sc.index > #rows then sc.index = 1 end
    local items = {}
    for i, r in ipairs(rows) do
      items[i] = { label = r.label .. (r.dim and (r.note or "") or ""), value = r.value, dim = r.dim or false }
    end
    -- P4 adds a 10th play-tab row: tighten the pitch so all rows stay above the divider.
    -- Never let more rows than fit above the divider: the appearance tab can grow
    -- past 10 with boot options, which previously drew rows over the divider and
    -- the description text.  Cap the visible window (U.list scrolls sc.top).
    local pitch = (#rows > 9) and 50 or 52
    local show = math.min(#rows, math.max(1, math.floor(500 / pitch)))
    sc.top = U.list(out, 24, 118, 976, pitch, show, items, sc.index, sc.top or 1, { arrows = true })
    U.rect(out, 26, 636, 972, 2, T.line)
    local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
    U.text(out, 34, 668, U.fit(desc, 26, 936), 26, state.settingsMsg and T.accent or T.dim, 4, false)
    -- UX12: A 执行/确定 only on rows that open a dialog; toggles use A 切换;
    -- value rows only need ←→ (A currently also cycles, but the hint stays quiet).
    local currow = rows[sc.index]
    local ahint = nil
    if currow and currow.action then ahint = "确定" elseif currow and Config.SETTINGS_TOGGLE_IDS[currow.id] then ahint = "切换" end
    local shints = { { "↑↓", "选择" }, { "←→", "修改" }, { "L1/R1", "切换分类" } }
    if ahint then shints[#shints + 1] = { "A", ahint } end
    shints[#shints + 1] = { "B", "返回" }
    m_footer(out, shints)
  elseif state.sourcePicker and state.sourcePicker.firstRun and #allChannels == 0 then
    render_firstrun(out)
  elseif state.sourcePicker then
    local sp = state.sourcePicker
    local n = #sp.list
    m_title(out, "节目源", string.format("共 %d 个", n))
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, path in ipairs(sp.list) do
      local cnt = source_channel_count(path)
      items[i] = { label = Util.basename(path), value = cnt and (tostring(cnt) .. " 个频道") or "—", mark = (path == Config.PLAYLIST) and "playing" or nil }
    end
    if sp.index < 1 or sp.index > math.max(1, n) then sp.index = 1 end
    sp.top = U.list(out, 24, 80, 976, 46, 13, items, sp.index, sp.top or 1, {})
    if sp.msg and sp.msg ~= "" then m_message_box(out, sp.msg) end
    m_footer(out, { { "A", "使用" }, { "X", "添加" }, { "Y", "全部更新" }, { "SELECT", "删除" }, { "L1/R1", "翻页" }, { "B", "返回" } })
  elseif state.about then
    -- LAUNCH §2: four tabs (概览/系统/许可/致谢) + license viewer + QR.
    local About = env.About or require("about")
    local a = About.ensure(env)
    local info = About.info(env)
    if a.viewer then
      local v = a.viewer
      local n = #(v.lines or {})
      m_title(out, v.title or "查看", tostring(n) .. " 行")
      m_panel(out, 24, 80, 976, 618)
      local show = 14
      local top = math.max(1, math.min(v.top or 1, math.max(1, n - show + 1)))
      v.top = top
      for i = top, math.min(n, top + show - 1) do
        U.text(out, 48, 96 + (i - top) * 40, U.fit((v.lines[i] or {}).msg or "", 28, 920), 28, T.text, 4, false)
      end
      if n == 0 then U.text(out, 48, 130, "文件为空", 30, T.dim, 4, false) end
      m_footer(out, { { "↑↓", "滚动" }, { "L1/R1", "翻页" }, { "B", "返回" } })
    else
      local tab = a.tab or "overview"
      local tabIndex = About.tab_index(tab)
      local labels = {}
      for i, t in ipairs(About.TABS) do labels[i] = t.label end
      m_title(out, "关于 Tern TV", string.format("%d / %d", tabIndex, #About.TABS))
      m_tabs(out, labels, tabIndex)
      m_panel(out, 24, 114, 976, 584)
      local rows = About.rows(env, info)
      if tab == "overview" then
        local y = 132
        for _, row in ipairs(rows) do
          U.text(out, 48, y, U.fit(row.label or "", 28, 900), 28, T[row.tone] or T.text, 4, row.bold == true)
          y = y + 40
        end
        if Mascot then
          local f = Mascot.frame("idle_sleek", Util.uptime_ms())
          local mw, mh = Mascot.size(settings.theme, f, 4)
          Mascot.ass(out, settings.theme, f, 976 - mw, 356 - mh, 4)
        end
        if a.msg and a.msg ~= "" then U.text(out, 48, 654, U.fit(a.msg, 26, 920), 26, T.accent, 4, false) end
        local ohints = { { "A", "检查新版本" }, { "X", "重播开机动画" } }
        -- AUDIT-8 hygiene: whats_new() is cached once per About open in about.lua.
        local wn = About.whats_new and About.whats_new(env) or nil
        if type(wn) == "table" then ohints[#ohints + 1] = { "Y", "查看更新内容" } end
        ohints[#ohints + 1] = { "L1/R1", "切换" }
        ohints[#ohints + 1] = { "B", "返回" }
        m_footer(out, ohints)
      elseif tab == "system" then
        local show, n = 12, #rows
        a.scroll = math.max(1, math.min(a.scroll or 1, math.max(1, n - show + 1)))
        for i = a.scroll, math.min(n, a.scroll + show - 1) do
          local r = rows[i]
          local y = 134 + (i - a.scroll) * 42
          U.text(out, 48, y, r.label or "", 28, T.dim, 4, false)
          U.text(out, 190, y, U.fit(r.value or "", 28, 760), 28, T.text, 4, false)
        end
        if a.msg and a.msg ~= "" then U.text(out, 48, 654, U.fit(a.msg, 26, 920), 26, T.accent, 4, false) end
        m_footer(out, { { "↑↓", "滚动" }, { "Y", "导出诊断信息" }, { "L1/R1", "切换" }, { "B", "返回" } })
      elseif tab == "license" then
        local y = 132
        for _, row in ipairs(rows) do
          for _, part in ipairs(U.wrap(row.label or "", 28, 690, 3)) do
            U.text(out, 48, y, part, 28, T[row.tone] or T.text, 4, row.tone == "accent")
            y = y + 36
          end
        end
        local qr, runs = About.qr_runs()
        if qr and runs then
          local q = qr.quiet or 4
          local nmod = qr.modules or #qr.rows
          local s = qr.module_px or 4
          local total = (nmod + q * 2) * s
          local qx, qy = 1000 - 30 - total, 176
          U.rect(out, qx, qy, total, total, "FFFFFF")
          for _, run in ipairs(runs) do U.rect(out, qx + (q + run.col) * s, qy + (q + run.row) * s, run.len * s, s, "000000") end
          U.text(out, qx + total / 2, qy + total + 10, "扫码打开仓库", 26, T.dim, 5, false)
        end
        if a.msg and a.msg ~= "" then U.text(out, 48, 654, U.fit(a.msg, 26, 920), 26, T.accent, 4, false) end
        local hints = { { "X", "许可证全文" } }
        if About.is_full(env, info) then hints[#hints + 1] = { "Y", "SOURCE.txt" } end
        hints[#hints + 1] = { "L1/R1", "切换" }
        hints[#hints + 1] = { "B", "返回" }
        m_footer(out, hints)
      else
        local show, n = 12, #rows
        a.scroll = math.max(1, math.min(a.scroll or 1, math.max(1, n - show + 1)))
        -- AUDIT-6 UX-X: two-line credit rows: name · licence, then dimmed
        -- version/file fitted with …; 46 px pitch keeps 12 rows inside the panel.
        for i = a.scroll, math.min(n, a.scroll + show - 1) do
          local r = rows[i]
          local y = 128 + (i - a.scroll) * 46
          local title = U.fit(r.label or "", 26, 910)
          if About.credit_line then title = About.credit_line(r, 910, function(s) return U.width(s, 26) end,
            function(s, maxw) return U.fit(s, 26, maxw) end) end
          U.text(out, 48, y, title, 26, T[r.tone] or T.text, 4, r.section == true)
          if r.sub and r.sub ~= "" then
            U.text(out, 48, y + 22, U.fit(r.sub, 20, 910), 20, T.dim, 4, false)
          end
        end
        m_footer(out, { { "↑↓", "滚动" }, { "L1/R1", "切换" }, { "B", "返回" } })
      end
    end
  elseif state.menu then
    m_title(out, "Tern TV 菜单")
    m_panel(out, 24, 80, 976, 430)
    local items = {}
    local show_badge = state.selfUpdate and (state.selfUpdate.phase == "available" or state.selfUpdate.phase == "ready")
    for i, label in ipairs(Config.MENU_ITEMS) do
      if show_badge and label == "设置" then label = label .. " ●" end
      items[i] = { label = label, value = "" }
    end
    U.list(out, 24, 80, 976, 52, #items, items, state.menu.index, 1, {})
    m_footer(out, { { "↑↓", "选择" }, { "A", "确定" }, { "B", "返回" } })
  elseif state.tabPicker then
    local tp = state.tabPicker
    local gtabs = content_group_tabs()
    local counts = group_counts()
    m_title(out, "全部分组", tostring(#gtabs) .. " 组")
    m_panel(out, 24, 80, 976, 618)
    local items = {}
    for i, t in ipairs(gtabs) do items[i] = { label = display_group(t.label or t.id), value = tostring(counts[t.id] or 0) .. " 个", mark = (t.id == state.tab) and "playing" or nil } end
    if #gtabs == 0 then U.text(out, 48, 130, "没有可选分组", 30, T.dim, 4, false)
    else tp.top = U.list(out, 24, 80, 976, 46, 12, items, tp.index, tp.top or 1, {}) end
    m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "A", "打开" }, { "B", "返回" } })
  elseif state.picker then
    local pr = state.picker.row
    local p = state.picker
    local lc = state.lineCheck
    local radio = env.is_radio and env.is_radio() or false
    local title_right = picker_line_title(pr)
    if lc and lc.row == pr and lc.busy then title_right = (radio and "测速 " or "测线 ") .. tostring(lc.done) .. "/" .. tostring(lc.total) .. " · " .. title_right end
    m_title(out, (radio and "播放地址 — " or "线路选择 — ") .. U.fit(ModernUI.display_name(pr.name or pr.key or ""), 36, 720), title_right)
    m_panel(out, 24, 80, 976, 618)
    local gi = goodline_index(pr)
    local fastest = LineCheck.fastest_line_index(pr)
    local order = LineCheck.line_order(pr)
    local items = {}
    for d, oi in ipairs(order) do
      local ch = channels[pr.lines[oi]]
      local label = (radio and "地址 " or "线路 ") .. tostring(oi)
      local tm = LineCheck.time_text(ch and ch.url)
      if tm ~= "" then label = label .. " · " .. tm end
      if oi == fastest then label = label .. " · 最快" end
      items[d] = { label = label, value = LineCheck.url_host(ch and ch.url or ""), mark = (oi == gi) and "playing" or nil }
    end
    p.top = U.list(out, 24, 80, 976, 44, 13, items, p.index, p.top or 1, {})
    if radio then m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "Y", "测速" }, { "SELECT", "隐藏地址" }, { "A", "收听此地址" }, { "B", "返回" } })
    else m_footer(out, { { "↑↓", "选择" }, { "L1/R1", "翻页" }, { "Y", "测线" }, { "SELECT", "隐藏线路" }, { "A", "播放此线路" }, { "B", "返回" } }) end
    if state.toast then m_message_box(out, state.toast) end
  elseif #allChannels == 0 then
    render_firstrun(out)
  else
    local rows = currentRows()
    local radio = env.is_radio and env.is_radio() or false
    local gidx, gtotal = 0, 0
    for i, t in ipairs(tabs) do if not t.virtual then gtotal = gtotal + 1; if t.id == state.tab then gidx = gtotal end end end
    local right = (gtotal > 0 and gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    if radio then right = "电台 · " .. right end
    local clocktext = Power.clock_battery_text()
    local rightfull = right
    if clocktext ~= "" then rightfull = (right ~= "" and (right .. "   " .. clocktext)) or clocktext end
    if Mascot then
      -- Brand: sleek mascot sits before the source name in the list header.
      Mascot.ass(out, settings.theme, "sleek", 24, 20, 2)
      -- Clock/battery share the right-hand cluster; fit the source title into the
      -- remaining space so neither can overlap the other.
      local rw = (rightfull ~= "" and U.width(rightfull, 26) or 0)
      U.text(out, 80, 38, U.fit(sourceName, 36, math.max(240, 1000 - 80 - rw - 24)), 36, T.text, 4, true)
      if rightfull ~= "" then U.text(out, 1000, 38, rightfull, 26, T.dim, 6, false) end
    else
      m_title(out, sourceName, rightfull)
    end
    render_tab_strip(out)
    m_panel(out, 24, 114, 646, 584)
    -- UX6: empty favourites/recents (or all-hidden) have no detail to show;
    -- keep the side panel out until there is a selected row.
    if #rows > 0 then m_panel(out, 682, 114, 318, 584) end
    if #rows == 0 then
      local msg
      if #allChannels > 0 and #channels == 0 then msg = radio and "所有播放地址已隐藏。按 START → 设置 → 维护 恢复。" or "所有线路已隐藏。按 START → 设置 → 维护 恢复。"
      elseif gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = radio and "还没有收藏。在电台上按 Y 即可收藏。" or "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = radio and "还没有播放记录。听过的电台会出现在这里。" or "还没有播放记录。看过的频道会出现在这里。"
      else msg = radio and "这个分组没有电台。" or "这个分组没有频道。" end
      -- UI-UX.md §5.6/§6: each empty state is one line; size to fit the list pane.
      U.text(out, 48, 200, U.fit(msg, 26, 600), 26, T.dim, 4, false)
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", Util.uptime_ms())
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.ass(out, settings.theme, f, 646 - mw, 512, 4)
      end
    else
      local items = {}
      for i, r in ipairs(rows) do
        items[i] = { label = ModernUI.display_name(r.name or r.key or ""), value = row_value(r, radio), mark = (state.lastKey and r.key == state.lastKey) and "playing" or nil, fav = lib.isFavorite(r.key) }
      end
      state.top = U.list(out, 24, 114, 646, 44, MODERN_LIST_SHOW, items, state.row, state.top or 1, { numbers = settings.show_numbers })
      local sel = rows[state.row]
      if sel then
        local sx, sy = 700, 146
        local name = ModernUI.display_name(sel.name or sel.key or "")
        for _, line in ipairs(U.wrap(name, 36, 282, 4)) do U.text(out, sx, sy, line, 36, T.text, 4, true); sy = sy + 44 end
        sy = sy + 12
        local graw = sel.group or "未分组"
        local gres = group_resolution(graw)
        if gres then
          U.text(out, sx, sy, U.fit(display_group(graw), 26, 210), 26, T.accent, 4, false)
          U.text(out, sx + 282, sy, gres, 26, T.dim, 6, false)
        else
          U.text(out, sx, sy, U.fit(display_group(graw), 26, 282), 26, T.accent, 4, false)
        end
        sy = sy + 38
        local gi = goodline_index(sel)
        local li = gi or 1
        local lineinfo = tostring(tonumber(sel.count) or 1) .. (radio and " 个播放地址" or " 条线路")
        if gi then lineinfo = lineinfo .. "，优先第 " .. tostring(li) .. (radio and " 个" or " 条") end
        U.text(out, sx, sy, U.fit(lineinfo, 26, 282), 26, T.text, 4, false); sy = sy + 38
        local geo, not24 = row_flags(sel)
        if geo then U.text(out, sx, sy, "限地区", 26, T.danger, 4, false); sy = sy + 38 end
        if not24 then U.text(out, sx, sy, "非全天播出", 26, T.text, 4, false); sy = sy + 38 end
        if lib.isFavorite(sel.key) then U.text(out, sx, sy, "已收藏", 26, T.accent, 4, false); sy = sy + 38 end
        if state.lastKey and sel.key == state.lastKey then U.text(out, sx, sy, "上次播放", 26, T.accent, 4, false); sy = sy + 38 end
        -- Decoration in the free bottom corner of the side panel, _dim palette.
        if Mascot then
          local mw, mh = Mascot.size(settings.theme, "glide_up", 4, true)
          if sy <= 682 - mh - 12 then
            Mascot.ass(out, settings.theme, "glide_up", 982 - mw, 682 - mh, 4, true)
          end
        end
      end
    end
    if state.toast then m_message_box(out, state.toast) end
    if #rows == 0 then
      -- UX6: only working actions; A jumps to the first real group so the empty
      -- screen has a way forward (e.g. A 去看 央视频道).
      local eh = {}
      local gtabs = content_group_tabs()
      if #gtabs > 0 then eh[#eh + 1] = { "A", "去看 " .. display_group(gtabs[1].label or gtabs[1].id) } end
      eh[#eh + 1] = { "←→", "分组" }
      if #gtabs > 0 then eh[#eh + 1] = { "SELECT", "全部分组" } end
      eh[#eh + 1] = { "START", "菜单" }
      m_footer(out, eh)
    else
      m_footer(out, { { "A", radio and "收听" or "播放" }, { "X", radio and "地址" or "线路" }, { "Y", "收藏" }, { "←→", "分组" }, { "L1/R1", "翻页" }, { "SELECT", "全部分组" }, { "START", "菜单" } })
    end
  end
  ov.data = table.concat(out, "\n")
  local ok, err = pcall(function() ov:update() end)
  if not ok then log("overlay update error: " .. tostring(err)) end
end

-- UX-N: in mono, every channel name uses the 16 px Unifont face, not just
-- names with a glyph missing from the curated 12 px Fusion atlas.  Measuring
-- and drawing both switch the canvas glyph table to Unifont so fit() stays
-- exact; generic UI chrome (labels, counts, hints) keeps the 12 px Fusion face.
local MONO_ATLAS = nil
local function mono_unifont()
  if MONO_ATLAS == nil then
    local ok, unifont = pcall(require, "glyphs_unifont")
    MONO_ATLAS = { unifont = ok and unifont or false }
  end
  return MONO_ATLAS.unifont or nil
end
local function mono_name_atlas(c)
  if not c or c.theme ~= "mono" then return nil end
  return mono_unifont()
end
local function name_width(c, s)
  local unifont = mono_name_atlas(c)
  if unifont then
    local saved = c.glyphs; c.glyphs = unifont
    local w = c:width(s)
    c.glyphs = saved
    return w
  end
  return c:width(s)
end
local function name_text(c, x, y, s, key)
  local unifont = mono_name_atlas(c)
  if unifont then
    local saved = c.glyphs; c.glyphs = unifont
    local ex = c:text(x, y, s, key)
    c.glyphs = saved
    return ex
  end
  return c:text(x, y, s, key)
end
  return { render = render_modern, display_name = display_name, display_group = display_group, group_resolution = group_resolution, message_box = m_message_box, group_tabs = content_group_tabs, row_value = row_value, group_counts = group_counts, active_tab_index = active_tab_index, name_width = name_width, name_text = name_text }
end)()
  return ModernUI
end

return M
