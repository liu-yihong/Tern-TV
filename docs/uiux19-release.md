# Tern TV uiux19 — About check stays in place (2026-12-21)

**Build:** `tern-tv-beta-20261221-uiux19` — `Tern TV 2026.12.21 (uiux19)`, `Config.APP_SEQ = 19`, `min_seq = 18`, supersedes uiux18. **Final build commit:** `8dca68c`; **target tag:** `uiux19`.
**Status: release prepared — awaiting publication (not yet published; no uiux19 CI run claimed).** The final artifacts are built in `release/` and verified locally. Publish as a draft for tag `uiux19`, upload the 7 assets with `tern-update.json` last (+2 auto source archives = 9), then `--draft=false --latest` and verify anonymous latest/download URLs/digests. uiux18 (published 2026-12-19T06:05:56Z) remains the latest published release until then.
**Feature reference:** [docs/selfupdate.md](selfupdate.md); design record: [APP-UPDATE-GUIDE.md](../APP-UPDATE-GUIDE.md); release body: [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md); notes: [release/tern-tv-beta-20261221-uiux19.release-notes.md](../release/tern-tv-beta-20261221-uiux19.release-notes.md); previous published release record: [docs/uiux18-release.md](uiux18-release.md).

## Release artifacts (final)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261221-uiux19-full.zip` | full build, **275 payload files**, with hardware-decode bundle + runtime licence texts | **27,645,858 B** | `133aab975042da7e594aa9bdbd289e3058e3bd8f4c75951167a8db9c98644125` |
| `tern-tv-beta-20261221-uiux19-lean.zip` | lean build, **105 payload files**, no `gate3a-mpv` | **3,795,478 B** | `d30f6e787ca61d822b3de3be6913c2fae4232ea9c2468dbd96231c9c83210d54` |
| `tern-update.json` | update metadata: schema 1, build `tern-tv-beta-20261221-uiux19`, seq 19, version 2026.12.21, label uiux19, min_seq 18, bundle_id `e02791f8e6bf`, tag-pinned uiux19 URLs, `published=2026-12-19T06:43:43Z` | **914 B** | `33b75f5cec28f5e180bc7d9eb38a0f081c2d6a7fd120c045f3eb3a4a4f0e6c09` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused source archive — identical uiux16 bytes under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` is **1,288 B**: it appends the uiux19 full, lean and `tern-update.json` lines to the historical entries while keeping old lines unchanged. Because both uiux18 and uiux19 metadata are named `tern-update.json`, that filename appears twice — `1b16e638…` is the uiux18 JSON, **`33b75f5c…` is the uiux19 JSON** (use the uiux19 line for this release). The two zip `.sha256` sidecars are 104 B each. The source archive keeps the old filename; no new-named source tar/sidecar or new library bundle exists (hardware bundle unchanged, `bundle_id=e02791f8e6bf`).

The final build verifies: `--verify` OK (275 full / 105 lean payload files), `--verify-update-json` OK for `tern-update.json`; final zips carry `VERSION` `build=tern-tv-beta-20261221-uiux19`, `seq=19`, `version=2026.12.21`, `label=uiux19`, `commit=8dca68c`. Payload grew from uiux18's 274/104 to 275/105 (uiux19 source/tests/docs changes and the About fix).

The release set is **9 assets: 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, the reused source archive, and `tern-update.json` (upload last while draft). `published` in `tern-update.json` (`2026-12-19T06:43:43Z`) is the build/generation time, not a publication claim.

## What changed vs uiux18

- **About A checks in place (UX fix):** in 关于, A (`c`/ENTER) keeps `state.about` set and no longer returns to the menu. The hint row starts `检查新版本：A` → `正在检查新版本…` → `已是最新版本 · uiux19` (no toast). An available result opens the same available dialog as 设置 → 维护; closing it returns to About with `有新版本 uiux19 · 按 A 查看`, and A reopens it without a second check. Ready/downloading/error dialogs close back to About (status `新版本已就绪 · 按 A 查看` / `正在下载新版本…` / the error text); an error shows its dialog, then leaves the message on the About status line. B still leaves About; footer remains `A 检查新版本   B 返回`. 设置 → 维护 and the download/restart/rollback service are unchanged from uiux18.
- **Version/seq:** `Config.APP_VERSION = 2026.12.21`, `APP_BUILD = uiux19`, `APP_SEQ = 19`; `min_seq` remains **18** (uiux18 was the first self-updating release). `tern-update.json` carries build `tern-tv-beta-20261221-uiux19`, seq 19, version 2026.12.21, label uiux19, min_seq 18, bundle_id `e02791f8e6bf`; `notes_zh` = `关于页按 A 检查新版本时，会在关于页显示检查结果，不再返回上一页。` and `有可用更新时沿用相同的下载、安装和重启流程。`.
- **Source/inputs:** the hardware bundle and third-party sources are unchanged; the old-name uiux16 source archive (`281,842,225 B`, sha256 `0fee7eee…30a3d2`) is reused. No new third-party component, runtime licence text or source-archive change. uiux19's own code changes are limited to the About-check UX (plus version bump/tests/docs).

## Verification record

- **Off-device:** `tests/run_tests.py`: **460 tests, OK (13 skipped on Windows)** — uiux18's 458 + 2 new About tests (`test_selfupdate_lua.py` **30**, `test_selfupdate_release.py` 23, 7 bash/unzip-gated). `tests/run_baseline.py`: 4 pass / 56 fail / 4 errors unchanged; 65-capture 5-theme × 13-state snapshot parity unchanged; `src/tv.lua` **2,378 lines** (cap 2,400), 10 source modules, 74 extra local headroom; SPDX check OK (81 covered files / 59 public); glyphs unchanged 938/938/6624. Final zips `--verify` OK; `--verify-update-json` OK; `release/SHA256SUMS` matches current artifacts (with the historical duplicate `tern-update.json` line noted above).
- **Device status — uiux19 not yet installed:** no uiux19 build has been run on the NGP45HT, and no uiux19 CI run is claimed (the build commit `8dca68c` is not yet pushed/published). The **planned uiux18→uiux19 in-app update rehearsal** is pending: on a uiux18 install let the 15 s auto-check or use 设置 → 维护 / About → A to detect `uiux19` (`seq=19`, `min_seq=18`, lean zip for the unchanged bundle); verify the About in-place hint/dialog flow, then download → `stage-app` → 立即重启/next start → `Tern TV 2026.12.21 (uiux19)`, and exercise trial/rollback plus a newer-seq rehearsal. The uiux18 device record below is history, not a uiux19 result.

## uiux18 published history (retained)

uiux18 (`Tern TV 2026.12.20`, build `tern-tv-beta-20261220-uiux18`, build commit `cb4ec27`, tag `uiux18` = `2dabf4e`) was **published 2026-12-19T06:05:56Z** as the latest release with **9 assets = 7 uploaded + 2 auto**; full 274 payload files / 27,632,145 B / sha256 `80b058a2…4b12a`, lean 104 / 3,781,777 B / `efa978ad…30bf`, `tern-update.json` 942 B / `1b16e638…2607`; anonymous latest/download URLs, `SHA256SUMS`, source HEAD and GitHub digests verified. Its CI: `uiux18` branch run 50452368192 and `main` run 50452366967 at `2dabf4e`; `main` run 50452923994 at `90116ba` (all green). Device: candidate `1ceacd98…` §12/exFAT/sandbox + candidate smoke PASS; **final** full (`80b058a2…`, 274 files, `commit=cb4ec27`) installed over candidate with manifest 274 OK, mode=hw, startup 420 ms / render 40 ms, `lua_errors=0`, real 15 s auto-check and manual 设置 → 维护 → 检查新版本 PASS (`已是最新版本 · uiux18`), state preserved. Still unexercised for uiux18: a newer-seq (`seq > 18`) download → stage-app → restart/rollback UI rehearsal, `stage-bundle`, trial rollback. Full record: [docs/uiux18-release.md](uiux18-release.md), [uiux18 release notes](../release/tern-tv-beta-20261220-uiux18.release-notes.md), `verification/in-app-update-20261219/` (git-ignored).

## How to update / rollback

1. **uiux17 and older (manual, once):** install a full or lean uiux18/uiux19 zip with `deploy/INSTALL.txt`; there is no self-update code before uiux18. Keep a previous zip and back up `/storage/roms/ports/tern-tv/` state.
2. **uiux18 → uiux19 (in-app, planned rehearsal):** once uiux19 is published, 设置 → 维护 → 检查新版本 or About → A should find `seq=19`; the lean zip is the app update for everyone (bundle unchanged). Restart or next start applies it; About/维护 and the dialogs return to About on the About path. This end-to-end run is still pending (above). Manual install of uiux19 over uiux18 also works.
3. **Full vs lean:** full keeps hardware decode and runtime licence texts; lean (about 3.8 MB) shows hardware decode 不可用. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip.
4. **Rollback:** manual = restore the backup / reinstall the previous zip and remove `ports/tern-tv/app/` if an update created it. In-app `回退到上一版本` uses an older usable slot when one exists. A failed new-build trial marks it bad and runs the previous copy.

## Limits (phase 3 deferred)

- Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no restart-free hot reload.
- First self-updating release was uiux18 (`min_seq = 18`); uiux19 is `seq = 19` with the same `min_seq`. Manual newer zip wins by `seq`; manual downgrade is removing `app/`.
- Update is GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Checks never interrupt playback; auto-check max once per 24 h.
