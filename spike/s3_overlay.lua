-- Tern TV Phase 0 / S3: overlay-add BGRA raw bitmap on vo=sdl (idle window).
local STATE = '/tmp/tern_s3_state.txt'
local function mark(s) local f = io.open(STATE, 'a'); if f then f:write(s .. '\n'); f:close() end end
mark('start')
mp.add_timeout(1.0, function()
  local ok, r1, r2 = pcall(mp.commandv, 'overlay-add', 42, 100, 100, '/tmp/tern_s3_overlay.raw', 0, 'bgra', 320, 96, 1280)
  mark('overlay-add ok=' .. tostring(ok) .. ' r1=' .. tostring(r1) .. ' r2=' .. tostring(r2))
end)
mp.add_timeout(9.0, function()
  local ok, r1, r2 = pcall(mp.commandv, 'overlay-remove', 42)
  mark('overlay-remove ok=' .. tostring(ok) .. ' r1=' .. tostring(r1) .. ' r2=' .. tostring(r2))
end)
mp.add_timeout(12.0, function() mark('quit'); mp.command('quit') end)
