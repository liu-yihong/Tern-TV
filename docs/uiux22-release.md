# uiux22 — device-defect fixes release record (PUBLISHED 2026-12-19T16:47:05Z)

**Status: PUBLISHED 2026-12-19T16:47:05Z** — release 489262205; tag `uiux22` = `84237a0`; build commit `b5d5eeb`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto. Anonymous latest/download URLs for full/lean/update returned 200 with matching SHA-256; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests and JSON seq 22/label/bundle match. GitHub Actions `Tests` green at `84237a0`: uiux22 branch run [50513069458](https://github.com/liu-yihong/Tern-TV/actions/runs/50513069458), main run [50513068558](https://github.com/liu-yihong/Tern-TV/actions/runs/50513068558) (both success, 2026-12-19T16:47Z). **Device validation (2026-12-19): real uiux21→uiux22 update PASS; defect fixes 6 PASS / 2 FAIL (battery row missing; SOURCE still `Variant: lean`) — both FAILs fixed and verified in uiux23 device PASS (PUBLISHED 2026-12-19T17:06:27Z).** uiux21 is the previous published release; its real uiux20→uiux21 update/feature smoke PASS and open defects remain the historical record ([docs/uiux21-release.md](uiux21-release.md)).

**Build:** `tern-tv-beta-20261224-uiux22` — `Tern TV 2026.12.24 (uiux22)`, `Config.APP_SEQ = 22`, `min_seq` stays 18, version `2026.12.24`, label `uiux22`, bundle `e02791f8e6bf`. **Final build commit:** `b5d5eeb`; **tag:** `uiux22` = `84237a0` (published 2026-12-19T16:47:05Z). `VERSION` in both zips: `build=tern-tv-beta-20261224-uiux22`, `seq=22`, `version=2026.12.24`, `label=uiux22`, `commit=b5d5eeb`. Hardware bundle and uiux16 source archive are unchanged. **Device validation (2026-12-19): real uiux21→uiux22 update PASS; defect fixes 6 PASS / 2 FAIL — both FAILs fixed and verified in uiux23 device PASS (PUBLISHED 2026-12-19T17:06:27Z) (see the record below).**

## Final artifacts

| Asset | Payload | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261224-uiux22-full.zip` | 289 payload files | **27,726,062 B** | `e83445ad3783378f56ac2dfba69786ebec4c39c426ae37978b8b053799525b11` |
| `tern-tv-beta-20261224-uiux22-lean.zip` | 119 payload files | **3,875,652 B** | `384aa40990c836b392982d997102e3c8fc372cb1592e904b5e5eeba344451834` |
| `tern-update.json` | metadata | **990 B** | `3df7e05e8865e54d5be6af624436fc0558a1318fe7f14a2fc81d0d7d5d6d4ad5` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips: `--verify` OK (289 full / 119 lean payload files); `tern-update.json`: `--verify-update-json` OK. Full zip 291 / lean zip 121 entries including `manifest.json` + `manifest.sha256`; manifest created `2026-12-19T16:43:28Z`; VERSION commit `b5d5eeb`.
- `tern-update.json`: schema 1, seq 22, version 2026.12.24, label uiux22, min_seq 18, `published=2026-12-19T16:43:35Z` (build time), `bundle_id=e02791f8e6bf`, tag-pinned uiux22 URLs; `notes_zh` = `修复关于页致谢滚到底部卡顿、外观设置重叠，以及系统页电量/播放器/运行时长、诊断导出计入节目源、许可证换行和完整版 SOURCE 等问题。` / `提升设置与关于页的稳定性与可读性。`.
- `release/SHA256SUMS` now **2,161 B, sha256 `765c83adb664524dab3c9cd141d1cf8f43dcec87fcf94e316a305996cf82b349`**: 22 lines; all old lines kept; appends uiux22 full/lean/`tern-update.json`. **`tern-update.json` appears five times:** uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, **uiux22 `3df7e05e…` current**. Older copies attached to those releases were 997 B (uiux18), 1,288 B (uiux19), 1,579 B (uiux20), 1,870 B (uiux21); old duplicate `tern-update.json` lines mismatch the overwritten local JSON as expected. New uiux22 lines hash-match locally.
- Two zip `.sha256` sidecars are 104 B each: full sidecar sha256 `930203b75462f98f7864296c4cd17287cb6755c5c9a89d3fc441f3c1d3f7dabf`; lean sidecar sha256 `49f3d13244bc43bb6ba2a4afd8017f4ee553eea938709fac2e7309c347b42aaa`.
- Release set: **9 assets = 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 2,161 B, reused old-name source archive, and `tern-update.json` uploaded last while draft. Source archive is the identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id e02791f8e6bf`).

