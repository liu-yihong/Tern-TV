# 26.12.20c device validation — AUDIT-9 W1 real radio titles / W3 hints / W4 START screen-off (Task-163)

**Verdict: update PASS; W3 PASS; W4 PASS with joined limits; W1 real-stream positive for Op./& NOT obtained (limitation); terminal fail_list PASS; real Wi-Fi radio-off not attempted (not feasible over SSH).** No 2h soak (per instruction).

- **Update 26.12.20b → 26.12.20c: PASS**, with an actual slot change from the task-text expectation. Real pre-task baseline was **app/a 26.12.20b + app/b 26.12.20**, and the user was actively using the app (iptv4_2, vol 80, play_info off, watch 541). The updater installed into the inactive slot: **app/b = 26.12.20c seq26122003 commit 6126b6e; app/a = 26.12.20b**. Start log, stub, About and SOURCE all agree; About says `程序: app/b · 26.12.20c` (not app/a). Details §1.
- **W1: NEGATIVE / limitation on real streams.** Rondo Classic (150 s) and Radio Paradise Mellow (150 s) delivered **no non-empty ICY title** in-window: both played real audio but showed `等待曲目信息… / 电台直播`; only an empty `icy-title:` at RP start. Normal station **Radio Paradise Main Mix (AAC-320)** showed real ICY titles **`Simple Minds - Elysium`** (18:58:31) and **`Neil Young - Like a Hurricane`** (18:03:05 warning frame); neither has `&`/Op./No./K. Supplemental classical stations RTHK4 (96 s) and France Musique (~60 s) also gave no ICY. **No positive device evidence for an Op./No./K. or `&` real title**; the filter fix is not contradicted (normal real titles display), but device W1 needs a metadata-bearing classical/& stream. Details §2.
- **W3: PASS.** Radio hints in **DOS386, mono, modern** all show the full radio row: `↑↓/L1/R1 换台  A 暂停  Y 收藏  B 返回列表  START 熄屏  SELECT 信息  L2/R2 音量` (7 items), 20 px readable in DOS/mono; **no `同按 静音`, no `上一台` chip**; modern same 7 items. TV DOS hints unchanged and include `←→ X 换线 … L2/R2 音量 · 同按 静音` (no `熄屏`). Hints auto-hide after play; captured after one SELECT (hidden→hints) in all four screens. Details §3.
- **W4: PASS for the whole START/wake/B/TV state machine; reconnect dark preservation PASS on two radio transports; true EOF-reconnect-while-dark NOT directly exercised.** START → warning `熄屏 · 屏幕将在 3 秒后关闭 · B 停止` → 3 s → brightness 0; second START during warning pending consumed; START from dark wakes 30% dim peek (61) and is consumed (no previous-channel); START during that peek re-darks immediately (0, `radio screen-off: re-dark during peek`, no second warning) and stays dark; UP peek 61 consumed → auto dark at 5 s; B while dark stops, restores 204, list, stop-to-list 30 ms, trim 1, no `.backlight_saved`; START on list opens menu (radioDark cleared); TV START returns to the previous channel (CCTV-2 → CCTV-1). 12 s route blackhole while dark: **REPLAY NEWS MP3** stall+recover, brightness 0 throughout 40 s, same PID, no stop/EOF; **CNR-1 HLS** no interruption, dark, same PID, stable; then UP1→61 peek (consumed, no play change), UP2→zap SomaFM HLS, brightness 204 (`backlight restored 204 (full, from peek)`). **Caveat:** on **RP-AAC320** the same 12 s blackhole caused stall→terminal stop (+3 s), backlight restored 204, list and trim, **no `eof reconnect`**; no radio stream produced an actual `eof reconnect same line` event during the dark test. Details §4.
- **Carried-over terminal fail_list: PASS** — one bad URL + auto_failover off (`enabled=false`); dialog `线路 1 无法打开。自动换线已关闭。`; `heap trim: ok freed=1` one second later; brightness 204, no saved marker; B returns list. **Real Wi-Fi radio-off: NOT TESTED** — SSH runs over wlan0; no local console; route blackhole used instead. Details §5.

## 0. Baseline (actual, not task-text) and backup

