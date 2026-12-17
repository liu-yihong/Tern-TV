# Tern TV — Phase 11: sticky playback strip + playback settings + add-source + log tabs + banner line (2026-12-16)

**Status: done** — follow-up fixes for the launcher log formatting and gptokeyb exit/input loss are in `docs/phase-12.md`. — `操作提示` is now a persistent 开/关 preference; SELECT toggles and saves it, and the strip no longer auto-hides. Added 播放设置 (auto-failover/aspect/bitrate/decode), add-source dialog with on-screen keyboard + local copy/URL download, `launcher.log` tab in the log viewer, and `线路 x/y` in the channel-name banner. Feature regression **23 PASS / 0 FAIL**, baseline regression **16 PASS / 0 FAIL**.

## 1. Playback control strip becomes sticky
- **Removed the 5 s auto-hide timer.** `操作提示` (`play_hints`) is now `开` / `关`, default **开**. Old `every`/`first` values migrate to `on`; old `off` stays off.
- When playback starts from the list, line picker, or auto-start and `操作提示 = 开`, the strip is shown on `file-loaded` and stays visible until SELECT hides it or playback ends. Zapping/line switching does not hide it.
- **SELECT (`z`) toggles visibility and saves the preference**: visible → hide + `play_hints=off`; hidden → show + `play_hints=on`. Pressing SELECT before the first load cancels pending auto-show appropriately.
- When `操作提示 = 关`, playback starts hidden; SELECT still shows it (and flips the setting back to 开). Leaving playback clears the on-screen strip; the next playback follows the saved preference.
- Verified: strip still visible after 6.2 s (`p11_strip_persistent_modern.png`, `p11_strip_persistent_dos.png`), SELECT hide/show (`p11_strip_hidden_modern.png`, `p11_strip_shown_modern.png`), settings saved (`play_hints=off/on`), and feature regression checks.

## 2. 播放设置 subpage
New row **播放设置** in 设置 (index 11) opens a 4-item subpage. Changes save immediately and are applied via mpv properties before every `loadfile`; aspect/bitrate/decode take effect on the next playback. Defaults preserve Phase 10 behaviour.
| Item | Values | Effect |
|---|---|---|
| 自动换线 | 开 (default) / 关 | `auto_failover=off`: failed/timed-out line goes straight to the failure dialog with `自动换线` disabled log, no next-line retry. Manual X still switches lines. |
| 画面比例 | 原始(黑边) default / 填满裁切 / 拉伸 | `keepaspect` + `panscan=1.0` for fill/crop; `keepaspect=no` for stretch. |
| 清晰度上限 | 省流 1M / 标准 2.5M / 高 5M / 最高 (default) | `hls-bitrate` cap; 最高 = `max` (unlimited). Old TVLive defaults were 2.5M/smooth; Tern keeps its prior uncapped/quality defaults. |
| 解码策略 | 画质优先 default / 流畅优先 | 流畅优先 sets `vd-lavc-skiploopfilter=nonref`; 画质优先 uses mpv default (`default`). |
- Each apply logs `playback options: aspect=… bitrate=… decode=… failover=…`; failures are logged instead of crashing. Verified: stretch + 1M + smooth applied with no errors; auto-failover off did not try line 2. Screens: modern `p11_playback_settings_modern.png`, DOS `p11_playback_settings_dos.png`, fail dialog `p11_autofailover_off_dialog.png`.
- Settings grew to **16 rows**: 操作提示 9, 音量显示 10, 播放设置 11, 扫描线 12, 启动画面 13, 清除记忆线路 14, 查看运行日志 15, 恢复默认设置 16. The 13-row scroll window still applies (`设置 1-13 / 16` → `3-15 / 16`).

## 3. Add-source dialog (`节目源 → X 添加`)
- Source picker hints now include `X 添加`; empty source lists can also open it. X on controller (`p` key) opens the dialog over the source picker.
- **On-screen keyboard**: 5×10 grid (lowercase letters, digits, `. / : _ - ? = & % + @ # ~ ,`), Y toggles uppercase, A inserts, X backspace, SELECT clears, START submits, B cancels. Input preview shows the tail of the text; errors appear under the keyboard. Test-only env `TERN_SOURCE_ADD_PREFILL` can prefill the field for automation.
- **Local absolute path** (`/…/*.m3u`): copied into `/storage/roms/TV` with the original filename/extension (a `_2` suffix is used if a different file with the same name exists; a path already under `/storage/roms/TV` is selected directly). **http(s) URL**: downloads with curl (30 s max, connect timeout 8 s), falls back to wget, writes via a `.part` file then renames; filename comes from the URL path if it ends `.m3u`/`.m3u8`, else `net_<unixtime>.m3u`. Partial files are removed on failure.
- On success the source picker reloads and selects the new file; log line `source added: <path>`. Verified local copy (`p11_add_local_done.png`), URL download (file existed at `/storage/roms/TV/p11_url.m3u`), and keyboard typing `aA` via keys (`p11_add_source_keyboard_modern.png`). DOS layout `p11_add_source_keyboard_dos.png`.
- During this work three issues were caught and fixed: render-time helper scope (`overlay_style` defined after render), Lua 5.1 file handle `tell` not available (use `seek`), and `basename()` stripping `.m3u` from imported filenames.

## 4. Log viewer second tab
- `Y` switches **运行日志 · 应用** (`tern.log`) ↔ **运行日志 · 启动器** (`launcher.log`); title and hint show the current tab. `A` refreshes the current tab; B/X/Start/SELECT return. `launcher.log` has no structured timestamps, so its lines are shown as-is (wrapped, newest first, classified by keywords).
- Verified tab switch logs `log source: launcher.log` / `log source: tern.log`, screens `p11_log_launcher_tab_modern.png`, `p11_log_app_dos.png`, `p11_log_launcher_tab_dos.png`.

## 5. Channel banner line indicator
- Channel-name banner now appends accent-coloured `线路 x/y` (from `state.lineIdx` / row count), e.g. `CCTV-1  线路 1/5`; width budget raised to 800 so names up to 20 chars still fit. Still 3 s. Screenshot `p11_banner_line_modern.png`.

## 6. Regression codified
- New `spike/p11_feature_regression.sh` (device, isolated `/tmp/tern_feat11`, 23 checks) covers hidden groups, start modes `first`/`auto`, aspect/bitrate/decode application, no option-apply failures, auto-shown sticky hints, SELECT toggles saving play_hints, absence of the old timer, list volume OSD, auto-failover off, 播放设置 subpage change, log launcher/tern tab switching, add-source local import/log, no Lua errors, no leftover mpv. It creates/removes a temporary `tern_feature_add_<pid>.m3u` in the TV folder.
- **p11 feature regression: 23 PASS / 0 FAIL** (`verification/p11_feature_regression_run.txt`). Needs `/tmp/keyinject.py` and `guovin2.m3u`; run after deploy via `dev.py run 'sh /tmp/p11_feature_regression.sh'`.
- **Baseline p4b regression: 16 PASS / 0 FAIL** (`verification/p11_full_regression_run.txt`).
- Visual evidence copied under `verification/p11_*.png`. Tests used isolated temp HOMEs; installed user state is compared against a pre-test backup and left intact.

## 7. Not in this pass
- Add-source dialog requires paths/URLs without spaces (keyboard has no space key); no source delete/rename or URL validation beyond download success.
- Log viewer extras implemented as the `launcher.log` tab only (no clear/export).
- Playback settings use Tern-preserving defaults (最高 / 画质优先), not old TVLive's 2.5M / smooth defaults.