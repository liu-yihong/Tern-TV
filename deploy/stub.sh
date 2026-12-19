#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Tern TV stub launcher: ports_scripts/tern-tv.sh. Small and stable; it only
# picks which installed copy of the app to run, then runs that copy's run.sh.
# Everything is inside main(): bash reads the whole function before running
# it, so replacing this file while it runs cannot corrupt the running copy.
main() {
    local GAMEDIR="${TERN_GAMEDIR:-/storage/roms/ports/tern-tv}"
    if [ -z "${TERN_GAMEDIR:-}" ] && [ -d /roms/ports/tern-tv ]; then GAMEDIR=/roms/ports/tern-tv; fi
    local APPS="$GAMEDIR/app" SLOG="$GAMEDIR/app/stub.log"
    mkdir -p "$APPS" 2>/dev/null
    seq_of()   { local v; v=$(sed -n 's/^seq=//p' "$1/VERSION" 2>/dev/null | head -n 1)
                 case "$v" in ''|*[!0-9]*) echo 0;; *) echo "$v";; esac; }
    build_of() { sed -n 's/^build=//p' "$1/VERSION" 2>/dev/null | head -n 1; }
    is_bad()   { [ -n "$1" ] && grep -qxF "$1" "$APPS/bad" 2>/dev/null; }
    usable()   { [ -f "$1/VERSION" ] && [ -f "$1/run.sh" ] && [ -f "$1/src/tv.lua" ] && ! is_bad "$(build_of "$1")"; }
    note()     { echo "$(date '+%m-%d %H:%M:%S') $*" >> "$SLOG" 2>/dev/null; }

    local restarts=0 pick best s c b n rc
    while :; do
        # 1. A staged hardware-decode bundle is swapped in while no mpv runs.
        if [ -f "$GAMEDIR/gate3a-mpv.new/.ready" ]; then
            rm -rf "$GAMEDIR/gate3a-mpv.old" 2>/dev/null
            if [ -d "$GAMEDIR/gate3a-mpv" ]; then mv "$GAMEDIR/gate3a-mpv" "$GAMEDIR/gate3a-mpv.old"; fi
            rm -f "$GAMEDIR/gate3a-mpv.new/.ready"
            mv "$GAMEDIR/gate3a-mpv.new" "$GAMEDIR/gate3a-mpv" && note "bundle swapped in"
        fi
        # 2. Run the newest usable copy: slot a, slot b, or the base install.
        pick=""; best=-1
        for c in "$APPS/a" "$APPS/b" "$GAMEDIR"; do
            if usable "$c"; then s=$(seq_of "$c"); if [ "$s" -gt "$best" ]; then best=$s; pick=$c; fi; fi
        done
        if [ -z "$pick" ]; then
            note "no usable copy (base without VERSION?); running base as legacy"
            pick="$GAMEDIR"
        fi
        # 3. Trial: a freshly installed build must reach its first render.
        b=$(build_of "$pick")
        if [ -n "$b" ] && [ -f "$APPS/trial" ] && [ "$(sed -n 1p "$APPS/trial")" = "$b" ]; then
            n=$(sed -n 2p "$APPS/trial"); case "$n" in ''|*[!0-9]*) n=0;; esac; n=$((n + 1))
            if [ "$n" -gt 2 ]; then
                note "build $b failed to start twice; marking bad"
                echo "$b" >> "$APPS/bad"; printf '%s\n' "$b" > "$APPS/rolled_back"
                rm -f "$APPS/trial"; continue
            fi
            printf '%s\n%s\n' "$b" "$n" > "$APPS/trial.tmp" && mv -f "$APPS/trial.tmp" "$APPS/trial"
        fi
        note "run $pick (build=${b:-legacy} seq=$best)"
        TERN_GAMEDIR="$GAMEDIR" TERN_HOME="$GAMEDIR" TERN_APP_DIR="$pick" bash "$pick/run.sh"
        rc=$?
        note "run.sh rc=$rc"
        # 4. Exit code 75 = "restart me" (after an update or a rollback).
        if [ "$rc" = 75 ] && [ "$restarts" -lt 5 ]; then restarts=$((restarts + 1)); continue; fi
        return "$rc"
    done
}
main "$@"; exit $?
