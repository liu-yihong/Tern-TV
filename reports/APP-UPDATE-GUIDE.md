# Tern TV — in-app update: implementation guide

**For:** `liu-yihong/Tern-TV`, git `8237f1b` (`Config.APP_BUILD = "uiux17"`), 2026-12-19.
**Scope:** a guide only; no project files were changed. The three code listings (stub launcher, `selfupdate.sh`, `selfupdate.lua`) are working sketches. I ran the two shell scripts on Linux against a local test server (results in §11). None of it has run on the handheld yet.

> **Implementation status (uiux18, 2026-12-20):** implemented in the tree — see [docs/selfupdate.md](../docs/selfupdate.md) for the shipped user flow, `tern-update.json`, slots/stub/trial/rollback, settings/About, release/build commands and the deferred phase-3 limits. This file is **kept as the design record** (git `8237f1b`, `uiux17` basis); where it differs from the implementation, `docs/selfupdate.md` and the code/tests are authoritative. In particular: `APP_SEQ`/`min_seq` are 18, `bundle_id` is `e02791f8e6bf` for the unchanged bundle (computed from the shipped **filtered** `gate3a-mpv/SHA256SUMS`, not the tarball prefix), the old-name uiux16 source archive is reused, and the optional §2.5 licence-file move was not done.

## Summary

- **What to check:** GitHub **Releases**, not the `main` branch. Each release gets one extra small file, **`tern-update.json`**, at a fixed name. The app reads it through the stable link `releases/latest/download/tern-update.json`.
- **What to download:** the zips you already publish. The **lean zip (≈3.7 MB) is the app update for everyone**. A full install downloads the 27.6 MB full zip only when the hardware-decode bundle has actually changed.
- **How to install safely:** two side-by-side app copies (**slot `a` and slot `b`**) next to your manual install, plus a tiny, stable **stub launcher** that runs the newest working copy. An update is unpacked into the copy that isn't running. It goes live at the next start, and the stub rolls it back automatically if it fails to start twice. Your settings, favourites and other state files stay where they are and are never touched.
- **Restart or not:** the update applies with a **soft restart**: mpv quits with exit code 75 and the stub starts the new copy at once. Cold start to the list measures **274 ms** (your `docs` benchmark), and the app reopens the channel that was playing. True restart-free hot reload is possible for Lua-only changes, but it's a lot of risk for the ~0.3 s it saves. I'd ship "apply now or at a natural break" first; the appendix has the hot-reload design if you still want it.

| Phase | What ships | Risk |
|---|---|---|
| 0 | Device checks (§12) | none |
| 1 | Release side: `VERSION`, `APP_SEQ`, `tern-update.json`; stub + `run.sh` split; slot-aware paths. Shipped as one **manual** release | low |
| 2 | `selfupdate.sh` + `selfupdate.lua`: check, download, verify, stage, restart, trial and rollback | medium |
| 3 | Bundle updates for full installs; "下载硬件解码组件" for lean installs; optional signature and mirrors | medium |

---

## 1. What exists today, and what it means for the design

| Fact (from the repo) | Consequence |
|---|---|
| Releases are published with fixed assets, e.g. `uiux16`: `…-full.zip`, `…-lean.zip`, `.sha256` sidecars, `SHA256SUMS`, source tar. Anonymous `releases/latest/download/<name>` links resolve | No new hosting is needed. Add one fixed-name asset, `tern-update.json` |
| Every zip has `manifest.sha256` covering every payload file, and `sha256sum -c manifest.sha256` has already been run on the handheld | Per-file verification after unpacking comes for free |
| `unzip -o … -d /storage/roms` and `unzip -p` already run on the handheld; `update_sources.sh` already downloads over HTTPS with `curl` (falling back to `wget`) | No new binaries are needed on the device |
| `/storage/roms` is **exFAT** (`mount` in `verification/audit2-device-20261218/INDEX.md`) | No symlinks and no meaningful `chmod`. Use **directory renames** and small text files, not a `current -> a` symlink |
| The lean zip has the whole app; the full zip = lean + `ports/tern-tv/gate3a-mpv/` | Lean zip = app update for both editions. Full zip only when the bundle changed |
| `tern-tv.sh` restarts mpv in a loop and exits on `rc=0`; mpv's output is piped through `awk` with `pipefail` | `mp.command("quit 75")` reaches the launcher as `RC=75`, so the launcher can tell "restart for update" apart from a crash |
| `tv.lua:8` sets `package.path` from `TERN_HOME`. `bitmap.lua` loads `glyphs_fallback` lazily (`pcall(require, …)` inside a function) | Code and state must be separated (`TERN_APP_DIR` vs `TERN_HOME`). Overwriting `src/` in place under a running app could mix versions, because a lazy `require` would load the *new* file into the *old* app. Slots avoid this |
| `autoupdate.lua` already exists and updates **channel sources** (`自动更新节目源`) | Name the new feature **应用更新** and the module `selfupdate.lua`, so the two never get confused |
| `Config.APP_VERSION = "2026.12.19"`, `Config.APP_BUILD = "uiux17"` | Add an integer **`Config.APP_SEQ = 17`** for comparisons. Never compare the strings |

