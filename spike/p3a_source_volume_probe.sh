#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2d
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=modern\n' > /tmp/tern2d/settings.txt
rm -f /tmp/tern2d/tern.log /tmp/tern2d/mpv_*.log /tmp/tern2d/s3a_*.png /tmp/tern2d/.cache_*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2d/src/tv.lua --msg-level=all=info >/tmp/tern2d/mpv1.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py q; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2d/s3a_menu.png 2>&1; ls -l /tmp/tern2d/s3a_menu.png
python3 /tmp/keyinject.py down c; sleep 1.2
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2d/s3a_after_refresh.png 2>&1
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 1.0
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2d/s3a_live.png 2>&1
echo === settings after live; cat /tmp/tern2d/settings.txt
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === log1; tail -10 /tmp/tern2d/tern.log
# relaunch: saved source live must win over TERN_PLAYLIST=guovin2
rm -f /tmp/tern2d/mpv2.log
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2d/src/tv.lua --msg-level=all=info >/tmp/tern2d/mpv2.log 2>&1 &
sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2d/s3a_restored.png 2>&1; ls -l /tmp/tern2d/s3a_restored.png
python3 /tmp/keyinject.py b; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2d/s3a_volume85.png 2>&1
echo === after volume; grep -E '^(volume|source|theme)=' /tmp/tern2d/settings.txt
python3 /tmp/keyinject.py v; sleep 0.3; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === log2; tail -8 /tmp/tern2d/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern2d/mpv1.log /tmp/tern2d/mpv2.log | head -12
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
