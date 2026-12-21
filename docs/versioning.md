# Versioning — flight numbers in practice (through 26.12.21c cut/built PUBLISHED)

**Current flight: `26.12.21c`** — PUBLISHED 2026-12-21T04:28:23Z (release 490703004; tag/main `db52e2b`; build `3ba3e27`; cut `8da6f14`; CI 50728075506/50728066818; 7 uploaded assets; anonymous verification PASSED); seq **26122103**; device validation Task-187 is PASS with limits (Task-187, 2026-12-21) — update PASS (app/a 26.12.21c + app/b 26.12.21b); startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, clamp100, external20→25, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged40+mpv mute; boot/quit one --volume=60 at ALSA40/20, zero at ALSA0; sleep fade mpv100→70 with ALSA40 + extend restore; limits: uinput not physical gamepad, ES uinput volume keys did not change ALSA, audibility not ear-tested, sleep synthetic, no 2h soak.

**Current flight: `26.12.21`** — PUBLISHED **2026-12-21T02:14:18Z** (release **490611535**; tag/main `v26.12.21` = `7e08ac4`; build commit `eed65a7`; CI green at `7e08ac4`: tag 50712683979, main 50712680084; 7 uploaded assets; anonymous verification PASSED); seq **26122101**; **device validation PASS with limits (Task-170, 2026-12-21)** — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 PASS; multi-address hints PASS; X2 normal ICY quick PASS; uinput not physical gamepad; 0.18 s double-tap; Ogg composition/FLAC not re-run; real Wi-Fi off open; no 2h soak. Cuts `[26.12.20, 26.12.20b, 26.12.20c, 26.12.21]`. Previous published: 26.12.20c (release 490515773; tag/main `v26.12.20c` = `9969790`; Task-163 PASS with limits). Published record below.

**Current flight: `26.12.20c`** — PUBLISHED **2026-12-20T23:46:08Z** (release **490515773**; tag/main `v26.12.20c` = `9969790`; build commit `6126b6e`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED); seq **26122003**; **device validation PASS with limits (Task-163, 2026-12-20)** — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained; terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak; record below. Cuts `[26.12.20, 26.12.20b, 26.12.20c]`. Previous published: 26.12.20b (release 490372713; tag/main `v26.12.20b` = `44ec880`; Task-156 device PASS with limits). Published record below; prior records kept.

**Implemented 2026-12-20.** The scheme in [VERSIONING.md](../reports/VERSIONING.md) is live in the tools and display code, and the first flight **`26.12.20`** was **cut, built and PUBLISHED 2026-12-20T08:20:34Z** — release **489830051**, tag/main **`v26.12.20` = `7557cf2`** (build commit `e59d472`). `release/cuts.txt` records the cut. **Device validation Task-142 is PASS (2026-12-20; actual baseline restored; limits noted below — no open failures).** This page records the implementation, usage and the first flight.

## First flight — published record

| Item | Value |
|---|---|
| Version / label | **`26.12.20`** |
| `Config.APP_VERSION` / `APP_BUILD` | `26.12.20` / `26.12.20` (alias) |
| `seq` | **`26122001`** |
| Build id | **`tern-tv-26.12.20`** |
| Final build commit | **`e59d472`** |
| GitHub PUBLISHED | **2026-12-20T08:20:34Z** |
| Release | **489830051** |
| Tag / main | **`v26.12.20`** = **`7557cf2`** |
| CI at `7557cf2` | **tag run 50601227332**, **main run 50601058734** (both green, 2026-12-20T08:20Z) |
| Cut / update `published` field | **2026-12-20T08:14:01Z** (build/cut time; GitHub publication is 08:20:34Z) |
| `release/cuts.txt` | `26.12.20` (one version) |
| Manifest `created_utc` | `2026-12-20T08:13:55Z` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** (unchanged) |
| Full zip | `tern-tv-26.12.20-full.zip` — **27,493,503 B**, 236 payload files, sha256 `4b97b3944aa861d2a61bab8fe7da2ee7e1d88d72ed365daa913b96ad1d7d8ae6` |
| Lean zip | `tern-tv-26.12.20-lean.zip` — **3,643,233 B**, 66 payload files, sha256 `868ce76b9e95144a937e54582b8068df8b5e49c558e9a672e6b44bc91c74289b` |
| Update JSON | `tern-update.json` — **981 B**, sha256 `733ba31c31cfdde8809caf41227dbbc95945268495ca92dc58a4f3b416a6e536`; schema 1, seq 26122001, version/label 26.12.20, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-20T08:14:01Z` |
| Sidecars | 92 B each: full `1644d8ef20ccaad9ec0e7537f1f52865dd065a370fbdd268ee7a089d0a011c7f`; lean `974f9d2c431f4ab0ed2c77ce092e34e37167902b4443bd16d3aae5b85c047238` |
| Source archive | reused `tern-tv-beta-20261218-uiux16-source.tar` — 281,842,225 B / `0fee7eee…a3d2` (unchanged) |
| Tag / title | **`v26.12.20`** / **`Tern TV 26.12.20`** (live) |
| Live asset URLs | `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-tv-26.12.20-{full,lean}.zip`; `…/v26.12.20/tern-update.json`; `…/v26.12.20/SHA256SUMS` |
| `SHA256SUMS` | **6,502 B**, sha256 `addffcc360b0d2d68f1b3247c9d0ae3c5b43b3f3dba89afaf5d9c46a3749e648`; **67 lines**, 20 `tern-update.json` lines ending `733ba31c` (appended first-flight full / lean / update; old lines kept) |
| Live asset set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json`); the live API has **no auto source archives** — do not claim 9/auto assets |

`VERSION` in both zips: `build=tern-tv-26.12.20`, `seq=26122001`, `version=26.12.20`, `label=26.12.20`, `commit=e59d472`. Both zips verify OK (236 full / 66 lean payload files; 238 / 68 entries including manifest + manifest.sha256); **0 `docs/` entries**. README 5,018 B / 57 lines and INSTALL 3,476 B / 56 lines ship. `--verify-update-json` OK. **Live verification:** anonymous `/download/v26.12.20/` full/lean/update 200 + matching sha; `SHA256SUMS` 200 (6,502 B); source HEAD 200; latest/download JSON build `tern-tv-26.12.20`, seq 26122001, label 26.12.20, min_seq 18, full URL under `v26.12.20`.

**Exact update notes (`notes_zh`, 3 lines):**

