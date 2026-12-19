# Tern TV uiux20 — cross-version trial-resume/toast fix (2026-12-22)

**Build:** `tern-tv-beta-20261222-uiux20` — `Tern TV 2026.12.22 (uiux20)`, `Config.APP_SEQ = 20`, `min_seq = 18`, supersedes uiux19. **Final build commit:** `458fc35`; **target tag:** `uiux20`.
**Status: release prepared — awaiting publication (not yet published; no uiux20 CI run or uiux20 device verification claimed).** The final artifacts are built in `release/` and verified locally. Publish as a draft for tag `uiux20`: upload the 7 assets with `tern-update.json` last (+2 auto source archives = 9 assets), then `--draft=false --latest` and verify anonymous latest/download URLs/digests. uiux19 (published 2026-12-19T06:47:46Z) remains the latest published release until then.
**Feature reference:** [docs/selfupdate.md](selfupdate.md); design record: [APP-UPDATE-GUIDE.md](../APP-UPDATE-GUIDE.md); release body: [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md); notes: [release/tern-tv-beta-20261222-uiux20.release-notes.md](../release/tern-tv-beta-20261222-uiux20.release-notes.md); previous release record: [docs/uiux19-release.md](uiux19-release.md).

## Why this release: the real uiux18→uiux19 rehearsal finding

The real in-app update rehearsal on the NGP45HT (2026-12-19) passed its core path — uiux18 About A → available dialog → 下载并安装 → ready → 立即重启 → stub selected `app/a` uiux19, splash skipped, hwdec stayed on, list selection resumed; About A on uiux19 stayed on About and showed `正在检查新版本…` → `已是最新版本 · uiux19`; state was restored and uiux19 left installed. **One required check failed: the post-update toast `已更新到 Tern TV 2026.12.21 (uiux19)` and auto-resume did not happen.**

**Root cause:** `restart_now()` wrote `.selfupdate/resume_once` with `build=<current_build_id>` — i.e. the *old* full build id `tern-tv-beta-20261220-uiux18` — while uiux19's `on_started()` compared it to the *new* full build id `tern-tv-beta-20261221-uiux19` and only accepted an exact match. The marker was consumed silently after the trial was removed (the list selection still came via `resume.txt`). This affected any real version update, not only uiux18→uiux19.

**uiux20 fix:** `on_started()` records `trial_match = true` when it removes `app/trial` for the current full build id, and accepts `resume_once` when `build == current OR trial_match`. A freshly-trialled copy therefore honors the previous build's marker (old full id) and shows the update toast / auto-resume; a stray old marker without a matching `app/trial` is still ignored (the existing guard test still passes). The uiux19 About A in-place check is unchanged; maintenance/update/download/restart behaviour is unchanged. Evidence: `verification/uiux19-update-20261219/report.md` and `02-rehearsal.txt` (git-ignored).

