#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Tern TV launcher — one long-lived mpv process hosting the Lua UI.
# NGP45HT / EmuELEC 4.7: KMSDRM + Mali EGL/GLES + ALSA.
GAMEDIR="${TERN_GAMEDIR:-/storage/roms/ports/tern-tv}"
if [ -z "${TERN_GAMEDIR:-}" ] && [ -d "/roms/ports/tern-tv" ]; then GAMEDIR="/roms/ports/tern-tv"; fi
# uiux18: code may live in an update slot (app/a or app/b); state stays in GAMEDIR/HOME.
APP_DIR="${TERN_APP_DIR:-$GAMEDIR}"
LOGFILE="$GAMEDIR/launcher.log"
set -o pipefail
PREV_START="$(head -n 1 "$LOGFILE" 2>/dev/null | cut -c1-14)"
export TERN_LAST_RUN="$PREV_START"
echo "$(date '+%m-%d %H:%M:%S') === Tern TV Start: $(date) ===" > "$LOGFILE" 2>/dev/null || LOGFILE="/dev/null"

source /etc/profile 2>>"$LOGFILE"
cd "$GAMEDIR" 2>>"$LOGFILE" || exit 1

export SDL_VIDEODRIVER=kmsdrm
export SDL_AUDIODRIVER=alsa
if [ -f /usr/lib/libmali/libEGL.so.1 ] && [ -f /usr/lib/libmali/libGLESv2.so.2 ]; then
    export SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1
    export SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2
    export LD_LIBRARY_PATH="/usr/lib/libmali:/emuelec/lib:/emuelec/lib32"
else
    export LD_LIBRARY_PATH="/emuelec/lib:/emuelec/lib32"
fi
STOCK_LD_LIBRARY_PATH="$LD_LIBRARY_PATH"
HW_BUNDLE="$GAMEDIR/gate3a-mpv"
# AUDIT-5 F2: always tell the app whether the hardware-decode bundle is present
# (a lean zip has no gate3a-mpv/), not only when hardware decode is requested.
if [ -x "$HW_BUNDLE/bin/mpv" ]; then export TERN_HWDEC_BUNDLE=1; else export TERN_HWDEC_BUNDLE=0; fi
HW_REQUESTED=0
if [ -f "$GAMEDIR/settings.txt" ] && grep -q "^hwdec=1$" "$GAMEDIR/settings.txt" 2>/dev/null; then HW_REQUESTED=1; fi
case "${TERN_HWDEC:-}" in 1|true|on) HW_REQUESTED=1;; 0|false|off) HW_REQUESTED=0;; esac
HW_AVAILABLE=0
if [ "$HW_REQUESTED" = 1 ] && [ "$TERN_HWDEC_BUNDLE" = 1 ]; then HW_AVAILABLE=1; fi
USE_HW=$HW_AVAILABLE
# uiux18: the bundle is shared in GAMEDIR; its SHA256SUMS is the shipped,
# filtered copy. The app updater compares this 12-hex id with update.bundle_id.
export TERN_BUNDLE_ID="$(sha256sum "$HW_BUNDLE/SHA256SUMS" 2>/dev/null | cut -c1-12)"
# uiux18: generate the fontconfig file per run so a slot's fonts are found.
printf '<?xml version="1.0"?>\n<fontconfig><dir>%s/fonts</dir><cachedir>/tmp/tern-fontcache</cachedir></fontconfig>\n' "$APP_DIR" > /tmp/tern-fonts.conf 2>/dev/null || true
if [ -s /tmp/tern-fonts.conf ]; then export FONTCONFIG_FILE=/tmp/tern-fonts.conf; else export FONTCONFIG_FILE="$APP_DIR/fonts.conf"; fi
export TERN_HOME="$GAMEDIR"
export TERN_APP_DIR="$APP_DIR"
export TERN_PLAYLIST="/storage/roms/TV/guovin2.m3u"
echo "GAMEDIR=$GAMEDIR" >> "$LOGFILE"
echo "LD_LIBRARY_PATH=$LD_LIBRARY_PATH FONTCONFIG_FILE=$FONTCONFIG_FILE" >> "$LOGFILE"
echo "TERN_HWDEC_BUNDLE=$TERN_HWDEC_BUNDLE" >> "$LOGFILE"
echo "core_limit=$(ulimit -c 2>/dev/null)" >> "$LOGFILE"

if [ -z "$SDL_GAMECONTROLLERCONFIG_FILE" ] || [ ! -f "$SDL_GAMECONTROLLERCONFIG_FILE" ]; then
    for db in \
        "/storage/.config/SDL-GameControllerDB/gamecontrollerdb.txt" \
        "/usr/config/SDL-GameControllerDB/gamecontrollerdb.txt"; do
        if [ -f "$db" ]; then export SDL_GAMECONTROLLERCONFIG_FILE="$db"; break; fi
    done
fi
if [ -n "$SDL_GAMECONTROLLERCONFIG_FILE" ]; then export SDL_GAMECONTROLLERCONFIG_FILE; fi