1. `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。`
2. `关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The first line is the one-time transition note (26.12.20 looks older than 2027.01.07 but is newer); the third is the **scoped** old-updater warning for uiux28-and-older (`min_seq` 18 still lets them jump to the first flight). See [release-notes-style.md](release-notes-style.md) §5.

## Device validation — PASS (Task-142, 2026-12-20; limits noted)

**Evidence `verification/versioning-26.12.20-20261220/report.md` (git-ignored). Overall PASS — old uiux36 app/a → first flight app/b 26.12.20; actual pre-task baseline restored; 26.12.20 left in app/b.**

- **Update PASS (old updater uiux36 → 26.12.20):** old About `Tern TV 2027.01.07 (uiux36) · 完整版`; About A → old updater dialog **`新版本 26.12.20`** with 3 notes incl. the transition line; download 3.5 MB → ready → restart. **app/b `build=tern-tv-26.12.20 seq=26122001 version=26.12.20 label=26.12.20 commit=e59d472`**; app/a stays uiux36; stub runs app/b; `selfupdate: started updated build 26.12.20 (notes)`; old bundle cleanup OK; app/trial absent; no app.zip; lua_errors=0 hw_fallback=0 new_cmp=0. update.json **981 B `733ba31c…`**; app/b/WHATS_NEW.json **981 B same sha**; marker `tern-tv-26.12.20`; SOURCE app/b full; resume_once captured old uiux36 list.
- **What's New / About / diagnostics PASS:** `06` title **`已更新到 Tern TV 26.12.20`** (no uiux/parentheses) + exact 3 notes; About Y `更新内容 · 26.12.20`; `08` overview **`Tern TV 26.12.20 · 完整版`**, **`发布于 2026-12-20`**, `程序: app/b · 26.12.20` — no `uiux36`, no `2027.01.07`, no `+dev`; exported diagnostics line 34 **`版本详情: 26.12.20 · seq 26122001 · 构建 tern-tv-26.12.20 · commit e59d472`**; About latest actual **`已是最新版本 · 26.12.20`** (literal includes 版本; superset of the planned wording).
- **Rollback dialog PASS (cancelled):** `回退到 uiux36？` + `当前版本 26.12.20 将不再自动启动。` — old target keeps old label `uiux36` while current is `26.12.20`; B cancelled, no rollback; app/a uiux36 still, app/b still 26.12.20 seq 26122001.
- **Start log + second launch PASS:** start log **`Tern TV 26.12.20 start — source=/storage/roms/TV/radio-stations.m3u …`** (no `(uiux36)`); second launch boots straight to the list, **no auto What's New**, no new `started updated` line, marker remains `tern-tv-26.12.20`.
- **Spot radio/TV PASS:** radio-acceptance 23 channels/9 groups; **RP-AAC320** real ICY **`Parra for Cuva - Luhya`**; **SomaFM MP3 + PLS** full radio screen + waiting, `TernTV/1.0` UA (PLS 1100 ms); radio `vid="no"`; TV guovin_full 1584 channels → CCTV-1 video (1280×720 H.264, `vid="auto"`); `play_info=on` shows the TV overlay per actual baseline.
- **Final state PASS — actual baseline restored:** **actual pre-task state differed from the Task-136 snapshot:** settings **`932791e6…`**, source **`/storage/roms/TV/radio-stations.m3u`** (`f2556189…`), **`play_info=on`**, `watch 2026-12-20 seconds=28` + `history=2026-12-19=3590`, recents **`3660f2f6…`**, resume **`f5e8ba6f…`**. The run backed up/restored this **actual** state (backup sha **`35d5a24b…59fc`**) — not the old `8bdcec…`/`iptv4_2`/3590 snapshot; all five `sha256sum -c` checks OK; theme dos386, vol 70. Final: app/a uiux36, **app/b 26.12.20 seq26122001 commit e59d472**, base uiux18; update.json/WHATS_NEW 981 B `733ba31c…`; marker `tern-tv-26.12.20`; no app.zip; SOURCE app/b full; trial/bad/rolled/resume/gate3a-mpv.old absent; gate3a-mpv `e02791f8…` / 15 files; `radio-acceptance.m3u` 6,793 B `5a2520f5…`; `radio-stations.m3u` `f2556189…`; WAV hashes unchanged; ES active, brightness 204, no Tern/mpv/gptokeyb; no repo/git edits.
- **Limits / notes:** actual pre-task baseline was not the task-text snapshot; restored actual per report (a Task-136-snapshot restore would be a separate decision); About latest literal is `已是最新版本 · 26.12.20`; diagnostics version/seq/build/commit is in the exported diagnostics file (line 34) — the on-screen 系统 tab lists hardware/software fields + export hint; boot animation/DOS boot line was skipped for capture (start log verified); actual baseline restored, not the stale snapshot. **No open failures.**

## 26.12.20b — second flight of 2026-12-20 (published record)

**Status: PUBLISHED 2026-12-20T20:19:45Z** — release **490372713**; tag/main **`v26.12.20b` = `44ec880`**; build commit `d472f65`; not draft/prerelease; latest; live title **`Tern TV 26.12.20b`**; **7 uploaded assets** (live API has no auto source archives); **anonymous verification PASSED**; **CI green at `44ec880`:** tag run **50674913745**, main run **50674892184** (both success 2026-12-20T20:19Z). **Device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; limits noted in the Task-156 record below; baseline restored.** `published=2026-12-20T19:59:15Z` in `tern-update.json` is the cut/build time; GitHub publication is 20:19:45Z. **26.12.20 is the previous published flight** (release 489830051; tag/main `v26.12.20` = `7557cf2`; build `e59d472`; Task-142 device PASS; actual baseline restored).

| Item | Value |
|---|---|
| Version / label | **`26.12.20b`** — the first lettered flight (second of 2026-12-20) |
| `seq` / build id / build commit | **`26122002`** / **`tern-tv-26.12.20b`** / **`d472f65`** |
| GitHub PUBLISHED | **2026-12-20T20:19:45Z** |
| Release | **490372713** |
| Tag / main | **`v26.12.20b`** = **`44ec880`** |
| CI at `44ec880` | **tag run 50674913745**, **main run 50674892184** (both green, 2026-12-20T20:19Z) |
| Device validation | **Task-156 PASS with limits (2026-12-20)** — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke, 2h10 soak/7×12 s; record below / [device-validation-26.12.20b.md](../reports/memory-efficiency/device-validation-26.12.20b.md) |
| Cut / update `published` field | **2026-12-20T19:59:15Z** (cut/build time; GitHub publication is 20:19:45Z) |
| `release/cuts.txt` | `26.12.20`, `26.12.20b` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** |
| Manifest `created_utc` | `2026-12-20T19:59:09Z` |
| Full zip | `tern-tv-26.12.20b-full.zip` — **27,496,208 B**, **237 payload / 239 entries**, sha256 `bebe348812b984841b70479307d228133aec65bb594a438d6044ab3ec6503612` |
| Lean zip | `tern-tv-26.12.20b-lean.zip` — **3,645,935 B**, **67 payload / 69 entries**, sha256 `072253e1ed07317a844b7bc3e2c2de3ec167224f14d34f2a7e516c4a922e147d` |
| Update JSON | `tern-update.json` — **979 B**, sha256 `97d4ef951b2f4e3f3f062c372744e8f5f58e2e1f7d7cd0f1d9b3d31f528aeb82`; seq 26122002, version/label 26.12.20b, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-20T19:59:15Z` |
| Sidecars | 93 B each: full `ba88a11ffc1fadd668038166359390d92c9462624d01d429d4eed52f43b81a03`; lean `ea66a7b40fe28da3bf4d337b67c74a265b4e457f09d53c9a8e90cba885466f99` |
| VERSION / payload | `build=tern-tv-26.12.20b seq=26122002 version=26.12.20b label=26.12.20b commit=d472f65`; 0 `docs/` entries; README 5,018 B / 57 lines; INSTALL 3,476 B / 56 lines ship |
| `SHA256SUMS` | **6,771 B**, sha256 `349443ce5ce915cc7a9d5c20ac2fc22b18d3fe2eaa330001f93d0d26b3eeb250`; **70 lines**, **21 `tern-update.json` lines ending `97d4ef95`** (appended 26.12.20b full/lean/update; 67 lines before) |
| Tag / title / live asset URLs | **`v26.12.20b`** / **`Tern TV 26.12.20b`** / `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20b/tern-tv-26.12.20b-{full,lean}.zip` and `…/v26.12.20b/tern-update.json` |
| Live asset set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, reused source archive 281,842,225 B / `0fee7eee…a3d2`, `tern-update.json` uploaded last) — no auto source archives |

