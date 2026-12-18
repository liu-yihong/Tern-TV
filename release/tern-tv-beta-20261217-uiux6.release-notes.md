# Tern TV beta 2026-12-17 — AUDIT-2 remediation (uiux6)

**Build:** `tern-tv-beta-20261217-uiux6` (supersedes uiux5/uiux4/uiux3/uiux2/uiux)  
**ZIP SHA-256:** `b14b659591e85e06ebe7e14f4b4f85b250b2d70b5609ca532922b59147cb0ed5`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; hardware decode opt-in, default OFF).

## What this build is

The AUDIT-2 remediation of the UI/UX revision: every high/medium/low code finding and every UI/UX finding is fixed and verified off-device, with the 2026-12-18 NGP45HT checks listed below. N8 is partial (old pre-redesign screens and dead helpers removed; retro failure falls back to modern; the full `tv.lua` module split is deferred). N16 remains the documented third-party licence/source gap. It is **not an accepted release**; the prior `tern-tv-beta-20261217.zip` remains the last device-accepted zip and rollback target.

## Changes

- **High:** N1 long-session recovery (30 s stable-playback line-memory reset so periodic drops reconnect in place instead of exhausting lines); N2 one row per **(group, channel)** pair with all lines for failover — `guovin_full` 体育频道 back to 17 channels including CCTV-5/CCTV-5+/广东体育/风云足球; N3 opaque hint-bar panel behind modern playback hints.
- **Medium:** N4 60 s buffering wait for single-line/no-failover, extended while the demuxer cache grows (card: `正在等待信号恢复，60 秒后停止`), 12 s switch retained when another line exists; N5 zapping is debounced 0.4 s (banner updates every press; held D-pad opens one stream); N6 source-list counts come from the cache header via `data.cacheCount` with no UI-thread playlist parse, `—` until first opened, refreshed same-session; N7 LuaJIT FFI `fsync` before rename in `tv.lua`, `data.lua`, `library.lua` (device `/storage/roms` is exfat); N8 dead pre-redesign screens/helpers and the old playback-settings page deleted (3,760 → 3,466 lines), retro failure now falls back to modern (module split deferred).
- **Low:** N9 group counts are distinct channels (体育频道 17, not 51 streams); N10 info-only SELECT now → both → hidden → hints; N11 retro bitmap reuses one `pix`/`out` buffer pair (no 3.9 MB per key press); N12 info card is 296 px tall and unknown codec shows `-`; N13 one persistent `tern.log` append handle, unchanged goodlines/resume/recents are not rewritten; N15 stale header/startup/bench/focus text and docs fixed.
- **UX:** UX1 one hint entry per action, B before rare keys, all playback (incl. `L2/R2 音量`) and add-source (incl. `B 返回`) hints fit; UX2 `H.264`/`H.265`/`AAC` short names via `video-format`/`audio-codec-name` with long-description fallback; UX3 full-screen canvas cover while connecting so the old picture never sits under the new name; UX4 both atlases regenerated for every UI character (mono/Unifont no fallback, `全` no stray underline); UX5 retro first-run is the same 3-line card with no tabs, shared list/empty hints; UX6 empty lists hide the side panel, show only working actions, and A jumps to the first group (`A 去看 央视频道`); UX7 About shows app build `Tern TV 2026.12.17 (uiux6)`, `播放器 mpv 0.42`, current decoder, data dir, source/channel counts and `THIRD_PARTY.md`; UX8 confirm/fail/first-run cards are content-sized; UX9 group labels humanised (`Music · Religious`, `Undefined`→`未分类`) with a resolution tag; UX10 `显示中`/`已隐藏`, hidden rows dimmed and moved last; UX11 add-source `快捷词`/chips 26 px and 84 px keys with right padding; UX12 `B 返回列表` on connecting/buffering, `Y mpv 日志`/`Y 应用日志`, `解码策略`→`卡顿时降低画质`, contextual `A 确定`/`A 切换` only where applicable.
- **Engineering:** `requirements-dev.txt` (`lupa==2.9`), baseline snapshots inside `tests/baseline/` and a clean-clone `run_baseline.py`, GitHub Actions tests workflow (N14); docs/status reconciliation and CHANGELOG (N15).

## Verification

- **Off-device: 152/152 tests pass** (`tests/run_tests.py`): 64 audit + 36 extras + 18 modules + 12 AUDIT-2 high/UX (`test_audit2.py`) + 22 AUDIT-2 low/UX (`test_audit2_low.py`). Pre-audit baseline remains 4 pass / 55 fail / 5 errors (64 tests) against `tests/baseline/`.
- **Device 2026-12-18 (NGP45HT, uiux6):** screenshots 70–88 and `verification/audit2-device-20261218/INDEX.md` (local evidence). Observed: N2 (81/83), N3/UX1 (79/78), N5 20 DOWN repeats = 1 load, N6 `—`/counts/same-session 1538, N7 exfat + FFI fsync ret 0, N9 (83), N12/UX2 `H.264 硬解`/AAC and 296 px card (79), N15 startup log, UX3 covered canvas (80), UX6 empty-retro (73), UX7 About (70), UX9 normalized tabs (85), UX10 hidden-group labels/order (87/88), UX11 add-source (78), UX12 B/A wording and rename (74/75/80). State restored: amber, guovin_api, CCTV-2, ES active.
- **Not separately device-observed:** N1 2-hour live, N4 real Wi-Fi-off, N8 fallback, N10 info-only step, N11 timing, N13 write counts, UX4 mono char sizes, UX5 retro first-run, UX8 card heights, UX9 resolution tag, UX12 log label — all covered by off-device tests (except N11/N13 timing is code review + harness).
- State preserved at the user's latest selection: `theme=amber`, `hide_groups=`, `bitrate=0`, `hwdec=1`, `volume=80`, source `guovin_api`, resume CCTV-2 (央视频道); SDL controller DB and routes untouched; EmulationStation active. The test snapshot was restored after the pass.

## Not done / open

- **N8 partial:** full `tv.lua` module split (playback/sources/settings/modern UI/retro UI) and 'one renderer, two looks' are deferred; the dead code/fallback part is done.
- **N16 open:** §2.6 third-party licence texts and modified-gptokeyb vendor source remain as documented; resolve before publishing.
- Suggested new features in AUDIT-2 (previous channel, clock/battery, sleep timer, EPG, etc.) and optional UX suggestions (fade hints, line-state tags) were not implemented — this pass fixes the audit findings only.
- No p4b/p11 device scripts were re-run on uiux6; the 152-test suite is the regression evidence (p4b 16/16, p11 24/24 remain recorded for uiux5).

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
