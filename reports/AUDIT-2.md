# Tern TV second audit

**Date:** 2026-12-18  **Version audited:** git `e137750`, build `tern-tv-beta-20261217-uiux5`

## Summary

The update is a large step forward. Every finding from the first audit has a fix or a documented decision. The project now has git history, a licence inventory, an off-device test suite and device evidence. All 118 tests pass here too.

Testing the new version turned up three high-priority problems, two of which were introduced by fixes:

1. **Long viewing ends in a false "can't play" screen.** The app never forgets failed lines, so a few normal stream drops over an evening use up every line.
2. **Channels vanish from some groups.** Merging a channel's lines (fix F17) also merges across groups. In `guovin_full`, the sports group loses CCTV‑5, CCTV‑5+, 广东体育 and 风云足球.
3. **The playback hint bar is unreadable over bright video.** It has no background, so yellow button names disappear on yellow picture.

The UI and UX audit (new section below) found the redesign mostly delivered: one clear focus, readable lists, honest waiting cards and a calmer settings page. Its main gaps are in playback: hint bars quietly drop items (the volume hint never shows), the info card reads `H 硬解`, and zapping leaves the old channel's picture under the new channel's name.

| | High | Medium | Low |
|---|---:|---:|---:|
| Code and behaviour (N) | 3 | 5 | 8 |
| UI and UX (UX) | 0 | 4 | 8 |

## How this was checked

- I read all changed code: `tv.lua` (now 3,760 lines), `ui.lua`, `data.lua`, `library.lua`, `bitmap.lua`, the launcher, gamepad map, updater, release builder, tests and docs.
- I ran your test suite (119/118 pass) and wrote extra probes with your own harness, using five real playlists.
- I re-tested five bugs from the first audit (F1, F3, F8, F9, F15) independently; all are fixed.
- For the UI and UX audit, I reviewed 24 of your device screenshots (`verification/uiux-device-20261217/shots/`) and rendered 15 more states the device run didn't capture (buffering, empty lists, hidden groups, reset dialog, long English names, and the DOS 386, green and mono themes), then checked them against the rules in `UI-UX.md`.
- **Not done:** nothing was run on the handheld, and no project file was changed. Timings marked "PC" were measured on a desktop CPU; the handheld will be slower.

Each finding is marked **Reproduced** (I saw it happen), **Code** (clear from reading) or **Device check**.

---

## Status of the first audit

| Area | Status |
|---|---|
| F1, F3, F5–F9, F11, F13, F15, F19–F23 | Fixed |
| F2 stream recovery | Fixed, but see N1 and N4 |
| F4 background downloads | Fixed; source update and add are asynchronous and cancellable |
| F10 safe state writes | Partly: writes now use temp file + rename, but see N7 and N13 |
| F12 buffer sizes | Fixed; device soak +5 MB over 10 min |
| F14 licences | Documented in `THIRD_PARTY.md`; gaps listed in its §2.6 remain (N16) |
| F16/F17 line grouping | Fixed for failover, but introduced N2 |
| F18 decoder label | Fixed |
| F24 code size | Not yet: `tv.lua` grew from 2,239 to 3,760 lines (N8) |
| U1–U17 | Implemented; device-checked per `docs/device-uiux-20261217.md`. U2 is incomplete in playback (N3) |

---

## New findings: High

### N1. A long viewing session eventually shows "暂时无法播放" for a working channel
**Reproduced** · `tv.lua:2529-2540`, `3629`, `3655-3683` · Effort: small

The set of lines already tried (`state.tried`) and the "already reconnected once" flag (`state.retrySameLine`) are only reset when the user picks a channel. A successful reconnect does not reset them.

In the test, a 3-line channel played normally, with one stream drop every 30 minutes. After 6 drops (3 hours), the app showed `3 条线路都没有响应` and stopped, although every line had worked. Each drop also moves to a different line instead of reconnecting first.

