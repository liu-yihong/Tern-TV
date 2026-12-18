# uiux12 — stability fix for the amber playback-exit error (2026-12-18)

Build: `tern-tv-beta-20261218-uiux12` (`Tern TV 2026.12.18 (uiux12)`). Feature set is unchanged from uiux11 (line check, English/pinyin search, volume levelling, listen-only; EPG still deferred).

> **Follow-up (uiux13):** the hardware `gate3a-mpv` bundle was rebuilt against LuaJIT 2.1 tip (`LuaJIT 2.1.1795877850`), removing the old 2.1.0-beta3 cause; the version-gated workaround below stays in code and is dormant on the new bundle. See [uiux13-luajit-rebuild.md](uiux13-luajit-rebuild.md).

## What the user saw

After quitting an amber-theme playback page, the list looked like amber mixed with the modern theme and then the app restarted. The installed build was uiux11, hardware decode ON (`hwdec=1`, gate3a-mpv / rkmpp-copy).

Device evidence from the incident (`tern.log`, 02:22:57; launcher.log 02:23:07):

```
12-18 02:22:56 play overlay: off
12-18 02:22:57 stop requested
12-18 02:22:57 playback options: aspect=keep bitrate=max decode=quality failover=on volume_level=off listen_only=off
12-18 02:22:57 bitmap list render failed: /roms/ports/tern-tv/src/tv.lua:2167: attempt to perform arithmetic on local 'y' (a string value)
12-18 02:22:57 retro bitmap render unavailable; falling back to modern renderer
12-18 02:22:57 [bench] stop-to-list: 50 ms
12-18 02:22:57 end-file reason=stop error=none (stop requested; normal)
...
12-18 02:23:07 mpv exit rc=139
12-18 02:23:07 hwdec launcher failed rc=139 -> automatic fallback to stock mpv
```

The error line is `local ry = y + 62` inside `draw_play_stats(lines, st)`, where `y` was set on the previous line from the numeric literal `local x, y, w, h = 598, 24, 402, 296`. A numeric local becoming a string is impossible in interpreted Lua — the classic signature of a bad ARM64 LuaJIT JIT compilation. The restart was the launcher's existing hardware→stock fallback after hardware mpv exited with rc=139, not a manual reload.

## Root cause / investigation

- Device: aarch64. Probed LuaJIT inside the two mpv binaries with a tiny `--script` probe: **stock /usr/bin/mpv = LuaJIT 2.1.2**; **gate3a-mpv 0.42 = LuaJIT 2.1.0-beta3** (the old, known-buggy ARM64 JIT). Both report `jit.status()` on.
- LuaJIT ARM64 has a documented JIT miscompile (LDP/STP fusion, LuaJIT PR #1075) that produces exactly this kind of impossible type error, e.g. `attempt to perform arithmetic on local 'i' (a function value)`; Kong's report ["Troubleshooting an Intermittent Failure in CI Tests on ARM64"](https://konghq.com/blog/engineering/troubleshooting-an-intermittent-failure-on-arm64) shows the same symptom and the `jit.off(function)` workaround. Their failure was ~1 in 100 CI runs — intermittent, not deterministic.
- We attempted the user's sequence about ten times after fresh hardware launches (search `hn` → play 湖南卫视 line 5 → switch to line 1 → overlay hints → both → off → stop). It did not reproduce reliably; the JIT bug is timing/compilation dependent. uiux11 added a lot of new Lua/JIT code and the stats/overlay path, making the old beta3 JIT a plausible trigger; uiux9 had already logged one transient `bitmap.lua:0: table overflow` of the same 'bad value from JIT' family on the same hardware bundle.
- The launcher rc=139 crash was not reproduced separately in this session (five later hardware stops + menu quit exited rc=0). It may be the old LuaJIT or the hardware decoder; the launcher's automatic fallback worked as designed and preserved the app. If rc=139 ever recurs, it is separate from the Lua type error; turn hardware decode off to use stock mpv 2.1.2.

## Fix (uiux12)

1. **Disable JIT for the render entry points only on the old ARM64 LuaJIT** (`jit.arch == "arm64" and jit.version == "LuaJIT 2.1.0-beta3"`; in practice the gate3a hardware bundle). Calling `jit.off(f, true)` for `draw_bitmap_volume`, `draw_bitmap_list`, `draw_bitmap_modal`, `draw_bitmap_splash`, `draw_play_stats`, `draw_modern_overlay`, `draw_play_overlay`, `draw_modern_volume_osd`, `draw_volume_osd` and `render`. The bitmap Canvas loops and all other Lua stay JIT-compiled, so speed is practically preserved. Stock mpv 2.1.2 is untouched.
   - Log line on device: `LuaJIT LuaJIT 2.1.0-beta3 arm64: JIT disabled for UI render functions (ARM64 miscompile workaround)`.
   - Hardware (old JIT): startup **200–210 ms / render 40 ms**; early selective-candidate stop-to-list 110–230 ms over five cycles; final build (after warm-up) five cycles **40–50 ms** (full JIT ~50 ms; global `jit.off()` was 370 ms render / 380 ms stop-to-list). Stock mpv 2.1.2 (JIT untouched): startup 190 ms / render 40 ms.
2. **Reset stats overlay state on exit:** `state.stats=false; state.statsData=nil` now happen in both `stop_playback` and `finish_stop` (plus help false). Previously finish_stop cleared help only; stale `stats`/`statsData` armed after stats were shown during playback.
3. **No more mixed-theme fallback:** if a retro bitmap render still fails, `render()` now unconditionally removes both the ASS overlay `ov` and bitmap overlay id 55, clears stats/help/banner/playMsg, flushes JIT, logs an `xpcall` traceback (list/modal renderers now use xpcall) and only then draws the modern fallback. No amber frame/text is left on screen under modern chrome.
4. Not changed: hardware decode remains opt-in and default OFF; launcher fallback behaviour remains; normal rc=0 quit stays rc=0.

## Verification

- **195/195 tests** (192 uiux11 + 3 new `tests/test_uiux12_fixes.py`: simulated old ARM64 LuaJIT logs the render-JIT workaround while global JIT stays on; 2.1.2 leaves JIT/log untouched; stop after overlay `both` clears state; stop with `play_info=on` from settings clears state). Clean-copy 195/195; syntax check clean; no glyph changes (no new UI strings).
- Device: uiux12 with hardware mpv log shows the workaround line and normal search/line switch/overlay/stop path with **0** `bitmap list render failed`; 5 play/stop cycles, no rc=139 in stress run. Exact user state restored afterwards.
- Evidence: `verification/uiux12-fix-20261218/INDEX.md` (incident excerpt, versions, after logs, screenshot 160–161).
- Still true: EPG deferred; this was a stability fix, not a feature pass; search/line-check limitations from uiux11 docs remain.
