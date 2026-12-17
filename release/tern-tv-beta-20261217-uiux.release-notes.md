# Tern TV beta 2026-12-17 — audit + UI/UX revision (not yet device-accepted)

**Build:** `tern-tv-beta-20261217-uiux`  
**ZIP SHA-256:** `295e731de87f4813911e92b9f51e4066b31b7a4101ec6ef920ca90e7e7b67ecb`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

This build includes the full audit remediation **and** the `UI-UX.md` revision (which replaces audit U1–U13 and adds U14–U17). It is **not** an accepted release and has **not** been installed or run on the NGP45HT. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and the rollback target.

## UI/UX highlights

- `src/ui.lua` shared primitives: RGB palette, mixed Liberation Sans + Droid Sans Fallback text (CJK 1.2×), measured fit/wrap, shared scrolling list with position bar, yellow focus bar with dark text, 60 px buttons, yellow-key hint bar.
- Channel list: 13 rows × 44 px, source-name title, group position, number/`►` last played/`♥` favourite, `N 线路`/`限地区`/`非全天` values, 4-line full-name side panel (no URL).
- All groups picker (content groups with counts), `全部分组`; line picker shows `线路 i` + host and opens on remembered line; source picker shows `共 N 个`, `►` current and channel counts.
- Playback zones: banner top-left, 7-row `播放信息` top-right, centre connecting (after 0.3 s) / buffering (after 1 s, countdown) / paused cards, lower-centre volume or short message (2.5 s), hints bottom. SELECT cycles hints → hints+info → hidden; fast zapping coalesces 0.5 s bursts; analog sticks use `i/k/j/m` and are ignored in playback.
- Failure card `<name> 暂时无法播放` with reason, hint and `重新连接`/`播放下一个频道`/`返回列表` (retry line 1); first-run card `还没有节目源` with `下载推荐源`/`输入链接`/`退出`, progress and auto-open `guovin_api`.
- Settings: four tabs (播放/列表/外观/维护) with L1/R1; focused row `← value →` and explanation; A toggles on/off rows; scanlines hidden in modern, splash hidden in modern/mono; hardware-decode help line names the decoder in use.
- Add source: starts with `https://`, shortcut row inserted with L1/R1, B keeps a draft, revised bad-download wording.
- Retro: underlined current tab instead of fill, same content/wording as modern, scrolling lists, raised weak colours (amber dim C88200, green dim 6EC86E, DOS danger FFAAAA); `THEMES` now generated from `Bitmap.PAL`.
- Noto Sans SC (an interim audit experiment) was removed; the release ships only the four bundled fonts and their licence texts.

## Audit highlights retained

Cache mtime/size + CACHE_VERSION 2; EOF reconnect + buffering failover + network timeout; UTF-8/parse fallback + `fallback.conf`; async source add/update with cancel/progress and strict curl/wget status; playlist-entry event filtering and playback-restart; atomic state files, debounced volume, trimmed log; key/group resume fallback; URL allowlist; log redaction; row/login group fixes; FFI mode; gptokeyb backoff; unique non-overwriting builds excluding samples/probes; git history; THIRD_PARTY notice.

## Verification

- Off-device LuaJIT/mpv-stub suite: **113/113 pass** (`tests/run_tests.py`: 61 audit + 34 UI-UX/extras + 18 modules).
- Baseline: the 61-test audit suite against the shipped pre-fix code = 4 pass / 52 fail / 5 error.
- Release verification: `python tools/build_release.py --verify release/tern-tv-beta-20261217-uiux.zip` — 158 payload files, manifest/CRC/SHA/exec bits OK; excludes `gate3a-mpv/samples` and `run_mpv_probe.sh`; no Noto font or test video.
- Device regression scripts `spike/p4b_regression.sh` and `spike/p11_feature_regression.sh` were updated for tabbed settings and the new SELECT cycle but not run in this sandbox.

## Still needs the handheld

1. Hold D-pad ↓ in a long list; confirm repeat and fast-zap feel (U1/U9).
2. Play, turn Wi-Fi off — confirm `网络较慢，正在缓冲`, countdown and switch timing (F2).
3. Repeat the 10-minute soak with 32 MiB / 0 back buffer (F12).
4. Put a broken playlist at the saved source and press START; confirm fallback `q quit` exits the dead UI (F3).
5. Read Small text at holding distance, compare `[bench]` render times, and test the revised button map with a first-time user; check HDMI margins (UI-UX §9).
6. Eyeball focus/detail wrap/volume/info cards and the hardware-decode label at 1024×768 (F18/U2/U4/U5/U6/U10).

## Install / rollback

Follow `deploy/INSTALL.txt` (included in the zip). State files in `/storage/roms/ports/tern-tv/` are not in the zip and are not overwritten. Hardware decoding remains default OFF; keep `tern-tv-beta-20261217.zip` for rollback. `THIRD_PARTY.md` §2.6 still lists licence/source coverage gaps to resolve before wider publication.
