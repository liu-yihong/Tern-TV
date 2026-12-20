# uiux33 — radio listening mode (AUDIT-7 radio follow-up) — release record (release prepared — awaiting publication)

**Status: release prepared — awaiting publication. Final artifacts are built in `release/` and verified locally; no uiux33 tag or GitHub release, published URL, CI run or device/UX validation is claimed yet.** uiux32 remains the latest published release: [uiux32](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux32) — release **489650078**, PUBLISHED **2026-12-20T02:46:43Z**, tag `uiux32` = `c6a4444`, build commit `3d40dca`; hashes unchanged; **device validation ALL PASS (Task-110): clean uiux31→uiux32 update, What's New, app/a `WHATS_NEW.json` 922 B, U7 bootstrap + fake-newer survival, smoke, state restored; physical volume buttons user-confirmed working**. uiux31 remains historical PARTIAL (U7 FAIL fixed in uiux32; U1/U6/U2/U5 PASS Task-106); uiux30 previous ALL PASS; uiux29 previous PASS-with-caveat history.

**Build:** `tern-tv-beta-20270104-uiux33` — `Tern TV 2027.01.04 (uiux33)`, `Config.APP_VERSION = 2027.01.04`, `APP_BUILD = uiux33`, `Config.APP_SEQ = 33`, **`min_seq` stays 18**, bundle `e02791f8e6bf`. **Final build commit:** **`432d63e`** (full `432d63ec137077b53fbfdc1d256d9b41091a8a50`); **target tag:** `uiux33` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20270104-uiux33`, `seq=33`, `version=2027.01.04`, `label=uiux33`, `commit=432d63e`. Manifest `created_utc` = `2026-12-20T04:45:03Z`. `tern-update.json` carries `published=2026-12-20T04:45:12Z` (build time; not a GitHub publication claim).

**User-facing notes (`notes_zh`, 3 lines — also used in available dialog, What's New and About Y):**

1. `电台节目现在有专属的收听画面，显示正在播放的曲目。`
2. `电台列表用“收听/电台”等更贴切的提示，支持收藏与换台。`
3. `若更新时仍提示更新未完成，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md) (≤3 lines, ~≤30 chars, user impact, old-updater reassurance when relevant). `tern-update.json` carries exactly these three strings.

## What changed vs uiux32 — radio listening mode

- **Radio source convention.** `Util.is_radio_source(path)` (basename contains `radio`, `电台`, or `广播`, case-insensitive) sets `state.radioMode`; `radio-acceptance.m3u` (23 entries / 9 groups) and `radio-stations.m3u` enter radio mode; a normal TV-named source stays TV and switching sources sets/resets the mode. No new stream protocol: existing M3U/TXT parsing is used.
- **Dedicated full-screen listening screen** for modern + retro across **all 5 themes** (modern, dos386, amber, green, mono): `Tern TV · 电台`, `● ON AIR`, `正在收听`, large station name from the playing row, `正在播放` + now-playing metadata; muted equalizer bars; no logo/art pipeline. Fallback `等待曲目信息…` + `电台直播` when no track is known.
- **Now-playing metadata:** mpv `icy-title` / `StreamTitle` / `title` (case-insensitive); `StreamTitle='…'` wrappers and quotes cleaned; `media-title` only as a clean fallback (never a URL or the station name); existing 1 Hz redraw updates the track.
- **Radio hints & controls:** compact modern 24 px/16 px hint row (fits 7/7) / retro fs18; `↑↓ L1/R1 换台`, `←→ X 换地址` only for multi-address rows, `A 暂停/继续`, `Y 收藏`, `B 返回列表`, `SELECT 信息/隐藏`, `L2/R2 音量 · 同按 静音`. TV hints unchanged.
- **Radio connecting/buffering cards & stats:** cards use `地址` wording and omit the `n/m` when a single address; TV-only channel banner suppressed in radio; radio `电台信息` card has only `音频` / `网速` / `缓冲` in a smaller box; paused/listen-only/sleep/playMsg/mute overlays still draw on top; TV stats unchanged.
- **Radio list wording:** header right `电台 · 第 x/y 组` / `电台 · 收藏` / `电台 · 最近`; footer `A 收听`; side panel `N 个播放地址` / `优先第 n 个`; multi-address rows `N 个地址`; radio empty states (`电台上按 Y 即可收藏`, `听过的电台`, `这个分组没有电台`, `所有播放地址已隐藏`); TV wording unchanged.
- **Glyphs:** `曲` promoted from fallback to Unifont/Fusion for the radio screen; counts **975 / 975 / 6587** (Unifont / Fusion / fallback; unique 6588; total unchanged). `src/tv.lua` 2,400 lines.
- **Acceptance corpus regression:** real `radio-acceptance.m3u` parses to 23 entries / 9 groups; corpus JSON/device probe alignment, qingting exclusions, backups, fixtures and no-copied-stream checks are tested (`test_radio_acceptance.py` 7). **Radio mode is implemented; device/UX acceptance is pending — no radio-mode device PASS is claimed.**