**Why releases and not `main`:**
- There is no git on the device.
- `main` carries unreleased and unverified work.
- Release assets are already built, verified with `--verify` and hashed.
- The `latest/download` link needs no API call, so the 60 requests/hour limit for anonymous API calls doesn't apply.

---

## 2. Release side

### 2.1 A `VERSION` file in every build

`tools/build_release.py` writes `ports/tern-tv/VERSION` into both zips (it is listed in the manifest like any other file):

```
build=tern-tv-beta-20261220-uiux18
seq=18
version=2026.12.20
label=uiux18
commit=<git sha>
```

`seq` comes from `Config.APP_SEQ`. `--verify` should check three things:
- `VERSION` matches `config.lua`;
- `seq` is greater than the previous release's `seq` (read the previous `tern-update.json` from `release/`);
- `ports/tern-tv/run.sh` and `ports/tern-tv/selfupdate.sh` are present.

### 2.2 Split the launcher

| Zip path | Source | Role |
|---|---|---|
| `ports_scripts/tern-tv.sh` | new `deploy/stub.sh` (§4) | ES entry. Small, rarely changes. Picks a copy and runs it |
| `ports/tern-tv/run.sh` | today's `deploy/tern-tv.sh`, made slot-aware (§5) | The real launcher, versioned with the app |
| `ports/tern-tv/selfupdate.sh` | new (§6) | Download, verify and stage |

### 2.3 `tern-update.json` (fixed asset name, ≤ 64 KB)

```json
{
  "schema": 1,
  "build": "tern-tv-beta-20261220-uiux18",
  "seq": 18,
  "version": "2026.12.20",
  "label": "uiux18",
  "published": "2026-12-20T09:00:00Z",
  "min_seq": 18,
  "bundle_id": "cf9950a47e9b",
  "notes_zh": ["修复…", "新增…"],
  "assets": {
    "lean": { "url": "https://github.com/liu-yihong/Tern-TV/releases/download/uiux18/tern-tv-beta-20261220-uiux18-lean.zip",
              "size": 3737611, "sha256": "02b88e…" },
    "full": { "url": "https://github.com/liu-yihong/Tern-TV/releases/download/uiux18/tern-tv-beta-20261220-uiux18-full.zip",
              "size": 27587983, "sha256": "e47071…" }
  }
}
```

- **`seq`** is the only thing compared.
- **`min_seq`** is the oldest build that can self-update directly. Set it to the first self-updating release; older builds are told to install manually once.
- **`bundle_id`** is the first 12 hex characters of `sha256(gate3a-mpv/SHA256SUMS)`. That file already ships in the bundle, so the device can compute the same id without unpacking anything (`run.sh` exports it as `TERN_BUNDLE_ID`).
- **The URLs are tag-pinned** (`releases/download/<tag>/…`), not `latest/download/…`. Otherwise a release published while a device is downloading could give it a json from one release and a zip from the next.

`build_release.py --update-json` writes this file from the two zips and their `.sha256` sidecars.

### 2.4 Publish in the right order

The app must never see a `tern-update.json` whose zips are not uploaded yet:

```sh
TAG=uiux18; ID=tern-tv-beta-20261220-uiux18
gh release create "$TAG" --draft --title "Tern TV $TAG" --notes-file "release/$ID.release-notes.md" \
   "release/$ID-full.zip" "release/$ID-full.zip.sha256" \
   "release/$ID-lean.zip" "release/$ID-lean.zip.sha256" \
   release/SHA256SUMS "release/$ID-source.tar"
gh release upload "$TAG" release/tern-update.json   # last
gh release edit "$TAG" --draft=false --latest        # the switch is atomic
curl -fsSL https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-update.json | head -c 200
```

