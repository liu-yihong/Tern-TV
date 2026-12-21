# 26.12.21b device validation — real update, Y2 info-card bounds, Y3 radio listen-only START (Task-177)

**Verdict: Update PASS; Y2 PASS; Y3 PASS; normal-radio X1 regression PASS.** No FAIL. Limits: all input via uinput keyseq (no physical gamepad); single-tap timing includes 0.5 s uinput setup; Y2 gaps measured from rendered screenshots; sleep timer synthetic 1 min; no 2h soak; real Wi-Fi radio-off open; X2 Ogg/FLAC not re-run (Task-167/170). **Actual pre-task baseline differed from the task text:** user was using the device (settings 7536f79d, vol 100, watch 566, recents 5c362e7b, resume ebdbe1, app running) — backed up and restored **that** actual state (not a6464cd6/vol80/watch541).

Evidence: [report.md](report.md) · [summary.csv](summary.csv) · [y2-measure.json](y2-measure.json) · `audit11-26.12.21b-evidence.tar.gz` (4,950,040 B) + extracted `audit11-26.12.21b-evidence/` (`shots/`, logs, `y2-meta.json`, `y3-meta.json`).

## 0. Baseline, interference, backup

- **Actual pre-task baseline (21:29:16):** ES active; **user app/a 26.12.21 running** (stub/run.sh/mpv); app/a 26.12.21, app/b 26.12.20c, base18; brightness 204; route .1; `settings 7536f79d…5032a`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, **recents 5c362e7b…7536**, **resume ebdbe11f…42ed**; **theme dos386, volume 100, play_info=off, hwdec=1, play_hints=off, channel_banner=1, listen_only=0, sleep_timer=0, source iptv4_2, watch 566 s** + history 3590. The task-text a6464cd6/vol80/watch541 was stale; device had been used (volume 100, +25 s watch).
- Backup: `/storage/roms/.tern-uiux-test/pre-26.12.21b-update-rollback/` state copies + tar sha **`642b18e2f0cf735c9b61e1b1e4ac5b3fc98156bf88e52af110e589e60aabb9c4`**; `sha256sum -c` verified at restore.
- **Old user app/a survived the first stop** (`systemctl stop emustation` + killall mpv/gptokeyb left old stub/run.sh; they restarted/lingered) and consumed early key injection during the update. Consequence: initial post-update `06_whatsnew_26.12.21b_a/b.png`, `08_about_26.12.21b_overview.png`, `11_rollback_dialog_26.12.21.png` showed the old paused video/connecting screen/another video, and the old app toggled settings. After killing **all** stubs/run.sh/mpv/gptokeyb at 21:31:41 and relaunching app/b cleanly, `07_list`, `08_about_26.12.21b_overview.png`, `09_whatsnew_y_26.12.21b.png`, `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.21.png`, `11b_rollback_cancelled.png` were recaptured correctly. **`06_whatsnew_26.12.21b_a/b.png` remain invalid old-app frames — do not use them.** The 3 notes are evidenced by `03_available_26.12.21b.png` (新版本 26.12.21b dialog, 3 notes) and clean `09_whatsnew_y_26.12.21b.png` (`更新内容 · 26.12.21b`, 3 notes). Clean About 08 shows mutant loadout fields (modern / mpv 0.34 / 633 channels) because of the old-app key collision; its version/date/app fields are correct. State restored from backup.

## 1. Real update 26.12.21 → 26.12.21b — PASS

