# Tern TV beta 2027-01-06 — uiux35: radio metadata junk guard (full + lean)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally; **no uiux35 tag, GitHub release, published URL, CI run or device/UX validation is claimed yet.** **uiux34 remains the latest published release** — [uiux34](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux34): release **489738077**, PUBLISHED **2026-12-20T05:33:52Z**, tag/main `uiux34` = `bf35d68`, build commit `c770100`; CI green at `bf35d68` (uiux34 run 50586560481, main run 50586558605); **device validation Task-124 is PARTIAL — 23/23 audio loaded and the SomaFM UA fix passes, but 2 metadata junk values remain (`Dance Wave!`, `Unknown`) — fixed in uiux35; uiux35 retest pending.** uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Build:** `uiux35` — `Tern TV 2027.01.06 (uiux35)`; `Config.APP_SEQ = 35`; `min_seq` stays 18; build id `tern-tv-beta-20270106-uiux35`; **final build commit `064b1ac`**; target tag `uiux35` not created yet; bundle `e02791f8e6bf`; manifest `created_utc` `2026-12-20T05:55:27Z`; `tern-update.json` `published=2026-12-20T05:55:34Z` (build time). Feature docs: [radio-mode.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · [radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) · [uiux35 release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux35-release.md) · [uiux34 record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux34-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台页不再把“Unknown”或电台名当成曲目，只显示真实曲目。`
2. `修复部分 SomaFM 电台无法播放的问题，更新更稳定。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, with an old-updater reassurance. `tern-update.json` will carry exactly these three strings.

## What's fixed in uiux35

- **Metadata `title` / `StreamTitle` / `icy-title` now get the same junk guard as `media-title`.** In `src/overlays.lua`, new `radio_meta_candidate(raw, station)` rejects: empty values, the full station name or its base name (the station label before ` · `, case-insensitive), generic `Unknown`/`N/A`/`none`/`undefined`, URLs, media-extension names, and values with `?`, `#`, `=`, `&`. Real ICY titles (e.g. `Nick Drake - Fly`) still show.
- **`media-title` fallback still requires a clean `Artist - Title`** (same candidate guard plus `' - '`); otherwise the radio screen shows **`等待曲目信息…`** + **`电台直播`**. This closes the two remaining device junk cases: `dancewave-ogg` (`Dance Wave!`) and `lazaradio-ogg` (`Unknown`) came from mpv `title` metadata, not media-title.
- **Tests:** `tests/test_radio_mode_ui.py` 21 tests — added metadata junk loop (`Unknown`, `N/A`, `REPLAY NEWS 中文`, `replaynewszh-128.mp3`, URL) and station-specific `Dance Wave!` case; existing clean fallback/ICY/retro/TV-unchanged coverage retained; uiux35 version expectations updated.

## uiux34 device validation — PARTIAL (Task-124; fixed in uiux35)

