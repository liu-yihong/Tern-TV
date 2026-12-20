# uiux33 — radio listening mode (AUDIT-7 radio follow-up) — release record (pre-build)

**Status: uiux33 pre-build — not yet built or published; no uiux33 zips, hashes, release notes build, tag, CI run or device/UX validation exists yet.** uiux32 remains the latest published release: [uiux32](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux32) — release **489650078**, PUBLISHED **2026-12-20T02:46:43Z**, tag `uiux32` = `c6a4444`, build commit `3d40dca`; hashes unchanged; **device validation ALL PASS (Task-110): clean uiux31→uiux32 update, What's New, app/a `WHATS_NEW.json` 922 B, U7 bootstrap + fake-newer survival, smoke, state restored; physical volume buttons user-confirmed working**. uiux31 remains historical PARTIAL (U7 FAIL fixed in uiux32; U1/U6/U2/U5 PASS Task-106); uiux30 previous ALL PASS; uiux29 previous PASS-with-caveat history.

**Target:** `Tern TV 2027.01.04 (uiux33)` — `Config.APP_VERSION = 2027.01.04`, `APP_BUILD = uiux33`, `Config.APP_SEQ = 33`, **`min_seq` stays 18**, build id **`tern-tv-beta-20270104-uiux33`**. Config bump is in the working tree; final build commit/tag `uiux33` are not created yet. **Feature docs:** [radio-mode.md](radio-mode.md); acceptance corpus: [radio-acceptance.md](radio-acceptance.md); tests: `tests/test_radio_mode_ui.py` 21, `tests/test_radio_mode_source.py` 3, `tests/test_radio_acceptance.py` 7. **Tests:** **695 tests, OK (22 skipped on Windows)** — full suite verified locally; **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs **975/975/6587** (unique 6588; total unchanged). **No uiux33 hashes/tag/CI/device/UX claim.**

