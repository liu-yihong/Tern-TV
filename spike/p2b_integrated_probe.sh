#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2b
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=dos386\n' > /tmp/tern2b/settings.txt
rm -f /tmp/tern2b/tern.log /tmp/tern2b/mpv_int.log /tmp/tern2b/int_*.png
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2b/src/tv.lua --msg-level=all=info >/tmp/tern2b/mpv_int.log 2>&1 & PID=$!
sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/int_list.png 2>&1; ls -l /tmp/tern2b/int_list.png
python3 /tmp/keyinject.py down; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/int_down.png 2>&1
python3 /tmp/keyinject.py p; sleep 0.7
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/int_picker.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.6
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === logtail; tail -8 /tmp/tern2b/tern.log 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap list render failed' /tmp/tern2b/mpv_int.log | head -12
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
