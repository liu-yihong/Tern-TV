# uiux23 — battery and SOURCE display fixes release record (PUBLISHED 2026-12-19T17:06:27Z)

**Status: PUBLISHED 2026-12-19T17:06:27Z** — release 489277089; tag `uiux23` = `8f28200`; build commit `45d7970`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto. Anonymous latest/download URLs for full/lean/update returned 200 with matching SHA-256; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests and JSON seq 23/label/bundle match. GitHub Actions `Tests` green at `8f28200`: uiux23 branch run [50515080450](https://github.com/liu-yihong/Tern-TV/actions/runs/50515080450), main run [50515078438](https://github.com/liu-yihong/Tern-TV/actions/runs/50515078438) (both success, 2026-12-19T17:06Z). **uiux23 device validation PASS (2026-12-19): real uiux22→uiux23 update PASS; battery/SOURCE fixes PASS; all spot regressions PASS.** uiux22 is the previous published release (published 2026-12-19T16:47:05Z; release 489262205; tag `uiux22` = `84237a0`; build commit `b5d5eeb`); its real uiux21→uiux22 device validation recorded update PASS; 6 PASS / 2 FAIL (battery row missing; SOURCE still Variant: lean) — both fixed and verified in uiux23 device PASS.

**Build:** `tern-tv-beta-20261225-uiux23` — `Tern TV 2026.12.25 (uiux23)`, `Config.APP_SEQ = 23`, `min_seq` stays 18, version `2026.12.25`, label `uiux23`, bundle `e02791f8e6bf`. **Final build commit:** `45d7970`; **tag:** `uiux23` = `8f28200` (published 2026-12-19T17:06:27Z). `VERSION` in both zips: `build=tern-tv-beta-20261225-uiux23`, `seq=23`, `version=2026.12.25`, `label=uiux23`, `commit=45d7970`. Hardware bundle and old-name uiux16 source archive are unchanged.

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
- **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `8f28200` (uiux23 run 50515080450, main run 50515078438; both success 2026-12-19T17:06Z). **uiux23 device validation PASS (2026-12-19): real uiux22→uiux23 update PASS; battery/SOURCE fixes PASS; all spot regressions PASS.** The 65-capture snapshot matrix is not claimed unchanged for uiux23. uiux23 device validation PASS (2026-12-19): update PASS; battery/SOURCE fixes PASS; spot regressions PASS; the two failure causes and PASS/FAIL evidence are in `verification/uiux22-update-20261219/report.md`.

## Publication verification (completed)

- Published 2026-12-19T17:06:27Z: release 489277089; tag `uiux23` = `8f28200`; build commit `45d7970`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto; `tern-update.json` last.
- Anonymous latest/download URLs (full/lean/update) HTTP 200 + SHA match; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests + JSON match (see Verification).
- CI green at `8f28200`: uiux23 run 50515080450, main run 50515078438 (both success 2026-12-19T17:06Z).
- These post-release docs edits are a follow-up commit; no CI run for them is claimed.
- **Device validation PASS (2026-12-19): real uiux22→uiux23 update PASS; battery 91% · 未充电 PASS; SOURCE Variant: full PASS; all spot regressions PASS (record below).**

## Device validation record — update PASS; battery/SOURCE FAIL fixes PASS; all spot regressions PASS (2026-12-19)

**Real uiux22 (app/b) → uiux23 (app/a) update PASS via About A:** available `uiux23` (3,887,230 B; `update.json` 897 B / `51b1eba6…`; `app.zip` `58aad802…`) → ready → 立即重启; `resume_once` old `tern-tv-beta-20261224-uiux22` + `list`; `quit 75` → stub app/b rc75 → `app/a` uiux23 seq23 commit `45d7970`; update restart skipped boot animation/splash; toast `已更新到 Tern TV 2026.12.25 (uiux23)` captured; list resumed 经典剧场 row1 笑傲江湖; trial/resume consumed; no fallback; `lua_errors=0`, `hw_fallback=0`, `gptokeyb_exited=0`; startup 290 ms / render 90 ms. Final state: app/a uiux23 newest, app/b uiux22, base uiux18 remain; original mono state restored exactly; ES active; brightness 204.

**Previously failed defects — both PASS:** **battery** `电量 91% · 未充电` single value from the Battery node (diagnostics `电量: 91% · 未充电`; ac/usb lack capacity files; no concatenation) and **SOURCE** viewer `Variant: full` (About 完整版; app/a SOURCE full copied from GAMEDIR by uiux22's stage-app; viewer runtime fallback retained).

**Spot regressions all PASS:** player `mpv v0.42.0-UNKNOWN` single prefix + `FFmpeg a3fb65c · LuaJIT 2.1.1795877850`; uptime `本次 22 秒`; appearance 11 rows + description below, no overlap; diagnostics short message + not counted as source (10 before/after; 8,791 B; deleted); LICENSE clean 1,715 lines; credits scroll 100 DOWNs 8.0 s + 20 extra 2.39 s, no runaway; About A latest in place (`已是最新版本 · uiux23`). Evidence: `verification/uiux23-update-20261219/report.md`, `01-protect.txt`, `02-update.txt`, `03-fixes.txt`, `04-cleanup.txt`, `uiux23-update-evidence/` (git-ignored). uiux22's 6 PASS / 2 FAIL record remains history; both FAILs are fixed and verified in uiux23.

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux22 published history, its real uiux21→uiux22 update PASS and 6 PASS / 2 FAIL device record remain in [docs/uiux22-release.md](uiux22-release.md); the two FAILs are fixed here. uiux21/20/19/18 history and hashes remain in their release notes and `release/SHA256SUMS`. Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261225-uiux23.release-notes.md](../release/tern-tv-beta-20261225-uiux23.release-notes.md); prepared state: [release/README.md](../release/README.md) and [README.md](../README.md).