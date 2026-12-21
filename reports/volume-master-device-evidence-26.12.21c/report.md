# 26.12.21c device validation — ALSA Master single volume master (Task-187)

**Verdict: Update PASS; startup sync PASS; VOLUME_UP/DOWN + L2/R2 → ALSA Master + OSD + mpv 100 PASS; clamp/external/between-launch PASS; 0% true-silence floor PASS; mute chord ALSA-unchanged PASS; boot/quit sounds once at ALSA 40 and skipped at 0 PASS; sleep fade mpv-only PASS. ES physical/uinput volume-key change NOT demonstrated (ALSA stayed 40) — limit. No FAIL.** Actual baseline restored (ALSA 40, app/a 26.12.21c, app/b 26.12.21b, settings 7536f79d, watch566, ES active, brightness204, no Tern procs).

Evidence: [report.md](report.md) · [summary.csv](summary.csv) · `volume-master-26.12.21c-evidence.tar.gz` (682,543 B) + extracted `volume-master-26.12.21c-evidence/` (`vm-meta.json`, `quit-es-meta.json`, A/B/C/Q20/Q0 logs, progress, `shots/`).

## 0. Actual baseline (recorded at 22:31:30)

- ES active; **no Tern app running** (only `emulationstation`; no mpv/Tern/gptokeyb; PCM closed). app/a **26.12.21**, app/b **26.12.21b**, base18. **ALSA `Master` raw 40/40, 40%, −24.00 dB**; cget numid=47 values=40,40; brightness 204; route 192.168.0.1. **settings `7536f79d…5032a`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `5c362e7b…7536`, resume `ebdbe11f…42ed`; theme dos386, vol100, boot_sound=both, boot_anim=anim, quit_anim=1, volume_scope=play, source iptv4_2, watch 566 s + history 3590.** Backup `/storage/roms/.tern-uiux-test/pre-26.12.21c-update-rollback/` incl. `alsa-master.txt` / `alsa-cget47.txt`; tar sha **`4908c14574b05f3be7071956852b027d71e1c997b3eab9a3948d7f9477954df8`**.
- ES stopped and all stubs/run.sh/mpv/gptokeyb killed before the update (no old-app interference this time). ALSA stayed 40 after ES stop. Task text said saved vol100/ALSA40, which matched; settings 7536f79d (not a6464cd6) and watch566 as last known.

## 1. Real update 26.12.21b → 26.12.21c — PASS

| Check | Observed |
|---|---|
| Available | 22:32:40 `selfupdate: available build=tern-tv-26.12.21c bytes=3655072`; dialog `新版本 26.12.21c` with 3 notes (`03_available_26.12.21c.png`) |
| Install/restart | ready 22:32:47; restart 22:32:52; resume_once `build=tern-tv-26.12.21b / list`; stub `run app/a (build=tern-tv-26.12.21c seq=26122103)` |
| After restart | **app/a 26.12.21c seq26122103 commit 3ba3e27**; **app/b stays 26.12.21b seq26122102 commit 7fb42e5**; app/a SOURCE 26.12.21c; start log **22:32:53 `Tern TV 26.12.21c start — source=…/iptv4_2.m3u … theme=dos386`**, immediately preceded by **`volume master: ALSA Master=40% (mpv 100%)`**; old bundle cleanup OK; no app.zip; **lua_errors 0**; ALSA after update 40 |
| About | `Tern TV 26.12.21c · 完整版`; **`发布于 2026-12-21 · 当天第 3 版`**; **`程序: app/a · 26.12.21c`**; mpv 0.42, rkmpp-copy; `08_about_26.12.21c_overview.png` |
| 3 notes | `音量改为与系统 Master 同步：应用显示的就是系统真实音量。` / `0% 仍为真正静音；提示音只按系统音量播放，不再重复衰减。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` — `06_whatsnew_26.12.21c_a.png`, `09_whatsnew_y_26.12.21c.png` |
| Metadata | `.selfupdate/update.json` **987 B sha `7da822b3a85a3313ca7dc3b28d87ac437fb9be3f012a99d6f528102cdd7b2c0a`**; **app/a/WHATS_NEW.json 987 B same sha**; marker `tern-tv-26.12.21c`; no app.zip/resume_once/trial/bad/rolled/gate3a-mpv.old |
| Rollback | dialog **`回退到 26.12.21b？` / `当前版本 26.12.21c 将不再自动启动。`**; **cancelled**; app/a 26.12.21c + app/b 26.12.21b unchanged; `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.21b.png`, `11b_rollback_cancelled.png` |