**Fix:** after 30–60 s of stable playback on a line, set `state.tried = { [state.lineIdx] = true }` and `state.retrySameLine = false`.

### N2. Channels that appear in two groups disappear from the second group
**Reproduced** · `library.lua:130-150` · Effort: medium

`buildRows` now merges every line with the same channel name into one row, using the first group it finds. A channel listed under 央视频道 *and* 体育频道 is only shown under 央视频道.

| `guovin_full` 体育频道 | Channels |
|---|---|
| Before | 17, including CCTV‑5, CCTV‑5+, 广东体育, 风云足球 |
| Now | 13; those four are missing |

13 channel entries are lost this way in `guovin_full`. If the user hides 央视频道, CCTV‑5 disappears completely.

**Fix:** make one row per *(group, channel)* pair, but give each row every line of that channel for failover, as `lib.logicalRow` already does in per-line mode.

### N3. Playback hints are unreadable over bright video
**Reproduced** · `tv.lua:2148-2155` · Effort: small

In the modern theme the bottom hint bar is drawn as bare text with no panel and no outline. Over the test picture, `Y 收藏` vanished on yellow, and the white text was hard to read on cyan and green. The retro themes draw a box, and the UI-UX mockup had one.

![Playback hints over bright video](audit2-playback-hints.png)

**Fix:** draw `U.box(out, 24, 704, 976, 52, T.panel, T.line)` before the hints, as the info card and volume box already do.

---

## New findings: Medium

### N4. The buffering card promises to wait, then gives up after 12 seconds
**Reproduced** · `tv.lua:2129-2134`, `3703-3709` · Effort: small

With `自动换线` off, or on a single-line channel, the card says `正在等待信号恢复`. Twelve seconds later the app shows the failure screen anyway.

**Fix:** when there is no other line to try, keep waiting while data still arrives (for example, while the demuxer cache keeps growing). Give up only after a longer limit, such as 60 s, and say so on the card: `60 秒后停止`.

### N5. Holding ↑ or ↓ in playback opens about four streams a second
**Reproduced** · `tv.lua:2708-2751` · Effort: small

The fast-zap window starts at the first press, so a held button loads a stream every 0.5 s and again on the next press. A 3-second hold (42 key repeats) caused 11 `loadfile` calls. Each opens a network connection that is thrown away moments later.

**Fix:** update the channel banner on every press, but load only once no press has arrived for about 0.4 s.

### N6. Opening the source list can freeze the screen
**Reproduced (PC timing)** · `tv.lua:1262-1279`, `1463` · Effort: small

To show `N 个频道`, the source list parses every playlist that has no cache yet, on the UI thread. With eight sources (three large), the first open took 108 ms on a PC; expect several times that on the handheld. The counts are only kept in memory, so this happens again after each restart.

**Fix:** read the count from line 5 of the existing cache file, which already stores it, without loading the channels. Show `—` for sources never opened.

### N7. State files can still be lost on power-off
**Code; Device check for the file system** · `tv.lua:14-30`, `data.lua`, `library.lua` · Effort: small

Files are written to a temp file and renamed, but never synced to the card. Your own notes (`verification/device-sd-ioerror-notes.md`) show `/storage/roms` is a FAT card. FAT has no journal, so a power cut shortly after a write can still leave an empty or missing settings, favourites or resume file.

**Fix:** call `fsync` before the rename, through LuaJIT FFI (`fileno` + `fsync`). Then check `mount | grep roms` on the device.

### N8. About 450 lines of old interface code are still shipped
**Code** · `tv.lua:1588-1922` and others · Effort: medium

- The old pre-redesign screens (about 335 lines) still run if the retro renderer fails, showing old layouts and wording.
- The old `播放设置` subpage (`state.playSettings`, `play_settings_key`, its retro screen) can no longer be opened.
- `modern_chrome`, `tab_strip`, `focus_bar`, `measure_text`/`fit_text`/`wrap_text` and the `Noto Sans SC` font name serve only that old code.
- 26 functions became globals, which suggests `tv.lua` hit LuaJIT's limit of 200 local variables in one function.

