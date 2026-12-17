#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s6_state.txt
# ensure fonts.conf exists (uploaded separately)
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --script=/tmp/tern_s6_redraw.lua --msg-level=all=info >/tmp/tern_s6_mpv.log 2>&1 &
PID=$!
sleep 1.5; A=$(awk '{print $14+$15}' /proc/$PID/stat); sleep 1; B=$(awk '{print $14+$15}' /proc/$PID/stat); echo IDLE_TICKS=$A,$B
sleep 2.5; C=$(awk '{print $14+$15}' /proc/$PID/stat); sleep 2.5; D=$(awk '{print $14+$15}' /proc/$PID/stat); echo LOOP_TICKS=$C,$D
awk -v a=$A -v b=$B 'BEGIN{printf "IDLE_CPU=%.2f%% of one core\n",(b-a)/1}'
awk -v a=$C -v b=$D 'BEGIN{printf "LOOP_CPU=%.2f%% of one core\n",(b-a)/2.5}'
sleep 2
echo === state; cat /tmp/tern_s6_state.txt 2>/dev/null | tail -6
echo === log; grep -E 'Lua|error|Error|SDL|VO:' /tmp/tern_s6_mpv.log | head -8
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
