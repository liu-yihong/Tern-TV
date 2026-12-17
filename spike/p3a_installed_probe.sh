#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
setsid bash '/storage/roms/ports_scripts/tern-tv.sh' >/tmp/p3a_installed_out.log 2>&1 &
sleep 8
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 1.2
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/p3a_installed_after_refresh.png 2>&1; ls -l /tmp/p3a_installed_after_refresh.png
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === settings; cat /storage/roms/ports/tern-tv/settings.txt 2>/dev/null
echo === log; tail -8 /storage/roms/ports/tern-tv/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap' /storage/roms/ports/tern-tv/launcher.log | tail -8
ps w | grep -E '[m]pv|[g]ptokeyb' || echo no-player-gptk
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