- **Pre-task actual state (user in use):** ES active; app running (pid 1959194, app/a 26.12.20b); brightness 204; route 192.168.0.1. `settings a6464cd6…e4c5`, `goodlines 548a21b3…2c7a`, `favorites e3b0c442…`, `recents 63c76bbc…052b`, `resume 0b97d9d0…7845`; **theme dos386, volume 80, play_info=off, hwdec=1, channel_banner=1, play_hints=off, listen_only=0, sleep_timer=0, app_update_check=0, source iptv4_2**; watch **2026-12-20 = 541 s**, history 2026-12-19=3590. app/a **26.12.20b**; app/b **26.12.20**; base18. This differs from the Task-163 text state (vol70/play_info on/watch28/settings00ef…) — that was the Task-156 restore, but the device had been used since. I backed up and restored **this actual state**.
- Backup: `/storage/roms/.tern-uiux-test/pre-26.12.20c-update-rollback/` — state copies + `tern-tv-pre-26.12.20c-update-rollback.tar.gz` sha256 **`e70e7c96846fde611a4cb6e77b6a86e9f17b48da9e4d6a27a612a676ce037c02`**; `state.sha256` verified after restore.
- All runs: ES stopped; installed app through `/storage/roms/ports_scripts/tern-tv.sh`; acceptance sources only; `TERN_MPV_EXTRA=--input-ipc-server=/tmp/c.sock` for stats in W1/W4 runs; no helper/trim IPC. Acceptance temp fixtures removed at cleanup. No repo edits.

## 1. Real update 26.12.20b → 26.12.20c — PASS (actual result: app/b c, app/a b)

| Check | Observed |
|---|---|
| Old version | boot 17:50 app/a 26.12.20b; About `Tern TV 26.12.20b · 完整版` |
| Available | **17:50:27** `selfupdate: available build=tern-tv-26.12.20c bytes=3648095`; dialog `新版本 26.12.20c` with 3 new notes + 下载 3.5 MB (shot `03_available_26.12.20c.png`) |
| Download/restart | ready **17:50:35**; restart requested **17:50:40**; resumed capture `build=tern-tv-26.12.20b / list` |
| After restart | stub `run /roms/ports/tern-tv/app/b (build=tern-tv-26.12.20c seq=26122003)`; **app/b 26.12.20c commit 6126b6e**; **app/a stays 26.12.20b commit d472f65**; **app/b SOURCE.txt/SOURCE-full.txt `Build: tern-tv-26.12.20c Variant: full`** (app/a SOURCE remains b) |
| Start log | `17:50:41 Tern TV 26.12.20c start — source=/storage/roms/TV/iptv4_2.m3u channels=329 … theme=dos386`; `started updated build 26.12.20c (notes)`; old bundle cleanup OK; no app.zip; lua_errors 0; hw_fallback 0 |
| What's New | shot `06_whatsnew_26.12.20c_a.png`: `已更新到 Tern TV 26.12.20c` + `电台歌曲标题不再误隐藏含 &、?、#、= 或 Op.9、Vol.3 等名称。` / `电台播放时按 START 熄屏，任意键唤醒，B 继续停止。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`; no old transition line |
| Metadata | `.selfupdate/update.json` **975 B sha `8ab4acb7d33084ec8bd87379da81e44794a16a4afa23c8a597d3d0b92913d5ec`**; **app/b/WHATS_NEW.json 975 B same sha**; marker **`tern-tv-26.12.20c`**; no `.selfupdate/resume_once`, no trial/bad/rolled, no gate3a-mpv.old |
| About | shot `08_about_26.12.20c_overview.png`: `Tern TV 26.12.20c · 完整版`; **`发布于 2026-12-20 · 当天第 3 版`**; **`程序: app/b · 26.12.20c`**; current decode `硬件解码 (rkmpp-copy)`; `本次启动 220 ms` |
| Rollback | maintenance row → dialog `回退到 26.12.20b？` / `当前版本 26.12.20c 将不再自动启动。`; **cancelled**; app/a b + app/b c unchanged (shot `11_rollback_dialog_26.12.20b.png`) |

