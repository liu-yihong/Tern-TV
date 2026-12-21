# 26.12.21 device validation — real update, X1 double-tap START, X4 wake/mute/padding (Task-170)

**Verdict: Update PASS; X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; X2 normal ICY quick PASS; multi-address radio hints PASS. No FAIL.** Limits: all input was uinput key injection (keyinject/keyseq), not a physical gamepad press; single-tap delay measured via injection process timing; double-tap tested at 0.18 s gap; Ogg real-stream title+artist and FLAC remain as Task-167 (no re-run); real Wi-Fi radio-off still open. No repo edits. Actual post-update baseline restored.

Evidence: [report.md](report.md) · [summary.csv](summary.csv) · [x1-summary.csv](x1-summary.csv) · [x4-summary.csv](x4-summary.csv) · `audit10-26.12.21-evidence.tar.gz` (3,868,008 B) + extracted `audit10-26.12.21-evidence/` (screenshots `shots/`, logs, JSON).

## 0. Baseline and final state

- **Pre-task actual baseline:** app/a **26.12.20b**, app/b **26.12.20c**, base18; ES active; no Tern/mpv; brightness 204; route 192.168.0.1; settings `a6464cd6…e4c5`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `63c76bbc…052b`, resume `0b97d9d0…7845`; dos386, vol 80, play_info off, hwdec 1, play_hints off, channel_banner 1, listen_only 0, sleep_timer 0, source iptv4_2, watch 541 s + history 3590. Backup `/storage/roms/.tern-uiux-test/pre-26.12.21-update-rollback/`, tar sha **`f1e3eafa711be586fbf0833cd9a022c9220509ee46d9c0a1e4a8d64a53e621aa`**.
- **Post-update actual slot result:** **app/a 26.12.21**, **app/b 26.12.20c** (expected inactive slot). Final `sha256sum -c` all OK; same settings/watch; ES active; brightness 204; route 192.168.0.1; no Tern/mpv/gptokeyb procs; temp multi fixture removed; `radio-acceptance` untouched. See §6.

## 1. Real update 26.12.20c → 26.12.21 — PASS

| Check | Observed |
|---|---|
| Old | 26.12.20c app/b; About `Tern TV 26.12.20c`; 20:19:01 `selfupdate: available build=tern-tv-26.12.21 bytes=3650934` |
| Install / restart | ready **20:19:08**; restart requested **20:19:13**; `resume_once` = `build=tern-tv-26.12.20c / list`; stub `run app/a (build=tern-tv-26.12.21 seq=26122101)` |
| After restart | **app/a 26.12.21 seq26122101 commit eed65a7**; **app/b stays 26.12.20c seq26122003**; app/a SOURCE `26.12.21 full`; app/b SOURCE `26.12.20c full`; start log `20:19:14 Tern TV 26.12.21 start — source=…/iptv4_2.m3u … theme=dos386`; `started updated build 26.12.21 (notes)`; old bundle cleanup OK; no app.zip; **lua_errors 0**, hw_fallback 0 |
| About | `Tern TV 26.12.21 · 完整版`; **`发布于 2026-12-21`** — **no 当天第 N 版**; `程序: app/a · 26.12.21`; shot `08_about_26.12.21_overview.png` |
| What's New | `已更新到 Tern TV 26.12.21` + 3 notes (`电台 START 单击回到上一台，双击熄屏；熄屏后任意键亮屏。` / `Ogg 电台会显示“歌手 - 曲名”；电台信息卡标注 L2+R2 静音。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`); no old transition line; shot `06_whatsnew_26.12.21_a.png`; available dialog with same 3 notes `03_available_26.12.21.png` |
| Metadata | `.selfupdate/update.json` **978 B sha `6ca7dcc1643494f5b78af5c801b1e5da8a324a3b9e83e93ad616d70d69477e62`**; **app/a/WHATS_NEW.json 978 B same sha**; marker **`tern-tv-26.12.21`**; no app.zip/resume_once/trial/bad/rolled/gate3a-mpv.old |
| Rollback | maintenance row `回退到上一版本 26.12.20c` → dialog **`回退到 26.12.20c？` / `当前版本 26.12.21 将不再自动启动。`**; **cancelled**; app/a 26.12.21 + app/b 26.12.20c unchanged; `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.20c.png`, `11b_rollback_cancelled.png` |

Note: first rollback attempt navigated to the row after `回退到上一版本` (wrapped to `清除记忆线路`); it was cancelled and is **not** rollback evidence (`10_maintenance_row.png`). Corrected run with down×7 produced the dialog above. Update log: `update-tern.log`, `update-stub.log`, `01-update.txt`; rollback log `rb-tern.log`.

