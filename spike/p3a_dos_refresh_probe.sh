#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2e
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=dos386\n' > /tmp/tern2e/settings.txt
rm -f /tmp/tern2e/tern.log /tmp/tern2e/mpv.log /tmp/tern2e/dos3a_*.png /tmp/tern2e/.cache_guovin2*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2e/src/tv.lua --msg-level=all=info >/tmp/tern2e/mpv.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py q; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2e/dos3a_menu.png 2>&1
python3 /tmp/keyinject.py down c; sleep 1.2
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2e/dos3a_after_refresh.png 2>&1; ls -l /tmp/tern2e/dos3a_after_refresh.png
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 2
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap' /tmp/tern2e/mpv.log | head -8
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
