-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV retro bitmap screens: channel list, modal screens, splash and the
-- bitmap volume OSD.  Extracted from tv.lua (post-AUDIT-5 renderer split).
-- Loadable on its own: require("retroview"); the caller hands in the shared
-- context via .new(env).  Reassigned view data (tabs, channels, allChannels,
-- allRows, sourceName) is read through env getters at call time, never cached.
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local Bitmap, Mascot = env.Bitmap, env.Mascot
  local Power, LineCheck, Search = env.Power, env.LineCheck, env.Search
  local SettingsKit, Overlays = env.SettingsKit, env.Overlays
  local ModernUI = env.ModernUI
  local lib = env.lib
  local currentRows = env.current_rows
  local clamp_view = env.clamp_view
  local goodline_index = env.goodline_index
  local hidden_line_label = env.hidden_line_label
  local picker_line_title = env.picker_line_title
  local list_sources = env.list_sources
  local EDITION_LABEL = env.EDITION_LABEL

-- AUDIT-8 V6: snapshot the real retro list canvas (what is on screen when the
-- user quits).  Bitmap pixel buffers are shared/reused, so copy the 512x384
-- BGRA frame into our own buffer for the DOS 386 goodbye wipe; modal screens
-- do not overwrite it, so the wipe always starts from the real list.
local function capture_list_frame(c)
  local ok, ffi = pcall(require, "ffi")
  if not ok or not ffi then return end
  pcall(function()
    local buf = env.last_list_pix
    if not buf then buf = ffi.new("uint32_t[?]", 512 * 384); env.last_list_pix = buf end
    ffi.copy(buf, c.pix, 512 * 384 * 4)
    env.last_list_theme = settings.theme
  end)
end

local function draw_bitmap_volume(c)
  if not state.volumeOsd or settings.volume_scope ~= "both" then return end
  local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
  local w, h = 190, 26
  local x, y = 512 - 13 - w, 12
  c:fill(x, y, w, h, "panel")
  c:frame(x, y, w, h, "accent")
  c:fill(x + 9, y + 9, 4, 8, "text")
  c:fill(x + 13, y + 8, 2, 10, "text")
  c:fill(x + 15, y + 6, 2, 14, "text")
  c:fill(x + 17, y + 4, 2, 18, "text")
  c:fill(x + 19, y + 3, 2, 20, "text")
  c:text(x + 26, y + 5, "音量", "text")
  local blocks, bw, gap, bx, by, bh = 20, 3, 1, x + 64, y + 9, 9
  local fill = math.min(blocks, math.floor((v + 2.5) / 5))
  for i = 1, blocks do
    c:fill(bx + (i - 1) * (bw + gap), by, bw, bh, (i <= fill) and "title" or "dim")
  end
  local pct = string.format("%d%%", v)
  c:text(x + w - 8 - c:width(pct), y + 5, pct, "text")
end