## 2. X1 — radio START single/double-tap, dark/peek/pending, TV — PASS

Radio-acceptance MP3 group: REPLAY NEWS (row 1, single-address), SomaFM Groove Salad (row 2). App 26.12.21, theme dos386, hwdec1, play_info off, play_hints off. Input via `/tmp/keyseq.py`: uinput keyboard, first press at 0.5 s after process start, hold 0.08 s, inter-press gap 0.18 s (`q,q`), `q,x` gap 0.15 s, `q,q,x` gap 0.18 s; single `q` via same keyseq. Timings from keyseq process start minus 0.5 s nominal setup; counts/actual plays from `x1-ui-tern.log`. Raw: `x1-ui-meta.json`, `x1-ui-progress.log`, `x1-ui-tern.log`, `x1-ui-launcher.log`, `x1-tv-*`.

| Test | Observed | Result |
|---|---|---|
| Play REPLAY → DOWN SomaFM | plays 20:22:47 REPLAY, 20:22:56 SomaFM; previous=REPLAY | setup |
| **Single START** (on SomaFM) | play logged **20:23:09 → REPLAY NEWS**; play delta 1; delay **0.928 s after keyseq start ≈ 0.428 s after nominal press** (0.35 s timer + keyseq/poll overhead) | **PASS** — goes previous after ~0.35 s tap window |
| **Double START** (`q,q` 0.18 s) on REPLAY | warning `20:23:15 listen-only: warning shown; screen off in 3 s` **0.733 s after keyseq start**; **play delta 0**, last play still REPLAY (no previous); warning count 1 | **PASS — screen-off, NOT previous** |
| START during warning pending | pending: extra q → `warn_delta 0`, `play_delta 0`, brightness stayed 204; dark 1.13 s later | **PASS pending no-op** |
| Dark (0) then START | brightness **61** (peek), `peek backlight 61`, `screen woken for 5 s`, warn/play unchanged; screenshot `x1_peek_dos386.png` | **PASS — any key wakes, no tap timer** |
| START during peek | brightness **0** immediately; `radio screen-off: re-dark during peek`; no new warning; play delta 0; stayed 0 after 5.5 s | **PASS** |
| B while dark | brightness **204**; `backlight restored 204`; `stop-to-list: 30 ms`; trim 1; `.backlight_saved` absent; list; `x1_list_after_B.png` | **PASS** |
| **Stop during tap window** (`q,x` 0.15 s) | play delta **0**; no warning; stop-to-list 30 ms; trim; waited 3 s — no delayed previous; play line stays 20:23:32 REPLAY | **PASS — no previous** |
| **Stop during pending** (`q,q,x` 0.18 s) | warning count +1 at 20:23:52; B stopped same second: stop-to-list 30 ms, trim 1, brightness **204**; no dark after 3.5 s, no `.backlight_saved`, play delta 0 (no previous); list q opens menu (`menu open`, +1) → radioDark cleared | **PASS — no dark/previous** |
| Radio chip + hints (DOS386) | `x1_radio_hints_dos386.png`: chip **`START 上一台 · 双击熄屏`**, readable new glyph **击**; bottom **6 items** `↑↓/L1/R1 换台 A 暂停 Y 收藏 B 返回列表 SELECT 信息 L2/R2 音量` — **no START, no X 换线** | **PASS** |
| Radio chip + hints (modern) | `x4_radio_hints_modern.png`: same chip `START 上一台 · 双击熄屏`; bottom 6 items, no START | **PASS** |
| TV single START | CCTV-1 (20:24:31) → DOWN CCTV-2 (20:24:37) → START: play **20:24:44 back to CCTV-1**, same line/URL (strings differ only timestamp); delay **0.621 s after keyseq start ≈ 0.121 s after nominal press** — **immediate, no 0.35 s wait**; play delta 1 | **PASS** |
| TV chip + hints (DOS386) | `x1_tv_hints_chip_dos386.png`: chip **`START 上一台`**; bottom 7 items incl `←→ X 换线`, `L2/R2 音量 · 同按 静音`; no 熄屏 | **PASS** |
| TV hints (modern) | `x4_tv_hints_modern.png`: 7 items all fit (换台, 换线, 暂停, 收藏, 返回, 信息, L2/R2 音量 · 同按 静音); chip only when previous exists (no previous in this single-channel run) | **PASS** |
| List q | `menu open` logged after pending stop; list q unchanged | **PASS** |

