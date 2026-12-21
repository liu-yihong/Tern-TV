# 26.12.21 device validation — Task-170 PASS with limits (update, X1 double-tap, X4, X2 quick ICY)

**Verdict: Update PASS; X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; X2 normal-ICY quick PASS; multi-address radio hints PASS. No FAIL.** Released build: 26.12.21 — release 490611535, PUBLISHED 2026-12-21T02:14:18Z, tag/main `v26.12.21` = `7e08ac4` (config-fix; tag moved from `cc86333`), build commit `eed65a7`, CI tag 50712683979 / main 50712680084, 7 uploaded assets, anonymous verification PASSED. **Actual slot result: app/a 26.12.21 (seq 26122101, commit eed65a7); app/b stays 26.12.20c (seq 26122003); base18.** Actual pre-task baseline was app/a 26.12.20b + app/b 26.12.20c; the updater filled the inactive app/a slot.

**Committed evidence:** [reports/audit10-device-evidence-26.12.21/](audit10-device-evidence-26.12.21/) — `report.md`, `summary.csv`, `x1-summary.csv`, `x4-summary.csv`, `09-cleanup.txt`, About/What's New/rollback screenshots, X1 hint/chip screenshots, X4 warning/info/hint screenshots, `x2_rp_icy_quick.png`. Local/git-ignored full evidence: `verification/audit10-26.12.21-20261221/` + `audit10-26.12.21-evidence.tar.gz` (3,868,008 B). Audit/remediation: [docs/audit10-remediation.md](../docs/audit10-remediation.md) · [reports/AUDIT-10.md](AUDIT-10.md) · Task-167 checks: [audit10-device-checks-20261221.md](audit10-device-checks-20261221.md).

## 0. Baseline → update — PASS

- **Actual pre-task baseline:** app/a 26.12.20b, app/b 26.12.20c, base18; user state settings `a6464cd6…e4c5`, goodlines `548a21b3…2c7a`, recents `63c76bbc…052b`, resume `0b97d9d0…7845`; dos386 vol80 play_info off hwdec1 play_hints off channel_banner1 listen_only0 sleep0 source iptv4_2 watch541; backup **`f1e3eafa…21aa`**.
- Update: 26.12.20c app/b → available `build=tern-tv-26.12.21 bytes=3650934` → ready 20:19:08 → restart 20:19:13 → **app/a 26.12.21 seq26122101 commit eed65a7**, **app/b stays 26.12.20c**; app/a SOURCE full 26.12.21; start log `Tern TV 26.12.21 start — source=…/iptv4_2.m3u … theme=dos386`; `started updated build 26.12.21 (notes)`; old bundle cleanup OK; no app.zip; **lua_errors 0**; hw_fallback 0.
- **About:** `Tern TV 26.12.21 · 完整版`; **`发布于 2026-12-21`** — **no `当天第 N 版`**; `程序: app/a · 26.12.21`. **What's New:** `已更新到 Tern TV 26.12.21` + exact 3 notes; no old transition line. `.selfupdate/update.json` **978 B `6ca7dcc1…`**; **app/a WHATS_NEW 978 B same sha**; marker `tern-tv-26.12.21`; no app.zip/trial/bad/rolled/gate3a-mpv.old.
- **Rollback:** `回退到上一版本 26.12.20c` → dialog **`回退到 26.12.20c？` / `当前版本 26.12.21 将不再自动启动。`** → **cancelled**; app/a 26.12.21 + app/b 26.12.20c unchanged. (First row-navigation attempt opened `清除记忆线路？`, cancelled; not rollback evidence — corrected run with down×7 captured the dialog.)

## 1. X1 — radio START single/double-tap, dark/peek/pending, TV — PASS

Radio-acceptance MP3 group: REPLAY NEWS (row 1, single-address), SomaFM Groove Salad (row 2). dos386, hwdec1, play_info off, play_hints off. Input via **uinput keyseq**; first press at 0.5 s after process start, hold 0.08 s; `q,q` gap 0.18 s; `q,x` gap 0.15 s; `q,q,x` gap 0.18 s.

| Test | Observed | Result |
|---|---|---|
| Single START on SomaFM (previous REPLAY) | play 20:23:09 → **REPLAY NEWS**; play delta 1; **0.928 s after keyseq start ≈ 0.428 s after nominal press** (0.35 s timer + dispatch/poll) | **PASS — previous after tap window** |
| Double START (`q,q`, 0.18 s gap) on REPLAY | warning `20:23:15 listen-only: warning shown; screen off in 3 s` **0.733 s after keyseq start**; **play delta 0**, last play still REPLAY; warning count 1 | **PASS — screen-off, NOT previous** |
| START during warning pending | extra q → warn_delta 0, play_delta 0, brightness stayed 204; dark 1.13 s later | **PASS pending no-op** |
| Dark (0) then START | brightness **61** peek (`peek backlight 61`, `woken for 5 s`); warn/play unchanged | **PASS any key wakes, no tap timer** |
| START during peek | brightness **0** immediately (`radio screen-off: re-dark during peek`); no new warning; play delta 0; stayed 0 after 5.5 s | **PASS** |
| B while dark | brightness **204**; `stop-to-list: 30 ms`; trim 1; `.backlight_saved` absent; list | **PASS** |
| Stop during tap window (`q,x`, 0.15 s) | play delta **0**; no warning; stop-to-list 30 ms; trim; 3 s later no delayed previous | **PASS — no previous** |
| Stop during pending (`q,q,x`, 0.18 s) | warning +1; B stopped same second; stop-to-list 30 ms; trim 1; brightness **204**; no dark after 3.5 s, no `.backlight_saved`, play delta 0; list q opens menu → radioDark cleared | **PASS — no dark/previous** |
| Radio chip + hints DOS386 / modern | chip **`START 上一台 · 双击熄屏`** readable (new glyph **击**); bottom **6 items** `↑↓/L1/R1 换台 A 暂停 Y 收藏 B 返回列表 SELECT 信息 L2/R2 音量` — **no START, no X 换线** | **PASS** |
| Multi-address radio bottom row | temp TXT fixture with 2 URLs: app played `Audit10 Multi line 1/2`; chip same; **7 bottom items** incl `←→ X 换地址`, **no START**; fixture removed | **PASS** |
| TV single START | CCTV-1 → DOWN CCTV-2 → START back to **CCTV-1**, same line/URL; delay **0.621 s after keyseq start ≈ 0.121 s after nominal press** — immediate, no 0.35 s wait | **PASS** |
| TV chip + hints DOS386 / modern | chip exact **`START 上一台`**; bottom **7 items** incl `←→ X 换线`, `L2/R2 音量 · 同按 静音`; no 熄屏; all fit | **PASS** |
| List q | `menu open`; list q unchanged | **PASS** |

