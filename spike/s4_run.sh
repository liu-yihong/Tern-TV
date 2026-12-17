#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s4_state.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --script=/tmp/tern_s4_input.lua --msg-level=all=info >/tmp/tern_s4_mpv.log 2>&1 &
sleep 3
python3 /tmp/keyinject.py down down up right left c x q f p enter esc; sleep 1
echo === state; cat /tmp/tern_s4_state.txt 2>/dev/null
echo === log; grep -E 'Lua|error|Error|SDL|VO:' /tmp/tern_s4_mpv.log | head -10
sleep 10; ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
