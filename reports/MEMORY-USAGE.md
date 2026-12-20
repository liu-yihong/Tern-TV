# Tern TV — memory use: where it goes and how to lower it

**2026-12-20.** Experiments on copies only; no project files changed.
**Short answer:** the Lua app is not the problem (2–6 MB). Almost all memory is mpv: decoders, the stream buffer, and memory that glibc keeps after a stop. Freeing that memory when playback stops, plus two mpv options, cut playback memory by about a sixth and memory back on the list by over 40% in testing, with no feature removed.

## 1. What the project notes already say

From `docs/performance-comparison.md` and the soak tests in `docs/` (all `VmRSS`, i.e. total resident memory):

| Situation | Memory | Note |
|---|---:|---|
| Idle on the list after launch | 77.8 MB | +25 MB vs. the old LÖVE TVLive (52.8 MB), because mpv stays loaded |
| Playing, software decode | 110 MB | −31.5 MB vs. the old app, which ran a UI process *and* mpv |
| Playing, hardware decode, 1080p | 200–255 MB | 2 h soaks with network drops: bounded at 203–256 MB, no crash or restart |
| One early hardware-decode run | 172 → 402 MB | 10 min with a measurement script attached; flattened at the end |
| 10-min device run | 231.5 → 236.5 MB | Still rising slightly at the end; later 2 h runs stayed bounded |

The device has about 2 GB of RAM, with about 1.5 GB available at idle. Tern TV uses 10–15% of it, so this is tuning, not a fix.

## 2. Where the memory goes

| Part | Size | How measured |
|---|---:|---|
| Tern TV's Lua code and data, modern theme | **2.3 MB** | Lua heap in the test harness after boot, 633-channel playlist |
| Same, DOS 386 theme | **6.0 MB** | Same, with the retro bitmap canvas |
| Fallback glyph atlas | 1.2 MB | Loaded only when needed (not at boot) |
| Pinyin search data | 1.0 MB | Loaded only when search is used |
| Bundled fonts | 6.8 MB of files | File-backed and shareable; modern falls back to `DroidSansFallbackFull.ttf` (4 MB) |
| **mpv itself** | **the rest** | Decoder threads, demuxer buffer, freed-but-kept heap, libraries |

**Conclusion:** shrinking Lua tables or fonts can save a few MB at most. The real levers are in mpv.

## 3. Experiments

### Setup

- A 2-minute **1080p25 H.264 + AAC HLS** stream (4 Mbit/s, 4-second segments) and a 1-minute 720p one, served over local HTTP like an IPTV source.
- mpv 0.37 (Ubuntu, x86-64, glibc 2.39), `--vo=null --ao=null`, software decode.
- **Baseline = your launcher's current options:** `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0`, plus `--vd-lavc-threads=5`, matching what mpv picks on the 4-core RK3562.
- Memory read from `/proc/<pid>/status` (`VmRSS`, `RssAnon`, `RssFile`).

### 3.1 One 70-second playback, one option at a time

| Configuration | Memory while playing | Change |
|---|---:|---:|
| A. Baseline | 140.5 MB | — |
| B. A + `MALLOC_ARENA_MAX=2` | 140.8 MB | none |
| C. A + `--vd-lavc-threads=2` | 119.1 MB | **−21 MB** |
| D. A + `--demuxer-max-bytes=8MiB` | 121.5 MB | **−19 MB** |
| E. A + `--cache-secs=10 --demuxer-readahead-secs=10` | 121.5 MB | **−19 MB** |
| F. B + C + D | 99.3 MB | **−41 MB (−29%)** |

### 3.2 The real usage pattern: one long-lived mpv, switching channels

This mirrors the app: mpv starts idle, then loads stream after stream (a "zap" is one channel change), then stops back to the list.

| Step | Baseline | `MALLOC_ARENA_MAX=2` |
|---|---:|---:|
| Idle, nothing played | 49 MB | 54 MB |
| After 2 zaps | 168 MB | 161 MB |
| After 8 zaps | 176 MB | 175 MB |
| After 24 zaps | 176 MB | **189 MB** |
| **Stopped, back on the list** | **176 MB** (nothing freed) | 188 MB |

**Findings:**
1. **Memory climbs after the first plays, then levels off** (here after about 8 zaps). This matches the device soaks: growth, then a plateau.
2. **Stopping frees nothing.** glibc keeps the freed memory in its heap instead of returning it to the system. This is the "memory goes up after launch and stays up" pattern.
3. **Limiting glibc's arenas doesn't help;** it was slightly worse.

### 3.3 Freeing memory on stop: `malloc_trim(0)`

The same pattern, then glibc's `malloc_trim(0)` called inside mpv after the stop (here via a debugger attach; in the app it would be one FFI call):

