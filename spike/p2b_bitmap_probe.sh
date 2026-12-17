#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2b
rm -f /tmp/tern2b_state.txt /tmp/tern2b/*.png /tmp/tern2b/frame.raw
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2b/p2b_bitmap_probe.lua --msg-level=all=info >/tmp/tern2b/mpv.log 2>&1 &
sleep 3
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2b/p2b_dos386.png 2>&1; ls -l /tmp/tern2b/p2b_dos386.png
sleep 5; echo === state; cat /tmp/tern2b_state.txt 2>/dev/null
echo === log; grep -E 'bitmap|Lua|error|Error|Traceback|stack' /tmp/tern2b/mpv.log | head -20
sleep 6
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