Prereleases are skipped by `latest`, so you can stage a test release as a prerelease and point a test device at it with `TERN_UPDATE_URL=…/releases/download/<tag>/tern-update.json`.

### 2.5 Licence texts follow the bundle

The lean zip leaves out the bundle-only texts (`MPP-*`, `libdrm-*`, `libdisplay-info-*` in `ports/tern-tv/licenses/`). After a slot update, a full install would still have them in the base copy, but it's cleaner to move them into `gate3a-mpv/licenses/` so they always travel with the binaries they describe.

---

## 3. On-device layout

```
/storage/roms/ports_scripts/tern-tv.sh     stub (§4)
/storage/roms/ports/tern-tv/               GAMEDIR = TERN_HOME (state lives here, unchanged)
  settings.txt goodlines.txt favorites.txt recents.txt resume.txt hidden_lines.txt
  sources_links.txt line_times.txt tern.log launcher.log …
  VERSION run.sh selfupdate.sh src/ assets/ fonts/ …   ← "base" copy = what a manual zip install writes
  gate3a-mpv/                                          ← one shared bundle (full edition)
  app/
    a/   VERSION run.sh selfupdate.sh src/ assets/ …  ← update slot
    b/   …                                             ← update slot
    trial        "<build>\n<attempts>"  — present until a new build has started once
    bad          build ids never to run again (rollback / failed starts)
    rolled_back  "<build>" — tells the app to show a rollback notice
    stub.log
  .selfupdate/   update.json, app.zip, full.zip, progress, cancel, last_check, resume_once
```

Rules:
- **The stub runs the newest usable copy:** the highest `seq` among `app/a`, `app/b` and the base, skipping builds listed in `bad`. A manual zip install with a higher `seq` therefore wins on its own, and a manual downgrade means removing `app/`.
- **The updater only writes into the slot that isn't running.** The running copy's files are never changed, so lazy `require`s stay consistent.
- **The commit point is one directory rename** (`app/b.new` → `app/b`). A power cut before it leaves a half-unpacked `b.new` that nobody runs. After it, the new copy is complete.
- **Disk use:** about 9 MB per copy (`src` 1.7 MB + `assets` 6.6 MB + small files), so ≈ 27 MB for base + two slots, plus the downloaded zip while updating.

**Migration:** the first release with this feature is installed manually as usual; the stub starts with only a base copy. Every later release arrives through the updater.

---

## 4. The stub launcher (`ports_scripts/tern-tv.sh`)

Its whole body sits in `main()`. Bash reads a function completely before running it, so the updater can replace this file (by rename) while it is running. I tested that by replacing the file with garbage mid-run: the running stub finished normally.

```bash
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
```

What it does on each pass:
1. Swaps in a staged bundle (`gate3a-mpv.new/.ready`) while no mpv is running. The old bundle stays as `gate3a-mpv.old` until the next update.
2. Picks the newest usable copy.
3. Counts trial starts. A new build that fails to reach its first render twice is added to `bad`, and the next-newest copy runs.
4. Runs that copy's `run.sh` with `TERN_GAMEDIR`, `TERN_HOME` and `TERN_APP_DIR`, and loops on exit code 75, at most 5 times per launch.

---

## 5. `run.sh`: changes from today's `deploy/tern-tv.sh`

