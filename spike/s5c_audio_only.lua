local STATE = '/tmp/tern_s5c_state.txt'
local function mark(s) local f = io.open(STATE, 'a'); if f then f:write(s .. '\n'); f:close() end end
mark('start')
mp.register_event('file-loaded', function() mark('EVENT file-loaded') end)
mp.register_event('end-file', function(e) mark('EVENT end-file reason=' .. tostring(e.reason) .. ' error=' .. tostring(e.error or '')) end)
mp.add_timeout(0.2, function() mp.commandv('loadfile', '/tmp/tern_s5_audio.m4a', 'replace') end)
mp.add_timeout(2.5, function()
  local vp = mp.get_property_native('video-params'); local ap = mp.get_property_native('audio-params')
  mark('t2.5 idle=' .. tostring(mp.get_property_native('idle-active')) .. ' video-params=' .. tostring(vp ~= nil) .. ' audio-params=' .. tostring(ap ~= nil))
  mp.command('quit')
end)
