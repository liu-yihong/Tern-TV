#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/storage/roms/ports/tvlive/libs:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/tmp/tern_fonts.conf
rm -f /tmp/tern_s7soak_state.txt
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --script=/tmp/tern_s7_soak10.lua --msg-level=all=info >/tmp/tern_s7soak_mpv.log 2>&1 &
PID=$!
echo start PID=$PID
for i in $(seq 1 12); do sleep 3; R=$(awk '/VmRSS/{print $2}' /proc/$PID/status 2>/dev/null); T=$(awk '{print $14+$15}' /proc/$PID/stat 2>/dev/null); echo "t+$((i*3))s rss=${R}kB ticks=${T}"; done
echo === state; tail -8 /tmp/tern_s7soak_state.txt 2>/dev/null
ps w | grep -E '[m]pv' || echo mpv-ended
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