| Today | Change |
|---|---|
| `GAMEDIR=…` detection at the top | `GAMEDIR="${TERN_GAMEDIR:-…existing detection…}"` and `APP_DIR="${TERN_APP_DIR:-$GAMEDIR}"` |
| `export TERN_HOME="$GAMEDIR"` | Keep it, and add `export TERN_APP_DIR="$APP_DIR"` |
| `--script="$GAMEDIR/src/tv.lua"`, `--input-conf="$GAMEDIR/fallback.conf"`, `-c "$GAMEDIR/tern.gptk"` | Use `$APP_DIR` for all three |
| `FONTCONFIG_FILE="$GAMEDIR/fonts.conf"`, and `fonts.conf` hard-codes `/storage/roms/ports/tern-tv/fonts` | Generate it per run: `printf '<?xml version="1.0"?>\n<fontconfig><dir>%s/fonts</dir><cachedir>/tmp/tern-fontcache</cachedir></fontconfig>\n' "$APP_DIR" > /tmp/tern-fonts.conf` and point `FONTCONFIG_FILE` at it. (fontconfig's `prefix="relative"` would also work, but the firmware's fontconfig version is unknown) |
| `HW_BUNDLE="$GAMEDIR/gate3a-mpv"` | Unchanged: the bundle is shared |
| — | `export TERN_BUNDLE_ID=$(sha256sum "$HW_BUNDLE/SHA256SUMS" 2>/dev/null \| cut -c1-12)` |
| Restart loop: `if [ "$RC" = "0" ]; then break; fi` | Put `if [ "$RC" = 75 ]; then exit 75; fi` **before** it, so an update restart isn't counted as a crash and doesn't trigger the hardware-decode fallback. The `EXIT` trap still kills gptokeyb and restores the backlight. The stub then starts the new copy, which starts gptokeyb again |

---

## 6. `selfupdate.sh` (in each copy, next to `update_sources.sh`)

It follows the same conventions as `update_sources.sh`: a progress file, a cancel file, one result line per command, `curl` first and `wget` only if `curl` fails.

```sh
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
    # The stub only changes when the release changes it; replace by rename.
    stub="$(dirname "$GAMEDIR")/../ports_scripts/tern-tv.sh"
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
```

Notes:
- **Allowlist:** `fetch` only accepts `https://github.com/liu-yihong/Tern-TV/releases/download/…`. Redirects to GitHub's download host are followed, HTTPS only.
- **Resumable downloads:** `-C -` with a `.part` file lets a dropped Wi-Fi connection resume instead of starting the 27 MB full zip again.
- **Free space:** checked before downloading. It requires about 3× the zip size: the zip, the unpacked copy and some margin.
- **Two hash checks:** the whole zip against the json, then every unpacked file against the zip's own `manifest.sha256`. `VERSION` must match the json's `build` and `seq`.
- **Paths:** any zip entry that is absolute or contains `..` is refused before unpacking.
- **Scope:** only `ports/tern-tv/**` (minus `gate3a-mpv/`) goes into the slot. `docs/`, `INSTALL.txt` and the root `manifest.json` stay out. A manual install today puts `manifest.json` straight into `/storage/roms`; the updater doesn't repeat that.

---

## 7. `selfupdate.lua` and where it plugs into `tv.lua`

