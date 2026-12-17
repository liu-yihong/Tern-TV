local ov=mp.create_osd_overlay('ass-events'); ov.res_x=1024; ov.res_y=768; ov.z=10
local lines={}
lines[#lines+1]=[[{\an7\pos(36,40)\fs25\c&HFFFFFF&}←→ 分组   ←→ 修改   ←→ 分组   ←→ 修改]]
lines[#lines+1]=[[{\an7\pos(36,120)\fs25\c&HFFFFFF&}←→{\fnUnifont} ←→ 分组   ←→ 修改   ←→ 分组   ←→ 修改]]
lines[#lines+1]=[[{\an7\pos(36,200)\fs25\c&HFFFFFF&}{\fnUnifont}←→{\fnLiberation Sans} 分组   ←→ 修改   ←→ 分组   ←→ 修改]]
lines[#lines+1]=[[{\an7\pos(36,280)\fs25\c&HFFFFFF&}{\fnDroid Sans Fallback}←→ 分组   ←→ 修改   ←→ 分组   ←→ 修改]]
ov.data=table.concat(lines,'\n'); local o,e=pcall(function() ov:update() end); mp.msg.info(tostring(o)..' '..tostring(e))
mp.add_timeout(9, function() mp.command('quit') end)