## Release artifacts (final)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261222-uiux20-full.zip` | full build, **276 payload files**, with hardware-decode bundle + runtime licence texts | **27,658,679 B** | `f20673021a38a9080374dc9adb18d5d88395e2e77e85b3ef5b2f05bdcdddf546` |
| `tern-tv-beta-20261222-uiux20-lean.zip` | lean build, **106 payload files**, no `gate3a-mpv` | **3,808,290 B** | `d189bfc0741ffdf67307930083a4a8b8ba9b395ac893a26588403abe8efad19a` |
| `tern-update.json` | update metadata: schema 1, build `tern-tv-beta-20261222-uiux20`, seq 20, version 2026.12.22, label uiux20, min_seq 18, bundle_id `e02791f8e6bf`, tag-pinned uiux20 URLs, `published=2026-12-19T07:05:42Z` | **965 B** | `091dd0c65b4e724c3eb424de290e7f2dc7e9b01a48d0e2a9922ca530fdbec6fa` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused source archive — identical uiux16 bytes under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` is **1,579 B**, sha256 `c3e3643da6fd530aae50a287409416731883b8418a3f1acee2aeeaf08391ac1c`: it appends the uiux20 full/lean and `tern-update.json` lines to the historical entries while keeping all old lines and the old source line unchanged. The filename `tern-update.json` appears three times — `1b16e638…` uiux18, `33b75f5c…` uiux19, **`091dd0c6…` uiux20 (use this line for the current release)**. The two zip `.sha256` sidecars are 104 B each. The source archive keeps the old filename; no new-named source tar/sidecar or new library bundle exists (hardware bundle unchanged, `bundle_id=e02791f8e6bf`).

The final build verifies: `--verify` OK (276 full / 106 lean payload files), `--verify-update-json` OK; final zips carry `VERSION` `build=tern-tv-beta-20261222-uiux20`, `seq=20`, `version=2026.12.22`, `label=uiux20`, `commit=458fc35`. `notes_zh` in `tern-update.json`: `修复跨版本更新后未恢复上次列表选择、未显示已更新提示的问题。` / `关于页按 A 检查新版本时在本页显示结果；有可用更新时沿用相同的下载、安装和重启流程。`. `published` (`2026-12-19T07:05:42Z`) is the build/generation time, not a publication claim.

The release set is **9 assets: 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, the reused source archive, and `tern-update.json` (upload last while draft). **Not yet published; no anonymous latest/download or GitHub asset-digest verification is claimed yet; no uiux20 CI run is claimed.**

## What changed vs uiux19

- **Cross-version trial-resume/toast fix (new):** described above; `on_started` accepts a previous-build `resume_once` only when a matching `app/trial` was removed; stray old markers still ignored.
- **Kept from uiux19:** About A checks in place without leaving About (`正在检查新版本…` → `已是最新版本 · uiux20`, `有新版本 uiux20 · 按 A 查看`; available/ready/downloading/error dialogs return to About; B still leaves; footer `A 检查新版本   B 返回`); 设置 → 维护 behaviour unchanged.
- **Version/seq:** `Config.APP_VERSION = 2026.12.22`, `APP_BUILD = uiux20`, `APP_SEQ = 20`; `min_seq` stays **18**; build id `tern-tv-beta-20261222-uiux20`.
- **Source/inputs:** hardware bundle and third-party sources unchanged; old-name uiux16 source archive (`281,842,225 B`, sha256 `0fee7eee…30a3d2`) reused; no new third-party component, runtime licence text or source-archive change.

## Verification record

- **Off-device:** `tests/run_tests.py`: **461 tests, OK (13 skipped on Windows)** — uiux19's 460 + 1 new cross-version trial-resume test (`test_selfupdate_lua.py` **31**, `test_selfupdate_release.py` 23, 7 bash/unzip-gated). `tests/run_baseline.py`: 4 pass / 56 fail / 4 errors unchanged; 65-capture 5-theme × 13-state snapshot parity unchanged; `src/tv.lua` **2,378 lines** (cap 2,400), 10 source modules, 74 extra local headroom; SPDX check OK (81 covered files / 59 public); glyphs unchanged 938/938/6624. Final zips `--verify` OK; `--verify-update-json` OK; `release/SHA256SUMS` matches current artifacts (with the historical duplicate `tern-update.json` lines noted above).
- **Release/CI:** **release prepared — awaiting publication; not yet published.** No uiux20 CI run is claimed. uiux19 remains the latest published release: published 2026-12-19T06:47:46Z, tag `uiux19` = `8391504`, build commit `8dca68c`, 9 assets = 7 uploaded + 2 auto, anonymous latest/download URLs/hashes + GitHub digests verified, GitHub Actions `Tests` green at `8391504` (`uiux19` branch run 50456262144, `main` run 50456260150, both success 2026-12-19T06:47Z).
- **Device status — pending uiux19→uiux20 verification:** **no uiux20 build has been run on the NGP45HT yet; no uiux20 device verification is claimed here.** The uiux18→uiux19 rehearsal above is evidence for the finding/fix, not a uiux20 device result. Planned: update from installed uiux19 (or uiux18) via About A / 设置 → 维护 to `seq=20`; confirm the update toast `已更新到 Tern TV 2026.12.22 (uiux20)` and auto-resume, the About in-place check, then trial/rollback and a newer-seq rehearsal. These post-build docs edits are a follow-up commit; no CI run for them is claimed.

## uiux19 published history (retained)

uiux19 (`Tern TV 2026.12.21`, build `tern-tv-beta-20261221-uiux19`, build commit `8dca68c`, tag `uiux19` = `8391504`) was **published 2026-12-19T06:47:46Z** as the latest release with **9 assets = 7 uploaded + 2 auto**; full 275 payload files / 27,645,858 B / sha256 `133aab97…4125`, lean 105 / 3,795,478 B / `d30f6e78…1054`, `tern-update.json` 914 B / `33b75f5c…e6c09`, `SHA256SUMS` 1,288 B / `0e058987…5f53`; anonymous latest/download URLs, `SHA256SUMS`, source HEAD and GitHub digests verified; CI green at `8391504` (branch 50456262144, main 50456260150). Its real uiux18→uiux19 rehearsal: **CORE UPDATE PASS** (About A → available dialog → download → stage → 立即重启 → `app/a` uiux19, splash skipped, hwdec stayed on, list resumed; About A on uiux19 in place; state restored, uiux19 left installed) but **resume/toast FAIL** (old full build id) — fixed in uiux20, pending verification. Full record: [docs/uiux19-release.md](uiux19-release.md), [uiux19 release notes](../release/tern-tv-beta-20261221-uiux19.release-notes.md), `verification/uiux19-update-20261219/report.md` (git-ignored).

## How to update / rollback

1. **uiux17 and older (manual, once):** install a full or lean uiux18/uiux19/uiux20 zip with `deploy/INSTALL.txt`; there is no self-update code before uiux18. Back up `/storage/roms/ports/tern-tv/` state and keep a previous zip.
2. **uiux18 or uiux19 → uiux20 (in-app; device verification pending):** once uiux20 is published, 设置 → 维护 → 检查新版本 or About → A should find `seq=20`; the lean zip is the app update for everyone (bundle unchanged). Restart or next start applies it; confirm the update toast/auto-resume (the uiux20 fix) and About in-place check. The uiux19→uiux20 device run is still pending/not claimed here.
3. **Full vs lean:** full keeps hardware decode and runtime licence texts; lean (about 3.8 MB) shows hardware decode 不可用. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip.
4. **Rollback:** manual = restore the backup / reinstall the previous zip and remove `ports/tern-tv/app/` if an update created it. In-app `回退到上一版本` uses an older usable slot when one exists; a failed new-build trial marks it bad and runs the previous copy.

## Limits (phase 3 deferred)

- Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no restart-free hot reload.
- First self-updating release was uiux18 (`min_seq = 18`); uiux20 is `seq = 20` with the same `min_seq`. Manual newer zip wins by `seq`; manual downgrade is removing `app/`.
- Update is GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Checks never interrupt playback; auto-check max once per 24 h.
