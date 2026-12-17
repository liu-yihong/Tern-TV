# Tern TV — Gate 2 (first actual playback) — PASSED (copy-back path)

**Status (2026-12-17): Gate 2 PASSED.** Private mpv with `--hwdec=rkmpp-copy` and `--vo=gpu --gpu-context=drm --gpu-api=opengl` decodes H.264 720p/1080p and HEVC in hardware on the TV, with 1 frame start drop at most, 25/24 fps only, ALSA audio, working pause/aspect/volume and playlist zap/failover. CPU roughly halves. Zero-copy (`--hwdec=rkmpp` direct via EGL dmabuf import) still fails and is deferred to Gate 3. No app/release changes.

## Build path and patches (final artifact)

- Artifact: `tern-tv/gate1b-mpv.zip` → `gate1b-mpv.tar.gz` sha256 `06c32c65f563caa71bf5d49169bdf2f644686b669e0568f81deae52cf009a0f2` (BUILD_INFO Thu Dec 17 16:08:38 UTC 2026).
- `scripts/gate1b_patch_rkmpp_hwconfig.sh`: remove `AV_CODEC_HW_CONFIG_METHOD_HW_FRAMES_CTX` from ffmpeg-rockchip rkmppdec.h (the 2026-10-25 refactor advertises HW_FRAMES_CTX with `hwaccel=NULL`; mpv's `avcodec_get_hw_frames_parameters()` → ENOENT → `ff_get_format failed: -1`).
- `scripts/gate1b_patch_mpv_rkmpp.sh`: (1) `hwcontext_fns_rkmpp.create_dev` now calls a new `rkmpp_create_standalone()` with `AV_HWDEVICE_TYPE_RKMPP` (was `drm_create_standalone`, DRM typed → copy-back device-type mismatch); (2) rename `ra_hwdec_drmprime_rkmpp_overlay` to `drmprime_rkmpp-overlay` and register it (was defined but not in `ra_hwdec_drivers[]`). Wired after mpv tar extraction in `gate1b_build_mpv.sh`.

Working command:
```sh
export LD_LIBRARY_PATH=/usr/lib/libmali:$B/lib
export FONTCONFIG_FILE=/storage/roms/ports/tern-tv/fonts.conf
$B/bin/mpv --no-config --idle=no --force-window=immediate --fs --vo=gpu --gpu-context=drm --gpu-api=opengl \
  --hwdec=rkmpp-copy --drm-device=/dev/dri/card0 --osc=no --osd-bar=no --input-terminal=no \
  --input-default-bindings=no --load-scripts=no --ytdl=no --volume=80 --script=probe.lua URL
```
mpv logs `Using hardware decoding (rkmpp-copy).` → `VO: [gpu] … nv12`; probe `hwdec-current=rkmpp-copy`.

## Gate 2 results

| Case | fps (valid samples) | drops | mpv CPU % of one core | baseline | SoC temp |
|---|---:|---:|---:|---:|---:|
| H.264 720p live HLS 1280×720@25 | 25 all 18 | 0 | **29.83%** | 68.31% (−56.3%) | 56.69→62.38°C |
| H.264 1080p live HLS 1920×1080@25 | 25 all 29 | 1 initial | **41.33%** | 120.18% (−65.6%) | 55.44→64.05°C |
| HEVC 1680×750@24 HLS (Unified Streaming lowest variant) | 24 all | 0 | **56.67%** | no baseline | 59.05→65.72°C |

- CPU from `/proc/<mpvpid>/stat` (utime+stime), 12 s window after 9 s playback (HEVC after 22 s due stream startup); cpu0 2016 MHz throughout; avsync ≈0; audio `AO: [alsa] 48000Hz stereo 2ch float` (AAC 44.1 kHz source).
- 1080p bitrate 3.0–3.5 Mbps. 720p vbr 2.24 Mbps. H.264 1080p had one initial frame drop, then stable for the rest of the 31 s sample; the post-zap 1080p run had 0 drops. 720p had 0 drops.
- **Thermal caution:** temperature rose 5.7–8.6°C in the 12 s windows (baseline was ~flat at 59–59.6°C during its window). No frequency drop was seen. Flag for Gate 3.
- Evidence: `verification/gate2_summary.txt`, `gate2_copy_hls_1080p_attempt3_cpu.txt` (CPU), `gate2_copy_hls_720p_attempt3_{stats,cpu}.txt`, `gate2_hevc_hls_attempt3b_*`, `gate2_controls_attempt3c_*`, `gate2_failover_attempt3_*`, `gate2_unsupported_attempt3_*`, screenshot `gate2_copy_hls_1080p_shot_attempt3.png`.

## Functional checklist

- **H.264 720p/1080p live HLS:** PASS; hardware decode, 25 fps, audio active.
- **HEVC 720p-class:** PASS via timestamped HEVC HLS 1680×750@24 (raw 5 s `.hevc` sample lacks timestamps; HLS is the clean timing test).
- **Unsupported codec:** FFV1 640×360 test fell back to software cleanly (hwdec-current `no`, 25 fps, GUI/OSD-free GPU VO), screenshot ok.
- **ALSA/audio:** `AO: [alsa]` 48 kHz stereo on both HLS streams, avsync ≈0.
- **Pause:** time 4.197689 stayed 4.197689 for 2.5 s; unpause resumed at 5.677689.
- **Aspect:** override 4:3 set → `video-aspect-override=1.333333`, VO switched 1280x720→1280x960; persisted to 1080 (1920x1440).
- **Volume:** set 31 and read back 31.000000.
- **Zap:** playlist-next 720p→1080p, new size 1920×1080, hwdec `rkmpp-copy`, drop0.
- **Failover:** unreachable URL -> `Connection refused` -> auto-next 720p HLS starts hardware decoded, 25 fps drop0 (a 24 s window).
- **Logs:** copy-back runs have no EGL errors; only benign 'Could not open TTY for VT control' / hook command notices.

## Zero-copy attempt (not used for Gate 2; Gate 3 target)

Direct `--hwdec=rkmpp` after the hwconfig patch engaged the hardware decoder but every frame failed EGL import: `[vo/gpu/drmprime] Failed to import surface in EGL: 12297` (EGL_BAD_MATCH), also with `vo=gpu-next`, forced `drmprime_rkmpp`, `--vd-lavc-o=afbc=on --vf=scale_rkrga=force_yuv=8bit`. After registering the rkmpp overlay driver, forcing `--gpu-hwdec-interop=drmprime_rkmpp-overlay` still fell to software (`fmt=no`, CPU 148.25%, drops growing) — not usable. Hiding bundle EGL/libgbm to use system Mesa (panfrost/rockchip) gave `Failed to get EGL display`. `--vf=lavfi=[hwdownload,…]` did not help. So the shipped Gate2 proof is the copy-back path; zero-copy needs more investigation in Gate 3.

## History (short)
1. Original Gate1b bundle: hwdec rejected by HW_FRAMES_CTX-hwaccel=NULL bug. FFmpeg patch built → attempt 2.
2. Artifact `ae2aaed6…`: hwdec engaged (`Using hardware decoding (rkmpp)`) but EGL_BAD_MATCH blocked direct import; copy path had DRM device-type mismatch; overlay driver missing. mpv patch built → attempt 3.
3. Artifact `06c32c65…`: copy-back PASS as above.

Next: Gate 3 — product integration decision after weighing copy-back 29–57% CPU and the thermal note; optionally investigate zero-copy. Keep `/usr/bin/mpv --hwdec=no` fallback; no app/release changed yet.
