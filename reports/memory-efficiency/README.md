# Tern TV — can it use less memory without losing capability?

**Date:** 2026-12-20 (CST) · **Device:** NGP45HT (2,011,932 kB RAM, 2,559 MiB swap) · **Current build:** Tern TV 26.12.20, app/b
**Question:** the companion report [MEMORY-USAGE.md](../MEMORY-USAGE.md) says almost all memory is mpv and proposes several levers from x86 experiments. Is it possible to make Tern TV use less memory on the real device **without compromising any capability**? Which levers are real, which are noise, and what should be done?

**Status:** investigation only. No application, test, build or launcher code was changed. This folder adds this report plus the real-device measurements in [data/summary-table.csv](data/summary-table.csv). The original report is left as written; this report records where its hypotheses held, changed, or were refuted.

> **Implementation status — flight 26.12.20b (2026-12-20):** the two recommendations below are now implemented: **P0** guarded `malloc_trim(0)` about 1 s after stop/terminal fail (`src/memtrim.lua`, 7a0344c + generation guard d472f65) and **P1** software-path-only `--vd-lavc-threads=3` (`deploy/tern-tv.sh`). Flight `26.12.20b` (seq 26122002, build `tern-tv-26.12.20b`, build commit `d472f65`) is **PUBLISHED 2026-12-20T20:19:45Z** (release **490372713**; tag/main **`44ec880`**; CI tag 50674913745/main 50674892184; 7 uploaded assets; anonymous verification PASSED). **Device validation Task-156 is PASS with limits (2026-12-20):** real update 26.12.20→26.12.20b; **P0 production trim timer** 3 cycles RssAnon −50.6/−40.9/−39.5 MiB (post-trim 83.6→84.2→84.8), quick-replay/rapid-stop guards; **P1 SW-only `--vd-lavc-threads=3`** −21.3 MiB RSS at play, hardware path unchanged; radio/listen-only/sleep smoke; **2h10 soak / 7×12 s outages** (same PID, 7/7 recovered same line, 0 drops/failovers/stops, post-trim RssAnon 93.8 MiB); limits noted. Record: [device-validation-26.12.20b.md](device-validation-26.12.20b.md). Implementation, artifact data and results: [docs/memory-efficiency.md](../../docs/memory-efficiency.md). The **"investigation only"** status below describes the original study; measurements remain the baseline evidence (they used a sandbox helper + IPC, not the production 1 s path), and the original report text is kept as written.

---

## 1. Short answer

**Yes — modestly, and only in the "stopped / back on the list" state. The playing-footprint is largely intrinsic; there is no free 20–40 MiB win while a 1080p channel is playing without risking something the app currently guarantees.**

1. **One change is clearly worth doing: call glibc's malloc_trim(0) about 1 s after playback returns to the list** (also after a terminal playback failure). On the NGP45HT this returned **48.8 MiB VmRSS/RssAnon after the first stop following 20 zaps** and **38.9 MiB after the next stop**, improved **MemAvailable by 48.1 / 39.4 MiB**, and kept the stopped level flat (**85.3 → 86.3 MiB RssAnon**) where the untrimmed baseline crept **133.9 → 147.7 MiB**. No feature, quality, buffer, or startup cost is expected, because it only returns already-free heap pages while the player is idle. It does **not** lower playing peak, and it does not get all the way back to a fresh idle (see §5.5).
2. **Do not lower the demuxer cache on this evidence.** The x86 report's predicted cache saving did not reproduce on a live 1080p stream: **16 MiB + 30 s cap was indistinguishable from baseline** (play 205.8 vs 201.2–214.2 MiB VmRSS; stop 203.0 vs 200.4–201.7; cache filled to 27.0 s, not clipped). The cache simply was not filling 32 MiB on this stream. Lower caps also cut into the 41–47 s buffers seen in older soak stats and put the 7 × 12 s outage recovery at risk. Reject, or re-test only on a stream that really fills the cache and after outage tests.
3. **Keep hardware decode.** Same-stream hardware (rkmpp-copy) vs the app's software path (stock mpv --hwdec=no) showed hardware uses **~35 MiB less RssAnon** after warm-up (play 104.5–105.6 vs 141.1; after zaps 130.2–133.7 vs 167.0; stopped 130.3–133.9 vs 168.4) and **about half the CPU** (64–87% vs 150–172% of one core), with 0 drops at 25 fps on a 1080p25 H.264 stream. Hardware carries 30–50 MiB RssShmem while playing; total VmRSS at first play is similar, but private memory and CPU are clearly better. Do not disable hardware decode for memory.
4. **A software-only candidate exists: --vd-lavc-threads=3.** On the software path (stock mpv 0.34, hwdec off) it cut **19–21 MiB RssAnon / 16–22 MiB VmRSS** at play, after zaps and after stop vs the default (e.g. stop 199.9 vs 220.8 MiB VmRSS, 147.7 vs 168.4 RssAnon), with 0 drops, 25 fps and similar CPU (160 vs 166% at play; 145 vs 155% after zaps). It has **zero effect when hwdec=1**, which is the current device setting. Treat as an optional lean/software-path tuning after heavier-stream drop tests, not as a hardware-path fix.
5. **Memory is not a current constraint, and none of this is a bug fix.** MemAvailable never fell below about **1,394 MiB** in any run (2,011,932 kB total; ~1.5 GiB idle), swap use stayed flat at 55,572 kB, and the 2-hour hardware soaks were bounded (peak 256,144 kB VmRSS in uiux16; final 254,696 kB). Tern TV is roughly **5–12% of RAM** in ordinary use, ~13% in the heaviest soak. This is session hygiene and headroom, not an OOM or stability fix.
6. **Do not spend effort on** the Lua tables/fonts (a few MiB; 4.5 MiB of retro FFI buffers is the largest Lua-side item), glibc arena caps (previous x86 test showed no gain/worse), vd-queue-* (disabled by default; enabling could increase memory), --hwdec-extra-frames (likely inert for this patched RKMPP), cache-on-disk, restarting mpv, or removing the always-on window.
7. **What would change the other verdicts:** a stream that actually fills the 32 MiB cache (then re-test 16 MiB + 45–60 s, and 7 × 12 s blackholes), a same-binary hardware-off test on the bundled mpv 0.42, a heavier 1080p50/4K software-decode test for threads=3, and a 2-hour soak with the trim timer installed.

### Decision table