**Exact cut/notes:** this is the first **lettered** flight: `26.12.20b`, seq 26122002, same date; it does not re-cut or rename `26.12.20` (seq 26122001). `release/cuts.txt` now has both. `--verify` OK for full (237 payload), lean (67 payload), and update JSON (`tern-tv-26.12.20b seq 26122002`).

**Exact `notes_zh`:**

1. `播放返回列表约 1 秒后自动整理内存，长时间使用更省资源。`
2. `未开启硬件解码时，播放也使用更省内存的线程设置。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The third line is the **scoped** old-updater warning (uiux28-and-older; min_seq 18 still lets them update). Do not repeat the first flight's one-time 26.12.20-vs-2027.01.07 transition line. See [release-notes-style.md](release-notes-style.md) and [CHANGELOG](../CHANGELOG.md).

**What changed:** P0 **guarded `malloc_trim(0)`** — new `src/memtrim.lua` (module #22): 1 s one-shot after `finish_stop` and terminal `fail_list`, generation guard so a newer stop supersedes stale timers, live-state check (no trim while playing/connecting/stopping), `TERN_MEM_TRIM=0` kill switch, lazy FFI/pcall no-op with `heap trim: ok freed=N` / `heap trim: unavailable`, no Lua GC/env tuning/UI work; not on zap/failover. P1 **software-decoder thread cap** — `deploy/tern-tv.sh` adds `--vd-lavc-threads=3` only on the stock/lean (`USE_HW=0`) branch, reset to empty on the hardware `rkmpp-copy` branch, recomputed per launch attempt, with `TERN_MPV_EXTRA` placed after it to override. See [memory-efficiency.md](memory-efficiency.md) for implementation, evidence and the pending device acceptance plan. Tests: `test_memtrim.py` **25**, `test_memtrim_launcher.py` **10** (4 bash probes skip on Windows; passed Linux CI run **50672784033** on `d472f65`), `test_audit4_r2.py` updated; **post-cut full suite 811 OK / 30 skipped** (pre-cut 809 / 30 before added tests; version expectations updated). **SPDX local 119** (tool OK; includes 22 untracked `github-build/` scripts); **glyphs unchanged 978/978/6585**; 22 application modules; `src/tv.lua` 2,400 lines; no new third-party/licence/hardware bundle/source archive.

## Device validation — PASS with limits (Task-156, 2026-12-20)

**Evidence `verification/memory-efficiency-26.12.20b-20261220/report.md` (git-ignored) + committed copies [reports/memory-efficiency/data/device-validation-26.12.20b/](../reports/memory-efficiency/data/device-validation-26.12.20b/) and concise record [reports/memory-efficiency/device-validation-26.12.20b.md](../reports/memory-efficiency/device-validation-26.12.20b.md). Verdict: PASS with limits — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; baseline restored; 26.12.20b left in app/a.**

- **Update PASS:** 26.12.20 app/b → 26.12.20b app/a (`新版本 26.12.20b` → ready → restart); app/a `build=tern-tv-26.12.20b seq=26122002 version=26.12.20b label=26.12.20b commit=d472f65`; app/b stays 26.12.20; update.json = app/a WHATS_NEW **979 B `97d4ef95…`**; exact 3 notes (no transition line); What's New `已更新到 Tern TV 26.12.20b`; About `Tern TV 26.12.20b · 完整版` + `发布于 2026-12-20 · 当天第 2 版` + `程序: app/a · 26.12.20b`; start log `Tern TV 26.12.20b start`; rollback dialog `回退到 26.12.20？` cancelled; lua_errors=0; no app.zip.
- **P0 real in-app timer PASS** (1080p25 H.264, rkmpp-copy, 20/20 zaps, drops 0; production timer — no helper/IPC trim): cycle 1 **201.0/134.2/1397.2 → 150.5/83.6/1445.3** MiB (VmRSS/RssAnon/MemAvail; ΔAnon **−50.6**, ΔMemAvail **+48.1**, stop→list 80 ms); cycle 2 189.7/125.1/1403.6 → 148.8/**84.2**/1441.3 (**−40.9**/**+37.7**, 60 ms); cycle 3 188.9/124.3/1401.9 → 149.4/**84.8**/1438.2 (**−39.5**/**+36.3**, 50 ms); median stopped Anon **−40.9 MiB**; post-trim 83.6→84.2→84.8 (**+1.2**, within +5); idle 104.3/57.1/1474.0; play20 223.4/106.7. `heap trim: ok freed=1` exactly once per stop (5 total incl. guards); quick replay B→A ~0.35 s: 0 trims during play, next stop trims once; rapid `x c x`: only 1 trim total; no zap trims. Stop→list 80/60/50 ms (29 stops 10–100 ms; one 100 ms outlier after quick replay; P1b also 100 ms — no consistent regression).
- **P1 SW-only thread cap PASS:** hwdec=0 → launcher and `/proc/<mpv>/cmdline` each exactly one `--vd-lavc-threads=3` + `--hwdec=no`; hwdec=1 → 0 thread options + `--hwdec=rkmpp-copy`, drops 0. SW play 180.0/120.1 vs prior SW default 201.3/141.1 (−21.3 RSS/−21.0 Anon); zap20 219.2/150.7 vs 235.6/167.0; stop-before 205.1/151.2 vs 220.8/168.4; CPU 157 vs 166%; 20/20 zaps, 0 drops; post-trim 162.4/108.5; HW recheck trim 106.0→69.0 Anon, drops 0, rkmpp-copy. p1b first 12 s 720p30 then 1080p25 0 drops, stop 100 ms.
- **Smoke PASS:** radio mp3 `vid="no"` + trim; listen-only brightness 204→0 after 3 s warning, B→204 + trim; sleep synthetic test-only 1 min fired 14:35:57 → trim 14:35:58, Anon 103.2→67.6, brightness 204; no Lua errors. Terminal fail_list not device-induced (harness-only); five-theme and real Wi-Fi radio-off not re-run.
- **2h10 soak PASS:** T0 14:38:55, 131 samples to 7800 s; 7/7 outages +300/+1500/+2700/+3900/+5100/+6300/+7500 s recovered same line after 18.4/19.6/8.1/17.2/11.1/12.0/21.7 s; eof=1, reconnect same line=1, failover=0, playback-restart=1; same PID 1780090; 0 drops every sample; 0 failovers; 0 stops during soak; restarts 8 = 1 initial + 7 reconnect; mpv rc0; Lua errors 0; trim count 0 during soak, one trim at final stop 16:48:57. VmRSS 203.0→257.7 max 276.8; RssAnon 106.3→184.5 (plateau +5400 s); MemAvail min 1282.4, end 1309.1; swap constant 54,292 kB; temp max 65.7 °C; upstream 720p30 +5400–6000 s. After stop+trim 150.7/93.8/1432.2, 30 s unchanged (93.8/150.7/1434.5); peak +20.7 MiB vs uiux16 context only (different theme/source/build).

**Limits:** soak pre-trim sample missed (use P0 for isolated trim deltas; trim count=1 and post-trim valid); single soak; quick-replay follow-up stop 100 ms and P1b stop 100 ms outliers (cycles 80/60/50; no consistent regression); terminal fail_list harness-only, five-theme and real Wi-Fi radio-off not re-run; P1 first-run IPC dict cleared and p1b first 12 s 720p30; upstream occasionally 720p25/30; sleep 1 min synthetic test-only (menu min 15); ES stopped and IPC stats-only; no battery/energy; temp max 65.7 °C in soak only.

## 26.12.20c — third flight of 2026-12-20: AUDIT-9 W1/W3/W4 (published record)

**Status: PUBLISHED 2026-12-20T23:46:08Z** — release **490515773**; tag/main **`v26.12.20c` = `9969790`**; build commit `6126b6e`; not draft/prerelease; latest; live title **`Tern TV 26.12.20c`**; **7 uploaded assets** (live API has no auto source archives); **anonymous verification PASSED**; **CI green at `9969790`:** tag run **50696451646**, main run **50696448810**. **Device validation Task-163 is PASS with limits (2026-12-20) — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained (limitation; harness proves filter; normal RP titles show); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak; record below.** `published=2026-12-20T23:31:31Z` in `tern-update.json` is the cut/build time; GitHub publication is 23:46:08Z. **26.12.20b is the previous published flight** (release 490372713; PUBLISHED 2026-12-20T20:19:45Z; tag/main `v26.12.20b` = `44ec880`; build `d472f65`; CI 50674913745/50674892184; 7 uploaded assets; anonymous verification PASSED; Task-156 device PASS with limits). **26.12.20** previous published Task-142 PASS; **uiux36** previous published Task-136 PASS with limits.

| Item | Value |
|---|---|
| Version / label | **`26.12.20c`** — third flight of 2026-12-20 |
| `seq` / build id / build commit | **`26122003`** / **`tern-tv-26.12.20c`** / **`6126b6e`** |
| GitHub PUBLISHED | **2026-12-20T23:46:08Z** |
| Release | **490515773** |
| Tag / main | **`v26.12.20c`** = **`9969790`** |
| CI at `9969790` | **tag run 50696451646**, **main run 50696448810** |
| Device validation | **PASS with limits — Task-163 (2026-12-20):** update PASS (app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained; terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak — record below / [audit9-device-validation-26.12.20c.md](../reports/audit9-device-validation-26.12.20c.md) |
| Cut / update `published` field | **2026-12-20T23:31:31Z** (cut/build time; GitHub publication is 23:46:08Z) |
| `release/cuts.txt` | `26.12.20`, `26.12.20b`, `26.12.20c` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** |
| Manifest `created_utc` | `2026-12-20T23:31:24Z` |
| Full zip | `tern-tv-26.12.20c-full.zip` — **27,498,354 B**, **237 payload / 239 entries**, sha256 `e17b1c0e05f3e74af359c2aa004483dc60b2a3685814409f36d5d8cd282a57f1` |
| Lean zip | `tern-tv-26.12.20c-lean.zip` — **3,648,095 B**, **67 payload / 69 entries**, sha256 `d96f819c0e9751bddbb284330b3dc401c06421449da2106579dc1aecbcb1c686` |
| Update JSON | `tern-update.json` — **975 B**, sha256 `8ab4acb7d33084ec8bd87379da81e44794a16a4afa23c8a597d3d0b92913d5ec`; seq 26122003, version/label 26.12.20c, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-20T23:31:31Z` |
| Sidecars | 93 B each: full `361a88fb2be1979579ff0c2d806f57ecbe09f10d018bbddc0cac3bdb775210ee`; lean `a4893bea1f1c568b9201ce07e2e9e00a098099ecb6c6476ebeacb44a0ccad59e` |
| VERSION / payload | `build=tern-tv-26.12.20c seq=26122003 version=26.12.20c label=26.12.20c commit=6126b6e`; 0 `docs/` entries; README 5,018 B / 57 lines; INSTALL 3,476 B / 56 lines ship |
| `SHA256SUMS` | **7,040 B**, sha256 `2046f1a68d22f2aaf0d53f2c5b8facf3abf763e35a52b57b5df09f3de00b43ed`; **73 lines**, **22 `tern-update.json` lines ending `8ab4acb7`** (appended 26.12.20c full/lean/update; 70 lines before) |
| Tag / title / live asset URLs | **`v26.12.20c`** / **`Tern TV 26.12.20c`** / `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20c/tern-tv-26.12.20c-{full,lean}.zip` and `…/v26.12.20c/tern-update.json` |
| Live asset set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, reused source archive 281,842,225 B / `0fee7eee…a3d2`, `tern-update.json` uploaded last) — no auto source archives; anonymous verification PASSED |