```lua
-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV app updates (check, download, stage, restart). Sketch for the guide.
-- Not to be confused with autoupdate.lua, which updates the channel sources.
local M = {}

function M.new(env)
  local state, settings, Config, Util, log = env.state, env.settings, env.Config, env.Util, env.log
  local utils = require("mp.utils")
  local SU = Config.HOME .. "/.selfupdate"
  local api = {}
  local su = { phase = "idle" }      -- idle|checking|latest|available|downloading|ready|error
  state.selfUpdate = su

  local function script(args, cb)
    local cmd = { "sh", Config.APP_DIR .. "/selfupdate.sh" }
    for _, a in ipairs(args) do cmd[#cmd + 1] = tostring(a) end
    Util.run_subprocess_async(cmd, function(ok, res)
      local out = tostring(res and res.stdout or "")
      local last = ""
      for l in out:gmatch("[^\n]+") do last = l end
      cb(last:match("^OK") ~= nil, last)
    end, log)
  end

  local function edition() return os.getenv("TERN_HWDEC_BUNDLE") == "1" and "full" or "lean" end

  -- Which file to fetch: the lean zip carries the whole app; full installs also
  -- need the full zip, but only when the hardware-decode bundle changed.
  local function plan(info)
    local p = { app = info.assets and info.assets.lean }
    if edition() == "full" and info.bundle_id and info.bundle_id ~= os.getenv("TERN_BUNDLE_ID") then
      p.bundle = info.assets and info.assets.full
    end
    return p
  end

  function api.check(manual)
    if su.phase == "checking" or su.phase == "downloading" then return end
    su.phase, su.msg = "checking", "正在检查新版本…"; env.render()
    script({ "check", SU .. "/update.json" }, function(ok, last)
      Util.write_atomic(SU .. "/last_check", tostring(os.time()))
      if not ok then
        su.phase = "error"; su.msg = "无法连接更新服务器。请检查网络后重试；当前版本不受影响。"
        log("selfupdate: check failed: " .. last); env.render(); return
      end
      local f = io.open(SU .. "/update.json", "r"); local raw = f and f:read("*a") or ""; if f then f:close() end
      local info = utils.parse_json(raw)
      if type(info) ~= "table" or info.schema ~= 1 or type(info.seq) ~= "number" then
        su.phase = "error"; su.msg = "更新信息无法读取。请稍后再试。"; env.render(); return
      end
      if info.seq <= Config.APP_SEQ or (info.min_seq and Config.APP_SEQ < info.min_seq) then
        su.phase = "latest"
        su.msg = info.seq <= Config.APP_SEQ and ("已是最新版本 · " .. Config.APP_BUILD)
                 or "新版本需要先手动安装一次（见 GitHub 发布页）。"
        if manual then env.toast(su.msg) end
        env.render(); return
      end
      su.info, su.plan, su.phase = info, plan(info), "available"
      local bytes = (su.plan.app and su.plan.app.size or 0) + (su.plan.bundle and su.plan.bundle.size or 0)
      su.msg = string.format("新版本 %s · 下载 %.1f MB", tostring(info.label), bytes / 1048576)
      log("selfupdate: available " .. tostring(info.build) .. " bytes=" .. bytes)
      env.render()
    end)
  end

  local function poll()
    if su.phase ~= "downloading" then return end
    local f = io.open(SU .. "/progress", "r")
    if f then
      local line = f:read("*l") or ""; f:close()
      local done, total = line:match("^BYTES (%d+) (%d+)")
      if done and tonumber(total) > 0 then
        su.msg = string.format("正在下载 %d%% · B 取消", math.floor(tonumber(done) * 100 / tonumber(total)))
      elseif line:match("^STEP") then su.msg = "正在校验和安装…" end
      env.render()
    end
    mp.add_timeout(0.5, poll)
  end

  function api.download()
    if su.phase ~= "available" then return end
    local info, p = su.info, su.plan
    su.phase = "downloading"; os.remove(SU .. "/cancel"); poll()
    local function done(ok, last)
      if ok then
        su.phase = "ready"; su.msg = "新版本已准备好。重启 Tern TV 即可使用（约 1 秒，会回到当前频道）。"
      else
        su.phase = "error"
        su.msg = last:find("cancelled") and "已取消下载。" or
                 last:find("space") and "存储空间不足，无法安装新版本。" or
                 "下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。"
      end
      log("selfupdate: " .. last); env.render()
    end
    script({ "fetch", p.app.url, p.app.size, p.app.sha256, SU .. "/app.zip" }, function(ok, last)
      if not ok then return done(false, last) end
      script({ "stage-app", SU .. "/app.zip", info.build, info.seq }, function(ok2, last2)
        if not ok2 or not p.bundle then return done(ok2, last2) end
        script({ "fetch", p.bundle.url, p.bundle.size, p.bundle.sha256, SU .. "/full.zip" }, function(ok3, last3)
          if not ok3 then return done(false, last3) end
          script({ "stage-bundle", SU .. "/full.zip", info.bundle_id }, done)
        end)
      end)
    end)
  end

  function api.cancel()
    if su.phase == "downloading" then
      local f = io.open(SU .. "/cancel", "w"); if f then f:write("cancel\n"); f:close() end
    end
  end

  -- Restart into the new copy: remember what is playing, then exit with 75.
  function api.restart_now()
    local cur = state.playing and state.current
    Util.write_atomic(SU .. "/resume_once", cur and ("key=" .. tostring(cur.key) .. "\nline=" .. tostring(state.lineIndex or 1) .. "\n") or "list\n")
    env.save_settings(); env.save_resume()
    mp.command("quit 75")
  end

  -- Called once after the first successful render of this run.
  function api.on_started()
    os.remove(Config.HOME .. "/app/trial")            -- this build started: trial passed
    local rb = io.open(Config.HOME .. "/app/rolled_back", "r")
    if rb then
      local b = rb:read("*l") or ""; rb:close(); os.remove(Config.HOME .. "/app/rolled_back")
      env.toast("新版本启动失败，已恢复到 " .. Config.APP_BUILD .. "。")
      log("selfupdate: rolled back from " .. b)
    end
    local ro = io.open(SU .. "/resume_once", "r")
    if ro then
      local txt = ro:read("*a") or ""; ro:close(); os.remove(SU .. "/resume_once")
      env.toast("已更新到 Tern TV " .. Config.APP_VERSION .. " (" .. Config.APP_BUILD .. ")")
      local key, line = txt:match("key=([^\n]+)\nline=(%d+)")
      if key then env.play_by_key(key, tonumber(line)) end
    end
  end

  -- Automatic check: at most once a day, a while after start-up, never while busy.
  function api.maybe_auto_check()
    if not settings.app_update_check then return end
    local f = io.open(SU .. "/last_check", "r"); local t = f and tonumber(f:read("*l")) or 0; if f then f:close() end
    local age = os.time() - t                -- a clock that jumped back counts as "due"
    if (age >= 0 and age < 24 * 3600) or state.updateBusy or state.playing then return end
    api.check(false)
  end

  return api
end

return M
```

