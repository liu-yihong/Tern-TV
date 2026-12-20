# Tern TV beta 2027-01-05 — uiux34: radio metadata/waiting fix + SomaFM UA (full + lean)

**Status: uiux34 pre-build — not yet built or published.** No uiux34 zips, hashes, tag, GitHub release, CI run or device/UX validation exist yet. **uiux33 remains the latest published release** — [uiux33](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux33): release **489717150**, PUBLISHED **2026-12-20T04:52:46Z**, tag/main `uiux33` = `e0bb093`, build commit `432d63e`; tag moved `a6940f4`→`feac252`→`e0bb093` for tests-only Linux fixture LF/hash fixes; CI green at `e0bb093` (uiux33 run 50583791989, main run 50583786489). **uiux33 device validation Task-120 is PARTIAL — 21/23 radio entries play; 2 SomaFM entries 403; metadata fallback issue — fixed in uiux34; uiux34 retest pending.** uiux32 previous published (ALL PASS Task-110); uiux31 historical PARTIAL.

**Build (target):** `uiux34` — `Tern TV 2027.01.05 (uiux34)`; `Config.APP_SEQ = 34`; `min_seq` stays 18; build id `tern-tv-beta-20270105-uiux34`; final build commit/tag `uiux34` not created yet. Feature docs: [radio-mode.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · [radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) · [uiux34 release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux34-release.md) · [uiux33 record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux33-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台页不再把文件名当成曲目，没有曲目信息时会显示等待提示。`
2. `修复部分 SomaFM 电台无法播放的问题，更新更稳定。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, with an old-updater reassurance. `tern-update.json` will carry exactly these three strings.

## What's fixed in uiux34

- **No more filename as track — waiting hint instead.** The radio screen's `media-title` fallback is accepted only for a clean **`Artist - Title`** (contains `' - '`, not a URL/path/query/#/&/= string, not a filename/media-extension ending, not the station name, not `Unknown`/`N/A`/`none`/`undefined`). Real ICY titles still show as before; when only junk is available the radio screen shows **`等待曲目信息…`** + **`电台直播`**.
- **SomaFM Groove Salad MP3 and PLS play again.** On the uiux33 device run both got HTTP 403 because the app sent its default mpv UA `Mozilla/5.0`, which SomaFM's legacy ICE endpoints reject. The acceptance list now has **`#EXTVLCOPT:http-user-agent=TernTV/1.0`** for those two entries (`radio-acceptance.json`: `"ua": "TernTV/1.0"`); the existing parser preserves `ua` and mpv is started with it per channel. Only those two entries are overridden — default UA stays `Mozilla/5.0`; SomaFM HLS already passed.
- **Acceptance corpus updated:** `radio-acceptance.m3u` **6,793 B / sha256 `5a2520f59d60a272dea82426d3ecb693bec2ce78b602257dbe89885c859ab25f`**; `radio-acceptance.json` **16,818 B / sha256 `2465ff8ea52e0d93515139173cbfcfafed322c7b130191bb2f8e98eee9f90016`**; deployed to `/storage/roms/TV/radio-acceptance.m3u` with the new hash. Same 23 entries / 9 groups; all other URLs/probes unchanged.

## uiux33 device validation — PARTIAL (Task-120; fixed in uiux34)

**Evidence `verification/uiux33-update-20261220/report.md` (git-ignored).** Update PASS (uiux32→uiux33; app/b uiux33 seq33 `432d63e`; What's New 3 notes; update.json 971 B; no app.zip), radio list wording/source selection PASS, controls/UX PASS (SELECT `电台信息` 3 rows; pause/resume; B; ↑↓; Y favourite; VOLUME 70→75→70), TV regression PASS (guovin_full `A 播放`/`N 线路`; CCTV-1 plays), final state restored. **Play matrix: 21/23 PASS, 2 FAIL** — `soma-groove-mp3` and `soma-pls` HTTP 403 (default `Mozilla/5.0` UA; `TernTV/1.0` gives 200; SomaFM HLS PASS); `asiafm-hd` brief EOF auto-reconnect recovered. **Metadata/waiting issue:** only `rp-aac320` showed real ICY titles; the other 20 screens showed mpv media-title fallbacks (filenames/queries/`Unknown`/`Dance Wave!`/`index.m3u8`/`radio1` etc.); `等待曲目信息…` + `电台直播` never reached. No full uiux33 radio-mode PASS claimed; uiux33 remains historical PARTIAL; uiux34 retest pending.

## Verification (uiux34 pre-build)

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally; tests now cover the junk media-title list and clean `Artist - Title` fallback, retro `Unknown`, and the two SomaFM UA overrides; existing version-expectation tests updated for uiux34.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588). No new third-party component, licence, hardware bundle or source archive change.
- **No uiux34 hashes/tag/CI/device/UX claim yet.** uiux33 latest-published facts/hashes unchanged (release 489717150; 2026-12-20T04:52:46Z; tag/main `e0bb093`; build 432d63e; CI green at `e0bb093`; tag moves recorded) but its radio device result is PARTIAL. UIUX32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS.

## Device / UX retest plan — pending; no uiux34 PASS claimed

1. **Update:** real uiux33 → uiux34 via the fixed updater; What's New 3 notes/marker; About Y; state restore. Evidence `verification/uiux34-radio-20261220/` or later dated dir (git-ignored).
2. **UA fix:** updated corpus on `/storage/roms/TV/radio-acceptance.m3u`; `soma-groove-mp3` + `soma-pls` play (no 403; custom UA `TernTV/1.0`); SomaFM HLS still PASS; all 23 entries play.
3. **Metadata/waiting fix:** entries without real ICY show `等待曲目信息…` + `电台直播` (never filenames/`Unknown`/URLs); real ICY (`rp-aac320`) still shows `Artist - Title`; modern + retro all 5 themes; controls/cards/list wording/TV regression/state restore.
4. **Regression:** list 23 entries / 9 groups; controls; TV regression; `asiafm-hd` auto-reconnect; state restore. **Plan only — no uiux34 device result is claimed.**

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. Radio mode is filename-convention only; no logo/art pipeline; no new playlist adapters; no recording/seek; metadata depends on stream ICY/title; docs/fixtures repo-only. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **AUDIT-8/audit8-evidence/audit8-ui-evidence.png are untracked (other workstream), not part of this record.** **uiux33 is the latest published release** (release 489717150; 2026-12-20T04:52:46Z; tag/main `e0bb093`; build `432d63e`; 9 assets; CI green at `e0bb093`; tag moved `a6940f4`→`feac252`→`e0bb093`; **device PARTIAL Task-120 — fixed uiux34**); uiux32 previous ALL PASS; uiux31 historical PARTIAL; uiux30 ALL PASS; uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. Previous release: [docs/uiux33-release.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux33-release.md). Prepared notes: [release/tern-tv-beta-20270105-uiux34.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270105-uiux34.release-notes.md).
