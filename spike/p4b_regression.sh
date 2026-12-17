#!/bin/sh
# Tern TV Phase 4b device regression — UI settings/theme/source/refresh + failover playback/volume.
H=/tmp/tern_reg
K=/tmp/keyinject.py
SRC=/storage/roms/ports/tern-tv/src
# Source picker is alphabetical; locate live.m3u dynamically (extra playlists may be present).
LIVE_IDX=0; _n=0
for _f in /storage/roms/TV/*.m3u; do _n=$((_n+1)); [ "${_f##*/}" = "live.m3u" ] && LIVE_IDX=$_n; done
PASS=0; FAIL=0
ck() { if eval "$2"; then echo "PASS: $1"; PASS=$((PASS+1)); else echo "FAIL: $1"; FAIL=$((FAIL+1)); fi }
systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
rm -rf $H; mkdir -p $H/src
cp $SRC/*.lua $H/src/
printf 'theme=modern\n' > $H/settings.txt
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"
$M --script=$H/src/tv.lua >$H/mpv1.log 2>&1 &
sleep 4
ck 'modern startup 633 channels / 300 rows' "grep -q 'channels=633 rows=300 tabs=37' $H/tern.log"
# settings -> row mode (index 5) -> line
python3 $K q; sleep 0.5; python3 $K down down c; sleep 0.7
# UI-UX: settings are tabs. R1 -> 列表 tab, A toggles 列表模式 (row_mode index 1).
python3 $K r; sleep 0.4; python3 $K c; sleep 0.6
ck 'row_mode=line saved after toggle' "grep -q '^row_mode=line' $H/settings.txt"
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/p4b_01_settings_line.png 2>&1
python3 $K x; sleep 0.4; python3 $K x; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/p4b_02_line_list.png 2>&1
# settings -> theme right -> dos386
python3 $K q; sleep 0.5; python3 $K down down c; sleep 0.7
# UI-UX: 外观 is the third settings tab; theme is its first row (A cycles to dos386).
python3 $K r r; sleep 0.4; python3 $K c; sleep 0.7
ck 'theme=dos386 saved' "grep -q '^theme=dos386' $H/settings.txt"
python3 $K x; sleep 0.4; python3 $K x; sleep 0.5
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/p4b_03_dos_list.png 2>&1
python3 $K q; sleep 0.5; python3 $K down down down down; sleep 0.4; python3 $K c; sleep 0.5; python3 $K right; sleep 0.3; python3 $K c; sleep 3
ck 'quit from menu logged after first run' "grep -q 'quit from menu' $H/tern.log"
ck 'no mpv after first run' "! ps w | grep -q '[m]pv'"
# relaunch from saved settings (dos + line mode), then source switch via 节目源
$M --script=$H/src/tv.lua >$H/mpv2.log 2>&1 &
sleep 4
ck 'saved dos386/row_mode line restored at startup' "grep -q 'theme=dos386' $H/tern.log"
python3 $K q; sleep 0.5; python3 $K c; sleep 0.6; _i=1; while [ $_i -lt "$LIVE_IDX" ]; do python3 $K down >/dev/null; sleep 0.08; _i=$((_i+1)); done; sleep 0.4; python3 $K c; sleep 1.2
ck 'source switched to live' "grep -q 'source switched: /storage/roms/TV/live.m3u' $H/tern.log"
ck 'source=live saved' "grep -q '^source=/storage/roms/TV/live.m3u' $H/settings.txt"
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/p4b_04_live_line.png 2>&1
n1=$(grep -c 'loaded playlist /storage/roms/TV/live.m3u' $H/tern.log)
python3 $K q; sleep 0.5; python3 $K down; sleep 0.3; python3 $K c; sleep 1.2
n2=$(grep -c 'loaded playlist /storage/roms/TV/live.m3u' $H/tern.log)
ck 'refresh current source re-reads live playlist' "[ $n2 -gt $n1 ]"
python3 $K q; sleep 0.5; python3 $K down down down down; sleep 0.4; python3 $K c; sleep 0.5; python3 $K right; sleep 0.3; python3 $K c; sleep 3
# fresh state -> failover playback + volume overlay + stop
# Self-contained failover fixture: dead line 1 -> working line 2. Do not rely on /tmp leftovers.
cat > /tmp/tern_reg_test_fail.m3u <<'EOF'
#EXTM3U
#EXTINF:-1 tvg-name="FailoverTest" group-title="Test",FailoverTest
http://127.0.0.1:1/dead.m3u8
#EXTINF:-1 tvg-name="FailoverTest" group-title="Test",FailoverTest
http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv1hd
EOF
printf 'theme=modern\n' > $H/settings.txt
export TERN_PLAYLIST=/tmp/tern_reg_test_fail.m3u
$M --script=$H/src/tv.lua >$H/mpv3.log 2>&1 &
sleep 4; python3 $K c
# wait up to 30s for the second line to load (network timing varies; was a fixed 6s wait)
i=0; while [ $i -lt 30 ] && ! grep -q 'file-loaded' $H/tern.log; do sleep 1; i=$((i+1)); done; sleep 1
ck 'failover error -> next line' "grep -q 'failover next line 2 reason=error' $H/tern.log"
ck 'file-loaded after failover' "grep -q 'file-loaded' $H/tern.log"
ck 'resume saved after playback-restart' "grep -q 'playback-restart' $H/tern.log && grep -q 'resume saved: FailoverTest' $H/tern.log"
timeout 15 ffmpeg -hide_banner -loglevel error -f kmsgrab -i - -frames:v 1 -vf 'hwdownload,format=bgr0' -y $H/p4b_05_failover_playing.png 2>&1
# settings saves are debounced by 2 s (F10); wait for the atomic write.
python3 $K b; sleep 2.4
ck 'volume 85 saved during playback' "grep -q '^volume=85' $H/settings.txt"
ck 'playback volume message logged' "grep -q 'play message: 音量 85%' $H/tern.log"
python3 $K x; sleep 1.5; python3 $K q; sleep 0.5; python3 $K down down down down; sleep 0.4; python3 $K c; sleep 0.5; python3 $K right; sleep 0.3; python3 $K c; sleep 3
ck 'no Lua errors in mpv logs' "! grep -q 'Lua error' $H/mpv1.log $H/mpv2.log $H/mpv3.log"
ck 'no mpv left after all runs' "! ps w | grep -q '[m]pv'"
echo SUMMARY pass=$PASS fail=$FAIL
systemctl start emustation; sleep 7
echo ES=$(systemctl is-active emustation)
exit $FAIL
