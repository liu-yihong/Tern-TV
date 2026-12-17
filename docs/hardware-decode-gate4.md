# Tern TV — Gate 4 evidence & release (2026-12-17)

**Status: PASSED — `release/tern-tv-beta-20261217.zip` built, manifest-verified, with hardware decode optional and default OFF.** This is a beta release, not an automatic default change: stock `/usr/bin/mpv --hwdec=no` remains the fallback.

## Release artifact

- File: `tern-tv/release/tern-tv-beta-20261217.zip` (also `tern-tv-beta-20261217.zip.sha256`). Exact size/hash are recorded in `verification/gate4_summary.txt` and the sidecar SHA file.
- Build script: `tern-tv/tools/build_release.py` now includes `github-build/artifact-gate3a/gate3a-mpv/**` as `ports/tern-tv/gate3a-mpv/**` and marks its `bin/*` executable. The ZIP contains its payload plus manifest.json + manifest.sha256; ZIP integrity OK; all manifest hashes match; no state/settings files included; no `libSDL2` library included (only `GATE3A_SDL2.txt`).
- Contains updated `src/tv.lua`, updated `deploy/tern-tv.sh`, the SDL2-stripped Gate3a mpv bundle (device SDL 2.28.5), docs and install notes. `tern-tv-beta-20261215.zip` remains unchanged for rollback.
- Manifest/critical SHA: tv.lua f1add165… (101739 B), launcher 8d223e11… (6005 B), gate3a-mpv/bin/mpv 1bb1cf93…; executable bits in zip 0755 for bin/mpv and launcher.
- Release notes: `release/tern-tv-beta-20261217.release-notes.md`.

## Evidence summary (why this release is allowed)

- **Gate 2:** copy-back rkmpp CPU 29.83% (720p) / 41.33% (1080p) of one core vs stock SDL software 68.31% / 120.18%; 25 fps with ≤1 startup drop; HEVC HLS 24 fps. Functional tests: pause, aspect, volume, zap, failover, unsupported codec fallback, ALSA audio.
- **Preflight:** 300 s A/B soak and matched same-voice-OUT control showed hardware rkmpp-copy is **cooler** than software in the same GPU VO (71.8 vs 78.6 °C), and that the earlier 73.8-vs-68.9 result was VO-confounded. Loaded the real guovin2 list: 8 sampled channels, all usable mirrors worked after source failover; 20 zap steps all rkmpp-copy with drops 0 after startup. Charging: AC online, battery full, 6–7 mA (not a confound).
- **Gate 3a:** private mpv + device SDL 2.28.5 + SDL VO + rkmpp-copy runs the actual Tern UI: smoke (list, play, zap, pause, stop, settings, quit rc0) and 300 s 1080p UI soak 49.19% CPU, last60 58.26 °C, 0 drops. Private mpv SDL VO works with device SDL 2.28.5; bundled Ubuntu SDL 2.0.20 was the cause of the earlier SDL_CreateWindow failure.
- **Gate 3b:** 设置→播放设置→硬件解码(实验), default off, requires restart to take effect; missing bundle and non-zero private mpv exit automatically fall back to stock (`--hwdec=no`). Toggle on/off, missing-bundle and fake-exit42 fallbacks tested. 600 s 1080p UI soak after opt-in: 609 valid samples all 25 fps, drop0, CPU avg 49.27%, last60 58.13 °C (range 54.815–58.495), 2016 MHz all, RSS plateau ~401 MB, FDs 63; no new mpp/thermal dmesg lines. Human audible check: **PASS** (user heard audio during live UI test).
- **Regression after Gate3b:** p15 feature regression **23/23** (`gate4_feature_regression_run.txt`) and p4b baseline regression **16/16** (`gate4_baseline_regression_run.txt`) both rerun against the final source, ES active, no mpv left.
- **Device state at sign-off:** settings snapshot restored default-off (`settings.txt` sha c65de2ca…, no hwdec line); ES active, no app processes. Candidate installed changes remain in app directory as tested.

## Known limits / notes

- Hardware route is copy-back only (decode + GPU upload); direct DRM_PRIME EGL import still returns EGL_BAD_MATCH 12297. Zero-copy is not included.
- Requires device SDL 2.28.5 (do not bundle old SDL2 2.0.20). If a future OS changes SDL, re-test.
- mpv 0.42 hbiyik/mpp branch build with FFmpeg hwconfig + mpv device/overlay patches; SDL 2.28.5 is not bundled. FFmpeg version pin and build details in Gate1b docs.
- HLS sources are noisy (`guovin2` mirrors can fail; failover worked). RSS grows on long HLS playback (also with baseline); watch over hours.
- One historical pair of `rk_vcodec mpp_collect_msgs ret -22` dmesg lines was seen after the earlier GPU-VO control; not reproduced in the SDL UI soak. Watch if seen.
- No code signing; SHA-256 checksum + internal manifest only.

## Rollback

1. In `设置 → 播放设置 → 硬件解码(实验)` set 关 and restart Tern (update save does not require restart; launcher reads it at start). This restores stock `/usr/bin/mpv --hwdec=no` on the next launch.
2. If needed, delete/rename `/storage/roms/ports/tern-tv/gate3a-mpv` (launcher logs a WARN and automatically uses stock mpv). Removing `hwdec` line from settings works too.
3. Full previous version: reinstall `tern-tv-beta-20261215.zip`; state files are not included in either zip and remain intact. The old launcher ignores `hwdec`.

Evidence: `verification/gate4_summary.txt`, `gate4_feature_regression_run.txt`, `gate4_baseline_regression_run.txt`, plus Gate2/3a/3b/preflight evidence files enumerated in `gate4_summary.txt`.