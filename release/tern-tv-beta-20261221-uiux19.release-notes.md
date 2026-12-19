# Tern TV beta 2026-12-21 — uiux19: About check stays in place (full + lean)

**Build:** `uiux19` (`Tern TV 2026.12.21 (uiux19)`), supersedes uiux18. `Config.APP_SEQ = 19`; `min_seq` stays 18 (uiux18 was the first self-updating release). Final build commit `8dca68c`; target tag `uiux19`.

**Status: release prepared — awaiting publication (not yet published; no uiux19 CI run claimed).** The artifacts below are built and verified locally. Publish as a **draft** release for tag `uiux19`: upload the 7 assets — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (1,288 B), the reused old-name source archive, and **`tern-update.json` last** — plus GitHub's 2 auto-generated source archives = **9 assets**. Then `gh release edit uiux19 --draft=false --latest` and verify anonymous `releases/latest/download/…` URLs, hashes and GitHub asset digests. uiux18 remains the latest published release until then. `uiux19` is **not yet device-tested**; the uiux18→uiux19 in-app update rehearsal is planned after publication.

## Downloads (tag-pinned)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20261221-uiux19-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-full.zip) | full build, **275 payload files**, with hardware-decode bundle + runtime licence texts | **27,645,858 B** | `133aab975042da7e594aa9bdbd289e3058e3bd8f4c75951167a8db9c98644125` |
| [`tern-tv-beta-20261221-uiux19-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-lean.zip) | lean build, **105 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,795,478 B** | `d30f6e787ca61d822b3de3be6913c2fae4232ea9c2468dbd96231c9c83210d54` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-update.json) | update metadata: schema 1, seq 19, min_seq 18, tag-pinned uiux19 URLs, `bundle_id=e02791f8e6bf` | **914 B** | `33b75f5cec28f5e180bc7d9eb38a0f081c2d6a7fd120c045f3eb3a4a4f0e6c09` |
| [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261218-uiux16-source.tar) | companion source archive — identical uiux16 bytes reused under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

[`SHA256SUMS`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/SHA256SUMS) (1,288 B) and the two zip `.sha256` sidecars ([full](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-full.zip.sha256), [lean](https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-lean.zip.sha256)) (104 B each) are attached as well. `SHA256SUMS` appends the uiux19 full/lean lines and the uiux19 `tern-update.json` line to the historical entries, so the filename `tern-update.json` appears twice: `1b16e638…` is the uiux18 metadata, **`33b75f5c…` is the uiux19 metadata** (use the uiux19 line for this release). The old lines and old source line are unchanged.

The source archive is the unchanged uiux16 archive bytes, reused under its original filename and attached to the uiux19 release as well as uiux16/uiux17/uiux18; there is no new-named source tar or source sidecar. The shared `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar` URL referenced by the zips' `SOURCE.txt` keeps resolving. The hardware bundle is unchanged (`bundle_id e02791f8e6bf` = first 12 hex of sha256 of the shipped, filtered `gate3a-mpv/SHA256SUMS`).

**Base:** `uiux18` (`Tern TV 2026.12.20`, published 2026-12-19T06:05:56Z) + the uiux17 renderer split + uiux16 AUDIT-5 remediation; hardware bundle, runtime licence texts and third-party source inputs are unchanged. Hardware decode remains opt-in and default OFF. Repository records: [`docs/uiux19-release.md`](../docs/uiux19-release.md), [`docs/selfupdate.md`](../docs/selfupdate.md), [`docs/uiux18-release.md`](../docs/uiux18-release.md) (uiux18 history).

## What changed vs uiux18

- **About check stays in place (UX fix):** in 关于, A (`c`/ENTER) no longer leaves About. The hint row starts `检查新版本：A` → `正在检查新版本…` → `已是最新版本 · uiux19` when current (no toast). If an update is available it opens the same available dialog as 设置 → 维护; closing it returns to About with `有新版本 uiux19 · 按 A 查看`, and A reopens it without a second check. Ready/downloading/error dialogs close back to About; errors show their dialog then leave the message on the About status line. B still leaves About; the footer still offers `A 检查新版本   B 返回`. Only About changed — 设置 → 维护 and the update/download/restart/rollback service are unchanged from uiux18.
- **Version/seq:** `Config.APP_VERSION = 2026.12.21`, `APP_BUILD = uiux19`, `APP_SEQ = 19`; `min_seq` stays 18. `VERSION` in both zips: `build=tern-tv-beta-20261221-uiux19`, `seq=19`, `version=2026.12.21`, `label=uiux19`, `commit=8dca68c`.
- **Update metadata:** `tern-update.json` — `build=tern-tv-beta-20261221-uiux19`, `seq=19`, `version=2026.12.21`, `label=uiux19`, `min_seq=18`, `bundle_id=e02791f8e6bf`, `published=2026-12-19T06:43:43Z` (build/generation time; not a publication claim), tag-pinned uiux19 URLs. `notes_zh`: `关于页按 A 检查新版本时，会在关于页显示检查结果，不再返回上一页。` / `有可用更新时沿用相同的下载、安装和重启流程。`.
- **Verification:** **460 tests, OK (13 skipped on Windows)** — prior 458 + 2 new About tests (`test_selfupdate_lua.py` **30**, `test_selfupdate_release.py` 23); full suite passed. `src/tv.lua` **2,378 lines** (cap 2,400), 10 source modules, 74 extra local headroom; baseline 4/56/4, 65-capture snapshot parity unchanged; SPDX 81 covered / 59 public; glyphs unchanged 938/938/6624. Final zips are `--verify` OK (275 full / 105 lean payload files), `tern-update.json` is `--verify-update-json` OK, and the local `release/SHA256SUMS` entries match (except the intentionally retained historical `tern-update.json` line, as noted above).

## Device status / planned uiux18→uiux19 rehearsal

No uiux19 build has been installed on the NGP45HT yet. **Planned after publication:** on a uiux18 install, allow the 15 s auto-check or use 设置 → 维护 / About → A to detect `uiux19` (`seq=19`, `min_seq=18`, lean zip for the unchanged bundle), confirm the About in-place check and the same available dialog, then download → stage-app → 立即重启 (or next start), verify `Tern TV 2026.12.21 (uiux19)`, and exercise trial/rollback plus a newer-seq rehearsal. uiux18's own release record and its candidate §12/sandbox + final-install/real-latest-check evidence remain in [docs/uiux18-release.md](../docs/uiux18-release.md) and [uiux18 release notes](tern-tv-beta-20261220-uiux18.release-notes.md) — they are not uiux19 results.

## Updating from uiux17 (manual, once) / from uiux18 (in-app)

- **uiux17 and older:** still need one manual full/lean zip install of uiux18 or uiux19 (no self-update code before uiux18); see `deploy/INSTALL.txt`. After installing uiux19, About shows `程序: base · uiux19`.
- **uiux18:** self-update is built in. Once uiux19 is published, 设置 → 维护 → 检查新版本 or About → A should find `seq=19`; the lean zip is the app update for all editions (the hardware bundle is unchanged), then restart/next start. The actual in-app rehearsal is still pending as noted above.
- **Manual install uiux19:** full or lean zip over `/storage/roms`; back up `ports/tern-tv/` state and keep a previous zip. Full keeps hardware decode/licence texts; lean is about 3.8 MB and shows hardware decode 不可用. Manual rollback: restore the backup/reinstall uiux18 or uiux17 and remove `ports/tern-tv/app/` if an update created it.

## Limits (phase 3 deferred)

- Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no restart-free hot reload.
- First self-updating release was uiux18 (`min_seq=18`); uiux19 is `seq=19` with the same `min_seq`. A manual newer zip wins by `seq`; manual downgrade is removing `app/`.
- Update is GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Checks never interrupt playback; auto-check max once per 24 h.