| Check | Observed |
|---|---|
| Old / available | 26.12.21 app/a; **21:30:17 `selfupdate: available build=tern-tv-26.12.21b bytes=3652140`**; dialog `新版本 26.12.21b` with 3 notes + 下载 3.5 MB (`03_available_26.12.21b.png`) |
| Install/restart | ready **21:30:24**; restart requested **21:30:30**; `resume_once` = `build=tern-tv-26.12.21 / list`; stub `run app/b (build=tern-tv-26.12.21b seq=26122102)` |
| After restart | **app/b 26.12.21b seq26122102 commit 7fb42e5**; **app/a stays 26.12.21 seq26122101 commit eed65a7**; app/b SOURCE `26.12.21b full`; **start log `21:30:31 Tern TV 26.12.21b start — source=…/iptv4_2.m3u … theme=dos386`**; `started updated build 26.12.21b (notes)`; old bundle cleanup OK; no app.zip; **lua_errors 0**, hw_fallback 0 |
| About | `Tern TV 26.12.21b · 完整版`; **`发布于 2026-12-21 · 当天第 2 版`**; **`程序: app/b · 26.12.21b`**; shot `08_about_26.12.21b_overview.png` |
| 3 notes | `电台信息卡在像素主题下加高，静音提示不再贴住边框。` / `只听模式下的电台，按 START 也会回到上一台。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` — `03_available_26.12.21b.png`, clean `09_whatsnew_y_26.12.21b.png` (`更新内容 · 26.12.21b`) |
| Metadata | `.selfupdate/update.json` **962 B sha `0983063e5adc4f650bb1ecb0a18b0b8985a8f4068381ffbfa8a4fd6652c99380`**; **app/b/WHATS_NEW.json 962 B same sha**; marker **`tern-tv-26.12.21b`**; no app.zip/resume_once/trial/bad/rolled/gate3a-mpv.old |
| Rollback | maintenance → dialog **`回退到 26.12.21？` / `当前版本 26.12.21b 将不再自动启动。`**; **cancelled**; app/a 26.12.21 + app/b 26.12.21b unchanged; `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.21.png`, `11b_rollback_cancelled.png` |

Raw: `01-update.txt`, `update-tern.log`, `update-stub.log`, `update.json.orig`, `WHATS_NEW-app-b.json`, `resume_once-captured.txt`, `fix-about-tern.log`, `rb-tern.log` (if present); `01_update.sh`, `01b_fix_about.sh`.

## 2. Y2 — radio SELECT info card bounds (DOS386, mono, amber, modern × no-sleep/sleep) — PASS

8 clean app/b runs (`y2_cards.py`, `y2-meta.json`, `y2-progress.log`): radio-acceptance REPLAY, hwdec1, `play_info=off`, `play_hints=off`, SELECT twice → overlay `hints`→`both` in every run; screenshots `y2_<theme>_<nosleep|sleep>.png` (and `_b`). `sleep_timer=1` synthetic only for the sleep runs (`sleep timer armed: 1 min`); no sleep timeout during capture; lua0 in every run.

Pixel measurement (`measure_y2.py`, `y2-measure.json`; card inner x=40..410, so side borders don’t count as text; bottom border occupies **y=692–693**, card bottom coordinate **694**; hint panel top **y=710–711** retro / **704–705** modern):

| Theme / card | Card top | Last text ink row | Clear rows to border (692) | 694 − last ink | Hint top | Result |
|---|---:|---:|---:|---:|---:|---|
| DOS386 no-sleep | 508 | **688** | **3** (689–691) | 6 | 710 | 4th row `L2+R2 同按 静音` fully inside; no touch |
| mono no-sleep | 508 | **688** | **3** | 6 | 710 | same |
| amber no-sleep | 508 | **688** | **3** | 6 | 710 | same |
| DOS386 + sleep | 470 | **679** | **12** | 15 | 710 | sleep row `睡眠 1 分钟` fully inside; 12 clear rows |
| mono + sleep | 470 | **681** | **10** | 13 | 710 | fully inside |
| amber + sleep | 470 | **681** | **10** | 13 | 710 | fully inside |
| modern no-sleep | 508 | 674 | 17 | 20 | 704 | fully inside |
| modern + sleep | 470 | 666 | 25 | 28 | 704 | fully inside; `睡眠 1 分钟` |

