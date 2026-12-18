-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV channel search: pinyin/English matcher over all visible rows, the
-- on-screen keyboard state machine and last-query persistence (UX-A).
-- Extracted from tv.lua (AUDIT-4 R2).  Loadable on its own: require("search");
-- the caller hands in the shared context via .new(env).
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}

  -- Channel search across all visible groups (English or pinyin; see src/pinyin.lua).
  function api.find_channels(query)
    local q = tostring(query or "")
    if q:match("^%s*$") then return {} end
    if not state.pinyin then
      local ok, mod = pcall(require, "pinyin")
      if not ok then log("search: pinyin module unavailable: " .. tostring(mod)); return {} end
      state.pinyin = mod
    end
    local P = state.pinyin
    local matches = {}
    for i, row in ipairs(env.get_rows()) do
      local score = P.match(row.name or row.key or "", q)
      if score > 0 then matches[#matches + 1] = { row = row, score = score, order = i } end
    end
    table.sort(matches, function(a, b)
      if a.score ~= b.score then return a.score > b.score end
      return a.order < b.order
    end)
    local out = {}
    for i, m in ipairs(matches) do out[i] = m.row end
    return out
  end

  -- UX-A: the last search query is remembered across closing/reopening search
  -- and app restarts (a small file in HOME; queries are keyboard letters only).
  function api.load_last()
    local f = io.open(state.searchLastPath, "r")
    if not f then return end
    local raw = (f:read("*a") or ""):gsub("[%r%n]", ""); f:close()
    if #raw > 0 and #raw <= 40 then state.searchLast = raw end
  end

  -- UX-A: open search with the last query prefilled; when one exists, show its
  -- results immediately (B returns to the keyboard to edit it).  A fresh query
  -- still opens on the keyboard exactly as before.
  function api.open()
    local q = state.searchLast or ""
    local s = { text = q, row = 1, col = 1, shift = false, index = 1, top = 1, results = nil }
    if q ~= "" then s.results = api.find_channels(q) end
    state.search = s
    log("search open" .. (q ~= "" and (" (last query " .. q .. ")") or ""))
    env.render()
  end

  function api.remember(q)
    q = tostring(q or ""):gsub("[%r%n]", "")
    if q == "" then return end
    state.searchLast = q
    Util.write_atomic(state.searchLastPath, q .. "\n")
  end

  function api.forget()
    if (state.searchLast or "") == "" then return end
    state.searchLast = ""
    Util.write_atomic(state.searchLastPath, "")
  end

  function api.key(k)
    local s = state.search
    if not s then return end
    if s.results then
      local n = #s.results
      local show = (settings.theme == "modern") and 13 or 12
      local function keep_visible()
        local top = math.max(1, math.min(s.top or 1, math.max(1, n - show + 1)))
        if s.index < top then top = s.index end
        if s.index > top + show - 1 then top = s.index - show + 1 end
        s.top = math.max(1, math.min(top, math.max(1, n - show + 1)))
      end
      if k == "UP" then s.index = math.max(1, s.index - 1); keep_visible(); env.render()
      elseif k == "DOWN" then s.index = math.min(math.max(1, n), s.index + 1); keep_visible(); env.render()
      elseif k == "l" then s.index = math.max(1, s.index - show); keep_visible(); env.render()
      elseif k == "r" then s.index = math.min(math.max(1, n), s.index + show); keep_visible(); env.render()
      elseif k == "c" or k == "ENTER" then
        local row = s.results[s.index]
        if row then
          api.remember(s.text)
          state.search = nil
          state.playList = s.results; state.playListIndex = s.index
          for _, t in ipairs(env.get_tabs()) do if t.id == (row.group or "") then state.tab = t.id; break end end
          env.overlays.arm_play_help()
          env.play_row(row, s.index, true)
        end
      elseif k == "x" or k == "q" or k == "z" then
        s.results = nil; s.index = 1; s.top = 1; env.render()
      end
      return
    end
    if k == "UP" then s.row = ((s.row - 2) % #Config.SOURCE_KB_ROWS) + 1; env.render()
    elseif k == "DOWN" then s.row = (s.row % #Config.SOURCE_KB_ROWS) + 1; env.render()
    elseif k == "LEFT" then s.col = ((s.col - 2) % 10) + 1; env.render()
    elseif k == "RIGHT" then s.col = (s.col % 10) + 1; env.render()
    elseif k == "f" then s.shift = not s.shift; env.render()
    elseif k == "p" then
      local cs = Util.utf8chars(s.text or ""); table.remove(cs); s.text = table.concat(cs); env.render()
    elseif k == "z" then s.text = ""; env.render()
    elseif k == "x" then
      -- UX-A: closing the keyboard remembers what was typed (or forgets an
      -- explicitly cleared query) so reopening search can prefill it.
      if (s.text or "") ~= "" then api.remember(s.text) else api.forget() end
      state.search = nil; env.render()
    elseif k == "q" then
      s.results = api.find_channels(s.text)
      s.index = 1; s.top = 1
      api.remember(s.text)
      log("search: " .. tostring(s.text) .. " -> " .. tostring(#s.results) .. " channels")
      env.render()
    elseif k == "c" or k == "ENTER" then
      local ch = Config.SOURCE_KB_ROWS[s.row][s.col]
      if s.shift then ch = ch:upper() end
      if #(s.text or "") < 40 then s.text = (s.text or "") .. ch end
      env.render()
    end
  end

  return api
end

return M