- **Single-tap delay:** radio 0.93 s after keyseq start − 0.5 s setup ≈ **0.43 s**; TV 0.62 − 0.5 ≈ **0.12 s** immediate. The ~0.31 s difference confirms the intended 0.35 s window. A real double-tap slower than 0.35 s becomes two single taps (first may switch previous) — intended trade-off; no debounce beyond 0.35 s.

## 2. X4 — warning texts, info-card mute row, padding, TV hints — PASS

| Check | Evidence / observed | Result |
|---|---|---|
| Radio START warning DOS386 + modern | exact **`熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止`**; one line inside widened box, clear margins | **PASS fit** |
| Listen-only warning modern + DOS386 | exact **`只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止`**; fits; B returns 204 | **PASS fit** |
| Radio info card modern / DOS386 | lower-left `电台信息`, rows 音频/网速/缓冲 + **4th row `L2+R2 同按 静音`**; clear of ON AIR/station/hints, no clipping/overlap | **PASS** |
| Info card with sleep (modern) | synthetic `sleep_timer=1`: 4 rows + **`睡眠 1 分钟`** 5th row in taller card; no overlap | **PASS** |
| Modern hint padding radio + TV | panel border x=12/13; code text origin **x=20**; measured first bright glyph ink **x=23** both; old row started x=12 | **PASS** |
| Radio bottom hint | **`L2/R2 音量`** present; mute chord only in info card; no `同按 静音` on bottom row | **PASS** |
| TV 7 hints fit | modern + DOS386 shots: all 7 incl `L2/R2 音量 · 同按 静音` fit; no 熄屏 | **PASS** |

## 3. X2 quick normal ICY — PASS; X3 no guard unchanged

- RP Main Mix AAC-LC played 20:28:47; launcher `icy-title: Queens of the Stone Age - I Never Came`; screen `x2_rp_icy_quick.png` shows `Queens of the Stone Age - I Never Ca…`. **Normal ICY still works.** Real Ogg/Opus streams not retested (Task-167: no separate tags; waiting); **FLAC not retested** (Task-167 absent-not-stale → no guard); no real title+artist composition positive.

## 4. Limits

- **All input via uinput key injection** (`keyinject/keyseq`), **not a physical gamepad/gptokeyb**; real controller latency/human double-tap timing may vary. Double-tap tested at **0.18 s gap**; single-tap delay derived from keyseq process timing (0.5 s setup; 20 ms poll), includes dispatch/log overhead; no logic analyzer.
- **Ogg separate title+artist and FLAC not re-run** (Task-167 limits stand: real streams had no separate tags; FLAC absent not stale, no guard); **real Wi-Fi radio-off still open; no 2h soak**.
- Multi-address hints required a temp TXT fixture (acceptance has no multi-URL station; M3U parser reads one URL per EXTINF); fixture removed. Info-card sleep used synthetic `sleep_timer=1` (menu 15–120); sleep row verified visually, not a real 1-min wait; DOS sleep row not separately captured.
- Padding measured from screenshot ink pixels (x=23; border 12/13; text origin 20 per code). TV `returned=False` in log is a string-compare artifact (same CCTV-1; timestamps differ). First rollback navigation opened `清除记忆线路？` (cancelled; not evidence); corrected run captured `回退到 26.12.20c？`.

## 5. Final state — restored actual post-update baseline

`sha256sum -c` all OK: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`**; dos386 vol80 play_info off hwdec1 play_hints off channel_banner1 listen_only0 sleep0 source iptv4_2 watch 2026-12-20 541 s + history 3590. **app/a 26.12.21 seq26122101 commit eed65a7; app/b 26.12.20c seq26122003; base18**; update.json 978 B `6ca7dcc1…`; marker `tern-tv-26.12.21`; app/a WHATS_NEW 978 B same sha; app/a SOURCE 26.12.21; app/b SOURCE 26.12.20c. ES active, brightness 204, route 192.168.0.1 dev wlan0, no Tern/mpv/gptokeyb procs; temp multi TXT removed; backup **`f1e3eafa…21aa`** kept; no repo/git edits.