**Exact cut / notes:** this is the third flight of 2026-12-20; it does not re-cut or rename 26.12.20 / 26.12.20b. `release/cuts.txt` now has all three. `--verify` OK for full (237 payload), lean (67 payload), update JSON (`tern-tv-26.12.20c seq 26122003`). **Exact `notes_zh`:**

1. `电台歌曲标题不再误隐藏含 &、?、#、= 或 Op.9、Vol.3 等名称。`
2. `电台播放时按 START 熄屏，任意键唤醒，B 继续停止。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The third is the scoped old-updater warning (uiux28-and-older; min_seq 18 still lets them update). See [release-notes-style.md](release-notes-style.md) · [CHANGELOG](../CHANGELOG.md) · [audit9-remediation.md](audit9-remediation.md).

**What changed — AUDIT-9:** **W1 FIXED** — `src/overlays.lua` narrows `radio_meta_candidate()`: real metadata may contain `&`, `?`, `#`, `=` and dot-ending names (`Op.9 No.2`, `K.331`, `No.1`, `Vol.3`, `ft.X`); all 14 AUDIT-9 titles show; junk file/URL/station/Unknown/invalid UTF-8 remain hidden; `media-title` fallback stays strict `Artist - Title`. **W3 FIXED** — retro radio hints 20 px; radio-only `L2/R2 音量`; `START 熄屏` added; modern 7/8 fit (828.9/980.1 ≤ 1000), retro 7/8 fit (814/936 ≤ 945); TV hints unchanged. **W4 FIXED (screen-off)** — START on radio playing arms one-shot `radioDark` (listen-only state machine): 3 s warning `熄屏 · 屏幕将在 3 秒后关闭 · B 停止` → backlight 0; any key → 5 s 30% dim peek consumed; START during peek re-darkens immediately; B stops + restores full brightness; START pending/dark no-op; auto EOF/failover preserve dark; user zap/switch_line wakes; terminal fail_list/sleep/quit/listen_only restore. **Trade-off:** radio START no longer previous channel / radio `上一台` chip hidden; TV START previous unchanged. **W4 audio-only detection DEFERRED** (filename rule unchanged). **W2 ACCEPTED/deferred** — not a leak (plateau RssAnon 184.5 MiB, MemAvailable min 1282.4 MiB; no mid-play trim this flight). Evidence: [reports/AUDIT-9.md](../reports/AUDIT-9.md) · [reports/audit9-evidence/](../reports/audit9-evidence/) · [reports/audit9-ui-evidence.png](../reports/audit9-ui-evidence.png) · [radio-mode.md](radio-mode.md) · [radio-acceptance.md](radio-acceptance.md).