The names `env.toast`, `env.play_by_key`, `env.save_resume`, `state.current` and `state.lineIndex` are placeholders. Map them to what `tv.lua` already has (`Overlays.toast`, the resume writer at `tv.lua:471`, the play function).

**Integration points:**

| File | Change |
|---|---|
| `config.lua` | `Config.APP_DIR = os.getenv("TERN_APP_DIR") or Config.HOME` and `Config.APP_SEQ = 17` (bump with `APP_BUILD`) |
| `tv.lua:8` | `package.path = (os.getenv("TERN_APP_DIR") or os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv") .. "/src/?.lua;" .. package.path` |
| `autoupdate.lua` (two calls) | `Config.HOME .. "/update_sources.sh"` → `Config.APP_DIR .. "/update_sources.sh"` |
| `tv.lua` near the other modules (~line 208) | `local SelfUpdate = require("selfupdate").new(Ctx)`. Call `SelfUpdate.on_started()` once after the first successful `render()`, and `mp.add_timeout(15, SelfUpdate.maybe_auto_check)` at the end, next to `AutoUpdate.run` |
| `settings` / `save_settings` | New key `app_update_check=1` (default on) |
| Settings → 维护 | Rows described in §8 |
| 关于 (`modernview.lua:392`, `retroview.lua:526`) | Add `程序: app/b · uiux18` (from `Config.APP_DIR`) and `检查新版本：A` |
| Keys | While `state.selfUpdate.phase == "downloading"`, B (`x`) calls `SelfUpdate.cancel()`, as in the source-update screen |
| `tests/mp_stub.lua` | Add `mp.utils.parse_json`. The harness is Python + lupa, so a thin bridge to Python's `json.loads` is enough |

---

## 8. UI and copy

The wording follows the earlier UI-UX rules: verb-first buttons, no blame, and every failure says the current version still works.

| Where | Item | Text |
|---|---|---|
| 设置 → 维护 | Action row | **检查新版本** · value `已是最新 · uiux17` / `有新版本 uiux18` / `检查中…` · description `从 GitHub 发布页检查 Tern TV 新版本。` |
| 设置 → 维护 | Toggle | **自动检查新版本** · `开` · `每天最多检查一次，只下载你确认的更新。` |
| 设置 → 维护 | Action row (only when an older copy exists) | **回退到上一版本** · value `uiux17` |
| Main menu | Badge | `设置 ●` while an update is available. Nothing pops up during playback |
| Dialog (state.confirm style) | Update available | Title `新版本 uiux18` · up to three lines from `notes_zh` · `下载 3.6 MB` · buttons `稍后` / `下载并安装` |
| Same dialog | Downloading | `正在下载 42% · B 取消`, then `正在校验和安装…` |
| Same dialog | Ready | `新版本已准备好。重启 Tern TV 即可使用（约 1 秒，会回到当前频道）。` · buttons `下次启动时` / `立即重启` |
| Toast after restart | | `已更新到 Tern TV 2026.12.20 (uiux18)` |
| Toast after rollback | | `新版本启动失败，已恢复到 uiux17。` |
| Errors | network | `无法连接更新服务器。请检查网络后重试；当前版本不受影响。` |
| | checksum / unpack | `下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。` |
| | space | `存储空间不足：需要 12 MB，可用 5 MB。` |
| | too old | `新版本需要先手动安装一次（见 GitHub 发布页）。` |
| Rollback confirm | | Title `回退到 uiux17？` · `当前版本 uiux18 将不再自动启动。` · buttons `取消` / `回退并重启`. This adds the current build to `app/bad`, then quits with 75 |

