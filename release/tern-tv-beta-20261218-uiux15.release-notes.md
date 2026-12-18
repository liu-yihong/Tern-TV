# Tern TV beta 2026-12-18 — uiux15: AUDIT-4 remediation (R1–R4, UX-K–UX-S)

**Build:** `tern-tv-beta-20261218-uiux15` (supersedes uiux14)  
**ZIP SHA-256:** `cac8e06b010792c0e68e2fa051ebfe2b3db5ad13b2e18b8cd5289fc934a96ac9`  
**Size:** 27,369,503 bytes, 194 payload files + manifest.json + manifest.sha256  
**Base:** `tern-tv-beta-20261218-uiux14`; same feature set and same hardware bundle (LuaJIT 2.1.1795877850). Hardware decode remains opt-in and default OFF.

Full detail: [docs/audit4-remediation.md](docs/audit4-remediation.md).

## What changed vs uiux14

- **Night-time (R1, UX-K, UX-L, R3):** a key during the final-minute sleep warning now **extends** the timer (`睡眠已延长 N 分钟`; re-arms the full chosen length; the warning repeats; B still stops at once) instead of cancelling it for the night. While listen-only has the screen off, the first key only wakes it for 5 s (banner + hints); presses during the peek act normally; B stops at once. The listen-only sleep warning no longer flashes the screen — it stays dark with a volume fade over the final minute, restored on extend/stop/fire. `睡眠结束后` description says exit returns to ES and lights the screen.
- **R2 — `tv.lua` split:** new `src/config.lua`, `util.lua`, `power.lua`, `linecheck.lua`, `search.lua`, `autoupdate.lua`, `overlays.lua`; `tv.lua` 4,890 → **3,170 lines**; LuaJIT main-chunk local headroom **4 → 111** (first failure at 112 appended locals; was 5). Added `tests/test_audit4_r2.py` (module loading, size, headroom guard).
- **Low UI (UX-M–UX-S):** all settings descriptions fit ≤29 chars / 480 px on retro (description y 326 on the 10-row play tab); mono draws every channel name in the 16 px fallback face (no alternating sizes); `卡顿时降低画质` values are now 关/开 with description; always-100 % splash bar removed (ticks, real values and `按任意键立即进入` stay); hint bar hides from the first zap press; `睡眠结束后` dimmed + `（需开启睡眠定时）` while the timer is off; misleading `Y 大小写` search hint removed. The new `亮` glyph was added (atlas 927 entries; 539 UI chars).
- **Verification:** **291 tests, OK (1 skipped — Windows bash launcher probe)**; clean-copy 291, OK (1 skipped); baseline 4 pass / 56 fail / 4 errors. Device (NGP45HT, amber, guovin_full, hwdec=1): UX-K first dark DOWN woke only (11:36:53; second zapped to 吉林卫视 11:36:57); 15-min listen-only timer warned 11:50:43 with brightness 0 and fade 90→81→72→63; DOWN extended 11:50:58 (`睡眠已延长 15 分钟`, shot 191), original deadline passed with mpv alive; settings shot 193; search shot 194; state restored. `verification/uiux15-audit4-20261218/INDEX.md`.
- **Still open:** R4/P10 (modified gptokeyb vendor source, full runtime licence texts); no new 2-hour soak; no Linux/CI run of the 291-test suite in this session.

## Install / rollback

Follow `deploy/INSTALL.txt`. Keep `tern-tv-beta-20261217.zip` for rollback; `tern-tv-beta-20261218-uiux14.zip` is superseded. Hardware decode remains experimental and default OFF; on this unit the saved state has `hwdec=1` (as before).
