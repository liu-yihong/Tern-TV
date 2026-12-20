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

# T4: a .part name is tied to one SHA-256, so an interrupted older download can
# never poison the first retry for a newer release (curl -C - would append).
part_name() { # out sha256 -> per-SHA .part next to the final file
    _pdir=${1%/*}; [ "$_pdir" = "$1" ] && _pdir=.
    _pbase=${1##*/}; _pstem=${_pbase%.zip}
    _psha=$(printf '%s' "$2" | cut -c1-12)
    printf '%s/%s-%s.zip.part\n' "$_pdir" "$_pstem" "$_psha"
}
# Clean stale per-SHA parts and legacy fixed-name parts once an update succeeds.
clean_parts() {
    rm -f "$SU_DIR"/app.zip.part "$SU_DIR"/full.zip.part "$SU_DIR"/update.json.part \
          "$SU_DIR"/app-*.zip.part "$SU_DIR"/full-*.zip.part 2>/dev/null
}
fail() {
    echo "FAIL $*"
    # T2: a stage-app failure after stage-bundle must leave no ready .new tree.
    if [ "${FAIL_CLEAN_BUNDLE:-0}" = 1 ]; then
        rm -rf "$GAMEDIR/gate3a-mpv.new"
        rm -f "$SU_DIR/SOURCE-full.staged"
    fi
    exit 1
}
step() { echo "STEP $1" > "$SU_DIR/progress"; }
cancelled() { [ -f "$SU_DIR/cancel" ]; }
free_kb() { df -kP "$1" 2>/dev/null | awk 'NR==2 {print $4}'; }

download() { # url out total part
    _durl="$1"; _dout="$2"; _dtotal="${3:-0}"; _dpart="$4"
    curl -fL --proto "$PROTO" --proto-redir "$PROTO" -A "$UA" --connect-timeout 10 \
         --max-time 900 -C - -o "$_dpart" "$_durl" >/dev/null 2>&1 &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if cancelled; then kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; return 130; fi
        echo "BYTES $( { wc -c < "$_dpart"; } 2>/dev/null || echo 0) $_dtotal" > "$SU_DIR/progress"
        sleep 0.3
    done
    wait "$pid"; rc=$?
    if [ "$rc" != 0 ] && [ "$rc" != 33 ]; then
        cancelled && return 130
        wget -q -c -T 20 -O "$_dpart" "$_durl" >/dev/null 2>&1 || return "$rc"
    fi
    return 0
}

case "$1" in
check)
    out="$2"; part="$out.part"; rm -f "$part"
    download "$UPDATE_URL" "$out" 0 "$part"; rc=$?
    [ "$rc" = 130 ] && fail cancelled
    [ "$rc" = 0 ] || fail "network rc=$rc"
    size=$(wc -c < "$part")
    [ "$size" -gt 20 ] && [ "$size" -lt 65536 ] || fail "bad json size $size"
    head -c 1 "$part" | grep -q '{' || fail "not json"
    mv -f "$part" "$out" && echo "OK check $size" ;;
fetch)
    url="$2"; size="$3"; sha="$4"; out="$5"
    case "$url" in https://github.com/liu-yihong/Tern-TV/releases/download/*) ;;
                   *) [ "${TERN_SELFUPDATE_ALLOW_HTTP:-0}" = 1 ] || fail "url not allowed" ;; esac
    need=$(( size / 1024 * 3 + 4096 )); have=$(free_kb "$GAMEDIR")
    [ -n "$have" ] && [ "$have" -lt "$need" ] && fail "space need=${need}KB have=${have}KB"
    if [ -f "$out" ] && [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ]; then clean_parts; echo "OK fetch cached"; exit 0; fi
    part=$(part_name "$out" "$sha")
    download "$url" "$out" "$size" "$part"; rc=$?
    [ "$rc" = 130 ] && fail cancelled
    [ "$rc" = 0 ] || fail "network rc=$rc"
    step verify
    [ "$(wc -c < "$part")" = "$size" ] || { rm -f "$part"; fail "size mismatch"; }
    [ "$(sha256sum "$part" | cut -d' ' -f1)" = "$sha" ] || { rm -f "$part"; fail "sha256 mismatch"; }
    mv -f "$part" "$out" && clean_parts && echo "OK fetch $size" ;;