- **Result: the 4th row no longer touches the border in any pixel theme.** Designed geometry (AUDIT-11): retro text row ends 689 vs card bottom 694 = 5 px no-sleep; sleep row ends 682 = 12 px gap; rendered ink ends 1–3 px above the nominal row end (glyph shapes), hence measured 688 / 679–681. No overlap with hint bar: card bottom 694 vs hint top 710 (retro 16 px) / 704 (modern 10 px). `L2+R2 同按 静音` is fully visible in all 8; no clipping; hint panel unchanged (same bottom row `↑↓/L1/R1 换台 A 暂停 Y 收藏 B 返回列表 SELECT 隐藏 L2/R2 音量`; radio 6 items, no START). TV card untouched (not re-shot; no TV info card change).
- Screenshots: `y2_dos386_nosleep.png`, `y2_dos386_sleep.png`, `y2_mono_nosleep.png`, `y2_mono_sleep.png`, `y2_amber_nosleep.png`, `y2_amber_sleep.png`, `y2_modern_nosleep.png`, `y2_modern_sleep.png`. Visual check: all rows clear of top/bottom borders; sleep row added below 4th row, card grows upward to y=470.

## 3. Y3 — radio + listen_only=1 START previous; TV listen-only; normal X1 regression — PASS

All via keyseq uinput (first press 0.5 s after process start, hold 0.08 s; `q,q` gap 0.18 s). `y3-meta.json`, `y3-progress.log`, `y3-radio-lo-tern.log`, `y3-tv-lo-tern.log`, `y3-normal-tern.log`, shots `y3_*.png`. “after press” = measured from keyseq process start − 0.5 s nominal setup.

### 3.1 Radio listen_only=1 (REPLAY ↔ SomaFM)

| Step | Observed | Result |
|---|---|---|
| Play REPLAY (listen_only=1) | warning auto; **dark 0** (warn1); B → **204**, stop-to-list 30 ms, trim1; list | setup |
| DOWN → SomaFM 21:40:06 (prev=REPLAY), **pending START** | play → **REPLAY 21:40:08**; **dt 0.578 s after keyseq start ≈ 0.078 s after nominal press**; play delta 1; **warn_delta 0**; **brightness 204** (no screen-off); new playback warning arms → dark **0.73 s** later (warn2) | **PASS pending → previous immediately, no 0.35 s wait, no screen-off** |
| Dark first key (START) | **brightness 61**, peek+1, **play delta 0**, warn delta 0; `y3_dark_peek.png` | **PASS dark first key only wakes** |
| START during peek | play → **SomaFM 21:40:12**; **dt 0.579 s ≈ 0.079 s after nominal press**; play delta 1; **brightness 61**; peek delta **0**; warn delta 0; re-dark delta **0**; at +1.5 s still **61**; screen 0 by +2.5 s (peek natural end) | **PASS peek → previous immediately, peek continues, no re-dark/second warning** |

### 3.2 TV listen_only=1 (CCTV-1 ↔ CCTV-2)

CCTV-1 warning→dark, B→204; DOWN CCTV-2 21:40:56; **pending START** → **CCTV-1 21:40:59**; dt **0.579 s ≈ 0.079 s after nominal press**; warn_delta 0; brightness 204; dark 0.65 s later (new warning) — **TV listen-only unchanged**: immediate previous, no 0.35 s timer, no screen-off. PASS.

### 3.3 Normal radio X1 regression (listen_only=0)

| Test | Observed | Result |
|---|---|---|
| Single START (SomaFM → REPLAY) | play 21:41:39 REPLAY; **dt 0.928 s ≈ 0.428 s after press** (0.35 s timer) | PASS delayed previous |
| Double START | warning **+0.733 s**, **play delta 0**, still REPLAY; warn+1 | PASS warning not previous |
| Pending q | play delta 0, warn delta 0, bright 204 | PASS no-op |
| Dark q / peek q | wake **61** (peek1); q during peek → **0**, `re-dark`, delta 1; stays 0; B → 204, trim1 | PASS radioDark pending/dark unchanged |

- **X1 regression matches Task-170 exactly** (single 0.928 s, double 0.733 s, play delta 0). `radioDark` pending/dark/peek semantics unchanged; listen-only radio now bypasses the double-tap timer only in non-normal states (pending/peek) per design; dark is intercepted by wake before q. Lua errors 0 in all Y3 runs.
- **Limits:** all input uinput keyseq (not physical gptokeyb/gamepad); radio listen-only “pending” window is ~3 s from playback-restart; q sent right after play_wait (~0.8 s), measured at ~1.6 s after restart; dark→q sent after wait_bright; peek timing measured at +1.5 s/+2.5 s from the peek-Q event (wake happened earlier). TV listen-only tested pending path + dark; not TV dark/peek q (unchanged code). Radio listen_only test starts with B-stop in dark, so trim/restore counted.

