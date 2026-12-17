#!/bin/sh
H=/tmp/tern_retro; K=/tmp/keyinject.py; P=/storage/roms/TV/guovin2.m3u
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"
shot() { timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y "$H/$1.png" 2>&1; ls -l "$H/$1.png" | awk '{print "SHOT",$9,$5}'; }
launch() { tag=$1; printf 'theme=%s\nscanlines=%s\nsplash=%s\n' "$2" "$3" "$4" > $H/settings.txt; TERN_PLAYLIST="$5" $M --script=$H/src/tv.lua >$H/$tag.log 2>&1 & sleep 4; }
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
launch dos_scanfix dos386 1 0 $P; shot dos_scan_on_fixed; killall -9 mpv; sleep 1
launch mono_scanfix mono 1 0 $P; shot mono_scan_on_fixed; killall -9 mpv; sleep 1
launch dos_msg dos386 1 0 $P; python3 $K q; sleep 0.5; python3 $K down down; sleep 0.4; python3 $K c; sleep 0.6; python3 $K down down down down down; sleep 0.4; python3 $K right; sleep 0.5; python3 $K down; sleep 0.4; python3 $K right; sleep 0.5; shot dos_settings_msg; killall -9 mpv; sleep 1
launch fallbackfix mono 0 0 $H/fallback_test.m3u; shot fallback_fixed; grep -h 'fallback glyph' $H/fallbackfix.log | head -2; killall -9 mpv; sleep 1
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
