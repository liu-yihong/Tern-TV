#!/bin/sh
H=/tmp/tern_retro; K=/tmp/keyinject.py; P=/storage/roms/TV/guovin2.m3u
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
printf 'theme=dos386\nscanlines=0\nsplash=0\n' > $H/settings.txt
TERN_PLAYLIST=$P $M --script=$H/src/tv.lua >$H/toggle.log 2>&1 & sleep 4
python3 $K q; sleep 0.5; python3 $K down down; sleep 0.4; python3 $K c; sleep 0.6; python3 $K down down down down down; sleep 0.4; python3 $K right; sleep 0.6
echo ===after-toggle; cat $H/settings.txt
python3 $K x; sleep 0.4; python3 $K x; sleep 0.4; python3 $K q; sleep 0.5; python3 $K down down down down; sleep 0.4; python3 $K c; sleep 0.5; python3 $K right; sleep 0.3; python3 $K c; sleep 3
echo ===after-exit; cat $H/settings.txt; tail -4 $H/tern.log
ps w | grep -E '[m]pv' || echo no-player; systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