## Fix list (uiux21 device defects + follow-ups)

1. **Diagnostics source:** `tern-diagnostics-*.txt` is excluded from `list_sources` (`testapi.list_sources` exposed); boot no longer shows 11 vs About 10; file cleaned up after test. Diagnostics message/toast use the short filename while the log keeps the full path — no truncated toast.
2. **Battery:** About System battery row filters `type=Battery` instead of concatenating all supplies (`100% · Charging?Full?Charging`).
3. **Player prefix:** About System player row no longer shows `mpv mpv v0.42.0-UNKNOWN`; mpv/FFmpeg prefix normalized.
4. **Settings→外观 overlap:** retro uses 24 px row pitch when >10 rows; modern caps the `U.list` window to fit above the divider; regression test asserts exactly one text at y=326 and description visible (commit `d5c1a9f`).
5. **LICENSE wrap:** word-wrap keeps indented `GNU GENERAL PUBLIC LICENSE` lines from splitting mid-word at narrow width.
6. **SOURCE under lean app stage on full installs:** `selfupdate.sh` stage-app copies the full-edition `SOURCE.txt` from `GAMEDIR` on full installs that use a lean app zip; SOURCE no longer says `Variant lean` while About shows 完整版.
7. **Diagnostics toast:** short message/toast; full path retained in log (same fix as #1).
8. **Uptime label:** session uptime subtracts `Util.BOOT_UPTIME_MS`; `运行: 本次 …` is session uptime, not system uptime labelled `本次`.

**Also in uiux22:** About credits lag fix (commit `8361bc9`) — `About.info` cached once per About visit; scroll clamped to last page; no-op UP/DOWN no longer redraws; only 系统/致谢 scroll. Appearance overlap (commit `d5c1a9f`) covered in #4. Committed reference mockups (commit `0c3ccf6`): `launch-about-mute/` 48 files (2.3 MB; PNG/GIF/MP4/OGG/prototypes/README), SPDX headers, relative paths; `LAUNCH-ABOUT-MUTE.md` is the design guide; reference only, **not shipped**.

## Verification

- **510 tests, OK (13 skipped on Windows)** = same count as uiux21; regression assertions updated in `test_uiux21_about.py` (battery/session uptime/player prefix/diagnostics exclusion/short toast/credits cache/scroll clamp/LICENSE wrap/SOURCE copy), `test_audit3.py` (11-row appearance: one text at y=326), `test_selfupdate_lua.py`/`test_selfupdate_release.py` (uiux22 version); full suite passed.
- 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400); SPDX **96 covered / 74 public** (`tools/add_spdx_headers.py --check` OK); glyph atlases **974/974/6588**; `requirements-dev.txt` `segno==1.6.6` (dev/build only); `tests/run_baseline.py` unchanged (4/56/4).
- **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `84237a0` (uiux22 run 50513069458, main run 50513068558; both success 2026-12-19T16:47Z). **Device validation (2026-12-19): real uiux21→uiux22 update PASS; defect fixes 6 PASS / 2 FAIL (battery row missing; SOURCE still `Variant: lean`) — both FAILs fixed and verified in uiux23 device PASS (PUBLISHED 2026-12-19T17:06:27Z).** The 65-capture snapshot matrix is not claimed unchanged for uiux22. Device defect source: `verification/uiux21-update-20261219/report.md`; battery/power facts: `verification/launch-about-mute-20261219/report.md`; no new uiux22 device run.

