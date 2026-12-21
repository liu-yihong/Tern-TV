# 26.12.20c device validation — Task-163 PASS with limits (AUDIT-9 W1/W3/W4)

**Verdict: update PASS; W3 PASS; W4 PASS with joined limits; W1 real-stream classical/`&` positive NOT obtained (limitation; harness proves the filter); terminal fail_list PASS; real Wi-Fi radio-off NOT tested; no 2h soak.** Run on 2026-12-20 on NGP45HT. **Released build:** 26.12.20c — release 490515773, PUBLISHED 2026-12-20T23:46:08Z, tag/main `v26.12.20c` = `9969790`, build commit `6126b6e`, CI tag 50696451646 / main 50696448810, 7 uploaded assets, anonymous verification PASSED. **Actual slot result after the real update: app/b = 26.12.20c (seq 26122003, commit 6126b6e); app/a = 26.12.20b (seq 26122002, commit d472f65); base18.** Not the task-text expected slot arrangement — see below.

**Committed evidence copies:** [reports/audit9-device-evidence-26.12.20c/](audit9-device-evidence-26.12.20c/) — `report.md` (full local report), `summary.csv`, `09-cleanup.txt`, update/About/What's New/rollback screenshots, W1/W3/W4 screenshots, `fail_list_dialog.png`. Local/git-ignored full evidence: `verification/audit9-26.12.20c-20261220/` (+ `audit9-26.12.20c-evidence.tar.gz`). Audit/remediation: [docs/audit9-remediation.md](../docs/audit9-remediation.md) · [reports/AUDIT-9.md](AUDIT-9.md) · [docs/radio-mode.md](../docs/radio-mode.md) · [docs/radio-acceptance.md](../docs/radio-acceptance.md).

## 0. Actual baseline / update — PASS (app/b c, app/a b)

- **Actual pre-task baseline (user actively using the app):** app/a **26.12.20b**, app/b **26.12.20**, base18; app running; ES active; dos386, vol80, play_info=off, hwdec=1, channel_banner=1, play_hints=off, listen_only=0, sleep_timer=0; source **iptv4_2**; settings `a6464cd6…e4c5`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `63c76bbc…052b`, resume `0b97d9d0…7845`; watch 2026-12-20 **541 s** + history 3590. This differs from the Task-156 snapshot (device used since); **actual state was backed up and restored** (backup `e70e7c96…7c02`).
- Old About `Tern TV 26.12.20b · 完整版`; available **17:50:27** `build=tern-tv-26.12.20c bytes=3648095`, dialog `新版本 26.12.20c` + 3 new notes + 下载 3.5 MB → ready 17:50:35 → restart 17:50:40.
- After restart: **app/b = 26.12.20c seq26122003 commit 6126b6e**; **app/a stays 26.12.20b**; app/b SOURCE full `tern-tv-26.12.20c` (app/a SOURCE remains b); start log `Tern TV 26.12.20c start — source=/storage/roms/TV/iptv4_2.m3u channels=329 … theme=dos386`; `started updated build 26.12.20c (notes)`; old bundle cleanup OK; no app.zip; lua_errors 0; hw_fallback 0.
- **What's New** `已更新到 Tern TV 26.12.20c` + exact 3 notes (no old transition line); **About** `Tern TV 26.12.20c · 完整版` + **`发布于 2026-12-20 · 当天第 3 版`** + **`程序: app/b · 26.12.20c`**; current decode 硬件解码 (rkmpp-copy); start 220 ms. update.json = app/b WHATS_NEW **975 B `8ab4acb7…`**; marker `tern-tv-26.12.20c`; no trial/bad/rolled/resume_once; gate3a-mpv.old absent.
- Rollback dialog **`回退到 26.12.20b？`** / `当前版本 26.12.20c 将不再自动启动。` → **cancelled**; app/a b + app/b c unchanged.
- **Slot note:** real pre-task baseline was **app/a b + app/b 26.12.20** (not app/b b); the updater filled the **inactive slot app/b**. This is the real update result — `app/a c / app/b b` was not achieved and not manufactured. Cleanup left **app/b 26.12.20c + app/a 26.12.20b**. Moving c into app/a would be a separate manual slot move, no longer this real-update path.

## 1. W1 — real radio titles — LIMITATION (no classical/`&` positive on device)

Method: `radio-acceptance`; dos386; hwdec=1; play_info=off; recorded `icy-title:` lines + screenshots at 8 s intervals. `w1_capture.py`/logs; screenshots `w1_*`.

| Station | Window | Playback | Non-empty ICY titles | Screen |
|---|---:|---|---|---|
| Radio Paradise Mellow · FLAC (Ogg) | 150 s | YES audio | **0** (only empty `icy-title:` at start) | `等待曲目信息…` + `电台直播` (`w1_rpmellow_010.png`) |
| Rondo Classic Klasu · FLAC | 150 s | YES audio | **0** | waiting (`w1_rondo_010.png`) |
| Radio Paradise Main Mix · AAC-LC (normal spot) | 25 s | YES | **`Simple Minds - Elysium`** shown; also **`Neil Young - Like a Hurricane`** in a W4 warning frame | `w1_normal_rp_aac320_002.png`; `w4_warning.png` |
| RTHK4 古典音乐 (supplemental) | ~96 s | YES audio | **0** | waiting |
| France Musique · 古典 (supplemental) | ~60 s | YES audio | **0** | waiting |