Raw: `01-update.txt`, `update-tern.log`, `update-stub.log`, `update.json.orig`, `WHATS_NEW-app-a.json`, `resume_once-captured.txt`.

## 2. Startup sync — PASS

ALSA read via `amixer -c 0 sget Master`; mpv volume/mute read from the running app over a test-only IPC socket (`TERN_MPV_EXTRA=--input-ipc-server=/tmp/vm.sock`); settings from `settings.txt` after the 2 s debounce. App = 26.12.21c app/a, hardware mpv 0.42, radio-acceptance REPLAY, theme dos386.

| Launch | ALSA pre-set | Startup log | ALSA / mpv / settings mirror |
|---|---:|---|---|
| **A** | 40 (saved 100) | **`volume master: ALSA Master=40% (mpv 100%)`** | ALSA 40; mpv **100.0**, mute false; settings mirror **40**; OSD/boot not yet |
| **Q20** (relaunch) | **20** (previous saved 5) | **`volume master: ALSA Master=20% (mpv 100%)`** | ALSA 20; mpv 100; settings mirror **20** |
| **B** | **0** | **`volume master: ALSA Master=0% (mpv 0%)`** | ALSA 0; mpv **0.0**, mute false; settings mirror 0 |
| **C** | 40 (previous saved 5) | **`volume master: ALSA Master=40% (mpv 100%)`** | ALSA 40; mpv 100; settings 40 |

PASS: startup reads system Master and mirrors it; mpv is 100 for Master>0 and 0 only at Master=0; launch at ALSA0 gives `mpv 0%`. No double-attenuation introduced.

## 3. Keys / OSD / clamp / external / zero / mute — PASS

All keys uinput (`keyops.py`: `volup`=KEY_VOLUMEUP 115, `voldown`=KEY_VOLUMEDOWN 114, `v`=L2, `b`=R2; hold 0.08 s). OSD captured ~0.75 s after keyops start; ALSA read with `amixer sget Master`; mpv via IPC. **A log evidence** in `A-tern.log`; `vm-meta.json` full steps.

| Step | Key | ALSA after | mpv vol / mute | OSD screenshot | Result |
|---|---|---|---:|---|---|
| Start (ALSA40) | — | 40 | 100 / false | — | — |
| **VOLUME_UP** | volup | **45** (45%, −22.00 dB) | 100 / false | **`vol_up45.png` = 音量 45** | PASS |
| **VOLUME_DOWN** | voldown | **40** | 100 | `vol_down40.png` = 40 | PASS |
| **L2** | v | **35** (−26.00 dB) | 100 | `vol_L2_35.png` = 35 | PASS |
| **R2** | b | **40** | 100 | `vol_R2_40.png` = 40 | PASS |
| Clamp at 100 | set100; volup | **100** (stays) | 100 | `vol_clamp100.png` = 100 | PASS |
| External 20 → UP | set20; volup | **25** (not 105) | 100 | `vol_ext_up25.png` = 25 | PASS |
| Down ×5 → zero | v ×5 | **25→20→15→10→5→0** | **0.0** at 0 | **`vol_zero.png` = 音量 0** | PASS |
| At zero settled | — | 0 (−40.00 dB) | **0.0** / false; settings **0** | — | PASS true-silence floor |
| **UP from 0** | volup | **5** | **100.0** | **`vol_zero_up5.png` = 5** | PASS |
| Relaunch at 20 → UP | volup | 20 startup → **25** | 100; settings **25** | `vol_relaunch20_up25.png` = 25 | PASS |
| B at zero → UP | volup | 0 → **5** | 0→**100.0** | `vol_B_zero_up5.png` = 5 | PASS |

- Logs: `play message: 音量 45% update=true`, 40, 35, 25, 5, 0, etc in `A-tern.log`; boot/update log lines; all key responses ~1.0 s keyops round-trip (no 0.35 s START timer involved).
- **0% behaviour:** ALSA Master 0 is −40 dB; app sets **mpv volume 0** at ALSA 0 (true digital zero), returns mpv **100** at ALSA 5. Confirmed via IPC `volume=0.0` at ALSA0 and `100.0` after UP→5; OSD 0/5; settings settles 0 then 5. Startup at ALSA0 also mpv 0. Audibility not ear-tested (SSH).
- **Settings mirror note:** memory mirror + OSD update immediately; `settings.txt` uses the old 2 s debounce. Rapid back-to-back steps showed expected on-disk lag (e.g. `volume=100` while ALSA was 25, `5` during mute steps); settled values correct: A final **45**, B final **5**, zero settled **0**, Q20 **25**, C **40**. No ALSA/mpv mismatch in memory/OSD.

