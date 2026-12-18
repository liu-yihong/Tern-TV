# Tern TV beta 2026-12-17 — audit + UI/UX revision, device-tested (not yet accepted)

**Build:** `tern-tv-beta-20261217-uiux4` (final; supersedes uiux3/uiux2/uiux)  
**ZIP SHA-256:** `83d241e7878a3e16b63204fcec808a6ec4c36cdcdc098ad960742ca49355f98a`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

Audit remediation plus the full `UI-UX.md` revision, with the first + follow-up NGP45HT device passes (2026-12-17). It is **not an accepted release**; evidence is in `docs/device-uiux-20261217.md`. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and rollback target.

## Changes since uiux3

- **Retro tab underline clearance:** the amber bitmap underline overlapped the bottom pixel row of the current group name. Tab labels are raised one virtual pixel (y 29) and the underline is now y 46–47, 2 virtual rows = 4 screen px, leaving a clear row above the divider (verified by pixel zoom in device screenshots `60`/`61`). Modern underline already cleared the glyphs.
- U+231E/U+231F (bottom corner brackets) were considered but are absent from all four bundled fonts (checked cmap coverage) and would render missing/tofu, so they were not used.
- No video-resolution setting was added: the app has `画面比例` and `清晰度上限` (HLS bitrate cap); native stream resolution is shown in 播放信息 and SDL scales to 1024×768.

## Device verification (2026-12-17)

- First pass: modern list/paging/groups/line picker, 7-row info, volume/message zone, SELECT cycle, favourite toast, pause, fast zap, failure card + next channel, clean quit, four settings tabs + hardware help, confirm, logs, sources, add-source shortcuts/draft, first-run buttons, amber retro list/settings.
- Second pass: malformed UTF-8 playlist parses (804 channels, no Lua error, START opens menu); broken-script START fallback exits (`mpv exit rc=0`); first-run `下载推荐源` completed all 8 sources and auto-opened `guovin_api` (803 channels) in an isolated temp source dir; gptokeyb virtual-pad probe: 1.8 s D-pad hold → 23 repeats, held axis → one key; 10-minute soak on 1080p rkmpp: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% one core, 58.5–60.2 °C; retro playback overlay rewritten to the new seven-row info/new hint strip/lower-centre volume (screenshots 53–56); amber tab underline fixed (60–61).
- User physical checks matched: real-controller hold/drift, Small-text readability, HDMI margins, first-time button map, Wi-Fi-off stall (buffering card/countdown). Our controlled host blackhole triggered EOF reconnect/failover rather than a stall, so the user's Wi-Fi-off pass is the hardware evidence for the buffering card.
- Final-build regressions: p4b **16/16**, p11 **24/24**. Evidence: 65 screenshots + regression outputs + `soak.csv` in `tern-tv/verification/uiux-device-20261217/` (ignored local evidence).

## Verification

- Off-device LuaJIT/mpv-stub suite: **118/118 pass** (`tests/run_tests.py`: 64 audit + 36 UI-UX/extras + 18 modules), including amber/mono retro overlay tests. Baseline against pre-fix code: 4 pass / 55 fail / 5 error.
- Release zip verified by `tools/build_release.py --verify`: 159 payload files, manifest/CRC/SHA/exec bits OK; no test media/probe scripts/Noto.
- Device state preserved at the user's latest selection: `theme=amber`, `hwdec=1`, `volume=80`, source `guovin_api`, resume CCTV-2 (央视频道); SDL controller DB and routes restored; EmulationStation active.

## Not re-run on hardware / optional

- First-run cancel and partial-failure variants (covered off-device).
- A longer soak than 10 minutes may be worthwhile: RSS rose 5 MB over 10 min and was still edging up ~0.25 MB per 30 s at the end; no failure or restart occurred.
- A true resolution cap would need HLS variant filtering or an output-scale control (not implemented); `清晰度上限` remains a bitrate cap.
- Wider publication still waits on `THIRD_PARTY.md` §2.6 licence/source coverage review.

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
