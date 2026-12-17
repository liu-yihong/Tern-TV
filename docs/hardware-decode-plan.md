# Tern TV — hardware video decode plan (planning only)

**Status:** ALL GATES PASSED 2026-12-17 — Gate 0, 1a, 1b, 2, 3a, 3b, **Gate 4**. Release `tern-tv/release/tern-tv-beta-20261217.zip` built with hardware decode optional/default off, auto stock fallback; 600s UI soak and feature 23/23 + baseline16/16 regressions pass; audible confirmed. See docs/hardware-decode-gate4.md.

## Scope correction

The deferred item is **hardware video decoding**, not an open-ended "replace mpv with a newer mpv" project. The stock mpv 0.34.0 remains the player for Tern as it stands. A custom mpv/FFmpeg build is only an **enabler** for hardware decode, because the firmware mpv has no Rockchip decoder. If hardware decode is not worth the build work, Tern stays on stock mpv + software decode.

## What the project notes say

- `docs/architecture.md` (Phase 0 design): stock mpv 0.34, `--vo=sdl --hwdec=no`; hardware decoding, custom FFmpeg/mpv builds, DRM/EGL contexts and zero-copy are Phase 0 non-goals. "Later (not committed)": optional hardware-decode phase when the build environment and MPP decode gate are proven; the Lua UI should carry over.
- `docs/phase-0.md`: hardware decoding is out of scope here (requires build env, custom mpv, MPP validation).
- `README.md` current facts: no hardware decode, software decode ≈0.4 core at 720p in the previous app's measurement; 1080p higher.
- `work/tv_migration/docs/TVLive_NGP45HT_audit.md` §5.4: RK3562 has an H.264/HEVC VPU; an mpv/FFmpeg build with **rkmpp** (`ffmpeg-rockchip`) plus `--vo=gpu --gpu-context=drm` (or `drmprime`) could cut decode CPU from ~80% of one core to a few percent and make 1080p / higher bitrates practical; requires the matching kernel `mpp_service`.
- `work/tv_migration/probes/controls/README.md`: no `/dev/video*` and no `/dev/media*`; `/dev/mpp_service`, `/dev/rga`, `/dev/dri/card0`, `renderD128/129` exist. Installed mpv was built with `--disable-drm --disable-gl`, `--disable-pulse`, `--enable-sdl2 --enable-egl`; `--vo=sdl`, `--vo=gpu` listed; `--hwdec=help` has only v4l2m2m/drm variants, **no rkmpp**.
- `work/tv_migration/_stage/release_v24_test/docs/TVLive_lean_architecture_hwdec.md`:
  - RK3562 VPU: H.264 up to 1080p@60 and HEVC up to 4K@30 (datasheet); **no** MPEG-1/2/4, VP8, H.263 hardware decode — keep software fallbacks.
  - Player software: `ffmpeg-rockchip` (`h264_rkmpp` / `hevc_rkmpp`, DRM PRIME output) + mpv built against it with DRM, EGL/GL, Lua, libass; bundle `librockchip_mpp`, `librga`, `libdrm` if absent.
  - **Pin the mpv version:** rkmpp reportedly broke in mpv 0.39; use a known-good release or carry the two reverts.
  - Display paths: hardware overlay plane (leanest), GPU import via DRM (`--vo=gpu` DRM context), or copy-back to system memory + current SDL output (easiest drop-in).
  - Expected effect: decode CPU from ~0.4 core at 720p (old app measurement; ~0.75–0.85 core seen in another live-stream run) to a few percent; 1080p/HEVC practical; lower heat / more battery.

## Plan (gated; stop at any gate that fails)

