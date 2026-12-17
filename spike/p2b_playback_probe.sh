#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2b
export TERN_PLAYLIST=/tmp/tern2b/test_fail.m3u
printf 'theme=dos386\n' > /tmp/tern2b/settings.txt
rm -f /tmp/tern2b/tern.log /tmp/tern2b/mpv_play.log /tmp/tern2b/play_*.png /tmp/tern2b/.cache_test_fail*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2b/src/tv.lua --msg-level=all=info >/tmp/tern2b/mpv_play.log 2>&1 &
sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/play_list.png 2>&1
python3 /tmp/keyinject.py c; sleep 6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/play_playing.png 2>&1
python3 /tmp/keyinject.py x; sleep 2
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/play_after_stop.png 2>&1; ls -l /tmp/tern2b/play_after_stop.png
echo === log; tail -14 /tmp/tern2b/tern.log 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap list render failed' /tmp/tern2b/mpv_play.log | head -10
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
