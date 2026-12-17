# Tern TV — hardware-decode Gate 0 report (initial audit + GitHub follow-up, 2026-12-17)

**FINAL RESULT: Gate 0 PASSED — H.264 720p/1080p userspace MPP decode is proven and the GitHub Actions aarch64 build path works. Gate 1 is unblocked.** No code, binary, setting or release was changed by Gate 0.

The first audit (sections 1–6) found the kernel VPU but no userspace MPP library/test and no build environment, so it was marked NOT PASSED. The GitHub Actions follow-up (section 7) closed both gaps: the artifact built on `ubuntu-22.04` with aarch64 cross GCC 11.4, and on the NGP45HT `mpi_dec_test` decoded 30-frame smoke samples plus full 125-frame 720p and 1080p streams with exit 0, `test success`, and no new rkvdec errors.

## 1. Target OS / ABI

- Board: NGP45HT, RK3562-class aarch64, 4 CPU cores (Cortex-A53), 2,011,932 kB RAM, CPU0 at 2016 MHz.
- OS: EmuELEC 4.7-Nexus_devel_20261110102437.
- Kernel: `Linux 6.1.118-ga35c85b26db9-dirty #1 SMP aarch64`, built 2026-11-10 with `aarch64-libreelec-linux-gnu-gcc-11.3.0`.
- glibc: 2.36. FFmpeg 4.4.1-Kodi (GCC 11.3.0) and mpv 0.34.0 were built against this ABI.
- Any custom player/libs must target aarch64 + glibc 2.36; never install into system paths (keep private under Tern).

## 2. MPP / VPU kernel side — present (initial userspace gap closed in section 7)

- `/proc/devices`: `240 mpp_service`; `/dev/mpp_service` is char 240,0, mode 0600 root:root. It **opens successfully** (`O_RDWR|O_NONBLOCK` from Python).
- `/dev/rga` (10,123) and `/sys/class/misc/rga` exist; `/sys/module/video_rkvpss` exists; `librga.so` is present (unversioned symlink, 233,920 B).
- Device node: `/devices/platform/ff340100.rkvdec`; driver `mpp_rkvdec2` is bound (`/sys/bus/platform/drivers/mpp_rkvdec2/ff340100.rkvdec`); DT compatible `rockchip,rkv-decoder-rk3562 rockchip,rkv-decoder-v2`, status `okay`.
- dmesg: `mpp_service mpp-srv: probe success`; `mpp_rkvdec2 ... probing finish`. **Warnings at probe:** `failed on clk_get clk_core`, `failed on clk_get clk_cabac`, `shared_niu_a/h/video_core/video_cabac is not found`, `No ... reset resource define`, `could not find property rcb-iova`. These may be normal for this vendor rkvdec2 driver, but they mean actual decode must be proven before relying on it.
- **No `/dev/video*` and no `/dev/media*`**; the only kernel VPU interface found is `/dev/mpp_service`.
- **No `librockchip_mpp` library anywhere** (`/usr`, `/emuelec`, `/lib`, `/usr/local`, Tern folder), **no MPP headers**, no `mpi_dec_test`/`mpi_enc_test` tool. `/usr/bin/ffmpeg` has no rkmpp decoder; it only exposes generic `v4l2m2m` wrappers, and there is no V4L2 device.
- Stock mpv 0.34.0 build (from its own config line): `--enable-libmpv-shared --enable-sdl2 --enable-sdl2-gamepad --disable-pulse --enable-egl --disable-libbluray --disable-drm --disable-gl`. `--hwdec=help` only lists generic v4l2m2m/drm variants (no `rkmpp`); `--gpu-context=help` lists only `auto`.
- A 1080p `--hwdec=auto-safe` stock mpv run still reported `hwdec-current=no` throughout (software); log: `verification/gate0_autohw.log`, stats: `verification/gate0_autohw_stats.txt`.

## 3. Display / DRM side — KMS planes exist, stock player cannot use GL/DRM contexts

