# Tern TV beta 2026-12-18 — uiux9: retro logo size, soak PASS, previous channel, sleep timer

**Build:** `tern-tv-beta-20261218-uiux9` (supersedes uiux8)  
**ZIP SHA-256:** `bd315cb4df95ea9dd5395e20aca46e87c27b5d020b35773b83ea0479f03791f1`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; optional hardware decode, default OFF).

Full detail: [docs/uiux9-features.md](docs/uiux9-features.md). The uiux8 mascot adoption and its retro logo-size correction are in [docs/mascot-adoption.md](docs/mascot-adoption.md).

## What changed

- **Retro corner logo size (user feedback):** retro canvas pixels are doubled on the 1024×768 screen, so uiux8's header `sleek ×2` was 4× screen px and looked twice as big as the modern header. uiux9 uses **retro `sleek ×1`** — the same 46×32 screen size as modern `sleek ×2` — and restores the original **52 px header** (tabs y29, underline 46–47, divider 49, panels y52, rows y57, details y58). The uiux8 59 px header/tab shift is reverted. New regression test asserts the retro header mascot is ≤24×16 virtual px and the tabs remain.
- **Soak acceptance — PASS:** NGP45HT, mono theme, `guovin_api`, CCTV-4 line 1/5, rkmpp-copy, **2 h 10 min / 131 samples**. Seven 12 s WAN outages injected by pointing the default route at an unreachable next hop (then restoring the gateway) at +5/25/45/65/85/105/125 min were all recovered on **same line 1**: 7× `end-file reason=eof error=none` → `eof reconnect same line 1` → `playback-restart`, each followed by `stable playback 30s; line-try memory reset to line 1`. Single mpv PID throughout; RSS 173.2–213.4 MB; temp 57.3–60.2 °C; no fail screen. This closes the two-hour N1 device check. Raw CSVs/log are in `verification/uiux9-mascot-soak-20261218/` (local evidence).
- **Previous channel — `START 上一台`:** START during playback toggles to the previous channel; **B still stops**. The 7-item hint bar is already full, so the chip sits top-centre (box x432–592, y30–76, between channel banner and info card), shown when hints are on and a previous channel exists. `state.lastRow` + `prevPlay={key,group}`; `play_row` remembers the channel being left; line switch/failover/reconnect call `play_line` directly and do not overwrite it. Matches key+group; no previous → `没有上一台`; previous in another group → `上一台不在当前分组`.
- **Sleep timer:** new row `设置 → 播放 → 睡眠定时`: 关 / 15 / 30 / 60 / 90 / 120 分钟 (`sleep_timer`, default 0). Viewing-session length: arms when playback starts from the list; zapping and line switches do **not** reset it; expiry stops playback and shows `睡眠定时已到，已停止播放`; setting persists and reset-defaults clears it. Settings message: `睡眠定时: 15 分钟（开始播放后计时）`.
- **Tests:** **175/175** (168 prior + 6 `tests/test_uiux9_features.py` + 1 retro-logo regression in `tests/test_mascot.py`). Clean-copy tree also 175/175. Glyph atlases regenerated: unifont/fusion 901 entries, fallback 6661; `--check` passes 511 UI-source chars. Baseline unchanged 4/55/5.

## Device evidence

- `verification/uiux9-mascot-soak-20261218/shots/120_mono_list_logo_small.png` — actual device theme mono: retro corner logo is now the same 46×32 screen size as modern; header/tabs/15 rows fine.
- `soak2h.csv` (131 samples, 0–7809 s), `soak2h-outages.csv` (7 route outages), `tern-soak.log` (7 same-line recoveries; 8 EOF reconnects incl. one pre-soak manual route-drop test) — soak run on the logo-fix candidate (`tv.lua` SHA-256 `67482c0394e64608731db491d8026f9f63eaa8a84d4149b4e00e016acdffc131`, startup still said uiux8). The final uiux9 archive adds the two features after the soak; all 175 tests and post-install smoke cover them.
- `INDEX.md` in that folder lists the post-soak device shots: small logo, previous-channel chip, settings sleep row.

## Still open

- N8 partial (tv.lua module split deferred); N16 open (third-party licence texts/vendor source) — publish widely only after N16.
- N4 single-line 60 s buffering-card device check not repeated; green/DOS386/mono mascot sweep and idle blink are off-device only (mono list screenshot is on-device); N10/N11/UX4/UX5/UX8/UX9/UX12 remaining items as in the README.

## Install / rollback

Follow `deploy/INSTALL.txt`. State files are not in the zip. Hardware decode remains default OFF; keep `tern-tv-beta-20261217.zip` for rollback.