# Tern TV — radio listening mode (uiux33 — release prepared)

**Status: implemented in uiux33; final artifacts built and release prepared — awaiting publication; NOT yet published or device/UX accepted.** Target `Tern TV 2027.01.04 (uiux33)`, `Config.APP_SEQ = 33`, `min_seq` 18, build id `tern-tv-beta-20270104-uiux33`, final build commit `432d63e`, bundle `e02791f8e6bf` — artifacts/hashes are in [uiux33-release.md](uiux33-release.md). uiux32 remains the latest published release (release 489650078; PUBLISHED 2026-12-20T02:46:43Z; tag `uiux32` = `c6a4444`; build `3d40dca`; device **ALL PASS**, Task-110; hashes unchanged). The radio acceptance corpus and checklist are in [radio-acceptance.md](radio-acceptance.md); no device/UX acceptance result is claimed for radio mode yet.

Radio mode is a presentation for **audio-only sources**. It does not add a new stream protocol or a separate application: it uses the same source loading and mpv playback, but when the source is a radio list the UI switches to radio wording, radio hints/cards and a full-screen listening screen. The original `radio-stations.m3u` remains untracked/unchanged; the curated `radio-acceptance.m3u` (23 entries / 9 groups) is the acceptance corpus.

## 1. Entering radio mode — filename convention

- **Rule:** a source file whose **basename contains `radio`, `电台` or `广播` (case-insensitive)** enters radio mode. Implemented by `Util.is_radio_source(path)` (`src/util.lua`): `basename(path):lower()` contains `radio`, `电台`, or `广播`. Examples that enter radio mode: `radio-acceptance.m3u`, `radio-stations.m3u`, `/storage/roms/TV/radio.m3u`, `我的电台.m3u`, `广播节目.txt`, `RADIO.M3U`. Examples that stay TV: `guovin_full.m3u`, `iptvorg_hk.m3u`, `channels.m3u`, `main.m3u`.
- `state.radioMode` is initialised from `Config.PLAYLIST`, set on every `load_source()` (including a malformed/empty radio-named source), reset to `false` by `clear_channels()`, and exposed to the renderers as `Ctx.is_radio()`. Switching from a radio-named source to a normal source switches radio mode off; switching back turns it on.
- **This is a filename convention, not a UI toggle or a metadata flag.** Renaming a source file changes the mode; normal TV sources are unaffected. A future release may add an explicit source type/toggle, but it is not part of uiux33. `radio-stations.m3u` remains untracked; do not use its presence as a feature claim.

## 2. Full-screen listening screen (modern + retro; all 5 themes)

When `state.radioMode` and playing, the video layer is replaced by a full-screen radio view. It is implemented for **modern** (`src/overlays.lua` `draw_radio_modern`) and **retro** (`draw_radio_retro`), covering all five themes: modern, dos386, amber, green, mono.

Layout (modern and retro share the same content/order; retro uses its themed canvas/bitmap chrome and scaled type):

- top-left accent bar and **`Tern TV · 电台`**; top-right **`● ON AIR`** in the theme accent;
- **`正在收听`**, then the **station name** (from the playing row, `playRow.name` via `ModernUI.display_name`; it is never a URL or the track title);
- accent rule; **`正在播放`**, then the **now-playing track**;
- when no track metadata is available: **`等待曲目信息…`** and the smaller **`电台直播`**; when a real track is known, `电台直播` is hidden;
- a small equalizer bar motif in the accent colour (no artwork/logo — there is no image pipeline). The existing **1 Hz redraw** refreshes metadata; a new track appears without a separate timer.

### Now-playing metadata rules

- Reads mpv `metadata` keys **`icy-title`, `StreamTitle`/`streamtitle`, `title`** case-insensitively (Lua tables and the Python/harness userdata path are both handled).
- Cleans `StreamTitle='…'` / `StreamTitle="…"` wrappers and surrounding quotes/whitespace.
- **`media-title` fallback only when clean:** used only if it is non-empty, not a URL (`scheme://` or `//`), and not equal to the station name. A URL or the station name is never shown as the track.
- If nothing usable: `等待曲目信息…` + `电台直播`. Metadata availability depends on the stream's ICY/title support; a silent/unknown track is not an error.

