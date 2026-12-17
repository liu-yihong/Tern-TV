local STATE = '/tmp/tern_s5b_state.txt'
local function mark(s) local f = io.open(STATE, 'a'); if f then f:write(os.date('%H:%M:%S') .. ' ' .. s .. '\n'); f:close() end end
mark('start')
mp.register_event('start-file', function() mark('EVENT start-file') end)
mp.register_event('file-loaded', function() mark('EVENT file-loaded') end)
mp.register_event('end-file', function(e) mark('EVENT end-file reason=' .. tostring(e.reason) .. ' error=' .. tostring(e.error or '')) end)
mp.add_timeout(25.0, function()
  local vp = mp.get_property_native('video-params'); local ap = mp.get_property_native('audio-params')
  mark('t25 idle=' .. tostring(mp.get_property_native('idle-active')) .. ' video-params=' .. tostring(vp ~= nil) .. ' audio-params=' .. tostring(ap ~= nil))
  mp.command('quit')
end)
