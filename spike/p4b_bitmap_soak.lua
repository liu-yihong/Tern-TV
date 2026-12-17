-- Tern TV Phase 4b bitmap soak: 360 full 1024x768 overlay-add frames using one canvas.
local HOME = os.getenv("TERN_HOME") or "/tmp/tern_reg"
package.path = HOME .. "/src/?.lua;" .. package.path
local B = require("bitmap")
local function rss()
  local f=io.open("/proc/self/status","r"); if not f then return 0 end
  local s=f:read("*a"); f:close()
  return tonumber(s:match("VmRSS:%s*(%d+)")) or 0
end
local c = B.new("dos386")
local names={"CCTV-1","CCTV-2","CCTV-3","CCTV-4","CCTV-5","CCTV-6","CCTV-7","CCTV-8","CCTV-9","CCTV-10","CCTV-11","CCTV-12","CCTV-13","CCTV-14","CCTV-15"}
local function frame(k)
  c:clear()
  c:fill(0,0,512,26,"panel2"); c:frame(0,0,512,26,"frame")
  c:text(4,5,"Tern TV","title"); c:text(70,5,"源: guovin2  633 个频道  301 行","text")
  c:fill(4,49,504,1,"dim"); c:frame(2,52,310,300,"frame"); c:frame(316,52,194,300,"frame")
  for i=1,15 do c:text(46,57+(i-1)*19,string.format("%d  %s",i,names[i]),"text") end
  c:text(324,58,string.format("第 %d 帧 CCTV-1",k),"title")
  c:text(324,86,"分组: 央视频道","text"); c:text(324,108,"线路: 5 条","text")
  c:text(324,162,"首选线路: 第 1 / 5 条","accent"); c:text(324,184,"按 A 播放","dim")
  c:fill(0,364,512,20,"panel2"); c:frame(0,364,512,20,"frame")
  c:text(4,367,"↑↓ 选择   A 播放   X 线路   Y 收藏   ←→ 分组   START 菜单","text")
  local ok, err = c:present("/tmp/tern_soak.raw", 57)
  if not ok then error(err) end
end
local t0=os.clock()
for i=1,60 do frame(i) end
collectgarbage(); collectgarbage()
local r1=rss(); local l1=collectgarbage("count")
for i=61,360 do frame(i) end
collectgarbage(); collectgarbage()
local r2=rss(); local l2=collectgarbage("count")
local el=os.clock()-t0
local f=assert(io.open("/tmp/tern_soak_result.txt","w"))
f:write(string.format("frames=360 wall=%.2f rss_warm_kb=%d rss_after_kb=%d delta_kb=%d lua_warm_kb=%.0f lua_after_kb=%.0f\n",el,r1,r2,r2-r1,l1,l2))
f:close()
mp.msg.info(string.format("soak done %.2f rss %d -> %d",el,r1,r2))
mp.add_timeout(0.5, function() mp.command("quit") end)
