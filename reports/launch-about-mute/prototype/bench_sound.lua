-- SPDX-License-Identifier: GPL-3.0-or-later
package.path = (arg[1] or "../../src") .. "/?.lua;" .. package.path  -- run: luajit bench_sound.lua <dir with bootsound.lua>
local M = require("bootsound")
local clock = os.clock
for _, th in ipairs({ "dos386", "amber", "green", "mono", "modern" }) do
  for _, sp in ipairs({ "fast", "standard", "retro" }) do
    local t0 = clock(); local ms = M.render(th, sp, "/tmp/lua_" .. th .. "_" .. sp .. ".wav")
    io.write(string.format("%-7s %-8s %4d ms audio  %5.1f ms to render\n", th, sp, ms, (clock() - t0) * 1000))
  end
end