**Tests / counts (post-cut):** **854 OK / 30 skipped** (811 + new `test_audit9_regressions.py` **26** + independent `test_audit9_acceptance.py` **16**); `test_radio_mode_ui.py` **21** updated; `test_audit8_regressions.py` 7, `test_audit3_power.py` 22 (1 skip), `test_audit2` 12 unchanged. **SPDX local 121** (tool OK; tracked clean **99 after commit**; includes 22 untracked `github-build/` scripts); 22 application modules; `src/tv.lua` 2,400 lines; glyphs 978/978/6585; no new third-party/licence/bundle/source archive.

**Device validation — PASS with limits (Task-163, 2026-12-20):** evidence [audit9-device-validation-26.12.20c.md](../reports/audit9-device-validation-26.12.20c.md) + [audit9-device-evidence-26.12.20c/](../reports/audit9-device-evidence-26.12.20c/). **Update PASS — actual slots app/b 26.12.20c + app/a 26.12.20b** (actual baseline app/a b + app/b 26.12.20; updater filled inactive app/b; not task-text a c/b b); About `Tern TV 26.12.20c · 完整版` + `发布于 2026-12-20 · 当天第 3 版` + `程序: app/b · 26.12.20c`; update.json/app/b WHATS_NEW 975 B `8ab4acb7…`; 3 notes; rollback `回退到 26.12.20b？` cancelled; start log; lua0. **W1 limitation:** Rondo Classic + RP Mellow (150 s each) / RTHK4 / France Musique sent 0 non-empty ICY; normal RP Main Mix AAC-LC showed `Simple Minds - Elysium` / `Neil Young - Like a Hurricane`; **no real `&`/Op./No./K. title observed**; harness proves filter (14-title + junk). **W3 PASS:** radio hints 20 px in DOS386/mono/modern, 7 items incl. `START 熄屏` + `L2/R2 音量`, no `同按 静音`, no `上一台`; TV unchanged. **W4 PASS with limits:** warning `熄屏 · 屏幕将在 3 秒后关闭 · B 停止`; second START pending consumed; dark 0; START dark → 61 dim peek consumed, no play_previous; START peek → re-dark 0 no second warning; UP peek → auto-dark 5 s; B dark → 204/list/30 ms/trim1, `.backlight_saved` absent; START list → menu/radioDark cleared; TV START previous PASS; REPLAY MP3 stall→recover dark 0 40 s same PID; CNR-1 HLS dark; RP-AAC320 stall→terminal stop 204/list/trim, **no EOF reconnect**. **Limits:** no true `eof reconnect same line` while dark; no multi-address radio; real Wi-Fi radio-off NOT tested; no 2h soak. **Terminal fail_list PASS**; final state restored actual baseline (a6464cd6/548a21b3/63c76bbc/0b97d9d0; iptv4_2 vol80 play_info off watch541; app/a b, app/b c, base18).

## 26.12.21 — first flight of 2026-12-21: AUDIT-10 X1/X2/X4, X3 no guard (published record)

**Status: PUBLISHED 2026-12-21T02:14:18Z** — release **490611535**; tag/main **`v26.12.21` = `7e08ac4`** (config-fix commit; tag moved from `cc86333`; initial CI failed because cut config uncommitted; `7e08ac4` includes `src/config.lua` 26.12.21 + restored workflow); build commit `eed65a7`; not draft/prerelease; latest; live title **`Tern TV 26.12.21`**; **7 uploaded assets**; **anonymous verification PASSED**; **CI green at `7e08ac4`:** tag run **50712683979**, main run **50712680084**. **Device validation Task-170 is PASS with limits (Task-170, 2026-12-21) — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; multi-address radio hints PASS; X2 normal ICY quick PASS; limits: uinput input not physical gamepad, double-tap tested 0.18 s gap, Ogg composition/FLAC not re-run, real Wi-Fi radio-off open, no 2h soak.** `published=2026-12-21T01:51:57Z` in update JSON is cut/build time. **26.12.20c is the previous published flight** (release 490515773; PUBLISHED 2026-12-20T23:46:08Z; tag/main `v26.12.20c` = `9969790`; build `6126b6e`; CI 50696451646/50696448810; 7 uploaded assets; anonymous verification PASSED; Task-163 PASS with limits — actual slots app/b c + app/a b; W1 real classical/& positive not obtained; no true EOF reconnect while dark; no multi-address radio; real Wi-Fi radio-off not tested; no 2h soak).

