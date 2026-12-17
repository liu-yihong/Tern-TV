local STATE = '/tmp/tern_s7soak_state.txt'
local function mark(s) local f = io.open(STATE, 'a'); if f then f:write(os.date('%H:%M:%S') .. ' ' .. s .. '\n'); f:close() end end
local url = 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv1hd'
local cyc = 0
local function nextload()
  if cyc >= 5 then mark('all-done'); mp.command('quit'); return end
  cyc = cyc + 1
  mark('cycle ' .. cyc .. ' loadfile')
  mp.commandv('loadfile', url, 'replace')
end
mp.register_event('file-loaded', function()
  mark('cycle ' .. cyc .. ' file-loaded')
  mp.add_timeout(2.0, function() mark('cycle ' .. cyc .. ' stop'); mp.command('stop') end)
end)
mp.register_event('end-file', function(e)
  mark('cycle ' .. cyc .. ' end-file reason=' .. tostring(e.reason))
  mp.add_timeout(0.6, nextload)
end)
mp.add_timeout(1.0, nextload)
mp.add_timeout(50.0, function() mark('watchdog-quit'); mp.command('quit') end)