- DRM nodes: `/dev/dri/card0` + `renderD128` (display), `/dev/dri/card1` + `renderD129` (NPU). `card0` connector DSI-1 is 1024x768@60.
- `modetest -M rockchip -p` lists 4 planes (57, 80, 96, 112); formats include XR24/AR24/…, **NV12, NV21, NV16, NV61, NV24, NV42, NV15, NV20, NV30, YVYU, YUYV, UYVY**.
- Libraries present: `libdrm.so.2.123.0`, `libgbm`, `libEGL`, `libGLESv2`, Mali EGL/GLES (`/usr/lib/libmali`), `librga.so`.
- But stock mpv was built `--disable-drm --disable-gl` and has no usable GPU context (`--gpu-context=help` → only auto). A custom mpv with DRM/GL(ES)+rkmpp would be needed; that path is unbuilt and untested.

## 4. Software baseline (stock mpv, software decode)

Measured with direct stock mpv using Tern's SDL flags (`--vo=sdl --hwdec=no`), a small 1 s Lua probe, no Tern UI timer. CPU from `/proc/<pid>/stat` (`utime+stime` ticks / CLK_TCK) over a 12 s window after ~2 s warmup. Single stream per resolution, short sample (not a thermal stress test).

| Case | Stream | Codec / res / fps | mpv CPU (one core) | system all-CPU busy | fps / drops | video bitrate | SoC temp before→after |
|---|---|---|---:|---:|---|---|---|
| 720p | cctv5p (`38.75.136.137…dsdqbv…`) | H.264 1280×720 25 fps | **68.3% (0.68 core)** | 19.6% | 25.0 / 0 | 2.98 Mbps | 54.8→54.2 °C |
| 1080p | CCTV-14 HD (`74.91.26.218:82/live/cctv14hd.m3u8`) | H.264 1920×1080 25 fps | **120.2% (1.20 core)** | 34.0% | 25.0 / 0 | 3.10–3.49 Mbps | 59.6→59.1 °C |

- CPU0 stayed at 2016 MHz in both runs; `drop-frame-count`, decoder drops and vo drops all 0; `avsync` ~0.
- 1080p uses ~1.2 of 4 cores in stock software decode; no drops in this sample, so software decode remains usable. Temperature did not rise in the 12 s samples.
- Raw stats/logs: `verification/gate0_720p_stats.txt`, `gate0_1080p_stats.txt`, `gate0_720p_mpv.log`, `gate0_1080p_mpv.log`.

### Codec mix sample

Sampled 5 evenly spaced streams from each standard EXTINF playlist (9 files; `yuechan_hunan.m3u` has TXT content and yielded no EXTINF entries). 45 URLs probed with `ffprobe` (8 s timeout): 20 succeeded, 25 failed/timed out. **All 20 successful streams were H.264**; resolutions: 1280×720 ×8, 1920×1080 ×7, 1274×670 ×2, 854×480 ×1, 640×360 ×2. No HEVC appeared in the successful sample. M3U metadata has no codec field, so this is a sample, not a full census; HEVC share remains unmeasured.

Raw sample rows: `verification/gate0_codec_mix.txt`. Sample script: `work/tv_migration/bench/gate0_codec_mix.py`.

## 5. Build-environment feasibility — not available today

- Device: no `gcc`/`cc`/`make`/`cmake`/`meson`/`ninja`/`pkg-config`, no MPP/DRM headers.
- Windows host: AMD64; Python 3.12 and Git only; no gcc/clang/make/cmake, no zig. `wsl --status` → access denied from this session. Docker CLI 29.4 is installed but `com.docker.service` is **Stopped** and the Linux-engine pipe is absent → no daemon, no images.
- The FFmpeg config embeds the original EmuELEC build tree `/disk_new1/lxj/emuelec/.../build.EmuELEC-RK3562.aarch64-4/toolchain/...`; that is not present here.
- **Initial** build verdict: a build path is plausible in principle (aarch64 glibc 2.36 cross toolchain + MPP source + ffmpeg-rockchip), but no verified toolchain/sysroot or container was available at that point. This gap was closed by the GitHub Actions follow-up in section 7.

## 6. Initial Gate 0 decision (superseded by section 7)

**Initial audit (before the follow-up):** MPP was not yet demonstrated usable from userspace (no `librockchip_mpp`, no smoke test) and no verified build environment existed. Per plan, that state was recorded as NOT PASSED and the work stopped there. The follow-up below then satisfied both conditions; see section 7 for the final PASS and next step.

