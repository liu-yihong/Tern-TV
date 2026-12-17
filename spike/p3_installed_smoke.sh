#!/bin/sh
systemctl stop emustation; sleep 1
rm -f /tmp/p3_installed_list.png
setsid bash '/storage/roms/ports_scripts/tern-tv.sh' >/tmp/p3_installed_out.log 2>&1 &
sleep 8
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/p3_installed_list.png 2>&1; ls -l /tmp/p3_installed_list.png
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === tail; tail -4 /storage/roms/ports/tern-tv/launcher.log
ps w | grep -E '[m]pv|[g]ptokeyb' || echo no-player-gptk
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
