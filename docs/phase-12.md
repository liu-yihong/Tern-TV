# Tern TV — Phase 12: input-loss diagnosis + launcher-log formatting (2026-12-16)

**Status: done** — gptokeyb crash root cause and the Phase 13 private-binary fix are in `docs/phase-13.md`. Two issues reported after Phase 11 were investigated. (1) The launcher tab had no per-line timestamps and raw mpv lines kept their leading spaces; fixed. (2) The app was not frozen — **gptokeyb had exited**, so physical gamepad input stopped while the Lua UI and mpv stayed alive and responsive. The launcher now supervises and auto-restarts gptokeyb and logs its exit code; hotkey handling is neutralised too.

## 1. 运行日志 · 启动器: timestamps and alignment
**Cause:** `build_log_view()` only understood Tern's own line format (`MM-DD HH:MM:SS …`). `launcher.log` lines are raw mpv output with no timestamps, so every launcher row had an empty time column; and mpv indents some lines (` built on …`, ` (+) Video …`), so the message column looked ragged.
**Fix:**
- **Launcher timestamps every output line** as it is written: `deploy/tern-tv.sh` starts with `set -o pipefail`, streams mpv stdout/stderr through a BusyBox awk filter `{ print strftime("%m-%d %H:%M:%S"), $0; fflush() }`, and timestamps its own `mpv start`, `mpv exit rc=…`, `gptokeyb started/exited`, and restart-cap lines. `mpv exit rc` remains the real mpv exit status thanks to `pipefail`.
- **Log viewer** (`src/tv.lua` → `build_log_view`): for `launcher.log`, it now (a) parses the leading per-line timestamp when present, (b) for old logs without timestamps falls back to the most recent `=== Tern TV Start` / `--- mpv start` section time so existing files still show a timestamp, and (c) trims leading/trailing whitespace/tabs before wrapping, so every message starts at the same message column. Launcher headers and gptokeyb messages are classified as UI / warn.
- Evidence: `verification/p12_launcher_log_timestamped_modern.png` (new log with differing real timestamps, left-aligned), `verification/p12_launcher_log_timestamped_amber.png` (same in the bitmap amber theme — the user's theme), `verification/p12_launcher_log_legacy_fallback_modern.png` (old saved log fallback), raw `verification/p12_launcher_run_timestamped.log`.
- Note: old launcher logs can only be shown with their section start time; logs written from Phase 12 onward carry true per-line timestamps.

## 2. Input appeared frozen after pressing a handheld key
### Diagnosis (from the live app at 22:44–22:48)
- The app was still running and playing video: launcher bash PID 409418 and `/usr/bin/mpv` PID 409465 were alive; screenshot `verification/p12_freeze_screen.png` shows CCTV-5+ playing with the control strip.
- **No `gptokeyb` process existed.** `ps` showed only the launcher and mpv; the kernel `Fake Keyboard` input from app start was already registered. gptokeyb is the sole bridge from physical handheld buttons to uinput key events, so all handheld buttons (B, START, SELECT, …) became inert at once, while video continued.
- `tern.log` showed the last handled key at **22:42:18** (`音量 75%`); there were no later handled keys and **no Lua error/traceback** in either log.
- To distinguish a Lua/mpv freeze from dead gamepad mapping, I injected keyboard key `c` via uinput at 22:48:14 and again at 22:48:16: Tern logged `pause true` / `pause false` and mpv applied `pause=true/false`. **The UI and mpv were responsive**; only the gptokeyb input path was missing.
- The old launcher started gptokeyb once and never checked or logged it. gptokeyb's exit reason was therefore not recorded; no kernel error/OOM was present and mpv was not killed. It was not a Tern Lua error or mpv hang. (This installed gptokeyb build keeps `kill_mode` off when only a positional app name is passed, so the START+SELECT kill switch is not a confirmed trigger; I could not recover the exact exit cause from the old log.)
- Evidence: `verification/p12_freeze_session_launcher.log`, `p12_freeze_session_tern.log`, `p12_freeze_session_settings.txt`.

### Fix
- **gptokeyb supervisor:** `deploy/tern-tv.sh` now runs gptokeyb in a subshell loop. Each start and exit is timestamped in `launcher.log` (`gptokeyb started pid=…`; `gptokeyb exited rc=…; restarting in 0.3s`); if gptokeyb exits while the launcher/mpv is alive, it is restarted after 0.3 s. Cleanup on normal exit kills the supervisor and gptokeyb.
- **Hotkey neutralised:** launches gptokeyb with `HOTKEY=guide` (its existing Mode/GUIDE key). This turns off gptokeyb's normal hotkey combos (which otherwise turn GUIDE+buttons into default Enter/Esc mappings); Tern's B/A/SELECT/START mappings are unchanged. SELECT (`back = z`) remains a normal Tern key and is no longer part of a gptokeyb hotkey state.
- **Verified through the installed launcher:** gptokeyb started as PID 438372; after `kill -9` the log showed `gptokeyb exited rc=137; restarting in 0.3s` and new PID 438509 while the same mpv PID 438380 kept running. Normal menu exit produced `mpv exit rc=0`, and no Tern/gptokeyb/mpv processes remained. Raw log: `verification/p12_launcher_run_timestamped.log`.
- **If it happens again:** input should recover automatically within ~0.3 s; the launcher tab will show `gptokeyb exited rc=…` (e.g. 137 = killed, 139 = segfault), which identifies the cause. This first occurrence cannot be traced further because the previous launcher did not log it.

## 3. Regression / verification
- Phase 11 feature regression re-run: **23 PASS / 0 FAIL** (`verification/p12_feature_regression_run.txt`).
- Baseline p4b regression re-run: first attempt 12 pass / 4 fail — not a code regression: `/tmp/tern_reg_test_fail.m3u` (the dead-line-1 → working-line-2 fixture) had been removed by Phase 11 cleanup; the four failover checks failed because no stream loaded. Restored from `spike/test_fail.m3u`; `spike/p4b_regression.sh` now creates the fixture itself so reruns are self-contained. Final run: **16 PASS / 0 FAIL** (`verification/p12_full_regression_run.txt`).
- Launcher/log tests: new-launcher run with clean menu exit (`p12_launcher_run_timestamped.log`), timestamped launcher log screenshot, legacy fallback screenshot, gptokeyb kill/restart test above.
- About screen now says **Phase 12**. No user state files were overwritten by tests; installed state matches the backup taken before stopping the frozen session: settings/goodlines/favorites/recents/resume all SAME; TV folder contains only guovin2.m3u + live.m3u; no app/gptokeyb/mpv processes; ES active; SD `beyond end` = 0.

## 3a. Release
- Archive/manifest hash and size are recorded outside the zip in `verification/phase12-release.txt` and `verification/phase6-retro-release.txt` (editing this doc changes the zip hash).
- Installed hashes match the manifest: tv.lua `1a3283aa…` (Phase 12), launcher `8f556217…` (Phase 12), bitmap unchanged `5cf9fb0d…`.

## 4. Remaining limits
- gptokeyb's original exit cause is unknown; the new supervisor logs exit codes on the next occurrence.
- Launcher log timestamps start when this build runs; older `launcher.log` lines fall back to section start time.
- The separate hardware volume-down key events that mpv reports as unbound `VOLUME_DOWN` were already present before the freeze and are unrelated to the missing gptokeyb process; they are still shown verbatim in launcher.log.