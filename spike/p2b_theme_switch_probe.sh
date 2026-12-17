#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2b
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=modern\n' > /tmp/tern2b/settings.txt
rm -f /tmp/tern2b/tern.log /tmp/tern2b/mpv_switch.log /tmp/tern2b/sw_*.png /tmp/tern2b/.cache_guovin2*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2b/src/tv.lua --msg-level=all=info >/tmp/tern2b/mpv_switch.log 2>&1 &
sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/sw_modern.png 2>&1
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right; sleep 0.7
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/sw_settings_dos.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/sw_list_bitmap.png 2>&1
echo === settings; cat /tmp/tern2b/settings.txt
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap list render failed' /tmp/tern2b/mpv_switch.log | head -8
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
