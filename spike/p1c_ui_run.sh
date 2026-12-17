#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
export TERN_HOME=/tmp/tern1
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
rm -f /tmp/tern1/tern.log /tmp/tern1/mpv.log /tmp/tern1/p1c_*.png /tmp/tern1/favorites.txt /tmp/tern1/recents.txt /tmp/tern1/goodlines.txt /tmp/tern1/settings.txt /tmp/tern1/.cache_*.dat
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern1/src/tv.lua --msg-level=all=info >/tmp/tern1/mpv.log 2>&1 &
sleep 3
python3 /tmp/keyinject.py q; sleep 0.6
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_menu.png 2>&1; ls -l /tmp/tern1/p1c_menu.png
python3 /tmp/keyinject.py down c; sleep 0.8
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_settings.png 2>&1; ls -l /tmp/tern1/p1c_settings.png
python3 /tmp/keyinject.py right; sleep 0.4; python3 /tmp/keyinject.py down right; sleep 0.4; python3 /tmp/keyinject.py down right; sleep 0.5
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_settings2.png 2>&1; ls -l /tmp/tern1/p1c_settings2.png
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py up c; sleep 0.8
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_sources.png 2>&1; ls -l /tmp/tern1/p1c_sources.png
python3 /tmp/keyinject.py down c; sleep 1.2
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_source_live.png 2>&1; ls -l /tmp/tern1/p1c_source_live.png
python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down c; sleep 0.6
ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern1/p1c_about.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.4; python3 /tmp/keyinject.py down down down c; sleep 2
echo === settings.txt; cat /tmp/tern1/settings.txt 2>/dev/null
echo === log; tail -30 /tmp/tern1/tern.log 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern1/mpv.log | head -12
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
