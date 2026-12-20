# Tern TV — radio listening mode (uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`) — radio-mode acceptance ALL PASS Task-128)

**Status: uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); device validation Task-128 ALL PASS.** Final build commit `064b1ac`; full 27,485,823 B / `544ec747…`; lean 3,635,556 B / `44ea2036…`; update 964 B / `facf320d…`; SHA256SUMS 5,944 B / `6bd1d1e2…`; **CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278; radio-mode device validation Task-128 ALL PASS — update, metadata waiting/ICY, SomaFM UA, controls/TV spot PASS; state restored; uiux35 left in app/b.** uiux34 is the previous published release (release **489738077**; PUBLISHED **2026-12-20T05:33:52Z**; tag/main `uiux34` = `bf35d68`; build `c770100`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605), **but its radio-mode device validation Task-124 is PARTIAL** — 23/23 audio loaded and the SomaFM UA fix PASS, 2 metadata junk values remain (`Dance Wave!`, `Unknown`); **uiux35 fixes the metadata junk guard** (`radio_meta_candidate` on `icy-title`/`StreamTitle`/`title` + station base names). Target `Tern TV 2027.01.06 (uiux35)`, `Config.APP_SEQ = 35`, `min_seq` 18, build id `tern-tv-beta-20270106-uiux35` (release prepared; final build `064b1ac`; full 27,485,823 B / `544ec747…`; lean 3,635,556 B / `44ea2036…`; update 964 B / `facf320d…`; SHA256SUMS 5,944 B / `6bd1d1e2…`; **uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278); no open radio-mode acceptance item**) — see [uiux35-release.md](uiux35-release.md). uiux33 is the previous published release (historical PARTIAL Task-120); uiux32 previous ALL PASS.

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
- **uiux35 — metadata junk guard (`radio_meta_candidate(raw, station)`):** the same guard now applies to `icy-title`, `StreamTitle` and `title`, not just `media-title`. It rejects empty values, the **full station name or its base name** (the part before ` · `, case-insensitive), generic `Unknown`/`N/A`/`none`/`undefined`, URLs, media-extension names, and values with `?`, `#`, `&` or `=`. Real ICY titles (e.g. `Nick Drake - Fly`) still show. This rejects the device cases `dancewave-ogg` (`Dance Wave!`) and `lazaradio-ogg` (`Unknown`) that arrived via mpv `title`.
- **`media-title` fallback only for a clean `Artist - Title`** (uiux34): same candidate guard **and** it must contain `' - '`. Filenames, URLs, `Unknown`, station names and other junk are rejected.
- If nothing usable: `等待曲目信息…` + `电台直播`. Metadata availability depends on the stream's ICY/title support; a silent/unknown track is not an error.


### Per-entry HTTP User-Agent (SomaFM, uiux34)

- `radio-acceptance.m3u` adds `#EXTVLCOPT:http-user-agent=TernTV/1.0` before the SomaFM Groove Salad MP3 URL and the SomaFM Groove Salad PLS URL; `radio-acceptance.json` carries `"ua": "TernTV/1.0"` for those two entries. The existing M3U parser preserves `ua` (`src/data.lua`), and `src/tv.lua` sets mpv's `user-agent` per channel from it; the default remains `Config.DEFAULT_USER_AGENT = Mozilla/5.0`.
- Why: on the uiux33 device run SomaFM's legacy ICE endpoints returned **HTTP 403** to mpv's default `Mozilla/5.0` for `soma-groove-mp3` and `soma-pls` (all 4 PLS mirrors); curl/ffprobe with `TernTV/1.0` got 200, and SomaFM HLS passed. Only these two corpus entries are overridden; all other entries keep the default UA. Updated corpus: `radio-acceptance.m3u` 6,793 B / `5a2520f5…`; `radio-acceptance.json` 16,818 B / `2465ff8e…`.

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

