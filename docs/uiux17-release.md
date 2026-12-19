# Tern TV uiux17 — renderer split release (2026-12-19)

**Build:** `tern-tv-beta-20261219-uiux17` — `Tern TV 2026.12.19 (uiux17)`, supersedes uiux16.
**Release status (2026-12-19): release prepared — not yet published.** Tag [`uiux17`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux17); at the time of writing `uiux16` remains the only published release. The prepared release has 8 assets: 6 uploaded (full zip, lean zip, the reused old-name source archive, `SHA256SUMS`, two zip `.sha256` sidecars) plus GitHub's 2 auto-generated source archives. Publication, anonymous download links and the uiux17 GitHub Actions run are to be verified after push; no uiux17 CI run ID or published status is claimed here.
**Contents:** full + lean zips; the same code as the `8237f1b` renderer split plus version/release docs and test cleanups. No feature or UX change is intended: all AUDIT-5 fixes and the hardware-decode behaviour are unchanged from uiux16.

## Release artifacts

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261219-uiux17-full.zip` | full build, 269 payload files, with hardware-decode bundle + runtime licence texts | 27,602,510 B | `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b` |
| `tern-tv-beta-20261219-uiux17-lean.zip` | lean build, 99 payload files, no `gate3a-mpv` | 3,752,144 B | `a8ff22e6a33166c801f4b7f4b31df8fa8ca4edcf1a7234e07aeb2b0fba893a58` |
| `tern-tv-beta-20261218-uiux16-source.tar` | source archive: identical uiux16 bytes reused under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` lists the six zip entries (20261217, 20261215, uiux16 full/lean, uiux17 full/lean) plus the shared source archive; the two zip `.sha256` sidecars are attached. The source `.sha256` sidecar remains the committed `release/tern-tv-beta-20261218-uiux16-source.tar.sha256` (no new-named source tar or sidecar). The zips were built before the final hash/status tables were written (docs-only delta after the build); the zip/source bytes and hashes above are final and unchanged by later repository-only documentation edits.

## What changed vs uiux16

- **Renderer split:** `src/tv.lua` 3,498 → 2,283 lines; new `src/modernview.lua` (595) holds the ModernUI table, `render_modern`, `render_firstrun`, helpers and caches; new `src/retroview.lua` (737) holds `draw_bitmap_volume/list/modal/splash`. The `render()` router, `SettingsKit`, `bitmap_present`/`bitmap_remove` and the testapi/JIT-off names stay in tv.lua. Details: [renderer-split.md](renderer-split.md).
- **Cleanups:** renderer factories have standalone stub-env construction tests; the JIT spy checks the `recursive=true` argument and the 15 function identities; the stale AUDIT-5 line claiming extraction remained was corrected. No new test methods: the suite remains **407 tests, OK (6 skipped)**.
- **Guards:** all 9 source modules load standalone and are ≤1,200 lines; tv.lua ≤2,400 (actual 2,283); 30-extra-locals loadfile passes; SPDX check OK (76 development files / 54 public); `git diff --check` clean.
- **Behaviour parity:** a 5-theme × 13-state snapshot matrix (65 captures; modern ASS text + retro `Canvas:text` records) is equal before and after the split after HH:MM normalisation. The old-ARM64 `jit.off` list is still the same 15 identities (10 tv.lua functions + 5 `Overlays.*`) with `recursive=true`.
- **Main-chunk locals headroom:** 79 extra top-level locals, unchanged.

## Source archive / licences

The hardware bundle and all third-party source inputs are unchanged from uiux16. Therefore uiux17 reuses the **identical source archive bytes** — filename `tern-tv-beta-20261218-uiux16-source.tar`, 281,842,225 B, sha256 `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` — under the original uiux16 filename, to be attached to the uiux17 release as well as uiux16 (release prepared; publication to be verified after push). Both uiux16 and uiux17 zips' `SOURCE.txt` point at `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar`, which keeps resolving after uiux17 becomes latest. The full variant keeps the same runtime licence texts and LIBRARIES.tsv (0 MISSING); the lean variant still ships no third-party GPL binaries.

## Device smoke (NGP45HT)

**Result: PASS** — 2026-12-18 22:55:18–22:56:18 CST (2026-12-19 UTC), NGP45HT, amber → modern, guovin_full, full build with hardware decode, final full sha256 `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b` (269 manifest files).

- **Install:** final full zip installed cleanly over the backed-up uiux16 lean state; manifest `269 OK / 0 other`; `Config.APP_VERSION = "2026.12.19"`, `Config.APP_BUILD = "uiux17"`; `src/tv.lua` 2,283 lines, `modernview.lua` 595, `retroview.lua` 737; `gate3a-mpv` present with runtime licence texts; state carried across and `auto_update=0` for determinism.
- **Boot:** `Tern TV 2026.12.19 (uiux17) start — ... channels=1584 rows=601 tabs=41 timeout=20 theme=amber`; `splash: duration=3000ms detail=on`; `[bench] startup: 400 ms since script load; render 40 ms`; launcher `TERN_HWDEC_BUNDLE=1`, `gptokeyb_bin=/roms/ports/PortMaster/gptokeyb`, `hwdec requested=1 bundle=1 -> rkmpp-copy`, `mode=hw`.
- **Screens (all inspected):** splash (amber, 3 s, real checks); amber retro list and line picker (`线路选择 — 安徽卫视`); Settings → 外观 cycles amber → green → mono → modern; modern list and line picker; playback; post-stop list. Screenshots `01_splash_amber.png` … `07_modern_list_after_stop.png`.
- **Playback:** `play 安徽卫视 line 1/5` → `playback-restart` → `play-to-loaded: 700 ms`; play info shows `H.264 硬解`; B stop → `stop-to-list: 40 ms`, `end-file reason=stop error=none`, same mpv PID.
- **Exit:** START → 退出 → `quit from menu`, `Exiting... (Quit)`, `mpv exit rc=0`; no tern/mpv/gptokeyb processes remain.
- **Health:** `lua_errors=0`, `gptokeyb_exited=0`, no xpcall traceback or bitmap failure lines.
- **Restore:** pre-smoke backup restored: five state hashes OK, `APP_BUILD=uiux16`, lean uiux16 manifest `831db204…`, `gate3a-absent`, 3,498 `src/tv.lua`, `ES=active`, brightness 204, no tern processes, route normal.
- **Evidence:** `verification/uiux17-device-20261219/` (git-ignored): `01–07-*.png`, `tern.log`, `launcher.log`, `play-excerpt.txt`, `03-smoke-final.txt`, `04-restore-final.txt`, `uiux17-evidence-final/`. The final zips were built from the same code before this final hash/status table was written (docs-only delta); they are `--verify`-checked and their final sizes and hashes are recorded above and in [release/tern-tv-beta-20261219-uiux17.release-notes.md](../release/tern-tv-beta-20261219-uiux17.release-notes.md); later release-doc edits are repository-only and do not change the zip bytes or hashes.

## Verification record

- Full suite: 407 tests, OK (6 skipped) on Windows; the tree was tested before the release build (including the renderer-factory construction tests and the JIT spy `recursive=true` guard).
- 65-state snapshot matrix (before vs after split): equal after HH:MM normalisation; `verification/tv-refactor-20261218/`.
- `tools/add_spdx_headers.py --check`: OK, 76 covered files.
- Release status: prepared for tag `uiux17`; publication, anonymous download links and the uiux17 GitHub Actions run are to be verified after push (no uiux17 CI run ID is claimed here).
