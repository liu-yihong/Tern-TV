# Tern TV — Phase 9: visual fixes + volume / loading / pause / failover OSDs (2026-12-16)

**Status: done** — scanline hue fix, mono tab-focus fix, top-right segmented volume OSD, connecting card, pause card, failover notice. Full regression **16 PASS / 0 FAIL**.

## 1. Fixes

### 1a. Amber / green + scanlines looked blue-ish
- Cause: `Canvas:present()` darkened scanline rows by subtracting `bit.rshift(masked_channel, 3)` in place. For R/G fields the shifted value was not byte-aligned, so the low bits leaked into the next channel (amber R=18 became R≈15 while G/B gained the leftover bits → cyan/blue cast). Blue-only DOS was unaffected because its value sat in the low byte.
- Fix (`src/bitmap.lua`): extract each channel with `bit.rshift` + mask to 0..255, darken there, then shift back. Blue channel unchanged.
- Verified: amber and green screenshots with scanlines enabled keep their hue (`p9_fix_amber_scanlines.png`, `p9_fix_green_scanlines.png`).

### 1b. 黑白 theme: active tab had no visible focus
- Cause: bitmap tab strip used `title` for the selected tab and `accent` for others; both are black in the mono palette.
- Fix (`src/tv.lua`, `draw_bitmap_list`): selected tab now gets a `focusBg` block + `focusFg` text; unselected use `accent`. In mono that is white-on-black selected vs black-on-white others. Applies to all bitmap themes (also makes DOS/amber/green selection clearer).
- Verified: before/after screenshots while switching tabs in mono (`p9_fix_mono_tab1.png`, `p9_fix_mono_tab2.png`).

### 1c. Mono ASS overlay polish (found while testing new OSDs)
- With white boxes + black text, the default ASS outline/bold made Chinese/percent glyphs look like black blobs. Boxed overlay text events now use explicit `\bord0\shad0`; mono overlay font is `Unifont` (Fusion Pixel stays for the 16px bitmap canvas).
- Verified mono volume + banner (`p9_volume_play_mono.png`) and mono list volume (`p9_volume_list_mono.png`).

## 2. Volume visual
- New setting **音量显示** (`volume_scope`): `仅播放` (default) / `播放和列表`. Stored in `settings.txt`; index 9 in the settings list; settings is now **13 rows** in Phase 9; Phase 10 adds 操作提示 + 查看运行日志 → 15 rows with a 13-row scroll window.
- Playback always shows the new volume OSD; the list shows it only when `播放和列表` is selected (otherwise list volume keeps the old toast text). Verified on modern list (`p9_volume_list_modern.png`), DOS bitmap list (`p9_volume_list_dos.png`), mono list (`p9_volume_list_mono.png`).
- Design: top-right box 380×52 at (618,24), same geometry/theme palette as the channel-name banner; vector speaker icon; `音量` label; **20 segmented blocks = 5% each**, rounded fill; numeric percentage right-aligned; 2.5 s timeout; re-trigger resets timer. Verified at 90% and 100% (`p9_volume_play_banner_modern.png`, `p9_volume_play_100.png`, `p9_volume_play_banner_dos.png`).
- Implementation: a second OSD overlay (`vol_ov`, z=12) so volume can coexist with the channel banner/messages and overlay the ASS list. For `overlay-add` bitmap lists the ASS overlay is below the bitmap, so the bitmap list draws the same box inside its canvas (`draw_bitmap_volume`) and re-renders on change/expiry. This also required triggering list redraw only for non-modern themes (modern list is ASS, so it just updates `vol_ov`).
- References used for the design: Kodi's volume bar/dial + percentage patterns, mpv's ASS volume bar (`osd_libass.c`), modern TV OSD norms (icon + bar + number, compact/transient).
- Trade-off: in the list, the top-right box temporarily covers the top-bar source/theme text (and tab strip edge) for 2.5 s; chosen to keep one consistent top-right position.

## 3. Loading / pause / failover visuals
- **Connecting/buffering card**: `play_line` creates `state.connecting` with the channel name; a centered box at y=120 shows `正在连接 <name>.` with dots advancing every 0.4 s. Cleared on `file-loaded`, stop, EOF, error/fail. Tested with a local TCP server that accepts but never responds (`p9_connecting.png` shows `正在连接 慢速频道.`).
- **Pause card**: A in playback toggles `state.paused`; a centered box `已暂停   A 继续` is drawn while paused. It persists after the banner and volume OSD expire; disappears on resume. Verified `p9_paused.png` (after waiting 3.6 s) and resume screenshot.
- **Failover notice**: `try_next_line` now shows `线路 X 无响应，正在尝试 Y/N` via the existing 2.5 s play-message slot while the next line connects. Tested with `test_fail.m3u` (line 1 dead, line 2 loads): log `failover next line 2`, message, banner and `file-loaded` (`p9_failover_notice.png`).
- About label updated to **Phase 9**.

## 4. Verification
- Full `p4b_regression.sh` after all Phase 9 changes: **16 PASS / 0 FAIL** — `verification/p9_full_regression_run.txt`.
- Fix checks (amber/green scanline, mono tabs): direct temp-HOME screenshots, listed above.
- Visual checks: modern volume list/playback/100%/pause, DOS bitmap list/playback, mono list/playback, connecting card, failover notice; screenshots in `verification/p9_*.png`.
- Settings UI: 13 rows fits modern and DOS; volume option toggles and persists (`volume_scope=both` verified in `settings.txt`; `p9_settings13_volume_both.png`).
- No Lua errors; ES active; SD beyond-end count 0.

## 5. Not in this pass
- Add-source dialog and playback-settings parity (aspect / bitrate cap / decode / auto-failover toggle) remain optional follow-ups.