**Slot note:** the task text expected `app/a c / app/b b`. Actual baseline was app/a b + app/b 26.12.20 (not app/b b), and the updater filled the inactive slot **app/b**. This is a real update result, not a manual swap. At cleanup I left **app/b 26.12.20c + app/a 26.12.20b** (not swapped) and restored the actual state. If you need c in app/a, that is a separate manual slot move and would no longer describe the real update path.

## 2. W1 — real radio titles (Rondo Classic / Radio Paradise Mellow) — limitation

Method: `radio-acceptance`; theme dos386; hwdec=1; `play_info=off`; played from list; recorded mpv `icy-title:` lines and screenshots at 8 s intervals. `w1_capture.py`, logs `w1-tern.log`, `w1-launcher.log`, `w1-progress.log`; screenshots `audit9-26.12.20c-evidence/shots/w1_*`.

| Station | Window | Playback | Non-empty ICY titles observed | Screen |
|---|---:|---|---|---|
| Radio Paradise Mellow · FLAC (Ogg) | 150 s (17:52:52–17:55:22) | YES, audio playing | **0** (only `icy-title:` empty at 17:52:52) | `等待曲目信息…` + `电台直播` (e.g. `w1_rpmellow_010.png`) |
| Rondo Classic Klasu · FLAC (native) | 150 s (17:55:39–17:58:09) | YES, audio playing | **0** | `等待曲目信息…` + `电台直播` (`w1_rondo_010.png`) |
| Radio Paradise Main Mix · AAC-LC (normal spot) | 25 s (17:58:31–17:58:56) | YES | **`Simple Minds - Elysium`** shown; also `Neil Young - Like a Hurricane` at 18:03:05 (W4 warning frame) | `w1_normal_rp_aac320_002.png`; `w4_warning.png` |
| RTHK4 古典音乐 (radio-stations, supplemental) | ~96 s (18:16:43–18:18:19) | YES | **0** | waiting; `w1b_rthk4_start.png` |
| France Musique · 古典 (radio-stations, supplemental) | ~60 s (18:18:46–18:19:46) | YES | **0** | waiting; `w1b_france_start.png` |

- **No Op./No./K. or `&` title was seen in any real stream on this pass.** Normal real ICY titles *do* now display (`Simple Minds - Elysium`, `Neil Young - Like a Hurricane`), so the title path works for metadata-bearing streams; the specifically requested filter positive (classical `Op.`/`No.`/`K.` and `&`) remains **unproven on device** because neither Rondo Classic nor RP Mellow sent metadata in the window, and the two extra classical stations were silent too.
- W1 script stats bug: its `TITLES` line for RP/Rondo accidentally matched `[cplayer] Starting playback...` due to `s*` crossing the empty icy-title newline; raw `launcher.log` has **no non-empty `icy-title:`** for those two stations. Treat the raw log/screenshots as authoritative; `w1-titles.json` `unique_titles` for those two is that regex artifact, not a title.
- Note: both Rondo/RP Mellow played in **FLAC**; metadata may simply not be carried by these Icecast FLAC streams. Maximum wait was 150 s each; not chased further per lead wrap-up.

## 3. W3 — radio hints 20 px in DOS386 + mono; modern; TV unchanged — PASS

All shots taken with `play_hints=off` initially, then **SELECT once** (hidden→hints; `play overlay: hints` logged) because the hint row auto-hides after playback starts. First W3 shots (`w3_*_radio.png`) show the normal hidden state and are not hint evidence; use `w3b_*`.

| Theme / screen | Screenshot | Radio hints observed |
|---|---|---|
| DOS386 radio (REPLAY NEWS) | `w3b_radio_dos386_hints.png` | `↑↓/L1/R1 换台  A 暂停  Y 收藏  B 返回列表  START 熄屏  SELECT 信息  L2/R2 音量` — 7 items, readable 20 px |
| mono radio | `w3b_radio_mono_hints.png` | identical 7 items, including **START 熄屏**, **L2/R2 音量**; no 同按 静音; no 上一台 |
| modern radio | `w3b_radio_modern_hints.png` | identical 7 items; no 同按 静音; no 上一台 |
| DOS386 TV | `w3b_tv_dos386_hints.png` | `↑↓ L1/R1 换台  ←→ X 换线  A 暂停  Y 收藏  B 返回  SELECT 信息  L2/R2 音量 · 同按 静音` — **no 熄屏**, 同按 静音 present; 20 px |

