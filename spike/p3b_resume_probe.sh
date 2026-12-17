#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2f
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=modern\n' > /tmp/tern2f/settings.txt
rm -f /tmp/tern2f/tern.log /tmp/tern2f/resume.txt /tmp/tern2f/mpv*.log /tmp/tern2f/r3b_*.png /tmp/tern2f/.cache_*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2f/src/tv.lua --msg-level=all=info >/tmp/tern2f/mpv1.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 6
python3 /tmp/keyinject.py x; sleep 1.5; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === resume file; cat /tmp/tern2f/resume.txt 2>/dev/null
echo === log1; tail -12 /tmp/tern2f/tern.log
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2f/src/tv.lua --msg-level=all=info >/tmp/tern2f/mpv2.log 2>&1 &
sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2f/r3b_resumed.png 2>&1; ls -l /tmp/tern2f/r3b_resumed.png
echo === log2; tail -6 /tmp/tern2f/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback|resume' /tmp/tern2f/mpv1.log /tmp/tern2f/mpv2.log | head -12
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
