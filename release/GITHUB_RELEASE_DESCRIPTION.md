# Tern TV beta 2027-01-06 — uiux35: radio metadata junk guard (full + lean)

**Status: uiux35 pre-build — not yet built or published.** No uiux35 zips, hashes, tag, GitHub release, CI run or device/UX validation exist yet. **uiux34 is the latest published release** — [uiux34](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux34): release **489738077**, PUBLISHED **2026-12-20T05:33:52Z**, tag/main `uiux34` = `bf35d68`, build commit `c770100`; CI green at `bf35d68` (uiux34 run 50586560481, main run 50586558605); **device validation Task-124 is PARTIAL — 23/23 audio loaded and the SomaFM UA fix passes, but 2 metadata junk values remain (`Dance Wave!`, `Unknown`) — fixed in uiux35; uiux35 retest pending.** uiux33 previous published (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Build (target):** `uiux35` — `Tern TV 2027.01.06 (uiux35)`; `Config.APP_SEQ = 35`; `min_seq` stays 18; build id `tern-tv-beta-20270106-uiux35`; final build commit/tag `uiux35` not created yet. Feature docs: [radio-mode.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · [radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) · [uiux35 release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux35-release.md) · [uiux34 record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux34-release.md).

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

## Verification (uiux35 pre-build)

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally; radio UI tests 21 updated; version-expectation tests updated for uiux35.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588). No new third-party component, licence, hardware bundle or source archive change; no corpus data change in uiux35.
- **No uiux35 hashes/tag/CI/device/UX claim yet.** uiux34 latest-published facts/hashes unchanged (release 489738077; 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605; 9 assets) but its radio device result is **PARTIAL Task-124**; uiux33 previous historical PARTIAL; uiux32 previous ALL PASS; uiux31 historical PARTIAL. No CI run for these post-release docs edits is claimed.

## Device / UX retest plan — pending; no uiux35 PASS claimed

1. **Update:** real uiux34 → uiux35 via the fixed updater; What's New 3 notes/marker; About Y; state restore. Evidence `verification/uiux35-radio-20261220/` or later dated dir (git-ignored).
2. **Metadata:** `dancewave-ogg` and `lazaradio-ogg` must show `等待曲目信息…` + `电台直播` (no `Dance Wave!`/`Unknown`); real ICY (`rp-aac320`) still shows `Artist - Title`; other waiting screens unchanged; modern + retro all 5 themes.
3. **Regression:** 23 entries / 9 groups; SomaFM MP3/PLS still PASS with UA; 23/23 audio (asiafm-hd reconnect); controls/cards/list wording/TV regression/state restore. **Plan only — no uiux35 device result is claimed.**

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. Radio mode is filename-convention only; no logo/art pipeline; no new playlist adapters; no recording/seek; metadata depends on stream ICY/title; docs/fixtures repo-only. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **AUDIT-8/audit8-evidence/audit8-ui-evidence.png are untracked (other workstream), not part of this record.** **uiux34 is the latest published release** (release 489738077; 2026-12-20T05:33:52Z; tag/main `bf35d68`; build `c770100`; 9 assets; CI green at `bf35d68`; **device PARTIAL Task-124 — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35**); uiux33 previous published (historical PARTIAL Task-120 — fixed in uiux34); uiux32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS. Previous release: [docs/uiux34-release.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux34-release.md). Prepared notes: [release/tern-tv-beta-20270106-uiux35.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270106-uiux35.release-notes.md).