| Lever | Where it helps | Device evidence (MiB) | Capability risk | Verdict |
|---|---|---|---:|---|
| **Delayed malloc_trim(0) after stop** | After playback / list state, session creep | **−48.8 then −38.9 RssAnon**; MemAvailable **+48.1 / +39.4** | none expected (only free heap; guard the timer) | **Do first.** First candidate to ship. |
| **Software --vd-lavc-threads=3** | Software decode / lean / stock only | **−19 to −21 RssAnon**, −16 to −22 VmRSS; 0 drops @1080p25 | possible drops on heavier SW decode; **no effect with hwdec=1** | Optional software-only tuning after heavier-stream tests. |
| **--demuxer-max-bytes=16MiB --cache-secs=30** | Supposedly playing peak | **no measurable gain** (205.8 vs 201.2–214.2 play; 203.0 vs 200.4–201.7 stop) | clips 41–47 s observed buffers; 12 s outage risk | **Reject on this evidence.** |
| **Disable hardware decode** (hwdec=0) | Private memory? | **worse**: +35 RssAnon after warm-up; ~2–2.4× CPU | loses hardware decode, more heat/CPU | **Reject.** Keep rkmpp-copy. |
| **--hwdec-extra-frames / --vd-queue-*** | Possibly HW frame pool | not measured; extra-frames likely inert; queue is off by default | queue can add memory/latency; no positive evidence | Not a memory lever now. |
| **--hwdec-threads=2 (bundled 0.42)** | HW thread stacks / decoder pools | **untested** | throughput/drop risk | Cheap next experiment, not a recommendation. |
| **Lua data / fonts / retro FFI** | Lua heap | ≤ ~5–6 MiB; fonts file-backed; 4.5 MiB retro FFI is largest | complexity for tiny gain | Not worth it. |
| **glibc env thresholds** (MALLOC_TRIM_THRESHOLD_, MALLOC_MMAP_THRESHOLD_) | Zero-code alternative/complement to trim | **untested on device** | CPU/fragmentation trade-offs unknown | Worth one A/B after trim; not assumed. |
| **Arena cap (MALLOC_ARENA_MAX)** | Allocator | x86: none or worse | none meaningful | Reject (previous report). |
| **Restart mpv on B / remove force-window / cache-on-disk** | Possibly idle or heap | not measured; structurally different | breaks fast return/instant list; slow; storage wear | Reject for this goal. |

---

## 2. How I thought about it — hypotheses and where they changed

I treated the previous report as a hypothesis set, not as truth. Its central conclusion is right: the Lua app is small (2.3–6 MiB range in its x86 harness; 1.88 MB / 1.79 MiB of Lua source including generated data) and mpv owns the memory. So the only levers worth device time must be inside **mpv's process**: its heap after free, its demuxer cache, its decoder threads/frame pools, or its hardware buffers. Anything that changes **what the player can do** (buffer depth, decode path, resolution, windowing, restart) has to justify itself against the app's real capability guarantees, not just save a few MiB.

The practical questions for every idea:

