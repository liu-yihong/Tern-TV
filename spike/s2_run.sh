#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s2_state.txt /tmp/tern_s2_*.png
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --script=/tmp/tern_s2_cycle.lua --msg-level=all=info >/tmp/tern_s2_mpv.log 2>&1 &
sleep 3; timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s2_before.png 2>&1; ls -l /tmp/tern_s2_before.png
sleep 5; timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s2_playing.png 2>&1; ls -l /tmp/tern_s2_playing.png
sleep 5.5; timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s2_after.png 2>&1; ls -l /tmp/tern_s2_after.png
sleep 7
echo === state; cat /tmp/tern_s2_state.txt 2>/dev/null
echo === log-markers; grep -E 'Lua|error|Error|SDL|VO:|file-loaded|end-file|idle' /tmp/tern_s2_mpv.log | head -16
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