**Fix:** delete the dead code, and fall back to the modern renderer if the retro one fails. Then split `tv.lua` into modules (playback, sources, settings, modern UI, retro UI).

---

## New findings: Low

| ID | Finding | Status |
|---|---|---|
| N9 | `全部分组` counts streams, not channels: 体育频道 shows `73 个` for 13 channels (`tv.lua:1289-1295`) | Code |
| N10 | With only the info card on, the first SELECT hides everything; hints need two more presses | Reproduced |
| N11 | Each retro screen update allocates about 3.9 MB and writes a 3 MB file to `/tmp`. A key press took 4.7 ms on PC versus 0.5 ms for modern, so holding the D-pad may lag in retro themes. Reuse the buffers | Reproduced (PC) |
| N12 | The info card has empty space below its 7 rows, and shows `- 软解` before the codec is known | Reproduced |
| N13 | One channel change still opens files for writing 12 times: 3 state files plus one open per log line. Buffer log lines, and skip `goodlines.txt` when unchanged | Reproduced |
| N14 | Tests need `.tools/lupa` and `.tools/*.orig.lua`, which live outside the repo. `pip install lupa` works (119/118 here), but the baseline comparison can't run from a clean copy | Code |
| N15 | Stale text: the `tv.lua` header lists settings and dialogs as "not yet"; the startup log says `Phase 1 start` and prints the `[bench]` line twice; `focus_bar` says cyan; `docs/audit-remediation.md` still marks device checks "pending" that the README marks done | Code |
| N16 | `THIRD_PARTY.md` §2.6 gaps remain (MPP, libdrm, libdisplay-info and other library licence texts). The modified gptokeyb contains vendor code whose source you don't have. Fine for private use; resolve before publishing | Code |

---

## UI and UX audit

### What works

- **Focus is never in doubt.** Every screen has exactly one yellow bar or button, and dialogs open on the safe choice (`取消` in 恢复默认设置, `重新连接` after a failure).
- **Waiting is explained.** The connecting card gives the line, the seconds waited and the limit, with `B 取消` and `→ 换下一条线路` (device 08, 18). The buffering card counts down to the line change (`8 秒后自动换到线路 2`). Updating sources on first run shows `正在更新 7/8：iptvorg_tw.m3u` with `B 取消更新` (51).
- **Feedback for every action.** `已收藏 广东民生` (17), `这个频道只有 1 条线路`, and volume and messages share one slot, so the newest replaces the older one and they never overlap (checked in the harness).
- **Lists are calmer.** Line counts are right-aligned, `►` marks the last played row, the side panel shows the full name, and `全部分组` makes 35 groups reachable in a few presses (05).
- **Settings fit on four tabs** without scrolling. Each row has a one-line explanation, and the focused value shows `← 开 →` (23, 26, 62).
- **Copy follows the plan.** The failure dialog says what happened, why, and what to try (12). The first-run, empty-favourites and reset texts match `UI-UX.md` §6 word for word.
- **Retro themes kept their character**, with an underlined tab, raised weak colours, and a boxed hint bar (37, 55, 60).

### Checked against the six rules in UI-UX.md

| Rule | Result | Evidence |
|---|---|---|
| 1. Exactly one thing looks focused | **Pass** | All 39 screens |
| 2. Light blue means state | **Pass** | Tab underline, `►`, setting values, info values |
| 3. Never colour alone | **Pass** | Focus adds fill and bold; state adds `►`, an underline or words |
| 4. Every wait shows what, how long, how to leave | **Mostly.** N4 breaks the promise on single-line channels, and UX3 shows the wrong picture while waiting | 08, 18, harness |
| 5. B always goes back one step | **Pass** in what was tested, but the add-source screen no longer shows `B 返回` (UX1) | 31 |
| 6. Nothing smaller than the Small size | **Two exceptions:** `快捷词` and its chips use 24 px (UX11) | 31, `tv.lua:1411-1416` |