**User-facing notes (`notes_zh`, 3 lines — prepared; also used in the available dialog, What's New and About Y):**

1. `电台节目现在有专属的收听画面，显示正在播放的曲目。`
2. `电台列表用“收听/电台”等更贴切的提示，支持收藏与换台。`
3. `若更新时仍提示更新未完成，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md) (≤3 lines, ~≤30 chars, what the user notices/does, old-updater reassurance when relevant).

## What changed vs uiux32 — radio listening mode

- **Radio source convention.** `Util.is_radio_source(path)` (basename contains `radio`, `电台`, or `广播`, case-insensitive) sets `state.radioMode`; `radio-acceptance.m3u` (23 entries / 9 groups) and `radio-stations.m3u` enter radio mode; a normal TV-named source stays TV and switching sources sets/resets the mode. No app code is added for stream protocols; existing M3U/TXT parsing is used.
- **Dedicated full-screen listening screen** for modern + retro across **all 5 themes** (modern, dos386, amber, green, mono): `Tern TV · 电台`, `● ON AIR`, `正在收听`, large station name from the playing row, `正在播放` + now-playing metadata; muted equalizer bars; no logo/art pipeline. Fallback `等待曲目信息…` + `电台直播` when no track is known.
- **Now-playing metadata:** mpv `icy-title` / `StreamTitle` / `title` (case-insensitive); `StreamTitle='…'` wrappers and quotes cleaned; `media-title` only as a clean fallback (never a URL or the station name); existing 1 Hz redraw updates the track.
- **Radio hints & controls:** compact modern 24 px/16 px hint row (fits 7/7) / retro fs18; `↑↓ L1/R1 换台`, `←→ X 换地址` only for multi-address rows, `A 暂停/继续`, `Y 收藏`, `B 返回列表`, `SELECT 信息/隐藏`, `L2/R2 音量 · 同按 静音`. TV hints unchanged.
- **Radio connecting/buffering cards & stats:** cards use `地址` wording and omit the `n/m` when a single address; TV-only channel banner suppressed in radio; radio `电台信息` card has only `音频` / `网速` / `缓冲` in a smaller box; paused/listen-only/sleep/playMsg/mute overlays still draw on top; TV stats unchanged.
- **Radio list wording:** header right `电台 · 第 x/y 组` / `电台 · 收藏` / `电台 · 最近`; footer `A 收听`; side panel `N 个播放地址` / `优先第 n 个`; multi-address rows `N 个地址`; radio empty states (`电台上按 Y 即可收藏`, `听过的电台`, `这个分组没有电台`, `所有播放地址已隐藏`); TV wording unchanged.
- **Glyphs:** `曲` promoted from fallback to Unifont/Fusion for the radio screen; counts **975 / 975 / 6587** (Unifont / Fusion / fallback; unique 6588; total unchanged). `src/tv.lua` 2,400 lines.
- **Acceptance corpus regression:** real `radio-acceptance.m3u` parses to 23 entries / 9 groups; corpus JSON/device probe alignment, qingting exclusions, backups, fixtures and no-copied-stream checks are tested (`test_radio_acceptance.py` 7). **Radio mode is now implemented; device/UX acceptance is pending — no radio-mode device PASS is claimed.**

**Scope:** the first radio-mode pass. **Not in this pass:** an explicit UI toggle/source type (mode is the filename convention), station logos/cover art/image pipeline, playlist adapters beyond M3U/TXT (ASX/PLS/XSPF/JSON/plain appendix remains future work), recording/seek/lyrics, separate radio history, new stream protocol, new hardware bundle or third-party/licence/source change. `radio-stations.m3u` stays untracked/unchanged; `radio-acceptance.m3u` is link-only. §6 radio is no longer deferred in code; the **device/UX acceptance** and optional issue QR remain pending. AUDIT-6 §5.2/§5.4 remain not requested/not implemented.

## Device/UX acceptance — pending (no radio-mode PASS claimed)

- **Stream-level baseline already established (2026-12-20, Task-113):** all 23 curated entries / 9 groups PASS from the handheld network via curl + bundled ffprobe (6 replacements PASS; qingting excluded; wrappers resolve). See [radio-acceptance.md](radio-acceptance.md) §3–§4 and its 23-entry table.
- **App UX acceptance has NOT been run**; the checklist in [radio-acceptance.md](radio-acceptance.md) §4 is the gate: source appears as **23 entries / 9 groups**, every entry audible, expected format labels, no crash/parse failure, B returns, volume keys, listen-only/sleep, TV return; plus the radio screen/now-playing/hints/cards/list wording checks in [radio-mode.md](radio-mode.md). **No radio-mode device PASS is claimed yet.**
- Planned evidence path `verification/uiux33-radio-20261220/` or later dated dir (git-ignored). Also planned for uiux33 device validation: real **uiux32→uiux33** update via the fixed updater, What's New 3 notes/About Y, source switch TV↔radio, and state restore. **Plan only.**

## Pending artifacts / publication (none claimed yet)

- **No uiux33 zip/hash/SHA256SUMS/update.json/tag/CI exists yet.** Planned set is the usual **9 assets = 7 uploaded + 2 auto**: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (keeps history + appends uiux33), reused old-name source archive (unchanged uiux16 bytes), and `tern-update.json` uploaded last. README (short) + INSTALL ship; `docs/` does not.
- **Next:** build uiux33 from the final commit (docs excluded; README ≤16,384 B; INSTALL ≤60 lines), verify zips/update JSON, write final hashes here and in release notes, publication title **`Tern TV beta 2027-01-04 — uiux33: radio listening mode (full + lean)`**, draft + 7 assets (update last), verify anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub digests, CI at the release commit; then device/UX validation (including the radio acceptance checklist) before flipping to PUBLISHED. Prepared notes: [tern-tv-beta-20270104-uiux33.release-notes.md](../release/tern-tv-beta-20270104-uiux33.release-notes.md); prepared body: [GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).

## Limits / history

- **uiux32 is still the latest published release** (release 489650078; PUBLISHED 2026-12-20T02:46:43Z; tag `uiux32` = `c6a4444`; build commit `3d40dca`; **device ALL PASS Task-110**; physical volume buttons user-confirmed; hashes unchanged). uiux31 historical PARTIAL (Task-106: update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition, fixed in uiux32); uiux30 previous ALL PASS (Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS.
- **No uiux33 hashes/tag/release/published URL/CI/device/UX claim.** `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied; docs/fixtures repo-only; README/INSTALL are short shipped pages and must not receive release logs; docs are repo-only.
- Radio mode docs: [radio-mode.md](radio-mode.md) (source convention, screen, metadata, hints, cards, list wording, limits); [radio-acceptance.md](radio-acceptance.md) (23-entry corpus, probe, checklist, format appendix, licences); [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md); [audit7-remediation.md](audit7-remediation.md) (radio follow-up); [release/README.md](../release/README.md); [uiux32-release.md](uiux32-release.md).