**Evidence `verification/uiux34-update-20261220/report.md` (git-ignored).** Update PASS (uiux33→uiux34; app/a uiux34 seq34 `c770100`; What's New 3 notes; update.json 969 B; no app.zip; state restored), list/source PASS, **SomaFM UA fix PASS** (`soma-groove-mp3`: `custom_ua=true`, `TernTV/1.0`, 230 ms; `soma-pls`: `custom_ua=true`, mirror redirect, 1080 ms — both now load and show the radio screen), **23/23 entries loaded audio** (22 clean first pass; `asiafm-hd` flaky, PASS on retry 2 after reconnect — upstream intermittent), controls/TV regression PASS (SELECT `电台信息` 3 rows; pause/resume; B; Y; VOLUME 70→75→70; guovin_full `A 播放`/`N 线路`; CCTV-1 normal video), final state restored. **Metadata: 20/21 screens showed `等待曲目信息…` + `电台直播`, rp-aac320 real ICY `Nick Drake - Fly`, BUT `dancewave-ogg` showed `Dance Wave!` and `lazaradio-ogg` showed `Unknown`** — both from mpv `title` metadata bypassing the uiux34 media-title-only filter. → fixed in uiux35; uiux34 remains historical PARTIAL; uiux35 retest pending.

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20270106-uiux35-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-tv-beta-20270106-uiux35-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,485,823 B** | `544ec747025ddb374dbfd2976f701816e2c4aea76c2409f5b2553ae54c34d21b` |
| [`tern-tv-beta-20270106-uiux35-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-tv-beta-20270106-uiux35-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,635,556 B** | `44ea20366bc66278b752b679139efdb7e8d6bbe296328e6269d69d5d827139e8` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-update.json) | update metadata | **964 B** | `facf320d26550b5ce4ecea1521e418ba2c7cbccc31a1dee75818ff955967aeb7` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips **`--verify` OK (236 full / 66 lean payload files)**; full zip **238** / lean zip **68** entries including `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T05:55:27Z`; `VERSION` `commit=064b1ac`; **0 `docs/` entries**; `README.md` 4,772 B and `INSTALL.txt` 3,476 B / 56 lines ship.
- `tern-update.json`: schema 1, seq 35, version 2027.01.06, label uiux35, min_seq 18, `published=2026-12-20T05:55:34Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned uiux35 URLs; notes exact 3 lines. **`--verify-update-json` OK.**
- **`SHA256SUMS` now 5,944 B, sha256 `6bd1d1e29b56356bc5aa43d67175fe947632e82b022c95e6bbff4573f7b2a739`**: **61 lines**; all old lines kept; appends uiux35 full / lean / `tern-update.json`; **`tern-update.json` appears eighteen times** (17 historical uiux18–uiux34 lines plus the new line ending `facf320d`).
- Sidecars 104 B each: full sidecar sha256 `3266e32a90cc44255d8976ddc878847343a798ad02fbf1aefc24eb04a126e840`; lean sidecar sha256 `1e03f3e321d7b8983003025ad70ba153cc9475c1598e62ec8555ff2f4926a26d`. **Reused source archive** unchanged uiux16 bytes (281,842,225 B / `0fee7eee…a3d2`); hardware bundle unchanged (`bundle_id e02791f8e6bf`).
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 5,944 B, reused old-name source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target tag: `https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35` (**not live yet**).

## Verification

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally; radio UI tests 21 updated; version-expectation tests updated for uiux35.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588). No new third-party component, licence, hardware bundle or source archive change; no corpus data change in uiux35.
- **No uiux35 tag, GitHub release, published URL, CI run, anonymous-URL/digest check or device/UX validation is claimed yet.** uiux34 latest-published facts/hashes unchanged (release 489738077; 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605; 9 assets) but its radio device result is **PARTIAL Task-124**; uiux33 previous historical PARTIAL; uiux32 previous ALL PASS; uiux31 historical PARTIAL. No CI run for these post-release docs edits is claimed.

## Publication checklist (pending)

1. Create tag `uiux35` at the release commit (`064b1ac` final build commit) and a **draft** GitHub release; title **`Tern TV beta 2027-01-06 — uiux35: radio metadata junk guard (full + lean)`**; paste this description.
2. Upload the 7 assets: full zip (27,485,823 B, `544ec747…d21b`), full `.sha256` (104 B), lean zip (3,635,556 B, `44ea2036…39e8`), lean `.sha256` (104 B), `SHA256SUMS` (5,944 B, `6bd1d1e2…a739`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (964 B, `facf320d…aeb7`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux35 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 35/label uiux35/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device / UX retest plan — pending; no uiux35 PASS claimed

1. **Update:** real uiux34 → uiux35 via the fixed updater; What's New 3 notes/marker; About Y; state restore. Evidence `verification/uiux35-radio-20261220/` or later dated dir (git-ignored).
2. **Metadata:** `dancewave-ogg` and `lazaradio-ogg` must show `等待曲目信息…` + `电台直播` (no `Dance Wave!`/`Unknown`); real ICY (`rp-aac320`) still shows `Artist - Title`; other waiting screens unchanged; modern + retro all 5 themes.
3. **Regression:** 23 entries / 9 groups; SomaFM MP3/PLS still PASS with UA; 23/23 audio (asiafm-hd reconnect); controls/cards/list wording/TV regression/state restore. **Plan only — no uiux35 device result is claimed.**

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. Radio mode is filename-convention only; no logo/art pipeline; no new playlist adapters; no recording/seek; metadata depends on stream ICY/title; docs/fixtures repo-only. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **AUDIT-8/audit8-evidence/audit8-ui-evidence.png are untracked (other workstream), not part of this record.** **uiux34 is the latest published release** (release 489738077; 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; 9 assets; CI green at `bf35d68`; **device PARTIAL Task-124 — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35**); uiux33 previous published (historical PARTIAL Task-120 — fixed in uiux34); uiux32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS. Previous release: [docs/uiux34-release.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux34-release.md). Prepared notes: [release/tern-tv-beta-20270106-uiux35.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270106-uiux35.release-notes.md).
