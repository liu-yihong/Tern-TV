# 26.12.20b device validation — Task-156 PASS (with limits)

**Verdict: PASS with noted limits.** Real update `26.12.20 → 26.12.20b` PASS; **P0 real production in-app trim timer PASS**; **P1 software-only thread cap PASS**; radio/listen-only/sleep smoke PASS; **2h10 soak with 7 × 12 s WAN blackholes PASS**. Run on 2026-12-20 on NGP45HT; installed **app/a `26.12.20b` seq 26122002 commit `d472f65`**, app/b `26.12.20`, base18. **Tag stays `44ec880`; this record is documentation only — no repo/git edits during the device run.** Baseline restored after the run.

**Full local report:** [verification/memory-efficiency-26.12.20b-20261220/report.md](../../verification/memory-efficiency-26.12.20b-20261220/report.md) (git-ignored evidence, includes screenshots and logs). **Committed data copies:** [data/device-validation-26.12.20b/](data/device-validation-26.12.20b/) — `summary-phaseA.csv`, `soak-rows.csv`, `soak-outages.csv`, `soak-stopped.csv`, `soak-meta.json`, `09-cleanup.txt`. Implementation/acceptance: [docs/memory-efficiency.md](../../docs/memory-efficiency.md); release: [docs/versioning.md](../../docs/versioning.md) · [release notes](../../release/tern-tv-26.12.20b.release-notes.md).

## Method / scope

Installed app/a was run via `/storage/roms/ports_scripts/tern-tv.sh`; P0/P1/smoke trims came from the **production `MemTrim` timer**, not a helper script. `TERN_MPV_EXTRA=--input-ipc-server=/tmp/accept.sock` was used **for stats only** (drops/fps/hwdec). ES stopped; acceptance source temp `memory-acceptance-26.12.20b.m3u` (two guovin_full 1080p URLs: CCTV-4 MEM-A, CCTV-10 MEM-B; H.264 High 1920×1080 25 fps + AAC-LC; upstream occasionally 1280×720 25/30) removed at cleanup. Baseline: app/b `26.12.20` seq26122001 commit `e59d472`, app/a uiux36; dos386 vol70 play_info=on hwdec=1 source guovin_full, watch 28 s + history 3590; backup `b4e19878…b842`.

## 1. Real update `26.12.20 → 26.12.20b` — PASS

- About old `Tern TV 26.12.20 · 完整版`; About A check → **`新版本 26.12.20b`** with the 3 new notes (no old transition line), `下载 3.5 MB`; `available build=tern-tv-26.12.20b bytes=3645935` → **ready** → restart.
- **app/a `build=tern-tv-26.12.20b seq=26122002 version=26.12.20b label=26.12.20b commit=d472f65`**; app/b stays `26.12.20`; stub runs app/a; `started updated build 26.12.20b (notes)`; old bundle cleanup OK; no app.zip; lua_errors=0 hw_fallback=0.
- update.json **979 B `97d4ef95…aeb82`**; **app/a WHATS_NEW.json 979 B same sha**; marker `tern-tv-26.12.20b`; SOURCE app/a full.
- What's New **`已更新到 Tern TV 26.12.20b`** + exactly the 3 notes; About Y `更新内容 · 26.12.20b`. About overview **`Tern TV 26.12.20b · 完整版`**, **`发布于 2026-12-20 · 当天第 2 版`**, **`程序: app/a · 26.12.20b`** — no uiux/`+dev`; start log `Tern TV 26.12.20b start`.
- Rollback dialog `回退到 26.12.20？` / `当前版本 26.12.20b 将不再自动启动。` → **cancelled**; app/a 26.12.20b and app/b 26.12.20 unchanged.

## 2. P0 — real in-app guarded `malloc_trim` timer — PASS

1080p25 H.264 1920×1080, `hwdec-current=rkmpp-copy`, **20/20 zaps**, frame/drop counts 0, 25 fps. Idle 104.3 VmRSS / 57.1 Anon / 1474.0 MemAvailable MiB; play20 223.4 / 106.7; after zaps 207.9 / 133.9. `heap trim: ok freed=1` **exactly once per stop** (5 lines total incl. guard tests).

| cycle | before: VmRSS / RssAnon / MemAvail | after: VmRSS / RssAnon / MemAvail | Δ RssAnon | Δ MemAvail | stop→list |
|---|---|---|---:|---:|---:|
| 1 (after 20 zaps) | 201.0 / 134.2 / 1397.2 | 150.5 / **83.6** / **1445.3** | **−50.6** | **+48.1** | 80 ms |
| 2 | 189.7 / 125.1 / 1403.6 | 148.8 / **84.2** / **1441.3** | **−40.9** | **+37.7** | 60 ms |
| 3 | 188.9 / 124.3 / 1401.9 | 149.4 / **84.8** / **1438.2** | **−39.5** | **+36.3** | 50 ms |

