# Tern TV beta 2027-01-04 — uiux33: radio listening mode (full + lean)

**Prepared release description — pre-build; not yet published.** No uiux33 zips, hashes, tag, GitHub release, CI run or device/UX PASS exist yet. **uiux32 remains the latest published release**: [uiux32](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux32) — release **489650078**, PUBLISHED **2026-12-20T02:46:43Z**, tag `uiux32` = `c6a4444`, build `3d40dca`; hashes unchanged; **device validation ALL PASS (Task-110): clean update, What's New, U7 bootstrap + fake-newer survival, smoke, state restored; physical volume buttons user-confirmed**. uiux31 historical PARTIAL (U7 fixed in uiux32; U1/U6/U2/U5 PASS); uiux30 previous ALL PASS.

**Build (target):** `uiux33` — `Tern TV 2027.01.04 (uiux33)`; `Config.APP_SEQ = 33`; `min_seq` stays 18; build id `tern-tv-beta-20270104-uiux33`; final build commit/tag `uiux33` not created yet. Feature docs: [radio-mode.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · acceptance corpus: [radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) · [release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux33-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台节目现在有专属的收听画面，显示正在播放的曲目。`
2. `电台列表用“收听/电台”等更贴切的提示，支持收藏与换台。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, plus an old-updater reassurance.

## What's new — radio listening mode

- **A dedicated full-screen listening view for radio.** When a radio-named source is playing, Tern TV shows `Tern TV · 电台`, `● ON AIR`, `正在收听`, the station name, `正在播放` and the current track on modern and retro screens in all five themes. With no track info it shows `等待曲目信息…` and `电台直播`.
- **Now playing from the stream.** Track names come from the stream's ICY/`StreamTitle`/`title` metadata (case-insensitive; wrappers cleaned); the existing 1 Hz redraw picks up new tracks. A URL or the station name is never shown as the track.
- **Radio lists use radio wording.** Header `电台 · 第 x / y 组` / `电台 · 收藏` / `电台 · 最近`; footer `A 收听`; side rows `N 个播放地址`; empty states talk about 电台 and 听过的电台. TV lists keep their original wording.
- **Radio hints, cards and info.** Compact radio hints cover 换台, 换地址 (only with multiple addresses), 暂停/继续, 收藏, 返回列表, 信息/隐藏 and 音量 · 同按 静音. Connecting/buffering cards use `地址` wording and drop `n/m` for a single address; the TV channel banner is suppressed; `电台信息` shows only 音频 / 网速 / 缓冲. Paused, sleep/listen, message and mute overlays still work.
- **Which sources are radio:** a source file whose name contains `radio`, `电台` or `广播` (case-insensitive), e.g. `radio-acceptance.m3u` or `radio-stations.m3u`. Normal TV-named sources are unchanged. **This is a filename convention, not a UI toggle yet.**
- **No logo/art fetching, no new playlist adapters, no recording/seek.** The curated acceptance corpus has 23 entries / 9 groups across MP3, AAC-LC, AAC+, Vorbis, Opus, FLAC, HLS and M3U/PLS wrappers; qingting is excluded (TLS timeout on device). **Stream-level probe PASS; app radio-mode UX acceptance is still pending.**

## Verification

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally; new radio tests: `test_radio_mode_ui.py` 21, `test_radio_mode_source.py` 3, `test_radio_acceptance.py` 7; existing tests updated for uiux33.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588; `曲` promoted to Unifont/Fusion).
- **No uiux33 hashes/tag/CI/device/UX claim yet.** uiux32 published facts/hashes unchanged (device ALL PASS Task-110; physical volume buttons user-confirmed); uiux31 historical PARTIAL; uiux30 ALL PASS; uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. No CI run for these post-release docs edits is claimed.

## Device / UX plan — pending; no radio-mode PASS claimed

1. **Update:** real uiux32 → uiux33 via the fixed updater (ready → 立即重启; no false `更新未完成`); app/UI uiux33; What's New 3 notes/marker; About Y; state restore. Planned evidence `verification/uiux33-radio-20261220/` or later dated dir (git-ignored).
2. **Radio acceptance checklist ([radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) §4):** add `radio-acceptance.m3u` as a source → 23 entries / 9 groups; play every entry (all 9 format groups, wrappers resolve); no crash/parse failure; B returns; volume keys; listen-only/sleep; return to TV works.
3. **Radio-mode UI:** modern + retro all 5 themes listening screen; station name/ON AIR/正在播放; metadata from a real track; fallback `等待曲目信息…`/`电台直播`; radio hints, cards, `电台信息`, list wording; `←→ X 换地址` only for multi-address rows; paused/sleep/mute overlays; source switch TV↔radio resets mode.
4. **Regression:** TV hints/cards/list wording unchanged; glyphs cover `曲`; smoke (About System, watch, log, VOLUME, second launch no auto notes); final state restore. **Plan only — no uiux33 device/UX result is claimed.**

## Pending artifacts (none claimed yet)

- **No uiux33 zip, size, SHA-256, `SHA256SUMS` line, `tern-update.json`, tag, GitHub release, CI run or device PASS exists yet.** Planned set is the usual **9 assets = 7 uploaded + 2 auto**: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (keeps all history, appends uiux33 lines), reused old-name source archive (unchanged uiux16 bytes), and `tern-update.json` uploaded **last**; plus GitHub's 2 auto source archives. README (short) + INSTALL ship; `docs/` does not; README ≤16,384 B and INSTALL ≤60 lines are enforced by the build. Sizes, payload counts, SHA-256 values, `SHA256SUMS` size/hash and final `published` timestamp are written only after the build; then anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests, and CI at the release commit are verified before publication.

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. Radio mode is filename-convention only; no logo/art pipeline; no new playlist adapters; no recording/seek; metadata depends on stream ICY/title; docs/fixtures repo-only. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. **uiux32 is the latest published release** (release 489650078; 2026-12-20T02:46:43Z; tag `uiux32` = `c6a4444`; build `3d40dca`; device ALL PASS Task-110; physical volume buttons user-confirmed; hashes unchanged); uiux31 historical PARTIAL (Task-106; U7 FAIL fixed in uiux32); uiux30 ALL PASS (Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. Audit record: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md), [audit7-evidence](https://github.com/liu-yihong/Tern-TV/tree/main/audit7-evidence), [audit7-ui-evidence.png](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png). Prepared notes: [release/tern-tv-beta-20270104-uiux33.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270104-uiux33.release-notes.md).
