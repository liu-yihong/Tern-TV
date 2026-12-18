# Tern TV beta 2026-12-17 — audit + UI/UX revision, device-tested (not yet accepted)

**Build:** `tern-tv-beta-20261217-uiux5` (final; supersedes uiux4/uiux3/uiux2/uiux)  
**ZIP SHA-256:** `c638f8539721b36cf121c65ef739f936e89ca5d1da08528c2ed838f33c336267`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

Audit remediation plus the full `UI-UX.md` revision, with the first + follow-up NGP45HT device passes (2026-12-17). It is **not an accepted release**; evidence is in `docs/device-uiux-20261217.md`. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and rollback target.

## Changes since uiux4

- **`清晰度上限` → `码率上限`** (user-approved option 2 after a resolution investigation): values are now `不限` / `5 Mbps` / `2.5 Mbps` / `1 Mbps`; description reads `限制多码率 HLS 的最大带宽；单码率源不受影响，不限表示不限制。`; the change confirmation says `码率上限: …`. Semantics (the `hls-bitrate` cap) are unchanged. Verified on device in amber (`62` label/description, `63` cycling to `1 Mbps` with `bitrate=1000000`).
- **Why no resolution selector:** mpv has only `--hls-bitrate`, which selects HLS variants by BANDWIDTH; FFmpeg's HLS variant struct stores no resolution. Read-only sampling: `guovin_api` 31 channels → 12 valid `#EXTM3U`, 2 single-variant masters, none with `RESOLUTION=`; `guovin2` 24 sampled → 19 valid, 2 single-variant masters. Working CCTV-2/广东珠江 streams are direct media playlists. A resolution cap would be inert on this source; resolution-aware master parsing, output downscale and transcoding were deferred.
- Includes the uiux4 retro tab underline clearance fix (labels y 29, underline y 46–47).

## Device verification (2026-12-17)

- First pass: modern list/paging/groups/line picker, 7-row info, volume/message zone, SELECT cycle, favourite toast, pause, fast zap, failure card + next channel, clean quit, four settings tabs + hardware help, confirm, logs, sources, add-source shortcuts/draft, first-run buttons, amber retro list/settings.
- Second pass: malformed UTF-8 playlist parses (804 channels, no Lua error, START opens menu); broken-script START fallback exits (`mpv exit rc=0`); first-run `下载推荐源` completed all 8 sources and auto-opened `guovin_api` (803 channels) in an isolated temp source dir; gptokeyb virtual-pad probe: 1.8 s D-pad hold → 23 repeats, held axis → one key; 10-minute soak on 1080p rkmpp: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% one core, 58.5–60.2 °C; retro playback overlay rewritten to seven-row info/new hint strip/lower-centre volume (screenshots 53–56); amber tab underline fixed (60–61); `码率上限` label verified (62–63).
- User physical checks matched: real-controller hold/drift, Small-text readability, HDMI margins, first-time button map, Wi-Fi-off stall (buffering card/countdown). Our controlled host blackhole triggered EOF reconnect/failover rather than a stall, so the user's Wi-Fi-off pass is the hardware evidence for the buffering card.
- Final-build regressions: p4b **16/16**, p11 **24/24**. Evidence: screenshots + regression outputs + `soak.csv` in `tern-tv/verification/uiux-device-20261217/` (ignored local evidence).

## Verification

- Off-device LuaJIT/mpv-stub suite: **118/118 pass** (`tests/run_tests.py`: 64 audit + 36 UI-UX/extras + 18 modules), including amber/mono retro overlay tests and the new 码率上限 assertions. Baseline against pre-fix code: 4 pass / 55 fail / 5 error.
- Release zip verified by `tools/build_release.py --verify`: 159 payload files, manifest/CRC/SHA/exec bits OK; no test media/probe scripts/Noto.
- Device state preserved at the user's latest selection: `theme=amber`, `hwdec=1`, `volume=80`, `bitrate=0`, source `guovin_api`, resume CCTV-2 (央视频道); SDL controller DB and routes restored; EmulationStation active.

## Not re-run on hardware / optional

- First-run cancel and partial-failure variants (covered off-device).
- A longer soak than 10 minutes may be worthwhile: RSS rose 5 MB over 10 min and was still edging up ~0.25 MB per 30 s at the end; no failure or restart occurred.
- A true resolution cap would need HLS variant filtering or an output-scale control (not implemented).
- Wider publication still waits on `THIRD_PARTY.md` §2.6 licence/source coverage review.

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
