#!/bin/sh
systemctl stop emustation; sleep 1
rm -f /tmp/p2b_installed_*.png
setsid bash '/storage/roms/ports_scripts/tern-tv.sh' >/tmp/p2b_installed_out.log 2>&1 &
sleep 8
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right; sleep 0.8
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/p2b_installed_dos.png 2>&1; ls -l /tmp/p2b_installed_dos.png
# switch back to modern via settings: q menu -> down 1 -> settings; right x4
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right right right right; sleep 0.8
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.6
echo === settings; cat /storage/roms/ports/tern-tv/settings.txt 2>/dev/null
echo === tail; tail -6 /storage/roms/ports/tern-tv/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap list render failed' /storage/roms/ports/tern-tv/launcher.log | tail -10
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
ps w | grep -E '[m]pv|[g]ptokeyb' || echo no-player-gptk
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
