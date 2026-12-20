# uiux35 — radio metadata junk guard (radio-mode acceptance follow-up) — release record (release prepared — awaiting publication)

**Status: release prepared — awaiting publication. Final artifacts are built in `release/` and verified locally; no uiux35 tag or GitHub release, published URL, CI run or device/UX validation is claimed yet.** **uiux34 remains the latest published release** — [uiux34](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux34): release **489738077**, PUBLISHED **2026-12-20T05:33:52Z**, tag/main `uiux34` = `bf35d68`, build commit `c770100`; CI green at `bf35d68` (uiux34 run 50586560481, main run 50586558605); 9 assets; **device validation Task-124 is PARTIAL — 23/23 audio loaded and the SomaFM UA fix passes, but 2 metadata junk values remain (`Dance Wave!`, `Unknown`) — fixed in uiux35; uiux35 retest pending.** uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Build:** `tern-tv-beta-20270106-uiux35` — `Tern TV 2027.01.06 (uiux35)`, `Config.APP_VERSION = 2027.01.06`, `APP_BUILD = uiux35`, `Config.APP_SEQ = 35`, **`min_seq` stays 18**, bundle `e02791f8e6bf`. **Final build commit:** **`064b1ac`**; **target tag:** `uiux35` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20270106-uiux35`, `seq=35`, `version=2027.01.06`, `label=uiux35`, `commit=064b1ac`. Manifest `created_utc` = `2026-12-20T05:55:27Z`. `tern-update.json` carries `published=2026-12-20T05:55:34Z` (build time; not a GitHub publication claim).

**User-facing notes (`notes_zh`, 3 lines — also used in available dialog, What's New and About Y):**

1. `电台页不再把“Unknown”或电台名当成曲目，只显示真实曲目。`
2. `修复部分 SomaFM 电台无法播放的问题，更新更稳定。`
3. `若更新时仍提示更新未完成，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md) (≤3 lines, ~≤30 chars, user impact, old-updater reassurance when relevant). `tern-update.json` carries exactly these three strings.

## What changed vs uiux34 — metadata junk guard for `title`/ICY values

- **Same junk guard for metadata values, not only `media-title`.** In `src/overlays.lua`, new `radio_meta_candidate(raw, station)` cleans and validates values from **`icy-title`, `StreamTitle` and `title`** before they are shown. It rejects: empty values; the full station name or its base name (station label before ` · `, case-insensitive); generic `Unknown`/`N/A`/`none`/`undefined`; URLs (`scheme://` or `//`); media-extension names; and values containing `?`, `#`, `=`, `&`. Real ICY titles (e.g. `Nick Drake - Fly`) still pass.
- **`media-title` fallback still requires a clean `Artist - Title`.** It runs through the same candidate guard and is accepted only when it contains `' - '`; otherwise the radio screen shows **`等待曲目信息…`** + **`电台直播`**. This closes the uiux34 gap where mpv `title` metadata (`Dance Wave!`, `Unknown`) was returned before the old filter.
- **Tests:** `tests/test_radio_mode_ui.py` remains 21 tests; added metadata junk loop (`Unknown`, `N/A`, `REPLAY NEWS 中文`, `replaynewszh-128.mp3`, URL) and a station-specific `Dance Wave!` (base-name) case; existing clean-`Artist - Title`, ICY/title/StreamTitle, retro `Unknown` and TV-unchanged coverage retained. Version-expectation tests updated for uiux35.

## uiux34 device validation — PARTIAL (Task-124; fixed in uiux35)

**Evidence `verification/uiux34-update-20261220/report.md` (git-ignored). Overall PARTIAL — update/list PASS; SomaFM UA fix PASS; 23/23 entries loaded audio; actions/TV regression PASS; metadata 20/21 waiting + RP-AAC320 real ICY, but 2 junk titles remain; state restored; uiux34 left in app/a.**

