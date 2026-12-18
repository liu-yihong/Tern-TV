# Follow-up fixes after uiux6 — `uiux7` (2026-12-18)

Three issues reported after the AUDIT-2 remediation build; built as **`tern-tv-beta-20261218-uiux7`** (`Tern TV 2026.12.18 (uiux7)`).

## 1. Settings-tab underline covered the selected tab name

Root cause: in the bitmap settings modal the tabs were drawn at `y=32` (16 px glyphs occupy rows 32–47) while the 2-row underline was already at `y=46–47`, so it overlapped the bottom two glyph rows of the current tab (exactly the same class of bug as the channel group tabs fixed in uiux4). The modern ASS settings tabs (`m_tabs`, label y=86, underline y=105–109) already had clear space and were not changed.

Fix: settings tab labels now sit at **`y=30`** (glyph rows 30–45) and the underline moved to **`y=47–48`** — row 46 is a clear gap row (same rule as the channel-group tabs: label y=29, underline y=46–47). Pixel row check on device shot 93: text rows 60–91, background rows 92–93, underline rows 94–97 (1 virtual row gap; old shot 74 showed the underline over the glyphs).

## 2. `end-file reason=stop error=` in the app log — not an error

`end-file reason=stop error=` is mpv's normal end-file event after the app itself called `stop` (leaving playback with B, switching channel/line, stopping). `reason=stop` says the stop was requested; `error=` was an **empty** error field, not the word `error`. No failure occurred. Real problems show `reason=error` or `reason=eof` with a non-empty error string.

To make this obvious in the log, the handler now logs:

```
end-file reason=stop error=none (stop requested; normal)
```

Other reasons keep the form `end-file reason=<reason> error=<error|none>`. Old lines already in a log keep their original text. Device check: `20:55:16 end-file reason=stop error=none (stop requested; normal)` after pressing B in playback; 0 Lua errors.

## 3. Startup splash: readable duration, configurable, with loading detail

- **Default duration 250 ms → 1 s.** New setting **启动画面时长** (`1 秒 / 2 秒 / 3 秒 / 5 秒`, default 1) under 外观 → 启动画面 (retro themes). `TERN_SPLASH_MS` still overrides the duration for tests/automation. Any key still dismisses immediately.
- **New setting 启动画面详情** (`开/关`, default **开**): shows a pixel-styled boot card coherent with the theme: the Tern TV brand block, a stage headline (`正在读取设置…` → `正在读取节目源…` → `正在载入频道…` → `正在恢复频道…` → `准备就绪`), a 4-row checklist (`读取设置 / 读取节目源 / 载入频道 / 恢复频道`) with the real current values (theme, source, `N 个 · M 行`, selected/resume channel), a filling progress bar with percentage, and `按任意键立即进入 · N 秒`.
- With 启动画面详情 off the original compact card remains (title, current stage, source line, countdown), still using the configured duration. The splash animation redraws at ~12 fps; `/storage/roms` is not touched during it.
- Both new fields persist in `settings.txt` (`splash_seconds=`, `splash_detail=`), default correctly when absent in older settings files, and are restored by 恢复默认设置. Modern/mono still omit splash rows (the bitmap splash only exists for retro themes).

Implementation: `draw_bitmap_splash` (staged checklist + progress bar), startup splash timer/ticker, `SPLASH_SECONDS_ORDER`, `SPLASH_SECONDS_NAMES`, settings rows/parser/save/reset, atlas regeneration (898 Unifont + 898 Fusion entries; 507 UI-source chars all covered).

## Verification

- **160/160 tests** via `tests/run_tests.py`: previous 152 + new `tests/test_audit3.py` (8): settings-tab geometry (label y30, underline y47–48); stop log wording; default 1 s staged checklist/progress; detail off compact card; 3 s duration respected; any-key skip; appearance rows cycle/persist (1→2 秒, detail toggle) and A-hint behavior; modern still omits splash rows.
- Atlas `--check`: 507 UI-source chars (446 in tv.lua, 328 CJK) all present with ink in both atlases (898 entries each).
- **Device 2026-12-18 (NGP45HT, uiux7):** shot 90 = splash detail at 3 s setting mid-animation (stage `正在读取节目源…`, progress 42%, `按任意键立即进入 · 2 秒`); shot 91 = list after the splash; shot 92 = 外观 settings showing 启动画面 / 启动画面时长 3 秒 / 启动画面详情 / 频道名牌 etc.; shot 93 = settings tabs after the underline move. Default 1 s confirmed by startup log `splash: duration=1000ms detail=on`; stop log confirmed on device; 0 Lua errors. Evidence: `verification/followup-device-20261218/INDEX.md` (local, gitignored).
- **Not separately device-observed (off-device tests):** pressing any key to skip, 1 s capture (3 s setting was used for the screenshot; default 1 s verified from the log), cycling the new settings on-device. Device state restored: amber, guovin_api, CCTV-2/央视频道, ES active; release installed and hashes match.
