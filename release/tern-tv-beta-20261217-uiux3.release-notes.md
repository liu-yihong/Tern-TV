# Tern TV beta 2026-12-17 — audit + UI/UX revision, device-tested (not yet accepted)

**Build:** `tern-tv-beta-20261217-uiux3` (final; supersedes uiux2/uiux)  
**ZIP SHA-256:** `3a2bd8b8de8332f1d0e4603b99e6c5bbf2207e7c1052bc1d3a37750c6afc63bf`  
**Base:** `tern-tv-beta-20261217.zip` (hardware decode opt-in, default OFF).

## What this build is

Audit remediation plus the full `UI-UX.md` revision, with the fixes from the first NGP45HT device pass and the follow-up unverified-item pass (2026-12-17). It is **not an accepted release**; evidence is in `docs/device-uiux-20261217.md`. The prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and rollback target.

## Changes since uiux2

- **Retro playback overlays brought up to UI-UX:** retro themes were still using the old ASS overlay (10-row `实时信息`, `缓冲中…`, `B/START 返回`, old hints/volume). The legacy path now keeps its Unifont/pixel style but uses the modern content and zones: 7-row `播放信息`, delayed connecting (0.3 s) and buffering (1 s + countdown) cards, `已暂停` card, lower-centre 420×60 volume/message box at y 628, and the new hint strip (`B 返回`, `SELECT 信息/隐藏`, `L1/R1 换台`, `X 换线`, dropping from the end to fit). 36 extras now include amber+mono retro overlay tests; off-device suite **118/118**.
- Final docs: second device pass, 10-minute soak results, F3/first-run/virtual-pad findings, and checklist updates.

## Device verification (2026-12-17)

- First pass: modern list/paging/groups/line picker, 7-row info, volume/message zone, SELECT cycle, favourite toast, pause, fast zap, failure card + next channel, clean quit, four settings tabs + hardware help, confirm, logs, sources, add-source shortcuts/draft, first-run buttons, amber retro list/settings. p4b **16/16**, p11 **24/24** (final build re-run).
- Second pass: malformed UTF-8 playlist parses (804 channels, no Lua error, START opens menu); broken-script START fallback exits (`mpv exit rc=0`); first-run `下载推荐源` completed all 8 sources and auto-opened `guovin_api` (803 channels) in an isolated temp source dir; gptokeyb virtual-pad probe: 1.8 s D-pad hold → 23 repeats, held axis → one key; 10-minute soak on 1080p rkmpp: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% one core, 58.5–60.2 °C; retro overlay screenshots 53–56.
- User physical checks matched: real-controller hold/drift, Small-text readability, HDMI margins, first-time button map, Wi-Fi-off stall (buffering card/countdown). Our controlled host blackhole triggered EOF reconnect/failover rather than a stall, so the user's Wi-Fi-off pass is the hardware evidence for the buffering card.
- Full evidence: 63 screenshots + p4b/p11 outputs + `soak.csv` in `tern-tv/verification/uiux-device-20261217/` (ignored local evidence); details in `docs/device-uiux-20261217.md`.

## Verification

- Off-device LuaJIT/mpv-stub suite: **118/118 pass** (`tests/run_tests.py`: 64 audit + 36 UI-UX/extras + 18 modules). Baseline against pre-fix code: 4 pass / 55 fail / 5 error.
- Release zip verified by `tools/build_release.py --verify`: 159 payload files, manifest/CRC/SHA/exec bits OK; no test media/probe scripts/Noto.
- Device state restored after tests: original `theme=amber`, `hwdec=1`, `volume=80`, source `guovin_api`, resume 广东珠江; SDL controller DB and routes restored; EmulationStation active.

## Not re-run on hardware / optional

- First-run cancel and partial-failure variants (covered off-device).
- A longer soak than 10 minutes may be worthwhile: RSS rose 5 MB over 10 min and was still edging up ~0.25 MB per 30 s at the end; no failure or restart occurred.
- Wider publication still waits on `THIRD_PARTY.md` §2.6 licence/source coverage review.

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved/restored on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
