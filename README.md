# Tern TV

Tern TV is a **standalone TV app for the XIFAN NGP45HT** (RK3562 / EmuELEC 4.7 / 1024×768).
It puts the channel list, settings and playback UI inside **one long-lived mpv process** — stock mpv 0.34 hosts a Lua UI — so there is no screen handoff and no player restart when zapping.

**Status: Phase 16 — audit + UI/UX remediation (2026-12-17).** The external audit in [AUDIT.md](AUDIT.md) and the follow-up UI redesign in [UI-UX.md](UI-UX.md) have been implemented; [docs/audit-remediation.md](docs/audit-remediation.md) and [docs/ui-ux-remediation.md](docs/ui-ux-remediation.md) map every finding to its fix, test or remaining device check. Hardware decode remains opt-in and default OFF; the stock `/usr/bin/mpv --hwdec=no` route stays the safe fallback.

## What changed in this pass

- Playlist caches now compare mtime **and** size; malformed UTF-8 and parse errors no longer lock the UI.
- Live streams recover from EOF (one same-line reconnect, then failover) and stall (`网络较慢，正在缓冲`, a countdown card, then line switch after 12 s).
- Network downloads for adding/updating sources run through mpv subprocesses with progress and cancel; state files are written atomically, volume is debounced and `tern.log` is trimmed.
- Event identity uses `playlist_entry_id`; `playback-restart` is the first-frame signal; stale events can no longer touch a new channel.
- Modern UI follows `UI-UX.md`: one shared `src/ui.lua` layout component, one deliberate RGB palette, a yellow focus bar with dark text, mixed Liberation Sans + Droid Sans Fallback (CJK at 1.2×), 13 rows of 44 px, scrolling lists, 4-tab settings, 0.3 s connecting / 1 s buffering cards, fast zapping and the revised wording.
- Added an off-device LuaJIT harness and **118 automated tests** (`tests/`), updated for the UI/UX revision. Device pass: [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md) (2026-12-17, not every checklist item yet).

## Folders

| Path | Contents |
|---|---|
| `docs/architecture.md` | The design as currently understood (stock mpv, Lua UI, optional hardware decode). |
| `docs/audit-remediation.md` | Finding-by-finding audit disposition, verification and remaining device checks. |
| `docs/ui-ux-remediation.md` | How the UI/UX revision maps to `UI-UX.md` (controls, screens, wording, retro changes, checks). |
| `docs/device-uiux-20261217.md` | First NGP45HT device pass over the UI-UX build: screenshots index, found/fixed bugs, regression results, remaining checks. |
| `docs/phase-16.md` | What changed for audit remediation and how it was verified off-device. |
| `src/` | Tern TV Lua source (`tv.lua`, `data.lua`, `library.lua`, `bitmap.lua`, glyph atlases). |
| `deploy/` | Launcher, fallback input bindings, gamepad map, updater, install notes and port image. |
| `tests/` | Off-device LuaJIT harness, 64 audit tests, 18 module tests, 36 UI/UX & extra-coverage tests, baseline comparison. |
| `assets/` | Bundled fonts (Liberation Sans + Droid Sans Fallback for modern; Unifont/Fusion Pixel for retro), patched gptokeyb, licence texts. |
| `tools/` | Release builder (unique build IDs, excludes test probes/samples) and dev deploy helper. |
| `THIRD_PARTY.md` | Third-party notices, modifications and source availability. |
| `verification/` | Device evidence from earlier phases (retained; untracked large captures). |
| `spike/` | Probe scripts from Phase 0 and device regression helpers. |

## Current facts

- The display is 1024×768 over KMSDRM; the app runs as root; `/` is read-only squashfs and `/storage` is writable.
- Stock mpv 0.34.0 (LuaJIT, libass, SDL VO) remains the default; hardware decode via the bundled `gate3a-mpv` (rkmpp-copy) is opt-in and requires a restart. Gate 0–4 passed earlier; see `docs/hardware-decode-gate4.md`.
- `设置 → 播放 → 硬件解码（实验）` is default OFF (explanation below the list names the decoder in use). The launcher reads `hwdec=1` at startup and automatically falls back to stock mpv if the bundle is missing or exits non-zero.
- Tern TV reads `/storage/roms/TV/*.m3u`, `*.m3u8` and `*.txt`. The updater manages its eight remote sources; `更新` is asynchronous and can be cancelled.
- Launcher: `--network-timeout=15`, `--input-conf=fallback.conf` (`q quit` for a dead Lua UI), 15–30 s gptokeyb restart back-off, D-pad key repeat, and separate analog-stick keys (`i/k/j/m`, one-shot and ignored during playback so drift cannot change channel).
- Fonts: modern draws Latin in Liberation Sans and Chinese in Droid Sans Fallback at 1.2× via `src/ui.lua` (no new font file); retro themes use Unifont / Fusion Pixel via the bitmap renderer.

## Verification

Off-device (run from the workspace root; the test runner self-adds `.tools/lupa` when present):

```powershell
$env:PYTHONPATH = "$PWD/.tools/lupa"
python tern-tv/tests/run_tests.py
```

These tests run the real `src/*.lua` under LuaJIT with a deterministic mpv stub: F1 cache invalidation, F2 EOF/stall recovery, F3 malformed input, F4 async add/update, F5/F6 event identity and first frame, F7/F8 feedback and recents, F10 durability, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, and the UI-UX controls/screens/wording (including fast zapping, tabbed settings, first-run, failure and buffering cards).

## Device checks (completed 2026-12-17)

The first device pass, the follow-up over SSH and the user's physical checks are recorded in [device-uiux-20261217.md](docs/device-uiux-20261217.md). In short:

1. **U1 hold / analog safety** — user's physical controller pass matched; isolated gptokeyb probe gave 23 D-pad key repeats during a 1.8 s hold and one axis key for a held stick.
2. **F2 Wi-Fi-off stall** — user's physical pass matched (buffering card/countdown); our controlled host blackhole produced EOF reconnect/failover, not a stall, so the user's check is the hardware evidence for the card.
3. **F12 soak** — 10-minute 1080p hardware-decode playback: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% of one core, block temp 58.5–60.2 °C. A longer soak is still optional.
4. **F3 broken playlist** — malformed UTF-8 playlist parsed without error; dead-script START fallback exited cleanly (`mpv exit rc=0`).
5. **UI/UX §9** — user judged Small text readable and HDMI edges not cropped; bench startup 130–280 ms, render 10–80 ms, stop-to-list 10 ms.
6. **First-time button map** — user's first-time-user pass completed and matched.
7. **First run / sources / settings / failure / fast zap** — exercised on hardware; see the device report.

Not re-run on hardware: first-run cancel/partial-failure variants (covered off-device). The licence review in `THIRD_PARTY.md` §2.6 still gates wider publication.

## Next step

Install the final build with `deploy/INSTALL.txt`; the device checks are complete. Publish more widely only after the licence review in `THIRD_PARTY.md`.