- **W1 real-stream positive for `&`, `Op.`, `No.`, `K.` was NOT obtained** — Rondo Classic / RP Mellow / RTHK4 / France Musique sent **zero non-empty ICY titles** in their windows; they played real audio and showed waiting. **No real `&`/Op./No./K. title was observed.** Normal real RP Main Mix titles do display (`Simple Minds - Elysium`, `Neil Young - Like a Hurricane`) — the metadata path works for metadata-bearing streams.
- **The filter fix is proven by harness**, not by a real classical/`&` stream: 14 real titles (incl. `&`, `?`, `#`, `=`, `Op.9`, `K.331`, `No.1`, `Vol.3`, `ft.X`) + junk file/URL/station/Unknown/invalid-UTF-8 + strict `media-title` tests pass (`test_audit9_regressions.py` 26, `test_audit9_acceptance.py` 16). Device W1 remains limited by stream metadata; a metadata-bearing classical/`&` stream is still needed for a fully positive device check.
- **Script note:** W1 `TITLES` regex accidentally matched `[cplayer] Starting playback...` for RP/Rondo; raw logs have **no non-empty `icy-title:`** for those two — raw logs/screenshots are authoritative. Both Rondo/RP Mellow played in FLAC (metadata may not be carried); not chased beyond 150 s each per wrap-up.

## 2. W3 — radio hints 20 px in DOS386 + mono; modern; TV unchanged — PASS

Captured with `play_hints=off` then **SELECT once** (hidden→hints; hints auto-hide after play). First W3 shots show hidden state and are not hint evidence; use `w3b_*`.

| Screen | Screenshot | Radio hints observed |
|---|---|---|
| DOS386 radio | `w3b_radio_dos386_hints.png` | `↑↓/L1/R1 换台  A 暂停  Y 收藏  B 返回列表  START 熄屏  SELECT 信息  L2/R2 音量` — 7 items, readable 20 px |
| mono radio | `w3b_radio_mono_hints.png` | identical 7 items incl. **START 熄屏**, **L2/R2 音量**; no 同按 静音; no 上一台 |
| modern radio | `w3b_radio_modern_hints.png` | identical 7 items; no 同按 静音; no 上一台 |
| DOS386 TV | `w3b_tv_dos386_hints.png` | `↑↓ L1/R1 换台  ←→ X 换线  A 暂停  Y 收藏  B 返回  SELECT 信息  L2/R2 音量 · 同按 静音` — **no 熄屏**; 同按 静音 present; 20 px |

All radio hint rows have no `同按 静音` and no `上一台` chip; `START 熄屏` + `L2/R2 音量` present in all three themes. TV DOS hints unchanged. No Lua errors. Device check does not instrument pixels; visual + same 20 px row as TV + source/unit tests.

## 3. W4 — radio START screen-off state machine — PASS with limits

Clean run W4b: radio = Radio Paradise Main Mix AAC-LC, dos386, hwdec=1, play_info=off, listen_only=0, sleep_timer=0.

| # | Input/event | Brightness | Result |
|---:|---|---:|---|
| 1 | START (radio playing) | 204 → warning | **`熄屏 · 屏幕将在 3 秒后关闭 · B 停止`** (`w4_warning.png`; not 只听) — PASS |
| 2 | 2nd START while warning pending | 204 | warn count stays **1**; no extra timer; dark at 18:03:08 — consumed PASS |
| 3 | ~3 s after START | **0** | `backlight off (was 204)`, `screen off after 3 s warning` — PASS |
| 4 | START while dark | **61** | `peek backlight 61 (30% of 204)`, `woken for 5 s`; peek 1, warn 1, play 1 (no play_previous) — PASS any-key wake, consumed |
| 5 | START again during dim peek | **0** immediately | `radio screen-off: re-dark during peek`; no second warning; play unchanged; stays 0 after 5.5 s — PASS |
| 6 | UP from dark | **61** | peek 2; play unchanged (consumed); after 5 s → **0** (`peek ended; screen off again`) — PASS |
| 7 | B while dark | **204** | `backlight restored 204`; stop-to-list **30 ms**; `heap trim: ok freed=1`; `.backlight_saved` absent; list — PASS |
| 8 | START on list after B | 204 | menu open; no warning/dark; radioDark cleared — PASS |
| 9 | TV START previous | 204 | CCTV-1 → DOWN CCTV-2 → START back to **CCTV-1**, same URL; TV hints unchanged — PASS |

**Reconnect while radioDark (12 s route blackhole via 192.168.0.254 → .1):**

