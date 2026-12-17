# Tern TV — Phase 1 progress

**Status: Phase 1e installed beta (2026-12-15).** Tern TV is now its own EmuELEC port (`Ports → Tern TV`) with the old TVLive install untouched.

## What exists (`src/`)

- `tv.lua` — the mpv-hosted entry script (stock mpv 0.34; run with the phase-0 env/options).
- `data.lua`, `library.lua` — pure-Lua playlist parsing/cache and rows/tabs/favourites/recents logic (same logic as the prior app's pure layer; no Love dependency).

## Working in the 1a smoke (device)

- Loads `/storage/roms/TV/guovin2.m3u` → **633 channels, 301 rows, 37 tabs** (parse-cache saved under the Tern data dir).
- ASS list UI: title, `源: guovin2 | 633 个频道 | 301 行`, 5-tab window with `< >`, selected row highlight, badges (`►N`, `♦`), right detail panel (name, group, lines, row position), footer hints.
- Keys: ↑↓ move, ←→ switch tab, A (`c`) play the selected row, Y (`f`) favourite toggle + toast, L1/R1 page (list) or zap prev/next (playing), X (`p`) **line picker in list** / next line while playing, L2/R2 volume, B (`x`) stop playback → list, START (`q`) quit from list.
- **Line picker** (Phase 1b) with `i/N url` rows and `● 记忆` marker; **goodlines.txt**; **watchdog (TERN_TIMEOUT, default 20 s) + auto-failover to next untried line on timeout/error** (all-lines-failed toast). See `verification/phase1b-notes.md`.
- **START menu** (Phase 1c): 节目源 · 设置 · 关于 · 退出. **Settings screen**: 连接超时 (10/15/20/30), 记忆可用线路, 显示序号, 清除记忆线路, 恢复默认设置 → `settings.txt`. **Source picker** scans `/storage/roms/TV/*.m3u`; switching resets to the new source (`live`: 445 channels). See `verification/phase1c-notes.md`.
- **Phase 1d**: confirm dialogs (clear goodlines / reset defaults / quit; default 取消), all-lines-failed dialog (播放失败/重试/返回), goodline removal after failure. See `verification/phase1d-notes.md`.
- `loadfile` → playback → `stop` → idle list in one mpv process (same state machine as phase 0). End-file → list redraw; error shows a toast.
- Screens: `verification/p1_list.png`, `p1_fav.png`, `p1_tab_next.png`, `p1_playing.png`, `p1_after_stop.png`; log `verification/p1a_dev_run.txt`.

## Not yet (next Phase 1 slices)

- Source refresh/add, visual/theme settings, more parity features.
- Device deployment / launcher path.
- Some UI polish and edge handling; see Phase 1b notes.
- Error dialogs / failover watchdog / goodline memory; full V5–V7-era UI behaviour (row details all-rows position, tab arrows during playback, etc.).
- Recents/favourites edge handling after filter changes, page scroll on tab switch, source switching.
- Retro themes (Phase 2) and a persistent deployment path for Tern TV; no device deployment yet (dev runs from `/tmp/tern1`).

## Notes

- `osd-overlay` `ass-events`: the data string is split on **newline**; each line is a separate Dialogue Text. Joining lines with `\N` makes them one event (all take one `\pos`) — use real newlines (`table.concat(out, "\n")`).
- Use the phase-0 launcher settings: SDL/KMSDRM env, `--idle=yes --force-window=immediate --vo=sdl --osc=no --osd-bar=no --input-default-bindings=no --load-scripts=no --ytdl=no`.
- Dev run: `TERN_HOME=/tmp/tern1 TERN_PLAYLIST=/storage/roms/TV/guovin2.m3u FONTCONFIG_FILE=/tmp/tern_fonts.conf`; fonts are still the existing device fonts during development.

## Phase 1e — install
Installed to `/storage/roms/ports/tern-tv` with launcher `/storage/roms/ports_scripts/tern-tv.sh` and a new EmuELEC gamelist entry **Tern TV**. See `docs/deployment.md` and `verification/phase1e-install-notes.md`.