- **Single tap delay:** radio play logged 0.93 s after keyseq process start; subtracting 0.5 s uinput setup gives ~0.43 s (timer 0.35 s + dispatch/log/poll); TV same measurement 0.62 s → ~0.12 s (immediate). The ~0.31 s radio-vs-TV difference confirms the timer. Single tap delay is perceptible only as the intended 0.35 s window.
- **Multi-address radio bottom row (7)**: no acceptance station has >1 URL (all 23 single-URL). Created temp TXT fixture `/storage/roms/TV/radio-audit10-multi.txt` (TXT `name,url1#url2`; note M3U parser accepts only one URL per EXTINF) with 2 lines; app played **`Audit10 Multi line 1/2`**; `x1_radio_hints_multi.png` shows chip `START 上一台 · 双击熄屏` and **7 bottom items** `↑↑↓ L1/R1 换台 ←→ X 换地址 A 暂停 Y 收藏 B 返回列表 SELECT 信息 L2/R2 音量` — no START. Fixture removed; source restored. Raw `multi-progress.log`, `multi-tern.log`, `multi-meta.json`.
- Physical gptokeyb/gamepad timing was not tested (all uinput injection, as in Task-167); keyseq gaps 0.15/0.18 s are comfortably inside 0.35 s; real controller latency/tap speed may vary. A **real** double-tap slower than 0.35 s would become two separate single taps (first possibly switching previous) — the intended trade-off; no debounce beyond 0.35 s.

## 3. X4 — warning texts, info card mute row, padding, TV hints — PASS

| Check | Evidence | Result |
|---|---|---|
| Radio START warning, DOS386 + modern | `x4_warn_radio_dos386.png`, `x4_warn_radio_modern.png`: exact **`熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止`**; one line inside widened box, clear margins both themes | **PASS fit** |
| Listen-only warning, modern + DOS386 | `x4_listen_modern.png`, `x4_listen_dos386.png`: exact **`只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止`**; fits box both themes; B after screenshot returns brightness 204 | **PASS fit** |
| Radio info card (SELECT→both) — modern | `x4_radio_info_modern.png`: lower-left `电台信息`, rows 音频/网速/缓冲 + **4th row `L2+R2 同按 静音`**; card clear of ON AIR/station/bottom hints; bottom hint `SELECT 隐藏` + `L2/R2 音量`; no overlap | **PASS** |
| Radio info card — DOS386 | `x4_radio_info_dos386.png`: same 4 rows incl **`L2+R2 同按 静音`**; lower-left; fits above hint bar; no clipping/overlap | **PASS** |
| Radio info card with sleep — modern | `x4_radio_info_modern_sleep.png` (`sleep_timer=1` synthetic test value): 4 rows + **`睡眠 1 分钟`** 5th row in taller card; no overlap with hints/station bars | **PASS** |
| Modern hint left padding — radio | `x4_radio_hints_modern.png`: panel border starts x=12/13 (inner 14); text origin x=20 in code (8 px from panel x=12); measured first bright glyph pixel **x=23** (glyph bearing) both radio & TV; old row started at x=12 | **PASS** |
| Modern hint left padding — TV | `x4_tv_hints_modern.png`: first bright glyph **x=23**; same 8 px spec | **PASS** |
| Radio bottom hint | all radio hint shots: **`L2/R2 音量`** still present; mute chord only in info card; no `同按 静音` on bottom row | **PASS** |
| TV 7 hints fit | `x4_tv_hints_modern.png` + `x1_tv_hints_chip_dos386.png`: all 7 items incl `L2/R2 音量 · 同按 静音` fit at 1024 width; modern glyphs clear of left border | **PASS** |

- `x4-ui-meta.json`: modern overlays `hints` then `both`; warning shown; after B brightness 204 + trim1; modern listen warning at play; sleep armed; TV `hints`; DOS listen warning; lua errors 0 in all five logs. `play_hints`/`play_info` temporarily toggled by SELECT; restored from backup.
- **X2 quick normal ICY:** RP Main Mix AAC-LC (group2 row2) played 20:28:47; launcher `icy-title: Queens of the Stone Age - I Never Came`; screen `x2_rp_icy_quick.png` shows `Queens of the Stone Age - I Never Ca…`; normal ICY still works. Real Ogg/Opus streams not retested (Task-167: no tags; screen waiting); FLAC not retested (Task-167 absent, no guard).
- **X3 no guard** by design; no long FLAC run this task.

## 4. Limits