| Run / station | Outage | Observed | Brightness | PID | Result |
|---|---|---|---|---|---|
| W4b **RP-AAC320** | dark 18:03:43; blackhole 18:03:43–56 | 18:03:56 `buffer stall`; **18:03:59 `backlight restored 204`, `stop requested`, stop-to-list 30 ms, trim 18:04:00**; **no `eof reconnect` / `playback-restart`** | 0→204 at stop | same | **Limitation:** stall→terminal stop restored screen/list; no dark-preserving reconnect on this station |
| W4c **REPLAY NEWS MP3** | dark 18:06:37; blackhole :37–49 | 18:06:47 stall; 18:06:50 `buffer recovered`; no EOF/reconnect/stop; 40 s wait | **0 throughout** | same | Dark preserved through stall→recover; audio recovered; **no `eof reconnect` event** |
| W4d **CNR-1 HLS** | dark 18:08:29; blackhole :29–41 | no stall/EOF; 18:08:49 `stable playback 30s`; no stop/restore | **0 throughout** | same | Dark preserved; stream uninterrupted; **no EOF event** |

**User zap wakes (W4d, dark):** UP1 → **61** peek, no play change (consumed); UP2 → **`play SomaFM Groove Salad HLS`**, brightness **204** (`backlight restored 204 (full, from peek)`); then B stop-to-list 70 ms, trim 1. PASS.

**W4 limits:** no radio test produced the actual **`eof reconnect same line` path while dark** (REPLAY stalled/recovered; CNR-1 kept playing; RP-AAC320 stall→terminal stop restored brightness 204 as a normal terminal stop; no fail dialog). **EOF-reconnect-preserves-dark is not directly verified on radio**; dark was preserved across 12 s blackhole on REPLAY and CNR-1. **No multi-address radio row / failover-under-dark test** (acceptance row is single-address). `START 上一台` chip absent on radio; TV START previous verified. Real Wi-Fi radio-off not tested (below).

## 4. Carried-over terminal fail_list — PASS; real Wi-Fi off — NOT TESTED

- **Terminal fail_list PASS:** temp one-URL bad source + `auto_failover=0`, hwdec1, dos386; 18:20:00 `play BAD URL terminal fail line 1/1`; end-file error; auto-failover disabled; dialog (`fail_list_dialog.png`): `BAD URL terminal fail 暂时无法播放`, **`线路 1 无法打开。自动换线已关闭。`**, 如果多个频道都打不开…; **`heap trim: ok freed=1`** 18:20:01; brightness 204; `.backlight_saved` absent; B → list; fixture removed; lua_errors 0.
- **Real Wi-Fi radio-off — NOT TESTED / not feasible over SSH:** control is over `wlan0`; disabling would drop the control channel and no local operator was present. Used 12 s default-route blackholes instead; no Wi-Fi down/up attempted. Remains open for a local-operator session.
- **No 2h soak** this pass (per instruction); no five-theme rerun; one run per state/window; single bad URL + auto_failover off (not failover-all-lines); ES stopped for runs; IPC stats only; acceptance/temp fixtures removed.

## 5. Final state — restored actual baseline

`sha256sum -c` after restore: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`** — all OK. **dos386, vol80, play_info=off, hwdec=1, channel_banner=1, play_hints=off, listen_only=0, sleep_timer=0, app_update_check=0, source iptv4_2**; watch 2026-12-20 **541 s** + history 3590. (play_hints changed during SELECT captures and restored.)

**app/a 26.12.20b seq26122002 commit d472f65; app/b 26.12.20c seq26122003 commit 6126b6e; base18.** `.selfupdate/update.json` 975 B `8ab4acb7…`; marker `tern-tv-26.12.20c`; app/b/WHATS_NEW 975 B same sha; app/b SOURCE c full; app/a WHATS_NEW old b; no app.zip; `audit9-bad.m3u` absent; `guovin_full` `5951bb6e…`, `radio-acceptance` `5a2520f5…`, `radio-stations` `f2556189…` unchanged.

**ES active**, brightness **204**, default route **192.168.0.1 dev wlan0**, **no Tern/mpv/gptokeyb processes**; pre-task app was running — cleanup stopped it, restored state, started ES (did not re-launch app). Backup **`e70e7c96…7c02`** kept; evidence tar `audit9-26.12.20c-evidence.tar.gz` (8,730,126 B). No repo/git edits during the device run.

## 6. Limits summary

- **W1 real classical/`&` positive missing** — Rondo/RP Mellow/RTHK4/France Musique sent no non-empty ICY in their windows; normal RP AAC-LC real titles work; no `&`/Op./No./K. seen; harness proves filter. Not chased beyond ~18:20 per wrap-up.
- **Actual slots:** app/b 26.12.20c + app/a 26.12.20b (real update filled inactive app/b because baseline was app/a b + app/b 26.12.20); not app/a c / app/b b and not manufactured.
- **W4:** true EOF-reconnect-while-dark not exercised; RP-AAC320 stall→terminal stop restored 204/list (+3 s); no multi-address radio row; real Wi-Fi radio-off not tested; no 2h soak; no five-theme rerun.
