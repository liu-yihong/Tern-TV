# uiux23 post-release device hardening — sound reality, rollback rehearsal and quit-sound tail fix (unreleased)

**Status: post-release hardening on `main`; uiux23 is still the latest published release and its published artifacts are unchanged.** The quit-sound natural-tail fix is main commit **`605ff98`** and is **unreleased** (it is not in any uiux23 zip). `tests/run_tests.py`: **510 tests, OK (13 skipped)** — same count as before, with one new assertion. No release notes, GITHUB body, `SHA256SUMS`, sidecars, JSON or zips changed. Device evidence is under git-ignored `verification/`.

**Release baseline (unchanged):** uiux23 PUBLISHED 2026-12-19T17:06:27Z; release 489277089; tag `uiux23` = `8f28200`; build commit `45d7970`; full 290 payload files / 27,737,640 B / sha256 `43161e493205109687de1b125f30200be18ce15fbe2e6540b6c6f1705cb08220`; lean 120 / 3,887,230 B / `58aad802267a2f41b3e9e4a27f78d0d9e9d29f0f86b73a243c03f286f7f1f7d7`; `tern-update.json` 897 B / `51b1eba6bc2f2f768aad4fa374754e0493458086afb20f5ec565c14f4c0c15bf`; `SHA256SUMS` 2,452 B / `916b215cfecc94738969120bcd293684fd22fd77bc20754cf6d304336248a293`; CI green at `8f28200` (uiux23 run 50515080450, main run 50515078438). **Do not claim 605ff98 is shipped in uiux23.**

Device baseline for these checks: uiux23 `app/a` seq23 commit `45d7970`, uiux22 `app/b`, base uiux18; `theme=mono`, `volume=90`, `boot_anim=anim`, `boot_speed=retro`, `boot_freq=always`, `quit_anim=1`, `boot_sound=both`, `sleep_timer=0`. All device runs restored the original state exactly; ES active, brightness 204, no Tern/mpv/gptokeyb/http processes.

## 1. Sound reality check (Task-54) — PASS with measured limits

Report: `verification/sound-reality-20261219/report.md`; raw `01-protect.txt`–`07-cleanup.txt`, `wav-facts.txt`, monitors/logs and `sound-reality-evidence/` (git-ignored).

