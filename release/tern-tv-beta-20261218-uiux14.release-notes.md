# Tern TV beta 2026-12-18 — uiux14: AUDIT-3 remediation (P1–P10, UX-A–UX-J)

**Build:** `tern-tv-beta-20261218-uiux14` (supersedes uiux13)  
**ZIP SHA-256:** `d9a83c9fef3500ec4b70e2fe6b742169a415e0fe26db772fc1305b12732ed716`  
**Size:** 27,349,314 bytes, 186 payload files + manifest.json + manifest.sha256  
**Base:** uiux13 (uiux12 features + hardware bundle rebuilt with LuaJIT 2.1 tip). Same feature set; hardware decode remains opt-in and default OFF.

Full detail: [docs/audit3-remediation.md](docs/audit3-remediation.md).

## What changed vs uiux13

- **P1 — screen can no longer stay black after a listen-only crash:** `.backlight_saved` is written before the screen is blanked, restored at app start and by the launcher exit trap; 0 is never accepted as the original (max_brightness/2 fallback). **P4/UX-F/UX-J:** sleep-end setting 停止播放/退出 Tern TV, last-minute `即将停止 · 按任意键继续` warning (any key cancels), listen-only keeps the screen dark after a sleep stop, `只听模式 · 屏幕将在 3 秒后关闭 · B 停止` warning, 5 s wake-on-key peek, and `睡眠 N 分钟` in the info card and banner.
- **P2 — retro tests are trustworthy again:** `TERN_FRAME_PATH` redirects the bitmap frame into each test root; a Windows UCRT `ffi.C` shim makes the real bitmap write work on this host; every boot fails on `retro bitmap render unavailable`; the seven Windows-passing-only tests now read `_BITMAP_TEXTS`. **P5/P8/UX-C:** line-check curl sends the same `-A`/`-e` as playback; `不支持测速` for non-http(s); `超时` vs `失败`; IPv6 hosts; `最快` and healthy-first display order (display→original map); expired `line_times.txt` entries pruned.
- **P6/P9/UX-A:** auto reload preserves focus (immediate + deferred); auto/manual updates share one busy flag (`正在自动更新…`); **搜索频道 is the first START menu item** and the last query is remembered. **Low UI:** UX-B mono side-panel outline; UX-D retro search padding + whole-name 16 px fallback; UX-E real splash state (`准备就绪`, all ticks, 100 %); UX-G no hint bar behind the connecting card; UX-H zap cover + `→ name` banner through the 0.4–0.7 s gap; UX-I retro pinyin help line.
- **P3** was fixed in uiux13 (gate3a-mpv rebuilt with LuaJIT 2.1 tip, `LuaJIT 2.1.1795877850`). **P10 partial:** new MPP-Apache-2.0, MPP-MIT, libdrm-MIT and libdisplay-info-MIT texts under `ports/tern-tv/licenses/`. Glyphs regenerated: unifont/fusion 926, `--check` 540 chars.
- **Verification:** **255 tests, OK (1 skipped — Windows bash launcher probe)**; clean-copy 255 OK (1 skipped); old menu/splash/listen-only/picker tests updated for the changed behaviour. Device (NGP45HT, amber, guovin_full, hwdec=1): startup 240 ms / render 50 ms; menu shot 181 shows 搜索频道 first; listen-only 3 s warning → brightness 0 + saved 204 → `kill -9` hardware mpv → rc=137 stock fallback → `recovered saved backlight 204 after unclean exit`; 5 s peek → 0; 15-min sleep timer: `睡眠 15 分钟` banner + info card, `即将停止 · 按任意键继续`, stop-to-list 40 ms; state restored hash-identically, ES active, no processes, brightness 204. Evidence `verification/uiux14-audit3-20261218/INDEX.md` (local).
- **Still open:** P7 `tv.lua` module split (deferred; ~4,821 lines); gptokeyb vendor source + complete per-library licence coverage; no Linux/CI run of the new suite in this session (WSL unavailable).

## Install / rollback

Follow `deploy/INSTALL.txt`. Keep `tern-tv-beta-20261217.zip` for rollback; `tern-tv-beta-20261218-uiux13.zip` is superseded. Hardware decode remains experimental and default OFF; on this unit the saved state has `hwdec=1` (as before).