### Gate 0 — Feasibility audit (read-only device probes + measurements)
- Confirm `/dev/mpp_service` really works (`ls`, `dmesg | grep -iE 'mpp|rkvdec|vdpu'`, kernel modules/driver dirs), and inspect `/usr/lib/librockchip_mpp*`, `librga*`, `libdrm*`, `/dev/dri/card0`, `renderD128/129`.
- Check DRM/GL capabilities: KMS planes / NV12 scanout, GLES/EGL, `--gpu-context=help`; confirm the vendor kernel/glibc ABI for a custom build.
- Measure a baseline on current Tern/stock mpv: CPU at 720p and 1080p, frame drops, temperature; count codec mix in `guovin2.m3u` / `live.m3u` (H.264/HEVC share).
- **Go/no-go:** go only if MPP is usable from userspace and a build path for matching aarch64/glibc exists; otherwise record the finding and stop (stay on stock mpv).

### Gate 1 — Build environment + pinned player
- Identify target glibc/kernel (old note says glibc 2.36 for this image; verify), cross-compile toolchain, and how the binary/libs are shipped under Tern's folder (system stays untouched).
- Build `ffmpeg-rockchip` and pin an mpv release known to work with rkmpp (avoid/verify the 0.39 regression). Enable DRM/GL, Lua, libass, SDL fallback; keep software decoders for unsupported codecs.
- Output: private `mpv` + FFmpeg/rkmpp/RGA/DRM libs under Tern; record exact versions, hashes, licenses, package size.

### Gate 2 — First proof: decode in hardware without changing the UI
- Start with the least invasive route: private mpv with rkmpp decode and try copy-back to a compatible output before zero-copy work; keep the current Lua UI/ASS/retro overlays as-is for the first boot.
- Test on H.264 720p/1080p, HEVC, and an unsupported codec; verify audio/ALSA, zap/failover, pause, aspect, volume, logs; compare CPU/frame drops/temperature against baseline.
- If only `--vo=gpu --gpu-context=drm` works, treat that as the next integration step, not silent failure.

### Gate 3 — Display path + product integration
- Prefer the best working path: GPU import via DRM or hardware overlay plane for zero-copy; keep copy-back/SDL as fallback if a path has UI/OSD or stability problems.
- Integrate as an optional settings choice (e.g. 播放设置) or a separate private player; keep `/usr/bin/mpv --hwdec=no` fallback. Input stays gptokeyb → uinput → mpv; the private gptokeyb patch/supervisor is independent of the mpv build.
- Re-run feature + baseline regression; add hardware playbook checks (hwdec active, codecs, fallback, CPU). Document rollback.

### Gate 4 — Evidence / release
- Only release hardware decode when CPU drops materially with no regressions on the existing checks; otherwise keep it as experimental/optional and leave stock mpv as the default.

## Non-goals
- Upgrading mpv for its own sake or replacing stock mpv system-wide.
- Hardware decode for every codec (RK3562 VPU covers H.264/HEVC only).
- HDR/DRM nuances, 4K output beyond what the panel supports, or a UI rewrite before the decode gate is proven.

## Gate 0 result (2026-12-17) — PASS

Initial audit: kernel rkvdec2/mpp_service present, but no librockchip_mpp/headers/test and no cross-build environment; baseline stock mpv software decode used 68% of one core at 720p and 120% at 1080p H.264 (0 drops, 25 fps); codec sample: 20 successful probes all H.264. That was recorded as NOT PASSED at the time.

GitHub Actions follow-up: the pinned Rockchip MPP (`9b56348cc61393c84662e6d6dd78feae67773a36`) was cross-built on `ubuntu-22.04` GCC 11.4 and the resulting artifact ran on the TV. `mpi_dec_test` H.264: 720p 30 frames / 113 ms / 264.68 fps / 12.30 MB, full 125 frames / 434 ms; 1080p 30 frames / 271 ms / 110.48 fps / 27.89 MB, full 125 frames / 1010 ms; all rc=0 `test success`, no new rkvdec messages. **Gate 0 PASSED — next is Gate 1** (`ffmpeg-rockchip` + pinned mpv, DRM/GLES/Lua/libass private bundle). Evidence: `docs/hardware-decode-gate0.md` section 7 and `verification/gate0_mpp_smoke_results/`. Not yet tested: HEVC, live HLS, audio, DRM/GLES import, actual playback.
