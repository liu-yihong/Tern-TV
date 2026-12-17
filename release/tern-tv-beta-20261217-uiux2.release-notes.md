# Tern TV beta 2026-12-17 — audit + UI/UX revision, device-tested (not yet accepted)

**Build:** `tern-tv-beta-20261217-uiux2` (final, supersedes the initial uiux candidate)  
**ZIP SHA-256:** `14a8d887c343a9bc174d17382a24bef90f63c230e1465de48e6918190ff0f4c4`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

This build includes the audit remediation and the full `UI-UX.md` revision, plus fixes from the first NGP45HT device pass on 2026-12-17. It is **not an accepted release**; see `docs/device-uiux-20261217.md`. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and rollback target.

## Device pass and fixes in uiux2

- Installed the release zip on the NGP45HT (EmuELEC 4.7, mpv 0.42 `rkmpp-copy`, original state `theme=amber`, `hwdec=1`), exercised the modern UI, playback/failure/first-run/settings/add-source flows and retro amber, then restored the original state and EmulationStation.
- Fixed **L1/R1 page crash**: `page_move` used a closure-local constant (`MODERN_LIST_SHOW`) that was nil at top level.
- Fixed **real-mpv event identity**: `file-loaded` and `playback-restart` carry no `playlist_entry_id` (only `start-file`/`end-file` do). They are now accepted after the matching start-file, so the connecting card clears and the 20 s watchdog no longer false-fails healthy playback.
- Fixed **tab strip overflow** on both modern and bitmap renderers; uses a measured window that fits and keeps the current tab + arrows visible.
- Fixed retro favourite marker (`♦` in bitmap, `♥` modern) and retro selected-value right margin.
- Verified on device: modern list/paging/groups/line picker, 7-row info, lower-centre volume/message, SELECT cycle, favourite toast, pause, fast-zap coalescing, failure card + next-channel, clean quit, all four settings tabs + hardware help, confirm, logs, sources, add-source shortcuts/draft, first-run buttons, amber retro list/settings; no Lua errors.
- Device regressions: `spike/p4b_regression.sh` **16/16 PASS**, `spike/p11_feature_regression.sh` **24/24 PASS** (updated for 300/270 rows, debounced saves and the new SELECT cycle).

## UI/UX highlights

- `src/ui.lua` shared primitives: RGB palette, mixed Liberation Sans + Droid Sans Fallback text (CJK 1.2×), measured fit/wrap, shared scrolling list, yellow focus bar with dark text, 60 px buttons, hint bar.
- Channel list 13 rows × 44 px, source title, group position, numbers/`►`/`♥`, `N 线路`/`限地区`/`非全天`, four-line full-name side panel; all-groups picker; line picker `线路 i` + host.
- Playback zones: banner top-left, 7-row `播放信息` top-right, delayed connecting/buffering cards, lower-centre volume/message, hints; SELECT hints → hints+info → hidden; 0.5 s fast-zap coalescing; analog sticks `i/k/j/m` ignored in playback.
- Failure card `<name> 暂时无法播放` with reason/hint and `重新连接`/`播放下一个频道`/`返回列表`; first-run `还没有节目源` card with three buttons; four settings tabs with `← value →` + explanations; add-source shortcuts and draft retention; §6 wording; U17 flag labels.
- Retro: underlined tab, same content/hints/wording, scrolling lists, raised weak colours; `THEMES` generated from `Bitmap.PAL`. Interim Noto font removed (four bundled fonts only).

## Verification

- Off-device LuaJIT/mpv-stub suite: **116/116 pass** (`tests/run_tests.py`: 64 audit + 34 UI-UX/extras + 18 modules). Baseline against pre-fix code: 4 pass / 55 fail / 5 error.
- Release zip verified by `tools/build_release.py --verify`: 159 payload files, manifest/CRC/SHA/exec bits OK; no test media/probe scripts/Noto.
- Device: 43 screenshots + p4b/p11 outputs in `tern-tv/verification/uiux-device-20261217/` (ignored local evidence); details in `docs/device-uiux-20261217.md`.

## Still needs the handheld

1. D-pad hold-repeat and analog-stick drift safety through gptokeyb (the pass used the raw keyboard injector).
2. Play, turn Wi-Fi off — `网络较慢，正在缓冲`, countdown and switch timing (F2).
3. 10-minute 32 MiB / 0 back-buffer soak (F12).
4. Broken playlist at the saved source → START/fallback `q quit` exit (F3).
5. First-time-user button-map test, HDMI crop margins, and Small-text readability at holding distance (UI-UX §9).

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved/restored on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback. `THIRD_PARTY.md` §2.6 licence/source coverage gaps remain to resolve before wider publication.
