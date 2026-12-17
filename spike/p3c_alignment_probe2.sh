#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2g
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=modern\n' > /tmp/tern2g/settings.txt
rm -f /tmp/tern2g/tern.log /tmp/tern2g/mpv*.log /tmp/tern2g/align_*.png /tmp/tern2g/.cache_* /tmp/tern2g/resume.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2g/src/tv.lua --msg-level=all=info >/tmp/tern2g/mpv1.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py right right; sleep 0.5; python3 /tmp/keyinject.py r r r r r r; sleep 0.5; python3 /tmp/keyinject.py down down down down down down down down; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2g/align_modern_99.png 2>&1; ls -l /tmp/tern2g/align_modern_99.png
python3 /tmp/keyinject.py down; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2g/align_modern_100.png 2>&1
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
printf 'theme=dos386\n' > /tmp/tern2g/settings.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2g/src/tv.lua --msg-level=all=info >/tmp/tern2g/mpv2.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py right right; sleep 0.5; python3 /tmp/keyinject.py r r r r r r; sleep 0.5; python3 /tmp/keyinject.py down down down down down down down down; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2g/align_dos_99.png 2>&1
python3 /tmp/keyinject.py down; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2g/align_dos_100.png 2>&1; ls -l /tmp/tern2g/align_dos_100.png
echo === log; tail -3 /tmp/tern2g/tern.log
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern2g/mpv1.log /tmp/tern2g/mpv2.log | head -8
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 2
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
