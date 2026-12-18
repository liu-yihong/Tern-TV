# Tern TV beta 2026-12-18 — uiux11: line check, English/pinyin search, volume levelling, listen-only

**Build:** `tern-tv-beta-20261218-uiux11` (supersedes uiux10)  
**ZIP SHA-256:** `a8ebf5524fe31912c8ca8d4317e475a8ba243b427700622fc44104812119570f`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; optional hardware decode default OFF).

Full detail: [docs/uiux11-features.md](docs/uiux11-features.md). EPG was explicitly deferred. Includes uiux10 quick wins, uiux9 logo fix + soak PASS + previous channel + sleep timer, uiux8 mascot, uiux7 fixes and AUDIT-2.

## What changed

- **Search — English + pinyin:** main menu → 搜索频道 (appended 6th item); 5×10 keyboard + live result count; results list with A play / B back in modern and retro. `src/pinyin.lua` + `src/pinyin_data.lua` (26,704 chars from pypinyin 0.55.0, MIT) implement the pinyin-match model: full pinyin, initials, mixed/partial final syllable, all polyphone readings, direct ASCII, punctuation/space-insensitive, matches only at character boundaries. Selecting a result also switches to its group tab. No Chinese IME; per-character readings (no phrase disambiguation). Data/licence: THIRD_PARTY §4, assets/licenses/pypinyin-MIT.txt.
- **Line check (测线):** in a channel's line picker press **Y 测线**; sequential async curl (64 KiB range, connect timeout 4 s, max-time 8 s, `time_starttransfer`) probes all lines of the current channel, labels become `线路 2 · 0.1 秒` / `· 超时`, header progress and cancel on close. Latencies persist by URL in `line_times.txt` (7 days); fastest healthy line becomes the initial choice only when no remembered goodline exists. Per-channel only (no whole-group sweep).
- **Volume levelling:** new 8th play settings row 音量均衡, default 关; mpv `af` = `dynaudnorm` when on, empty when off; applies at startup and next `play_line`. `volume_level=0|1`.
- **Listen-only mode:** new 9th play settings row 只听模式, default 关; while playing `vid=no` and backlight brightness 0 (saved original 204); B stop / fail / shutdown restore brightness and vid=auto; `listen_only=0|1`; `TERN_BACKLIGHT_PATH` test override. Force-kill while dark leaves brightness 0 until next start.
- **Tests/docs:** 192/192 (182 uiux10 + 10 `tests/test_uiux11_features.py`), clean-copy 192/192, glyph atlases regenerated (unifont/fusion 924, fallback 6638; `--check` passes 538 UI-source chars). pypinyin data MIT attributed in THIRD_PARTY §4.

## Device evidence (2026-12-18, NGP45HT, amber, guovin_full 1584 channels)

- `verification/uiux11-features-20261218/INDEX.md` + shots 140–146 + `tern-uiux11.log`.
- Search: typed `cq` (initials) → `找到 3 个频道`, results 重庆卫视 / 重庆新闻 / 新白娘子传奇; log `search: cq -> 3 channels`; A played 重庆卫视 and reached playback-restart; B stop. Retro search cctv5 is harness-covered.
- Line check: 重庆卫视 5 lines → line 1 785 ms, line 2 123 ms, lines 3–5 failed/timeout; picker shows 0.8 秒 / 0.1 秒 / 超时; 5 entries in line_times.txt (then removed with restore).
- 音量均衡 = 开: device log `playback options: ... volume_level=on listen_only=off`; no set af/vid failed.
- 只听模式 = 开: brightness 204 → 0 while playing; log `listen-only: backlight off (was 204)`, `playback options ... listen_only=on`; B stop → `listen-only: backlight restored 204`, brightness read 204, vid auto.
- Final archive installed and hash-verified: startup `Tern TV 2026.12.18 (uiux11) start — source=guovin_full … theme=amber`; tv.lua SHA `12b56211006d794b23dcb3e6db977fbb83194589d2f93bfe5eafa75452ff5c33` (screenshot 150). The snapshot resume entry references ABC News which the user's own 01:51 source update no longer has, so the smoke list fell back to CCTV-1 — expected, not a regression.
- State restored: amber, guovin_full, volume 90, auto_update=1, ES active, no processes, brightness 204; line_times.txt removed.

## Still open

- EPG deferred (not started). N8 partial / N16 open.
- Search first scope: ASCII keyboard queries; Chinese direct string works in the matcher but there is no on-screen Chinese IME; per-character pinyin only (no phrase disambiguation), ambiguous names may produce extra results.
- Line check is per-channel only; no whole-group/favourites sweep, and failed probes are shown as 超时 (a curl failure can be any network error). Listen-only battery runtime was not measured; don't kill -9 while the screen is off.

## Install / rollback

Follow `deploy/INSTALL.txt`. State files are not in the zip. Hardware decode remains default OFF; keep `tern-tv-beta-20261217.zip` for rollback.