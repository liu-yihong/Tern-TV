local W, H = 1024, 768
local rows = {
  'CCTV-1', 'CCTV-2', 'CCTV-3', 'CCTV-4', 'CCTV-5', 'CCTV-5+', 'CCTV-6', 'CCTV-7',
  'CCTV-8', 'CCTV-9', 'CCTV-10', 'CCTV-11', 'CCTV-12', 'CCTV-13', 'CCTV-14', 'CCTV-15',
  'CCTV-16', 'CCTV-17',
}
local parts = {}
parts[#parts+1] = [[{\an7\pos(40,24)\fs32\c&HFFFFFF&\b1}Tern TV  —  Phase 0 空闲列表]]
parts[#parts+1] = [[{\an7\pos(40,72)\fs24\c&H9CD7FF&}源: guovin2    标签: ♦收藏  最近  央视频道  卫视频道   19 个频道]]
for i, name in ipairs(rows) do
  local y = 118 + (i - 1) * 29
  if i == 1 then
    parts[#parts+1] = string.format([[{\an7\pos(36,%d)\fs25\c&H000000&\b1\1c&H00D7FF&}  %d   %s   ◂ 已选中的一行 Test]], y, i, name)
  else
    parts[#parts+1] = string.format([[{\an7\pos(36,%d)\fs25\c&HFFFFFF&}%3d   %s]], y, i, name)
  end
end
parts[#parts+1] = [[{\an7\pos(40,700)\fs24\c&HCCCCCC&}↑↓ 选择   A 播放   B 返回   ←→ 切换分组   L1/R1 翻页   START 菜单]]
parts[#parts+1] = [[{\an7\pos(40,740)\fs20\c&H888888&}S1: idle window + ASS overlay + 中文 via FONTCONFIG_FILE]]
local ov = mp.create_osd_overlay('ass-events')
ov.res_x = W; ov.res_y = H; ov.z = 10
ov.data = table.concat(parts, [[\N]])
local ok, err = pcall(function() ov:update() end)
local f = io.open('/tmp/tern_s1_state.txt','w'); if f then f:write('update_ok=' .. tostring(ok) .. ' err=' .. tostring(err) .. '\n'); f:close() end
mp.add_timeout(14, function() mp.command('quit') end)
