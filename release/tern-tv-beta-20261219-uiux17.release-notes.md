# Tern TV beta 2026-12-19 — uiux17: renderer split (full + lean)

**Build:** `uiux17` (`Tern TV 2026.12.19 (uiux17)`), supersedes uiux16.
**Full zip (with hardware-decode bundle + runtime licence texts):** [`tern-tv-beta-20261219-uiux17-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-full.zip) — 269 payload files, 27,602,510 B, sha256 `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b`.
**Lean zip (no hardware-decode bundle):** [`tern-tv-beta-20261219-uiux17-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-lean.zip) — 99 payload files, 3,752,144 B, sha256 `a8ff22e6a33166c801f4b7f4b31df8fa8ca4edcf1a7234e07aeb2b0fba893a58`.
**Companion source archive (reused uiux16 bytes, original uiux16 filename):** [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261218-uiux16-source.tar) — 281,842,225 B, sha256 `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2`. The hardware bundle and all third-party source inputs are unchanged from uiux16, so this is the identical archive under its original filename; there is no new-named source tar or source sidecar. It is attached to the uiux17 release as well as uiux16, so the `SOURCE.txt` latest-release URL `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar` in both releases' zips resolves (anonymous HTTP 200; HEAD length 281,842,225 B).
**Base:** `uiux16` (`Tern TV 2026.12.18`) — the same app code plus the renderer split; the hardware bundle, runtime licence texts and third-party source inputs are unchanged. Hardware decode remains opt-in and default OFF. Each zip has its own `.zip.sha256` sidecar; `release/SHA256SUMS` lists all six zip entries plus the shared source archive.

**Release status: PUBLISHED 2026-12-19T05:04:30Z.** The [uiux17 release](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux17) is live — not a draft or prerelease, and the latest release — with 8 assets: 6 uploaded (full zip, lean zip, reused source archive, `SHA256SUMS` 706 B, two zip `.sha256` sidecars 104 B each); GitHub adds its 2 auto-generated source archives = 8 assets in total. Anonymous `releases/latest/download/…` URLs for the full zip, lean zip, source archive and `SHA256SUMS` were verified HTTP 200; the downloaded full and lean zips matched their SHA-256 values and the GitHub asset digests. GitHub Actions `Tests` is green at commit `1ed726e`: `uiux17` branch run [50446746355](https://github.com/liu-yihong/Tern-TV/actions/runs/50446746355) and `main` run [50446744970](https://github.com/liu-yihong/Tern-TV/actions/runs/50446744970) (both success, 2026-12-19T05:04Z). These release docs are a post-release commit on `main`; no CI run for that docs commit is claimed. The zip and source bytes/hashes above are final and unchanged by post-release documentation edits.

Full detail: [docs/uiux17-release.md](../docs/uiux17-release.md); renderer split: [docs/renderer-split.md](../docs/renderer-split.md); prior AUDIT-5 record: [docs/audit5-remediation.md](../docs/audit5-remediation.md).

## What changed vs uiux16

- **Renderer split (no behaviour change):** `src/tv.lua` 3,498 → 2,283 lines. New `src/modernview.lua` (595 lines) holds the ModernUI table, `render_modern`, `render_firstrun`, helpers and caches; new `src/retroview.lua` (737 lines) holds `draw_bitmap_volume`, `draw_bitmap_list`, `draw_bitmap_modal` and `draw_bitmap_splash`. The `render()` router, `SettingsKit`, bitmap state, testapi keys and JIT-off names stay in tv.lua.
- **Guards:** all 9 source modules load standalone and are ≤1,200 lines; the tv.lua cap is tightened 3,500 → 2,400; the `jit.off` spy pins the same 15 old-ARM64 function identities and `recursive=true` flags; `draw_bitmap_volume` is type-checked; both view factories construct with a stubbed env.
- **Behaviour parity:** a 5-theme × 13-state snapshot matrix (65 captures, HH:MM-normalised) is equal before and after the split; main-chunk headroom is 79 extra top-level locals, unchanged; 0 new globals.
- **Cleanups:** renderer-factory construction tests, the JIT spy recursive-flag assertion and a stale AUDIT-5 status line corrected. No new test methods: **407 tests, OK (6 skipped)**; baseline 4/56/4 unchanged.
- **Source/licence:** no third-party binary, hardware-bundle or source-archive bytes changed. The full zip still carries `licenses/runtime/` (`LIBRARIES.tsv`: 78 libraries, 65 packaged across 63 packages, 13 built-from-source, 0 MISSING; 63 copyright files); the lean zip still ships no third-party GPL binaries.

## Device smoke (NGP45HT)

**PASS** — final full zip (`9da99348…`, 269 manifest files) clean-installed and smoke-tested on 2026-12-18 22:55–22:56 CST (2026-12-19 UTC), NGP45HT, amber → modern, guovin_full, hwdec=1.

- **Boot:** `Tern TV 2026.12.19 (uiux17)` startup log; `TERN_HWDEC_BUNDLE=1`, `mode=hw` / `rkmpp-copy`; **startup 400 ms / render 40 ms**.
- **Screens:** amber retro list + line picker (`线路选择 — 安徽卫视`); Settings → 外观 theme cycle amber → green → mono → modern; modern list + line picker; post-stop list. All seven screenshots inspected.
- **Playback:** 安徽卫视 line 1/5 → playback-restart → **play-to-loaded 700 ms**, `H.264 硬解`; B stop → stop-to-list 40 ms.
- **Exit/health:** graceful START → 退出, `mpv exit rc=0`; `lua_errors=0`, `gptokeyb_exited=0`; no tern/mpv/gptokeyb processes remain.
- **Restore:** pre-smoke lean uiux16 state restored — five state hashes OK, ES active, brightness 204, no tern processes, route normal.
- **Evidence (git-ignored):** `verification/uiux17-device-20261219/03-smoke-final.txt`, `04-restore-final.txt`, `uiux17-evidence-final/`; full record in [docs/uiux17-release.md](../docs/uiux17-release.md).

## Install / rollback

Follow `deploy/INSTALL.txt`. Use the full zip to keep hardware decode and the runtime licence texts; use the lean zip (about 3.7 MB) for a smaller install without hardware decode. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip. `tern-tv-beta-20261217.zip` remains the accepted rollback; uiux16 is the previous release and uiux15 is superseded.
