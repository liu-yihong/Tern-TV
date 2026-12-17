#!/bin/sh
K=/tmp/keyinject.py
systemctl stop emustation; sleep 1; for p in $(ps w | grep "tern-tv.sh" | grep -v grep | awk '{print $1}'); do kill -9 $p 2>/dev/null; done; killall -9 mpv gptokeyb 2>/dev/null; sleep 1
rm -f /storage/roms/ports/tern-tv/launcher.log
nohup sh /storage/roms/ports_scripts/tern-tv.sh >/dev/null 2>&1 & sleep 5
echo ===header; head -8 /storage/roms/ports/tern-tv/launcher.log; echo ===gptokeyb; grep -E "gptokeyb (started|exited)" /storage/roms/ports/tern-tv/launcher.log | tail -4; echo ===proc; ps w | grep gptokeyb | grep -v grep
echo ===limits; GP=$(grep -o "gptokeyb started pid=[0-9]*" /storage/roms/ports/tern-tv/launcher.log | tail -1 | cut -d= -f2); grep -i "core file" /proc/$GP/limits; echo gpid=$GP; kill -9 $GP; sleep 2; echo ===afterkill; grep -E "gptokeyb (started|exited)" /storage/roms/ports/tern-tv/launcher.log | tail -4; ps w | grep -E "tern-tv.sh|gptokeyb|/usr/bin/mpv" | grep -v grep
echo ===exit; python3 $K q >/dev/null; sleep 0.5; python3 $K down down down down >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 0.5; python3 $K right >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 2.5
ps w | grep -E "tern-tv.sh|gptokeyb|/usr/bin/mpv" | grep -v grep || echo no-tern-procs
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