- All radio hint rows have **no `同按 静音`** and **no `上一台` chip**; `START 熄屏` and `L2/R2 音量` are present in all three radio themes. W3b `last_play` field in meta is a regex artifact (`play overlay: hints`); playback is confirmed by `PLAY ok=True` in `w3b-progress.log` and screenshots (REPLAY NEWS playing). `play_hints` was set to on by SELECT; restored from backup at cleanup. No Lua errors.
- TV START behavior covered in §4 (CCTV-1→CCTV-2→START→CCTV-1).

## 4. W4 — radio START screen-off state machine, TV START, reconnect — PASS with joined limits

Clean single-instance run (W4b; earlier flawed attempt logs kept as `w4-first-attempt-tern.log` not used). Radio = **Radio Paradise Main Mix AAC-LC**, theme dos386, hwdec1, play_info off, listen_only 0, sleep_timer 0. `w4b-meta.json`, `w4b-radio-tern.log`, `w4b-progress.log`; shots `w4_*.png`.

| # | Input / event | Brightness | Log / evidence | Result |
|---|---|---:|---|---|
| 1 | START (radio playing) | 204 → warning | 18:03:05 `listen-only: warning shown; screen off in 3 s`; screenshot `w4_warning.png`: **`熄屏 · 屏幕将在 3 秒后关闭 · B 停止`** (not 只听) | PASS |
| 2 | 2nd START while warning pending | 204 | warn count stays **1**; no extra timer; dark at 18:03:08 | PASS consumed |
| 3 | ~3 s after START | **0** | 18:03:08 `backlight off (was 204)`, `screen off after 3 s warning`; `w4_dark_black.png` | PASS |
| 4 | START while dark | **61** | `peek backlight 61 (30% of 204)`, `screen woken for 5 s`; peek count 1; warn count 1; play count 1 (no play_previous); `w4_peek_dim.png` (dim radio screen + hints) | PASS any-key wake, consumed |
| 5 | START again during dim peek | **0** immediately | `radio screen-off: re-dark during peek` 18:03:11; no new warning; play unchanged; stays **0** after 5.5 s | PASS |
| 6 | UP from dark | **61** | peek 2, play unchanged (consumed); `w4_peek_dim_up.png`; after 5 s → **0** (`peek ended; screen off again`, `peek off; backlight 0 again (saved 204 kept)`) | PASS |
| 7 | B while dark | **204** | `backlight restored 204` 18:03:24; `stop-to-list: 30 ms`; `heap trim: ok freed=1` 18:03:25; `.backlight_saved` absent; core-idle true; list; `w4_list_after_B.png` | PASS |
| 8 | START on list after B | 204 | `menu open` (count 1); no warning/dark; `w4_list_menu_after_B.png` → radioDark cleared | PASS |
| 9 | TV START previous | 204 | 18:05:11 `play CCTV-1` → DOWN 18:05:17 `play CCTV-2` → START 18:05:22 **back to `play CCTV-1`**, same URL; `w4_tv_after_start.png`; TV hints in §3 | PASS |

### Reconnect while radioDark (12 s route blackhole via 192.168.0.254 → .1)

| Run / station | Outage | Observed | Brightness | PID | Result |
|---|---|---|---|---|---|
| W4b **RP-AAC320** | dark 18:03:43; blackhole 18:03:43–56 | 18:03:56 `buffer stall line 1 after playback started`; **18:03:59 `backlight restored 204`, `stop requested`, stop-to-list 30 ms, trim 18:04:00**; **no `eof reconnect`, no `playback-restart`**; `recovered=False` (waited 37.6 s) | 0→204 at stop | same | **Limitation/finding:** terminal stop after stall restored screen/list; no dark-preserving reconnect on this station |
| W4c **REPLAY NEWS MP3** | dark 18:06:37; blackhole 18:06:37–49 | 18:06:47 `buffer stall line 1`; 18:06:50 `buffer recovered`; no EOF, no reconnect line, no stop/restore; 40 s wait; `w4c-meta.json` | **0 throughout** (40 s samples) | same | Dark preserved through stall→recover; audio recovered; no `eof reconnect` event |
| W4d **CNR-1 HLS** | dark 18:08:29; blackhole 18:08:29–41 | no stall/EOF; 18:08:49 `stable playback 30s; line-try memory reset to line 1`; no stop/restore; `w4d-tern.log` | **0 throughout** | same | Dark preserved; stream uninterrupted; no EOF event |

