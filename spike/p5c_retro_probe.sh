#!/bin/sh
H=/tmp/tern_retro
K=/tmp/keyinject.py
P=/storage/roms/TV/guovin2.m3u
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"
shot() { timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y "$H/$1.png" 2>&1; ls -l "$H/$1.png" 2>/dev/null | awk '{print "SHOT",$9,$5}'; }
start_mpv() { tag=$1; theme=$2; scan=$3; splash=$4; ms=$5; pl=$6; printf 'theme=%s\nscanlines=%s\nsplash=%s\n' "$theme" "$scan" "$splash" > $H/settings.txt; TERN_PLAYLIST="$pl" TERN_SPLASH_MS="$ms" $M --script=$H/src/tv.lua >$H/$tag.log 2>&1 & sleep 4; }
exit_menu() { python3 $K q; sleep 0.5; python3 $K down down down down; sleep 0.4; python3 $K c; sleep 0.5; python3 $K right; sleep 0.3; python3 $K c; sleep 3; }
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1; rm -f $H/*.png $H/*.log $H/tern.log
# 1 mono off
start_mpv mono_off mono 0 0 550 $P; shot mono_off_list; exit_menu
# 2 mono scanlines on
start_mpv mono_scan mono 1 0 550 $P; shot mono_scan_list; exit_menu
# 3 dos: toggle scanlines ON and splash OFF via real settings keys
start_mpv dos_toggle dos386 0 1 550 $P; shot dos_before_list
python3 $K q; sleep 0.5; python3 $K down down; sleep 0.4; python3 $K c; sleep 0.6; shot dos_settings_initial
python3 $K down down down down down; sleep 0.4; python3 $K right; sleep 0.5; python3 $K down; sleep 0.4; python3 $K right; sleep 0.5; shot dos_settings_toggled
echo === settings-after-toggle; cat $H/settings.txt
python3 $K x; sleep 0.4; python3 $K x; sleep 0.5; shot dos_scan_on_list; exit_menu
# 4 splash capture with extended splash duration
printf 'theme=dos386\nscanlines=0\nsplash=1\n' > $H/settings.txt
TERN_PLAYLIST=$P TERN_SPLASH_MS=5000 $M --script=$H/src/tv.lua >$H/dos_splash.log 2>&1 & sleep 1.6; shot dos_splash; sleep 4.4; shot dos_after_splash; exit_menu
# 5 fallback fixture in mono
start_mpv fallback mono 0 0 550 $H/fallback_test.m3u; shot fallback_list; exit_menu
# 6 modern settings 9 items
start_mpv modern_settings modern 0 0 550 $P; python3 $K q; sleep 0.5; python3 $K down down; sleep 0.4; python3 $K c; sleep 0.6; shot modern_settings_9; python3 $K x; sleep 0.4; python3 $K x; sleep 0.4; exit_menu
echo === fallback-log; grep -E 'fallback glyph|bitmap .*failed|Lua error' $H/*.log | tail -8
echo === all-errors; grep -cE 'Lua error|Lua syntax|Traceback' $H/*.log; echo === tail-log; tail -4 $H/tern.log
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