### Mute chord (L2+R2 within 200 ms; keys `v,b` gap 0.12 s)

| Step | ALSA | mpv vol / mute | OSD | Result |
|---|---:|---|---|---|
| Chord on from 40 | **40** (unchanged) | 100 / **true** | **`vol_mute.png` = 静音** | PASS |
| Chord again | **40** | 100 / **false** | `vol_unmute40.png` = 40 | PASS |
| Chord on (2nd) | 40 | true | — | PASS |
| **Single R2 while muted** | **45** (+5) | **false** (unmuted) / 100 | `vol_single_unmute45.png` = 45 | PASS — single key unmutes + steps |

- Logs: `play message: 音量 35%` (first half), `静音 update=true`, `mute: on`; `音量 40%`, `mute: off`; `mute: on`; `音量 45%`. ALSA never left 40 during any chord; mute is mpv-only. Settings settles 45 after final step.

## 4. Boot / quit sounds — PASS

`boot_sound=both`, `boot_anim=anim`, `quit_anim=1`; watcher polls `ps w` for `mpv … .wav` children; boot captured during launch, quit captured during proper menu exit (`退出` confirm: Right + A). Note: first harness exit attempts (A/B/C) forgot the quit-confirm dialog and were killed — not used for quit-sound evidence; dedicated Q20/Q0 used the proper exit and succeeded.

| Case | ALSA | Boot sound child | Quit sound child | Result |
|---|---:|---|---|---|
| A launch / C launch | 40 | **1×** `mpv … --volume=60 …/boot-dos386-retro-g1.wav` | — | PASS once |
| Q20 launch | 20 | **1×** `--volume=60 … boot-dos386-retro-g1.wav` | **1×** `--volume=60 … quit-dos386-standard-g1.wav` (22:40:27; exit ok at 22:40:29) | PASS once (60 = 100 × 0.6 once) |
| B launch | **0** | **0** (skip) | — | PASS silent |
| Q0 launch + proper quit | **0** | **0** | **0** (exit ok 22:41:05; `quit requested: menu`) | PASS silent |

- Boot/quit clips are launched with `--volume=60` (ALSA mode `sound_volume()=100` × BootSound 60%), under ALSA Master 40/20 → attenuated once by system; at ALSA 0 the fresh `is_audible()` gate skips them. Q0 boot log `ALSA Master=0% (mpv 0%)`; no wav child. Audibility not ear-tested; process args are direct evidence.

## 5. Sleep fade in ALSA mode — PASS (with synthetic sleep_timer=2)

`listen_only=1`, **`sleep_timer=2`** synthetic (not 1 — code computes `warn_after = mins*60-60`; 1 min gives 0, so no warning/fade path; 2 min is the smallest value that exercises fade). Launched at ALSA40; `sleep timer armed: 2 min` 22:37:11; played REPLAY; screen went dark (listen-only).

| Time / step | ALSA | settings | mpv vol | Log |
|---|---:|---:|---:|---|
| 22:38:11 warn | 40 | 40 | 100 | `sleep timer warning: 1 min left`; `sleep fade: starting at volume 100`; `volume 100 -> 90 (step 1/10)` |
| 22:38:17 | 40 | 40 | **80.0** | `volume 100 -> 80 (step 2/10)` |
| 22:38:23 | 40 | 40 | **70.0** | `volume 100 -> 70 (step 3/10)` |
| Key **UP** at 22:38:28 (extend) | **40** | **40** | **100.0** | `sleep timer extended by key: UP -> 2 min`; **`sleep fade: volume restored to 100`**; `sleep timer armed: 2 min`; brightness **61** (peek wake) |
| Stop (B) | **40** | **40** | 100 | brightness 204 |

- PASS: fade changes **mpv only** (100→90→80→70); ALSA Master and settings.volume remain 40; extend restores mpv 100 immediately and re-arms; stop leaves ALSA40/settings40. Wake by extend key gave bright61 peek. Not tested: volume-key while dark/fade; full 10-step to 0 (sampled 3 steps then extended); fade at ALSA0 (documented as mpv 0/restore 0; not run).

## 6. ES/system volume keys — NOT demonstrated (limit)