chmod 666 /dev/uinput 2>/dev/null
killall -9 gptokeyb 2>/dev/null

# AUDIT-5 L1 option A: no gptokeyb is shipped in either zip. Prefer PortMaster's
# copy (it installs and distributes it), then a user-supplied build in
# $GAMEDIR/bin/gptokeyb, then the firmware binary — which is known to crash on
# BACK/M-Fn (joystick button 17) and is logged with a warning when used.
GPK_BIN=""
for c in "/roms/ports/PortMaster/gptokeyb" "/storage/roms/ports/PortMaster/gptokeyb" \
         "$GAMEDIR/bin/gptokeyb"; do
    if [ -x "$c" ]; then GPK_BIN="$c"; break; fi
done
# Last resort: firmware binary (known to crash on BACK/M-Fn; logged).
if [ -z "$GPK_BIN" ] && [ -x /usr/bin/gptokeyb ]; then
    GPK_BIN=/usr/bin/gptokeyb
    echo "$(date '+%m-%d %H:%M:%S') WARN: using firmware gptokeyb (BACK may crash it)" >> "$LOGFILE"
fi
echo "$(date '+%m-%d %H:%M:%S') gptokeyb_bin=$GPK_BIN" >> "$LOGFILE"
export TERN_GPTOKEYB="$GPK_BIN"
GPK_SUP_PID=""
# AUDIT-3 P1: if mpv crashed while listen-only had the screen off, the app left
# $GAMEDIR/.backlight_saved behind.  Restore that brightness in every exit path
# (EXIT/TERM/INT) and remove the marker, so a crash cannot leave the screen
# black for good.  TERN_BACKLIGHT_PATH can redirect the sysfs file for tests.
backlight_restore() {
    local saved="$GAMEDIR/.backlight_saved"
    local brightness="${TERN_BACKLIGHT_PATH:-/sys/class/backlight/backlight/brightness}"
    [ -f "$saved" ] || return 0
    local val=""
    IFS= read -r val < "$saved" 2>/dev/null
    case "$val" in
        ''|*[!0-9]*) ;;
        *)
            # Never write 0/invalid back as the brightness.
            if [ "$val" -gt 0 ] 2>/dev/null; then
                printf '%s\n' "$val" > "$brightness" 2>/dev/null || true
            fi
            ;;
    esac
    rm -f "$saved" 2>/dev/null
    return 0
}
cleanup() {
    if [ -n "$GPK_SUP_PID" ]; then kill -9 "$GPK_SUP_PID" 2>/dev/null; fi
    killall -9 gptokeyb 2>/dev/null
    backlight_restore
    return 0
}
trap cleanup EXIT
trap 'cleanup; exit 143' TERM
trap 'cleanup; exit 130' INT

if [ -x "$GPK_BIN" ] && [ -f "$APP_DIR/tern.gptk" ]; then
    # Do not use BACK/SELECT as gptokeyb hotkey. Its default BACK hotkey turns
    # BACK+A/B/L1/R1 into Enter/Esc and makes BACK+START a kill switch; Tern uses
    # SELECT plus other controls for normal operations. Guide is unused by Tern.
    export HOTKEY="guide"
    (
        trap 'exit 0' TERM INT
        # F20: if gptokeyb dies immediately, back off instead of respawning ~3x/s
        # forever. 0.3s, 0.6s, 1.2s, 2.4s, 4.8s, 9.6s, 19.2s, then 30s; the
        # delay resets to 0.3s after a run that stayed up >= GPK_STABLE_SECS.
        GPK_BACKOFF_MS=300
        GPK_BACKOFF_MAX_MS=30000
        GPK_STABLE_SECS=10
        while true; do
            GPK_STARTED=$(date +%s 2>/dev/null || echo 0)
            "$GPK_BIN" "mpv" -c "$APP_DIR/tern.gptk" >>"$LOGFILE" 2>&1 &
            child=$!
            echo "$(date '+%m-%d %H:%M:%S') gptokeyb started pid=$child" >> "$LOGFILE"
            wait "$child"
            rc=$?
            GPK_NOW=$(date +%s 2>/dev/null || echo 0)
            GPK_RAN=$((GPK_NOW - GPK_STARTED))
            if [ "$GPK_RAN" -lt 0 ]; then GPK_RAN=0; fi
            if [ "$GPK_RAN" -ge "$GPK_STABLE_SECS" ]; then GPK_BACKOFF_MS=300; fi
            GPK_DELAY=$(awk -v ms="$GPK_BACKOFF_MS" 'BEGIN { printf "%g", ms / 1000 }' 2>/dev/null)
            if [ -z "$GPK_DELAY" ]; then GPK_DELAY=1; fi
            echo "$(date '+%m-%d %H:%M:%S') gptokeyb exited rc=$rc after ${GPK_RAN}s; restarting in ${GPK_DELAY}s" >> "$LOGFILE"
            sleep "$GPK_DELAY"
            GPK_BACKOFF_MS=$((GPK_BACKOFF_MS * 2))
            if [ "$GPK_BACKOFF_MS" -gt "$GPK_BACKOFF_MAX_MS" ]; then GPK_BACKOFF_MS=$GPK_BACKOFF_MAX_MS; fi
        done
    ) &
    GPK_SUP_PID=$!
    sleep 0.05