- **Update PASS (clean uiux33 app/b → uiux34 app/a):** available → ready → 立即重启; app/a uiux34 seq34 commit `c770100`; What's New `已更新到 Tern TV 2027.01.05 (uiux34)` 3 notes + marker; About Y; update.json 969 B `d71bad85…`; app/a/WHATS_NEW.json 969 B same; no app.zip; SOURCE uiux34 full; state restored.
- **SomaFM UA fix PASS:** `soma-groove-mp3` (`custom_ua=true`; user-agent `TernTV/1.0`; ice1 200; 230 ms) and `soma-pls` (`custom_ua=true`; 4-mirror redirect; 1080 ms) both loaded and showed the full radio screen — previously HTTP 403. Updated `radio-acceptance.m3u` 6,793 B / `5a2520f5…` present; source list 23 channels / 9 groups; list wording PASS.
- **23/23 audio loaded:** all 23 entries loaded audio; 22 clean on the first matrix pass; `asiafm-hd` was flaky on first try (stalls/EOF → fail dialog at t10) and PASSED on retry 2 after reconnect (upstream intermittent, not an app regression). `rp-aac320` real ICY `Nick Drake - Fly`.
- **Metadata — PARTIAL FAIL (2 junk values):** 20 of 21 radio screens showed `等待曲目信息…` + `电台直播` (no URL/filename); `rp-aac320` showed real ICY. **`dancewave-ogg` still showed `Dance Wave!`** and **`lazaradio-ogg` still showed `Unknown`** — both arrived as mpv `title` metadata, which bypassed the uiux34 media-title-only filter. → fixed in uiux35 by `radio_meta_candidate()`.
- **Controls/TV regression PASS:** SELECT `电台信息` 3 rows only; A pause/resume; B; Y favourite; VOLUME 70→75→70; guovin_full TV list restores `A 播放`/`N 线路`; CCTV-1 normal video; final state restored (dos386, volume 70, iptv4_2 source, watch 3590 s; app/a uiux34, app/b uiux33, base uiux18; update.json/WHATS_NEW 969 B). **No full uiux34 radio-mode PASS; uiux34 remains historical PARTIAL; uiux35 retest pending.**

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20270106-uiux35-full.zip` | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,485,823 B** | `544ec747025ddb374dbfd2976f701816e2c4aea76c2409f5b2553ae54c34d21b` |
| `tern-tv-beta-20270106-uiux35-lean.zip` | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,635,556 B** | `44ea20366bc66278b752b679139efdb7e8d6bbe296328e6269d69d5d827139e8` |
| `tern-update.json` | update metadata | **964 B** | `facf320d26550b5ce4ecea1521e418ba2c7cbccc31a1dee75818ff955967aeb7` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**236 full / 66 lean payload files**); full zip **238** / lean zip **68** entries including `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T05:55:27Z`; `VERSION` `commit=064b1ac`. Both zips have **no `docs/` entries**; `README.md` **4,772 B** and `INSTALL.txt` **3,476 B / 56 lines** are the shipped short pages. Payload counts are the same as uiux31–uiux34 (236 / 66).
- `tern-update.json`: schema 1, seq **35**, version **2027.01.06**, label **uiux35**, min_seq **18**, `published=2026-12-20T05:55:34Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned target URLs under `https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/…`; `notes_zh` = the three lines above. **`--verify-update-json` OK** (`build tern-tv-beta-20270106-uiux35 seq 35`).
- **`SHA256SUMS` now 5,944 B, sha256 `6bd1d1e29b56356bc5aa43d67175fe947632e82b022c95e6bbff4573f7b2a739`**: **61 lines**; all old lines kept; appends uiux35 full / lean / `tern-update.json`. **`tern-update.json` appears eighteen times:** the historical uiux18–uiux34 lines are kept and the new last line ends `facf320d`. Hash lines were checked locally against the files in `release/` (the 17 historical `tern-update.json` lines point at their old versions; the new line matches the 964 B file).
- Sidecars are 104 B each: full sidecar sha256 `3266e32a90cc44255d8976ddc878847343a798ad02fbf1aefc24eb04a126e840`; lean sidecar sha256 `1e03f3e321d7b8983003025ad70ba153cc9475c1598e62ec8555ff2f4926a26d`. **Reused source archive** unchanged uiux16 bytes: 281,842,225 B / `0fee7eee…a3d2`; hardware bundle unchanged (`bundle_id e02791f8e6bf`).
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 5,944 B, reused old-name source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target links (not live yet): [tag `uiux35`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35) · [full zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-tv-beta-20270106-uiux35-full.zip) · [lean zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-tv-beta-20270106-uiux35-lean.zip) · [update JSON](https://github.com/liu-yihong/Tern-TV/releases/download/uiux35/tern-update.json).

## Verification

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally (~169 s); `tests/test_radio_mode_ui.py` 21 tests (updated junk/station-base metadata cases); version-expectation tests updated for uiux35.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` **2,400** lines; glyphs **975 / 975 / 6587** (unique 6588; `曲` promoted in uiux33). No new third-party component, licence, hardware bundle or source archive change; no corpus data change in uiux35 (`radio-acceptance.m3u` 6,793 B / `5a2520f5…`; JSON 16,818 B / `2465ff8e…` unchanged).
- Final zips `--verify` OK (236 full / 66 lean payload files) and `--verify-update-json` OK; VERSION `commit=064b1ac`; `SHA256SUMS` 5,944 B / `6bd1d1e2…a739`; 0 `docs/` entries; README 4,772 B, INSTALL 56 lines.
- **No uiux35 tag, GitHub release, published URL, CI run, anonymous-URL/digest check or device/UX validation is claimed yet.** uiux34 latest-published facts/hashes unchanged (release 489738077; 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`; 9 assets) but its radio device result is **PARTIAL Task-124**; uiux33 previous historical PARTIAL; uiux32 previous ALL PASS; uiux31 historical PARTIAL. No CI run for these post-release docs edits is claimed.