1. Does it reduce **RssAnon** (memory the process actually owns), or only **VmRSS** (which includes file-backed libraries/fonts and shared GPU/decoder pages)?
2. Does it reduce **playing peak**, or only the **stopped/list state**? Those are different product goals; the previous report's headline mixed them.
3. What does it cost in capability: buffer resilience (the 7 × 12 s WAN blackholes), 25 fps / 0 drops, hardware decode, 1080p bitrate quality, fast first frame/zap/return (the app's architectural win — 274 ms cold start, 225 ms return, ~1.27 s zap to file-loaded), radio/FLAC/Opus/HLS coverage, listen-only/sleep, five themes, updates?
4. Is the evidence from **this device, this build, this stream** or from x86 with different mpv/glibc/vo/ao? The previous report's x86 experiments are labelled exploratory; its device test plan had not been run.

Three findings changed my expectations:

- **The cache caps did not help at all.** I expected 16 MiB + 30 s to save something, but the live HLS cache duration was only ~27 s, matched baseline, and the tuned run was inside baseline run-to-run noise (no cache-bytes value was recorded, so we cannot say whether the 16 MiB cap bound or the 32 MiB ceiling was reached). That moved cache tuning from "first or second candidate" to "reject unless a stream actually fills the cache".
- **Software decoding was not the lower-memory path after warm-up.** The old note's "110 MB software vs 200–255 MB hardware" compared different dates/streams/settings and used VmRSS. On the same stream, the software default used **more** RssAnon (+35 MiB) and twice the CPU; hardware's first-play VmRSS could look larger (r1: 214.2 vs 201.3; r2: 201.2 vs 201.3) because it held 30–50 MiB RssShmem, while private memory and CPU were lower. Disabling hardware decode is not a memory optimisation here.
- **malloc_trim is real on the device and stronger than expected** (−50 MiB RssAnon after 20 zaps, stable across cycles). The first trim test failed because the F10 key never reached the helper; switching to an IPC script-message proved it. That is a reminder to verify the mechanism, not just the plan.

**What would change my mind** is listed at the end of §6.

---

## 3. What was known — and what needed qualification

The previous report's evidence base and the wider repository's device data are not one comparable dataset. This matters because several headline numbers in it are from different days, themes, streams and even units.

| Evidence | What it measured | How to read it now |
|---|---|---|
| 2026-12-16 performance comparison ([performance-comparison.md](../../docs/performance-comparison.md), raw verification files) | Tern idle **77.8 MB** / playing **110.0 MB** VmRSS (decimal MB, as reported), **modern theme, software decode**, 633-channel source; old LÖVE app 52.8 idle / 141.5 playing (sum of processes) | Historical and valid for that setup; **not the current build**. Current 26.12.20, dos386, hwdec=1: idle **104.3 MiB**, playing **201–214 MiB**. The old-vs-Tern comparison is total-process VmRSS, not like-for-like mpv; the 141.5 figure sums two processes and double-counts shared pages (PSS would be the unique-memory metric); only the total −31.5 MB win is fair. |
| uiux9 2h10 hardware soak (2026-12-18) | **177,368 → 211,388 kB**, full range 177,368–218,520 kB VmRSS; 131 samples; mono, guovin_api, CCTV-4, rkmpp-copy, 7 × 12 s WAN blackholes | A second 2 h data point. In decimal MB: 177.4–218.5; the old doc's 173.2–213.4 used MiB. Not 200–255 MB. |
| uiux16 2h10 hardware soak (2026-12-19) | **235,908 → 254,696 kB**, min 203,004 / max 256,144 kB; amber, guovin_full, CCTV-6, rkmpp-copy, 7 × 12 s blackholes, same PID | The **only** run behind "200–255 MB". Still the best long-run evidence; bounded, not flat (first→last +18,788 kB = +18.3 MiB; 7/7 recoveries). |
| 10-minute hardware run (2026-12-17) | 231,532 → 236,544 kB VmRSS; 1080p rkmpp-copy; still rising slightly at end | Traceable to the audit summary and raw soak CSV; not contradicted. |
| Early Gate3b instrumented soak (2026-12-17) | 172,316 → 402,176 kB VmRSS; 1080p25; a probe script attached; 0 drops | An unresolved early outlier; the only 402 MB point. Not a steady-state expectation; do not use it as the baseline. |
| **This study, 2026-12-20** | 26.12.20 app/b, dos386, hwdec=1, rkmpp-copy, 1080p H.264 + AAC, 20 zaps, IPC instrumentation; see §5 | Current baseline and the only data with RssAnon/RssFile/RssShmem/MemAvailable. Values below are **MiB = kB/1024** unless noted. |

**Corrections / qualifications to [MEMORY-USAGE.md](../MEMORY-USAGE.md):**

1. **"2-hour soaks 200–255 MB"** → only uiux16; the other 2 h soak was 177–219 MB (decimal), and earlier hardware UI gate runs ranged 168–402 MB. Give build, date, stream, theme, bitrate when quoting any VmRSS.
2. **"Stopping frees nothing"** is directionally right on device for RssAnon; it is not literally nothing in VmRSS: stop1 freed ~1–7 MiB of file pages across runs (r1 ~0.9, r2 ~7.0 MiB), while **RssAnon was flat or rose (133.7→133.9 MiB r1; 130.2→130.3 r2)**. The second play/stop added **+13.8–14.6 MiB RssAnon**. That is the creep to target.
3. **"Stops the creep between sessions"** was only shown in x86 as tuned+trim, n=2. **New device evidence supports trim alone**: after trim, stopped RssAnon **85.3 → 86.3 MiB** across two cycles vs untrimmed **133.9 → 147.7**. Still only a single device run; repeat in a 2 h soak before release.
4. **Cache #2 "−19 MB"** was never an isolated 16 MiB + 30 s result: −19 was 8 MiB alone or 10 s+10 s readahead. On this device 16 MiB + 30 s gave **no measurable saving**; cache duration was 27.0 s (baseline 27.4; older soak stats had 41–47 s buffers). Treat "rarely >30 s" as false: gate2 baseline stats show 209/302 samples >30 s (max 46.8 s), gate3a 189/307 (max 41.2 s). The 28 s figure was one run (gate3b).
5. **Threads "−15 MB"** → the x86 test was 5→2 = −21 MB, not 5→3. The mpv default is auto (0); no fixed auto thread count was recorded in this study, and the x86 5 was an x86 observation. Software-only. Current device hwdec=1 makes it irrelevant. New device 3-thread test: **−19 to −21 MiB RssAnon** on SW path.
6. **"Hardware 200–255 vs software 110"** compared different streams/days/settings and VmRSS. Same-stream device test: hardware is **better** in anon memory after warm-up and CPU; do not disable it for memory. (Caveat: SW used stock 0.34 vs HW bundled 0.42 — shipped paths, not same binary.)
7. **--hwdec-extra-frames as "first option"**: the patched RKMPP build removed HW_FRAMES_CTX, so it is likely inert. More relevant untested candidates are --hwdec-threads and same-binary SW; vd-queue-enable defaults no.
8. **Device RssFile is 47–73 MiB on hardware runs** (all runs 40–73 MiB), not the report's 35–44 (x86); RssShmem can be 30–50 MiB while hardware-playing. Pss on this RK device sometimes reads **above** VmRSS during play/zaps (e.g. 224.1 vs 202.6 after zaps) — likely dmabuf/GPU accounting; use VmRSS/RssAnon/MemAvailable for decisions, Pss only as footnote.
9. **"MemAvailable ~1.5 GB"**: measured **1,329,404 kB (1,298 MiB) with ES active** at 12:50 and **1,659,368 kB (1,620 MiB) with ES stopped** in the 12:53 snapshot; in the runs it was 1,394–1,551 MiB. "10–15%" is the heaviest HW case (236–256 MB); idle is ~5%. Neither is a constraint.
10. **x86 numbers (140.5/119.1/…, 35–44 RssFile, Lua 2.3/6.0) have no raw artifacts in the repo** (report-only; new checks found no scripts/CSVs). Treat them as exploratory; the Lua/fonts order of magnitude is supported by static source files (1.88 MB / 1.79 MiB Lua, 6.78 MB fonts). Lua heap 2.3/6.0 is not directly reproduced here; static retro FFI buffers are 4.5 MiB (0.75 SHARED_PIX + 3.0 SHARED_OUT + 0.75 last_list_pix), so DOS may be ~6.8 MiB rather than 6.0.

Unit convention: **this report uses MiB (kB/1024)** for device numbers and cites old reports in their own units. 1 MiB = 1,048,576 B. Raw kB remain in the CSVs.

---

## 4. Where the memory goes on the real device

**Baseline (hardware rkmpp-copy, launcher's 32 MiB demuxer, 20 zaps, two runs r1/r2; MiB):**

| Step | VmRSS | RssAnon | RssFile | RssShmem | Pss* | MemAvailable | Threads |
|---|---:|---:|---:|---:|---:|---:|---:|
| idle, settled | 104.3 | 57.0–57.1 | 47.2 | 0 | 88.6 | 1547.7–1550.9 | 19 |
| play 20 s | 201.2–214.2 | 104.5–105.6 | 66.7 | 30.0–42.0 | 192.3–195.1 | 1437.3–1443.7 | 23 |
| after 20 zaps | 202.6–207.4 | 130.2–133.7 | 68.9–71.2 | 0–6.0 | 220.5–224.1 | 1409.2–1410.8 | 23 |
| stop, 10 s | 200.4–201.7 | 130.3–133.9 | 67.8–70.1 | 0 | 169.8–173.3 | 1469.0–1471.7 | 19 |
| play 2, 10 s | 222.2–229.8 | 144.1–147.2 | 68.0–72.5 | 10.1 | 230.7–237.9 | 1394.0–1399.3 | 23 |
| stop 2, 10 s | 208.1–211.8 | 144.9–147.7 | 60.3–66.9 | 0 | 184.3–187.2 | 1456.5–1459.6 | 19 |

*Pss is shown for completeness only; on this RK device its shmem component can exceed VmRSS (see §3 #8). Do not use Pss for pass/fail here.*

What the columns mean for a decision:

- **VmRSS** is total resident pages: private anonymous + file-backed (shared libraries, fonts, code) + shared memory (GPU/decoder dmabuf). It overstates "memory Tern TV needs" and hides where a change acts. Idle already has **47 MiB file-backed**; playing has **66–73 MiB file + 30–50 MiB shmem**.
- **RssAnon** is the process's private anonymous memory — the honest "cost" target: **57 MiB idle → 104–106 play → 130–134 after 20 zaps/stop → 145–148 after the second cycle**. This is the creep.
- **RssShmem** (30–50 MiB while hardware playing, 0 at idle/stop) is GPU/decoder shared buffers; malloc_trim cannot touch it and it is not in RssAnon. It explains why total VmRSS at first play can look similar between hardware and software even when private memory differs.
- **MemAvailable** is the system-level consequence: **1,394–1,551 MiB** in every run; minimum ~1,394 MiB after play2 in baseline r1. SwapUsed flat at **55,572 kB**. The device is not under memory pressure.
- **Threads**: 19 idle → 23 while playing hardware (decoder/IO/VO threads), back to 19 at stop. Software: 14 → 21 (default) or 20 → 25 (threads=3) — thread count alone is not a memory proxy.
- **Lua/UI** is a small part of RssAnon: modern harness was 2.3 MiB; DOS uses ~4.5 MiB persistent FFI buffers (two shared canvases + last-list snapshot) plus bitmap/glyph tables. The **DOS 386 theme is the current device theme** and idle VmRSS is 104.3 MiB here; the old 77.8 MB was modern and a different build. Even eliminating all Lua/FFI work would save only a few MiB and would risk the DOS wipe feature.
- **Fonts** (6.78 MB on disk; DroidSansFallbackFull 4.03 MB) are file-backed/shared; they show in RssFile and are reclaimable, not an RssAnon lever.
- **What's left** is mpv: demuxer/cache buffers, decoder frames and thread-local arenas, the SDL/VO path, and glibc's retained heap. This is consistent with the previous report.

**The creep, restated:** fresh idle RssAnon 57 MiB. One play cycle + 20 zaps raises it to ~134 MiB; stopping does not lower it. A second play/stop raises it to ~145–148 MiB. VmRSS goes 104 → 202–212 → 208–212. That is ~75–90 MiB of extra anonymous memory accumulated in two cycles; malloc_trim targets exactly this — after the first stop it returned 50 MiB, after the second 39 MiB.

---

## 5. Device experiments

### 5.1 Setup and method

- **Build:** installed app/b **26.12.20** copied into a sandbox on the device (/storage/roms/.tern-mem-test/sandbox, with its own TERN_HOME); launcher run as in production with TERN_GAMEDIR/TERN_APP_DIR pointing at the sandbox and TERN_HWDEC=1|0, TERN_MPV_EXTRA. No project files or installed app files changed. ES was stopped for the duration (restarted at the end).
- **Streams:** two-channel test playlist taken from guovin_full: MEM-A CCTV-4 (1080p, H.264 High, AAC-LC stereo) and MEM-B CCTV-10 (1080p). IPC reported **1920×1080, 25 fps, hwdec-current=rkmpp-copy, frame-drop-count=0** for the normal hardware runs. Upstream occasionally served 1280×720 30/25 fps (noted; trim_ipc's first play was 720p30, and one trim_full zap was 720p30). Bitrate was not recorded; cache duration was.
- **Protocol:** boot → 7 s idle settle → play 20 s (samples at 5 s and 20 s) → **20 UP/DOWN zaps** between MEM-A and MEM-B (wait for playback-restart; samples after zap 1/10/20 and 3 s settle) → stop (B) → samples at 5 s and 10 s → for runs marked second, play MEM-A 10 s → stop → samples. trim_full/trim_ipc add manual malloc_trim(0) calls after the stop samples (see §5.5).
- **Metrics:** /proc/<mpv pid>/status VmRSS/RssAnon/RssFile/RssShmem/VmHWM/Threads; /proc/<pid>/smaps_rollup Pss*; /proc/meminfo MemAvailable; /proc/<pid>/stat CPU%; mpv IPC for codec/resolution/fps/drops/hwdec-current/demuxer-cache-duration; app log for stop→list latency (bench stop-to-list). All runs use the IPC socket (small instrumentation overhead; same for all).
- **Caveats:** baseline ×2, other configs single runs; one ES-stopped sandbox; 2–3 min per run, not 2 h; no thermal/battery measurements; no induced WAN outages; upstream 720p variation noted. **Values are MiB (kB/1024)**. Raw: [data/summary-table.csv](data/summary-table.csv), [data/all-rows.csv](data/all-rows.csv), per-run files in [data/runs/](data/runs/), and the detailed device note at verification/memory-efficiency-20261220/report.md (local evidence; not shipped/committed).

### 5.2 Baseline hardware: two runs, reproducible creep

Baseline r1/r2 are in the table in §4. Observations:

- r1 and r2 agree on idle (104.3), stop1 RssAnon (133.9 vs 130.3) and stop2 RssAnon (147.7 vs 144.9); the spread is ~2–4 MiB on most steps, larger for VmRSS at play20 (201–214) as shmem/cache varied.
- **20/20 zaps succeeded** in both baseline runs; **0 frame drops**, 25 fps; stop-to-list 50–80 ms; cache durations 15.7–27.4 s. No Lua errors, crashes or non-zero exits; routine SDL/hook log noise was unchanged.
- Stop1 → stop2: RssAnon **133.9 → 147.7** (r1) and **130.3 → 144.9** (r2); VmRSS 201.7 → 208.1 / 200.4 → 211.8. Stopping alone did not recover the memory.

### 5.3 Cache tuning: a clean negative result

tuned_sec: --demuxer-max-bytes=16MiB --demuxer-max-back-bytes=0 --cache-secs=30 added via TERN_MPV_EXTRA (the launcher's own 32 MiB args remain before it; the later value wins). Same 20-zap/second-cycle protocol, hardware.

| Step | Baseline r1 VmRSS / Anon | Baseline r2 | Tuned (16 MiB, 30 s) |
|---|---:|---:|---:|
| idle | 104.3 / 57.1 | 104.3 / 57.0 | 104.2 / 57.0 |
| play 20 s | 214.2 / 105.6 | 201.2 / 104.5 | 205.8 / 106.4 |
| after 20 zaps | 202.6 / 133.7 | 207.4 / 130.2 | 209.9 / 133.1 |
| stop 10 s | 201.7 / 133.9 | 200.4 / 130.3 | 203.0 / 133.3 |
| play 2, 10 s | 229.8 / 147.2 | 222.2 / 144.1 | 224.8 / 146.9 |
| stop 2, 10 s | 208.1 / 147.7 | 211.8 / 144.9 | 214.1 / 147.4 |
| cache duration (play 20 s) | 27.4 s | — | **27.0 s** |
| stop-to-list | 50–80 ms | — | 50–70 ms |

**Reading:** the tuned run is entirely inside the baseline range; it did not reduce any stage. The cache duration was **not clipped** (27.0 s vs 27.4 s baseline). No cache-bytes value/bitrate was recorded, so we cannot say whether the 16 MiB cap bound or the 32 MiB ceiling was reached — only that lowering the cap saved no measurable memory here. On other streams older soak stats show buffers up to 41–47 s, which a 30 s cap would clip; and any cut has to pass the 7 × 12 s outage recovery. **Do not add cache caps for memory.** (If the goal is a predictable upper bound on very high-bitrate streams, that is a separate robustness question; start at 45–60 s and test outages before 30 s.)

### 5.4 Hardware vs software, and software thread cap

**Hardware vs software** — same two channels, same protocol, 20 zaps, one cycle; hardware = bundled mpv 0.42 + rkmpp-copy; software = app's TERN_HWDEC=0 path → stock /usr/bin/mpv 0.34 --hwdec=no, auto threads. This is the **shipped** pair of paths, but the binaries/versions differ (caveat).

| Step | HW baseline r1/r2 (Anon; VmRSS) | SW default (Anon; VmRSS) | SW threads=3 (Anon; VmRSS) |
|---|---:|---:|---:|
| idle | 57.0–57.1; 104.3 | 52.6; 92.9 | 52.9; 93.3 |
| play 20 s | 104.5–105.6; 201.2–214.2 | 141.1; 201.3 | **121.8; 184.8** |
| after 20 zaps | 130.2–133.7; 202.6–207.4 | 167.0; 235.6 | **147.3; 213.8** |
| stop 10 s | 130.3–133.9; 200.4–201.7 | 168.4; 220.8 | **147.7; 199.9** |
| play CPU (one core) | 64–67% | 166.5% | 160.1% |
| zap_20 CPU | 82.7–87.2% | 154.6% | 145.0% |

After-zaps sample (3 s later): HW 67.8–70.4%; SW default 172.4%; SW threads=3 171.2%.
| drops / fps | 0 / 25 | 0 / 25 | 0 / 25 |
| cache duration | 27.4 s | 25.8 s | 20.5 s |

- **Hardware is not the memory villain:** on the same stream, software default used **+35 MiB RssAnon** after warm-up and **~2–2.4× the CPU**; after 20 zaps software VmRSS was +28–33 MiB higher (and +19–20 MiB at stop). Hardware's first-play VmRSS is similar (r1 higher, r2 equal) because of 30–50 MiB RssShmem. **Keep hardware decode**; disabling it increases CPU/heat and RssAnon memory without any memory benefit.
- **--vd-lavc-threads=3 on software** cut **19–21 MiB RssAnon / 16–22 MiB VmRSS** vs SW default at play/zaps/stop, with 0 drops and similar CPU; cache duration 20.5 s (stream variance; same content). /proc/Threads was 25 vs 21 — counterintuitive, but the memory result is measured, not inferred. sw_threads2 was skipped (time); --vd-lavc-threads is **software-only** and has no effect when hwdec=1.
- **Caveat:** the hardware path uses bundled mpv 0.42; software uses stock 0.34 (that is how the app's launcher chooses). A same-binary --hwdec=no with the 0.42 bundle was not run. Do not convert this into a universal "hardware uses X less" claim; it is evidence against disabling the hardware path for memory.

### 5.5 malloc_trim: the one strong positive result

malloc_trim was called from a **sandbox-only** helper Lua script loaded alongside the app (--script=/tmp/mem_trim.lua), using LuaJIT FFI: pcall(ffi.cdef, "int malloc_trim(size_t pad);"), then pcall(function() return ffi.C.malloc_trim(0) end). The helper was triggered by IPC **script-message mem-trim**; it wrote "F10 malloc_trim ok=true freed=1" to a log for each call. Two valid hardware runs:

**trim_full — primary: hardware, 1080p25, 20 zaps, same protocol (MiB):**

| Step | VmRSS | RssAnon | RssFile | RssShmem | Pss* | MemAvailable |
|---|---:|---:|---:|---:|---:|---:|
| idle | 104.4 | 57.2 | 47.2 | 0 | 88.8 | 1543.3 |
| play 20 s | 222.1 | 105.5 | 66.6 | 49.9 | 196.0 | 1434.8 |
| after 20 zaps | 211.6 | 133.9 | 71.6 | 6.0 | 224.2 | 1404.5 |
| stop, 10 s | 204.6 | 134.1 | 70.5 | 0 | 173.4 | 1468.0 |
| **after trim 1** | **155.8** | **85.3** | 70.5 | 0 | 124.5 | **1516.1** |
| play 2, 10 s | 247.8 | 125.0 | 72.9 | 49.9 | — | 1418.5 |
| stop 2, 10 s | 197.1 | 125.3 | 71.8 | 0 | 164.6 | 1478.4 |
| **after trim 2** | **158.2** | **86.3** | 71.8 | 0 | 125.7 | **1517.8** |

- **After the first stop:** VmRSS −48.8 MiB (204.6→155.8), RssAnon −48.8 MiB (134.1→85.3), MemAvailable +48.1 MiB (1468.0→1516.1); trim log freed=1.
- **After the second stop:** VmRSS −38.9 MiB, RssAnon −38.9 MiB (125.3→86.3), MemAvailable +39.4 MiB; trim log freed=1.
- **Stability:** post-trim stopped RssAnon **85.3 → 86.3 MiB** (+1.0) across the two cycles, versus untrimmed baseline **133.9 → 147.7 MiB** (+13.8) and r2 **130.3 → 144.9** (+14.6). The residual above fresh idle is ~28–29 MiB anon (85.3/86.3 vs 57.2) — trim returns the heap, not every retained decoder/allocator structure; the rest is stable, not growing.
- **Repeated:** 0 frame drops, 25 fps, 20/20 zaps, stop-to-list 50 ms; trim was requested at 10 s after stop (not on the UI path). No Lua errors, crashes or non-zero exits; routine SDL/hook log noise was unchanged.
- **Not a peak reduction:** play2 after trim used 247.8 VmRSS / 125.0 anon (vs baseline play2 222–230 / 144–147); next play re-allocates. Trim only affects the idle/stopped state. Do not market it as "less memory while watching".

**trim_ipc — corroboration (hardware, first play 720p30, 0 zaps, then play2):** stop 151.5 VmRSS/91.4 Anon → trim1 **127.6/67.5** (−23.9); stop2 177.2/110.2 → trim2 **138.1/71.1** (−39.1); same direction, smaller first cycle because less had been allocated. The values are 720p, so compare within-run deltas only.

**trim_hw — INVALID, excluded:** the first attempt bound F10 in the helper but the key never reached it (trim log only "helper loaded"; no F10 lines; trim1/trim2 values unchanged). Its zap loop stopped at **1/20** because zap2→CCTV-4 stalled upstream (no file-loaded/playback-restart for 15 s; transient CDN), so it is not a usable baseline either. The re-run with IPC trigger (trim_full) is the valid result. This is a good example of verifying the trigger and the mechanism, not just the intended code path.

**Why this is safe / what to guard:** glibc 2.36 on the device; LuaJIT FFI is already used in both stock and bundled mpv. malloc_trim(0) walks arenas and returns free pages; it is meant for exactly this (a long-lived process that has freed a lot). It does not free live decoder/GPU/file pages. It takes allocator locks and can pause briefly; call it **once, about 1 s after returning to the list**, never per key/zap and never while playing/connecting. Guard with pcall and a timer condition so a quick next play cancels the trim (see §6.1). On a libc without malloc_trim, log/unavailable and continue.

### 5.6 What was not run

- No 2-hour soak with trim, no 7 × 12 s induced outages, no thermal/battery measurement, no long-duration post-trim stability test (only two cycles).
- No trim via the real finish_stop timer/UI path; the device run used a separate helper + IPC at 10 s after stop, so stop latency with the timer, immediate replay during the 1 s window, listen-only/sleep, radio audio-only, and terminal fail-list are **not yet measured on device** (design requirements in §6.1).
- sw_threads2, hw_extra0, --hwdec-threads=2, MALLOC_TRIM_THRESHOLD_, MALLOC_MMAP_THRESHOLD_, same-binary SW, heavier 1080p50/4K software decode, and cache on a stream that actually fills 32 MiB were not tested.
- Only two baseline runs; other configs single runs. Single 1080p stream family (upstream sometimes served 720p; noted).
- ES was stopped; real use has ES active (MemAvailable ~1.30 GB) and the app's own 12/20/60 s buffer/setting timers; these tests did not exercise those.

**Against the old report's device test plan:** step 1 (baseline, 20 zaps, stop) — done, twice; step 2 (same streams HW vs SW) — done, shipped binaries (confound noted), new result reverses the expected direction; step 3 (trim) — done as a sandbox helper triggered by IPC (not yet the real timer/UI; no 2 h), strong positive; step 4 (cache + threads) — cache no gain, software thread cap positive; no outage test; step 5 (2 h soak + re-run) — still outstanding before any change ships.

---

## 6. What I recommend

### 6.1 First and probably only change: guarded malloc_trim(0) after playback

**Expected on-device effect:** stopped/list state RssAnon −24 to −49 MiB depending on how much was played (primary 48.8 then 38.9 after 20 zaps); VmRSS similar; MemAvailable +39–48 MiB; stopped level stable across cycles. Playback peak unchanged; idle unchanged. No user-visible change, no setting.

**Design (for a later change; not applied here):**

- Add a small helper (module or util) that lazily does require("ffi"), pcall(ffi.cdef, "int malloc_trim(size_t pad);"), and calls ffi.C.malloc_trim(0) inside pcall; returns ok/freed; log once per call (e.g. "heap trim ok freed=1") or only failure; if FFI/malloc_trim missing, no-op. **Do not add top-level locals to tv.lua** (2,400-line cap / 200-local headroom); prefer a tiny module or a Util function.
- Call it from **finish_stop()** (tv.lua ~1116–1155, after render(); auto_check_on_list() so the list is already on screen and stop latency is not affected), and from the terminal **fail_list()** path (which does not go through finish_stop). Do **not** call from stop_playback/play_line/handle_stream_failure — those are used for zap, failover, and quick channel changes and would trim at the wrong time.
- Schedule with mp.add_timeout(1.0, ...); inside the callback verify not state.playing and not state.connecting and not state.stopping; if a new playback has started, skip. A quick A after B (before 1 s) thus simply skips trim; the next stop schedules again. No timer handles to leak if callback is one-shot. A trim is harmless if the screen is dark after a sleep-timer stop or during listen-only playback; it does not touch the backlight, wake the screen, or change vid.
- Keep an escape hatch (e.g. env TERN_MEM_TRIM=0) for field diagnosis and rollback; default on only after validation. Do not add a user setting.
- Tests to add: helper called after finish_stop with fake timers and FFI; not called while playing/connecting or when replay occurs before 1 s; called on terminal fail_list; missing FFI/missing symbol is a no-op; no trim during zap/failover; ordinary stop-to-list benchmark unchanged; no new Lua errors. A harness test can stub the FFI module and timers.
- **Acceptance on device before release:** ≥20 MiB median stopped RssAnon reduction (one cycle ~49 MiB expected) and ≥20 MiB MemAvailable; stopped level after cycle 2 within +5 MiB of cycle 1; 3 play/stop cycles; immediate replay within 1 s (no trim during play); stop→list latency not worse than baseline 50–80 ms; listen-only, sleep timer, radio (audio, vid=no), terminal failure, and five-theme smoke; then the 2 h 10 min soak with 7 × 12 s WAN blackholes repeating the same PID / 7-of-7 recovery and bounded RssAnon/MemAvailable. Use **RssAnon and MemAvailable** for pass/fail, not VmRSS (trim_full play2 VmRSS 247.8 was higher than baseline 222–230 while RssAnon was lower, 125 vs 144–147, and MemAvailable higher, 1418.5 vs 1394.0–1399.3). If median saving <10 MiB on this stream, drop the change.
- **Do not** call malloc_trim while playing, before decoder release, or from failover; do not combine with collectgarbage or allocator env tuning in the first version; measure them separately.

### 6.2 Optional, software path only: --vd-lavc-threads=3

If the product cares about lean/stock or users who turn hardware decode off, add --vd-lavc-threads=3 **only to the USE_HW=0/stock branch** (or pass it only when hwdec is not requested). Device evidence: −19–21 MiB RssAnon, 0 drops and 25 fps on a 1080p25 H.264 stream, similar CPU. It has **no effect** with the current hardware path (hwdec=1), where --hwdec-threads (default 4; untested 2) would be the separate knob. Do not set a software thread cap globally before testing a heavier software-decode channel (1080p50/60, high-bitrate) and confirming 0 sustained dropped frames; if drops appear, revert to auto. This is not part of the first recommendation.

### 6.3 Reject / do not spend time on

- **Cache/time caps (16 MiB + --cache-secs=30 or lower) for memory:** measured no gain on the live 1080p stream; risk to 41–47 s buffers and 7 × 12 s outages. Revisit only with a stream that fills the 32 MiB cache; then start at 45–60 s and require the outage soak.
- **Disabling hardware decode:** worse anon memory after warm-up and ~2× CPU; hardware is the capability.
- **--hwdec-extra-frames / vd-queue-*:** extra-frames likely inert on this RKMPP patch; vd-queue is off by default and enabling a queue with 512 MiB default cap can increase memory/latency. --hwdec-threads=2 is a cheap untested candidate; do not assume a win.
- **Lua tables / fonts / Lua GC / retro FFI:** savings ≤ a few MiB; fonts file-backed; retro buffers 4.5 MiB and tied to the DOS wipe feature; not worth complexity/risk.
- **MALLOC_ARENA_MAX:** previous x86 test no gain/worse; arena count is not the retained-memory mechanism here. MALLOC_TRIM_THRESHOLD_/MALLOC_MMAP_THRESHOLD_ remain untested zero-code candidates; try one at a time if the FFI trim is undesirable.
- **Restarting mpv, removing --force-window=immediate, changing vo, cache-on-disk, lowering bitrate/resolution:** these trade away the app's fast-return architecture, instant UI window, quality, or storage; rejected for memory.

### 6.4 Next experiments, in order

1. **Trim as production code in a sandbox copy** (same helper, but scheduled from finish_stop and fail_list with the 1 s guard): measure 3 play/stop cycles, immediate replay inside the window, stop→list latency, listen-only/sleep/radio, terminal failure; then the 2 h 10 min soak with 7 × 12 s WAN blackholes. This is the gate before shipping trim.
2. **Same-binary hardware vs software** with the bundled mpv 0.42 (--hwdec=no) to remove the stock-0.34 confound; record drops/fps/CPU.
3. **--hwdec-threads=2 (and 1) on the bundled 0.42 hardware path**, checking threads, drops, fps and RssAnon; this is the most plausible remaining hardware-side knob.
4. **MALLOC_TRIM_THRESHOLD_ / MALLOC_MMAP_THRESHOLD_** one at a time via the launcher environment vs trim; if one matches trim's stopped-memory result with similar CPU, prefer the zero-code route.
5. **Cache only if a stream actually fills 32 MiB** (measure cache bytes, not only duration): start at 45–60 s and 16 MiB, then rerun 7 × 12 s outages; do not step to 30 s without it.
6. **Long-run trim:** after the 2 h soak compare stopped RssAnon/MemAvailable and check for errors; then run 20-zap, radio/FLAC/Opus/HLS, five-theme, sleep/listen-only and update smokes.

### 6.5 What would change my mind

| If this were true… | Then… |
|---|---|
| A stream fills the 32 MiB cache (cache bytes near cap), and 16 MiB/45–60 s passes 7 × 12 s outages with 0 drops | Re-test cache caps; could save up to ~16 MiB of anon in that case. |
| A same-binary 0.42 software run uses less anon than hardware | Re-check the hardware recommendation; current evidence (different binaries, shipped paths) says hardware is better. |
| --hwdec-threads=2 (or 1) cuts hardware RssAnon ≥10 MiB with 0 drops and full fps | Add as a hardware-path candidate. |
| A 2 h soak with trim shows post-trim creep, errors, or outage failures | Do not ship trim; or restrict to terminal fails/list only. |
| MALLOC_TRIM_THRESHOLD_/MALLOC_MMAP_THRESHOLD_ gives the same stopped-memory reduction without FFI | Prefer the zero-code env approach (still A/B on device). |
| Heavier software decode drops frames with threads=3 | Keep auto threads; drop 6.2. |

---

## 7. Practical implementation sketch (not applied)

~~~lua
-- (sketch only; put in a small module or Util helper; do not add tv.lua top-level locals)
local ffi_ok, ffi = pcall(require, "ffi")
local trim_ready = false
if ffi_ok then
  pcall(ffi.cdef, "int malloc_trim(size_t pad);")
  trim_ready = (ffi.C and ffi.C.malloc_trim ~= nil) -- symbol may be absent on non-glibc
end
local function trim_heap()
  if not trim_ready then return false, "unavailable" end
  local ok, freed = pcall(function() return ffi.C.malloc_trim(0) end)
  if ok then log("heap trim ok freed=" .. tostring(freed)) else log("heap trim unavailable") end
  return ok, freed
end
-- in finish_stop(), after render(); auto_check_on_list():
-- (fail_list() terminal path gets the same guarded timer)
mp.add_timeout(1.0, function()
  if state.playing or state.connecting or state.stopping then return end
  trim_heap()
end)
~~~

Notes: only one timer per stop; the callback checks live state rather than trying to cancel a pending timer; no UI/render call; no change to stop_playback/play_line; do not call during failover. An optional env kill switch can bypass scheduling. The exact module/hook names are for the implementation pass, not fixed here.

---

## 8. Limits of this study

- Single-run variants except baseline (×2); one 1080p stream family; upstream sometimes served 720p (trim_ipc, one trim_full zap) or changed cache duration (15.7–27.4 s). Absolute MB values vary with bitrate/resolution; within-run deltas (trim) are the reliable part.
- Sandbox copy of app/b 26.12.20 with its own HOME; ES stopped; IPC instrumentation in all runs; no long soak, thermal, energy or real-user session.
- Trim was triggered manually via a helper's IPC script-message after the stop sample; the production timer/hook path, UI timing, listen-only/sleep/radio/fail-list were not device-tested.
- Hardware vs software used the shipped pair of paths but **different binaries/versions** (bundled mpv 0.42 vs stock mpv 0.34); it is not a pure codec comparison.
- Pss/DMA accounting on RK is odd (Pss can exceed VmRSS); Pss is not used for verdicts. RssAnon and MemAvailable are the primary signals; VmRSS is reported for comparability.
- Battery/power: no measurements. Memory reductions are not evidence of battery savings; display/decoder dominate.
- This report did not change any application/test/build code. The only new files are this report and its measurement CSVs; the live device state was restored (see below).

---

## 9. Capability guardrails and acceptance (condensed)

Any future memory change must keep:

- **Hardware decode** (rkmpp-copy) on full builds / when enabled: 1080p25 H.264/AAC stays 25 fps, 0 sustained frame drops, no fallback to stock, audio fine, no decoder/mpv errors. Hardware off/lean path still works.
- **Outage resilience:** the 2 h soak's **7 × 12 s WAN blackholes** → 7/7 EOF recover/reconnect on the same line, 0 failovers/stops/restarts, same PID. Any cache change must re-run this (at least 3 × 12 s in a first pass).
- **20-zap endurance:** 20/20 successful zaps, 0 drops after startup, no new errors.
- **Codecs/radio:** radio acceptance corpus 23 entries/9 groups (MP3, AAC-LC, AAC+/HE-AAC, Vorbis, Opus mono/stereo, Ogg-FLAC/native FLAC, HLS AAC-LC/HE-AAC, M3U/PLS), radio vid=no, TV video vid=auto.
- **Latency:** cold start ~274 ms, return-to-list ~225 ms external / 50 ms after-zap internal, zap ~1.27–1.29 s to file-loaded (historical reference); a trim timer must not worsen return or delay a quick replay.
- **Listen-only/sleep:** backlight off/wake, sleep timer/warning/extension, no stray timers/wakeups; **five themes** boot/list/play; **updates/rollback/state** unchanged (Task-142 update PASS; 775 tests, 26 skipped on Windows, four shell tests on Linux CI).
- **2 h soak gate:** same PID, no mpv exit/Lua error/restart cap, 7/7 recovery, bounded RssAnon/MemAvailable/SwapFree, record RssAnon/Pss footnote/MemAvailable (not VmRSS alone).

Proposed thresholds for trim (relative to matched device baseline): stopped RssAnon −≥20 MiB and MemAvailable +≥20 MiB; stopped after cycle 2 ≤ cycle 1 +5 MiB; playing RssAnon not above baseline (ignore VmRSS/Pss for HW); no stop latency regression; 3 cycles; immediate replay in the 1 s window; no new errors; 2 h soak pass. If <10 MiB saved, drop it. For software threads=3: −≥10 MiB RssAnon, 0 sustained drops on a heavier 1080p SW stream, CPU/temperature not worse; otherwise keep auto.

---

## 10. Evidence files

- [data/summary-table.csv](data/summary-table.csv) — selected rows for the valid configurations (MiB, 1 decimal; 41 clean rows: baseline r1/r2, tuned, SW default/threads3, trim_full, trim_ipc). The invalid trim_hw run is excluded here; its CSV remains in data/runs/ and all-rows.csv is flagged in the notes.
- [data/all-rows.csv](data/all-rows.csv) — every sampled stage of every run.
- [data/runs/](data/runs/) — per-run CSV files: baseline_hw_r1, baseline_hw_r2, tuned_sec, sw_default, sw_threads3, trim_ipc, trim_full, trim_hw.
- **26.12.20b validation (Task-156, PASS with limits):** [device-validation-26.12.20b.md](device-validation-26.12.20b.md) — real update, P0 in-app trim timer, P1 SW thread cap, smoke, 2h10 soak/7×12 s; committed copies [data/device-validation-26.12.20b/](data/device-validation-26.12.20b/): `summary-phaseA.csv`, `soak-rows.csv`, `soak-outages.csv`, `soak-stopped.csv`, `soak-meta.json`, `09-cleanup.txt`. Full local/git-ignored report: `verification/memory-efficiency-26.12.20b-20261220/report.md`.
- Local (gitignored) evidence: verification/memory-efficiency-20261220/ — per-run logs, meta JSON (IPC/drops/cache), mpv-options-survey.txt, progress.log, device report, trim-lua.log, cleanup transcript.
- Companion: [MEMORY-USAGE.md](../MEMORY-USAGE.md); [reports index](../README.md); [performance comparison](../../docs/performance-comparison.md); [VERSIONING.md](../VERSIONING.md) (folder convention).

**Device state after the study:** sandbox and test playlist removed; ES restarted; actual state restored (sha256sum -c OK): settings hash 00ef232a…ebd5, goodlines 7b768e16…, favorites e3b0c442…, recents 3660f2f6…, resume f5e8ba6f…; dos386, volume 70, play_info=on, hwdec=1, source guovin_full, watch 2026-12-20 28 s + history 3590. app/a uiux36, app/b 26.12.20; rollback kept at /storage/roms/.tern-uiux-test/pre-memory-rollback/; no running Tern/mpv processes at finish.

---

## 11. One-paragraph answer for the maintainer

The only memory change I would make now is a guarded **malloc_trim(0) about one second after returning to the list** (and after a terminal playback failure): on the real NGP45HT it returned **49 MiB of RssAnon after a 20-zap 1080p session and 39 MiB after the next stop**, raised **MemAvailable by 39–48 MiB**, and kept the stopped anon level flat (~86 MiB) where the baseline crept from ~134 to ~148 MiB. It cannot reduce playing peak and does not restore fresh idle (~57 MiB anon); those residuals are mpv decoder/GPU/allocator structures, not Lua. Everything else I tested was either no gain (cache 16 MiB + 30 s), harmful to capability (disabling hardware decode), or only a software-path option (--vd-lavc-threads=3: −19–21 MiB, 0 drops on one 1080p25 stream, zero effect with hwdec=1). With ~1.4–1.55 GiB MemAvailable and bounded 2 h soaks, this is quiet session hygiene, not a memory-pressure fix — so ship trim only after the §6.1 acceptance (especially a 2 h soak + quick replay/sleep/radio checks), and leave the cache and hardware path alone.
