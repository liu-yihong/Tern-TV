# uiux35 — radio metadata junk guard (radio-mode acceptance follow-up) — release record (pre-build)

**Status: uiux35 pre-build — not yet built or published; no uiux35 zips, hashes, tag, CI run or device/UX validation exists yet.** **uiux34 is the latest published release** — [uiux34](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux34): release **489738077**, PUBLISHED **2026-12-20T05:33:52Z**, tag/main `uiux34` = `bf35d68`, build commit `c770100`; CI green at `bf35d68` (uiux34 run 50586560481, main run 50586558605); 9 assets; **device validation Task-124 is PARTIAL — 23/23 audio loaded and the SomaFM UA fix passes, but 2 metadata junk values remain (`Dance Wave!`, `Unknown`) — fixed in uiux35; uiux35 retest pending.** uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Target:** `Tern TV 2027.01.06 (uiux35)` — `Config.APP_VERSION = 2027.01.06`, `APP_BUILD = uiux35`, `Config.APP_SEQ = 35`, **`min_seq` stays 18**, build id **`tern-tv-beta-20270106-uiux35`**. Config bump is in the working tree; final build commit/tag `uiux35` are not created yet. **No uiux35 hashes/tag/CI/device claim.** Feature docs: [radio-mode.md](radio-mode.md); acceptance corpus: [radio-acceptance.md](radio-acceptance.md); tests: `tests/test_radio_mode_ui.py` 21 (updated metadata junk loop + station-specific Dance Wave case). **Tests:** **695 tests, OK (22 skipped on Windows)** — full suite verified locally; **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs **975/975/6587** (unique 6588).

**User-facing notes (`notes_zh`, 3 lines — prepared):**

1. `电台页不再把“Unknown”或电台名当成曲目，只显示真实曲目。`
2. `修复部分 SomaFM 电台无法播放的问题，更新更稳定。`
3. `若更新时仍提示更新未完成，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md) (≤3 lines, ~≤30 chars, what the user notices/does, old-updater reassurance when relevant).

## What changed vs uiux34 — metadata junk guard for `title`/ICY values

- **Same junk guard for metadata values, not only `media-title`.** In `src/overlays.lua`, new `radio_meta_candidate(raw, station)` cleans and validates values from **`icy-title`, `StreamTitle` and `title`** before they are shown. It rejects: empty values; the full station name or its base name (station label before ` · `, case-insensitive); generic `Unknown`/`N/A`/`none`/`undefined`; URLs (`scheme://` or `//`); media-extension names; and values containing `?`, `#`, `=`, `&`. Real ICY titles (e.g. `Nick Drake - Fly`) still pass.
- **`media-title` fallback still requires a clean `Artist - Title`.** It runs through the same candidate guard and is accepted only when it contains `' - '`; otherwise the radio screen shows **`等待曲目信息…`** + **`电台直播`**. This closes the uiux34 gap where mpv `title` metadata (`Dance Wave!`, `Unknown`) was returned before the old filter.
- **Tests:** `tests/test_radio_mode_ui.py` remains 21 tests; added metadata junk loop (`Unknown`, `N/A`, `REPLAY NEWS 中文`, `replaynewszh-128.mp3`, URL) and a station-specific `Dance Wave!` (base-name) case; existing clean-`Artist - Title`, ICY/title/StreamTitle, retro `Unknown` and TV-unchanged coverage retained. Version-expectation tests updated for uiux35.

## uiux34 device validation — PARTIAL (Task-124; fixed in uiux35)

**Evidence `verification/uiux34-update-20261220/report.md` (git-ignored). Overall PARTIAL — update/list PASS; SomaFM UA fix PASS; 23/23 entries loaded audio; actions/TV regression PASS; metadata 20/21 waiting + RP-AAC320 real ICY, but 2 junk titles remain; state restored; uiux34 left in app/a.**