For full installs where the bundle changed, the size shown is the sum (`下载 29.9 MB`), with a second line `包含硬件解码组件更新`. The same machinery can later give the lean edition's dimmed hardware-decode row an action: `下载硬件解码组件（约 26 MB）` (fetch the full zip, then `stage-bundle`).

---

## 9. Restarting without losing your place

- **`立即重启`:**
  1. Save settings and resume.
  2. Write `.selfupdate/resume_once` (channel key and line).
  3. `quit 75`.
  4. The stub starts the new copy. `on_started()` deletes `app/trial`, skips the splash, plays the same channel and line, and shows the toast.

  The only gap is mpv's restart plus reopening the stream.
- **`下次启动时`:** nothing else happens; the new copy is picked at the next launch.
- **Natural break:** while a channel is playing, keep the "ready" state silently and show it the next time the user opens the list or the menu. Never interrupt playback for an update.
- **Restart-free:** see the appendix. It only works for Lua-only releases; a new bundle or a changed `tern.gptk` still needs a process restart.

---

## 10. Failure handling

| Event | Result |
|---|---|
| No network / GitHub unreachable | `FAIL network`; message; retry later. Nothing on disk changes |
| Download interrupted | `.part` kept; the next try resumes (`-C -`) |
| Wrong size or hash, tampered or truncated zip | `.part` deleted, `FAIL`; nothing staged |
| A file inside the zip altered | `sha256sum -c` against the zip's manifest fails; nothing staged |
| Disk full | Refused before downloading |
| Power cut while unpacking | `app/<slot>.new` is incomplete and never runs; the next update deletes it |
| Power cut after the commit rename | The new slot is complete; it runs next time, on trial |
| New build crashes at start | Two failed trial starts → `bad` → previous copy runs, with a rollback toast |
| New build runs but behaves badly | User picks `回退到上一版本` |
| Manual install of a newer zip | Its higher `seq` makes the base copy win on its own |
| Source update running at the same time | `maybe_auto_check` skips while `state.updateBusy`; the manual check is allowed (it's a 1 KB request) |
| Clock reset (no RTC or NTP yet) | A negative age counts as "due"; at worst one extra check |
| Older build than the release's `min_seq` | Told to install manually once |
| Rollback after a state-format change | Keep state formats readable by the previous release (`CACHE_VERSION` already rebuilds caches). If a release must break this, raise `min_seq` and note it in the release notes |

**Authenticity (optional, phase 3):**
- **Today's trust chain:** HTTPS to `github.com`, plus a sha256 taken from a json fetched over the same channel. That protects against corruption, but not against someone who controls your GitHub account.
- **To harden it:** sign `tern-update.json` and check the signature on the device. Check first with `command -v openssl`. If it's available, an ECDSA P-256 key and `openssl dgst -sha256 -verify pub.pem -signature tern-update.json.sig` are enough. If not, build a small static `minisign` (ISC licence) in your existing GitHub build workflow and ship it in `bin/`.
- **Mirrors:** with a signature in place, mirrors become safe. A json and zip fetched from any mirror are verified against a key that ships inside the app. That helps if `github.com` downloads are slow on your network: the json could carry a `mirrors` list, and the allowlist in `fetch` would accept those hosts only when the signature checks out.

---

## 11. Tests

**What I ran here** (Linux, bash/dash, Info-ZIP unzip; **not** the handheld):

| Script | Checks | Result |
|---|---|---|
| Stub | base only; newer slot wins; newer manual install beats an older slot; broken trial build tried twice, then marked `bad` and the previous slot used with `rolled_back` written; `rc 75` restarts and then exits; bundle swap; `bad` build skipped; half-staged slot without `VERSION` ignored; file replaced while running | 10/10 pass |
| `selfupdate.sh` (local HTTP server, test-only `TERN_SELFUPDATE_ALLOW_HTTP=1`) | `check` OK; `fetch` OK; wrong sha256 → `FAIL sha256 mismatch`; `stage-app` into `a` with trial written and stub replaced; running from `a` stages into `b`; json/VERSION mismatch refused; file altered inside the zip → `FAIL file check`; cancel → `FAIL cancelled`; `stage-bundle` OK; wrong bundle id refused; stub swaps the bundle in | all as expected |
| `selfupdate.lua` | Syntax checked with `luajit -bl` | — |

**What to add to the project:**
- **Lua harness:**
  - `seq` comparison, `min_seq`, bad json, schema mismatch;
  - the plan (lean: app only; full with the same bundle: app only; full with a new bundle: app + full zip);
  - progress text, cancel, error copy;
  - `on_started` (trial removed, rollback toast, `resume_once` plays the channel, splash skipped);
  - auto-check gating (24 h, negative age, busy, playing, toggle off);
  - the 维护 rows and the About line in both renderers.
- **Shell tests:** port the two test scripts above into `tests/` (they need only bash, `unzip`, `python -m http.server`). Add a `kill -9` at each step of `stage-app` followed by a stub run, to prove that every interruption point leaves a runnable copy.
- **`build_release.py --verify`:**
  - `VERSION` present and matching `Config`;
  - `run.sh`, `selfupdate.sh` and the stub present;
  - the `tern-update.json` sizes and hashes match the zips;
  - the json URLs are tag-pinned.

---

## 12. Device checks before phase 2

1. `unzip 2>&1 | head -2` and `unzip -l <lean zip> | head`: which unzip it is, and whether the listing format matches the `awk` in `stage-app`.
2. `curl --version | head -1`: `--proto`/`--proto-redir` support. If missing, drop the two flags; the URL allowlist still applies.
3. `echo x | sha256sum -c -` style input from stdin, and `df -kP /storage/roms`.
4. GitHub speed from the handheld's own Wi-Fi: `curl -sL -o /dev/null -w '%{http_code} %{size_download} %{time_total}s\n' https://github.com/liu-yihong/Tern-TV/releases/latest/download/<current lean zip>`.
5. exFAT behaviour: run the stub-replacement test from §11 on `/storage/roms`, and rename a directory while a file inside it is open.
6. `quit 75` passthrough: launch with a one-line test script calling `mp.command("quit 75")` and check `launcher.log` shows `mpv exit rc=75`.
7. A full phase-2 dress rehearsal with a prerelease and `TERN_UPDATE_URL`: update, `立即重启`, rollback (break `tv.lua` in the test release), power-off during unpacking.

---

## Appendix: restart-free hot reload (Lua-only releases)

It's possible because mpv keeps playing while Lua code is replaced. It isn't the first choice, because every piece of state and every callback must be torn down and rebuilt correctly, or the app ends up half old and half new.

- **Bootstrap:** `tv.lua` becomes a ~40-line loader that never changes. It loads `app.lua` from `TERN_APP_DIR` through a **registry** that wraps every hook the app makes:
  - `mp.add_key_binding` / `add_forced_key_binding` → `remove_key_binding`;
  - `observe_property` → `unobserve_property`;
  - `register_event` → `unregister_event`;
  - `add_timeout` / `add_periodic_timer` → `timer:kill()`;
  - `register_script_message` → `unregister_script_message`;
  - async commands (`command_native_async`) → `abort_async_command`.
- **Reload sequence:**
  1. The new copy is staged into the other slot, as above.
  2. The old app returns a hand-over table (current channel and line, volume, screen, settings, search text).
  3. The registry tears everything down, and `osd-overlay` / `overlay-remove 55` clear the screen.
  4. `package.loaded[...]` is cleared for every app module, and `package.path` is switched to the new slot.
  5. The new `app.lua` starts with the hand-over table and adopts the stream that is already playing (it reads `path` instead of calling `loadfile`).
- **Traps:**
  - **`ffi.cdef` cannot redefine** a struct in the same LuaJIT state. `bitmap.lua` uses FFI, so its declarations must move to the bootstrap or be guarded with `pcall`.
  - **Upvalues** in closures still held by mpv (a forgotten timer) keep running old code.
  - **Async subprocess callbacks** (the source updater, line checks) can fire after teardown.
  - **The stub's trial accounting** doesn't see a hot reload, so the loader must run its own health check and reload the previous slot on failure.
- **Gain:** no stream reconnect, and nothing else. The cost is a large refactor and a new class of "half-reloaded" bugs. I'd only do this after phases 1–3 have run for a while.