After quit tests: ALSA set 40, `systemctl start emustation`, wait 8 s → **ES active**, ALSA 40. Injected **VOLUME_UP** via uinput → ALSA **40 (unchanged)**; **VOLUME_DOWN** → **40 (unchanged)**; restored/kept 40. No Tern app was running; ES stayed active. So under this uinput test **ES did not change ALSA Master** (it may require physical firmware key path/focus or ES handles volume elsewhere). Physical buttons were not pressed. App still mirrors whatever ALSA Master is (proven via external amixer 20→25 and launch at20). `quit-es-meta.json`; `es_after_up.png` (no visible OSD/change).

## 7. Limits

- All input via uinput (`keyops.py`, `keyinject_a5.py`); no physical gamepad/hardware volume buttons; key response timing is harness round-trip (~1.0 s incl. 0.5 s uinput setup), not latency measurement.
- OSD captured from screenshots; mpv volume/mute read via test-only IPC socket; audio audibility not ear-tested (0% true digital-zero verified by mpv=0, not by listening).
- Mute chord tested at 0.12 s gap; a chord >200 ms would step twice (by design). Settings disk mirror is 2 s debounced — intermediate file values lag; settled values correct.
- Sleep fade uses synthetic `sleep_timer=2` (1 min has no warn/fade in code). Sampled 3 fade steps; extend & stop restore verified; full natural fade/fire not waited (2 min). No volume-key-while-dark test.
- ES uinput volume-key change not observed (see §6); real Wi-Fi radio-off still open; no 2h soak; no long FLAC; no repo edits. Boot/quit process args captured via `ps`; clips not listened to.
- A/B/C harness exits lacked the quit-confirm A so were killed after timeout; they are not used for quit-sound/A-B-C exit evidence. Dedicated Q20 (ALSA40) and Q0 (ALSA0) proper exits both succeeded; Q20 captured one quit clip, Q0 none; Q0 exit ALSA stayed 0.

## 8. Final state — actual baseline restored

`sha256sum -c` from app dir all OK: settings **`7536f79d…5032a`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`5c362e7b…7536`**, resume **`ebdbe11f…42ed`**. **theme dos386, volume 100, boot_sound=both, boot_anim=anim, quit_anim=1, volume_scope=play, play_info off, hwdec1, play_hints off, listen_only0, sleep_timer0, source iptv4_2, watch 566 s + history 3590.** **ALSA Master 40 [40%] −24.00 dB, cget values=40,40** (original recorded value). **app/a 26.12.21c; app/b 26.12.21b; base18**; update.json 987 B `7da822b3…`; marker `tern-tv-26.12.21c`; app/a WHATS_NEW 987 same. **ES active**, brightness **204**, route **192.168.0.1 dev wlan0**, **no Tern/mpv/gptokeyb procs** (only ES); backup `4908c145…4df8` + ALSA files kept; no temp fixtures; no repo edits. Pre-task had no Tern app (ES only), so no user playback was interrupted.

## 9. Evidence index

- Root: `report.md`, `summary.csv`, `volume-master-26.12.21c-evidence.tar.gz` + extracted folder.
- Update: `01-update.txt`, `update-tern.log`, `update-stub.log`, `update.json.orig`, `WHATS_NEW-app-a.json`, `resume_once-captured.txt`; shots `03_available_26.12.21c.png`, `06_whatsnew_26.12.21c_a.png`, `08_about_26.12.21c_overview.png`, `09_whatsnew_y_26.12.21c.png`, `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.21b.png`, `11b_rollback_cancelled.png`; `00-protect.txt`, `09-cleanup.txt`.
- Volume main: `vm-meta.json`, `vm-progress.log`, `A-tern.log`, `B-tern.log`, `C-tern.log`, `A/B/C-launcher.log`, scripts `vm_test.py`, `keyops.py`; shots `vol_up45.png`, `vol_down40.png`, `vol_L2_35.png`, `vol_R2_40.png`, `vol_clamp100.png`, `vol_ext_up25.png`, `vol_zero.png`, `vol_zero_up5.png`, `vol_mute.png`, `vol_unmute40.png`, `vol_single_unmute45.png`, `vol_B_zero_up5.png`, `vol_Q0_playing.png`, `vol_sleep_extend.png`.
- Quit/ES/relaunch: `quit-es-meta.json`, `quit-progress.log`, `Q20-tern.log`, `Q20-launcher.log`, `Q0-tern.log`, `Q0-launcher.log`, `quit_confirm_Q20.png`, `quit_confirm_Q0.png`, `vol_relaunch20_up25.png`, `vol_relaunch20_after.png`, `es_after_up.png`; script `quit_es.py`.
