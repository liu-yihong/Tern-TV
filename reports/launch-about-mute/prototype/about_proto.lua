-- SPDX-License-Identifier: GPL-3.0-or-later
package.path = "./src/?.lua;../src/?.lua;../../src/?.lua;" .. package.path
local ffi, bit = require("ffi"), require("bit")
local Bitmap, Mascot = require("bitmap"), require("mascot")
local VW, VH = 512, 384
local qrfile = os.getenv("TERN_QR_TXT") or "/tmp/boot/qr.txt"
local qr = {}; for l in io.lines(qrfile) do qr[#qr + 1] = l end

local function shell(c, tab)
  c:frame(0, 0, 512, 384, "frame"); c:fill(4, 4, 504, 24, "panel2"); c:frame(4, 4, 504, 24, "frame")
  c:text(10, 8, "关于 Tern TV", "title")
  local tabs = { "概览", "系统", "许可", "致谢" }
  local x = 508
  for i = #tabs, 1, -1 do
    local w = c:width(tabs[i]) + 12; x = x - w - 4
    if tabs[i] == tab then c:fill(x, 6, w, 20, "focusBg"); c:text(x + 6, 8, tabs[i], "focusFg") else c:text(x + 6, 8, tabs[i], "dim") end
  end
  c:fill(4, 356, 504, 1, "frame")
end
local function qrdraw(c, x, y, s)
  local n = #qr
  c:fill_hex(x, y, (n + 4) * s, (n + 4) * s, "FFFFFF")
  for r = 1, n do for k = 1, n do if qr[r]:sub(k, k) == "X" then c:fill_hex(x + (k + 1) * s, y + (r + 1) * s, s, s, "000000") end end end
end

local function licence(c)
  shell(c, "许可")
  local y = 40
  local L = {
    { "Tern TV 2026.12.19 (uiux18) · 完整版", "accent" },
    { "Copyright (C) 2026 liu-yihong 及贡献者", "text" },
    { "", "text" },
    { "本程序是自由软件：你可以依据 GNU 通用公共", "text" },
    { "许可证第 3 版或（按你的选择）任何更高版本", "text" },
    { "重新发布和修改它。本程序不提供任何担保。", "text" },
    { "", "text" },
    { "源代码  github.com/liu-yihong/Tern-TV", "accent" },
    { "字形 SIL OFL 1.1 · 拼音数据 MIT", "dim" },
    { "", "text" },
    { "节目源来自第三方公开列表。", "dim" },
    { "Tern TV 不提供、不托管任何直播内容。", "dim" },
  }
  for _, l in ipairs(L) do c:text(14, y, l[1], l[2]); y = y + 24 end
  qrdraw(c, 512 - 14 - 33 * 4, 196, 4)
  c:text(512 - 14 - 33 * 4 + 6, 334, "扫码打开仓库", "dim")
  c:text(10, 362, "L1/R1 切换  X 许可证全文  A 检查新版本  B 返回", "dim")
end

local function system(c)
  shell(c, "系统")
  local rows = {
    { "设备", "XIFAN NGP45HT · RK3562" },
    { "固件", "EmuELEC 4.7 · Linux 5.10" },
    { "内存", "1.4 GB 可用 / 2.0 GB" },
    { "存储", "/storage/roms exFAT · 41.2 GB 可用" },
    { "电量", "76% · 未充电" },
    { "网络", "wlan0 已连接" },
    { "播放器", "mpv 0.42 (硬件解码包) · rkmpp-copy" },
    { "组件", "FFmpeg 7.1 · LuaJIT 2.1" },
    { "手柄", "PortMaster gptokeyb" },
    { "程序", "app/b · uiux18 · 硬件解码包 cf9950a4" },
    { "数据", "/storage/roms/ports/tern-tv" },
    { "运行", "已运行 1 小时 12 分 · 今日观看 48 分" },
  }
  local y = 40
  for _, r in ipairs(rows) do
    c:text(14, y, r[1], "dim"); c:text(86, y, r[2], "text"); y = y + 24
  end
  c:text(10, 362, "L1/R1 切换  Y 导出诊断信息  B 返回", "dim")
end

local function dump(c, path) local f = io.open(path, "wb"); f:write(ffi.string(c.pix, VW * VH * 4)); f:close() end
local c = Bitmap.new("dos386", {}); licence(c); dump(c, "about_lic.raw")
c = Bitmap.new("dos386", {}); system(c); dump(c, "about_sys.raw")
print("ok")