- All input via uinput key injection (`keyinject_a5.py`, `keyseq.py`); physical gptokeyb/gamepad START press-release + real human double-tap timing not tested. Keyseq press starts at 0.5 s and hold 0.08 s; gap 0.18 s; real controller latency could alter effective gap vs 0.35 s window.
- Single-tap delay derived from keyseq process start − 0.5 s setup and 20 ms log polling; it includes dispatch/log overhead. Radio play logged 0.93 s, TV 0.62 s; timer itself is 0.35 s per code. No high-speed logic analyzer measurement.
- `returned=False` in x1-ui log for TV is a string-compare artifact: p1/p3 differ only in leading timestamp (20:24:31 vs 20:24:44); channel/line/URL are the same CCTV-1.
- Multi-address radio required a temp TXT fixture (acceptance has no multi-URL station; M3U parser reads one URL per EXTINF). TXT shows `←→ X 换地址` (radio wording) and 7 bottom items; fixture removed after capture.
- Info card with sleep used synthetic `sleep_timer=1` (menu minimum 15–120 min); sleep row verified visually, not a real 1-min wait. Modern info card + sleep captured; DOS sleep row not separately captured.
- Padding measured from screenshot bright-ink pixels: first glyph ink x=23, panel border x=12/13; text origin x=20 per code. Glyph `↑↓` has 3 px internal bearing, so ink gap is ~9–10 px from outer border; requirement “~8 px left padding (text x=20 vs panel x=12)” is met by code + pixel check.
- First rollback navigation attempt opened `清除记忆线路？` (wrapped row) and was cancelled; corrected run captured target `回退到 26.12.20c？` and cancelled. Update screenshot names: `10_maintenance_rollback_row.png`; ignore `10_maintenance_row.png`.
- No 2h soak; real Wi-Fi radio-off still open; no repo edits; acceptance/radio URLs unchanged; ES stopped during tests, restored active.

## 5. Evidence index

- Root: `report.md`, `summary.csv`, `x1-summary.csv`, `x4-summary.csv`; `audit10-26.12.21-evidence.tar.gz` + extracted `audit10-26.12.21-evidence/`.
- Update: `01-update.txt`, `01b_rollback` output in `01_update`? logs `update-tern.log`, `update-stub.log`, `rb-tern.log`, `resume_once-captured.txt`, `update.json.orig`, `WHATS_NEW-app-a.json`; shots `03_available_26.12.21.png`, `06_whatsnew_26.12.21_a.png`, `08_about_26.12.21_overview.png`, `09_whatsnew_y_26.12.21.png`, `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.20c.png`, `11b_rollback_cancelled.png`; `00-protect.txt`, `09-cleanup.txt`.
- X1: `x1-ui-meta.json`, `x1-ui-progress.log`, `x1-ui-tern.log`, `x1-tv-meta.json`, `x1-tv-tern.log`, `x1_ui.py`, `keyseq.py`; shots `x1_radio_hints_dos386.png`, `x1_radio_hints_multi.png`, `x1_tv_hints_chip_dos386.png`, `x1_peek_dos386.png`, `x1_after_single.png`, `x1_list_after_B.png`, `x1_after_stop_pending.png`, `x1_tv_after_start.png`; multi `multi-*`, `multi-progress.log`.
- X4: `x4-ui-meta.json`, `x4-ui-progress.log`, `x4-modern-radio-tern.log`, `x4-modern-listen-tern.log`, `x4-modern-sleep-tern.log`, `x4-modern-tv-tern.log`, `x4-dos-listen-tern.log`; shots `x4_warn_radio_dos386.png`, `x4_warn_radio_modern.png`, `x4_listen_modern.png`, `x4_listen_dos386.png`, `x4_radio_info_modern.png`, `x4_radio_info_dos386.png`, `x4_radio_info_modern_sleep.png`, `x4_radio_hints_modern.png`, `x4_tv_hints_modern.png`.
- X2 quick: `x2_rp_icy_quick.png`, `x2-rp-quick-tern.log`, `x2-rp-quick-launcher.log`.

## 6. Final state — restored actual post-update baseline

`sha256sum -c` from app dir all OK: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`**. **theme dos386, vol 80, play_info off, hwdec 1, play_hints off, channel_banner 1, listen_only 0, sleep_timer 0, source iptv4_2, watch 2026-12-20 = 541 s + history 3590**. **app/a 26.12.21 seq26122101 commit eed65a7; app/b 26.12.20c seq26122003; base18**; `.selfupdate/update.json` 978 B `6ca7dcc1…`; marker `tern-tv-26.12.21`; app/a WHATS_NEW 978 B same sha; app/a SOURCE 26.12.21; app/b SOURCE 26.12.20c. **ES active, brightness 204, route 192.168.0.1 dev wlan0, no Tern/mpv/gptokeyb procs**; temp multi TXT removed; backup `f1e3eafa…21aa` kept. No repo edits.