| Item | Value |
|---|---|
| Version / label | **`26.12.21`** — first flight of 2026-12-21 |
| `seq` / build id / build commit | **`26122101`** / **`tern-tv-26.12.21`** / **`eed65a7`** |
| GitHub PUBLISHED | **2026-12-21T02:14:18Z** |
| Release | **490611535** |
| Tag / main | **`v26.12.21` = `7e08ac4`** (config-fix; tag moved from `cc86333`); build commit `eed65a7` |
| CI at `7e08ac4` | **tag run 50712683979**, **main run 50712680084** (final green; initial CI at `cc86333` failed because cut config was uncommitted) |
| Device validation | **PASS with limits — Task-170 (2026-12-21):** update PASS (app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 PASS; multi-address hints PASS; X2 normal ICY quick PASS; limits: uinput not physical gamepad, 0.18 s double-tap, Ogg composition/FLAC not re-run, real Wi-Fi off open, no 2h soak — record [audit10-device-validation-26.12.21.md](../reports/audit10-device-validation-26.12.21.md) |
| Cut / update `published` field | **2026-12-21T01:51:57Z** (cut/build time; GitHub publication 02:14:18Z) |
| `release/cuts.txt` | `26.12.20`, `26.12.20b`, `26.12.20c`, `26.12.21` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** |
| Manifest `created_utc` | `2026-12-21T01:51:50Z` |
| Full zip | `tern-tv-26.12.21-full.zip` — **27,501,222 B**, **237 payload / 239 entries**, sha256 `2a70fc492508cc24c217738c09e9ad825adc0eda65eaa6f2f063b86a150b8196` |
| Lean zip | `tern-tv-26.12.21-lean.zip` — **3,650,934 B**, **67 payload / 69 entries**, sha256 `2e632b3f354fd25506eb38e87d6ed4e5f9d712654365fa8a5b7599dd0c3c5387` |
| Update JSON | `tern-update.json` — **978 B**, sha256 `6ca7dcc1643494f5b78af5c801b1e5da8a324a3b9e83e93ad616d70d69477e62`; seq 26122101, version/label 26.12.21, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-21T01:51:57Z` |
| Sidecars | 92 B each: full `0c0e9938efa4d131be92ee879fcc084eaa91ffc347eea4c0dd565fb3ffab993e`; lean `c934b5f366c72e8e9d8d8a09fbe71ea7f0dbb0a7d9614910c0625bf850fb415a` |
| VERSION / payload | `build=tern-tv-26.12.21 seq=26122101 version=26.12.21 label=26.12.21 commit=eed65a7`; 0 `docs/` entries; README 5,018 B / 57 lines; INSTALL 3,476 B / 56 lines ship |
| `SHA256SUMS` | **7,307 B**, sha256 `795f15feb743b4796180567f35bd756e922076cf481e9c57b597752572dcac69`; **76 lines**, **23 `tern-update.json` lines ending `6ca7dcc1`** (appended 26.12.21 full/lean/update; 73 lines before) |
| Tag / title / live asset URLs | **`v26.12.21`** / **`Tern TV 26.12.21`** / `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21/tern-tv-26.12.21-{full,lean}.zip` and `…/v26.12.21/tern-update.json` |
| Live asset set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, reused source archive 281,842,225 B / `0fee7eee…a3d2`, `tern-update.json` uploaded last) — no auto source archives; anonymous verification PASSED |

**Exact `notes_zh`:**

1. `电台 START 单击回到上一台，双击熄屏；熄屏后任意键亮屏。`
2. `Ogg 电台会显示“歌手 - 曲名”；电台信息卡标注 L2+R2 静音。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Third is scoped old-updater warning (uiux28-and-older; min_seq 18 still lets them update). See [release-notes-style.md](release-notes-style.md) · [CHANGELOG](../CHANGELOG.md) · [audit10-remediation.md](audit10-remediation.md).

**What changed — AUDIT-10:** **X1 FIXED via tap-only redesign** — Task-167 found HW mpv 0.42/SDL complex binding emits only `press` (4/4 injected q at 0.10/0.80/0.40/0.10 s → `q:press` only; stock 0.34 standalone no q events; physical gptokeyb release not tested), so hold-0.8 s Option A was dropped. Normal radio: first START tap arms **0.35 s** timer; second press inside → **熄屏**; timer expiry → single tap **上一台**. Session-bound `watchSeq`; stop/B/sleep/EOF discard; press after timer = new cycle. TV/list/dialog/dark wake/sleep-warn/`radioDark` pending-peek-dark/listen-only act immediately; pending/peek/dark consumed, never previous; paused radio single=previous/double=off. Radio chip **`START 上一台 · 双击熄屏`** (340 px fs22); radio bottom row **6 single/7 multi**, no START; TV chip exact `START 上一台` unchanged. New glyph **击** → **979/979/6584**. **Trade-off:** single tap waits up to 0.35 s; screen-off is double-tap not hold; no gptk change. **X2 FIXED** — `icy-title`/`streamtitle`/`title` + `artist` case-insensitive; ICY wins; compose `Artist - Title` when no ICY and title lacks `' - '` with valid artist; junk artist → title; artist-only waits; invalid UTF-8 once/station; media-title unchanged; Task-167 device limited (Dance Wave only title=station; LISTEN.moe no tags; both wait; no real composed positive). **X3** — device FLAC titles **ABSENT not stale → no guard** (RP Mellow 327 samples/333 s + Rondo 324/331 s metadata `{}`/empty ICY across 1 change each; stock 0.34 identical; limit 1 change/station). **X4 FIXED** — wake texts `熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止` / `只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止` (boxes 620→780); radio info card 4th row `L2+R2 同按 静音` (sleep below; h176/214; TV card unchanged); modern x=20/width984 gap18 (TV 7 fit; radio 6/7). Naming-rule hint/audio-only detection deferred; real Wi-Fi radio-off open; no 2h soak; W2 accepted. Evidence: [reports/AUDIT-10.md](../reports/AUDIT-10.md) · [audit10-ui-evidence.png](../reports/audit10-ui-evidence.png) · [audit10-evidence/](../reports/audit10-evidence/) · [Task-167 checks](../reports/audit10-device-checks-20261221.md) + [evidence](../reports/audit10-device-evidence-20261221/) · [radio-mode](radio-mode.md) · [radio-acceptance](radio-acceptance.md).

**Tests / counts (post-cut):** **890 OK / 30 skipped** (854 + new `test_audit10_regressions.py` **27** + `test_audit9_acceptance.py` 16→**24**); `test_audit9_regressions.py` 26; `test_radio_mode_ui.py` 21; `test_audit3_power.py` / `test_uiux11_features.py` updated. **SPDX local 122** (tool OK; tracked clean **100 after commit**; includes 22 untracked `github-build/` scripts); 22 application modules; `src/tv.lua` 2,400 lines; glyphs 979/979/6584; no new third-party/licence/bundle/source archive.

**Device validation — PASS with limits (Task-170, 2026-12-21):** X1 real radio single tap → 上一台 after 0.35 s / double tap → 熄屏; chip; radio 6/7; TV unchanged; pending/peek/dark/list/sleep-warn/listen-only immediate; timer discard on B/terminal/sleep/EOF; X2 real Ogg station with separate title+artist; X3 longer FLAC window; X4 wake texts/info card/padding/TV fit; carried-over terminal fail_list, real Wi-Fi radio-off (open), five-theme, no 2h soak. **Device validation — PASS with limits (Task-170, 2026-12-21):** evidence [audit10-device-validation-26.12.21.md](../reports/audit10-device-validation-26.12.21.md) + [evidence](../reports/audit10-device-evidence-26.12.21/); update PASS actual slots app/a 26.12.21 + app/b 26.12.20c; X1 single tap ~0.43 s / double 0.18 s → warning not previous, pending/dark/peek/stop guards PASS, chip `START 上一台 · 双击熄屏`, radio bottom 6/7, TV 7 hints + `START 上一台`; X4 warnings/info mute row/padding/TV hints PASS; multi-address hints PASS; X2 RP ICY `Queens of the Stone Age - I Never Came` shown; limits: uinput not physical gamepad, 0.18 s double-tap, Ogg composition/FLAC not re-run, real Wi-Fi off open, no 2h soak; final baseline restored.

## 26.12.21c — third flight of 2026-12-21: ALSA Master single volume master (published record)

**Cut/built 2026-12-21T04:17:43Z via atomic tooling; code/build commit 3ba3e27; cut auto-commit 8da6f14; seq 26122103; build tern-tv-26.12.21c; cuts [...,26.12.21b,26.12.21c]; manifest 2026-12-21T04:17:36Z; bundle e02791f8e6bf; min_seq 18.** Full 27,505,349 B `8d39624c…97f2` (237/239); lean 3,655,072 B `2b20b020…4871` (67/69); update 987 B `7da822b3…2c0a`; sidecars 93 B `f71c2cbb…b418`/`a178f12d…68f3`; `SHA256SUMS` 7,845 B `249296c3…bd07` **82 lines** (25 update lines ending `7da822b3`). **ALSA Master is the single volume master; app mirrors it.** Task-182 read-only: saved app volume 100 vs ALSA Master 40; one ALSA softvol Master; details [volume-master.md](volume-master.md) · [reports/volume-master-readonly-20261221.md](../reports/volume-master-readonly-20261221.md). 0% = mpv digital zero floor (mpv0 at Master0; mpv100 any >0); mute mpv-only; boot/quit 60% once + fresh is_audible; sleep fade mpv-only; fallback/probe limits. **Tests 960/30; SPDX local 127 (clean tracked 105); 22 modules; tv 2400; glyphs 979/979/6584.** **Device validation Task-187 is PASS with limits (Task-187, 2026-12-21) — update PASS (app/a 26.12.21c + app/b 26.12.21b); startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, clamp100, external20→25, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged40+mpv mute; boot/quit one --volume=60 at ALSA40/20, zero at ALSA0; sleep fade mpv100→70 with ALSA40 + extend restore; limits: uinput not physical gamepad, ES uinput volume keys did not change ALSA, audibility not ear-tested, sleep synthetic, no 2h soak.**

## Next-release workflow — atomic cut/pre-tag (AUDIT-11 Y1, from 26.12.21b)

**code commit → `--cut` auto-commit → docs commit → `--pre-tag` → tag/push.** 1) commit code/tests. 2) Run `build_release.py --cut` from a clean worktree: refuses dirty worktree before writes; builds; auto-commits cut-owned files (`src/config.lua`, `release/cuts.txt`, `release/tern-update.json`, new `release/*.sha256`; zips gitignored) as `cut: <ver> (tern-tv-<ver>)` (here **a53dd31**); verifies `git status --porcelain -- src/config.lua release/` empty else `commit the cut first`; skip guard/auto-commit in `tests/.tmp`. 3) Commit docs/release notes/body/SHA256SUMS — **do NOT edit `src/config.lua` in the docs commit**. 4) Run `build_release.py --pre-tag [REF]`: validates target commit config/cuts/update-json agreement + seq + tag safety. 5) Tag/push/publish only after pre-tag passes. CI uses `set -o pipefail; run_tests.py 2>&1 | tee test.log` + permanent `FAIL:/ERROR:`/`Ran`/`FAILED` in `$GITHUB_STEP_SUMMARY`; no temp diagnostic commits. Six historical `temp:` commits from 26.12.21 debugging remain in main history (no rewrite). Build failure leaves cut-owned files uncommitted. [docs/audit11-remediation.md](audit11-remediation.md) · [release/README.md](../release/README.md).

