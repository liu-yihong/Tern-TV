# Tern TV — Gate 1 (hardware decode player) — in progress

**Status (2026-12-17): Gate 0 PASSED; Gate 1a PASSED; Gate 1b mpv bundle PASSED.** Next: Gate 2 actual playback. ffmpeg-rockchip rkmpp decoded H.264 720p/1080p and HEVC 720p on the NGP45HT (full 125-frame samples, rc=0). No app/release changed.

> **2026-12-18 follow-up — Route A (uiux13):** the Gate 1b workflow now builds pinned LuaJIT v2.1 tip (`b82d612…` → `LuaJIT 2.1.1795877850`) from source instead of apt `libluajit-5.1-dev` (2.1.0-beta3), probes the runtime `jit.version` from the built mpv, and derives the new Gate 3a bundle in the same run. New artifacts replace the 2026-12-17 Gate 3a candidate; see [uiux13-luajit-rebuild.md](uiux13-luajit-rebuild.md).

## Gate 1a — prove ffmpeg-rockchip rkmpp on the device

Prepared in `tern-tv/github-build/` (same private GitHub repo):
- `.github/workflows/gate1-ffmpeg.yml` — native `ubuntu-22.04-arm` runner (2 vCPU private standard, glibc 2.35 → runs on device glibc 2.36).
- Builds `nyanmisaka/mpp` jellyfin-mpp `848b885f95587994a53216e435f650041a894e31` → `nyanmisaka/rk-mirrors` jellyfin-rga `1d330cc28551943bed3380261a5a9c6fbd58ff53` → `nyanmisaka/ffmpeg-rockchip` `9f4b3ed30399f2fb84579c4597482940638e0442` (RELEASE 9.1).
- Flags: `--enable-gpl --enable-version3 --enable-libdrm --enable-rkmpp --enable-rkrga --enable-openssl --enable-zlib --disable-autodetect --disable-ffplay`; private prefix `.build/gate1/prefix`.
- Makes 5s H264 High 720p/1080p + HEVC 720p samples; packages `gate1-ffmpeg-rockchip` artifact (ffmpeg, ffprobe, bundled libs, samples, smoke script), glibc symbols ≤2.36 guard.
- On-TV `run_ffmpeg_smoke.sh`: verifies SHA256SUMS and ldd, checks `h264_rkmpp`/`hevc_rkmpp` are listed, then runs explicit `-c:v h264_rkmpp` for both H264 samples and `-c:v hevc_rkmpp` for the HEVC sample with `-f null -`; requires rc0 and nonzero progress frames; prints `GATE1A_FFMPEG_RKMPP_PASS` or FAIL.
- Expected time ~5–15 min; workflow timeout 90 min. Details/commands: `tern-tv/github-build/README.md` § Gate 1a.

Validation before run: actionlint rc0; bash -n/sh -n pass (`verification/gate1a_workflow_validation.txt`).

## Gate 1a result — PASS (2026-12-17 02:08 CST)

Artifact `gate1-ffmpeg-rockchip.zip` → `gate1-ffmpeg-rockchip.tar.gz` sha256 `d23c7425076c3caf53425c9d26b6e25358591dc02d062566b555b448d621fbdd`; all bundled SHA256SUMS OK on TV; `ldd` resolves the bundled libs (`libavcodec.so.63`, `librockchip_mpp.so.1`, `librga.so.2`, etc.); old boot-time rkvdec warnings only, no new dmesg messages.

`ffmpeg -decoders` lists `h264_rkmpp`, `hevc_rkmpp` (plus 8 more rkmpp decoders). Explicit decoder runs:

| Sample | Stream mapping | Frames | rtime | utime+stime | maxrss | Result |
|---|---|---:|---:|---:|---:|---|
| H.264 1280×720 25 fps 5 s | h264 (h264_rkmpp) → wrapped_avframe | 125 | 0.494 s | 0.219+0.109 s | 34,832 KiB | rc=0; 10.1x |
| H.264 1920×1080 25 fps 5 s | h264 (h264_rkmpp) → wrapped_avframe | 125 | 1.116 s | 0.388+0.180 s | 58,388 KiB | rc=0; 4.48x |
| HEVC 1280×720 25 fps 5 s | hevc (hevc_rkmpp) → wrapped_avframe | 125 | 0.287 s | 0.222+0.083 s | 35,532 KiB | rc=0; 17.2x |

