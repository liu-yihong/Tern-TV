# Tern TV — Phase 13: private patched gptokeyb + supervised input (2026-12-16)

**Status: done.** Root cause of the BACK-key input loss is fixed without depending on mpv's optional SDL gamepad backend: Tern now ships a Tern-private copy of gptokeyb with one instruction patched so the vendor `ArcadeExit` handler no longer handles joystick button 17 (BACK/M-Fn). The Phase 12 supervisor remains as the safety net. Core-dump capture is turned back off.

## Root cause (from captured cores)
- `/usr/bin/gptokeyb` (133,664 B, sha256 `7da634f0…`) includes vendor `ArcadeExit` code. On `SDL_JOYBUTTONDOWN` joystick button **17** (the pad's BACK/M-Fn/F10 key, distinct from Tern's SELECT `back=z`), it compares `AppToKill` with `"arcade-lobby"` / `"none"`.
- Tern launched it as `gptokeyb "mpv" -c …`; this build ignores a positional app name, so `AppToKill` stayed NULL. The vendor handler does not check for NULL → `strcmp(NULL, "none")` SIGSEGV.
- gdb from the five 23:21 cores: SIGSEGV in `strcmp`, `x0=0`, `x1="none"`, caller `0x407cac` ← `0x40d4c4`; event handler `0x407b28` checks `event.type == 0x603` (`SDL_JOYBUTTONDOWN`) and `event.button == 0x11`. Full evidence: `verification/p13_gptokeyb_crash_diagnosis.md`, `p13_core_launcher.log`, `p13_core_tern.log`.
- The Phase 12 supervisor correctly restarted gptokeyb each time; that is why B worked only after a restart. Passing `-k`/`-1` was rejected: it would make BACK kill/exit the app.

## Fix: Tern-private gptokeyb (1 instruction)
- New file shipped in the app: `assets/bin/gptokeyb` → `/storage/roms/ports/tern-tv/bin/gptokeyb`, mode 755, **133,664 bytes**.
- Same bytes as stock except file offset **0x7bc0** (vaddr 0x407bc0): `1f 44 00 71` → `1f fc 03 71` — `cmp w0, #0x11` → `cmp w0, #0xff`. Joystick button 17 therefore cannot enter the broken ArcadeExit branch; it falls through and is ignored. All standard gptk mappings are untouched.
- Hashes: stock `7da634f0ea25b4d28af87695da8bff10fbda363ccdc304880c937ae65fd63f3a`; private patched `1ec6ebfbc572df77361d01d9ed39e460158a03533ac5ee255b8bed8ac16e9b6f`.
- `deploy/tern-tv.sh`: `GPK_BIN="$GAMEDIR/bin/gptokeyb"` with fallback `/usr/bin/gptokeyb`; logs `gptokeyb_bin=…` and `core_limit=0`. The Phase 12 supervisor loop, timestamped `gptokeyb started/exited rc=` log, `HOTKEY=guide`, and mpv timestamp pipe remain.
- System `/usr/bin/gptokeyb` is untouched; ES and other ports are unaffected. The patch is confined to Tern's folder and survives release extraction as an executable payload file.
- **Core capture off:** removed the diagnostic `ulimit -c unlimited`; `core_limit=0` is logged. The five captured cores were used for diagnosis; one is archived in `work/tv_migration/bench/p13_gptokeyb_core_486243.core`, remote `/storage/.cache/cores` cleaned afterwards.

## Verification
- **Virtual-pad A/B test** (`verification/p13_vpad_test_run.txt`): with a uinput virtual pad whose buttons include KEY_F10 as SDL joystick button 17: stock `/usr/bin/gptokeyb` exits **-11 (SIGSEGV)** on F10; patched Tern copy stays alive, ignores F10, and A still emits `KEY_C` (A=c mapping) normally. gptokeyb's own output shows `handleEvent key 17 pressed AppToKill:(null).` then continues.
- **Installed launcher test**: process shows `/roms/ports/tern-tv/bin/gptokeyb mpv -c …`; `/proc/<pid>/limits` shows `Max core file size 0`; killing the private gptokeyb logs `rc=137; restarting in 0.3s` and restarts it while the same mpv stays; menu exit gives `mpv exit rc=0`, `no-tern-procs`, ES active. See `verification/p13_private_launcher_run.txt`.
- Feature regression: **23 PASS / 0 FAIL** (`verification/p13_feature_regression_run.txt`).
- Baseline p4b regression: **16 PASS / 0 FAIL** (`verification/p13_full_regression_run.txt`; script now creates its own failover fixture).
- The first launcher test logged an empty `gptokeyb_bin=` because it was printed before `GPK_BIN` assignment; fixed by logging after assignment and redeployed (final launcher hash is listed in `verification/phase13-release.txt`).

## What the BACK key does now
- It no longer crashes gptokeyb or restarts the mapper; B, START, SELECT, A, X, Y, D-pad, sticks, L/R and volume all behave as before.
- Tern does not currently map the standalone BACK/M-Fn key (it never did; Tern's SELECT/back is `z`, the control-strip toggle). If you want BACK to act as a return key later, that is a separate small Lua mapping decision.

## Remaining caveat
- The private binary is tied to this exact gptokeyb build; if EmuELEC is upgraded, revisit it. The system binary remains fallback (and the Phase 12 supervisor would still restart it; the old BACK crash would then return until the copy is updated).