| Step | Baseline options | Tuned options¹ |
|---|---:|---:|
| Idle | 48 MB | 49 MB |
| Playing after 8 zaps | 156 MB | **130 MB** |
| Stopped, back on the list | 156 MB | 130 MB |
| **Stopped + `malloc_trim(0)`** | **120 MB** | **88 MB** |
| Playing again (1 zap) | 184 MB | 131 MB |
| **Stopped + trim again** | **143 MB** (creeping up) | **89 MB** (stable) |

¹ Tuned: `--vd-lavc-threads=3 --cache-secs=30 --demuxer-max-bytes=16MiB`.

**Findings:**
1. **Trim returns 36–42 MB every time** and changes nothing the user can see.
2. It doesn't get back to idle, because some memory stays fragmented. With the baseline options that remainder grows from session to session (120 → 143 MB). With the tuned options it stays flat (88 → 89 MB).
3. In every run about 35–44 MB of the total was file-backed (`RssFile`): shared libraries and fonts that the system can reclaim. The real cost is `RssAnon`.

## 4. Recommendations

| # | Change | Expected effect | Feature cost | Confidence |
|---|---|---|---|---|
| 1 | **Call `malloc_trim(0)` about 1 s after playback stops** | −35 to −40 MB on the list; stops the creep between sessions | none | high (glibc on EmuELEC; the app already uses LuaJIT's FFI) |
| 2 | **Limit the buffer by time:** add `--cache-secs=30`, lower `--demuxer-max-bytes` to `16MiB` | up to −19 MB; less on live streams | none expected: live HLS rarely buffers more than about 30 s (the device logged 28 s) | medium (confirm Wi-Fi-drop recovery on the device) |
| 3 | **`--vd-lavc-threads=3`** (software decode only) | about −15 MB (5 → 2 threads saved 21 MB) | possible dropped frames on heavy 1080p software decode | medium (check 丢帧 on the device) |
| 4 | **Measure hardware decode against software decode on the same stream** | unknown: the notes show 200–255 MB vs. 110 MB, but on different streams and days | — | to investigate; `--hwdec-extra-frames` is the first option to try |
| — | Limit glibc arenas (`MALLOC_ARENA_MAX`) | none, or worse | — | rejected |
| — | Shrink Lua data or fonts | ≤ 6 MB | — | not worth it |

### Sketch for #1 (in `tv.lua`, where playback returns to the list)

```lua
local ffi = require("ffi")
pcall(ffi.cdef, "int malloc_trim(size_t pad);")
local function trim_heap()
  local ok, freed = pcall(function() return ffi.C.malloc_trim(0) end)
  log("heap trim " .. (ok and ("ok freed=" .. tostring(freed)) or "unavailable"))
end
-- after `stop` / when the list is shown again:
mp.add_timeout(1, trim_heap)   -- 1 s later, so mpv has finished releasing the decoder and demuxer
```

- `malloc_trim` is thread-safe and takes the allocator locks itself. Calling it once per stop, not on every key press, keeps any pause off the UI.
- `pcall` keeps the app working on a libc without `malloc_trim` (e.g. musl): it just logs `unavailable`.

### Sketch for #2 and #3 (in `deploy/tern-tv.sh`)

```sh
--demuxer-max-bytes=16MiB --demuxer-max-back-bytes=0 --cache-secs=30 \
--vd-lavc-threads=3 \
```

## 5. Measure the right number

The notes track `VmRSS`, which includes shared, reclaimable library and font pages: 35–44 MB in these runs, more on the device with the Mali GPU driver. For decisions, log:

- **`RssAnon`** from `/proc/<mpv pid>/status`: memory only mpv is using.
- **`MemAvailable`** from `/proc/meminfo`: what the system can still give out.
- Optionally **`Pss`** from `/proc/<pid>/smaps_rollup`, for a fair split of shared pages.

## 6. Device test plan

1. **Baseline:** current build, hardware decode **on**, one 1080p stream. Do 20 zaps between two channels, stop, wait 5 s. Log `RssAnon`, `VmRSS` and `MemAvailable` after each step.
2. Repeat with hardware decode **off**, on the **same streams**, to settle recommendation #4.
3. Apply #1 only; repeat step 1. Expect `RssAnon` on the list to fall by tens of MB and to stop creeping across 3 play/stop sessions.
4. Apply #2 + #3; repeat with hardware decode off. Watch **丢帧** in the info card on the heaviest 1080p channel, and do one Wi-Fi off/on to confirm the buffering card and recovery still behave.
5. Keep whichever changes pass; re-run the 2-hour soak once.

## 7. Limits of these experiments

- They ran on x86-64 with mpv 0.37, software decode and no video output. The device runs mpv 0.42 (the hardware build) or stock mpv on ARM, with SDL output, the Mali driver and RKMPP. **The direction of each result should carry over; the exact MB won't.**
- The test stream was served locally, so the buffer filled instantly. On real live streams, the 32 MiB cap is rarely reached, and #2 saves less.
- Thread-count effects apply only to software decode. With RKMPP hardware decode, ffmpeg's software decoder threads aren't used.
