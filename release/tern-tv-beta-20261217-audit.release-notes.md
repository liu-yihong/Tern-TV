# Tern TV beta 2026-12-17 — audit remediation (not yet device-accepted)

**Build:** `tern-tv-beta-20261217-audit`  
**ZIP SHA-256:** `ec74b39f7c97ac46f2b303f50f3a33fe1629dd7631dd47764a8247504be6c243`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

This is the audit-remediation build for the external `AUDIT.md` pass: all High/Medium/Low functional findings and the U1–U13 UI/UX findings have code/doc dispositions, with the remaining hardware checks listed below. It is **not** an accepted release and has **not** been installed or run on the NGP45HT. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and the rollback target.

## Highlights

- Playlist caches honour mtime and size; malformed UTF-8 and parse errors fall back to a usable empty state; `fallback.conf` (`q quit` via `--input-conf`) is a way out if Lua dies before binding keys.
- Live-stream recovery: EOF reconnects the same line once then fails over; `paused-for-cache` shows `缓冲中…` and switches line after 12 s; `--network-timeout=15`.
- Async source add/update through mpv subprocesses: no UI freeze, validation before accepting, progress and B-cancel; updater rejects failed curl/wget and never swallows a truncated download.
- Events are filtered by `playlist_entry_id`; `playback-restart` is the first-frame signal; stale events cannot touch a newer channel; B during connecting returns to the list reliably.
- State writes are atomic; volume debounced 2 s; tern.log trimmed at startup; resume stores key/group fallback; URL allowlist blocks local/internal schemes; logs redact query tokens and header values.
- Modern UI: UI-UX.md token palette, one shared yellow focus bar with dark text, bundled Noto Sans SC (Latin+CJK), measured name fitting/wrap, scrolling sources/lines/groups, first-run download flow, 3-button failure dialog with reason, SELECT overlay cycle, group picker and last-played mark.
- D-pad repeat added; analog sticks moved to dedicated one-shot keys `i/k/j/m`, ignored during playback so drift cannot change channel.
- Launcher: 15 s network timeout, fallback input conf, 32 MiB demuxer cap / 0 back buffer, gptokeyb exponential 0.3→30 s restart backoff. gptokeyb hotkey and hardware fallback unchanged.
- Release builder: unique non-clobbering build IDs, excludes `gate3a-mpv/samples` and `run_mpv_probe.sh`; includes fallback.conf, THIRD_PARTY.md, GPL-2.0 text and Noto licence; manifest hashes verified.
- `THIRD_PARTY.md` documents the modified gptokeyb, private mpv/FFmpeg pins/patches, fonts and licence coverage gaps. Note the gptokeyb vendor source and several library licence texts are still not bundled; read §2.6 before wider distribution.

## Verification

- Off-device LuaJIT/mpv-stub suite: **95/95 pass** (`tests/run_tests.py`: 58 audit + 18 modules + 19 extras).
- Baseline comparison: the same 58-test audit suite against the shipped pre-fix code: 6 pass / 47 fail / 5 error.
- Release zip verification: `python tools/build_release.py --verify release/tern-tv-beta-20261217-audit.zip` — 158 payload files, manifest/CRC/SHA/exec bits OK; excludes samples and probe script; no test video.
- Updater flow was exercised under BusyBox ash with fake curl/wget (curl/wget failure, atomic keep, progress, cancel). The launcher's bash syntax check could not run in this sandbox (WSL/Git Bash blocked); its changed lines are plain sh-compatible.

## Still needs the handheld

1. Hold D-pad ↓ in a long list — confirm repeat (U1).
2. Play, turn Wi-Fi off — record freeze time and `end-file reason`; check `缓冲中…` and switch/recovery (F2).
3. Repeat the 10-minute soak with 32 MiB / 0 back buffer; watch RSS/CPU/temperature (F12).
4. Put a broken playlist at the saved source and press START; confirm fallback `q quit` exits the dead UI (F3).
5. Eyeball modern font/focus/yellow bar/detail wrap and volume placement at 1024×768, plus the hardware-decode label in About/Playback Settings (U2/U4/U5/U6/U10/F18).

## Install / rollback

Follow `deploy/INSTALL.txt` (included in the zip). State files in `/storage/roms/ports/tern-tv/` are not in the zip and are not overwritten. Hardware decoding remains default OFF; install the zip, keep the previous `tern-tv-beta-20261217.zip` for rollback.