### Contrast

| Pair | Ratio | WCAG AA (4.5) |
|---|---:|---|
| Modern text / key name on the panel | 16.1 / 12.7 | Pass |
| Modern text on bare video: cyan, green, white | 1.1–1.2 | **Fail** (N3) |
| Modern key name `FFD54A` on yellow video | 1.3 | **Fail** (N3) |
| DOS 386: focus text on teal / dim / accent / danger | 7.3 / 5.7 / 4.6 / 7.3 | Pass (accent is close) |
| Amber: dim / focus | 6.1 / 10.5 | Pass |
| Green: dim / focus | 9.2 / 14.4 | Pass |
| Mono: dim | 10.4 | Pass |

The only failures are text drawn straight onto video, which the N3 fix solves.

![UI evidence](audit2-ui-evidence.png)

### UX1. Hint bars silently drop their last items
**Reproduced** (device 14, 31) · `tv.lua:2149-2155`, `1435`, `ui.lua:108-119` · Medium · Effort: small

`U.hints` removes items from the end until the bar fits, as the plan said. In practice this always drops something important:

- **Playback** lists nine items, and two actions are listed twice (`↑↓ 换台` and `L1/R1 换台`, `←→ 换线` and `X 换线`). Only eight fit, so `L2/R2 音量` is never shown, on the device or in the harness.
- **Add source** lists eight items, and `B 返回` falls off. It's the only screen where leaving isn't shown.

**Fix:** give each action one entry (`↑↓ L1/R1 换台`, `←→ X 换线`), put `B` before rarely used keys, and add a test that fails if any hint list is cut on any screen.

### UX2. The info card shows `H 硬解` instead of `H.264 硬解`
**Reproduced** (device 14, 55, 56) · `tv.lua:1993-1997`, `2017` · Medium · Effort: small

mpv's `video-codec` property holds the long description (`H.264 / AVC / MPEG-4 AVC / …`). `short_codec` keeps the text up to the first character that isn't a letter or digit, so it gets `H`. Audio shows `AAC` only because its description happens to start with `AAC (`.

**Fix:** read `video-format` and `audio-codec-name`, which hold short names (`h264`, `aac`), and keep `CODEC_SHORT` for display. At the same time, show `-` instead of `- 软解` before the codec is known (N12).

### UX3. While zapping, the old channel's picture stays under the new name
**Reproduced** (device 18) · Medium · Effort: small

Device shot 18 shows `正在连接 广州综合` over the 广东民生 picture, with its logo. The log shows this lasted almost 4 seconds (`zap-to-loaded: 3930 ms`). The card names one channel while the picture and logo show another, which reads as "the switch didn't work".

**Fix:** while connecting after a channel change, cover the video with the canvas colour (an opaque full-screen rectangle under the card), or unload it with `vid=no` until `playback-restart`. Keep the channel banner on top so the new name stays visible.

### UX4. The mono theme mixes two font sizes in one line
**Reproduced** (harness) · `bitmap.lua:51`, `132-137`, `glyphs_fusion.lua` · Medium · Effort: small

The mono theme uses the 12-pixel Fusion font, but 110 of the 338 Chinese characters in `tv.lua` are missing from it (for example 类, 全, 使, 像, 素, 暂, 停, 速, 联, 络). Those fall back to the 16-pixel Unifont, so they stand out in hints, settings and messages. `全` in `SELECT 全部` also picks up a stray underline. Unifont themes look consistent because their fallback has the same size, but they also depend on that lazily loaded fallback for the same 110 characters.

**Fix:** regenerate both atlases from every string in `tv.lua`, and add a test that each Chinese character used in the UI exists in each atlas.

