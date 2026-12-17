#!/bin/sh
# Tern TV feature regression (Phase 8-11): hidden groups, start modes, playback options,
# auto-failover, persistent playback hints + SELECT, settings subpage, log tabs, add-source.
H=/tmp/tern_feat11
K=/tmp/keyinject.py
SRC=/storage/roms/ports/tern-tv/src
PASS=0; FAIL=0
ck() { if eval "$2"; then echo "PASS: $1"; PASS=$((PASS+1)); else echo "FAIL: $1"; FAIL=$((FAIL+1)); fi }
systemctl stop emustation; sleep 1; killall -9 mpv gptokeyb 2>/dev/null; sleep 1
export SDL_VIDEODRIVER=kmsdrm; export SDL_AUDIODRIVER=alsa
export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1; export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
export TERN_HOME=$H
export TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u
rm -rf $H; mkdir -p $H/src; cp $SRC/*.lua $H/src/
M="mpv --no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info"

# 1. hidden groups are applied before tabs are built
printf 'theme=modern\nsplash=0\nplay_hints=off\nvolume=80\nhide_groups=央视付费频道|央视频道\n' > $H/settings.txt
$M --script=$H/src/tv.lua >$H/mpv1.log 2>&1 & sleep 4
ck 'hidden groups filter startup (rows 270 / tabs 35)' "grep -q 'channels=633 rows=270 tabs=35' $H/tern.log"
killall -9 mpv 2>/dev/null; sleep 1

# 2. start_mode=first ignores saved resume
printf 'theme=modern\nsplash=0\nplay_hints=off\nvolume=80\nstart_mode=first\n' > $H/settings.txt
printf 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv1hd\n' > $H/resume.txt; rm -f $H/tern.log
$M --script=$H/src/tv.lua >$H/mpv2.log 2>&1 & sleep 4
ck 'start_mode=first logged' "grep -q 'start mode: first channel' $H/tern.log"
ck 'start_mode=first ignores saved resume' "! grep -q 'resumed selection' $H/tern.log"
killall -9 mpv 2>/dev/null; sleep 1

# 3. auto-start + playback options + persistent hints/SELECT + list volume option
printf 'theme=modern\nsplash=0\nplay_hints=on\nvolume_scope=both\nvolume=80\nstart_mode=auto\naspect=stretch\nbitrate=1000000\ndecode=smooth\nauto_failover=1\n' > $H/settings.txt
rm -f $H/tern.log $H/resume.txt
$M --script=$H/src/tv.lua >$H/mpv3.log 2>&1 &
i=0; while [ $i -lt 35 ] && ! grep -q 'file-loaded' $H/tern.log 2>/dev/null; do sleep 1; i=$((i+1)); done; sleep 1
ck 'start_mode=auto auto-start logged' "grep -q 'auto-start last channel' $H/tern.log"
ck 'start_mode=auto reached file-loaded' "grep -q 'file-loaded' $H/tern.log"
ck 'aspect/bitrate/decode applied to mpv' "grep -q 'playback options: aspect=stretch bitrate=1000000 decode=smooth failover=on' $H/tern.log"
ck 'no mpv playback-option failures' "! grep -q 'set .* failed' $H/tern.log"
ck 'playback hints auto-shown' "grep -q 'play hints shown' $H/tern.log"
sleep 6.2
# UI-UX cycle: hints -> hints + info -> hidden -> hints.
python3 $K z >/dev/null; sleep 0.6
ck 'SELECT 1 shows info and keeps hints' "grep -q '^play_info=on' $H/settings.txt && grep -q 'play overlay: both' $H/tern.log"
python3 $K z >/dev/null; sleep 0.6
ck 'SELECT 2 hides strip and info' "grep -q '^play_hints=off' $H/settings.txt && grep -q '^play_info=off' $H/settings.txt && grep -q 'play overlay: off' $H/tern.log"
python3 $K z >/dev/null; sleep 0.6
ck 'SELECT 3 shows strip again' "grep -q '^play_hints=on' $H/settings.txt && grep -q 'play overlay: hints' $H/tern.log"
ck 'no time-based help auto-hide timer in deployed source' "! grep -q 'PLAY_HELP_SECONDS' /storage/roms/ports/tern-tv/src/tv.lua"
python3 $K x >/dev/null; sleep 1.2; python3 $K b >/dev/null; sleep 2.5
ck 'list volume with volume_scope=both logged' "grep -q 'play message: 音量 85%' $H/tern.log"
ck 'volume=85 saved from list' "grep -q '^volume=85' $H/settings.txt"
killall -9 mpv 2>/dev/null; sleep 1

# 4. auto_failover=off stops after the first failed line
printf 'theme=modern\nsplash=0\nplay_hints=off\nvolume=80\nauto_failover=0\n' > $H/settings.txt; rm -f $H/tern.log
cat > $H/fail.m3u <<'EOF'
#EXTM3U
#EXTINF:-1 tvg-name="FailoverTest" group-title="Test",FailoverTest
http://127.0.0.1:1/dead.m3u8
#EXTINF:-1 tvg-name="FailoverTest" group-title="Test",FailoverTest
http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv1hd
EOF
TERN_PLAYLIST=$H/fail.m3u $M --script=$H/src/tv.lua >$H/mpv4.log 2>&1 & sleep 2; python3 $K c >/dev/null
i=0; while [ $i -lt 25 ] && ! grep -q 'auto-failover disabled' $H/tern.log; do sleep 0.4; i=$((i+1)); done; sleep 0.5
ck 'auto_failover=off logs disabled' "grep -q 'auto-failover disabled' $H/tern.log"
ck 'auto_failover=off does not try line 2' "! grep -q 'failover next line 2' $H/tern.log"
ck 'auto_failover=off shows fail state (no file-loaded)' "! grep -q 'file-loaded' $H/tern.log"
killall -9 mpv 2>/dev/null; sleep 1

# 5. tabbed settings (播放/列表/外观/维护) + formatted log viewers (应用 + 启动器 tabs)
printf 'theme=modern\nsplash=0\nplay_hints=off\nvolume=80\n' > $H/settings.txt; rm -f $H/tern.log
printf '=== Tern TV Start ===\n--- mpv start ---\n[cplayer] file loaded\nmpv exit rc=0\n' > $H/launcher.log
$M --script=$H/src/tv.lua >$H/mpv5.log 2>&1 & sleep 2
# open settings -> 播放 tab: rows are 自动换线, 连接超时, 画面比例; RIGHT cycles aspect keep->panscan.
python3 $K q >/dev/null; sleep 0.5; python3 $K down down >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 0.8
python3 $K down down >/dev/null; sleep 0.4; python3 $K right >/dev/null; sleep 0.5
ck '播放 tab changes aspect (panscan saved)' "grep -q '^aspect=panscan' $H/settings.txt"
# L1/R1 switch tabs: 播放 -> 列表 -> 外观 -> 维护; 查看运行日志 is maintenance row 2.
python3 $K r r r >/dev/null; sleep 0.6; python3 $K down >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 0.8
python3 $K f >/dev/null; sleep 0.6
ck 'log viewer switches to launcher.log (Y)' "grep -q 'log source: launcher.log' $H/tern.log"
python3 $K f >/dev/null; sleep 0.5
ck 'log viewer switches back to tern.log (Y)' "grep -q 'log source: tern.log' $H/tern.log"
# x: logs -> settings; x: settings -> menu; x: menu -> list; then quit via menu confirm (safe focus: RIGHT then A).
python3 $K x >/dev/null; sleep 0.4; python3 $K x >/dev/null; sleep 0.4; python3 $K x >/dev/null; sleep 0.5
python3 $K q >/dev/null; sleep 0.5; python3 $K down down down down >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 0.5; python3 $K right >/dev/null; sleep 0.3; python3 $K c >/dev/null; sleep 2
killall -9 mpv 2>/dev/null; sleep 1

# 6. add-source dialog: prefilled local path -> copies .m3u into TV folder
ADDFILE=tern_feature_add_$$.m3u
ADDPATH=/storage/roms/TV/$ADDFILE
rm -f "$ADDPATH"
printf '#EXTM3U\n#EXTINF:-1 tvg-name="FeatureAdd" group-title="Test",FeatureAdd\nhttp://127.0.0.1:1/dead.m3u8\n' > $H/$ADDFILE
printf 'theme=modern\nsplash=0\nplay_hints=off\nvolume=80\n' > $H/settings.txt; rm -f $H/tern.log
TERN_SOURCE_ADD_PREFILL=$H/$ADDFILE $M --script=$H/src/tv.lua >$H/mpv6.log 2>&1 & sleep 2
python3 $K q >/dev/null; sleep 0.5; python3 $K c >/dev/null; sleep 0.8; python3 $K p >/dev/null; sleep 0.8; python3 $K q >/dev/null; sleep 1.2
ck 'add-source local path copied into TV folder' "[ -f '$ADDPATH' ]"
ck 'add-source logged source added' "grep -q 'source added: $ADDPATH' $H/tern.log"
killall -9 mpv 2>/dev/null; sleep 1; rm -f "$ADDPATH"

ck 'no Lua errors in feature mpv logs' "! grep -q 'Lua error' $H/mpv1.log $H/mpv2.log $H/mpv3.log $H/mpv4.log $H/mpv5.log $H/mpv6.log"
ck 'no mpv left after feature runs' "! ps w | grep -q '[m]pv'"
echo SUMMARY pass=$PASS fail=$FAIL
systemctl start emustation; sleep 7
echo ES=$(systemctl is-active emustation)
exit $FAIL
