# Tern TV — deployment (Phase 1e beta)

**Installed on 2026-12-15** as a new, separate port. The old TVLive port is untouched.

## Device paths

| Path | Contents |
|---|---|
| `/storage/roms/ports/tern-tv/src/` | `tv.lua`, `data.lua`, `library.lua` |
| `/storage/roms/ports/tern-tv/fonts/` | Liberation Sans, Droid Sans Fallback, subset Unifont + Fusion |
| `/storage/roms/ports/tern-tv/licenses/` | OFL / Apache font licences |
| `/storage/roms/ports/tern-tv/fonts.conf` | fontconfig pointing at the Tern TV `fonts` directory |
| `/storage/roms/ports/tern-tv/tern.gptk` | single gamepad→keyboard mapping for the whole session |
| `/storage/roms/ports_scripts/tern-tv.sh` | launcher (env + gptokeyb + one mpv process; capped restart) |
| `/storage/roms/ports_scripts/images/tern-tv.png` | port image |
| `/storage/roms/ports_scripts/gamelist.xml` | new entry `./tern-tv.sh` — name `Tern TV` |

Backup of the pre-Tern gamelist: `/storage/roms/ports_scripts/gamelist.xml.bak-tern-20261215`.
State files live under `/storage/roms/ports/tern-tv/` (settings.txt, goodlines.txt, favorites.txt, recents.txt, tern.log, launcher.log, .cache_*.dat).

## Launcher

Sets `SDL_VIDEODRIVER=kmsdrm`, `SDL_AUDIODRIVER=alsa`, Mali EGL/GLES drivers, `LD_LIBRARY_PATH` with libmali first, `FONTCONFIG_FILE`, `TERN_HOME`, `TERN_PLAYLIST`, the SDL gamecontroller DB;
starts gptokeyb with `tern.gptk`; then runs one stock `/usr/bin/mpv` with
`--no-config --idle=yes --force-window=immediate --fs --vo=sdl --hwdec=no --osc=no --osd-bar=no --input-terminal=no --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=$GAMEDIR/src/tv.lua`.
A non-zero mpv exit is restarted with a 3/min cap; rc=0 (退出 from the menu) exits the port. gptokeyb is cleaned on EXIT/TERM/INT.

## How it was installed

Files were uploaded via the dev helper (`work/tv_migration/bin/dev.py`) to the paths above; `chmod 755` on the launcher; the gamelist was patched offline with ElementTree and validated, copied into place while emustation was stopped, then ES was restarted.

## Verification

`verification/p1e_install_smoke.txt`, `p1e_install_state.txt`, `p1e_install_list.png`.
- launcher + tv.lua syntax OK; launched via `/storage/roms/ports_scripts/tern-tv.sh`; list rendered (633 channels/301 rows/37 tabs, CJK via own fonts.conf).
- key sequence: down → restart menu → 退出 → confirm → quit; `launcher.log` shows `mpv exit rc=0`; no player/gptokeyb left; ES active after restart.
- gamelist has 43 games incl. old `./电视直播.sh` and new `./tern-tv.sh`; old main hash unchanged (`a1e5a9c8…`).

## Notes

- Phase 4a adds `tools/build_release.py` (portable `release/tern-tv-beta-20261215.zip` with manifest) and `tools/deploy_to_device.py` (repeatable dev deploy via `work/tv_migration/bin/dev.py`; needs `TV_SSH_PW` env, does not overwrite state files). See docs/phase-4.md / deploy/INSTALL.txt.
- Tern TV reads playlists from `/storage/roms/TV` (currently guovin2.m3u + live.m3u).

## Audit remediation (Phase 16, 2026-12-17)

- The launcher now starts mpv with `--network-timeout=15`, `--input-conf="$GAMEDIR/fallback.conf"` (`q quit` when the Lua script is dead before binding keys), and `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0`. The gptokeyb supervisor backs off 0.3 s → 30 s and resets after 10 s of stable uptime.
- `tern.gptk` adds `= repeat` for the physical D-pad; both analog sticks use dedicated one-shot keys `i/k/j/m` (up/down/left/right). `tv.lua` treats those as arrows on the list only and ignores them during playback, so drift cannot change channel/line or write state.
- The installed tree also needs `fallback.conf`, `THIRD_PARTY.md`, `assets/` fonts and `assets/licenses/GPL-2.0.txt` — included in the release zip. `update_sources.sh` accepts optional progress/cancel paths and is driven asynchronously by the UI.
- UI/UX revision: `src/ui.lua` is now part of the app source; modern settings are four tabs (L1/R1); playback SELECT cycles hints → hints+info → hidden; analog sticks use dedicated `i/k/j/m` keys; the release ships no extra font file (Liberation Sans + Droid Sans Fallback are used at 1.2× by `U.text`).
- Off-device verification: `tests/run_tests.py` (see README for the current count and baseline). The audit's device checks (hold-↓ repeat, Wi-Fi-off stall, buffer soak, broken-playlist START fallback) and the UI/UX §9 checks were completed on the NGP45HT on 2026-12-17; see [device-uiux-20261217.md](device-uiux-20261217.md) and the README's Device checks section. See `docs/audit-remediation.md` and `docs/ui-ux-remediation.md` for per-finding evidence.
- Release build: `python tools/build_release.py --build-id <unique-id>`; it refuses to overwrite an existing zip, excludes `gate3a-mpv/samples` and probe scripts, and writes a sidecar `.sha256`. The audit build is `release/tern-tv-beta-20261217-audit.zip`.

## Hardware decode option (Gate 3b, 2026-12-17)

`设置 → 播放 → 硬件解码（实验）` is default off and requires a Tern restart; the help line below the list names the decoder currently in use. Gate3b also adds launcher automatic fallback to /usr/bin/mpv --hwdec=no on missing bundle or non-zero private-mpv exit. The approved optional bundle is installed at `/storage/roms/ports/tern-tv/gate3a-mpv` (system SDL 2.28.5; bundled SDL removed). See `docs/hardware-decode-gate3b.md` and `verification/gate3b_summary.txt`.