else
    echo "WARN: gptokeyb or tern.gptk missing; continuing without gamepad mapping" >> "$LOGFILE"
fi

MPV_STOCK="/usr/bin/mpv"
if [ ! -x "$MPV_STOCK" ]; then MPV_STOCK="$(command -v mpv 2>/dev/null)"; fi
if [ "$HW_REQUESTED" = 1 ] && [ "$HW_AVAILABLE" != 1 ]; then
    echo "$(date '+%m-%d %H:%M:%S') WARN: hwdec requested but bundle missing; falling back to stock mpv" >> "$LOGFILE"
fi
if [ "$USE_HW" = 1 ]; then
    echo "$(date '+%m-%d %H:%M:%S') hwdec requested=1 bundle=1 -> rkmpp-copy" >> "$LOGFILE"
else
    echo "$(date '+%m-%d %H:%M:%S') hwdec requested=$HW_REQUESTED -> stock mpv --hwdec=no" >> "$LOGFILE"
fi
# Optional test/benchmark-only extra mpv args (whitespace-separated; do not put spaces in values).
MPV_EXTRA=()
if [ -n "${TERN_MPV_EXTRA:-}" ]; then read -r -a MPV_EXTRA <<< "$TERN_MPV_EXTRA"; fi
# P1 memory: cap FFmpeg's software decoder threads on the stock/lean path only.
# Reset and recompute this per launch attempt, so a hardware fallback to stock
# mpv gets the cap on the next loop iteration while the rkmpp-copy bundle never
# does. MPV_EXTRA is placed after it, so TERN_MPV_EXTRA can override the value.
THREAD_OPT=()

RESTART_COUNT=0
RESTART_WINDOW=$(date +%s 2>/dev/null || echo 0)
RC=1
while true; do
    if [ "$USE_HW" = 1 ]; then
        MPV_BIN="$HW_BUNDLE/bin/mpv"; HW_OPT="--hwdec=rkmpp-copy"; export LD_LIBRARY_PATH="/usr/lib/libmali:$HW_BUNDLE/lib:/emuelec/lib:/emuelec/lib32"
        THREAD_OPT=()
    else
        MPV_BIN="$MPV_STOCK"; HW_OPT="--hwdec=no"; export LD_LIBRARY_PATH="$STOCK_LD_LIBRARY_PATH"
        THREAD_OPT=(--vd-lavc-threads=3)
    fi
    export TERN_MPV_BIN="$MPV_BIN"
    echo "$(date '+%m-%d %H:%M:%S') --- mpv start: $(date) mode=$([ "$USE_HW" = 1 ] && echo hw || echo stock) bin=$MPV_BIN ---" >> "$LOGFILE"
    "$MPV_BIN" --no-config --idle=yes --force-window=immediate --fs --vo=sdl "$HW_OPT" \
        --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no \
        --network-timeout=15 --input-conf="$APP_DIR/fallback.conf" \
        --demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0 \
        --load-scripts=no --ytdl=no --volume=80 --msg-level=all=info,cplayer=v \
        "${THREAD_OPT[@]}" \
        "${MPV_EXTRA[@]}" \
        --script="$APP_DIR/src/tv.lua" 2>&1 | awk '{ print strftime("%m-%d %H:%M:%S"), $0; fflush() }' >>"$LOGFILE"
    RC=$?
    echo "$(date '+%m-%d %H:%M:%S') mpv exit rc=$RC" >> "$LOGFILE"
    # uiux18: 75 = soft restart requested by the in-app updater (new slot/rollback).
    # Hand it straight to the stub: not a crash, no hardware-decode fallback.
    if [ "$RC" = "75" ]; then exit 75; fi
    if [ "$RC" = "0" ]; then break; fi
    if [ "$USE_HW" = 1 ]; then
        echo "$(date '+%m-%d %H:%M:%S') hwdec launcher failed rc=$RC -> automatic fallback to stock mpv" >> "$LOGFILE"
        USE_HW=0
    fi
    NOW=$(date +%s 2>/dev/null || echo 0)
    if [ $((NOW - RESTART_WINDOW)) -ge 60 ]; then RESTART_COUNT=0; RESTART_WINDOW=$NOW; fi
    RESTART_COUNT=$((RESTART_COUNT + 1))
    if [ "$RESTART_COUNT" -gt 3 ]; then
        echo "$(date '+%m-%d %H:%M:%S') Tern TV restart cap (3/min) reached; returning to ES." >> "$LOGFILE"
        break
    fi
    sleep 0.3
done
exit $RC