## 26.12.21b — second flight of 2026-12-21: AUDIT-11 Y1/Y2/Y3 (published record + CI/tag history)

**PUBLISHED 2026-12-21T03:25:58Z — release 490660263; tag/main v26.12.21b = 1ffae78; build 7fb42e5; cut auto-commit a53dd31; docs 8497ba6; test update 8785a8a; tooling fix 1ffae78; CI green at 1ffae78 tag 50720921235/main 50720917455; 7 assets; anonymous verification PASSED. CI failure history: 8497ba6 failed stale version tests (fixed 8785a8a); 8785a8a failed dirty-tree tooling test hardcoded 26.12.21 (fixed 1ffae78); tag moved prepublication 8497ba6→8785a8a→1ffae78; --pre-tag correctly refused existing tag at different commit; no temp debug commits; CI annotations/tail e7c3e2b surfaced failures.** Cut/built 2026-12-21T03:07:23Z; seq 26122102; build tern-tv-26.12.21b; cuts [26.12.20, 26.12.20b, 26.12.20c, 26.12.21, 26.12.21b]; manifest 2026-12-21T03:07:16Z; bundle e02791f8e6bf; min_seq 18.** Full 27,502,407 B `9ef43159…12cd` (237/239); lean 3,652,140 B `71feb3b7…b7f3` (67/69); update 962 B `0983063e…9380`; sidecars 93 B full `8c3bf9c0…df346`, lean `f3c8ff77…87637`; `SHA256SUMS` 7,576 B `b8c8dd8d…0e7c` **79 lines** (24 update lines ending `0983063e`). Notes: `电台信息卡在像素主题下加高，静音提示不再贴住边框。` / `只听模式下的电台，按 START 也会回到上一台。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` **Y1** atomic cut/pre-tag workflow; **Y2** retro card y508/470 h186/224 bottom694; **Y3** radio listen-only pending/peek START → previous. **Tests 922/30 (versioning_ui 21); SPDX local 125 (clean tracked 103 after commit); glyphs 979/979/6584; 22 modules; tv 2400.** **PUBLISHED; device pending Task-177 — no 26.12.21b PASS.** Previous published 26.12.21 (490611535; 7e08ac4; Task-170 PASS with limits).

## The scheme at a glance

- **Format:** `YY.MM.DD` + optional lower-case `b`–`z`; regex `^\d{2}\.\d{2}\.\d{2}[b-z]?$`. `26.12.20` is the first flight of 20 Dec 2026 (bare = flight 1); `26.12.20b` second; `26.12.21` next day. Lower-case only; `a` is not a valid suffix.
- **Date = UTC day the release was cut** (the build day). It matches `published` in `tern-update.json`. Publication may slip a day: keep the version, `published` records the real time; re-cut only if rebuilding.
- **A cut version is never reused**, even if unpublished. `release/cuts.txt` lists every cut (comments allowed); git tags `v<flight>` are the published record. Gaps are fine; max 26 flights per day.
- **`seq` is derived, not maintained:** `seq = YYMMDD × 100 + flight` (bare 1, `b` 2, … `z` 26). `26.12.20` → `26122001`; `26.12.20b` → `26122002`; `26.12.21` → `26122101`. A later date always wins; a later flight the same day wins.
- **Why it looks older:** `26.12.20` vs `2027.01.07`; `26.12.20` sorts before `2027.01.07` as text. The updater compares `seq` only: **26122001 > 36**. Don't "fix" the date to look larger.

## `--cut`: one command picks the version

From the repo root:

```sh
python tools/build_release.py --cut --update-json \
  --note-zh "版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。" \
  --note-zh "关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。" \
  --note-zh "从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。"
```

- `--cut` computes `next_flight()` from **git tags `v…` + `release/cuts.txt`** (not from `Config`), appends the chosen version to `release/cuts.txt`, writes `APP_VERSION`/`APP_BUILD`/`APP_SEQ` into `src/config.lua`, then builds `tern-tv-<version>-{full,lean}.zip` as `tern-tv-<version>`. The command above also writes `release/tern-update.json` with the three notes.
- `--dry-run` prints the chosen version/build id/seq and writes **nothing**. To preview: `python tools/build_release.py --cut --dry-run`.
- `--cut` cannot be combined with a positional `BUILD_ID`/`--build-id`, `--verify`, `--verify-update-json`, or a non-empty `TERN_BUILD_ID` env (`--cut` chooses the version/build id); it also refuses when the day's flights are exhausted.
- The cut itself is recorded even if the build is never published (`release/cuts.txt`); that is the point of rule 4. Commit `cuts.txt` with the release docs so the next cut sees it.
- First cut on 2026-12-20 produced **`26.12.20`** (`seq 26122001`): `release/cuts.txt` = `26.12.20`; `src/config.lua` now has `APP_VERSION = "26.12.20"`, `APP_BUILD = "26.12.20"`, `APP_SEQ = 26122001`.

## `--verify`: four flight checks (plus warnings)

`python tools/build_release.py --verify <zip>` and `--verify-update-json release/tern-update.json` apply these once the version is flight-shaped (`^\d{2}\.`; old 4-digit legacy versions keep their old verification without flight checks):

1. Version matches the regex and is a **real calendar date** (`26.02.30` rejected).
2. `seq == flight_seq(version)` and build id `tern-tv-<version>`; `label == version` where applicable.
3. Version is **not already a published tag** `v<version>`.
4. `seq` is higher than the **latest published release** (highest `v…` flight seq or legacy `uiuxNN` tag; legacy max was 36).

- **`--allow-published`** re-verifies an already tagged/published flight release: it skips the duplicate-tag check and excludes that version's own tag from the "latest published" comparison (so `v26.12.20` can be checked after creation).
- **Published-date warning (non-fatal):** if the `published` date differs from the flight version's date by more than one day, verify prints `WARNING: published date … differs from flight version date … by more than one day`; it does not fail the check.
- Other checks (unchanged): manifest/payload completeness and hashes, variant rules, bundle SHA256SUMS, `VERSION` vs `src/config.lua` (skip with `--no-config-check`), optional `--previous-update-json` seq-greater check, update JSON sizes/hashes/URLs/bundle_id. `--check-config` requires update JSON to match current config.
- Result on first flight: full/lean **VERIFY OK** (236 / 66 payload), **VERIFY UPDATE JSON OK** (`tern-tv-26.12.20 seq 26122001`). SHA lines were checked against `release/` files (20 update lines; historical lines kept).