If the track is ever resumed, the smallest follow-up is:
1. Provision a Linux aarch64 cross-build environment matching glibc 2.36 (Docker or WSL must first be enabled, or use another Linux host).
2. Build `librockchip_mpp` from Rockchip MPP source (headers included) and run a minimal H.264 720p/1080p decoder smoke test against `/dev/mpp_service`. Check the dmesg warnings above do not block output/frames.
3. Only if that succeeds, proceed to Gate 1 (`ffmpeg-rockchip` + pinned mpv, DRM/GL/Lua/libass, private bundle) and Gate 2 copy-back proof.

The stock software baseline remains the fallback (0 drops, 0.68/1.20 core at 720p/1080p).

## 7. Gate 0 follow-up — PASS (2026-12-17)

The user ran the prepared GitHub Actions workflow (private repo; `ubuntu-22.04`, cross GCC 11.4.0, CMake 3.31.6). Pinned Rockchip MPP commit `9b56348cc61393c84662e6d6dd78feae67773a36`; tarball SHA-256 verified. Artifact `gate0-mpp-smoke.zip` → `gate0-mpp-smoke.tar.gz` (8,936,239 B) sha256 `d74d78a18988656b3e84010b0d9700ac408d6d1a206b5fe068c3919da74dfcd5`.

On the NGP45HT (root SSH, ES left running): all 9 bundled SHA256 entries verified; `ldd /tmp/gate0-mpp-smoke/bin/mpi_dec_test` resolved `librockchip_mpp.so.1` from the bundle plus system libc/libm/ld only; `mpp_info_test` rc=0. `mpi_dec_test -t 7 -i <sample> -n 30` results:

| Sample | Resolution | Frames | Time | fps | max memory | Result |
|---|---|---:|---:|---:|---:|---|
| H.264 High, 25 fps, 5 s | 1280×720 | 30 | 113 ms | 264.68 | 12.30 MB | rc=0, `test success`; info-change buffer 1280×720, stride 1280×720 |
| H.264 High, 25 fps, 5 s | 1920×1080 | 30 | 271 ms | 110.48 | 27.89 MB | rc=0, `test success`; info-change buffer 1920×1080, stride 1920×1088 |

Extra full-sample decode (`-n 0`, same samples): 720p **125 frames**, 434 ms, 287.60 fps, max memory 12.30 MB, rc=0 `test success`; 1080p **125 frames**, 1010 ms, 123.66 fps, max 27.89 MB, rc=0 `test success`. No new `mpp`/`rkvdec` messages appeared after the run; only the original boot-time probe warnings remain. dmesg did not show a new error during decoding.

**Gate 0 exit criteria now satisfied:** (a) userspace MPP decode runs (30-frame smoke + full 125-frame 720p/1080p H.264); (b) the reproducible GitHub Actions aarch64 build path produced binaries that run against target glibc 2.36. **Next: Gate 1** — build `ffmpeg-rockchip` + a pinned mpv (DRM/GLES/Lua/libass, private bundle), still without touching system paths. This run does not prove HEVC, live HLS, audio, DRM/GLES import or Gate 2 playback; those are Gate 1/2 work.

Evidence: `verification/gate0_mpp_smoke_run.txt`, `verification/gate0_mpp_smoke_results/` (`smoke.txt`, `720p.log`, `1080p.log`, `720p_full.log`, `1080p_full.log`, `mpp_info.log`, `ldd.log`, `BUILD_INFO.txt`), `verification/gate0_mpp_smoke.tar.gz.sha256`. Workflow/setup: `tern-tv/github-build/README.md`.

## Artifacts (initial audit)

- `tern-tv/verification/gate0_720p_stats.txt`, `gate0_1080p_stats.txt`, `gate0_720p_mpv.log`, `gate0_1080p_mpv.log`
- `tern-tv/verification/gate0_codec_mix.txt`, `gate0_autohw.log`, `gate0_autohw_stats.txt`
- Follow-up: `tern-tv/verification/gate0_mpp_smoke_run.txt`, `tern-tv/verification/gate0_mpp_smoke_results/`, `tern-tv/verification/gate0_mpp_smoke.tar.gz.sha256`, `tern-tv/github-build/`
- Probe scripts: `work/tv_migration/bench/gate0_baseline.py`, `gate0_mpv_probe.lua`, `gate0_baseline.sh`, `gate0_codec_mix.py`, `gate0_autohw.sh`
- No app/release files changed; user state preserved (ES active; no app processes after audit).
