# uiux22 — device-defect fixes release record (prepared awaiting publication)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally. **No uiux22 tag or GitHub release, published URL, CI run or device validation is claimed yet.** uiux21 (published 2026-12-19T08:18:01Z; release 488903738; tag `uiux21` = `a9a75e6`; build commit `37dde08`) remains the latest published release; its real uiux20→uiux21 update/feature smoke PASS and open defects remain the historical record ([docs/uiux21-release.md](uiux21-release.md)).

**Build:** `tern-tv-beta-20261224-uiux22` — `Tern TV 2026.12.24 (uiux22)`, `Config.APP_SEQ = 22`, `min_seq` stays 18, version `2026.12.24`, label `uiux22`, bundle `e02791f8e6bf`. **Final build commit:** `b5d5eeb`; **target tag:** `uiux22` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20261224-uiux22`, `seq=22`, `version=2026.12.24`, `label=uiux22`, `commit=b5d5eeb`. Hardware bundle and uiux16 source archive are unchanged. **Real uiux22 device validation is pending** (see the plan below).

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
- **No uiux22 device verification, CI run, publication, anonymous-URL/digest check or GitHub asset-digest check is claimed yet.** The 65-capture snapshot matrix is not claimed unchanged for uiux22. Device defect source: `verification/uiux21-update-20261219/report.md`; battery/power facts: `verification/launch-about-mute-20261219/report.md`; no new uiux22 device run.

## Publish checklist (do not mark published until verified)

1. Create tag `uiux22` at the release commit and a **draft** GitHub release; title `Tern TV beta 2026-12-24 — uiux22: About/settings defect fixes (full + lean)`; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (2,161 B), reused old-name source archive, and **`tern-update.json` last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux22 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON build/seq/label/bundle match; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device validation plan (pending; not claimed)

On NGP45HT with state backup + five state-hash restore: (a) uiux21→uiux22 in-app update via About A: available dialog → download 3,875,652 B (sha `384aa409…1834`) → ready → 立即重启 → next slot / seq 22 / commit `b5d5eeb`; update restart skips splash; toast `已更新到 Tern TV 2026.12.24 (uiux22)` expected; trial/resume consumed; no fallback; list resumes; state restored; About latest in place; (b) regressions: diagnostics exclusion + short toast, battery `type=Battery`, player prefix, appearance no overlap (y=326), LICENSE wrap, SOURCE under 完整版, session uptime, credits scroll lag; (c) About four tabs/QR/LICENSE/SOURCE/replay, mute chord/OSD/badge/single unmute, boot animation/sounds, quit dialog/watch time/goodbye; ES active, brightness restored. Planned evidence path: `verification/uiux22-update-20261219/` (git-ignored). **Plan only — no uiux22 device PASS is claimed.**

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux21 published history, real uiux20→uiux21 update PASS and known uiux21 defects remain in [docs/uiux21-release.md](uiux21-release.md) (all eight fixed in uiux22); uiux20/19/18 history and hashes remain in their release notes and `release/SHA256SUMS`. Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261224-uiux22.release-notes.md](../release/tern-tv-beta-20261224-uiux22.release-notes.md); prepared state: [release/README.md](../release/README.md) and [README.md](../README.md).
