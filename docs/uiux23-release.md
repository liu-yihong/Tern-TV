# uiux23 — battery and SOURCE display fixes release record (prepared awaiting publication)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally. **No uiux23 tag or GitHub release, published URL, CI run or device verification is claimed yet.** uiux22 (published 2026-12-19T16:47:05Z; release 489262205; tag `uiux22` = `84237a0`; build commit `b5d5eeb`) remains the latest published release. Its real uiux21→uiux22 device validation recorded **update PASS; 6 PASS / 2 FAIL** (battery row missing; SOURCE still `Variant: lean`) — both FAILs are fixed in uiux23 ([docs/uiux22-release.md](uiux22-release.md)). **uiux23 device verification is pending; no device PASS is claimed.**

**Build:** `tern-tv-beta-20261225-uiux23` — `Tern TV 2026.12.25 (uiux23)`, `Config.APP_SEQ = 23`, `min_seq` stays 18, version `2026.12.25`, label `uiux23`, bundle `e02791f8e6bf`. **Final build commit:** `45d7970`; **target tag:** `uiux23` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20261225-uiux23`, `seq=23`, `version=2026.12.25`, `label=uiux23`, `commit=45d7970`. Hardware bundle and old-name uiux16 source archive are unchanged.

## Final artifacts

| Asset | Payload | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261225-uiux23-full.zip` | 290 payload files | **27,737,640 B** | `43161e493205109687de1b125f30200be18ce15fbe2e6540b6c6f1705cb08220` |
| `tern-tv-beta-20261225-uiux23-lean.zip` | 120 payload files | **3,887,230 B** | `58aad802267a2f41b3e9e4a27f78d0d9e9d29f0f86b73a243c03f286f7f1f7d7` |
| `tern-update.json` | metadata | **897 B** | `51b1eba6bc2f2f768aad4fa374754e0493458086afb20f5ec565c14f4c0c15bf` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips: `--verify` OK (290 full / 120 lean payload files); `tern-update.json`: `--verify-update-json` OK. Full zip 292 / lean zip 122 entries including `manifest.json` + `manifest.sha256`; manifest created `2026-12-19T17:02:58Z`; VERSION commit `45d7970`.
- `tern-update.json`: schema 1, seq 23, version 2026.12.25, label uiux23, min_seq 18, `published=2026-12-19T17:03:04Z` (build time), `bundle_id=e02791f8e6bf`, tag-pinned uiux23 URLs; `notes_zh` = `修复系统页电量行缺失、完整版 SOURCE.txt 仍显示 lean 的问题；完善关于页与设置页的显示修复。` / `升级到 uiux23。`.
- `release/SHA256SUMS` now **2,452 B, sha256 `916b215cfecc94738969120bcd293684fd22fd77bc20754cf6d304336248a293`**: 25 lines; all old lines kept; appends uiux23 full/lean/`tern-update.json`. **`tern-update.json` appears six times:** uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, uiux22 `3df7e05e…`, **uiux23 `51b1eba6…` current**. Previous attached copies were 997 B (uiux18), 1,288 B (uiux19), 1,579 B (uiux20), 1,870 B (uiux21), 2,161 B (uiux22); old duplicate `tern-update.json` lines mismatch the overwritten local JSON as expected; new uiux23 lines hash-match locally.
- Two zip `.sha256` sidecars are 104 B each: full sidecar sha256 `e031c47e9cc6365e03398d887333570e529378f278eba11835a0f6c254f55726`; lean sidecar sha256 `ce585e5e4004d0230afa6e207ce4a1b616ba8fc5d93f425e9166eddff66e7c70`.
- Release set: **9 assets = 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 2,452 B, reused old-name source archive, and `tern-update.json` uploaded last while draft. Source archive is the identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id e02791f8e6bf`).

## Fix list

1. **Battery row (uiux22 device FAIL) — fixed:** `bootinfo` reads each `/sys/class/power_supply/*` node's `capacity`/`status` only when that node's `type` is `Battery` (new per-node shell command); the legacy index-aligned fallback is kept for hosts/simulations without per-node data. On the NGP45HT the `Battery` node has capacity 95 / status Discharging while `ac`/`usb` have type lines but no capacity files; uiux22's type-indexed glob read only 1 capacity line and dropped the row. Test expects `95% · 未充电`.
2. **SOURCE still `Variant: lean` on full installs (uiux22 device FAIL) — fixed:** `About.license_text` runtime fallback — if the slot's `SOURCE.txt` says `Variant: lean` while the edition is full and `$HOME/SOURCE.txt` says `Variant: full`, show that full-edition HOME copy. This also fixes existing uiux22 devices after the uiux23 update (the staging updater may predate the copy fix); `selfupdate.sh`'s full-copy on stage-app is retained for future updates.

**uiux22 device validation context (2026-12-19):** real uiux21 (app/a) → uiux22 (app/b) update PASS (3,875,652 B; app/b seq22 commit `b5d5eeb`; toast `已更新到 Tern TV 2026.12.24 (uiux22)` captured; state restored). **6 PASS / 2 FAIL** — PASS: player `mpv` prefix single + `FFmpeg`/`LuaJIT` prefixes; session uptime `本次 17 秒` (not 55 h); appearance 11 rows no overlap in mono; LICENSE word-wrap GNU GPL; diagnostics short message/toast + not counted as source (10 before/after); credits scroll 100 DOWNs 8.0 s + 20 extra 2.38 s, no runaway. FAIL: battery row missing; SOURCE `Variant: lean`. Evidence: `verification/uiux22-update-20261219/report.md` and `uiux22-update-evidence/` (git-ignored). Both FAILs fixed here.

## Verification

- **510 tests, OK (13 skipped on Windows)** = same count as uiux22; tests updated in `test_uiux21_about.py` (battery `95% · 未充电` per-node read, SOURCE runtime fallback, uiux23 version), `test_selfupdate_lua.py`/`test_selfupdate_release.py` (uiux23 version); full suite passed.
- 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400); SPDX **96 covered / 74 public** (`tools/add_spdx_headers.py --check` OK); glyph atlases **974/974/6588**; `requirements-dev.txt` `segno==1.6.6` (dev/build only); `tests/run_baseline.py` unchanged (4/56/4).
- **No uiux23 device verification, CI run, publication, anonymous-URL/digest check or GitHub asset-digest check is claimed yet.** The 65-capture snapshot matrix is not claimed unchanged for uiux23. No new uiux23 device run yet; the two failure causes and PASS/FAIL evidence are in `verification/uiux22-update-20261219/report.md`.

## Publication verification (pending)

1. Create tag `uiux23` at the release commit and a **draft** GitHub release; title `Tern TV beta 2026-12-25 — uiux23: battery and SOURCE display fixes (full + lean)`; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (2,452 B), reused old-name source archive, and **`tern-update.json` last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux23 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON build/seq/label/bundle match; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device validation plan (pending; not claimed)

On NGP45HT with state backup + five state-hash restore: (a) uiux22→uiux23 in-app update via About A: available dialog → download 3,887,230 B (sha `58aad802…f7d7`) → ready → 立即重启 → next slot / seq 23 / commit `45d7970`; update restart skips splash; expected toast `已更新到 Tern TV 2026.12.25 (uiux23)`; trial/resume consumed; no fallback; list resumes; state restored; About latest in place; (b) the two fixes: battery row `95% · 未充电` single state (no concatenation), SOURCE viewer `Variant: full` on full install after this lean-app update (runtime fallback; check `SOURCE-app-*.txt`), plus the six uiux22 PASS checks; (c) About four tabs/QR/LICENSE/SOURCE/replay, mute chord/OSD/badge/single unmute, boot animation/sounds, quit dialog/watch time/goodbye; ES active, brightness restored. Planned evidence path: `verification/uiux23-update-20261219/` (git-ignored). **Plan only — no uiux23 device PASS is claimed.**

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux22 published history, its real uiux21→uiux22 update PASS and 6 PASS / 2 FAIL device record remain in [docs/uiux22-release.md](uiux22-release.md); the two FAILs are fixed here. uiux21/20/19/18 history and hashes remain in their release notes and `release/SHA256SUMS`. Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261225-uiux23.release-notes.md](../release/tern-tv-beta-20261225-uiux23.release-notes.md); prepared state: [release/README.md](../release/README.md) and [README.md](../README.md).