**User zap wakes (W4d, while dark after its blackhole):** brightness 0 → UP1 at 18:09:16: **61** (`peek backlight 61`, `screen woken for 5 s`), **no play change** (consumed) → UP2 at 18:09:19: **`play SomaFM Groove Salad HLS`**, brightness **204**, `listen-only: backlight restored 204 (full, from peek)`; authoritative `w4d-tern.log`; no dedicated zap screenshot (the earlier `w4_peek_after_reconnect.png` is from the flawed first W4b attempt and is not used). Then B: stop-to-list 70 ms, trim 1. **PASS user zap wakes.**

**W4 limits:** no radio test produced the actual `eof reconnect same line` path while dark (REPLAY stalled/recovered; CNR-1 kept playing; RP-AAC320 stall ended in terminal stop with backlight restore). So **EOF-reconnect-preserves-dark is not directly verified on radio**; dark was preserved across 12 s blackhole on REPLAY and CNR-1. RP-AAC320 stall→stop restored brightness as a normal terminal stop (no fail dialog observed; end-file reason=stop, stop requested). Single-address row in acceptance; no multi-address failover-under-dark test. `START 上一台` chip absent on radio (observed in screenshots); TV START previous verified.

## 5. Carried-over checks

**Terminal fail_list — PASS.** Temp `/storage/roms/TV/audit9-bad.m3u` (one URL `http://127.0.0.1:9/audit9-fail.m3u8`), `auto_failover=0`, hwdec1, dos386. 18:20:00 `play BAD URL terminal fail line 1/1`; `end-file reason=error`; `auto-failover disabled reason=error`; dialog (`fail_list_dialog.png`): **`BAD URL terminal fail 暂时无法播放` / `线路 1 无法打开。自动换线已关闭。` / `如果多个频道都打不开，请到“节目源”更新。`** with 重新连接 / 播放下一个频道 / 返回列表. **18:20:01 `heap trim: ok freed=1`**; brightness 204; `.backlight_saved` absent; B → list; fixture removed. `fail-meta.json`, `fail-tern.log`; lua_errors 0.

**Real Wi-Fi radio-off — NOT TESTED / not feasible here.** SSH control is over `wlan0`; disabling the radio would drop the control channel and there is no local console/human operator in this pass. Used 12 s default-route blackholes only (as in §4); no Wi-Fi down/up was attempted. This carried-over check remains open for a local-operator session.

## 6. Limits

- **W1 real classical/& positive missing** (see §2): Rondo/RP Mellow no metadata in 150 s; supplemental RTHK4/France Musique also none; normal RP-AAC320 real titles work but no `&` or Op./No./K. in the observed titles. Not chased beyond ~18:20 per lead wrap-up.
- **Slot arrangement**: real update result is **app/b 26.12.20c + app/a 26.12.20b**, because actual baseline was app/a b + app/b 26.12.20. Task-text expectation app/a c / app/b b not achieved and not manufactured.
- **W4**: true EOF-reconnect-while-dark not exercised (see table); RP-AAC320 stall→terminal stop restored 204/list (+3 s after stall) — this is a reportable edge, not a pass for EOF reconnect. No multi-address radio row in acceptance; user zap bit verified after CNR-1 blackhole; `w4c` did not do a zap (only dark preservation).
- **W3 hints**: hint row auto-hides; captured after pressing SELECT (hidden→hints) — normal in-game first-show timing was not the evidence; no pixel-size instrumentation (visual comparison + same 20 px row as TV; source change covered by unit tests). Modern radio 7 items, DOS/mono 7 items; TV row 8 including `←→ X 换线` and `同按 静音`.
- **Setup**: ES stopped; acceptance/radio-stations sources; temp bad fixture and any acceptance temp removed; `TERN_MPV_EXTRA` IPC only for stats; user-in-use pre-task state snapshot; no 2h soak; no terminal `fail_list` via failover-all-lines (single bad URL + auto_failover off only); no five-theme rerun; one run per state/window.
- W1 capture script regex bug noted in §2; `w1b` progress `PLAY ... play hints shown` is a log-regex artifact, actual plays confirmed by `play ... line` lines and screenshots. W3b `last_play` similarly matched `play overlay: hints`; `play_ok=True` is the play confirmation.

