# Tern TV beta 2027-01-04 — uiux33: radio listening mode (full + lean)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally; **no uiux33 tag, GitHub release, published URL, CI run or device/UX validation is claimed yet.** **uiux32 remains the latest published release**: [uiux32](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux32) — release **489650078**, PUBLISHED **2026-12-20T02:46:43Z**, tag `uiux32` = `c6a4444`, build `3d40dca`; hashes unchanged; **device ALL PASS Task-110: clean update, What's New, U7 bootstrap + fake-newer survival, smoke, state restored; physical volume buttons user-confirmed**. uiux31 historical PARTIAL (U7 fixed in uiux32; U1/U6/U2/U5 PASS); uiux30 previous ALL PASS.

**Build:** `uiux33` — `Tern TV 2027.01.04 (uiux33)`; `Config.APP_SEQ = 33`; `min_seq` stays 18; build id `tern-tv-beta-20270104-uiux33`; **final build commit `432d63e`**; target tag `uiux33` not created yet; bundle `e02791f8e6bf`; manifest `created_utc` `2026-12-20T04:45:03Z`; `tern-update.json` `published=2026-12-20T04:45:12Z` (build time). Feature docs: [radio-mode.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · acceptance corpus: [radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) · [release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux33-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台节目现在有专属的收听画面，显示正在播放的曲目。`
2. `电台列表用“收听/电台”等更贴切的提示，支持收藏与换台。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, plus an old-updater reassurance. `tern-update.json` carries exactly these three strings.

## What's new — radio listening mode

- **A dedicated full-screen listening view for radio.** When a radio-named source is playing, Tern TV shows `Tern TV · 电台`, `● ON AIR`, `正在收听`, the station name, `正在播放` and the current track on modern and retro screens in all five themes. With no track info it shows `等待曲目信息…` and `电台直播`.
- **Now playing from the stream.** Track names come from the stream's ICY/`StreamTitle`/`title` metadata (case-insensitive; wrappers cleaned); the existing 1 Hz redraw picks up new tracks. A URL or the station name is never shown as the track; `media-title` is only a clean fallback.
- **Radio lists use radio wording.** Header `电台 · 第 x / y 组` / `电台 · 收藏` / `电台 · 最近`; footer `A 收听`; side rows `N 个播放地址` / `优先第 n 个`; empty states talk about 电台 and 听过的电台. TV lists keep their original wording.
- **Radio hints, cards and info.** Compact radio hints cover 换台 (`↑↓ L1/R1`), 换地址 (`←→ X`, only with multiple addresses), 暂停/继续, 收藏, 返回列表, 信息/隐藏 and 音量 · 同按 静音. Connecting/buffering cards use `地址` wording and drop `n/m` for a single address; the TV channel banner is suppressed; `电台信息` shows only 音频 / 网速 / 缓冲. Paused, sleep/listen, message and mute overlays still work.
- **Which sources are radio:** a source file whose name contains `radio`, `电台` or `广播` (case-insensitive), e.g. `radio-acceptance.m3u` or `radio-stations.m3u`. Normal TV-named sources are unchanged. **This is a filename convention, not a UI toggle yet.**
- **Acceptance corpus:** 23 entries / 9 groups across MP3, AAC-LC, AAC+, Vorbis, Opus, FLAC, HLS and M3U/PLS wrappers; qingting is excluded (TLS timeout on device). **Stream-level probe PASS (2026-12-20); app radio-mode UX acceptance is still pending.**
- **No logo/art fetching, no new playlist adapters, no recording/seek.** Docs/fixtures are repo-only and not shipped.

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20270104-uiux33-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-tv-beta-20270104-uiux33-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,483,673 B** | `9ac344e44456410f0dd8ef42ac29520b96cf09b489fa88636c61e1515f60ca97` |
| [`tern-tv-beta-20270104-uiux33-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-tv-beta-20270104-uiux33-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,633,382 B** | `a5cd7942b7cac8a392fa8bb364129ba8c34af25c50e85705586f9e1dfee2c4fe` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-update.json) | update metadata | **971 B** | `2013b26bf31b402cdc543b6491ff3bd86c482a962ef3e89f2f5105674edcc2e1` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips **`--verify` OK (236 full / 66 lean payload files)**; full zip **238** / lean zip **68** entries including `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T04:45:03Z`; `VERSION` `commit=432d63e`; **0 `docs/` entries**; `README.md` 4,772 B and `INSTALL.txt` 3,476 B / 56 lines ship.
- `tern-update.json`: schema 1, seq 33, version 2027.01.04, label uiux33, min_seq 18, `published=2026-12-20T04:45:12Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned uiux33 URLs; notes exact 3 lines. **`--verify-update-json` OK.**
- **`SHA256SUMS` now 5,362 B, sha256 `77450e988f11ac95a01cb5e9367518a1e7a5298aafed3113c43874dc56fccaa5`**: **55 lines**; all old lines kept; appends uiux33 full / lean / `tern-update.json`; **`tern-update.json` appears sixteen times** (15 historical uiux18–uiux32 lines plus the new line ending `2013b26b`).
- Sidecars 104 B each: full sidecar sha256 `6eaf82d482e413f20f193896ee7454104fde5ef6c786857c32408b994987ff0b`; lean sidecar sha256 `7ff2187a968774b34478db8d642a3d1d7dd177f448858283ec7999baf1a59429`. **Reused source archive** unchanged uiux16 bytes (281,842,225 B / `0fee7eee…a3d2`); hardware bundle unchanged (`bundle_id e02791f8e6bf`).
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 5,362 B, reused old-name source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target tag: `https://github.com/liu-yihong/Tern-TV/releases/tag/uiux33` (**not live yet**).

## Verification

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally (`python tests/run_tests.py`, ~190 s); new radio tests: `test_radio_mode_ui.py` 21, `test_radio_mode_source.py` 3, `test_radio_acceptance.py` 7; existing tests updated for uiux33.
- **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588; `曲` promoted to Unifont/Fusion).
- Final zips `--verify` OK (236 full / 66 lean); `--verify-update-json` OK; VERSION `commit=432d63e`; SHA256SUMS 5,362 B / `77450e98…caa5`; README 4,772 B; INSTALL 56 lines; 0 `docs/` entries.
- **No uiux33 tag, GitHub release, published URL, CI run, anonymous-URL/digest check or device/UX validation is claimed yet.** uiux32 published facts/hashes unchanged (device ALL PASS Task-110; physical volume buttons user-confirmed); uiux31 historical PARTIAL; uiux30 ALL PASS; uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. No CI run for these post-release docs edits is claimed.

## Publication checklist (pending)

1. Create tag `uiux33` at the release commit (`432d63e` final build commit) and a **draft** GitHub release; title **`Tern TV beta 2027-01-04 — uiux33: radio listening mode (full + lean)`**; paste this description.
2. Upload the 7 assets: full zip (27,483,673 B, `9ac344e4…ca97`), full `.sha256` (104 B), lean zip (3,633,382 B, `a5cd7942…c4fe`), lean `.sha256` (104 B), `SHA256SUMS` (5,362 B, `77450e98…caa5`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (971 B, `2013b26b…c2e1`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux33 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 33/label uiux33/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device / UX plan — pending; no radio-mode PASS claimed

1. **Update:** real uiux32 → uiux33 via the fixed updater (ready → 立即重启; no false `更新未完成`); app/UI uiux33; What's New 3 notes/marker; About Y; state restore. Planned evidence `verification/uiux33-radio-20261220/` or later dated dir (git-ignored).
2. **Radio acceptance checklist ([radio-acceptance.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md) §4):** add `radio-acceptance.m3u` as a source → 23 entries / 9 groups; play every entry (all 9 format groups, wrappers resolve); no crash/parse failure; B returns; volume keys; listen-only/sleep; return to TV works.
3. **Radio-mode UI:** modern + retro all 5 themes listening screen; station name/ON AIR/正在播放; metadata from a real track; fallback `等待曲目信息…`/`电台直播`; radio hints, cards, `电台信息`, list wording; `←→ X 换地址` only for multi-address rows; paused/sleep/mute overlays; source switch TV↔radio resets mode.
4. **Regression:** TV hints/cards/list wording unchanged; glyphs cover `曲`; smoke (About System, watch, log, VOLUME, second launch no auto notes); final state restore. **Plan only — no uiux33 device/UX result is claimed.**

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. Radio mode is filename-convention only; no logo/art pipeline; no new playlist adapters; no recording/seek; metadata depends on stream ICY/title; docs/fixtures repo-only. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **uiux32 is the latest published release** (release 489650078; 2026-12-20T02:46:43Z; tag `uiux32` = `c6a4444`; build `3d40dca`; device ALL PASS Task-110; physical volume buttons user-confirmed; hashes unchanged); uiux31 historical PARTIAL (Task-106; U7 FAIL fixed in uiux32); uiux30 ALL PASS (Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. Audit record: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md), [audit7-evidence](https://github.com/liu-yihong/Tern-TV/tree/main/audit7-evidence), [audit7-ui-evidence.png](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png). Prepared notes: [release/tern-tv-beta-20270104-uiux33.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270104-uiux33.release-notes.md).