**`GATE1A_FFMPEG_RKMPP_PASS`, exit 0.** Logs show benign `null` muxer DTS warnings on the raw Annex-B samples (e.g. "non monotonically increasing dts to muxer …", no decoder errors, rc0, 125/125 progress frames). Toolchain: Ubuntu 22.04.5 arm64 runner, glibc 2.35, GCC 11.4.0, CMake 3.31.6, Meson 0.61.2, Ninja 1.13.2; pinned sources recorded in BUILD_INFO.txt.

Evidence: `verification/gate1a_ffmpeg_smoke_run.txt`, `verification/gate1a_ffmpeg_smoke_results/` (`smoke.txt`, per-sample logs/progress, decoders, ldd), `verification/gate1a_workflow_validation.txt`.

## Gate 1b — mpv rkmpp / DRM / GLES bundle (PASSED 2026-12-17)
- New workflow `.github/workflows/gate1b-mpv.yml` on `ubuntu-22.04-arm`; new scripts `gate1b_*`; device probe `run_mpv_probe.sh`.
- Builds libdrm 2.4.123 and libdisplay-info 0.1.1 from source (Jammy has no libdisplay-info-dev; its libdrm 2.4.113 is below mpv min 2.4.114) + Gate1a pinned MPP/RGA/ffmpeg-rockchip + libplacebo 7.387.0 (`275f7dea…`, OpenGL/EGL only, no Vulkan/SPIR-V compiler) + hbiyik/mpv `mpp` branch (`a803550b…`, mpv 0.42 + rkmpp) with LuaJIT, libass, SDL2-video, ALSA, DRM/EGL/GBM/GLES (egl-drm).
- Artifact `gate1b-mpv` includes mpv/ffmpeg/ffprobe bundled libs + samples. Device `run_mpv_probe.sh` checks SHA/ldd and that `--hwdec=help` lists rkmpp, `--gpu-context=help` lists drm, VO lists gpu/sdl, AO lists alsa → `GATE1B_MPV_PROBE_PASS`; no playback yet.
- Validation: actionlint rc0; bash -n/sh -n pass (`verification/gate1b_workflow_validation.txt`). Not run yet.
- Gate 2: first actual playback proof without changing the Lua UI; compare CPU/drops vs baseline; copy-back before zero-copy/overlay work.

## Gate 1b result — PASS (2026-12-17 08:38 CST)

Artifact `gate1b-mpv.zip` → `gate1b-mpv.tar.gz` 29,931,143 B sha256 `7dde259178f511e005600ad6100e2225af1d835fb7097588f19ad651cff1ef7e`. All bundled SHA256SUMS OK on device, `ldd` resolves all bundle libs, no missing libraries.

- `mpv --version`: **mpv v0.42.0-UNKNOWN**, libplacebo **v7.387.0**, FFmpeg **d9bc7bf**, libavcodec 63.24.100, libavfilter 12.8.100, libavformat 63.16.100, libavutil 61.19.100, libswresample 7.6.100, libswscale 10.5.100.
- `--hwdec=help` includes **rkmpp** and rkmpp-copy for h264_rkmpp/hevc_rkmpp (plus others); also auto variants.
- `--gpu-context=help`: **auto**, **drm (DRM/EGL)**. `--vo=help`: gpu-next, gpu, sdl, drm, null, image, tct, kitty, libmpv. `--ao=help`: alsa, sndio, null, pcm.
- Ends **`GATE1B_MPV_PROBE_PASS`**, exit 0. This is a build/feature probe only; no playback yet.

Copilot workflow fixes accepted after first Gate1b run errors (local scripts synced):
- `gate1b_build_libdrm.sh` runs before Gate1a creates `.build/gate1`; added `mkdir -p "$WORK"` to libdrm/libdisplayinfo/mpv scripts (initial failure: working directory absent).
- libdrm's `udev` is a **boolean** meson option; `-Dudev=disabled` was invalid → `-Dudev=false`.
- `LD_LIBRARY_PATH` export moved before `ninja`/`meson install` (robustness; workflow YAML unchanged).
- No behavior change to build pins or package format.

Evidence: `verification/gate1b_mpv_probe_run.txt`, `verification/gate1b_mpv_probe_results/` (`smoke.txt`, mpv_version/hwdec/gpucontext/vo/ao/ldd/BUILD_INFO). Artifact hash above; workflow validation note `verification/gate1b_workflow_validation.txt`.

**Next Gate 2:** actual playback on the TV with private mpv + `--hwdec=rkmpp`; try `vo=gpu` `gpu-context=drm` / SDL fallback; compare CPU, fps, drops and temperature against baseline. Still no app/release changes.

See `docs/hardware-decode-plan.md` and `docs/hardware-decode-gate0.md` for the gates and Gate 0 evidence.
