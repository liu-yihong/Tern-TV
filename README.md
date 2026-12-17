# Tern TV

Tern TV is a **standalone TV app for the XIFAN NGP45HT** (RK3562 / EmuELEC 4.7 / 1024×768).
It puts the channel list, settings and playback UI inside **one long-lived mpv process** — stock mpv 0.34 hosts a Lua UI — so there is no screen handoff and no player restart when zapping.

**Status: Phase 16 — audit remediation (2026-12-17).** The external audit in [AUDIT.md](AUDIT.md) has been worked through end to end; [docs/audit-remediation.md](docs/audit-remediation.md) maps every finding to its fix, test or remaining device check. Hardware decode remains opt-in and default OFF; the stock `/usr/bin/mpv --hwdec=no` route stays the safe fallback.

## What changed in this pass

- Playlist caches now compare mtime **and** size; malformed UTF-8 and parse errors no longer lock the UI.
- Live streams recover from EOF (one same-line reconnect, then failover) and stall (`缓冲中…`, then line switch after 12 s).
- Network downloads for adding/updating sources run through mpv subprocesses with progress and cancel; state files are written atomically, volume is debounced and `tern.log` is trimmed.
- Event identity uses `playlist_entry_id`; `playback-restart` is the first-frame signal; stale events can no longer touch a new channel.
- Modern UI uses one bundled **Noto Sans SC** font, a deliberate RGB palette and one high-contrast focus bar; lists scroll, long names wrap, and first-run, dialogs, labels and controls were reworked.
- Added an off-device LuaJIT harness and 95 automated tests (`tests/`). No test is a substitute for the audit's device checks below.

## Folders

| Path | Contents |
|---|---|
| `docs/architecture.md` | The design as currently understood (stock mpv, Lua UI, optional hardware decode). |
| `docs/audit-remediation.md` | Finding-by-finding audit disposition, verification and remaining device checks. |
| `docs/phase-16.md` | What changed for audit remediation and how it was verified off-device. |
| `src/` | Tern TV Lua source (`tv.lua`, `data.lua`, `library.lua`, `bitmap.lua`, glyph atlases). |
| `deploy/` | Launcher, fallback input bindings, gamepad map, updater, install notes and port image. |
| `tests/` | Off-device LuaJIT harness, 58 audit tests, 18 module tests, 19 extra-coverage tests, baseline comparison. |
| `assets/` | Fonts (including Noto Sans SC and its OFL licence), patched gptokeyb, licence texts. |
| `tools/` | Release builder (unique build IDs, excludes test probes/samples) and dev deploy helper. |
| `THIRD_PARTY.md` | Third-party notices, modifications and source availability. |
| `verification/` | Device evidence from earlier phases (retained; untracked large captures). |
| `spike/` | Probe scripts from Phase 0 and device regression helpers. |

## Current facts

- The display is 1024×768 over KMSDRM; the app runs as root; `/` is read-only squashfs and `/storage` is writable.
- Stock mpv 0.34.0 (LuaJIT, libass, SDL VO) remains the default; hardware decode via the bundled `gate3a-mpv` (rkmpp-copy) is opt-in and requires a restart. Gate 0–4 passed earlier; see `docs/hardware-decode-gate4.md`.
- `设置 → 播放设置 → 硬件解码(实验)` is default OFF. The launcher reads `hwdec=1` at startup and automatically falls back to stock mpv if the bundle is missing or exits non-zero.
- Tern TV reads `/storage/roms/TV/*.m3u`, `*.m3u8` and `*.txt`. The updater manages its eight remote sources; `更新` is asynchronous and can be cancelled.
- Launcher: `--network-timeout=15`, `--input-conf=fallback.conf` (`q quit` for a dead Lua UI), 15–30 s gptokeyb restart back-off, D-pad key repeat, and separate analog-stick keys (`i/k/j/m`, one-shot and ignored during playback so drift cannot change channel).
- Fonts: modern uses `Noto Sans SC` for both Latin and Chinese; retro themes use Unifont / Fusion Pixel via the bitmap renderer.

## Verification

Off-device (run from the workspace root; the test runner self-adds `.tools/lupa` when present):

```powershell
$env:PYTHONPATH = "$PWD/.tools/lupa"
python tern-tv/tests/run_tests.py
```

These tests run the real `src/*.lua` under LuaJIT with a deterministic mpv stub: F1 cache invalidation, F2 EOF/stall recovery, F3 malformed input, F4 async add/update, F5/F6 event identity and first frame, F7/F8 feedback and recents, F10 durability, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, U3/U7/U9.

## Still to check on the handheld

1. Hold D-pad ↓ in a long list (U1) — per `tern.gptk` repeat.
2. Play a channel, turn Wi-Fi off; record freeze time and `end-file reason` for the stall path (F2).
3. Repeat the 10-minute soak with `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0` (F12).
4. Put a broken playlist in place and press START; confirm the fallback input file exits the broken session (F3).
5. Eyeball the modern font/focus bar/detail-wrap screens on the actual 1024×768 panel (U2/U4/U5/U6/U10).

## Next step

Install a fresh build with `deploy/INSTALL.txt`, run the five device checks above, and only then publish the release more widely after the licence review in `THIRD_PARTY.md`.
