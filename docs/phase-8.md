# Tern TV — Phase 8: list parity + channel-name banner (2026-12-16)

**Status: done** — hidden groups, start mode (resume/auto/first), channel-name banner, About label; full regression 16/16.

## 1. Hidden groups
- New setting **隐藏分组** (stored as `hide_groups=组1|组2` in `settings.txt`, pipe-separated).
- Settings row opens a scrollable multi-select picker (all real groups, 12 per page). `A` toggles hidden/visible, `B` returns to settings; the picker uses `[x]` / `[ ]` markers and shows `已隐藏 N / M 组`.
- Hidden groups are filtered from `allRows` before `tabs` are built (also excludes their rows from 收藏/最近); current tab falls back to first available tab if hidden; works per row_mode.
- Test: hid 央视频道 + 央视付费频道; `settings.txt` contained `hide_groups=央视付费频道|央视频道`; restart startup log changed from `rows=301 tabs=37` to `rows=271 tabs=35`. Screens: `p8_settings_modern.png`, `p8_groups_picker_modern.png`, `p8_groups_picker_hidden2.png`, `p8_list_hidden_relaunch.png`, plus bitmap `p8_retro_settings.png`, `p8_retro_groups.png`.

## 2. Start mode
- New setting **启动时** (`start_mode`): `resume` 回到上次频道 (default), `auto` 直接播放上次频道, `first` 从第一个频道.
- `resume`: previous behavior (`resume.txt` exact URL selection).
- `first`: skips resume, selects the first non-virtual group's first row.
- `auto`: applies resume/first selection, then after first frame (or after the retro splash) calls `play_selected()` once; 0.35 s startup delay; cancelled by any user key; if splash is active, a key during splash skips splash and starts playback.
- Change message notes 重启生效. Verified via settings UI cycle (`p8_start_mode_auto.png`), auto-start log `auto-start last channel: CCTV-1` → `file-loaded`, and `start_mode=first` log `start mode: first channel` with stale resume ignored.

## 3. Channel-name banner
- New setting **频道名牌** (`channel_banner`, default on).
- On `file-loaded` (new channel, line switch, zap), shows a small top-left box with the channel name for 3 s; generated with ASS vector box + theme palette and font (modern: dark blue-grey palette/Liberation Sans; retro: theme bg/accent/fg + theme font). Truncates name at 20 chars.
- When off, no banner. Combined correctly with transient playback messages (volume/line): `show_play_message` now uses a shared `draw_play_overlay()` that includes banner + bottom message, with independent timeouts.
- Screens: `p8_banner_modern.png`, `p8_banner_after_timeout.png` (gone after 3.6 s), `p8_banner_off.png`, `p8_retro_banner.png` (DOS 386 box). `show_play_message` log/behavior preserved (`play message: 音量 85%`).

## 4. Settings / small cleanup
- Settings is now 12 rows in Phase 8 (Phase 9 adds 音量显示 → 13 rows): 主题, 连接超时, 记忆可用线路, 显示序号, 列表模式, 隐藏分组, 启动时, 频道名牌, 扫描线, 启动画面, 清除记忆线路, 恢复默认设置. Existing indices 1–5 preserved for regression compatibility.
- Bitmap settings row spacing compressed to 24 px (12 rows fit above footer); message placed below; modern 44 px step fits too.
- About line updated from “Phase 1d” to “Phase 8”.

## Verification
- Feature checks (temp `TERN_HOME`, guovin2): hidden groups filter/persistence, settings UI layouts in modern + DOS 386, start_mode cycle/auto/first, banner on/off/timeout in modern + DOS 386. Raw logs: `p8_parity_hidden_run.txt`, `p8_parity_start_banner_run.txt`, `p8_parity_retro_run.txt`.
- Full `p4b_regression.sh` after changes: **16 PASS / 0 FAIL** (`p8_full_regression_run.txt`).
- Installed tv.lua/bitmap/launcher match release manifest; user state restored; ES active, no player, SD beyond-end count 0.
- Release zip rebuilt (see `phase6-retro-release.txt`).

## Not in this slice
- Add-source dialog and playback-settings parity (aspect / bitrate cap / decode / auto-failover toggle) remain optional follow-ups; old TVLive never had an add-source dialog.