**Scope:** the first radio-mode pass. **Not in this pass:** an explicit UI toggle/source type (mode is the filename convention), station logos/cover art/image pipeline, playlist adapters beyond M3U/TXT (ASX/PLS/XSPF/JSON/plain appendix remains future work), recording/seek/lyrics, separate radio history, new stream protocol, new hardware bundle or third-party/licence/source change. `radio-stations.m3u` stays untracked/unchanged; `radio-acceptance.m3u` is link-only. §6 radio is no longer deferred in code; the **device/UX acceptance** and optional issue QR remain pending. AUDIT-6 §5.2/§5.4 remain not requested/not implemented.

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20270104-uiux33-full.zip` | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,483,673 B** | `9ac344e44456410f0dd8ef42ac29520b96cf09b489fa88636c61e1515f60ca97` |
| `tern-tv-beta-20270104-uiux33-lean.zip` | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,633,382 B** | `a5cd7942b7cac8a392fa8bb364129ba8c34af25c50e85705586f9e1dfee2c4fe` |
| `tern-update.json` | update metadata | **971 B** | `2013b26bf31b402cdc543b6491ff3bd86c482a962ef3e89f2f5105674edcc2e1` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**236 full / 66 lean payload files**); full zip **238** / lean zip **68** entries including `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T04:45:03Z`; `VERSION` `commit=432d63e`. Both zips have **no `docs/` entries**; `README.md` **4,772 B** and `INSTALL.txt` **3,476 B / 56 lines** are the shipped short pages. Payload counts are the same as uiux31/uiux32 (236 / 66).
- `tern-update.json`: schema 1, seq **33**, version **2027.01.04**, label **uiux33**, min_seq **18**, `published=2026-12-20T04:45:12Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned target URLs under `https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/…`; `notes_zh` = the three lines above. **`--verify-update-json` OK** (`build tern-tv-beta-20270104-uiux33 seq 33`).
- **`SHA256SUMS` now 5,362 B, sha256 `77450e988f11ac95a01cb5e9367518a1e7a5298aafed3113c43874dc56fccaa5`**: **55 lines**; all old lines kept; appends uiux33 full / lean / `tern-update.json`. **`tern-update.json` appears sixteen times:** the historical uiux18–uiux32 lines are kept and the new last line ends `2013b26b`. Hash lines were checked locally against the files in `release/` (the 15 historical `tern-update.json` lines point at their old versions; the new line matches the 971 B file).
- Sidecars are 104 B each: full sidecar sha256 `6eaf82d482e413f20f193896ee7454104fde5ef6c786857c32408b994987ff0b`; lean sidecar sha256 `7ff2187a968774b34478db8d642a3d1d7dd177f448858283ec7999baf1a59429`.
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 5,362 B, reused old-name source archive, and `tern-update.json` **uploaded last**. Source archive is identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id e02791f8e6bf`); the hardware bundle SHA256SUMS hashes to `e02791f8e6bf…`.
- Target links (not live yet): [tag `uiux33`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux33) · [full zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-tv-beta-20270104-uiux33-full.zip) · [lean zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-tv-beta-20270104-uiux33-lean.zip) · [update JSON](https://github.com/liu-yihong/Tern-TV/releases/download/uiux33/tern-update.json). **These URLs are tag-pinned targets for when the release is published; they are not verified live yet.**

## Verification

- **695 tests, OK (22 skipped on Windows)** — full suite verified locally (`python tests/run_tests.py`, ~190 s; build log `tests/.tmp/full_lead_radio_uiux33.txt` is git-ignored evidence); new radio tests: `tests/test_radio_mode_ui.py` **21**, `tests/test_radio_mode_source.py` **3**, `tests/test_radio_acceptance.py` **7**; existing updater/release/UI tests updated for uiux33.
- **SPDX check OK — all 111 covered files** carry `SPDX-License-Identifier`; 21 application source modules; `src/tv.lua` **2,400** lines; glyphs **975 / 975 / 6587** (unique 6588; `曲` promoted to Unifont/Fusion).
- Final zips `--verify` OK (236 full / 66 lean payload files) and `--verify-update-json` OK; VERSION `commit=432d63e`; `SHA256SUMS` 5,362 B / `77450e98…caa5`; build log `verification/uiux32-update-20261220/build-uiux33.log` (git-ignored evidence) records the two builds and hashes. README 4,772 B, INSTALL 56 lines, 0 `docs/` entries in both zips.
- **No uiux33 tag, GitHub release, published URL, CI run, anonymous-URL/digest check or device/UX validation is claimed yet.** uiux32 published facts/hashes unchanged (device ALL PASS Task-110; physical volume buttons user-confirmed; uiux31 historical PARTIAL; uiux30 ALL PASS; uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS). No CI run for these post-release docs edits is claimed.

## Publication checklist (pending)

1. Create tag `uiux33` at the release commit (`432d63e` final build commit; tag/main release commit per lead) and a **draft** GitHub release; title **`Tern TV beta 2027-01-04 — uiux33: radio listening mode (full + lean)`**; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip (27,483,673 B, `9ac344e4…ca97`), full `.sha256` (104 B), lean zip (3,633,382 B, `a5cd7942…c4fe`), lean `.sha256` (104 B), `SHA256SUMS` (5,362 B, `77450e98…caa5`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (971 B, `2013b26b…c2e1`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux33 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 33/label uiux33/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device/UX acceptance — pending (no radio-mode PASS claimed)

- **Stream-level baseline already established (2026-12-20, Task-113):** all 23 curated entries / 9 groups PASS from the handheld network via curl + bundled ffprobe (6 replacements PASS; qingting excluded; wrappers resolve). See [radio-acceptance.md](radio-acceptance.md) §3–§4 and its 23-entry table.
- **App UX acceptance has NOT been run**; the checklist in [radio-acceptance.md](radio-acceptance.md) §4 is the gate: source appears as **23 entries / 9 groups**, every entry audible, expected format labels, no crash/parse failure, B returns, volume keys, listen-only/sleep, TV return; plus the radio screen/now-playing/hints/cards/list wording checks in [radio-mode.md](radio-mode.md). **No radio-mode device PASS is claimed yet.**
- Planned evidence path `verification/uiux33-radio-20261220/` or later dated dir (git-ignored). Also planned for uiux33 device validation: real **uiux32→uiux33** update via the fixed updater (uiux32's `WHATS_NEW.json` slot copy + on_started bootstrap remain; update JSON 971 B / seq 33), What's New 3 notes/About Y, source switch TV↔radio, and state restore. **Plan only.**

## Limits / history

- **uiux32 is still the latest published release** (release 489650078; PUBLISHED 2026-12-20T02:46:43Z; tag `uiux32` = `c6a4444`; build commit `3d40dca`; **device ALL PASS Task-110**; physical volume buttons user-confirmed; hashes unchanged). uiux31 historical PARTIAL (Task-106: update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition, fixed in uiux32); uiux30 previous ALL PASS (Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS.
- **No uiux33 tag/release/published URL/CI/device/UX claim.** `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied; docs/fixtures repo-only; README/INSTALL are short shipped pages and must not receive release logs; docs are repo-only.
- Radio mode docs: [radio-mode.md](radio-mode.md) (source convention, screen, metadata, hints, cards, list wording, limits); [radio-acceptance.md](radio-acceptance.md) (23-entry corpus, probe, checklist, format appendix, licences); [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md); [audit7-remediation.md](audit7-remediation.md) (radio follow-up); [release/README.md](../release/README.md); [uiux32-release.md](uiux32-release.md).