## 7. Final state — restored actual baseline

- `sha256sum -c` after restore: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`** — all OK. **theme dos386, volume 80, play_info=off, hwdec=1, channel_banner=1, play_hints=off, listen_only=0, sleep_timer=0, app_update_check=0, source iptv4_2**; watch **2026-12-20 = 541 s**, history 2026-12-19=3590. (play_hints changed during SELECT-hint captures and was restored.)
- **app/a 26.12.20b seq26122002 commit d472f65; app/b 26.12.20c seq26122003 commit 6126b6e; base18**; `.selfupdate/update.json` 975 B `8ab4acb7…`; marker `tern-tv-26.12.20c`; app/b/WHATS_NEW 975 B same sha; app/b SOURCE c full; app/a WHATS_NEW remains old b (slot old); no app.zip. `audit9-bad.m3u` absent; guovin_full `5951bb6e…`, radio-acceptance `5a2520f5…`, radio-stations `f2556189…` unchanged.
- **ES active**, brightness **204**, default route **192.168.0.1 dev wlan0**, **no Tern/mpv/gptokeyb processes**; temp acceptance fixture removed; backup `e70e7c96…7c02` kept; evidence tar `audit9-26.12.20c-evidence.tar.gz` (8,730,126 B). Actual pre-task had the app running; cleanup stopped it, restored state, and started ES (not re-launched app). No repo edits.

## 8. Evidence index

- This report + `summary.csv`; `audit9-26.12.20c-evidence.tar.gz` and extracted `audit9-26.12.20c-evidence/`.
- Baseline/cleanup: `01-protect.txt`, `09-cleanup.txt`, `state.sha256` on device; update: `02-update.txt`, `update-tern.log`, `update.json.orig`, `WHATS_NEW-app-a.json` (app/a old); screenshots `03_available_26.12.20c.png`, `06_whatsnew_26.12.20c_a.png`, `08_about_26.12.20c_overview.png`, `11_rollback_dialog_26.12.20b.png`.
- W1: `w1-progress.log`, `w1-tern.log`, `w1-launcher.log`, `w1_capture.py`; `w1b-progress.log`, `w1b-tern.log`, `w1b-launcher.log`; shots `w1_rpmellow_010.png`, `w1_rondo_010.png`, `w1_normal_rp_aac320_002.png`, `w1b_rthk4_start.png`, `w1b_france_start.png`.
- W3: `w3b-progress.log`, `w3b-meta.json`, `w3b-*-tern.log`; `w3b_radio_dos386_hints.png`, `w3b_radio_mono_hints.png`, `w3b_radio_modern_hints.png`, `w3b_tv_dos386_hints.png`; first-attempt `w3-progress.log`, `w3_*_radio.png` (hints hidden; not hint evidence).
- W4: `w4b-progress.log`, `w4b-meta.json`, `w4b-radio-tern.log`, `w4b-radio-launcher.log`, `w4b-tv-tern.log`; `w4_warning.png`, `w4_peek_dim.png`, `w4_dark_black.png`, `w4_redark_black.png`, `w4_peek_dim_up.png`, `w4_list_after_B.png`, `w4_list_menu_after_B.png`, `w4_tv_hints.png` (hidden), `w4_tv_after_start.png`; W4c `w4c-progress.log`, `w4c-meta.json`, `w4c-tern.log`; W4d `w4d-progress.log` (script killed before its end after manual zap; authoritative `w4d-tern.log`, `w4d-launcher.log`, `w4d_list_cnr1.png`, `w4d_radio_playing.png`); W4b earlier flawed log `w4-first-attempt-tern.log` (not evidence).
- Terminal: `fail-progress.log`, `fail-meta.json`, `fail-tern.log`, `fail_list.py`, `fail_list_dialog.png`; `fail_list_after_B.png`.
