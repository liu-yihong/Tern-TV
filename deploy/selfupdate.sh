#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Tern TV app updater (ports/tern-tv/selfupdate.sh). Called by selfupdate.lua.
#   selfupdate.sh check  <out.json>
#   selfupdate.sh fetch  <url> <size> <sha256> <out>
#   selfupdate.sh stage-app <zip> <build> <seq>
#   selfupdate.sh stage-bundle <zip> <bundle_id>
# Progress: $SU_DIR/progress (one line "BYTES <done> <total>" or "STEP <name>").
# Cancel:   create $SU_DIR/cancel.  Result: last stdout line "OK ..." or "FAIL <reason>".
GAMEDIR="${TERN_GAMEDIR:-${TERN_HOME:-/storage/roms/ports/tern-tv}}"
APP_DIR="${TERN_APP_DIR:-$GAMEDIR}"           # the copy that is running now
SU_DIR="$GAMEDIR/.selfupdate"; APPS="$GAMEDIR/app"
UPDATE_URL="${TERN_UPDATE_URL:-https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-update.json}"
UA="TernTV/$(sed -n 's/^build=//p' "$APP_DIR/VERSION" 2>/dev/null)"
PROTO="=https"; [ "${TERN_SELFUPDATE_ALLOW_HTTP:-0}" = 1 ] && PROTO="=http,https"   # tests only
mkdir -p "$SU_DIR" "$APPS"
fail() { echo "FAIL $*"; exit 1; }
step() { echo "STEP $1" > "$SU_DIR/progress"; }
cancelled() { [ -f "$SU_DIR/cancel" ]; }
free_kb() { df -kP "$1" 2>/dev/null | awk 'NR==2 {print $4}'; }

download() { # url out  (curl first, wget only if curl fails; resumable .part)
    curl -fL --proto "$PROTO" --proto-redir "$PROTO" -A "$UA" --connect-timeout 10 \
         --max-time 900 -C - -o "$2.part" "$1" >/dev/null 2>&1 &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if cancelled; then kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; return 130; fi
        echo "BYTES $( { wc -c < "$2.part"; } 2>/dev/null || echo 0) ${3:-0}" > "$SU_DIR/progress"
        sleep 0.3
    done
    wait "$pid"; rc=$?
    if [ "$rc" != 0 ] && [ "$rc" != 33 ]; then
        cancelled && return 130
        wget -q -c -T 20 -O "$2.part" "$1" >/dev/null 2>&1 || return "$rc"
    fi
    return 0
}

case "$1" in
check)
    out="$2"; rm -f "$out.part"
    download "$UPDATE_URL" "$out" 0; rc=$?
    [ "$rc" = 130 ] && fail cancelled
    [ "$rc" = 0 ] || fail "network rc=$rc"
    size=$(wc -c < "$out.part")
    [ "$size" -gt 20 ] && [ "$size" -lt 65536 ] || fail "bad json size $size"
    head -c 1 "$out.part" | grep -q '{' || fail "not json"
    mv -f "$out.part" "$out" && echo "OK check $size" ;;
fetch)
    url="$2"; size="$3"; sha="$4"; out="$5"
    case "$url" in https://github.com/liu-yihong/Tern-TV/releases/download/*) ;;
                   *) [ "${TERN_SELFUPDATE_ALLOW_HTTP:-0}" = 1 ] || fail "url not allowed" ;; esac
    need=$(( size / 1024 * 3 + 4096 )); have=$(free_kb "$GAMEDIR")
    [ -n "$have" ] && [ "$have" -lt "$need" ] && fail "space need=${need}KB have=${have}KB"
    if [ -f "$out" ] && [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ]; then echo "OK fetch cached"; exit 0; fi
    download "$url" "$out" "$size"; rc=$?
    [ "$rc" = 130 ] && fail cancelled
    [ "$rc" = 0 ] || fail "network rc=$rc"
    step verify
    [ "$(wc -c < "$out.part")" = "$size" ] || { rm -f "$out.part"; fail "size mismatch"; }
    [ "$(sha256sum "$out.part" | cut -d' ' -f1)" = "$sha" ] || { rm -f "$out.part"; fail "sha256 mismatch"; }
    mv -f "$out.part" "$out" && echo "OK fetch $size" ;;
