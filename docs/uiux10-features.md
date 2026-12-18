# Tern TV uiux10 — quick wins: clock/battery display and automatic source update

Date: 2026-12-18. Build: `tern-tv-beta-20261218-uiux10` (`Tern TV 2026.12.18 (uiux10)`).

This completes the remaining two quick-win candidates from item 3 after the uiux9 previous-channel and sleep-timer work. Medium/large candidates (line check, search, EPG) are still not started.

## Clock + battery in the list header

Both list headers now show a right-hand cluster `第 1 / 36 组  01:24  100% 充电`:

- modern: right-aligned at x=1000, y=38, 26 px dim text; the source title uses the remaining width (`1000 - 80 - rightWidth - 24`) instead of the previous fixed 700 px so a long source name can never overlap the cluster;
- retro: right-aligned at x=508 on the 512-wide virtual canvas, added to the existing accent `第 x / y 组` / 收藏 / 最近 string; the title fit shrinks to leave 8 px before the cluster (amber/mono/绿色/dos).
- **Clock:** `os.date("%H:%M")` in the device's local time.
- **Battery:** reads `/sys/class/power_supply/battery/capacity`; if `/sys/class/power_supply/battery/status` or `/sys/class/power_supply/ac/status` is `Charging`, ` 充电` follows. With no capacity path the clock still shows alone (never `nil`). Paths can be redirected with `TERN_BATTERY_CAPACITY_PATH`, `TERN_BATTERY_STATUS_PATH`, `TERN_AC_STATUS_PATH` for tests or different power-supply naming.
- **Refresh:** values are cached for 10 s; a 30 s periodic repaint updates the list header. It is skipped during playback, splash, About, settings/source picker/log view/group picker/pickers/confirm/failure and other modal screens; no refresh is attempted over video.
- It appears on the normal list, 收藏 / 最近 / empty list header (still above the full-width empty pane). The first-run card has no list header, so no clock there.
- Regression tests: modern header has clock + `83%` + `充电` in a right pos-x=1000 text; battery file 83→42 after `advance(31)` updates the header; mono bitmap header contains clock + 77% and no 充电 for Discharging; with a missing capacity path the clock still shows.

## Automatic source update

New row: **`设置 → 维护 → 自动更新节目源`** (4th maintenance row, after 清除记忆线路 / 查看运行日志 / 恢复默认设置 so existing row positions are unchanged). Default **关**; `auto_update=1` persisted; `SETTINGS_TOGGLE_IDS` includes it so the footer shows `A 切换`.

Description under the focused row: `开启后最多每 6 小时自动更新全部节目源；失败保留原内容。` Toggling on sets `state.settingsMsg = 自动更新节目源: 开（最多每 6 小时一次）` and can start an update immediately if one is due; it is not just a next-launch marker.

### How it works

- **Trigger:** on startup 1.5 s after render when `auto_update=1`, or immediately when toggled on in settings (if not already busy and due). Throttled by `~/.auto_update_last` timestamp: at least 6 h between runs when any source was OK. A failed run writes no stamp so a later launch can retry.
- **Headless updater:** `run_subprocess_async({sh, HOME/update_sources.sh, HOME/.auto_update_progress, HOME/.auto_update_cancel})` — async, no blocking, no `sourcePicker` screen; distinct progress/cancel files so it never collides with the manual Y 全部更新 flow. It logs `auto update: start`, parses `SUMMARY ok=N fail=M` / `CANCELLED ...`; no summary → `auto update: failed (no summary)`; logs `auto update: ok=N fail=M`. Only OK>0 writes the 6 h stamp.
- **Reload:** if the current source's basename appears in an `OK <file>` line, call `load_source(PLAYLIST, true)`, preserve the current tab, show toast `节目源已自动更新` when the list is the visible page (quiet otherwise), render. If playback is active or stopping, set `autoReloadPending` and log `reload deferred until playback stops`; `finish_stop` then applies the reload with the original tab restored before the list is rendered. A reload failure is logged as `auto update: current source reload failed`.
- **Other sources:** the updater handles all eight managed sources; only the current source reload is triggered. Any failure leaves the old file in place (updater's existing behaviour).
- **Reset / off:** reset defaults sets `auto_update=false`; an in-flight run is allowed to finish when toggled off. No progress bar/toast while running (by design; log is the record).
- New tests (`tests/test_uiux10_features.py`, 7): off by default (no async calls after 2 s); row toggles, writes `auto_update=1`, footer/message, immediately starts async updater with `.auto_update_progress/.auto_update_cancel` argv, toggling off writes 0; startup update waits 1.5 s, then `complete_subprocess` with `OK main.m3u / SUMMARY ok=1 fail=0` reloads the new playlist and shows the toast, writes `.auto_update_last`; a restart within 6 h has no async call and logs `auto update: skipped`; a completion during playback does not reload mid-stream, logs the deferral, and pressing B applies it (new channel visible). Plus the 4 clock/battery tests above.

## Verification

- **182/182 tests** pass (175 uiux9 + 7 new `test_uiux10_features.py`); clean-copy verification also 182/182. Baseline 4/55/5 unchanged.
- Glyph atlases regenerated for the new strings (`自动更新节目源`, etc.): unifont/fusion **902** entries, fallback 6660; `make_glyphs_atlases.py --check` passes 513 UI-source chars.
- Device 2026-12-18 (NGP45HT, uiux10 candidate): see `verification/uiux10-quickwins-20261218/INDEX.md` — shots 130 amber header `01:21 100% 充电`, 133 modern header `01:24 100% 充电`, 131 maintenance row 自动更新节目源 focused off, 132 on. Real device auto-update test: toggling on logged `auto update: ok=8 fail=0` in ~5 s, reloaded guovin_api (803 channels), wrote `.auto_update_last`; TV directory backed up and restored, stamp removed, state restored (amber/CCTV-4, ES active, no processes).
- Still not started: line check, search, EPG (medium/large candidates). N8 partial / N16 open remain from earlier passes.
