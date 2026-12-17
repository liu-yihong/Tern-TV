#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s3_state.txt /tmp/tern_s3_*.png
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --script=/tmp/tern_s3_overlay.lua --msg-level=all=info >/tmp/tern_s3_mpv.log 2>&1 &
sleep 3
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s3_overlay.png 2>&1; ls -l /tmp/tern_s3_overlay.png
sleep 7; timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s3_after_remove.png 2>&1; ls -l /tmp/tern_s3_after_remove.png
sleep 4
echo === state; cat /tmp/tern_s3_state.txt 2>/dev/null
echo === log; grep -E 'overlay|Lua|error|Error|SDL|VO:' /tmp/tern_s3_mpv.log | head -12
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
