-- SPDX-License-Identifier: GPL-3.0-or-later
-- Modern (ASS) boot/quit/simple-splash drawing. Pure line builders: bootanim
-- owns the overlay (ov.data/update) and timing; this module only makes ASS lines.
local M = {}

function M.new(env)
  env = env or {}
  local U = env.U or require('ui')
  local Mascot = env.Mascot
  if Mascot == nil then local ok, m = pcall(require, 'mascot'); if ok then Mascot = m end end
  local T = U.T
  local api = {}
  local function title(out, text, size, y, colour, bold)
    U.text(out, 512, y, text, size or 44, colour or T.text, 5, bold ~= false)
  end
  function api.boot_lines(ctx, t)
    local out = {}
    local x = ctx or {}
    U.rect(out, 0, 0, 1024, 768, T.canvas)
    local mw, mh = 0, 0
    local f = 'sleek'
    if Mascot then f = Mascot.frame('loader', t); mw, mh = Mascot.size('modern', f, 4) end
    local u = math.max(0, math.min(1, (t or 0) / 900))
    local ease = 1 - (1 - u) * (1 - u)
    local tx = math.floor(-mw + (512 - mw / 2 + mw) * ease)
    local ty = 212 + math.floor(18 * (1 - ease))
    if Mascot then Mascot.ass(out, 'modern', f, tx, ty, 4) end
    if t >= 800 then
      title(out, 'Tern TV', 46, 430 + math.floor(8 * (1 - math.min(1, (t - 800) / 400))), T.text, true)
      U.rect(out, 432, 468, 160, 2, T.line)
    end
    if t >= 1000 then
      local line = '正在读取设置…'
      if t >= 1400 then line = '已载入 ' .. tostring(x.channels or '') .. ' 个频道 · ' .. tostring(x.sources or '') .. ' 个节目源' end
      if t >= 1900 then
        if x.resume and x.resume ~= '' then line = '正在连接 ' .. tostring(x.resume) .. '…'
        else line = '准备就绪' end
      end
      local p = math.max(0, math.min(1, (t - 1000) / 1800))
      U.rect(out, 412, 498, 200, 3, T.line)
      U.rect(out, 412, 498, math.max(4, math.floor(200 * p)), 3, T.accent)
      title(out, U.fit(line, 26, 760), 26, 548, T.dim, false)
    end
    if t >= 2600 then title(out, '准备就绪', 26, 600, T.accent, false) end
    return out
  end

  function api.quit_lines(ctx, t)
    local out = {}
    local x = ctx or {}
    U.rect(out, 0, 0, 1024, 768, T.canvas)
    local u = math.max(0, math.min(1, (t or 0) / 1000))
    if Mascot then
      local f = Mascot.frame('loader', t or 0)
      local mw, mh = Mascot.size('modern', f, 4)
      local mx = math.floor(420 + 560 * u)
      local my = math.floor(300 - 200 * u)
      Mascot.ass(out, 'modern', f, mx, my, 4)
    end
    title(out, tostring(x.bye or '晚安'), 46, 430, T.text, true)
    title(out, 'Tern TV', 26, 492, T.dim, false)
    return out
  end

  function api.simple_lines(ctx, t, remain)
    local out = {}
    local x = ctx or {}
    U.rect(out, 0, 0, 1024, 768, T.canvas)
    title(out, 'Tern TV', 46, 130, T.accent, true)
    U.rect(out, 400, 166, 224, 2, T.line)
    local rows = {
      { '读取设置', tostring(x.version or '') .. ' (' .. tostring(x.build or '') .. ')' },
      { '读取节目源', tostring(x.source_name or x.source or '?') },
      { '载入频道', tostring(x.channels or 0) .. ' 个' },
      { '恢复频道', tostring(x.resume or '') },
    }
    local y = 220
    U.box(out, 112, y - 22, 800, 232, T.panel, T.line)
    for i, r in ipairs(rows) do
      U.text(out, 140, y + (i - 1) * 48, r[1], 30, T.text, 4, false)
      U.text(out, 884, y + (i - 1) * 48, U.fit(r[2], 28, 520), 28, T.accent, 6, false)
    end
    local foot = (tonumber(x.splash_ms) or 0) > 0 and ('按任意键立即进入 · ' .. tostring(remain or 0) .. ' 秒') or '按任意键立即进入'
    title(out, foot, 26, 500, T.dim, false)
    return out
  end
  return api
end

return M
