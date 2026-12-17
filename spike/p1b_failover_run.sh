#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
export TERN_HOME=/tmp/tern1
export TERN_PLAYLIST=/tmp/tern1/test_fail.m3u
export TERN_TIMEOUT=20
rm -f /tmp/tern1/tern.log /tmp/tern1/mpv.log /tmp/tern1/p1b_fail_*.png /tmp/tern1/goodlines.txt /tmp/tern1/.cache_*.dat
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern1/src/tv.lua --msg-level=all=info >/tmp/tern1/mpv.log 2>&1 &
sleep 3
python3 /tmp/keyinject.py c; sleep 8
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1b_fail_playing.png 2>&1; ls -l /tmp/tern1/p1b_fail_playing.png
python3 /tmp/keyinject.py x; sleep 2; python3 /tmp/keyinject.py q; sleep 2
echo === log; cat /tmp/tern1/tern.log 2>/dev/null | tail -24
echo === goodlines; cat /tmp/tern1/goodlines.txt 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern1/mpv.log | head -12
ps w | grep -E '[m]pv' || echo mpv-ended
# second launch: should pick the remembered good line (2/2) immediately
rm -f /tmp/tern1/tern.log /tmp/tern1/mpv.log
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern1/src/tv.lua --msg-level=all=info >/tmp/tern1/mpv.log 2>&1 &
sleep 3; python3 /tmp/keyinject.py c; sleep 7; python3 /tmp/keyinject.py x; sleep 2; python3 /tmp/keyinject.py q; sleep 2
echo === second-log; cat /tmp/tern1/tern.log 2>/dev/null | tail -12
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
