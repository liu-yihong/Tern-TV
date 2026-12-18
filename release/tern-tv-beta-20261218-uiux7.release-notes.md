# Tern TV beta 2026-12-18 — follow-up: settings tabs, stop log, splash (`uiux7`)

**Build:** `tern-tv-beta-20261218-uiux7` (supersedes uiux6/uiux5)  
**ZIP SHA-256:** `9688531d7b12587c39ac647080fca2a78d652cbadaf9090d04625a710c84ff34`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; hardware decode opt-in, default OFF).

Three issues reported after the AUDIT-2 `uiux6` build:

1. **Settings-tab underline hid the selected tab's lower glyph rows (retro themes).** Labels were at y32–47 under an underline at y46–47. They now sit at **y30–45** with the underline at **y47–48** — a clear row 46 in between, matching the earlier channel-group-tab fix. Modern tabs already had clear space (unchanged). Verified by pixel-row measurement on device shot 93 (glyph rows 60–91, background 92–93, underline 94–97); fixed zoom in `verification/followup-device-20261218/`.
2. **`end-file reason=stop error=` in the app log is not an error.** It is mpv's normal end-file event after the app requested a stop; `error=` was an empty field. The handler now logs **`end-file reason=stop error=none (stop requested; normal)`**; other reasons keep `reason=<reason> error=<error|none>`. Device-confirmed after pressing B in playback.
3. **Startup splash** — default duration **250 ms → 1 s**, now configurable in 外观: **启动画面时长** (`1 / 2 / 3 / 5 秒`, default 1) and **启动画面详情** (`开/关`, default 开). Detail mode is a pixel-theme boot card: brand block, stage headline (`正在读取设置…` → `正在读取节目源…` → `正在载入频道…` → `正在恢复频道…` → `准备就绪`), a 4-row checklist with real values (theme, source, `N 个 · M 行`, resume channel), a filling progress bar with percentage, and `按任意键立即进入 · N 秒`. Detail off keeps the compact card. Any key skips; `TERN_SPLASH_MS` still overrides for tests; modern/mono keep no splash (per UI-UX spec). Settings persist as `splash_seconds=` and `splash_detail=` and reset with 恢复默认设置.

## Verification

- **160/160 tests** (`tests/run_tests.py`): the 152 tests from uiux6 plus **8 new** `tests/test_audit3.py` tests (settings-tab geometry, stop-log wording, default 1 s staged checklist/progress, detail off, 3 s duration, any-key skip, appearance row cycle/persist + A hints, modern omission). Pre-audit baseline unchanged: 4 pass / 55 fail / 5 errors.
- Glyph atlases regenerated for the new splash strings: 898 Unifont + 898 Fusion entries; 507 UI-source chars (446 tv.lua) all covered with ink; fallback 6664.
- **Device 2026-12-18 (NGP45HT, uiux7):** shots 90–94 in `verification/followup-device-20261218/INDEX.md`: detailed splash mid-animation (3 s setting, 42%), list after splash, 外观 rows with the new settings, fixed settings tabs, and the installed final archive; default log `splash: duration=1000ms detail=on`; stop log confirmed; 0 Lua errors. State restored to amber / guovin_api / CCTV-2 / 央视频道; ES active; installed `tv.lua` SHA-256 `220e75ad16658a945b68593999b8f3c1a164c9fe0ccabfd5dc31e15e76649006` matches the release, startup log `Tern TV 2026.12.18 (uiux7) start …`.
- Not separately device-observed (off-device tests): any-key splash skip, 1 s screenshot (3 s setting used), on-device cycling of the new settings. Modern/mono have no splash by design.

## Still open from AUDIT-2 (unchanged)

- **N8 partial:** old pre-redesign screens/dead helpers removed and retro failure falls back to modern; full `tv.lua` module split / one-renderer refactor remains deferred.
- **N16 open:** third-party licence texts and modified-gptokeyb vendor source remain as documented in `THIRD_PARTY.md` §2.6.
- Suggested new features in AUDIT-2 were not implemented. p4b/p11 device scripts were not re-run on uiux6/uiux7; the 160-test suite is the regression evidence.

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.
