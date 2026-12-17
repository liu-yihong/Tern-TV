#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s2_state.txt /tmp/tern_s7_state.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --script=/tmp/tern_s2_cycle.lua --msg-level=all=info >/tmp/tern_s7_mpv.log 2>&1 &
PID=$!
sample() { awk '{print $14+$15}' /proc/$PID/stat 2>/dev/null; awk '/VmRSS/{print $2}' /proc/$PID/status 2>/dev/null; }
sleep 2.5; T0=$(awk '{print $14+$15}' /proc/$PID/stat); R0=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo IDLE_T0=$T0 RSS=${R0}kB
sleep 2; T1=$(awk '{print $14+$15}' /proc/$PID/stat); R1=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo IDLE_T1=$T1 RSS=${R1}kB
sleep 3; T2=$(awk '{print $14+$15}' /proc/$PID/stat); R2=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo PLAY_T2=$T2 RSS=${R2}kB
sleep 3; T3=$(awk '{print $14+$15}' /proc/$PID/stat); R3=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo PLAY_T3=$T3 RSS=${R3}kB
sleep 2; T4=$(awk '{print $14+$15}' /proc/$PID/stat); R4=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo AFTER_T4=$T4 RSS=${R4}kB
sleep 4; T5=$(awk '{print $14+$15}' /proc/$PID/stat); R5=$(awk '/VmRSS/{print $2}' /proc/$PID/status); echo AFTER_T5=$T5 RSS=${R5}kB
awk -v a=$T0 -v b=$T1 'BEGIN{printf "IDLE_CPU_OVER_2S=%.2f%% of one core\n",(b-a)/2}'
awk -v a=$T2 -v b=$T3 'BEGIN{printf "PLAY_CPU_OVER_3S=%.2f%% of one core\n",(b-a)/3}'
awk -v a=$T4 -v b=$T5 'BEGIN{printf "AFTER_STOP_CPU_OVER_4S=%.2f%% of one core\n",(b-a)/4}'
echo === state; cat /tmp/tern_s2_state.txt 2>/dev/null | tail -6
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