## Publication verification (completed)

- Published 2026-12-19T16:47:05Z: release 489262205; tag `uiux22` = `84237a0`; build commit `b5d5eeb`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto; `tern-update.json` last.
- Anonymous latest/download URLs (full/lean/update) HTTP 200 + SHA match; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests + JSON match (see Verification).
- CI green at `84237a0`: uiux22 run 50513069458, main run 50513068558 (both success 2026-12-19T16:47Z).
- These post-release docs edits are a follow-up commit; no CI run for them is claimed.
- **Device validation (2026-12-19): real uiux21→uiux22 update PASS; defect fixes 6 PASS / 2 FAIL (battery row missing; SOURCE `Variant: lean`) — both fixed and verified in uiux23 device PASS (PUBLISHED 2026-12-19T17:06:27Z) (record below).**

## Device validation record — update PASS; defect fixes 6 PASS / 2 FAIL (2026-12-19)

**Real uiux21 (app/a) → uiux22 (app/b) update PASS via About A:** available `uiux22` (3,875,652 B; `update.json` 990 B / `3df7e05e…`; `app.zip` `384aa409…`) → ready → 立即重启; `resume_once` carried old `tern-tv-beta-20261223-uiux21` + `list`; `quit 75` → stub app/a rc75 → `app/b` uiux22 seq22 commit `b5d5eeb`; update restart skipped boot animation/splash; toast `已更新到 Tern TV 2026.12.24 (uiux22)` captured; list resumed 经典剧场 row1 笑傲江湖; trial/resume consumed; no fallback; `lua_errors=0`, `hw_fallback=0`, `gptokeyb_exited=0`; final state app/b uiux22 newest/running, app/a uiux21, base uiux18; original state restored exactly; ES active; brightness 204.

**6 PASS:** (1) player `mpv` prefix single (`mpv v0.42.0-UNKNOWN`) and component `FFmpeg a3fb65c · LuaJIT 2.1.1795877850`; (2) session uptime `本次 17 秒` (not system uptime 55 h); (3) appearance 11 rows no overlap in mono, description below; (4) LICENSE word-wrap shows `GNU GENERAL PUBLIC LICENSE` intact (1,715 lines); (5) diagnostics short message/toast and diagnostics not counted as a source (10 before/after; file cleaned up); (6) credits scroll: 100 fast DOWNs in 8.0 s, 20 extra DOWNs in 2.38 s, no runaway. **2 FAIL:** (1) **battery row missing entirely** — uiux22's type-indexed glob read only 1 capacity line while `types` has 3 (`Battery` capacity 95 / status Discharging; `ac`/`usb` have type lines but no capacity files); (2) **SOURCE still `Variant: lean`** — staging was done by running uiux21's updater which lacks uiux22's copy code; `app/b/SOURCE.txt` lean while About shows 完整版. **Both FAILs fixed and verified in uiux23 device PASS (PUBLISHED 2026-12-19T17:06:27Z):** per-node `type=Battery` read in `bootinfo` (legacy fallback kept; test expects `95% · 未充电`) and `About.license_text` runtime fallback to full-edition `HOME/SOURCE.txt` when the slot says `Variant: lean` (also fixes existing uiux22 devices after the uiux23 update); `selfupdate.sh` full-copy on stage-app retained.

Evidence: `verification/uiux22-update-20261219/report.md`, `01-protect.txt`, `02-update.txt`, `03-fixes-a.txt`, `04-fixes-b.txt`, `05-system-bottom.txt`, `uiux22-update-evidence/` (git-ignored).

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux21 published history, real uiux20→uiux21 update PASS and known uiux21 defects remain in [docs/uiux21-release.md](uiux21-release.md) (all eight fixed in uiux22); uiux20/19/18 history and hashes remain in their release notes and `release/SHA256SUMS`. Design guide: [LAUNCH-ABOUT-MUTE.md](../reports/LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261224-uiux22.release-notes.md](../release/tern-tv-beta-20261224-uiux22.release-notes.md); published artifacts and status: [release/README.md](../release/README.md) and [README.md](../README.md).