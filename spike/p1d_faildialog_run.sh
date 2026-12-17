#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
export TERN_HOME=/tmp/tern1
export TERN_PLAYLIST=/tmp/tern1/test_allfail.m3u
export TERN_TIMEOUT=20
rm -f /tmp/tern1/tern.log /tmp/tern1/mpv.log /tmp/tern1/p1d_fail*.png /tmp/tern1/.cache_*.dat /tmp/tern1/settings.txt
printf 'AllFail\thttp://127.0.0.1:1/dead1.m3u8\n' > /tmp/tern1/goodlines.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern1/src/tv.lua --msg-level=all=info >/tmp/tern1/mpv.log 2>&1 &
sleep 3; python3 /tmp/keyinject.py c; sleep 2
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1d_fail_dialog.png 2>&1; ls -l /tmp/tern1/p1d_fail_dialog.png
echo === log after fail; cat /tmp/tern1/tern.log 2>/dev/null | tail -20
echo === goodlines count; wc -l < /tmp/tern1/goodlines.txt 2>/dev/null
python3 /tmp/keyinject.py c; sleep 0.8
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1d_after_fail_return.png 2>&1
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down c; sleep 0.5; python3 /tmp/keyinject.py right c; sleep 2
echo === tail; tail -8 /tmp/tern1/tern.log 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern1/mpv.log | head -12
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
