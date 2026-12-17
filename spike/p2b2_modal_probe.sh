#!/bin/sh
systemctl stop emustation; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=/tmp/tern2c
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
printf 'theme=dos386\n' > /tmp/tern2c/settings.txt
rm -f /tmp/tern2c/tern.log /tmp/tern2c/mpv.log /tmp/tern2c/m_*.png /tmp/tern2c/.cache_*
mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=/tmp/tern2c/src/tv.lua --msg-level=all=info >/tmp/tern2c/mpv.log 2>&1 &
sleep 4
python3 /tmp/keyinject.py q; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_menu.png 2>&1
python3 /tmp/keyinject.py down c; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_settings.png 2>&1; ls -l /tmp/tern2c/m_settings.png
python3 /tmp/keyinject.py right; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_settings_amber.png 2>&1
python3 /tmp/keyinject.py down down down down c; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_confirm.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py up c; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_sources.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py down down c; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_about.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py down c; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_quit_confirm.png 2>&1
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py p; sleep 0.6
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y /tmp/tern2c/m_picker.png 2>&1; ls -l /tmp/tern2c/m_picker.png
python3 /tmp/keyinject.py x; sleep 0.4; python3 /tmp/keyinject.py q; sleep 0.5; python3 /tmp/keyinject.py down down down; sleep 0.4; python3 /tmp/keyinject.py c; sleep 0.5; python3 /tmp/keyinject.py right; sleep 0.3; python3 /tmp/keyinject.py c; sleep 3
echo === log; tail -8 /tmp/tern2c/tern.log 2>/dev/null
echo === errors; grep -E 'Lua|error|Error|Traceback|bitmap .* failed' /tmp/tern2c/mpv.log | head -12
ps w | grep -E '[m]pv' || echo no-player
systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)
