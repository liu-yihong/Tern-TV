#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
rm -f /tmp/tern2/tern.log /tmp/tern2/mpv.log /tmp/tern2/p2_*.png /tmp/tern2/favorites.txt /tmp/tern2/.cache_*.dat
for th in dos386 amber green mono; do
  printf 'theme=%s\n' "$th" > /tmp/tern2/settings.txt
  mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2/src/tv.lua --msg-level=all=info >/tmp/tern2/mpv_$th.log 2>&1 &
  PID=$!; sleep 3
  timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2/p2_$th.png 2>&1; ls -l /tmp/tern2/p2_$th.png
  kill $PID 2>/dev/null; sleep 1
  echo === $th log; grep -E 'theme=|Lua|error|Error' /tmp/tern2/tern.log /tmp/tern2/mpv_$th.log | tail -3
done
printf 'theme=modern\n' > /tmp/tern2/settings.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2/src/tv.lua --msg-level=all=info >/tmp/tern2/mpv_switch.log 2>&1 & PID=$!
sleep 3; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down c; sleep 0.6; python3 /tmp/keyinject.py right; sleep 0.8
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2/p2_switch_dos.png 2>&1; ls -l /tmp/tern2/p2_switch_dos.png
echo === switched settings; cat /tmp/tern2/settings.txt
kill $PID 2>/dev/null; sleep 1
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
