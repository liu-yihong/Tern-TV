-- SPDX-License-Identifier: GPL-3.0-or-later
-- AUDIT-5 S3: off-device test harness interface for tv.lua.
--
-- tv.lua is a single Lua chunk and keeps its state, renderers and helpers as
-- locals.  The Python regression harness (tests/lua_harness.py) needs to read
-- and drive those locals, so tv.lua registers a table here once at boot.
-- Only tests require() this module; nothing in the UI reads it and it creates
-- no global.  Tests get the table with require("testapi").get().
local M = {}
local api = nil

function M.register(t) api = t end
function M.get() return api end

return M
