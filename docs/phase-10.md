# Tern TV — Phase 10: playback control strip + formatted app log viewer (2026-12-16)

**Status: done** — bottom playback hint strip with 5 s auto-hide / SELECT recall / `操作提示` setting; scrollable 15-row settings; read-only formatted `tern.log` viewer. Full regression **16 PASS / 0 FAIL**.

## 1. Playback control strip
- Shown at the very bottom during playback: `A 暂停/继续   B/START 返回   X 换线   Y 收藏   L1/R1 换台   L2/R2 音量   SELECT 提示`.
- Rendered as an ASS overlay in all themes (same theme palette/font as channel banner + volume box; modern: dark panel + yellow key accents; retro: theme panel/frame/font). It sits at (26,714,972,42), below the failover message position (baseline y=700), so both can coexist.
- **Auto-show:** armed when playback starts from the list (A), from the line picker (A on chosen line), or from auto-start. It appears on the first successful `file-loaded` of that entry and hides after **5 s**. It does **not** re-arm on L1/R1 zapping or X next-line/failover (only list starts do).
- **Recall:** `SELECT` (keyboard `z`) toggles the strip while playing. The binding was added to `ALL_KEYS` (SELECT was not previously forwarded to the Lua UI). Pressing SELECT while it is visible hides it; pressing again shows it for another 5 s. SELECT also works after the timer expired.
- **New setting `操作提示` (`play_hints`):** `每次播放` (default) / `仅首次` / `关闭`, stored in `settings.txt`. `每次播放` auto-shows on every list-started playback; `仅首次` shows once per app launch; `关闭` disables auto-show (SELECT still works manually). Changing to `仅首次` resets the seen flag.
- Auto hint is cleared on stop / failure / EOF; not cleared on channel zap (it simply expires on its own).
- Verified: initial strip with channel banner (`p10_play_help_modern.png`), gone after timeout (`p10_help_after_timeout.png`), SELECT on/off (`p10_help_select_on.png`, `p10_help_select_off.png`), first-only on/off (`p10_help_first_on.png`, `p10_help_first_off.png`), no strip after L1 zap (`p10_zap_banner_no_help.png` with banner still present), DOS theme (`p10_help_dos.png`).

## 2. Settings expanded to 15 rows in Phase 10 (Phase 11 → 16 rows with 播放设置; scroll window remains)
- Two new rows: **操作提示** (index 9, after 频道名牌) and **查看运行日志** (index 14, after 清除记忆线路). 音量显示 now index 10, 扫描线 11, 启动画面 12, 清除记忆线路 13, 恢复默认设置 15.
- Both UIs show a **13-row selection-following window** (`SETTINGS_SHOW=13`); title shows the visible range, e.g. `设置 1-13 / 15` → `设置 2-14 / 15` → `设置 3-15 / 15`. Bitmap row spacing stays 22 px; modern 42 px. Footer/message positions unchanged.
- Reset defaults restores `play_hints=every` and clears the first-only seen flag.
- Verified modern screenshots `p10_settings_top_modern.png`, `p10_settings_scrolled_modern.png`, `p10_settings_hints_first.png`, after-log `p10_settings_after_log.png`; DOS `p10_settings_top_dos.png`, `p10_settings_scrolled_dos.png`.

## 3. Formatted app log viewer
- Open from **设置 → 查看运行日志** (action row). Reads `HOME/tern.log` (the app log; not launcher stderr).
- **Format:** splits `MM-DD HH:MM:SS` into a dim timestamp column; wraps message text to the theme width (modern 33 units, bitmap 23 units); shows **newest first**; colour-codes categories: playback events, UI/navigation, bench timings (dim), warnings, and errors. Startup config lines are no longer misclassified as errors (e.g. `timeout=20` is config, not a timeout event); `end-file reason=stop error=` is normal playback, `end-file reason=error` is error. Modern error/warn colours are correctly chosen for ASS BGR order (coral / amber).
- **Navigation:** ↑↓ line scroll; L1/R1 (or ←→) page; A/Enter reloads the file; B/X/Start/SELECT returns to Settings. Header/footer show `最新在前`, key hints, and `第 a-b 行 / 共 n 行`. Window is 14 display rows. Max read tail is 240 KB (older entries dropped if file huge).
- `build_log_view()` keeps both raw message content and wrapped display rows; k/m tags are computed for the active theme at open/refresh. The viewer is read-only and not live-updating; press A to refresh.
- Verified modern `p10_log_modern_final.png`; DOS `p10_log_dos_final.png`; scrolling and L1/R1 paging were also exercised in both themes. The first log test exposed that SELECT was not registered, and that a startup line containing `timeout=20` was miscoloured; both were fixed and re-tested.

## 4. Verification
- Full `p4b_regression.sh` after all Phase 10 changes: **16 PASS / 0 FAIL** — `verification/p10_full_regression_run.txt`.
- Feature tests used isolated `/tmp/tern_p10` HOME with guovin2; installed user state untouched; release built and installed hashes match manifest (see release note).
- No Lua errors; ES active; SD beyond-end count 0.

## 5. Not in this pass
- Add-source dialog and playback-settings parity (aspect / bitrate cap / decode / auto-failover toggle) remain optional follow-ups.