### UX5–UX12. Low

| ID | Finding | Evidence | Fix |
|---|---|---|---|
| UX5 | **Retro first run and hints don't match modern.** Retro first run draws the tab strip (`♦收藏 最近`) and an empty side panel behind the message, repeats `还没有节目源` twice, and leaves out `需要联网` and the `/storage/roms/TV/` line. Retro list hints say `SELECT 全部` instead of `全部分组` and leave out `L1/R1 翻页`. `UI-UX.md` §7 asked for the same content and wording in both | Harness render (green), 37 | Draw the first-run card in retro with the same three lines and no tabs; share one hint list per screen between both renderers |
| UX6 | **Empty lists offer actions that do nothing, and no way forward.** Empty 收藏 and 最近 still show `A 播放  X 线路  Y 收藏`, beside an empty side panel. `UI-UX.md` §5.6 said no hints for buttons that do nothing | Harness render | Show only `←→ 分组  SELECT 全部分组  START 菜单`, hide the side panel, and add one action, e.g. `→ 去看 央视频道` |
| UX7 | **About is written for the developer.** It shows `单进程 mpv 电视界面（Phase 16）` and `v0.42.0-UNKNOWN`, which is the mpv version, not Tern TV's. The app build (`beta-20261217-uiux5`) appears nowhere | 34 | `Tern TV 2026.12.17 (uiux5)`, `播放器 mpv 0.42`, decoder, data folder, source count, and `开源许可见 THIRD_PARTY.md` |
| UX8 | **Dialogs have a fixed height** and leave large empty areas: the failure dialog (12), the reset dialog, the first-run card (40) | 12, 40, harness | Size each card to its content: title, text, 24 px, buttons, 24 px |
| UX9 | **Raw playlist group names** appear as tabs: `Music;Religious`, `Undefined`, and long names with `(1080p)` wrap onto two lines in the side panel | Harness render (`iptvorg_us`) | Show `Music · Religious`, rename `Undefined` to `未分类`, and show the resolution as a small tag |
| UX10 | **隐藏分组 shows `显示` on every row**, which reads like a button. When some are hidden, the difference is one word | Harness render | `显示中` / `已隐藏`, with hidden rows dimmed and moved to the end |
| UX11 | **Add-source details:** `快捷词` and its chips are 24 px (under the 26 px minimum), and the right key column touches the panel edge (0 px padding against 24 px on the left) | 31 | Use 26 px; narrow the keys from 88 to 84 px |
| UX12 | **Wording.** `B 取消` (connecting) and `B 返回` (buffering) do the same thing. `Y 切换` in logs doesn't say what it switches. `解码策略` sounds like the same thing as `硬件解码`. `A 执行` in settings is vague on rows that only change a value | 08, 29, 23, harness | `B 返回列表` on both cards; `Y mpv 日志` / `Y 应用日志`; rename `解码策略` to `卡顿时降低画质`; `A 确定` only on action rows |

Findings already listed above that are also UI issues: **N3** (hint bar background), **N4** (buffering promise), **N9** (`全部分组` counts), **N10** (SELECT cycle), **N11** (retro lag) and **N12** (info card space).

### UI and UX improvements worth adding

- **Fade the hint bar after 5 seconds in playback** as an option (`操作提示：常显 / 自动隐藏`). TV guidelines fade hints so the picture is clean; the current always-on choice can stay the default.
- **Show the line state in the line picker:** `当前`, `上次可用`, or `刚才失败`. This needs nothing new beyond what N1 tracks, and prepares for 测线.
- **Put the clock and battery in the list header**, next to the group position (see the feature list).
- **Show the `收藏` tab count** (`收藏 · 6`) so it's clear at a glance whether favourites exist before switching to it.

---

## Engineering improvements