- **Median stopped RssAnon reduction 40.9 MiB** (≥20 target); MemAvailable +36.3–48.1 MiB; post-trim 83.6 → 84.2 (+0.6) → 84.8 (+1.2 vs cycle 1) — **within +5 MiB**, stabilized. No trim during zaps (count 0 until stop).
- **Guard PASS:** quick replay inside 1 s (B→A ~0.35 s): trim count stayed 3 during play; next B gave exactly one new trim (→4), stopped 153.4/86.0. Rapid `x c x`: trim count 3→4 only (total delta **1**), no stale second trim. All 5 trims `freed=1`; no Lua errors. `TERN_MEM_TRIM` override was **not** used — production timer.
- **Stop→list:** 80/60/50 ms; across all P0 stops 29 values 10–100 ms, the one **100 ms** outlier followed the quick replay (first stop 50 ms) — treated as noise; P1b stop also 100 ms; no consistent regression (prior baseline 50–80).

## 3. P1 — software-only `--vd-lavc-threads=3` — PASS

- **Cmdline:** hwdec=0 → launcher and `/proc/<mpv>/cmdline` each have **exactly one `--vd-lavc-threads=3`** and `--hwdec=no`; hwdec=1 → **0** thread options, `--hwdec=rkmpp-copy=1`, `hwdec-current=rkmpp-copy`, drops 0.
- **Software run** (installed app, stock mpv 0.34 `--hwdec=no`): play20 **180.0 RSS / 120.1 Anon** (CPU 157.1%); zap20 219.2 / 150.7; stop-before-trim 205.1 / 151.2; after trim 162.4 / 108.5 (MemAvail +38.7), trim1; 20/20 zaps, 0 drops, stop→list 50 ms; Threads 19 play.
- **vs prior SW default** (task-147 `sw_default`, same 1080p source): play 201.3/141.1; **−21.3 MiB RSS / −21.0 MiB RssAnon at play**; −16.4/−16.3 at 20-zap; −15.7/−17.2 at stop-before-trim; CPU 157 vs 166%; stop 50 vs 60 ms.
- **p1b rerun:** first 12 s fetch served 720p30 by upstream (156.4/95.2), after 20 zaps 1920×1080 25 fps with **frame-drop 0 / decoder-drop 0**, 20/20 zaps, stop-before 192.6/144.8 → after trim 152.9/105.2, trim1, stop→list 100 ms (outlier).
- **HW recheck:** idle 104.3/57.0; play 224.8/105.1, 1080p25, drops 0, rkmpp-copy; stop-before 166.0/106.0 → after trim 128.9/69.0, MemAvail 1422.0→1458.2, trim1, stop→list 80 ms; `--vd-lavc-threads=3` absent.

## 4. Radio / listen-only / sleep smoke — PASS

- **Radio:** mp3 128k audio, launcher no `● Video`, **`vid="no"`**, `core-idle=false`; playing 140.8 RSS/78.7 Anon; B stop → trim1, 129.3/68.3; brightness 204.
- **Listen-only:** 3 s warning, **brightness 204→0**, `listen-only: backlight off (was 204)`, `vid="no"` + audio; B → **brightness 204** restored, trim1, stop→list 70 ms; 151.0/86.8 → 126.3/63.4.
- **Sleep timer** (synthetic test-only `sleep_timer=1` min; menu min 15): armed 14:34:57 → **fired 14:35:57** → trim 14:35:58; stop→list 50 ms; RssAnon **103.2→67.6**; brightness stays 204; only armed/fired lines, no crash, no Lua errors.

## 5. 2h10 soak with 7 × 12 s WAN blackholes — PASS

Installed app/a 26.12.20b, hwdec=1/rkmpp-copy, CCTV-4 1080p, trim timer on. Start 14:38:10; **T0 14:38:55**; **131 samples** at 0…7800 s; final stop 16:48:56; complete 16:49:53. Each outage replaced default via **192.168.0.254** for 12.0 s then restored 192.168.0.1.

| outage | target +s | recovered | recover after restore (s) | eof | reconnect same line | failover | playback-restart |
|---:|---:|---|---:|---:|---:|---:|---:|
| 1 | 300 | YES | 18.4 | 1 | 1 | 0 | 1 |
| 2 | 1500 | YES | 19.6 | 1 | 1 | 0 | 1 |
| 3 | 2700 | YES | 8.1 | 1 | 1 | 0 | 1 |
| 4 | 3900 | YES | 17.2 | 1 | 1 | 0 | 1 |
| 5 | 5100 | YES | 11.1 | 1 | 1 | 0 | 1 |
| 6 | 6300 | YES | 12.0 | 1 | 1 | 0 | 1 |
| 7 | 7500 | YES | 21.7 | 1 | 1 | 0 | 1 |

