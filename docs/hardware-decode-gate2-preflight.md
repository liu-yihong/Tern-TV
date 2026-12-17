# Tern TV — pre-Gate-3 preflight results (2026-12-17)

**Verdict: functionally passed; Gate 3 may start, but hardware decode should remain optional/default-off until integrated-UI thermal and audio checks pass. The preflight found one caution: at 1080p copy-back the SoC plateau is ~73.8 °C, peak 74.61 °C, 0.39 °C below the 75 °C first passive thermal trip point. No throttling was observed over 5 min (CPU 2016 MHz throughout).**

## Matched same-VO control (follow-up, 2026-12-17) — corrects the raw A/B interpretation

The first 300s baseline used stock mpv 0.34 with `--vo=sdl`, while the rkmpp run used private mpv 0.42 with `--vo=gpu --gpu-context=drm`. That changed both decoder and renderer. A counterbalanced control with **the same private mpv and same GPU VO** was therefore run after cooling to ≤56 °C: order `sw, hw, hw, sw`, 180 s each, AC connected (logged ac=1, battery Full 100%, current 6–7 mA all four runs):

| Run | hwdec | CPU avg / last60 | temp range / last60 mean | peak |
|---|---|---:|---|---:|
| 01_sw | no | 140.2% / 138.9% | 67.94→79.82 °C / 78.67 °C | 79.82 °C |
| 02_hw | rkmpp-copy | 40.4% / 40.1% | 62.94→72.94 °C / 71.85 °C | 72.94 °C |
| 03_hw | rkmpp-copy | 40.3% / 40.2% | 62.94→72.94 °C / 71.79 °C | 72.94 °C |
| 04_sw | no | 125.7% / 127.3% | 67.94→79.19 °C / 78.62 °C | 79.19 °C |

**Result: at the same VO, `rkmpp-copy` is ~6.8 °C cooler at plateau (71.8 vs 78.6 °C) and uses ~3× less CPU.** The CPU/thermal cost comes from the new mpv's GPU renderer path compared with stock mpv 0.34 SDL, not from hardware decoding. cpu0 scaling_cur_freq stayed 2016000 kHz in every sample; the software runs crossed the 75 °C passive trip point up to 79.82 °C, so passive cooling may have engaged (cooling-device states were not captured during the control). AC was online and charge current was 6–7 mA (battery full) in every run, so charging does not explain the difference. The unplugged control was not run because the cable was requested to stay connected.

**SDL VO update, same day:** the earlier `--vo=sdl` failure (with `[vo/sdl] SDL_CreateWindow failed`) came from the **bundled Ubuntu SDL2 2.0.20**. After hiding `gate1b-mpv/lib/libSDL2-2.0.so.0` so the loader uses the device system SDL 2.28.5, same private mpv + `--vo=sdl --hwdec=rkmpp-copy` works. Log: `SDL_CreateRenderer failed` → `Using opengles2` → `Using hardware decoding (rkmpp-copy)` → `VO: [sdl] 1920x1080 yuv420p` → `SDL 2.0 Renderer`. 180 s on a 1920×1080 25 fps guovin2 channel after cooling: fps 25, drops 0, CPU avg 40.7% one core, last-60s temp 58.13 °C (max 59.05 °C). This is much cooler than the GPU-VO path (~71.8 °C) and close to the stock baseline (~68.9 °C). Gate 3 should therefore first try private mpv with system SDL2 + `--vo=sdl --hwdec=rkmpp-copy`, not the GPU VO. Note cctv14hd currently reports 1280×720@30 (changed from 1920×1080@25 earlier), so the 1080p SDL result used the guovin2 chongqing URL. See `verification/gate2_preflight_sdl_summary.txt` and `gate2_privatesdl1080_systemSDL2_*`.

The control dmesg tail also ended with two `rk_vcodec: mpp_collect_msgs ... ret -22` / `mpp_dev_ioctl ... collect msgs failed -22` lines; they did not appear after the earlier 300 s soak or 20-zap test and likely come from SIGTERM/teardown — still worth checking during Gate 3. See `verification/gate2_preflight_control_soak/` and `gate2_preflight_control_summary.txt`.

**SDL version naming correction (2026-12-17):** the device library is **SDL 2.28.5**, not "SDL2 2.0.28". `strings /usr/lib/libSDL2-2.0.so.0.2800.5` reports `SDL-release-2.28.5-0-g15ead9a40`, and `/usr/lib/libSDL2-2.0.so.0` is a symlink to it. SDL renamed its releases after 2.0.22 (2.0.24 → 2.24.0, etc.), so 2.0.28 never existed. The soname remains `libSDL2-2.0.so.0` and the library suffix `.2800.5` corresponds to SDL 2.28.5. The bundled Ubuntu 22.04 SDL is 2.0.20. The working comparison is therefore 2.0.20 → 2.28.5. Also, modern SDL2 reports itself as SDL2 in library/package names while the release number is 2.28.5.

## 1) 300 s A/B thermal soak

Same live 1080p HLS (`cctv14hd`, 25 fps, H.264). After 300 s each, 5 s samples:

| Path | avg CPU (one core) | last-60s CPU | temp range | last-60s mean T | freq | RSS | FDs |
|---|---:|---:|---|---:|---|---|---|
| stock mpv 0.34 `--vo=sdl --hwdec=no` (baseline) | 124.99% | 120.68% | 64.61–71.07 °C | 68.93 °C | 2016000 kHz all | 122444→248640 KB | 32→33 |
| private 0.42 `--hwdec=rkmpp-copy --vo=gpu --gpu-context=drm` | 39.99% | 39.88% | 66.83–74.61 °C | 73.77 °C | 2016000 kHz all | 203832→325740 KB | 60→60 |

- Hardware path plateau ~4.8 °C hotter than baseline despite ~3.1× lower CPU. Peak 74.61 °C (max at t=171 s); **trip_point_0 = 75000 min, type passive**. trip_point_1 85 °C passive; trip_point_2 115 °C critical. Cooling devices (gpu/cpu0/dmc) cur_state stayed 0; dmesg had no thermal/MPP/throttle errors.
- RSS grew about equally in both paths (~126 MB baseline, ~122 MB hardware) over 5 min — consistent with shared HLS/demuxer cache behavior, not a hardware-path-specific leak; monitor in Gate 3. FDs stable.
- Evidence: `verification/gate2_preflight_soak_{baseline,hw}_series.txt` and `..._stats.txt`, `..._meta.txt`, `..._dmesg_tail.txt`.

## 2) Real `guovin2.m3u` channel survey

Current file: 1283 lines, **641 entries, 36 groups, 495 http + 146 https, no EXTVLCOPT/KODIPROP blocks**. Sampled 8 channels' first URL; 5 succeeded with rkmpp-copy, 3 first mirrors failed externally. Alternate mirrors for all 3 succeeded:

| Sample (first URL) | result |
|---|---|
| CCTV-1 (63.141.230.178 zbdq5) | OK 1280×720 30 fps rkmpp-copy |
| CCTV-1 (204.12.221.218 3m1080p path) | OK 1280×720 25 fps |
| CCTV-5 first URL | FAIL: HTTP redirect 204.12.224.154:88 connection refused |
| CCTV-13 (38.75.136.137 dsdqbv) | OK 1280×720 25 fps |
| 重庆卫视 (zbdq5 cqwshd) | OK 1920×1080 25 fps |
| 萧山生活 http | FAIL: 'mime type is not rfc8216 compliant', no data 20 s |
| 厦门卫视 (107.150.60.122) | OK 720×576 25 fps |
| CCTV-17 first https | FAIL: partial MP4, no data |

Alternate mirrors: CCTV-5 alt2/alt3 OK 1920×1080 25 fps; xiaoshan https OK 1280×720 25 fps; CCTV-17 alt2 OK 1920×1080 25, alt3 OK 1280×720 25. All usable samples H.264 and `hwdec-current=rkmpp-copy`. No non-H.264 codec appeared in the sampled guovin2 entries. Failures are upstream source mirror issues, not the decoder path.

## 3) 20-step zap endurance (100 s, 5 s per channel)

Playlist cycled CCTV-1 720p → 重庆卫视 1080p → CCTV-13 720p. All 20 logged states were `rkmpp-copy`; drops 0 after startup (one initial drop in second run's first snapshot), MPV_RC 0. RSS 148–219 MB startup then ≈193.7 MB flat for the last 50 s (198.2 MB at 100 s); FDs 36 during steady state, brief 61 during reload, no growth trend. dmesg no errors. Evidence `gate2_preflight_zapstress2_*`.

## 4) ALSA/audio

During `rkmpp-copy` 720p HLS + audio: `/proc/asound/card0/pcm0p/sub0/status` = state RUNNING; hw_params MMAP_INTERLEAVED S16_LE 2ch 48000; owner pid is mpv. `/etc/asound.conf` default is `softvol → dmix → hw:0,0` (rockchip-rk817); card1 (HDMI rk628) PCM was closed. mpv log: `AO: [alsa] 48000Hz stereo 2ch float`. This is the same default audio path for stock Tern. **Actual audibility still needs one human ear check** — impossible over SSH.

## 5) What remains optional

The narrow zero-copy experiment (forcing `dmabuf_interop->use_modifiers = false` in `video/out/hwdec/dmabuf_interop_gl.c` and rebuilding mpv) was not done yet: it needs another Gate 1b build cycle and is non-blocking. Existing state: direct `--hwdec=rkmpp` still fails EGL import `EGL_BAD_MATCH 12297`; the registered `drmprime_rkmpp-overlay` falls back to software.

## Gate 3 guidance

- Start the trial launcher with hardware decode **optional, default off**; keep stock mpv fallback.
- During the first integrated-UI smoke, log `soc-thermal` + `scaling_cur_freq` + trip points: if it approaches 75 °C, expect passive cooling (CPU/GPU/DMC) and possible frame loss.
- Re-run a longer integrated-UI soak (UI overlays add load) and one audible check before turning it on by default.
- Watch RSS on long HLS sessions; both new and stock mpv grew in this test (likely cache).

Evidence: `verification/gate2_preflight_summary.txt`, `gate2_preflight_*`. Artifact unchanged: `06c32c65f563caa71bf5d49169bdf2f644686b669e0568f81deae52cf009a0f2`.