## Identity, display and dev builds

- **Tag / assets / title:** tag **`v26.12.20`**, title **`Tern TV 26.12.20`**, asset URLs under `/releases/download/v26.12.20/…`; `releases/latest/download/tern-update.json` unchanged. Old tags `uiux16`…`uiux36` stay untouched.
- **`VERSION` / build id:** `tern-tv-26.12.20`; VERSION has `build`, `seq`, `version`, `label`, `commit`; `APP_BUILD` remains an alias of `APP_VERSION` (and the zip label), canonical build id is `tern-tv-<version>`.
- **Release identity:** a flight build is a **release** only when `APP_DIR/VERSION` matches the running version/build/seq (synthetic VERSION written by `--cut`/build). `Util.version_meta()` handles identity; `Util.flight_info()` parses dates/flights and supports `+dev` round-trip.
- **Dev builds:** a working-tree harness, hand-copied `src/`, or a missing/mismatched `VERSION` reports **`26.12.20+dev`** and About shows **`开发版 · 尚未发布`** (with `版本日期 2026-12-20`); `seq` stays the last cut (`26122001`). A test build cannot be mistaken for a published one. Old 4-digit versions are never dev-suffixed — rollback targets keep the legacy `2027.01.07 (uiux36)` style.
- **About:** `Tern TV 26.12.20 · 完整版`; below it `发布于 2026-12-20` (and `· 当天第 N 版` for b…z). Diagnostics keep version, `seq`, build id and commit. Boot lines show `26.12.20`; up-to-date / available / What's New / toast / after-update / start log use the flight version; rollback to an old target still shows its old label.
- **Old-device migration:** uiux18–36 compare `seq` with their own 18–36; `26122001 > 36`, `min_seq` stays 18; the stub accepts any digit string and shell `[ -gt ]` handles it (below 2³¹ until 2100). Old devices show `label` from the manifest, which equals `26.12.20`.

## Old → new map

The full label↔version map is in [CHANGELOG.md](../CHANGELOG.md) (`## Old → new version map`). Summary: `uiux16` = 2026.12.18, `uiux17` = 2026.12.19, `uiux18` = 2026.12.20, … `uiux29` = 2026.12.31, `uiux30` = 2027.01.01, … **`uiux36` = 2027.01.07 = published 2026-12-20**. The first flight `26.12.20` is a new identity, not a rename of uiux36; the previous published release remains uiux36. Old tags and old release records are historical and unchanged.

## Testing / counts (first flight)

- **775 tests, OK (26 skipped on Windows; four shell-updater tests skip here and run on Linux CI)** — full local suite; new `tests/test_versioning.py` **18** (math/vectors, cuts, `--cut` temp builds, verify/tamper/allow-published/published warning) and `tests/test_versioning_ui.py` **17** (flight_info/dev detection, About rows modern+retro, self-update messages, rollback, boot lines). Existing UI tests updated for flight display.
- **SPDX:** local working tree **116** covered files (tool reports OK on all 116; includes 22 untracked `github-build/` scripts); clean tracked basis **94 after commit** (92 previously tracked covered + 2 new test files). Historical 111 counts were dirty-tree measurements; see [audit8-remediation.md](audit8-remediation.md).
- **Glyphs 978 / 978 / 6585** — first-flight glyph changes promote `期`/`构` to unifont+fusion and drop those two from fallback; 21 application modules; `src/tv.lua` 2,400 lines. No new third-party component, licence text, hardware bundle or source archive.
- README **57 lines / 5,018 B** (cap 16,384; pointer minimal); INSTALL untouched **56 lines / 3,476 B**; both shipped short pages keep no release logs/hashes. `docs/` is repo-only.

## Limits / publication state

- **26.12.21 is PUBLISHED (release 490611535; tag/main `v26.12.21` = `7e08ac4` — config-fix, tag moved from `cc86333`; build eed65a7; CI green at `7e08ac4`: 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED); device validation Task-170 is PASS with limits (Task-170, 2026-12-21) — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; multi-address radio hints PASS; X2 normal ICY quick PASS; limits: uinput input not physical gamepad, double-tap tested 0.18 s gap, Ogg composition/FLAC not re-run, real Wi-Fi radio-off open, no 2h soak.** **26.12.20c is PUBLISHED (release 490515773; tag/main `v26.12.20c` = `9969790`; CI green at `9969790`; 7 uploaded assets; anonymous verification PASSED); device validation Task-163 is PASS with limits (2026-12-20) — actual slots app/b 26.12.20c + app/a 26.12.20b; W1 real classical/& positive not obtained; no true EOF reconnect while dark; no multi-address radio; real Wi-Fi radio-off not tested; no 2h soak.** **26.12.20b is PUBLISHED (release 490372713; tag/main `v26.12.20b` = `44ec880`; CI green at `44ec880`; 7 uploaded assets; anonymous verification PASSED); device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 timer, P1 SW cap, smoke, 2h10 soak/7×12 s.** **26.12.20 published facts:** release **489830051**, PUBLISHED **2026-12-20T08:20:34Z**, not draft/prerelease, latest; live title `Tern TV 26.12.20`; tag/main `v26.12.20` = `7557cf2`; build `e59d472`; CI green at `7557cf2` (tag 50601227332, main 50601058734); **7 uploaded assets** (no auto source archives), all sizes/digests verified live. `published=2026-12-20T08:14:01Z` in `tern-update.json` is the cut/build timestamp; GitHub publication is 08:20:34Z. **Device validation Task-142 is PASS (update, What's New/About/diagnostics, rollback dialog, start log/second launch, radio/TV spots; actual baseline restored) — limits noted in the Task-142 section; no open failures.**
- `release/cuts.txt` is append-only history; never delete a cut to reuse a version. `--allow-published` is for re-verification only; it does not erase the duplicate-tag rule for new versions.
- The same-day letter scheme has at most 26 flights; `--cut` refuses after `z`. A version cut but not published still consumes its version. Publication date >1 day from version date is a warning only (rule 5).
- Old releases/notes/README logs remain historical and keep their old labels; no retroactive rename. Audits, guides, evidence and `radio-stations.m3u` now live under [reports/](../reports/README.md) and are committed documentation; `reports/` and `docs/` are never shipped in release zips.
- **Release/commit guide:** the 26.12.20 cut is committed and tagged `v26.12.20` = `7557cf2` (build commit `e59d472`); publication is recorded in [release/README.md](../release/README.md) and the live body in [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md). For the next flight: `python tools/build_release.py --cut ...` (never reuse a cut); commit the new config/cuts/zips/sidecars/SHA/docs; tag `v<version>`; reports and docs are documentation only and never shipped.

**Related:** [VERSIONING.md](../reports/VERSIONING.md) · [release-notes-style.md](release-notes-style.md) · [selfupdate.md](selfupdate.md) · [CHANGELOG.md](../CHANGELOG.md) · [release/README.md](../release/README.md) · [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md) · [docs/releases/README.md](releases/README.md) · [tests/README.md](../tests/README.md) · [audit8-remediation.md](audit8-remediation.md).
