#!/bin/sh
H=/tmp/tern_retro; P=/storage/roms/TV/guovin2.m3u
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
rm -f $H/.cache_* $H/tern.log $H/fallback_real.log $H/fallback_real.png
printf 'theme=mono\nscanlines=0\nsplash=0\n' > $H/settings.txt
TERN_PLAYLIST=$H/fallback_test.m3u $M --script=$H/src/tv.lua >$H/fallback_real.log 2>&1 & sleep 4
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/fallback_real.png; ls -l $H/fallback_real.png
grep -h 'fallback glyph' $H/fallback_real.log | head -2; tail -3 $H/tern.log
killall -9 mpv; sleep 1; systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
