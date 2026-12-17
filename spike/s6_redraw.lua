local W, H = 1024, 768
local STATE = '/tmp/tern_s6_state.txt'
local rows = {'CCTV-1','CCTV-2','CCTV-3','CCTV-4','CCTV-5','CCTV-5+','CCTV-6','CCTV-7','CCTV-8','CCTV-9','CCTV-10','CCTV-11','CCTV-12','CCTV-13','CCTV-14','CCTV-15','CCTV-16','CCTV-17'}
local function mark(s) local f = io.open(STATE, 'a'); if f then f:write(s .. '\n'); f:close() end end
local ov = mp.create_osd_overlay('ass-events'); ov.res_x = W; ov.res_y = H; ov.z = 10
local function data_for(idx)
  local p = {}
  p[#p+1] = [[{\an7\pos(40,24)\fs32\c&HFFFFFF&\b1}Tern TV — S6 ASS redraw cost test]]
  p[#p+1] = [[{\an7\pos(40,70)\fs24\c&H9CD7FF&}源: guovin2    19 个频道    update #]] .. tostring(idx)
  for i, name in ipairs(rows) do
    local y = 110 + (i - 1) * 29
    local sel = (i == ((idx - 1) % #rows) + 1)
    if sel then p[#p+1] = string.format([[{\an7\pos(36,%d)\fs25\c&H000000&\b1\1c&H00D7FF&}  %d   %s   ◂ selected]], y, i, name)
    else p[#p+1] = string.format([[{\an7\pos(36,%d)\fs25\c&HFFFFFF&}%3d   %s]], y, i, name) end
  end
  p[#p+1] = [[{\an7\pos(40,700)\fs24\c&HCCCCCC&}↑↓ 选择   A 播放   B 返回   ←→ 切换分组   START 菜单]]
  return table.concat(p, [[\N]])
end
local n = 0; local running = false; local t_wall0, t_cpu0
local function show(i)
  ov.data = data_for(i)
  local ok, err = pcall(function() ov:update() end)
  if not ok then mark('update-error ' .. tostring(err)) end
end
show(1)
mark('start')
mp.add_timeout(4.0, function()
  running = true; t_wall0 = mp.get_time(); t_cpu0 = os.clock(); mark('loop-start')
  mp.add_periodic_timer(0.05, function()
    if not running then return end
    n = n + 1; show(n + 1)
  end)
end)
mp.add_timeout(9.0, function()
  running = false
  mark(string.format('loop-stop updates=%d wall=%.3f cpu=%.3f', n, mp.get_time() - t_wall0, os.clock() - t_cpu0))
end)
mp.add_timeout(11.0, function() mark('quit'); mp.command('quit') end)
