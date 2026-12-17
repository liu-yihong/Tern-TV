#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s1_state.txt /tmp/tern_s1_idle_cjk.png
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --script=/tmp/tern_s1_osd.lua --msg-level=all=info >/tmp/tern_s1_mpv.log 2>&1 &
sleep 3
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern_s1_idle_cjk.png 2>&1; ls -l /tmp/tern_s1_idle_cjk.png
sleep 12
echo === state; cat /tmp/tern_s1_state.txt 2>/dev/null
echo === log; grep -E 'Lua|error|Error|SDL|VO:|font' /tmp/tern_s1_mpv.log | head -12
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