stage-app)
    zip="$2"; build="$3"; seq="$4"
    # Never write into the copy that is running; use the other slot.
    case "$APP_DIR" in "$APPS/a") slot=b ;; "$APPS/b") slot=a ;;
      *) sa=$(sed -n 's/^seq=//p' "$APPS/a/VERSION" 2>/dev/null); sb=$(sed -n 's/^seq=//p' "$APPS/b/VERSION" 2>/dev/null)
         if [ "${sa:-0}" -le "${sb:-0}" ]; then slot=a; else slot=b; fi ;; esac
    tmp="$SU_DIR/x"; rm -rf "$tmp" "$APPS/$slot.new"; mkdir -p "$tmp"
    step check-zip
    unzip -l "$zip" | awk 'NR>3 {print $4}' | grep -E '(^/|(^|/)\.\.(/|$))' && fail "unsafe path in zip"
    step unpack
    unzip -q -o "$zip" -d "$tmp" || fail "unzip"
    cancelled && fail cancelled
    step verify-files
    ( cd "$tmp" && grep '  ports/tern-tv/' manifest.sha256 | grep -v '  ports/tern-tv/gate3a-mpv/' \
        | sha256sum -c - >/dev/null 2>&1 ) || fail "file check"
    for f in run.sh src/tv.lua selfupdate.sh VERSION; do
        [ -f "$tmp/ports/tern-tv/$f" ] || fail "missing $f"; done
    grep -qx "build=$build" "$tmp/ports/tern-tv/VERSION" && grep -qx "seq=$seq" "$tmp/ports/tern-tv/VERSION" \
        || fail "VERSION does not match update info"
    step install
    mv "$tmp/ports/tern-tv" "$APPS/$slot.new" || fail "move"
    rm -rf "$APPS/$slot"                                   # the old, not-running slot
    mv "$APPS/$slot.new" "$APPS/$slot" || fail "commit"    # commit point
    printf '%s\n0\n' "$build" > "$APPS/trial.tmp" && mv -f "$APPS/trial.tmp" "$APPS/trial"
    # A full-edition device downloads only the lean app payload when the hardware
    # bundle is unchanged; keep the full edition's SOURCE.txt so About → 许可
    # does not show "Variant: lean" on a 完整版 install (uiux21 device finding).
    if [ "${TERN_HWDEC_BUNDLE:-0}" = 1 ] && [ -f "$GAMEDIR/SOURCE.txt" ] && grep -q 'Variant: full' "$GAMEDIR/SOURCE.txt" 2>/dev/null; then
        cp "$GAMEDIR/SOURCE.txt" "$APPS/$slot/SOURCE.txt" 2>/dev/null || true
    fi
    # The stub only changes when the release changes it; replace by rename.
    stub="${TERN_STUB_PATH:-$(dirname "$GAMEDIR")/../ports_scripts/tern-tv.sh}"
    if [ -f "$stub" ] && [ -f "$tmp/ports_scripts/tern-tv.sh" ] && ! cmp -s "$tmp/ports_scripts/tern-tv.sh" "$stub"; then
        cp "$tmp/ports_scripts/tern-tv.sh" "$stub.new" && mv -f "$stub.new" "$stub"; fi
    rm -rf "$tmp"; echo "OK stage-app $slot $build" ;;
stage-bundle)
    zip="$2"; id="$3"; tmp="$SU_DIR/x"; rm -rf "$tmp" "$GAMEDIR/gate3a-mpv.new"; mkdir -p "$tmp"
    step unpack; unzip -q -o "$zip" -d "$tmp" || fail "unzip"
    step verify-files
    ( cd "$tmp" && grep '  ports/tern-tv/gate3a-mpv/' manifest.sha256 | sha256sum -c - >/dev/null 2>&1 ) || fail "file check"
    [ "$(sha256sum "$tmp/ports/tern-tv/gate3a-mpv/SHA256SUMS" | cut -c1-12)" = "$id" ] || fail "bundle id mismatch"
    mv "$tmp/ports/tern-tv/gate3a-mpv" "$GAMEDIR/gate3a-mpv.new" || fail move
    : > "$GAMEDIR/gate3a-mpv.new/.ready"; rm -rf "$tmp"; echo "OK stage-bundle $id" ;;
*) fail "usage" ;;
esac
