#!/bin/sh
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2e
export TERN_PLAYLIST=/tmp/tern2e/test_fail.m3u
printf 'theme=modern\n' > /tmp/tern2e/settings.txt
rm -f /tmp/tern2e/tern.log /tmp/tern2e/mpv.log /tmp/tern2e/osd2_*.png /tmp/tern2e/.cache_test_fail*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2e/src/tv.lua --msg-level=all=info >/tmp/tern2e/mpv.log 2>&1 &
sleep 4; python3 /tmp/keyinject.py c; sleep 5
python3 /tmp/keyinject.py b
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2e/osd2_volume.png 2>&1
python3 /tmp/keyinject.py b; sleep 0.05
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2e/osd2_volume2.png 2>&1; ls -l /tmp/tern2e/osd2_volume2.png
echo === osd log; grep -i osd /tmp/tern2e/mpv.log | tail -4
python3 /tmp/keyinject.py x; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
