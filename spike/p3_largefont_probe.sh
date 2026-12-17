#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern3
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
rm -f /tmp/tern3/tern.log /tmp/tern3/p3_*.png /tmp/tern3/.cache_*.dat
for th in modern dos386 mono; do
  printf 'theme=%s\n' "$th" > /tmp/tern3/settings.txt
  mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern3/src/tv.lua --msg-level=all=info >/tmp/tern3/mpv_$th.log 2>&1 &
  PID=$!; sleep 3
  timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern3/p3_$th.png 2>&1; ls -l /tmp/tern3/p3_$th.png
  kill $PID 2>/dev/null; sleep 1
done
echo === errors; grep -E 'Lua|error|Error|Traceback' /tmp/tern3/mpv_*.log | head -6
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
