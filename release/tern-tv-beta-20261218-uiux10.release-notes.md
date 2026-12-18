# Tern TV beta 2026-12-18 — uiux10: clock/battery header + automatic source update

**Build:** `tern-tv-beta-20261218-uiux10` (supersedes uiux9)  
**ZIP SHA-256:** `be1a5ece04ea4bfccc4296015802eb1885bd7e2e95a4e597a5f708940f5ead6f`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; optional hardware decode default OFF).

Full detail: [docs/uiux10-features.md](docs/uiux10-features.md).

This completes the two remaining quick-win candidates from item 3. The uiux9 fixes (retro logo size, 2 h soak acceptance, previous channel, sleep timer) and uiux8 mascot adoption / AUDIT-2 work remain included.

## What changed

- **Clock + battery in the list header:** modern and retro headers show a right-hand cluster like `第 1 / 36 组  01:24  100% 充电`. Clock is local `os.date("%H:%M")`; capacity is `/sys/class/power_supply/battery/capacity`; `充电` shows when battery or AC status is `Charging`; without a battery sysfs the clock still shows. Values cache 10 s and the list repaints every 30 s (skipped in playback/splash/all modals). The source title width is now computed from the remaining space so it cannot overlap the cluster. Test path overrides: `TERN_BATTERY_CAPACITY_PATH`, `TERN_BATTERY_STATUS_PATH`, `TERN_AC_STATUS_PATH`.
- **自动更新节目源:** new 4th row in 设置 → 维护 (default 关, `auto_update=0|1`). Starts 1.5 s after launch when on, and immediately when toggled on if due. Runs `update_sources.sh` headless/asynchronously with distinct `.auto_update_progress/.auto_update_cancel` paths, so no source-picker UI and no collision with manual Y 全部更新. Parses `SUMMARY ok=N fail=M`; OK>0 writes `.auto_update_last` (6 h throttle); if the current source was OK it reloads with the tab preserved (during playback this is deferred until `finish_stop`); toast `节目源已自动更新` when the list is showing. Reset defaults clears it. `auto_update` joined `SETTINGS_TOGGLE_IDS`; description fits: `开启后最多每 6 小时自动更新全部节目源；失败保留原内容。`
- **Tests:** **182/182** — 175 uiux9 + 7 `tests/test_uiux10_features.py` (3 clock/battery: modern 83%+充电 then 42% after 31 s, retro mono 77%, clock without battery; 4 auto-update: off by default no async, maintenance toggle starts updater + turns off, startup reload + 6 h stamp skip restart, deferred reload during playback applied on B stop). Clean-copy tree 182/182. Glyph atlases regenerated: unifont/fusion 902, fallback 6660; `--check` passes 513 UI-source chars. Baseline 4/55/5 unchanged.

## Device evidence (2026-12-18, NGP45HT, amber snapshot state)

- `verification/uiux10-quickwins-20261218/shots/130_uiux10_clock_battery_amber.png` — amber header `01:21 100% 充电`; `133_uiux10_clock_battery_modern.png` — modern header `01:24 100% 充电`, no overlap.
- `131_uiux10_auto_update_row_amber.png` — maintenance row 自动更新节目源 focused, off, description fits. `132_uiux10_auto_update_on_amber.png` — toggled on with message `自动更新节目源: 开（最多每 6 小时一次）`.
- Final archive installed and hash-verified: startup `Tern TV 2026.12.18 (uiux10) start … theme=amber`; installed tv.lua SHA-256 `30b60b31b0097426b1b320c1c155890b24a523ca137a59132b517f6ae9ac8885`; shot 134.
- Real device auto-update test: toggled on at 01:22:20; log: `auto update: start` → `auto update: ok=8 fail=0` in ~5 s → `缓存已保存: guovin_api (803 频道)` → `auto update: current source reloaded (803 channels)`; `.auto_update_last` written. The entire `/storage/roms/TV` was backed up first to `.tern-uiux-test/TV_before_uiux10auto` and restored afterwards; stamp/progress removed; state restored to amber / guovin_api / CCTV-4; ES active, no processes.

## Still open

- N8 partial (tv.lua module split deferred); N16 open (third-party licence/vendor source) — publish widely only after N16.
- Medium/large item-3 candidates not started: line check, search, EPG.
- Earlier not-device-observed items: N4 single-line 60 s card; N10/N11/UX4/UX5/UX8/partial UX9/UX12; green/dos386/mono mascot sweep & idle blink; sleep-timer expiry waited out on device (harness). uiux10 clock/battery and auto-update were exercised on device.

## Install / rollback

Follow `deploy/INSTALL.txt`. State files are not in the zip. Hardware decode remains default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
