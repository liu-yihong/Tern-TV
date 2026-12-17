#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2h
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=modern\n' > /tmp/tern2h/settings.txt
rm -f /tmp/tern2h/tern.log /tmp/tern2h/mpv*.log /tmp/tern2h/d_*.png /tmp/tern2h/.cache_*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2h/src/tv.lua --msg-level=all=info >/tmp/tern2h/mpv1.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down c; sleep 0.6; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py right; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2h/d_settings_linemode.png 2>&1; ls -l /tmp/tern2h/d_settings_linemode.png
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py x; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2h/d_list_line.png 2>&1
echo === settings; grep -E '^(row_mode|theme)=' /tmp/tern2h/settings.txt
python3 /tmp/keyinject.py down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2h/d_line_playing.png 2>&1
python3 /tmp/keyinject.py x; sleep 1.5; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down c; sleep 0.6; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py right; sleep 0.6
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py x; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2h/d_list_channel.png 2>&1
echo === settings after back; grep -E '^row_mode=' /tmp/tern2h/settings.txt
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === logtail; tail -8 /tmp/tern2h/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern2h/mpv1.log | head -10
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
