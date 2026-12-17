#!/bin/sh
systemctl stop emustation; sleep 1
python3 /tmp/keyinject.py --help >/dev/null 2>&1 || true
setsid bash '/storage/roms/ports_scripts/tern-tv.sh' >/tmp/p2b2_installed_out.log 2>&1 &
sleep 8
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right; sleep 0.6
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/p2b2_installed_dos_list.png 2>&1; ls -l /tmp/p2b2_installed_dos_list.png
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right right right right; sleep 0.7
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.6
echo === settings; head -2 /storage/roms/ports/tern-tv/settings.txt 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap .* failed' /storage/roms/ports/tern-tv/launcher.log | tail -6
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
ps w | grep -E '[m]pv|[g]ptokeyb' || echo no-player-gptk
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