- **Boot sound — PASS:** second `mpv --volume=54 boot-mono-retro-g1.wav` (same bundle binary) observed; second mpv/WAV seen in 44 monitor samples, PCM state `RUNNING` in 42; `boot sound failed` count 0; no Lua/overlay errors; boot animation reveal at **6060 ms**. WAV facts: **5.410 s**, peak **−6.02 dBFS**, RMS **−26.38 dBFS**, audible 0.150–5.360 s; sound ends ~0.7 s before reveal. First-seen at launch+0.80 s; **sub-100 ms sync / phone-film sync was not measured**.
- **Quit sound + goodbye — PASS with a truncation defect found:** second `mpv quit-mono-standard-g1.wav`; PCM RUNNING 13 samples; no failure logs; normal exit. But the quit WAV is **1.279 s** while `GOODBYE_MS=1000`, so `finish_goodbye()` aborted the detached sound at ~1.0 s — **≈0.23 s of audible tail lost** (other themes' quit WAVs are 1.017–1.279 s). This is fixed on main by `605ff98` (not in uiux23).
- **dmix with a playing stream — PASS:** second throwaway bundle mpv ran alongside the main playback; second rc **0**, elapsed **5.64 s**, empty stderr; main stayed alive and PCM `RUNNING` before/during/after; `watchdog_count=0`, `stall_count=0`, `playback_restart_count=1`, `file_loaded_count=1`; B stop-to-list 80 ms; watch_time restored.
- **Boot any-key skip — PASS:** key at 2.0 s gave `reveal (key, 2740ms)` vs 6060 ms natural; after skip only main mpv remained and the boot WAV was aborted before 5.36 s; a second relaunch skip at 1980 ms also PASS.
- **Goodbye any-key skip — PASS with a timing caveat:** pressing `x` at **+0.531 s** after A aborted the goodbye/sound and exited sooner; a first attempt at **+0.211 s** did not shorten the goodbye (WAV ran to ~1.0 s, main exited ~1.57 s after A) — a very early key during the confirm→goodbye transition may be missed. 0.53 s worked; retry if “any key at any instant” is required.
- **Unmeasured / limits:** actual speaker loudness, perceived clipping and ear-measured latency were **not measured** (SSH only, no microphone/human); a human listen at volume 90 and phone/video sync check is still recommended. The cache-hit path used HOME-root fallback WAVs (no `.cache/` existed); **cache-cold synthesis time was not measured**.
- **Sleep-exit silent — NOT device-exercised in Task-54** (code/harness only); see §4 (Task-56 pending; no PASS claim).

## 2. Quit-sound tail defect and main fix `605ff98` (unreleased)

- **Defect:** shipped uiux23 callers pass `detach=true` for the quit clip, but `finish_goodbye()` always aborted the sound at the natural `GOODBYE_MS=1000` timeout. The 1.279 s mono WAV was cut at ~1.0 s (`≈0.23 s` tail lost); other quit WAVs 1.017–1.279 s were similarly shortened. The device check confirmed the playback itself worked and the goodbye rendered — the defect was the tail truncation.
- **Fix (`main` commit `605ff98`, 2026-12-19):** `finish_goodbye(keep_sound)` now takes a flag; the natural timeout calls `finish_goodbye(true)`, which finishes the goodbye and issues the main mpv quit **without aborting** the detached sound, so its tail plays after main mpv exits. Any-key skip and error paths still pass `keep_sound` nil/false and **still abort** the clip immediately.
- **Test:** `tests/test_uiux21_boot.py` adds a natural-goodbye assertion with `quit_anim=1`, `boot_sound=both`: after 1.1 s the app exits 1 and `abort_count == 0` (the detached tail is not aborted). Full suite: **510 tests, OK (13 skipped)** — same count as uiux23; existing any-key/error coverage retained.
- **Release status:** `605ff98` is on `main` and **unreleased**. No uiux23 zip/hash/update JSON/SHA256SUMS/release notes/GITHUB body changed; uiux23 remains the latest published release. A future build/release must include `605ff98` before claiming the tail fix shipped. Device re-validation of the natural tail with `605ff98` is also still pending (Task-56 on-device synthesis/early-key retry is in progress; see §4).

## 3. Rollback rehearsal (Task-55) — PASS

Report: `verification/rollback-rehearsal-20261219/report.md`; raw `01-setup.txt`–`07-cleanup.txt`, `rollback-rehearsal-evidence/` (git-ignored).

- **Fixtures (test-only, served over local HTTP 127.0.0.1:8765; not releases):** good **uiux24** (seq24, commit `d47293e`; JSON 721 B sha `a38e72ea…`; app.zip 3,894,502 B sha `9cdf9b45…`) and crash **uiux25** (seq25, commit `d47293e`; JSON 740 B sha `06233edb…`; app.zip 3,894,601 B sha `e25a8cfc…`). Stub launched with `TERN_SELFUPDATE_ALLOW_HTTP=1 TERN_UPDATE_URL=http://127.0.0.1:8765/tern-update.json TERN_ROLLBACK_TEST_CRASH=1`; the local server was stopped and port closed afterwards.
- **Phase A — good uiux24 first, PASS:** uiux23 app/a → available `uiux24` → download → staged **app/b** (uiux24 seq24 commit `d47293e`) → restart → `app/b` uiux24 started; toast `已更新到 Tern TV 2026.12.26 (uiux24)` captured; trial/resume consumed; no bad/rolled_back; About `app/b · uiux24`.
- **Phase B — crash uiux25 → auto rollback PASS:** uiux24 app/b → available `uiux25` → staged **app/a** (seq25 commit `d47293e`) → trial `0→1→2→3(>2)` over **3 stub launches** with the crash env → `app/bad` = `tern-tv-beta-20261227-uiux25`; `app/trial` and `app/rolled_back` absent; `selfupdate: rolled back from tern-tv-beta-20261227-uiux25`; **toast `新版本启动失败，已恢复到 uiux24。`** captured; no `已更新到 …uiux25` toast; uiux24 running (`app/b`), bad uiux25 left in `app/a`; About `app/b · uiux24`.
- **Retry nuance (expected design, not a bug):** the crash fixture exits **rc1**, and the stub auto-retries only **rc75**; therefore the trial failure took **3 separate stub launches** (trial 0→1→2→bad) as documented. Each failed launch uses 4 mpv attempts due the 3/min restart cap. A single automatic restart on rc1 is not implemented; not needed for this rehearsal.
- **Optional manual rollback — PASS:** on uiux24, 设置 → 维护 → `回退到上一版本` offered only base **uiux18** (uiux23 was overwritten by uiux25 and bad uiux25 is skipped); confirm `回退到 uiux18？` → restart → base uiux18 ran; `app/bad` then listed uiux25 + uiux24; base list shown.
- **Cleanup — PASS:** stopped stub/http/app, restored backup `pre-rollback-rehearsal.tar.gz` (sha `bc34cf3d…`); final **app/a uiux23 seq23 `45d7970` + app/b uiux22 seq22 `b5d5eeb` + base uiux18**; no trial/bad/rolled_back; `.selfupdate` back to uiux23 `update.json` 897 B / `51b1eba6…`; five state hashes exact; WAV hashes unchanged; ES active; brightness 204; no Tern/mpv/gptokeyb/http processes. No product code changes were made for this rehearsal.

## 4. Task-56 follow-up — IN PROGRESS / PENDING (no PASS claim)

- **Sleep-timer 15-minute silent exit:** still **pending**; not device-exercised. The silent sleep path is code/harness-only so far; do not claim a device PASS until Task-56 reports.
- **On-device bootsound synthesis timing + early goodbye-key retry:** still **in progress**. Partial artifacts exist under `verification/device-followup-20261219/` (`synthesis-bench.txt` with `os.clock` CPU-ms measurements; early-key retry logs at 0.25 s / 0.35 s: `early-025-*`, `early-035-*`; no completed report yet). These are **not** a PASS claim; treat as pending evidence.
- The 0.211 s goodbye-key miss and the unmeasured cache-cold synthesis time from Task-54 remain open until Task-56's results are recorded.

## 5. Evidence and status matrix

| Item | Result | Evidence | In uiux23 published artifacts? |
|---|---|---|---|
| Boot sound | PASS (measured; no human/sync) | sound-reality-20261219 | uiux23 already has this code |
| Quit sound + goodbye | PASS playback; tail truncation defect found | sound-reality-20261219 | defect exists in uiux23 |
| dmix with playing stream | PASS | sound-reality-20261219 | unchanged |
| Boot any-key skip | PASS | sound-reality-20261219 | unchanged |
| Goodbye any-key skip | PASS at 0.531 s; 0.211 s missed (caveat) | sound-reality-20261219 | unchanged |
| Human loudness / sync / cache-cold synthesis | unmeasured | sound-reality-20261219 | n/a |
| Quit-sound natural tail fix | fixed on main **`605ff98`**; 510 tests OK | `git show 605ff98`; `tests/test_uiux21_boot.py` | **NO — unreleased** |
| Rollback rehearsal (auto + manual) | PASS; exact baseline restored | rollback-rehearsal-20261219 | test-only; no product change |
| Sleep-timer 15-min silent exit | **PENDING** (Task-56) | no report yet | n/a |
| On-device synthesis timing + early-key retry | **IN PROGRESS** (Task-56; partial files only) | device-followup-20261219 | n/a |

## 6. Limits / next steps

- uiux23 published artifacts and release notes/GITHUB body/SHA256SUMS remain unchanged; `605ff98` must be included in the next build before the sound-tail fix can be claimed as shipped. Device re-validation of the natural tail with `605ff98` is still pending.
- Task-56 must complete the 15-minute sleep-timer silent-exit measurement, on-device synthesis timing and early-key retry before any PASS is recorded for those items; until then sleep-exit silent and synthesis timing remain unverified on device.
- Human listening/loudness and sub-100 ms sync were not measured; a human listening check remains recommended.
- Raw device evidence lives under git-ignored `verification/`; this file and the living docs are the tracked record.
