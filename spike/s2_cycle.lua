-- Tern TV Phase 0 / S2: idle ASS overlay → loadfile playback → stop → idle overlay, same mpv process.
local W, H = 1024, 768
local STATE = '/tmp/tern_s2_state.txt'
local function mark(s)
  local f = io.open(STATE, 'a'); if f then f:write(string.format('%s %s\n', os.date('%H:%M:%S'), s)); f:close() end
end
local ov = mp.create_osd_overlay('ass-events')
ov.res_x = W; ov.res_y = H; ov.z = 10
local IDLE = [[{\an7\pos(40,30)\fs32\c&HFFFFFF&\b1}Tern TV — Phase 0 / S2]]
 .. [[\N{\an7\pos(40,86)\fs26\c&H9CD7FF&}IDLE  list overlay before playback]]
 .. [[\N{\an7\pos(40,150)\fs28\c&HFFFFFF&}1  CCTV-1      ►5]]
 .. [[\N{\an7\pos(40,190)\fs28\c&HFFFFFF&}2  CCTV-2      ►5]]
 .. [[\N{\an7\pos(40,230)\fs28\c&HFFFFFF&}3  CCTV-3      ►5]]
 .. [[\N{\an7\pos(40,700)\fs24\c&HCCCCCC&}A 播放   B 返回   ←→ 分组   START 菜单]]
local function show_idle(tag)
  ov.data = IDLE .. [[\N{\an7\pos(40,740)\fs20\c&H888888&}]] .. tag
  local ok, err = pcall(function() ov:update() end)
  mark('overlay ' .. tag .. ' ok=' .. tostring(ok) .. ' ' .. tostring(err))
end
show_idle('before')
mark('idle-active-before=' .. tostring(mp.get_property_native('idle-active')))
local function start_play()
  local f = io.open('/tmp/tern_s2_url.txt', 'r'); local url = f and f:read('*l') or ''; if f then f:close() end
  mark('loadfile ' .. url)
  ov.data = [[{\an7\pos(40,30)\fs32\c&HFFFFFF&}Loadfile requested — expecting video now]]
  pcall(function() ov:update() end)
  mp.commandv('loadfile', url, 'replace')
end
mp.register_event('file-loaded', function() mark('EVENT file-loaded') end)
mp.register_event('video-reconfig', function() mark('EVENT video-reconfig') end)
mp.register_event('end-file', function(e) mark('EVENT end-file reason=' .. tostring(e.reason) .. ' error=' .. tostring(e.error or '')) end)
mp.add_timeout(5.0, start_play)
mp.add_timeout(12.0, function() mark('command stop'); mp.command('stop') end)
mp.add_timeout(14.5, function() show_idle('after-stop'); mark('idle-active-after=' .. tostring(mp.get_property_native('idle-active'))) end)
mp.add_timeout(19.0, function() mark('quit'); mp.command('quit') end)
