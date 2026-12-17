-- Tern TV Phase 0 / S4: keyboard events reach mpv Lua key bindings on the idle window (uinput keyboard).
local STATE = '/tmp/tern_s4_state.txt'
local function mark(s)
  local f = io.open(STATE, 'a'); if f then f:write(s .. '\n'); f:close() end
end
mark('ready')
local keys = {'UP','DOWN','LEFT','RIGHT','c','x','q','f','p','ENTER','ESC'}
for _, k in ipairs(keys) do
  mp.add_forced_key_binding(k, 'tern_test_' .. k, function() mark('KEY ' .. k) end)
end
mp.add_timeout(14, function() mp.command('quit') end)