## 3. Hints and controls (radio)

Radio uses its own compact hint set; TV hints are unchanged.

- Modern radio hint row: **24 px type / 16 px gap** in the same 12..1012 panel, fitting 7 items; retro uses **18 px** in its bitmap hint row.
- Items: `↑↓ L1/R1 换台`; **`←→ X 换地址`** only when the current row has more than one address; `A` → `暂停` (or `继续` when paused); `Y 收藏`; `B 返回列表`; `SELECT 信息` / `隐藏`; `L2/R2 音量 · 同按 静音`.
- Existing behaviour remains on top of the radio screen: paused state, listen-only/sleep, play messages, volume/mute OSD; B returns to the list; A toggles pause/continue; Y toggles favourite; SELECT shows/hides radio info.
- **TV mode keeps its original hints** (e.g. `A 播放`, `X 线路`, `B 返回`, and the multi-line wording); radio hints are selected only when `is_radio()` is true.

## 4. Connecting/buffering cards and stats

- **Connecting card:** station name + `正在连接`; with multiple addresses `地址 n/m，已等待 … 秒（最多 … 秒）` and `→ 换下一个地址`; with a single address the `n/m` part is omitted (`已等待 … 秒（最多 … 秒）`) and no address-switch hint is shown. `B 返回列表` remains.
- **Buffering card:** `n 秒后自动换到地址 n` / `现在换地址` for multi-address radio; single-address has no address-switch hint. TV wording stays `线路 …` / `换下一条线路` / `现在换线`.
- **TV-only channel banner is suppressed in radio mode** (no TV channel banner over the listening screen).
- **Info card:** radio uses **`电台信息`** with only **`音频` / `网速` / `缓冲`** rows, in a smaller box (height 176; 214 with sleep remaining), instead of TV's seven-row `播放信息` (画面/视频/音频/网速/缓冲/丢帧/音画同步). TV stats at 598,24 / 402 wide remain unchanged.
- Paused/listen-only/sleep/playMsg/volume-mute overlays continue to draw above the listening screen (tested).

## 5. List wording in radio mode

Radio changes only the wording of the existing list; layout/navigation are shared with TV.

- header right: **`电台 · 第 x / y 组`**, `电台 · 收藏`, or `电台 · 最近` (prefix `电台 · `; clock text still follows);
- footer: **`A 收听`** (instead of `A 播放`); other radio footer hints keep `X 线路`, `Y 收藏`, etc.;
- row value for multi-address radio: **`N 个地址`** (TV: `N 线路`); side panel: **`N 个播放地址`**, and with goodline preference `优先第 n 个` (TV: `条线路` / `优先第 n 条`);
- empty states: `所有播放地址已隐藏。按 START → 设置 → 维护 恢复。`, `还没有收藏。在电台上按 Y 即可收藏。`, `还没有播放记录。听过的电台会出现在这里。`, `这个分组没有电台。`
- **TV wording is unchanged** in all the same places (tests cover the unchanged TV wording).

## 6. Glyphs, themes, and code footprint

- **`曲` (U+66F2, decimal 26354) is promoted from fallback to Unifont + Fusion** so the radio heading (`正在播放` etc.) renders in every theme without fallback; the fallback atlas drops that entry.
- Glyph atlas entries: **975 / 975 / 6587** (Unifont / Fusion / fallback; **unique 6588**, total unchanged). 21 application source modules; `src/tv.lua` 2,400 lines.
- All five themes are covered by radio tests: modern + retro `dos386`, `amber`, `green`, `mono`. Theme colours come from the existing overlay theme table; no new theme, font family, image/logo or asset pipeline.

## 7. Acceptance corpus mapping and verification

