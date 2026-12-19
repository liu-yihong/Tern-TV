<!--
Paste-ready GitHub Release body for tag uiux17
(https://github.com/liu-yihong/Tern-TV/releases/tag/uiux17), prepared 2026-12-19.
Create/publish the uiux17 release from tag uiux17 after pushing: upload the 6
assets (full zip, lean zip, tern-tv-beta-20261218-uiux16-source.tar, SHA256SUMS,
two zip .sha256 sidecars; GitHub adds 2 auto-generated source archives = 8
assets in total), then paste this file as the release body. Release status is
prepared — publication and the uiux17 GitHub Actions run are to be verified
after push. All download links below are tag-pinned to uiux17.
-->

# Tern TV beta 2026-12-19 — uiux17: renderer split (full + lean)

**Build:** `uiux17` (`Tern TV 2026.12.19 (uiux17)`), supersedes uiux16.

**Release status (2026-12-19): release prepared — not yet published.** Tag [`uiux17`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux17). The release has 8 assets: 6 uploaded — the full zip, lean zip, the reused source archive, `SHA256SUMS` and the two zip `.sha256` sidecars — plus GitHub's 2 auto-generated source archives. Publication, the anonymous download links and the uiux17 GitHub Actions run are to be verified after push; no uiux17 CI run ID or published status is claimed here. The zip/source bytes and hashes below are final and do not change with later repository-only documentation edits.

## Downloads

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20261219-uiux17-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-full.zip) | full build, 269 payload files, with hardware-decode bundle + runtime licence texts | 27,602,510 B | `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b` |
| [`tern-tv-beta-20261219-uiux17-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-lean.zip) | lean build, 99 payload files, no `gate3a-mpv`; hardware decode shows 不可用 | 3,752,144 B | `a8ff22e6a33166c801f4b7f4b31df8fa8ca4edcf1a7234e07aeb2b0fba893a58` |
| [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261218-uiux16-source.tar) | companion source archive — identical uiux16 bytes reused under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

[`SHA256SUMS`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/SHA256SUMS) and the two zip `.sha256` sidecars ([full](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-full.zip.sha256), [lean](https://github.com/liu-yihong/Tern-TV/releases/download/uiux17/tern-tv-beta-20261219-uiux17-lean.zip.sha256)) are attached as well; `SHA256SUMS` lists the six zip entries plus the shared source archive. The source archive is the unchanged uiux16 archive bytes, reused under its original filename and attached to the uiux17 release as well as uiux16; there is no new-named source tar or source sidecar. This keeps the `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar` URL in both releases' `SOURCE.txt` resolving after uiux17 becomes latest.

**Base:** `uiux16` (`Tern TV 2026.12.18`) — the same app code plus the renderer split; hardware bundle, runtime licence texts and third-party source inputs are unchanged. Hardware decode remains opt-in and default OFF. The repository copies are [`release/tern-tv-beta-20261219-uiux17.release-notes.md`](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20261219-uiux17.release-notes.md) and [`docs/uiux17-release.md`](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux17-release.md).

## What changed vs uiux16

- **Renderer split (no behaviour change):** `src/tv.lua` 3,498 → 2,283 lines. New `src/modernview.lua` (595 lines) holds the ModernUI table, `render_modern`, `render_firstrun`, helpers and caches; new `src/retroview.lua` (737 lines) holds `draw_bitmap_volume/list/modal/splash`. The `render()` router, `SettingsKit`, bitmap state, testapi keys and JIT-off names stay in tv.lua.
- **Guards:** all 9 source modules load standalone and are ≤1,200 lines; tv.lua cap tightened 3,500 → 2,400; the `jit.off` spy pins the same 15 old-ARM64 identities and `recursive=true` flags; `draw_bitmap_volume` is type-checked; both view factories construct with a stubbed env.
- **Behaviour parity:** 5-theme × 13-state snapshot matrix (65 captures, HH:MM-normalised) equal before/after; headroom 79 extra top-level locals, unchanged; 0 new globals.
- **Cleanups:** renderer-factory construction tests, JIT spy recursive-flag assertion, and a stale AUDIT-5 status line corrected. No new test methods; **407 tests, OK (6 skipped)**; baseline 4/56/4 unchanged.
- **L licences:** no third-party binary, hardware-bundle or source-archive bytes changed. The full zip still carries `licenses/runtime/` (`LIBRARIES.tsv`: 78 libraries, 65 packaged across 63 packages, 13 built-from-source, 0 MISSING; 63 copyright files); the lean zip still ships no third-party GPL binaries.

## Device smoke (NGP45HT)

**PASS** — final full zip (`9da99348…`, 269 manifest files) clean-installed and smoke-tested on 2026-12-18 22:55–22:56 CST (2026-12-19 UTC), amber → modern, guovin_full, hwdec=1: `Tern TV 2026.12.19 (uiux17)` startup, `TERN_HWDEC_BUNDLE=1`, mode=hw/rkmpp-copy, **startup 400 ms / render 40 ms**; amber retro list + line picker, theme switch amber → green → mono → modern, modern list + line picker; playback 安徽卫视 line 1/5 (**play-to-loaded 700 ms**, `H.264 硬解`), B stop → list 40 ms; graceful START → 退出 (`mpv exit rc=0`); `lua_errors=0`, `gptokeyb_exited=0`. Pre-smoke lean uiux16 state restored: five state hashes OK, ES active, brightness 204, no tern processes. Evidence (git-ignored): `verification/uiux17-device-20261219/03-smoke-final.txt`, `04-restore-final.txt`, `uiux17-evidence-final/`.

## Install / rollback

Follow `deploy/INSTALL.txt`. Use the full zip to keep hardware decode and the runtime licence texts; use the lean zip (about 3.7 MB) for a smaller install without hardware decode. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip. `tern-tv-beta-20261217.zip` remains the accepted rollback; uiux16 is the previous release and uiux15 is superseded.