local function draw_bitmap_list()
  if not Bitmap then return false end
  local tabs = env.get_tabs()
  local allChannels = env.get_all_channels()
  local channels = env.get_channels()
  local sourceName = env.get_source_name()
  local ok, err = xpcall(function()
    local rows = currentRows(); clamp_view(rows)
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D/UX-N: every mono channel name is drawn in the 16 px Unifont face,
    -- so fit/measure names with the same font choice as name_text().
    local function fit_name(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX5: retro first run is the same card as modern: no tab strip, no empty
    -- side panel, title once, the 需要联网 and /storage/roms/TV/ lines, same buttons.
    -- AUDIT-5 F1: first run means no source at all; hiding every line keeps the
    -- normal list (with its START menu) so 已隐藏线路 can be restored.
    if #allChannels == 0 then
      local fr = state.firstRun or { index = 1 }; state.firstRun = fr
      local err = state.loadError
      c:fill(0, 0, 512, 52, "panel2")
      c:text(4, 5, fit(err and "无法读取节目源" or "还没有节目源", 300), "title")
      c:frame(2, 52, 508, 300, "frame")
      if Mascot then Mascot.bitmap(c, settings.theme, "perch_cute", 364, 190, 4) end
      c:text(16, 68, fit(err or "下载推荐源后就可以开始看电视，需要联网。", 480), "text")
      c:text(16, 98, fit("也可以把 .m3u 文件放到 /storage/roms/TV/，再重新打开。", 480), "dim")
      local sp = state.sourcePicker
      if sp and sp.msg and sp.msg ~= "" then c:text(16, 130, fit(sp.msg, 480), "accent") end
      local labels = { "下载推荐源", "输入链接", "退出" }
      local bx = 16
      for i, label in ipairs(labels) do
        local bw = c:width(label) + 16
        if i == fr.index then c:fill(bx, 164, bw, 22, "focusBg") else c:frame(bx, 164, bw, 22, "frame") end
        c:text(bx + 8, 168, label, i == fr.index and "focusFg" or "text")
        bx = bx + bw + 8
      end
      c:fill(0, 364, 512, 20, "panel2"); c:frame(0, 364, 512, 20, "frame")
      if state.toast then c:text(4, 367, fit(state.toast, 504), "warn")
      elseif sp and sp.busy then c:text(4, 367, "B 取消更新", "text")
      else c:text(4, 367, "←→ 选择  A 确定", "text") end
      draw_bitmap_volume(c)
      capture_list_frame(c)
      local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
      if not pok then error(perr or "present failed") end
      return
    end
    -- UI-UX.md §7: same content and wording as modern, pixel look retained.
    local gtabs = ModernUI.group_tabs()
    local radio = env.is_radio and env.is_radio() or false
    local gidx, gtotal = 0, #gtabs
    for i, t in ipairs(gtabs) do if t.id == state.tab then gidx = i end end
    local right = (gidx > 0) and string.format("第 %d / %d 组", gidx, gtotal) or (state.tab == "fav" and "收藏" or "最近")
    local headTitle = sourceName
    if #allChannels == 0 then headTitle = state.loadError and "无法读取节目源" or "还没有节目源"; right = "" end
    if radio and right ~= "" then right = "电台 · " .. right end
    local clocktext = Power.clock_battery_text()
    if clocktext ~= "" then right = (right ~= "" and (right .. "   " .. clocktext)) or clocktext end
    -- Retro canvas pixels are doubled on the 1024x768 screen, so sleek x1 here
    -- is the same 46x32 screen size as modern's sleek x2 (user feedback: the
    -- retro corner logo must not be twice as large as modern).  With a 16 px
    -- logo the original 52 px header and tab positions fit again.
    c:fill(0, 0, 512, 52, "panel2")
    local headX = 4
    if Mascot then
      local mw, mh = Mascot.size(settings.theme, "sleek", 1)
      Mascot.bitmap(c, settings.theme, "sleek", 4, math.floor(5 + (16 - mh) / 2), 1)
      headX = 4 + mw + 5
    end
    local titleMax = 300 - (headX - 4)
    if right ~= "" then titleMax = math.min(titleMax, 508 - c:width(right) - headX - 8) end
    if titleMax < 60 then titleMax = 60 end
    c:text(headX, 5, fit(headTitle, titleMax), "title")
    if right ~= "" then c:text(508 - c:width(right), 5, right, "accent") end
    local idx = 1
    for i, t in ipairs(tabs) do if t.id == state.tab then idx = i; break end end
    if #tabs > 0 then
      -- UI-UX.md §7: underline the current tab and fit the strip to the 512 px
      -- virtual canvas; the glyph atlas has no heart, so retro uses its diamond.
      local maxw = 504
      local function tw(i) return c:width(fit(ModernUI.display_group(tabs[i].label or tabs[i].id), 110)) end
      local function span_width(a, b)
        local total = 0
        for i = a, b do total = total + tw(i) + ((i < b) and 10 or 0) end
        if a > 1 then total = total + c:width("<") + 8 end
        if b < #tabs then total = total + c:width(">") + 8 end
        return total
      end
      local first, last = idx, idx
      local grew = true
      while grew do
        grew = false
        if first > 1 and span_width(first - 1, last) <= maxw then first = first - 1; grew = true end
        if last < #tabs and span_width(first, last + 1) <= maxw then last = last + 1; grew = true end
      end
      local x = 4
      if first > 1 then c:text(x, 30, "<", "accent"); x = x + c:width("<") + 8 end
      for i = first, last do
        local lab = fit(ModernUI.display_group(tabs[i].label or tabs[i].id), 110)
        local on = (i == idx)
        -- Original 52 px header geometry: glyph rows 29..44, clear row 45,
        -- underline 46..47, divider 49.
        c:text(x, 29, lab, on and "title" or "accent")
        if on then c:fill(x - 2, 46, c:width(lab) + 4, 2, "accent") end
        x = x + c:width(lab) + 10
      end
      if last < #tabs then c:text(x, 30, ">", "accent") end
    end
    c:fill(4, 49, 504, 1, "dim")
    -- UX6: empty favourites/recents use the full pane; no empty side panel.
    if #rows > 0 then
      c:frame(2, 52, 310, 300, "frame")
      c:frame(316, 52, 194, 300, "frame")
    else
      c:frame(2, 52, 508, 300, "frame")
    end
    if #rows == 0 then
      local msg
      if #allChannels > 0 and #channels == 0 then msg = radio and "所有播放地址已隐藏。按 START → 设置 → 维护 恢复。" or "所有线路已隐藏。按 START → 设置 → 维护 恢复。"
      elseif gtotal == 0 then msg = "所有分组都已隐藏。按 START，在设置中重新显示。"
      elseif state.tab == "fav" then msg = radio and "还没有收藏。在电台上按 Y 即可收藏。" or "还没有收藏。在频道上按 Y 即可收藏。"
      elseif state.tab == "recent" then msg = radio and "还没有播放记录。听过的电台会出现在这里。" or "还没有播放记录。看过的频道会出现在这里。"
      else msg = radio and "这个分组没有电台。" or "这个分组没有频道。" end
      c:text(16, 68, fit(msg, 480), "dim")
      if Mascot and (state.tab == "fav" or state.tab == "recent") then
        local f = Mascot.frame("idle_cute", Util.uptime_ms())
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 512 - 16 - mw, 190, 4)
      end
    else
      local last = math.min(#rows, state.top + Config.SHOW - 1)
      for i = state.top, last do
        local r = rows[i]
        local y = 57 + (i - state.top) * 19
        local sel = (i == state.row)
        if sel then c:fill(3, y - 1, 308, 18, "focusBg") end
        local fg = sel and "focusFg" or "text"
        local value = ModernUI.row_value(r, radio)
        local vw = value ~= "" and (c:width(value) + 6) or 0
        local prefix = ""
        if state.lastKey and r.key == state.lastKey then prefix = prefix .. "► " end
        if lib.isFavorite(r.key) then prefix = prefix .. "♦ " end
        local tx = settings.show_numbers and 46 or 6
        local pw = c:width(prefix)
        local name = fit_name(ModernUI.display_name(r.name or r.key or ""), 306 - tx - vw - pw)
        if settings.show_numbers then
          local ns = tostring(i)
          c:text(38 - c:width(ns), y, ns, sel and "focusFg" or "dim")
        end
        if prefix ~= "" then c:text(tx, y, prefix, fg) end
        ModernUI.name_text(c, tx + pw, y, name, fg)
        if value ~= "" then c:text(306 - c:width(value), y, value, sel and "focusFg" or "accent") end
      end
      local r = rows[state.row]
      if r then
        local nameLines, cur = {}, {}
        for _, ch in ipairs(Util.utf8chars(ModernUI.display_name(r.name or r.key or ""))) do
          if #cur > 0 and ModernUI.name_width(c, table.concat(cur) .. ch) > 178 then
            nameLines[#nameLines + 1] = table.concat(cur); cur = {}
          end
          cur[#cur + 1] = ch
        end
        if #cur > 0 then nameLines[#nameLines + 1] = table.concat(cur) end
        if #nameLines == 0 then nameLines[1] = "" end
        if #nameLines > 4 then nameLines = { nameLines[1], nameLines[2], nameLines[3], fit_name(nameLines[4] .. "…", 178) } end
        local dy = 58
        for _, nl in ipairs(nameLines) do ModernUI.name_text(c, 324, dy, nl, "title"); dy = dy + 22 end
        dy = dy + 8
        local graw = r.group or "未分组"
        local gres = ModernUI.group_resolution(graw)
        if gres then
          c:text(324, dy, fit(ModernUI.display_group(graw), 176 - c:width(gres) - 6), "accent")
          c:text(508 - c:width(gres), dy, gres, "dim")
        else
          c:text(324, dy, fit(ModernUI.display_group(graw), 176), "accent")
        end
        dy = dy + 22
        local lineinfo = tostring(tonumber(r.count) or 1) .. (radio and " 个播放地址" or " 条线路")
        local gi = goodline_index(r)
        if gi then lineinfo = lineinfo .. "，优先第 " .. tostring(gi) .. (radio and " 个" or " 条") end
        c:text(324, dy, fit(lineinfo, 176), "text"); dy = dy + 22
        local rname = tostring(r.name or "")
        local geo, not24 = rname:find("[Geo-blocked]", 1, true) ~= nil, rname:find("[Not 24/7]", 1, true) ~= nil
        if geo then c:text(324, dy, "限地区", "danger"); dy = dy + 22 end
        if not24 then c:text(324, dy, "非全天播出", "text"); dy = dy + 22 end
        if lib.isFavorite(r.key) then c:text(324, dy, "已收藏", "accent"); dy = dy + 22 end
        if state.lastKey == r.key then c:text(324, dy, "上次播放", "accent"); dy = dy + 22 end
        if Mascot then
          local mw, mh = Mascot.size(settings.theme, "glide_up", 4, true)
          if dy <= 344 - mh - 6 then
            Mascot.bitmap(c, settings.theme, "glide_up", 504 - mw, 344 - mh, 4, true)
          end
        end
      end
    end
    c:fill(0, 364, 512, 20, "panel2")
    c:frame(0, 364, 512, 20, "frame")
    if state.toast then
      c:text(4, 367, fit(state.toast, 504), "warn")
    else
      local hint
      if #rows == 0 then
        local gt = ModernUI.group_tabs()
        if #gt > 0 then
          hint = "A 去看 " .. ModernUI.display_group(gt[1].label or gt[1].id) .. "  ←→ 分组  SELECT 全部分组  START 菜单"
        else hint = "←→ 分组  START 菜单" end
      else
        -- UX5: same hint set as modern, including L1/R1 翻页 and 全部分组.
        hint = radio and "A 收听 X 地址 Y 收藏 ←→ 分组 L1/R1 翻页 SELECT 全部分组 START 菜单"
          or "A 播放 X 线路 Y 收藏 ←→ 分组 L1/R1 翻页 SELECT 全部分组 START 菜单"
      end
      c:text(4, 367, fit(hint, 504), "text")
    end
    draw_bitmap_volume(c)
    capture_list_frame(c)
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end, function(e) return tostring(e) .. "\n" .. debug.traceback("", 2) end)
  if ok then
    env.on_bitmap_presented()
    return true
  end
  log("bitmap list render failed: " .. tostring(err))
  return false
end
local function draw_bitmap_modal()
  if not Bitmap then return false end
  local channels = env.get_channels()
  local hiddenLines = env.get_hidden_lines()
  local ok, err = xpcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    -- UX-D/UX-N: fit a channel name with the same font decision name_text()
    -- uses (all mono names use the 16 px Unifont face).
    local function fit_name(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and ModernUI.name_width(c, table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local function shell(title, hint, name_title, right)
      c:fill(4, 4, 504, 376, "panel")
      c:frame(4, 4, 504, 376, "frame")
      -- AUDIT-5 F1: optional right-aligned count (picker line count / hidden count).
      local titleMax = 490
      if right and right ~= "" then
        local rw = c:width(right)
        c:text(500 - rw, 8, right, "accent")
        titleMax = math.max(120, 490 - rw - 12)
      end
      -- UX-N: a picker title contains a channel name, so in mono it is drawn
      -- and fitted in the same 16 px Unifont face as every other channel name.
      if name_title then
        ModernUI.name_text(c, 12, 8, fit_name(title, titleMax), "title")
      else
        c:text(12, 8, fit(title, titleMax), "title")
      end
      c:fill(12, 28, 488, 1, "frame")
      c:fill(12, 356, 488, 1, "frame")
      c:text(12, 362, fit(hint, 488), "text")
    end
    local function button(x, y, w, label, focused)
      if focused then c:fill(x, y, w, 20, "focusBg") else c:fill(x, y, w, 20, "panel2") end
      c:frame(x, y, w, 20, focused and "focusBg" or "frame")
      c:text(x + math.floor((w - c:width(label)) / 2), y + 2, label, focused and "focusFg" or "text")
    end
    if state.search then
      local s = state.search
      if s.results then
        shell("搜索结果 — " .. fit(s.text ~= "" and s.text or "?", 60), "↑↓ 选择  A 播放  B 返回搜索  L1/R1 翻页")
        local n = #s.results; local show = 12
        local top = math.max(1, math.min(s.top or 1, math.max(1, n - show + 1)))
        local last = math.min(n, top + show - 1)
        for i = top, last do
          local r = s.results[i]
          local y = 38 + (i - top) * 24
          local sel = (i == s.index)
          if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
          local nlines = tonumber(r.count) or #(r.lines or {})
          -- UX-D: the count column ends at x=496: 8 px of right padding inside the
          -- 504 px content area (the selected row band ends at x=501), so the last
          -- glyph is never clipped white-on-white at the frame.  Names keep a 28 px gap.
          local val = fit(ModernUI.display_group(r.group or "未分组") .. " · " .. tostring(nlines) .. " 条", 120)
          local vw = c:width(val)
          local pref = (state.lastRow and r.key == state.lastRow.key and (r.group or "") == (state.lastRow.group or "")) and "► " or ""
          local pw = c:width(pref)
          local nm = fit_name(ModernUI.display_name(r.name or r.key or ""), math.max(60, 452 - vw - pw))
          if pref ~= "" then c:text(16, y, pref, sel and "focusFg" or "text") end
          ModernUI.name_text(c, 16 + pw, y, nm, sel and "focusFg" or "text")
          c:text(496 - vw, y, val, sel and "focusFg" or "accent")
        end
        if n == 0 then c:text(16, 44, "没有找到匹配的频道", "dim") end
      else
        shell("搜索频道", "A 输入  X 删除  SELECT 清空  START 查看  B 返回")
        local shown = s.text ~= "" and s.text or "输入英文或拼音：cctv5 / chongqing / cq"
        local chars = Util.utf8chars(shown)
        while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
        c:text(16, 38, table.concat(chars), s.text ~= "" and "text" or "dim")
        local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
        for r, row in ipairs(Config.SOURCE_KB_ROWS) do
          for col, key in ipairs(row) do
            local ch = s.shift and key:upper() or key
            local x = x0 + (col - 1) * (kw + gap)
            local y = gridY + (r - 1) * (kh + gap)
            local sel = (r == s.row and col == s.col)
            if sel then c:fill(x, y, kw, kh, "focusBg") else c:fill(x, y, kw, kh, "panel2") end
            c:frame(x, y, kw, kh, sel and "focusBg" or "frame")
            c:text(x + math.floor((kw - c:width(ch)) / 2), y + math.floor((kh - 16) / 2), ch, sel and "focusFg" or "text")
          end
        end
        local cnt = #Search.find_channels(s.text)
        local msg = s.text == "" and "支持英文、全拼和拼音首字母，空格和标点自动忽略"
          or (cnt > 0 and ("找到 " .. tostring(cnt) .. " 个频道 · START 查看") or "没有找到匹配的频道")
        c:text(16, 256, fit(msg, 480), cnt > 0 and "accent" or "dim")
        -- UX-I: the same pinyin help line the modern search view shows, under the count.
        local pinyinHint = "拼音可输入全拼、首字母或混合缩写（如 chongqing / cq / chongq）。"
        local hintW = c:width(pinyinHint)
        if hintW > 496 then pinyinHint = fit(pinyinHint, 496); hintW = c:width(pinyinHint) end
        c:text(math.max(8, math.floor((512 - hintW) / 2)), 282, pinyinHint, "dim")
      end
    elseif state.selfUpdate and state.selfUpdate.dialog then
      local su = state.selfUpdate
      local buttons = su.buttons or {}
      local suHint = (su.phase == "downloading") and "B 取消" or ((#buttons > 1) and "←→ 选择   A 确定   B 关闭" or "A 确定   B 关闭")
      shell(su.title or "应用更新", suHint)
      local ty = 44
      for _, raw in ipairs(su.lines or {}) do
        local cur = ""
        for _, ch in ipairs(Util.utf8chars(tostring(raw))) do
          if cur ~= "" and c:width(cur .. ch) > 480 then c:text(16, ty, cur, "text"); ty = ty + 22; cur = ch else cur = cur .. ch end
        end
        if cur ~= "" then c:text(16, ty, cur, "text"); ty = ty + 22 end
      end
      local by = math.max(90, ty + 8)
      if #buttons == 1 then
        button(16, by, 110, buttons[1], true)
      elseif #buttons >= 2 then
        button(30, by, 110, buttons[1], (su.index or 1) == 1)
        button(160, by, 110, buttons[2], (su.index or 1) == 2)
      end
    elseif state.confirm then
      local cf = state.confirm
      shell(cf.title or "确认", "←→ 选择   A 确定   B 取消")
      -- AUDIT-5 F1: wrap long confirmation text (and its last-line warning) over
      -- as many lines as it needs instead of truncating it to one bitmap line.
      local clines = {}
      if cf.text and cf.text ~= "" then
        local cur = ""
        for _, ch in ipairs(Util.utf8chars(cf.text)) do
          if cur ~= "" and c:width(cur .. ch) > 480 then clines[#clines + 1] = cur; cur = ch else cur = cur .. ch end
        end
        if cur ~= "" then clines[#clines + 1] = cur end
      end
      local ty = 44
      for _, line in ipairs(clines) do c:text(16, ty, line, "text"); ty = ty + 22 end
      -- Short confirmations keep the original button row at y=90.
      local by = (#clines > 1) and math.max(90, 44 + #clines * 22 + 8) or 90
      button(30, by, 110, cf.cancel_label or "取消", cf.index == 1)
      button(160, by, 110, cf.ok_label or "确定", cf.index == 2)
      if cf.kind == "quit" and Mascot then
        local f = Mascot.frame("perch_sleek", Util.uptime_ms())
        local mw = Mascot.size(settings.theme, f, 2)
        -- AUDIT-6 UX-Y: the title rule is at y=28 (1 px); y=24 put the rule
        -- through the tern.  Start 4 px below it: the sprite stays inside the shell.
        Mascot.bitmap(c, settings.theme, f, 500 - mw, 32, 2)
      end
    elseif state.fail then
      local f = state.fail
      shell(f.title or "播放失败", "←→ 选择   A 确定   B 返回列表")
      local fy = 40
      for _, line in ipairs(f.lines or { f.msg or "播放失败" }) do c:text(16, fy, fit(line, 480), "text"); fy = fy + 22 end
      if f.hint then c:text(16, fy + 6, fit(f.hint, 480), "dim") end
      button(16, 150, 110, "重新连接", f.index == 1)
      button(136, 150, 164, "播放下一个频道", f.index == 2)
      button(310, 150, 112, "返回列表", f.index == 3)
    elseif state.groups then
      local grp = state.groups
      local hs = Util.hidden_set(settings.hide_groups)
      shell("隐藏分组", "↑↓ 选择   A 隐藏/显示   B 返回")
      local n = #grp.list
      local top = grp.top or 1
      local last = math.min(n, top + 11)
      for i = top, last do
        local g = grp.list[i]
        local y = 38 + (i - top) * 24
        local sel = (i == grp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local mark = hs[g] and "已隐藏" or "显示中"
        c:text(16, y, fit(mark .. " " .. ModernUI.display_group(g), 480), sel and "focusFg" or (hs[g] and "dim" or "text"))
      end
      c:text(16, 330, string.format("已隐藏 %d / %d 组", Util.hidden_count(settings.hide_groups), n), "accent")
    elseif state.logView then
      local lv = state.logView
      local top = math.max(1, math.min(lv.top or 1, math.max(1, #lv.lines - Config.LOG_ROWS + 1)))
      local last = math.min(#lv.lines, top + Config.LOG_ROWS - 1)
      local sourceLabel = (lv.source == "launcher.log") and "启动器" or "应用"
      local toggleLabel = (lv.source == "launcher.log") and "应用日志" or "mpv 日志"
      shell("运行日志 · " .. sourceLabel .. "（最新在前）", "↑↓ 滚动 L1/R1 翻页 Y " .. toggleLabel .. " A 刷新 B 返回")
      local pal = { normal = "text", play = "title", ui = "accent", bench = "dim", warn = "warn", danger = "danger" }
      for i = top, last do
        local row = lv.lines[i]
        local y = 38 + (i - top) * 20
        if row.time ~= "" then c:text(8, y, row.time, "dim") end
        c:text(124, y, fit(row.msg, 380), pal[row.kind] or "text")
      end
      if #lv.lines == 0 then c:text(16, 44, "暂无运行日志", "dim") end
      c:text(16, 326, (#lv.lines == 0) and "共 0 行" or string.format("第 %d-%d 行 / 共 %d 行", top, last, #lv.lines), "accent")
    elseif state.hiddenLines then
      -- AUDIT-5 F1: restore screen, same shape as 隐藏分组.
      local hl = state.hiddenLines
      local radio = env.is_radio and env.is_radio() or false
      shell(radio and "已隐藏地址" or "已隐藏线路", "↑↓ 选择   A 恢复   B 返回", false, tostring(#hiddenLines) .. (radio and " 个" or " 条"))
      local n = #hiddenLines
      if n == 0 then c:text(16, 44, radio and "没有已隐藏的地址" or "没有已隐藏的线路", "dim")
      else
        local top = hl.top or 1
        local last = math.min(n, top + 11)
        for i = top, last do
          local y = 38 + (i - top) * 24
          local sel = (i == hl.index)
          if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
          c:text(16, y, fit(hidden_line_label(hiddenLines[i]), 480), sel and "focusFg" or "text")
        end
      end
    elseif state.settings then
      local sc = state.settings
      local tab = sc.tab or "play"
      if not SettingsKit.names[tab] then tab = "play"; sc.tab = tab end
      local rows = SettingsKit.rows(tab)
      if sc.index < 1 or sc.index > #rows then sc.index = 1 end
      local currow = rows[sc.index]
      local ahint = currow and currow.action and "A 确定" or (currow and Config.SETTINGS_TOGGLE_IDS[currow.id] and "A 切换" or nil)
      local shint = "↑↓ 选择  ←→ 修改  L1/R1 切换分类  " .. (ahint and (ahint .. "  ") or "") .. "B 返回"
      shell("设置", shint)
      local tx = 12
      for i, id in ipairs(SettingsKit.order) do
        local on = (id == tab)
        local label = SettingsKit.names[id]
        -- Raise the tab label 2 virtual px (glyph rows 30-45) and put the 2-row
        -- underline at y47-48: row 46 is a clear gap, same rule as group tabs.
        c:text(tx, 30, label, on and "title" or "accent")
        if on then c:fill(tx - 1, 47, c:width(label) + 2, 2, "accent") end
        tx = tx + c:width(label) + 12
      end
      -- The appearance tab has 11 rows with boot animation + scanlines.  At
      -- the old 27 px pitch the last row landed on descY=326 and the description
      -- was drawn over it; use a slightly tighter pitch above 10 rows so all
      -- rows and the description stay inside the 384 px canvas.
      local rowPitch = (#rows > 10) and 24 or 27
      for i, row in ipairs(rows) do
        local y = 56 + (i - 1) * rowPitch
        local sel = (i == sc.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        local muted = row.dim and not sel
        local label = row.label .. (row.dim and (row.note or "") or "")
        local val = sel and ("← " .. row.value .. " →") or row.value
        c:text(16, y, fit(label, 300), sel and "focusFg" or (muted and "dim" or "text"))
        c:text(500 - c:width(val), y, val, sel and "focusFg" or (muted and "dim" or "accent"))
      end
      local desc = state.settingsMsg or (rows[sc.index] and rows[sc.index].desc) or ""
      -- UX-M: with 10 play rows the selected band ends at y318, so keep the
      -- description a clear 7 px below it instead of sharing that last row.
      local descY = (#rows >= 10) and 326 or 318
      c:text(16, descY, fit(desc, 480), state.settingsMsg and "accent" or "dim")
    elseif state.sourceAdd then
      local ad = state.sourceAdd
      shell("添加节目源", "A 输入  X 删除  Y 大小写  SELECT 清空  START 确定  B 返回")
      local shown = ad.text ~= "" and ad.text or "（输入本地路径或 http(s) 链接）"
      local chars = Util.utf8chars(shown)
      while #chars > 1 and c:width(table.concat(chars)) > 470 do table.remove(chars, 1) end
      c:text(16, 38, table.concat(chars), ad.text ~= "" and "text" or "dim")
      local gridY, kw, kh, gap, x0 = 82, 46, 28, 4, 8
      for r, row in ipairs(Config.SOURCE_KB_ROWS) do
        for col, key in ipairs(row) do
          local ch = ad.shift and key:upper() or key
          local x = x0 + (col - 1) * (kw + gap)
          local y = gridY + (r - 1) * (kh + gap)
          local sel = (r == ad.row and col == ad.col)
          if sel then c:fill(x, y, kw, kh, "focusBg") else c:fill(x, y, kw, kh, "panel2") end
          c:frame(x, y, kw, kh, sel and "focusBg" or "frame")
          c:text(x + math.floor((kw - c:width(ch)) / 2), y + math.floor((kh - 16) / 2), ch, sel and "focusFg" or "text")
        end
      end
      if ad.msg and ad.msg ~= "" then
        c:text(16, 256, fit(ad.msg, 480), "accent")
      else
        c:text(16, 256, "本地 .m3u/.m3u8/.txt 路径，或 http(s):// 链接", "dim")
      end
      if ad.shift then c:text(504 - c:width("大写"), 256, "大写", "accent") end
      if ad.error and ad.error ~= "" then c:text(16, 284, fit(ad.error, 480), "warn") end
    elseif state.sourcePicker then
      local sp = state.sourcePicker
      local n = #sp.list
      shell("节目源   共 " .. tostring(n) .. " 个", "↑↓ 选择  A 使用  X 添加  SELECT 删除  Y 全部更新  L1/R1 翻页  B 返回")
      local show = 11
      local top = math.max(1, math.min(sp.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for i = top, last do
        local path = sp.list[i]
        local y = 42 + (i - top) * 24
        local sel = (i == sp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = ((path == Config.PLAYLIST) and "► " or "") .. fit(Util.basename(path), 260)
        c:text(16, y, fit(label, 478), sel and "focusFg" or "text")
      end
      if sp.msg and sp.msg ~= "" then c:text(16, 340, fit(sp.msg, 478), "warn") end
    elseif state.about then
      -- LAUNCH §2: four tabs (概览/系统/许可/致谢) + license viewer + QR.
      local About = env.About or require("about")
      local a = About.ensure(env)
      local info = About.info(env)
      local function wrapw(text, maxw)
        local out, cur = {}, {}
        for _, ch in ipairs(Util.utf8chars(tostring(text or ""))) do
          local test = table.concat(cur) .. ch
          if #cur > 0 and c:width(test) > maxw then out[#out + 1] = table.concat(cur); cur = { ch } else cur[#cur + 1] = ch end
        end
        if #cur > 0 then out[#out + 1] = table.concat(cur) end
        return out
      end
      if a.viewer then
        local v = a.viewer
        local n = #(v.lines or {})
        local show = 14
        local top = math.max(1, math.min(v.top or 1, math.max(1, n - show + 1)))
        v.top = top
        shell(v.title or "查看", "↑↓ 滚动   L1/R1 翻页   B 返回", false, tostring(n) .. " 行")
        for i = top, math.min(n, top + show - 1) do
          c:text(12, 36 + (i - top) * 20, fit((v.lines[i] or {}).msg or "", 488), "text")
        end
        if n == 0 then c:text(12, 40, "文件为空", "dim") end
        c:text(12, 332, string.format("第 %d-%d 行 / 共 %d 行", top, math.min(n, top + show - 1), n), "accent")
      else
        local tab = a.tab or "overview"
        local tabIndex = About.tab_index(tab)
        local labels = {}
        for i, t in ipairs(About.TABS) do labels[i] = t.label end
        local hint
        if tab == "overview" then
          -- AUDIT-7 U6: same hint set and order as modern's overview footer,
          -- with B last; Y 查看更新内容 appears only when whats_new has notes
          -- (same probe as modernview).  Five hints = 476 px, fits the 488 px
          -- shell content width without being trimmed.
          local ohints = { "A 检查新版本", "X 重播开机动画" }
          -- AUDIT-8 hygiene: cached once per About open (about.lua).
          if About.whats_new and type(About.whats_new(env)) == "table" then ohints[#ohints + 1] = "Y 查看更新内容" end
          ohints[#ohints + 1] = "L1/R1 切换"
          ohints[#ohints + 1] = "B 返回"
          hint = table.concat(ohints, "   ")
        elseif tab == "system" then hint = "Y 导出诊断信息   ↑↓ 滚动   L1/R1 切换标签   B 返回"
        elseif tab == "license" then hint = "X 许可证全文   " .. (About.is_full(env, info) and "Y SOURCE.txt   " or "") .. "L1/R1 切换标签   B 返回"
        else hint = "↑↓ 滚动   L1/R1 切换标签   B 返回" end
        shell("关于 Tern TV", hint, false, string.format("%d / %d", tabIndex, #About.TABS))
        local tx = 12
        for i, label in ipairs(labels) do
          local w = c:width(label)
          if i == tabIndex then c:fill(tx - 4, 32, w + 8, 22, "focusBg"); c:text(tx, 35, label, "focusFg") else c:text(tx, 35, label, "dim") end
          tx = tx + w + 18
        end
        local rows = About.rows(env, info)
        if tab == "overview" then
          local y = 64
          for _, row in ipairs(rows) do
            c:text(12, y, fit(row.label or "", 480), row.tone or "text")
            y = y + 24
          end
          if Mascot then
            local f = Mascot.frame("idle_sleek", Util.uptime_ms())
            local mw, mh = Mascot.size(settings.theme, f, 4)
            Mascot.bitmap(c, settings.theme, f, 500 - mw, 340 - mh, 4)
          end
          if a.msg and a.msg ~= "" then c:text(12, 334, fit(a.msg, 480), "accent") end
        elseif tab == "system" then
          local show, n = 11, #rows
          a.scroll = math.max(1, math.min(a.scroll or 1, math.max(1, n - show + 1)))
          for i = a.scroll, math.min(n, a.scroll + show - 1) do
            local r = rows[i]
            local y = 64 + (i - a.scroll) * 24
            c:text(12, y, fit(r.label or "", 66), "dim")
            c:text(88, y, fit(r.value or "", 404), "text")
          end
          if a.msg and a.msg ~= "" then c:text(12, 334, fit(a.msg, 480), "accent") end
        elseif tab == "license" then
          local y = 64
          for _, row in ipairs(rows) do
            for _, part in ipairs(wrapw(row.label or "", 326)) do
              c:text(12, y, part, row.tone or "text")
              y = y + 20
            end
          end
          local qr, runs = About.qr_runs()
          if qr and runs then
            local q = qr.quiet or 4
            local nmod = qr.modules or #qr.rows
            local s = qr.module_px or 4
            local total = (nmod + q * 2) * s
            local qx, qy = 500 - total, 150
            c:fill_hex(qx, qy, total, total, "FFFFFF")
            for _, run in ipairs(runs) do c:fill_hex(qx + (q + run.col) * s, qy + (q + run.row) * s, run.len * s, s, "000000") end
            local cap = "扫码打开仓库"
            c:text(qx + math.floor((total - c:width(cap)) / 2), qy + total + 4, cap, "dim")
          end
          if a.msg and a.msg ~= "" then c:text(12, 334, fit(a.msg, 480), "accent") end
        else
          -- AUDIT-6 UX-X: two-line credit rows (name · licence at y, dimmed
          -- version/file at y+16).  A 34 px pitch fits 8 rows above the hint rule.
          local show = (About.credit_show and About.credit_show(settings.theme)) or 8
          local n = #rows
          a.scroll = math.max(1, math.min(a.scroll or 1, math.max(1, n - show + 1)))
          local function efit(s, maxw)
            s = tostring(s or "")
            if c:width(s) <= maxw then return s end
            local cs = Util.utf8chars(s)
            while #cs > 0 and c:width(table.concat(cs) .. "…") > maxw do table.remove(cs) end
            return table.concat(cs) .. "…"
          end
          for i = a.scroll, math.min(n, a.scroll + show - 1) do
            local r = rows[i]
            local y = 64 + (i - a.scroll) * 34
            local title = efit(r.label or "", 486)
            if About.credit_line then title = About.credit_line(r, 486, function(s) return c:width(s) end, efit) end
            c:text(12, y, title, r.tone or "text")
            if r.sub and r.sub ~= "" then c:text(12, y + 16, efit(r.sub, 486), "dim") end
          end
        end
      end
    elseif state.menu then
      shell("Tern TV 菜单", "↑↓ 选择   A 确定   B 返回")
      local items = Config.MENU_ITEMS
      local show_badge = state.selfUpdate and (state.selfUpdate.phase == "available" or state.selfUpdate.phase == "ready")
      for i, label in ipairs(items) do
        local y = 44 + (i - 1) * 34
        local sel = (i == state.menu.index)
        if sel then c:fill(10, y - 2, 492, 22, "focusBg") end
        local shown = (show_badge and label == "设置") and (label .. " ●") or label
        c:text(28, y, shown, sel and "focusFg" or "text")
      end
    elseif state.tabPicker then
      local tp = state.tabPicker
      local gtabs = ModernUI.group_tabs()
      local counts = ModernUI.group_counts()
      shell("全部分组   " .. tostring(#gtabs) .. " 组", "↑↓ 选择  L1/R1 翻页  A 打开  B 返回")
      local show = 12
      local top = math.max(1, math.min(tp.top or 1, math.max(1, #gtabs - show + 1)))
      local last = math.min(#gtabs, top + show - 1)
      for i = top, last do
        local t = gtabs[i]
        local y = 38 + (i - top) * 24
        local sel = (i == tp.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local label = ((t.id == state.tab) and "► " or "") .. fit(ModernUI.display_group(t.label or t.id), 300)
        local val = tostring(counts[t.id] or 0) .. " 个"
        c:text(16, y, fit(label, 380), sel and "focusFg" or "text")
        c:text(504 - c:width(val), y, val, sel and "focusFg" or "accent")
      end
    elseif state.picker then
      local pr = state.picker.row
      local lc = state.lineCheck
      local radio = env.is_radio and env.is_radio() or false
      local phint = radio and "↑↓ 选择  A 收听此地址  Y 测速  SELECT 隐藏地址  B 返回  L1/R1 翻页"
        or "↑↓ 选择  A 播放  Y 测线  SELECT 隐藏线路  B 返回  L1/R1 翻页"
      if lc and lc.row == pr and lc.busy then phint = (radio and "测速 " or "测线 ") .. tostring(lc.done) .. "/" .. tostring(lc.total) .. " " .. phint end
      shell((radio and "播放地址 — " or "线路选择 — ") .. ModernUI.display_name(pr.name or ""), phint, true, picker_line_title(pr))
      local gi = goodline_index(pr)
      local fastest = LineCheck.fastest_line_index(pr)
      local order = LineCheck.line_order(pr)
      local n = #pr.lines
      local show = 12
      local top = math.max(1, math.min(state.picker.top or 1, math.max(1, n - show + 1)))
      local last = math.min(n, top + show - 1)
      for d = top, last do
        local i = order[d]
        local ci = pr.lines[i]
        local ch = channels[ci]
        local y = 38 + (d - top) * 24
        local sel = (d == state.picker.index)
        if sel then c:fill(10, y - 2, 492, 20, "focusBg") end
        local host = LineCheck.url_host(ch and ch.url or "")
        local tm = LineCheck.time_text(ch and ch.url)
        local prefix = ((gi == i) and "► " or "") .. (radio and "地址 " or "线路 ") .. tostring(i) .. (tm ~= "" and (" · " .. tm) or "") .. ((i == fastest) and " · 最快" or "")
        local gap = "    "
        local text = prefix .. gap .. fit(host, math.max(40, 480 - c:width(prefix .. gap)))
        c:text(16, y, fit(text, 480), sel and "focusFg" or "text")
      end
      -- AUDIT-5 F1: the hide toast sits under the 12 visible rows.
      if state.toast then c:text(16, 330, fit(tostring(state.toast), 480), "warn") end
    else
      error("draw_bitmap_modal called without a modal state")
    end
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end, function(e) return tostring(e) .. "\n" .. debug.traceback("", 2) end)
  if ok then
    env.on_bitmap_presented()
    return true
  end
  log("bitmap modal render failed: " .. tostring(err))
  return false
end

local function draw_bitmap_splash()
  if not Bitmap then return false end
  local tabs = env.get_tabs()
  local allChannels = env.get_all_channels()
  local channels = env.get_channels()
  local allRows = env.get_rows()
  local sourceName = env.get_source_name()
  local ok, err = pcall(function()
    local c = Bitmap.new(settings.theme, { scanlines = settings.scanlines })
    local function fit(s, maxw)
      local cs = Util.utf8chars(tostring(s or ""))
      while #cs > 0 and c:width(table.concat(cs)) > maxw do table.remove(cs) end
      return table.concat(cs)
    end
    local started = state.splashStarted or Util.uptime_ms()
    local ms = tonumber(state.splashMs) or 1000
    local elapsed = math.max(0, Util.uptime_ms() - started)
    local detail = settings.splash_detail and true or false -- Lua: 0 is truthy; use a real boolean
    local rowsNow = currentRows()
    local sel = rowsNow[state.row]
    local selname = sel and ModernUI.display_name(sel.name or sel.key or "") or "-"
    local tlabel = state.tab or ""
    for _, t in ipairs(tabs) do if t.id == state.tab then tlabel = t.label or t.id; break end end
    tlabel = ModernUI.display_group(tlabel)
    local resumeText
    if #allChannels == 0 then resumeText = "等待添加节目源"
    elseif #channels == 0 then resumeText = "所有线路已隐藏"
    elseif settings.start_mode == "first" then resumeText = "从第一个频道开始"
    elseif settings.start_mode == "auto" then resumeText = "自动播放 · " .. selname
    else resumeText = (tlabel ~= "" and (tlabel .. " · ") or "") .. selname end
    local checks = {
      { "读取设置", Config.THEME_NAMES[settings.theme] or tostring(settings.theme) },
      { "读取节目源", sourceName or "?" },
      { "载入频道", (#channels > 0) and string.format("%d 个 · %d 行", #channels, #allRows) or ((#allChannels > 0) and "所有线路已隐藏" or (state.loadError or "还没有节目源")) },
      { "恢复频道", resumeText },
    }
    -- UX-E: everything the checklist names is already loaded before the first
    -- frame is drawn.  Do not simulate a staged progress on a timer: all four
    -- checks are complete from the first frame and the configured duration is
    -- branding time only.
    local stage = #checks + 1
    local headline = "准备就绪"
    local remain = math.max(0, math.ceil((ms - elapsed) / 1000))
    local foot = (ms > 0) and string.format("按任意键立即进入 · %d 秒", remain) or "按任意键立即进入"
    -- Pixel frame + header, same chrome as the list/settings screens.
    c:frame(0, 0, 512, 384, "frame")
    c:fill(4, 4, 504, 24, "panel2")
    c:frame(4, 4, 504, 24, "frame")
    c:text(10, 8, "Tern TV", "title")
    local tag = (stage > #checks) and "准备就绪" or "启动中"
    c:text(508 - c:width(tag), 8, tag, "accent")
    local t = "Tern TV"
    local footY
    if detail then
      -- Brand block at the top, then the real (already completed) boot checklist.
      -- UX-P: no always-100% progress bar; the four ticks, real loaded values
      -- and the 按任意键立即进入 footer carry the state.
      -- AUDIT-5 UX-V: with the bar gone the footer follows the checklist card
      -- and the whole card sits centred vertically (58 px above and below on the
      -- 384 px canvas), so no empty band remains between checklist and footer.
      local brandY = 96
      c:text(math.floor((512 - c:width(t)) / 2), brandY, t, "title")
      c:fill(160, brandY + 22, 192, 1, "dim")
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 4)
        Mascot.bitmap(c, settings.theme, f, 504 - mw, brandY - 10, 4)
      end
      c:text(math.floor((512 - c:width(headline)) / 2), brandY + 34, fit(headline, 480), "accent")
      local px, py, pw, ph = 24, brandY + 60, 464, 140
      footY = py + ph + 14
      c:fill(px, py, pw, ph, "panel")
      c:frame(px, py, pw, ph, "frame")
      for i, row in ipairs(checks) do
        local y = py + 12 + (i - 1) * 30
        local label, val = row[1], fit(row[2], 300)
        local vx = px + pw - 14 - c:width(val)
        if i < stage or stage > #checks then
          c:fill(px + 14, y + 5, 6, 6, "accent")
          c:text(px + 28, y, label, "text")
          c:text(vx, y, val, "accent")
        elseif i == stage then
          c:text(px + 12, y, "►", "title")
          c:text(px + 28, y, label, "title")
          c:text(vx, y, val, "title")
        else
          c:frame(px + 14, y + 5, 6, 6, "dim")
          c:text(px + 28, y, label, "dim")
          c:text(vx, y, val, "dim")
        end
      end
    else
      -- Splash detail off: the original compact brand card, but with the new
      -- duration and ready-state wording.
      -- AUDIT-5 UX-V: centre the compact card too, with the footer directly
      -- under the source line (14 px gap) instead of floating at the bottom.
      local topY = 99
      if Mascot then
        local f = Mascot.frame("idle_sleek", elapsed)
        local mw = Mascot.size(settings.theme, f, 5)
        Mascot.bitmap(c, settings.theme, f, math.floor((512 - mw) / 2), topY, 5)
      end
      c:text(math.floor((512 - c:width(t)) / 2), topY + 98, t, "title")
      c:fill(160, topY + 124, 192, 1, "dim")
      local sub = (stage > #checks) and "准备就绪" or headline
      c:text(math.floor((512 - c:width(sub)) / 2), topY + 140, fit(sub, 480), "text")
      local s = string.format("源: %s   %d 个频道   %d 行", sourceName, #channels, #allRows)
      if c:width(s) > 480 then s = string.format("源: %s   %d 个频道", sourceName, #channels) end
      c:text(math.floor((512 - c:width(s)) / 2), topY + 168, fit(s, 480), "accent")
      footY = topY + 198
    end
    c:text(math.floor((512 - c:width(foot)) / 2), footY, foot, "dim")
    local pok, perr = c:present(Config.BITMAP_RAW, Config.BITMAP_ID)
    if not pok then error(perr or "present failed") end
  end)
  if ok then env.on_bitmap_presented(); return true end
  log("bitmap splash render failed: " .. tostring(err)); return false
end

  return {
    draw_bitmap_volume = draw_bitmap_volume,
    draw_bitmap_list = draw_bitmap_list,
    draw_bitmap_modal = draw_bitmap_modal,
    draw_bitmap_splash = draw_bitmap_splash,
  }
end

return M