- **Update PASS (clean uiux33 app/b → uiux34 app/a):** available → ready → 立即重启; app/a uiux34 seq34 commit `c770100`; What's New `已更新到 Tern TV 2027.01.05 (uiux34)` 3 notes + marker; About Y; update.json 969 B `d71bad85…`; app/a/WHATS_NEW.json 969 B same; no app.zip; SOURCE uiux34 full; state restored.
- **SomaFM UA fix PASS:** `soma-groove-mp3` (custom_ua=true; user-agent `TernTV/1.0`; ice1 200) and `soma-pls` (custom_ua=true; 4-mirror redirect; 1080 ms) both loaded and showed the full radio screen — previously HTTP 403. Updated `radio-acceptance.m3u` 6,793 B / `5a2520f5…` (2 UA overrides) present; source list 23 channels / 9 groups; list wording PASS.
- **23/23 audio loaded:** all 23 entries loaded audio; 22 clean on the first matrix pass; `asiafm-hd` was flaky on first try (stalls/EOF → fail dialog at t10) and PASSED on retry 2 after reconnect (upstream intermittent, not an app regression). `rp-aac320` real ICY `Nick Drake - Fly`.
- **Metadata — PARTIAL FAIL (2 junk values):** 20 of 21 radio screens showed `等待曲目信息…` + `电台直播` (no URL/filename); `rp-aac320` showed real ICY. **`dancewave-ogg` still showed `Dance Wave!`** and **`lazaradio-ogg` still showed `Unknown`** — both arrived as mpv `title` metadata, which bypassed the uiux34 media-title-only filter. → fixed in uiux35 by `radio_meta_candidate()`.
- **Controls/TV regression PASS:** SELECT `电台信息` 3 rows only; A pause/resume; B; Y favourite; VOLUME 70→75→70; guovin_full TV list restores `A 播放`/`N 线路`; CCTV-1 normal video; final state restored (dos386, volume 70, iptv4_2 source, watch 3590 s; app/a uiux34, app/b uiux33, base uiux18; update.json/WHATS_NEW 969 B). **No full uiux34 radio-mode PASS; uiux34 remains historical PARTIAL; uiux35 retest pending.**

## Tests / verification (uiux35)

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally; `tests/test_radio_mode_ui.py` 21 tests (updated junk/station-base metadata cases); version-expectation tests updated for uiux35.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588; `曲` promoted in uiux33). No new third-party component/licence/hardware bundle/source archive; no corpus data change in uiux35 (`radio-acceptance.m3u` 6,793 B / `5a2520f5…`; JSON 16,818 B / `2465ff8e…` unchanged).

## Device/UX retest plan — pending (no uiux35 PASS claimed)

1. **Update:** real uiux34 app/a → uiux35 app/b via fixed updater; What's New 3 notes/marker; About Y; state restore. Evidence `verification/uiux35-radio-20261220/` or later dated dir (git-ignored).
2. **Metadata:** `dancewave-ogg` and `lazaradio-ogg` must show `等待曲目信息…` + `电台直播` (not `Dance Wave!`/`Unknown`); no junk metadata titles; `rp-aac320` real ICY still shows `Artist - Title`; 20 other screens waiting; modern + retro all 5 themes.
3. **Regression:** 23 entries / 9 groups; SomaFM MP3/PLS still PASS with UA; 23/23 audio (asiafm-hd reconnect); list/controls/`电台信息`/pause/volume/favourite/B; TV regression; final state restore. **Plan only — no uiux35 device result is claimed.**

## Limits / history

- **uiux34 is the latest published release** (release 489738077; PUBLISHED 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`; 9 assets; tag moves recorded in its record) but **device validation Task-124 is PARTIAL** (23/23 audio loaded; SomaFM UA PASS; 2 metadata junk values `Dance Wave!`/`Unknown` — fixed in uiux35). uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS.
- **No uiux35 hashes/tag/release/published URL/CI/device/UX claim.** `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied; docs/fixtures repo-only; README/INSTALL are short shipped pages and must not receive release logs; docs are repo-only. **AUDIT-8 / audit8-evidence / audit8-ui-evidence.png are untracked (other workstream), not part of this record.**
- Radio mode docs: [radio-mode.md](radio-mode.md) (source convention, screen, metadata junk guard + clean Artist - Title fallback, UA, hints, cards, list wording, limits); [radio-acceptance.md](radio-acceptance.md) (23-entry corpus, updated hashes/UA, uiux33/uiux34 results, uiux35 retest pending); [uiux34-release.md](uiux34-release.md) (PUBLISHED, historical PARTIAL); [uiux33-release.md](uiux33-release.md); [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md); [audit7-remediation.md](audit7-remediation.md); [release/README.md](../release/README.md).
