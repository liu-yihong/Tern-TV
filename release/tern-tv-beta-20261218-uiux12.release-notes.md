# Tern TV beta 2026-12-18 — uiux12: fix amber playback-exit error (ARM64 LuaJIT JIT workaround)

**Build:** `tern-tv-beta-20261218-uiux12` (supersedes uiux11)  
**ZIP SHA-256:** `74ff179a380f43b3bc61348e7e5728095ebaa8d97d79e9b85eb79f7beb651b51`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; optional hardware decode default OFF).

Full detail: [docs/uiux12-fixes.md](docs/uiux12-fixes.md). No feature changes from uiux11 (line check, English/pinyin search, volume levelling, listen-only; EPG deferred).

## Incident

After quitting an amber playback page, the list looked amber-mixed-with-modern and the app restarted. Installed uiux11, hardware decode ON (`hwdec=1`, gate3a-mpv).

```
02:22:57 stop requested
02:22:57 bitmap list render failed: /roms/ports/tern-tv/src/tv.lua:2167: attempt to perform arithmetic on local 'y' (a string value)
02:22:57 retro bitmap render unavailable; falling back to modern renderer
...
02:23:07 mpv exit rc=139
02:23:07 hwdec launcher failed rc=139 -> automatic fallback to stock mpv
```

- Line 2167 is `local ry = y + 62` in `draw_play_stats`, with `y` set from `598, 24, 402, 296` one line earlier. A numeric local becoming a string is impossible in interpreted Lua: ARM64 LuaJIT JIT miscompile signature.
- Device is aarch64. Probed: stock /usr/bin/mpv = LuaJIT 2.1.2; gate3a-mpv 0.42 = old LuaJIT 2.1.0-beta3. ARM64 LDP/STP fusion bug in LuaJIT (PR #1075; Kong's ARM64 CI report) shows the same impossible-local-type error and recommends `jit.off(function)`.
- Intermittent: the user's exact sequence (search hn → 湖南卫视 line 5 → switch line 1 → hints → both → off → stop) did not reproduce in ~10 fresh hardware launches. uiux9 had already seen one transient `table overflow` of the same JIT family.
- The app restart was the existing launcher hardware→stock fallback after hardware mpv `rc=139`, not a manual restart. The rc=139 exit was not reproduced separately (later hardware stops + menu quit exited rc=0); if it recurs, turn hardware decode off.

## Fix

1. **Old ARM64 LuaJIT only** (`jit.arch=="arm64" and jit.version=="LuaJIT 2.1.0-beta3"`): `jit.off(f, true)` for tv.lua render entry points — bitmap list/modal/splash, play stats/overlay, modern overlays, render. Canvas bitmap loops and other Lua stay JIT-compiled for speed. Stock mpv 2.1.2 untouched.
   - Device log: `LuaJIT LuaJIT 2.1.0-beta3 arm64: JIT disabled for UI render functions (ARM64 miscompile workaround)`.
   - Hardware measured: startup 200–210 ms / render 40 ms; final-build stop-to-list 40–50 ms over five cycles (early candidate 110–230 ms; full JIT ~50 ms; global `jit.off()` was 370/380 ms). Stock: 190 ms / 40 ms, no workaround line.
2. **Reset overlay state on exit:** `state.stats=false; state.statsData=nil` in `stop_playback` and `finish_stop` (help already cleared).
3. **No mixed-theme fallback:** on any retro render error, remove ASS `ov` + bitmap overlay 55 unconditionally, clear stats/help/banner/playMsg, flush JIT, log an xpcall traceback, then modern fallback. List/modal now use xpcall with traceback.
4. No feature, launcher fallback, default hardware-OFF or rc=0 quit behaviour changed.

## Verification

- 195/195 tests (192 uiux11 + 3 `tests/test_uiux12_fixes.py`), clean-copy 195/195, glyph check unchanged 538 chars / 924 atlas entries.
- Device after fix (hardware mpv): workaround log present, exact search → line switch → both → off → stop path completed with 0 bitmap failures; 4 further play/stop cycles, 0 failures; state restored.
- Evidence: `verification/uiux12-fix-20261218/INDEX.md`, incident excerpt, versions, after logs, screenshots 160–161.

## Install / rollback

Follow `deploy/INSTALL.txt`. State files are not in the zip. Keep `tern-tv-beta-20261217.zip` for rollback. Hardware decode remains experimental and default OFF.