- **7/7 recovered on the same line** (eof=1, reconnect same line=1, failover=0, playback-restart=1); **0 failovers, 0 stops during soak**, 1 PID **1780090** all 131 samples, **0 frame drops at every sample**, `hwdec=rkmpp-copy` all samples, no Lua errors/hw fallback, `mpv exit rc=0`; 8 restarts = 1 initial + 7 reconnect.
- **Trim:** count **0** at every soak sample; only **one** `heap trim: ok freed=1` at **16:48:57** after final stop; stop→list 50 ms.
- **Memory:** VmRSS **203.0 → 257.7**, min 203.0, max **276.8** at +2820 s; RssAnon **106.3 → 184.5** (plateau 184.4–184.5 from +5400 s); MemAvailable **1363.6 → 1309.1**, min **1282.4** at +4080 s; swap constant 54,292 kB; max temp **65.7 °C**. Upstream served 720p30 around +5400–6000 s (RSS dip to 243.7), otherwise 1080p25 (occasionally 720p25).
- **After final stop + trim:** VmRSS **150.7 MiB**, RssAnon **93.8 MiB**, RssFile 56.9, Pss **132.9**, MemAvailable **1432.2 MiB**; 30 s later unchanged (**93.8 / 150.7 / 1434.5**). Net playing end→stopped+trim: **−107.0 VmRSS, −90.7 RssAnon, +123.1 MemAvailable** (stop+trim combined).
- **Context vs uiux16 2h10:** VmRSS 235.9→254.7 MiB, max 256.1; ours peak **276.8 MiB (+20.7 MiB higher)** — different theme (dos386 vs amber), source (acceptance 2-channel from guovin_full vs guovin_full CCTV-6) and build; **not a matched A/B**; 131 samples/7 outages same structure, 7/7 recovered, 0 failovers/drops. Post-soak trim stopped RssAnon 93.8 vs prior untrimmed 26.12.20 stops 130.2–133.9 (≈ −36–40 MiB).

## Limits / caveats (PASS with limits)

- **P0 100 ms stop-to-list outlier:** cycle stops 80/60/50 ms; quick-replay stop 50 then 100 ms, P1b 100 ms — 20 ms over the nominal 80 ms ceiling; sporadic, not seen in 3 cycles / P1 first stop / HW recheck / soak stop 50 ms. No consistent regression.
- **Soak pre-trim sample missing:** the script sampled the "before trim" row ~13 s late after trim had fired; **do not compute a soak trim delta from a before/after pair** — use P0 for isolated trim deltas. Post-trim soak values and trim count=1 are valid.
- **P1 first run's IPC dict was cleared** by the following HW launch; memory rows intact, p1b supplies 0-drops/25-fps evidence (1080p after zaps) but its first 12 s fetch was 720p30 and its stop 100 ms. No same-run full 1080p-from-start P1 IPC capture.
- **Upstream variance:** mostly 1920×1080 25, occasionally 1280×720 25/30; soak +5400–6000 s saw 720p30. Single soak, no repeat. Comparisons are same-source but not byte-identical.
- **Not re-run:** terminal `fail_list` on device (harness-covered only), five-theme smoke (uiux36 covered), real Wi-Fi radio-off (route blackhole only), battery/energy measurement. Sleep `1` minute is a synthetic test-only value (menu min 15). Temp max 65.7 °C recorded in soak only. ES stopped for runs; IPC was stats-only; P0/P1/smoke trims came from the production timer, not helper.

## Final state — restored (PASS)

`sha256sum -c` after restore: settings **`00ef232a…ebd5`**, goodlines `7b768e16…`, favorites `e3b0c442…`, recents `3660f2f6…`, resume `f5e8ba6f…` — all OK; dos386, vol70, play_info=on, hwdec=1, listen_only=0, sleep_timer=0, app_update_check=0, source guovin_full, watch `2026-12-20` 28 s + history 3590. ES active, brightness 204, no Tern/mpv/gptokeyb processes; route via 192.168.0.1; no blackhole. **app/a `26.12.20b` seq26122002 commit `d472f65`**; **app/b `26.12.20` seq26122001 commit `e59d472`**; base18. `.selfupdate` update.json **979 B `97d4ef95…`**, marker `26.12.20b`; app/a WHATS_NEW 979 B same sha; SOURCE app/a full; no app.zip; trial/bad/rolled/resume/gate3a-mpv.old absent. Acceptance playlist removed; `guovin_full` `5951bb6e…` and `radio-acceptance` `5a2520f5…` unchanged. Backup **`b4e19878…b842`** kept at `/storage/roms/.tern-uiux-test/pre-26.12.20b-update-rollback/`. No repo/git edits during the run.