1. **Add a `requirements-dev.txt`** with `lupa`, and move the baseline snapshots into `tests/`, so the suite runs from a fresh clone.
2. **Run the tests automatically on each push.** Your GitHub build repo can do this in about a minute.
3. **Add tests for the three high findings:** a 3-hour session with periodic drops, a channel in two groups, and the hint bar having a background.
4. **One renderer, two looks.** Retro and modern still draw every screen separately. Have the retro bitmap backend reuse the modern layout code (lists, buttons, hints) with pixel sizes. This removes most of the remaining duplication.
5. **Keep a small `CHANGELOG.md`** instead of updating the README status block on every release.

## Suggested new features

These fit a handheld live-TV player and build on what already exists.

| Feature | What it does | Builds on | Effort |
|---|---|---|---|
| **上一台** (previous channel) | One button jumps back to the last channel and toggles between the two. X in playback currently duplicates → and could take this role | `state.playList`, recents | Small |
| **Clock and battery** | Time and battery level in the list header and channel banner; warn at 15% | `/sys/class/power_supply/*/capacity` | Small |
| **睡眠定时** (sleep timer) | 30 / 60 / 90 min, with a one-minute warning and B to cancel | Timers, message zone | Small |
| **Automatic source update** | If sources are over 7 days old, update in the background at startup; show `更新于 3 天前` in the source list | Async updater (already built) | Small |
| **音量均衡** (volume levelling) | Evens out loud and quiet channels with mpv's `dynaudnorm` filter. Measure CPU on the device first | mpv audio filter | Small |
| **测线** (line check) | Test the lines of the current group or favourites in the background, remember start-up time per line, and try fast lines first. The picker shows `线路 2 · 1.2 秒` | Async subprocess, goodlines | Medium |
| **搜索** (search) | Find a channel across all groups using the existing keyboard, with letters and numbers (CCTV5, TVB, HBO). Pinyin initials later | Add-source keyboard | Medium |
| **Listen-only mode** | Turn off video decoding and the backlight to save battery for news or radio-style listening | mpv `vid=no`, backlight in sysfs | Medium |
| **收藏导出 / 排序** | Reorder favourites, and export them as an `.m3u` in `/storage/roms/TV` as a backup and a compact source | Favourites, source list | Small–Medium |
| **Now and next (EPG)** | Show the current and next programme in the banner and side panel. `guovin_full` already links an EPG file (`x-tvg-url`), and iptv-org channels carry `tvg-id`. The parser currently discards `tvg-id`, so it must be kept first | Async download, cache | Large |

## Suggested order

| Step | Work | Why |
|---|---|---|
| 1 | N1, N2, N3, N4 | Small fixes for what viewers will notice; each gets a test |
| 2 | UX1, UX2, UX3, UX4 | Small playback and font fixes; UX1 and UX4 get tests |
| 2b | N5, N6, N7 | Smoother zapping and source list; safer saves |
| 3 | N8, then split `tv.lua`; UX5–UX12 alongside, since UX5 is easiest with shared layout code | Makes everything after this cheaper |
| 4 | 上一台, clock and battery, sleep timer, automatic update | Quick, visible features |
| 5 | Line check, search, then EPG | Larger features |

## Device checks

1. Leave one channel playing for two hours or more on flaky Wi-Fi. Does it keep recovering after the N1 fix?
2. Open 体育频道 in `guovin_full` and confirm CCTV‑5 is listed after the N2 fix.
3. Look at the hint bar over a bright, busy programme after the N3 fix.
4. Run `mount | grep roms` to confirm the file system for N7.
5. Time the first opening of the source list after a fresh install (N6).
6. Hold ↓ in a long list in the amber theme and watch for lag (N11).
7. In playback, check that `L2/R2 音量` now shows, and that the info card reads `H.264` or `H.265` (UX1, UX2).
8. Change channel between two slow channels and confirm the old picture is gone while connecting (UX3).
9. Open settings and a message in the mono theme and look for mixed character sizes (UX4).