## Publication checklist (pending)

1. Create tag `uiux35` at the release commit (`064b1ac` final build commit) and a **draft** GitHub release; title **`Tern TV beta 2027-01-06 — uiux35: radio metadata junk guard (full + lean)`**; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip (27,485,823 B, `544ec747…d21b`), full `.sha256` (104 B), lean zip (3,635,556 B, `44ea2036…39e8`), lean `.sha256` (104 B), `SHA256SUMS` (5,944 B, `6bd1d1e2…a739`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (964 B, `facf320d…aeb7`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux35 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 35/label uiux35/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device/UX retest plan — pending (no uiux35 PASS claimed)

1. **Update:** real uiux34 app/a → uiux35 app/b via fixed updater; What's New 3 notes/marker; About Y; state restore. Evidence `verification/uiux35-radio-20261220/` or later dated dir (git-ignored).
2. **Metadata:** `dancewave-ogg` and `lazaradio-ogg` must show `等待曲目信息…` + `电台直播` (not `Dance Wave!`/`Unknown`); no junk metadata titles; `rp-aac320` real ICY still shows `Artist - Title`; 20 other screens waiting; modern + retro all 5 themes.
3. **Regression:** 23 entries / 9 groups; SomaFM MP3/PLS still PASS with UA; 23/23 audio (asiafm-hd reconnect); list/controls/`电台信息`/pause/volume/favourite/B; TV regression; final state restore. **Plan only — no uiux35 device result is claimed.**

## Limits / history

- **uiux34 is the latest published release** (release 489738077; PUBLISHED 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`; 9 assets; tag moves recorded in its record) but **device validation Task-124 is PARTIAL** (23/23 audio loaded; SomaFM UA PASS; 2 metadata junk values `Dance Wave!`/`Unknown` — fixed in uiux35). uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS.
- **No uiux35 tag/release/published URL/CI/device/UX claim.** `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied; docs/fixtures repo-only; README/INSTALL are short shipped pages and must not receive release logs; docs are repo-only. **AUDIT-8 / audit8-evidence / audit8-ui-evidence.png are untracked (other workstream), not part of this record.**
- Radio mode docs: [radio-mode.md](radio-mode.md) (source convention, screen, metadata junk guard + clean Artist - Title fallback, UA, hints, cards, list wording, limits); [radio-acceptance.md](radio-acceptance.md) (23-entry corpus, updated hashes/UA, uiux33/uiux34 results, uiux35 retest pending); [uiux34-release.md](uiux34-release.md) (PUBLISHED, historical PARTIAL); [uiux33-release.md](uiux33-release.md); [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md); [audit7-remediation.md](audit7-remediation.md); [release/README.md](../release/README.md).
