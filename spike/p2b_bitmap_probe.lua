-- Tern TV Phase 2b probe: draw a fixed-grid bitmap screen and present via overlay-add.
local HOME = os.getenv("TERN_HOME") or "/tmp/tern2b"
package.path = HOME .. "/src/?.lua;" .. package.path
local B = require("bitmap")
local theme = os.getenv("P2B_THEME") or "dos386"
local ST = "/tmp/tern2b_state.txt"
local function mark(s) local f = io.open(ST, "a"); if f then f:write(s .. "\n"); f:close() end end
local c

local function draw()
  local t0 = os.clock()
  c = B.new(theme)
  local P = c.pal
  -- top title strip
  c:fill(0, 0, 512, 22, "panel2")
  c:frame(0, 0, 512, 22, "frame")
  c:text(4, 3, "Tern TV — 位图终端", "title")
  c:text(360, 3, theme, "accent")
  -- subtitle / tabs
  c:text(4, 25, "源: guovin2   633 个频道   301 行", "text")
  c:text(4, 42, "★收藏   最近   央视频道   央视付费频道   卫视频道  ›", "accent")
  -- list frame (64 cols x 24 rows layout at 2x)
  c:frame(2, 60, 310, 300, "frame")
  local names = { "CCTV-1", "CCTV-2", "CCTV-3", "CCTV-4", "CCTV-5", "CCTV-5+", "CCTV-6", "CCTV-7", "CCTV-8", "CCTV-9", "CCTV-10", "CCTV-11", "CCTV-12", "CCTV-13", "CCTV-14" }
  for i, n in ipairs(names) do
    local y = 65 + (i - 1) * 19
    if i == 1 then
      c:fill(3, y - 1, 308, 18, "focusBg")
      c:text(6, y, string.format("%2d  %s", i, n), "focusFg")
      c:text(260, y, "►5", "focusFg")
      c:text(284, y, "有用", "focusFg")
    else
      c:text(6, y, string.format("%2d  %s", i, n), "text")
      if i <= 13 then c:text(260, y, "►5", "accent") else c:text(260, y, "►4", "accent") end
      if i == 4 then c:text(284, y, "●", "warn") end
    end
  end
  -- detail panel
  c:frame(316, 60, 194, 300, "frame")
  c:text(324, 68, "CCTV-1", "title")
  c:text(324, 100, "分组: 央视频道", "text")
  c:text(324, 122, "线路: 5 条", "text")
  c:text(324, 144, "序号: 1 / 19", "text")
  c:fill(324, 180, 178, 1, "dim")
  c:text(324, 190, "第 1 / 5 条线路", "accent")
  c:text(324, 212, "按 A 播放", "dim")
  -- footer strip
  c:fill(0, 368, 512, 16, "panel2")
  c:frame(0, 364, 512, 20, "frame")
  c:text(4, 368, "↑↓ 选择   A 播放   X 线路   Y 收藏   ←→ 分组   START 菜单", "text")
  local ok, err = c:present(HOME .. "/frame.raw", 57)
  local dt = os.clock() - t0
  mark(string.format("draw theme=%s ok=%s err=%s clock=%.3f", theme, tostring(ok), tostring(err), dt))
  mp.msg.info("bitmap draw " .. tostring(ok) .. " " .. tostring(err) .. " clock=" .. string.format("%.3f", dt))
end

local function run()
  draw()
  mark("drawn")
  mp.add_timeout(14, function() mark("quit"); mp.command("quit") end)
end

mp.add_timeout(0.7, run)