## 4. Other checks / limits

- **X2 optional Ogg separate title/artist:** not re-run (real streams send none per Task-167); no new positive device evidence. **X3 no guard** stands (Task-167 FLAC absent); no long FLAC. **Real Wi-Fi radio-off** still open (SSH over wlan0; route blackhole only).
- Y2: 8 short runs; sleep timer synthetic `sleep_timer=1`; measured from screenshots (thresholds per theme, side borders excluded); glyph ink ends differ by font/glyph, so measured pixel gaps (3/12/10 clear rows) are slightly tighter than nominal row-coordinate gaps (5/12) — all rows are inside the border with no contact. Hint panel top and card bottom pixel rows are from screenshots; exact coordinates from source: card bottom 694, hint top 710/704. TV info card not re-shot (unchanged).
- Y3: no physical controller latency; no long runs; normal radio test uses SomaFM→REPLAY; no TV dark/peek regression beyond pending; TV listen-only pending path verified. No `q` during **listen-only peek** after switching to previous was re-tested for a second consecutive peek; measured once each direction (SomaFM→REPLAY pending, then REPLAY→SomaFM peek).
- Old user app/a collision described in §0: early update screenshots invalid; clean re-capture used; About loadout fields reflect transient mutated settings, not baseline; restored from backup. State at final verified.

## 5. Final state — restored actual pre-task baseline

`sha256sum -c` from app dir all OK: **settings `7536f79d…5032a`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `5c362e7b…7536`, resume `ebdbe11f…42ed`**. **theme dos386, volume 100, play_info=off, hwdec=1, play_hints=off, channel_banner=1, listen_only=0, sleep_timer=0, source iptv4_2, watch 566 s + history 3590** — the actual pre-task user state (task-text a6464cd6/vol80/watch541 was stale). **app/a 26.12.21; app/b 26.12.21b; base18**; `.selfupdate/update.json` 962 B `0983063e…`; marker `tern-tv-26.12.21b`; app/b WHATS_NEW 962 B same sha; app/b SOURCE 26.12.21b; **ES active, brightness 204, route 192.168.0.1 dev wlan0, no Tern/mpv/gptokeyb procs**; backup `642b18e2…b9c4` kept; no temp fixtures; no repo edits. Actual pre-task had user app running; cleanup stops it and starts ES (state restored; app not relaunched).

## 6. Evidence index

- Root: `report.md`, `summary.csv`, `y2-measure.json`, `audit11-26.12.21b-evidence.tar.gz` + extracted folder (`shots/` all screenshots, logs, `y2-meta.json`, `y3-meta.json`, scripts `y2_cards.py`, `y3_flow.py`, `keyseq.py`).
- Update: `01-update.txt`, `update-tern.log`, `update-stub.log`, `update.json.orig`, `WHATS_NEW-app-b.json`, `resume_once-captured.txt`, `fix-about-tern.log`, `rb-tern.log`; shots `03_available_26.12.21b.png`, `08_about_26.12.21b_overview.png`, `09_whatsnew_y_26.12.21b.png`, `10_maintenance_rollback_row.png`, `11_rollback_dialog_26.12.21.png`, `11b_rollback_cancelled.png`; `00-protect.txt`, `09-cleanup.txt`. **Ignore invalid `06_whatsnew_26.12.21b_a/b.png` (old app).**
- Y2: `y2-progress.log`, `y2-meta.json`, `y2-<theme>-<sleep>-tern.log`; `y2_<theme>_<nosleep|sleep>.png`; `y2-measure.json`; `measure_y2.py`.
- Y3: `y3-progress.log`, `y3-meta.json`, `y3-radio-lo-tern.log`, `y3-tv-lo-tern.log`, `y3-normal-tern.log`; shots `y3_dark_peek.png`, `y3_peek_prev.png`, `y3_normal_warn.png`, `y3_normal_wake.png`.