- The curated **`radio-acceptance.m3u`** (23 entries / 9 groups; [radio-acceptance.json](../radio-acceptance.json)) is link-only and is the radio acceptance corpus. Its filename contains `radio`, so adding/selecting it enters radio mode; `radio-stations.m3u` does too and remains untouched/untracked. Format groups: 验收·MP3 3, AAC-LC 2, AAC+ 2, Ogg Vorbis 3, Opus 2, FLAC 2, HLS-AAC-LC 4, HLS-HE-AAC 3, 包装-M3U-PLS 2. **Current corpus (uiux34):** [`radio-acceptance.m3u`](../radio-acceptance.m3u) **6,793 B / sha256 `5a2520f59d60a272dea82426d3ecb693bec2ce78b602257dbe89885c859ab25f`**; [`radio-acceptance.json`](../radio-acceptance.json) **16,818 B / sha256 `2465ff8ea52e0d93515139173cbfcfafed322c7b130191bb2f8e98eee9f90016`**; deployed copy at `/storage/roms/TV/radio-acceptance.m3u` with the same hash. The uiux33 device run used the earlier 6,666 B / `0c48c05a…` list.
- **Regression tests:** `tests/test_radio_mode_ui.py` (21: radio list wording, modern radio screen/metadata/hints/cards/overlays, retro radio screen across themes, TV unchanged), `tests/test_radio_mode_source.py` (3: filename recognition, source switch sets/resets mode, normal source unaffected), `tests/test_radio_acceptance.py` (7: real M3U parses to 23 entries/9 groups, JSON schema/device probes, id/name/URL/group order alignment, qingting exclusions + backups, no stream audio copied, fixture existence/hashes, no ASX/hi5/gao/reference files copied).
- **Tests:** **695 tests, OK (22 skipped on Windows)** — full suite verified locally for uiux35; **SPDX check OK — all 111 covered files**; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs 975/975/6587 (unique 6588). uiux33 published artifacts unchanged: 236 full / 66 lean payload; 27,483,673 B / 3,633,382 B; update 971 B; build commit `432d63e`; **PUBLISHED 2026-12-20T04:52:46Z (release 489717150; tag/main `e0bb093`; CI green at `e0bb093`: uiux33 50583791989, main 50583786489); tag moved a6940f4→feac252→e0bb093 for tests-only fixture LF/hash fixes**; see [uiux33-release.md](uiux33-release.md). **uiux34 is PUBLISHED 2026-12-20T05:33:52Z (release 489738077; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605); final artifacts/hashes verified (full 27,484,897 B / `4b2b792b…`; lean 3,634,619 B / `ea48335d…`; update 969 B / `d71bad85…`; SHA256SUMS 5,653 B / `6633d1b6…`). uiux34 Task-124 is PARTIAL — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values (`Dance Wave!`, `Unknown`; fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`)); uiux35 device validation Task-128 ALL PASS — no full radio-mode device PASS claim.** **uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`):** final build commit `064b1ac`; full 27,485,823 B / `544ec747…`; lean 3,635,556 B / `44ea2036…`; update 964 B / `facf320d…`; SHA256SUMS 5,944 B / `6bd1d1e2…`; **uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278); no open radio-mode acceptance item.**
- **uiux33 device validation Task-120 is PARTIAL — no full radio-mode device PASS is claimed.** From the handheld run: update/list/controls/TV regression PASS; **21/23 entries played**; 2 SomaFM entries failed with HTTP 403 (default UA); metadata fallback showed media-title junk instead of the waiting state; `asiafm-hd` brief EOF auto-reconnect recovered. Both issues are fixed in uiux34 PUBLISHED; uiux34 Task-124 PARTIAL — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values (`Dance Wave!`, `Unknown`); fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 Task-128 ALL PASS. The 2026-12-20 stream probe (all 23 URLs PASS via curl+ffprobe) remains the stream-level baseline. `radio-stations.m3u` remains untracked; qingting candidates are excluded from the corpus, not deleted from research.
- **uiux35 device validation Task-128 — ALL PASS:** update uiux34 app/a → uiux35 app/b (app/b seq35 `064b1ac`; app/a uiux34; base uiux18; What's New 3 notes; update.json/app/b WHATS_NEW 964 B `facf320d…`; no app.zip); `dancewave-ogg` + `lazaradio-ogg` now show `等待曲目信息…` + `电台直播` (mpv `Title: Dance Wave!`/`Unknown` still present but filtered); `rp-aac320` real ICY **`Tom Waits - Alice`**; non-ICY SWR3/FIP/CNR-1/RTHK/SomaFM wait; SomaFM MP3 (`custom_ua=true`, `TernTV/1.0`, 220 ms) + PLS (mirror redirect, 1240 ms) PASS; controls (`电台信息` 3 rows, pause/resume, B, Y favorite, VOLUME 70→75→70) and TV spot (guovin_full `第 1 / 39 组`/`A 播放`/`5 线路`, CCTV-1 video) PASS; final state restored hashes `8bdcece1…`/`7b768e16…`/`e3b0c442…`/`50e1af56…`/`9e225af2…`; ES active, brightness 204; no repo/git edits. **Acceptance: uiux33 PARTIAL → uiux34 PARTIAL → uiux35 ALL PASS; no open radio-mode acceptance item.**

## 8. Limits / not in this pass

- **Filename convention only** (`radio` / `电台` / `广播` in basename) — there is no explicit radio toggle/source-type UI yet; renaming changes the mode.
- **No logo/artwork fetching or image pipeline**; no station logos, cover art, lyrics, seek/recording, separate history model, playlist adapters beyond the existing M3U/TXT parser, or new stream protocol. The playlist-format appendix (ASX/PLS/XSPF/JSON/plain) remains future work.
- Metadata is ICY/`StreamTitle`/`title` when the stream provides a usable value; the junk guard (uiux35) rejects station names/base names, `Unknown`, URLs and filenames; a clean `Artist - Title` `media-title` is the only fallback. Otherwise `等待曲目信息…` / `电台直播` (uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 Task-128 ALL PASS — no open item). Tracks may change from the stream; there is no offline cache.
- The corpus is link-only; streams/logos/content remain broadcasters' property. Radio mode adds no new third-party component, licence, hardware bundle or source archive. Docs/fixtures are repo-only and not shipped.
- `docs/radio-acceptance.md` is the pre-feature stream baseline plus the UX checklist; `radio-acceptance.m3u` and `radio-stations.m3u` remain the source lists. The first radio-mode pass does not claim device success until the current checklist is run on the handheld.

## 9. Trying it / test commands

1. Put the updated `radio-acceptance.m3u` at `/storage/roms/TV/` (deployed copy; **6,793 B, sha256 `5a2520f59d60a272dea82426d3ecb693bec2ce78b602257dbe89885c859ab25f`**; old uiux33 run used 6,666 B / `0c48c05a…`); add it via 节目源 → 添加节目源 (local path) or select the existing radio-named source. A normal TV-named source should not change mode.
2. Play a radio entry: the full-screen `Tern TV · 电台` view should show `● ON AIR`, `正在收听`, the station name, `正在播放` and now-playing (or `等待曲目信息…` + `电台直播`). Press B to return; SELECT for `电台信息`; `↑↓`/`L1/R1` to change stations; `←→`/`X` only on multi-address rows; `A` pause/continue; `Y` favourite; volume keys; then return to a normal TV source and confirm TV wording/layout are unchanged.
3. Off-device: `python tests/run_tests.py` (expected 695 OK, 22 skipped); targeted: `python -m unittest tests.test_radio_mode_ui tests.test_radio_mode_source tests.test_radio_acceptance -v`; SPDX: `python tools/add_spdx_headers.py --check`.

**Related:** [radio-acceptance.md](radio-acceptance.md) · [radio-acceptance.m3u](../radio-acceptance.m3u) · [radio-acceptance.json](../radio-acceptance.json) · [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md) · [uiux34-release.md](uiux34-release.md) · [uiux33-release.md](uiux33-release.md) · [audit7-remediation.md](audit7-remediation.md) · [CHANGELOG.md](../CHANGELOG.md).
