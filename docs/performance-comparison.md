# Tern TV (mpv + Lua) vs TVLive v3.5 (LÖVE 11.4) — performance comparison

**Date:** 2026-12-16 01:19–01:21 CST (same NGP45HT, 1024×768, software decode)  
**Question:** was replacing the resident LÖVE UI with a single long-lived mpv + Lua UI a real win, and where did we lose?

## Method (one controlled side-by-side run)
- Both apps launched via their **production launcher** after `systemctl stop emustation`, same `/storage/roms/TV/guovin2.m3u` (633 channels), same `/storage/roms/ports_scripts` style env, **fresh state/caches/settings**, default `theme=modern`, no splash. Tern run A was the clean state; old TVLive v3.5 staged from `work/tv_migration/ui_redesign/app_ui` into `/storage/roms/ports/tvlive`, then removed.
- **Cold start** = `Popen(launcher)` → first frame/list-ready log line. Internal startup numbers are reported by each app's own timer (Tern: script load → after initial `render`, new `[bench] startup` log; old: `启动开销`/`首帧`).
- **CPU** = sum of user+system ticks across all threads of the UI/video process(es), 5.0 s sample; 1 core = 100 %. **RSS** = `VmRSS` sum of the UI/video processes (gptokeyb excluded). Samples were taken after 1.5–2 s settle time.
- **Return latency** = monotonic time from uinput key-down write to the app's new log line. Old: `返回列表处理`; Tern: `[bench] stop-to-list` (after `render()`). Same `/dev/uinput` injector for both. Old reports give 600–653 ms for v2.7; our old v3.5 run is 620 ms, so the method matches prior measurements.
- **Zap** = old: F3 (R1) → new mpv process plus first video frame from `mpv.log` (`[0.692] first video frame after restart shown`); Tern: `r` → `file-loaded` event. These are related but **not identical endpoints**, so treat as approximate.
- Single 5 s samples; network-stream load times vary (we list the observed values). This is a performance check, not a full regression.

## Results

| Metric | TVLive v3.5 (LÖVE resident UI) | Tern TV Phase 6 (mpv + Lua) | Delta |
|---|---:|---:|---|
| **Cold start: launcher → first frame/list** | **819 ms** | **274 ms** | **−545 ms / 3.0× faster** |
| Startup internals | love.load→first draw 190 ms (font 34, scan 52, load 86, other 17) | script start→after render 140 ms (render 40 ms) | Tern UI-side work −50 ms |
| **Idle list CPU** (5 s) | **10.0 %** | **1.0 %** | **−9 pts (10× lower)** — old redraws 30 fps + status/ping |
| **Idle RSS** | **52.8 MB** | **77.8 MB** | **+25.0 MB (+47 %)** — resident mpv is heavier than LÖVE |
| **Playing CPU** (5 s) | **46.6 %** | **48.6 %** | ~same; decode dominates |
| **Playing RSS** | **141.5 MB** = love 52.9 + mpv 88.5 | **110.0 MB** (single mpv) | **−31.5 MB (−22 %)** |
| **Return playback → list, key→logged ready** | **620 ms** external (`setMode` 323 ms) | **225 ms** external / 190 ms internal first return; **50 ms internal after-zap return** | **~2.8×–12× faster** |
| Zap R1 → next channel | 464 ms to new mpv PID + 0.692 s to first frame = **~1.16 s** (prior v2.8 report 1.31–1.35 s) | **1.27–1.29 s** to `file-loaded` (internal 1.27 s) | no clear win; ballpark similar |
| Channel start A: accepted → first frame | **~0.94 s** first sample; repeated 2.82–2.96 s | measured to real first frame: baseline median ~3.92 s; see follow-up | **initial gap not reproduced** — network variance |
| Installed app footprint (`du`) | 17.3 MB | 10.3 MB | −7.0 MB |

Raw: `verification/perf_tern_20261216.txt` (JSON), `verification/perf_old_love_v35_20261216.txt` (JSON), `perf_tern_log.txt`, `perf_old_log.txt`.

## Reading
- **Real gain: UI lifecycle.** Old TVLive paid `love.window.setMode()` (~323 ms) + restore on every B return and a full LÖVE/SDL startup (~0.6 s beyond `love.load`) on launch. Tern keeps one mpv process: it starts in ~0.27 s and returns in 0.05–0.22 s. This removes the architectural `setMode`/restart cost that the v2.6–v2.8 work could only reduce.
- **Real gain: idle efficiency.** A static Lua overlay costs ~1 % of a core; old LÖVE ran a 30 fps loop at ~10 % and also lived alongside mpv during playback (52.9 MB resident). Tern's idle RSS is higher (+25 MB), but during playback total is lower (−31.5 MB) because there is no second UI process.
- **Playing CPU is basically flat (~47–49 %)** — decoding the HLS stream dominates in both; the UI change did not reduce decode cost.
- **Zapping is not a clear win.** Old B-lite already kept the LÖVE window closed between hops; both are ~1.2–1.35 s to next playback in our run. Tern's `file-loaded` ≠ first-frame endpoint; do not claim a zap win without a same-endpoint test.
- **Initial channel-start gap was not confirmed (follow-up below).** Old v3.5 repeated at 2.82–2.96 s, in the same range as Tern baseline; local-file first frame is ≤0.10 s for every flag config. Old flags showed no reliable network gain in A/B (and large outliers). See the follow-up section at the end of this file.
- **Feature trade-off context.** Old had 30 fps animations/transitions, live net-speed status and much larger settings parity (hidden groups, start mode, etc.). Tern omits those today, which is part of why its idle CPU is lower. If those features return, expect some of the idle gap to narrow.
- **Scope caveat.** Default modern theme, warm screen/CPU, network stream. User's current Tern state is DOS 386 + splash (adds 0.55 s splash on cold start, not included above). One run per app; network start and CPU vary.
- **Measurement artifacts excluded:** an unintended second Tern instance was running during the first attempt (duplicate log lines); corrected data is the single-PID run in the JSON above. Old exit via `q` didn't finish the quit-confirm in time and was killed after measurement; timings unaffected.

## Suggested next step
1. Port the old mpv flags to Tern and re-measure `A → first frame` / `R1 → first frame` with identical endpoints (and a couple of repeated runs).
2. If channel start stays slower, try bitrate cap/cache options first; don't trade away the huge startup/return gains.
3. Optionally re-run the full 16-check functional regression (still outstanding from Phase 6).

## Follow-up: real first-frame A/B (2026-12-16)
- Added `--msg-level=all=info,cplayer=v` to Tern launcher so `launcher.log` now contains mpv's real `first video frame after restart shown` line; added `TERN_MPV_EXTRA` test hook. No default playback flags changed.
- Tern to real first frame: baseline 4139.5 / 2625.0 / 3946.8 / 3955.3 / 3896.2 / 3048.8 ms (median ~3.92 s); old v3.5 repeated 2818.3 / 2963.0 ms. Overlapping ranges, original 0.94 s was a fast-network sample.
- A/B with all old flags: 1620.3 / 2897.7 / 2987.9 / 18202.8 / 3489.6 / 7643.8 ms — no consistent gain; did not adopt. Local-file control: every config reached first frame within the 100 ms key-hold window. Details: `verification/phase6-first-frame-investigation.md`.