- The curated **`radio-acceptance.m3u`** (23 entries / 9 groups; [radio-acceptance.json](../radio-acceptance.json)) is link-only and is the radio acceptance corpus. Its filename contains `radio`, so adding/selecting it enters radio mode; `radio-stations.m3u` does too and remains untouched/untracked. Format groups: 验收·MP3 3, AAC-LC 2, AAC+ 2, Ogg Vorbis 3, Opus 2, FLAC 2, HLS-AAC-LC 4, HLS-HE-AAC 3, 包装-M3U-PLS 2.
- **Regression tests:** `tests/test_radio_mode_ui.py` (21: radio list wording, modern radio screen/metadata/hints/cards/overlays, retro radio screen across themes, TV unchanged), `tests/test_radio_mode_source.py` (3: filename recognition, source switch sets/resets mode, normal source unaffected), `tests/test_radio_acceptance.py` (7: real M3U parses to 23 entries/9 groups, JSON schema/device probes, id/name/URL/group order alignment, qingting exclusions + backups, no stream audio copied, fixture existence/hashes, no ASX/hi5/gao/reference files copied).
- **Tests:** **695 tests, OK (22 skipped on Windows)** — full suite verified locally; **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588). Final zips `--verify` OK (236 full / 66 lean payload; 27,483,673 B full / 3,633,382 B lean); update JSON 971 B; final build commit `432d63e`; see [uiux33-release.md](uiux33-release.md).
- **Device/UX acceptance of radio mode is pending — no radio-mode device PASS is claimed.** The 2026-12-20 device probe established all 23 stream URLs PASS via curl+ffprobe (see [radio-acceptance.md](radio-acceptance.md) §3–§4); the app UX checklist there is the acceptance gate and has not been run. `radio-stations.m3u` remains untracked; qingting candidates are excluded from the corpus, not deleted from research. Release is prepared but not published; no tag/CI/device/UX claim.

## 8. Limits / not in this pass

- **Filename convention only** (`radio` / `电台` / `广播` in basename) — there is no explicit radio toggle/source-type UI yet; renaming changes the mode.
- **No logo/artwork fetching or image pipeline**; no station logos, cover art, lyrics, seek/recording, separate history model, playlist adapters beyond the existing M3U/TXT parser, or new stream protocol. The playlist-format appendix (ASX/PLS/XSPF/JSON/plain) remains future work.
- Metadata is whatever mpv exposes (`icy-title`/`StreamTitle`/`title`); stations without ICY show `等待曲目信息…` / `电台直播`. Tracks may change from the stream; there is no offline cache.
- The corpus is link-only; streams/logos/content remain broadcasters' property. Radio mode adds no new third-party component, licence, hardware bundle or source archive. Docs/fixtures are repo-only and not shipped.
- `docs/radio-acceptance.md` is the pre-feature stream baseline plus the UX checklist; `radio-acceptance.m3u` and `radio-stations.m3u` remain the source lists. The first radio-mode pass does not claim device success until the current checklist is run on the handheld.

## 9. Trying it / test commands

1. Put `radio-acceptance.m3u` at `/storage/roms/TV/` (deployed copy; 6,666 B, sha256 `0c48c05a0b9756535d277d28f18ab0f5bf74c85930dd74f027e5238395ac07fe`); add it via 节目源 → 添加节目源 (local path) or select the existing radio-named source. A normal TV-named source should not change mode.
2. Play a radio entry: the full-screen `Tern TV · 电台` view should show `● ON AIR`, `正在收听`, the station name, `正在播放` and now-playing (or `等待曲目信息…` + `电台直播`). Press B to return; SELECT for `电台信息`; `↑↓`/`L1/R1` to change stations; `←→`/`X` only on multi-address rows; `A` pause/continue; `Y` favourite; volume keys; then return to a normal TV source and confirm TV wording/layout are unchanged.
3. Off-device: `python tests/run_tests.py` (expected 695 OK, 22 skipped); targeted: `python -m unittest tests.test_radio_mode_ui tests.test_radio_mode_source tests.test_radio_acceptance -v`; SPDX: `python tools/add_spdx_headers.py --check`.

**Related:** [radio-acceptance.md](radio-acceptance.md) · [radio-acceptance.m3u](../radio-acceptance.m3u) · [radio-acceptance.json](../radio-acceptance.json) · [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md) · [uiux33-release.md](uiux33-release.md) · [audit7-remediation.md](audit7-remediation.md) · [CHANGELOG.md](../CHANGELOG.md).