stage-app)
    zip="$2"; build="$3"; seq="$4"; expect_bundle="${5:-}"
    FAIL_CLEAN_BUNDLE=0
    if [ -f "$GAMEDIR/gate3a-mpv.new/.ready" ] || [ -f "$GAMEDIR/gate3a-mpv.new/.staged" ]; then FAIL_CLEAN_BUNDLE=1; fi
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
    # AUDIT-7 U2: the staged bundle becomes .ready only after the app slot is
    # committed.  AUDIT-8 V3: .staged carries the expected bundle id; promote
    # only when the caller's expected id matches.  A stale/unknown tree (or an
    # old caller without the 5th arg) is removed, never promoted.
    if [ -f "$GAMEDIR/gate3a-mpv.new/.staged" ]; then
        _staged_id=$(cat "$GAMEDIR/gate3a-mpv.new/.staged" 2>/dev/null)
        if [ -n "$expect_bundle" ] && [ "$_staged_id" = "$expect_bundle" ]; then
            mv -f "$GAMEDIR/gate3a-mpv.new/.staged" "$GAMEDIR/gate3a-mpv.new/.ready" 2>/dev/null || true
        else
            rm -rf "$GAMEDIR/gate3a-mpv.new"
            rm -f "$SU_DIR/SOURCE-full.staged"
        fi
    fi
    # AUDIT-7 U7: keep this build's What's New with the build so a later check
    # overwriting .selfupdate/update.json cannot erase About -> Y.  The running
    # selfupdate.lua reads this slot file first and falls back to update.json.
    if [ -f "$SU_DIR/update.json" ]; then
        cp "$SU_DIR/update.json" "$APPS/$slot/WHATS_NEW.json" 2>/dev/null || true
    fi
    printf '%s\n0\n' "$build" > "$APPS/trial.tmp" && mv -f "$APPS/trial.tmp" "$APPS/trial"
    # T5: a full-edition install must carry the new build's full-variant SOURCE,
    # not the base install's old Build line. stage-bundle stashes the full zip's
    # SOURCE-full text; an app-only lean update uses its SOURCE-full.txt (rendered
    # for the full variant at build time). Keep the old base fallback for old zips.
    if [ "${TERN_HWDEC_BUNDLE:-0}" = 1 ] && [ -f "$GAMEDIR/SOURCE.txt" ] && grep -q 'Variant: full' "$GAMEDIR/SOURCE.txt" 2>/dev/null; then
        if [ -f "$SU_DIR/SOURCE-full.staged" ] && grep -q "Build: $build " "$SU_DIR/SOURCE-full.staged" 2>/dev/null; then
            cp "$SU_DIR/SOURCE-full.staged" "$APPS/$slot/SOURCE.txt" 2>/dev/null || true
        elif [ -f "$APPS/$slot/SOURCE-full.txt" ]; then
            cp "$APPS/$slot/SOURCE-full.txt" "$APPS/$slot/SOURCE.txt" 2>/dev/null || true
        else
            cp "$GAMEDIR/SOURCE.txt" "$APPS/$slot/SOURCE.txt" 2>/dev/null || true
        fi
    fi
    rm -f "$SU_DIR/SOURCE-full.staged"
    # The stub only changes when the release changes it; replace by rename.
    # AUDIT-6 update fix: compare hashes in a nested if instead of `&& ! cmp -s`.
    # On the NGP45HT's /bin/sh the old one-line chain passed a stray ']' token
    # to cmp (`cmp: invalid --ignore-initial value ']'`), so stage-app wrote a
    # warning to stderr after committing; selfupdate.lua's last-line parser then
    # reported "download failed" even though the new slot was already staged.
    stub="${TERN_STUB_PATH:-$(dirname "$GAMEDIR")/../ports_scripts/tern-tv.sh}"
    if [ -f "$stub" ] && [ -f "$tmp/ports_scripts/tern-tv.sh" ]; then
        _newsha=$(sha256sum "$tmp/ports_scripts/tern-tv.sh" | cut -d' ' -f1)
        _oldsha=$(sha256sum "$stub" | cut -d' ' -f1)
        if [ "$_newsha" != "$_oldsha" ]; then
            cp "$tmp/ports_scripts/tern-tv.sh" "$stub.new" && mv -f "$stub.new" "$stub"
        fi
    fi
    rm -rf "$tmp"
    # T4: after the commit point the downloaded app zip is no longer needed;
    # also drop any stale full zip from an earlier failed bundle attempt.
    rm -f "$zip" "$SU_DIR/full.zip"
    clean_parts
    echo "OK stage-app $slot $build" ;;
stage-bundle)
    zip="$2"; id="$3"; tmp="$SU_DIR/x"; FAIL_CLEAN_BUNDLE=1
    rm -rf "$tmp" "$GAMEDIR/gate3a-mpv.new"; mkdir -p "$tmp"
    step unpack; unzip -q -o "$zip" -d "$tmp" || fail "unzip"
    step verify-files
    ( cd "$tmp" && grep '  ports/tern-tv/gate3a-mpv/' manifest.sha256 | sha256sum -c - >/dev/null 2>&1 ) || fail "file check"
    [ -f "$tmp/ports/tern-tv/SOURCE.txt" ] || fail "missing SOURCE.txt"
    [ "$(sha256sum "$tmp/ports/tern-tv/gate3a-mpv/SHA256SUMS" | cut -c1-12)" = "$id" ] || fail "bundle id mismatch"
    cp "$tmp/ports/tern-tv/SOURCE.txt" "$SU_DIR/SOURCE-full.staged" || fail "SOURCE.txt"
    mv "$tmp/ports/tern-tv/gate3a-mpv" "$GAMEDIR/gate3a-mpv.new" || fail move
    printf '%s' "$id" > "$GAMEDIR/gate3a-mpv.new/.staged" || fail "staged"
    rm -rf "$tmp"
    # T4: the full archive is consumed now; the staged SOURCE waits for stage-app.
    rm -f "$zip"
    clean_parts
    echo "OK stage-bundle $id" ;;
*) fail "usage" ;;
esac
