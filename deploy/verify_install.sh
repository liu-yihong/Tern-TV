#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
systemctl stop emustation; sleep 1
bash -n /storage/roms/ports_scripts/tern-tv.sh && echo LAUNCHER_SYNTAX_OK
bash -n /storage/roms/ports/tern-tv/run.sh && echo RUN_SYNTAX_OK
sh -n /storage/roms/ports/tern-tv/selfupdate.sh && echo SELFUPDATE_SYNTAX_OK
cd /storage/roms/ports/tern-tv/src && lua -e 'local f,e=loadfile("tv.lua"); print(f and "TV_SCRIPT_SYNTAX_OK" or e)'
rm -f /tmp/tern_install_*.png /storage/roms/ports/tern-tv/tern.log /storage/roms/ports/tern-tv/launcher.log
setsid bash '/storage/roms/ports_scripts/tern-tv.sh' >/tmp/tern_install_stdout.log 2>&1 &
sleep 8
timeout 20 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_install_list.png 2>&1; ls -l /tmp/tern_install_list.png
python3 /tmp/keyinject.py down; sleep 0.5
python3 /tmp/keyinject.py q; sleep 0.6; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 4
echo === launcher; tail -12 /storage/roms/ports/tern-tv/launcher.log 2>/dev/null
echo === ternlog; tail -8 /storage/roms/ports/tern-tv/tern.log 2>/dev/null
ps w | grep -E '[m]pv|[g]ptokeyb' || echo no-player-gptk
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
