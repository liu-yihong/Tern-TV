# 26.12.21b device validation — Task-177 PASS with limits (update, Y2, Y3, X1 regression)

**Verdict: Update PASS; Y2 PASS; Y3 PASS; normal-radio X1 regression PASS. No FAIL.** Release 490660263, PUBLISHED 2026-12-21T03:25:58Z, tag/main `v26.12.21b` = `1ffae78`, build `7fb42e5`, cut `a53dd31`. **Actual slot result: app/b 26.12.21b (seq 26122102, commit 7fb42e5); app/a stays 26.12.21; base18.**

**Evidence:** [audit11-device-evidence-26.12.21b/](audit11-device-evidence-26.12.21b/) — report.md, summary.csv, y2-metrics.csv, y2-measure.json, 09-cleanup.txt, Y2 8 theme/sleep screenshots, Y3 shots, About/available/What's New Y/rollback shots. Local/git-ignored: verification/audit11-26.12.21b-20261221/ + evidence tar (4,950,040 B).

## Update — PASS (actual state/interference)

- **Actual pre-task state (device in use):** user app/a 26.12.21 running; settings **`7536f79d…5032a`**, vol **100**, watch **566 s** + history 3590, recents **`5c362e7b…7536`**, resume **`ebdbe11f…42ed`**; app/a 26.12.21, app/b 26.12.20c; backup **`642b18e2…b9c4`**.
- **Interference note:** old user app/a stub/run.sh survived first stop and consumed early keys; initial `06_whatsnew_26.12.21b_a/b.png`, first About/rollback shots were invalid — **ignore `06_whatsnew_26.12.21b_a/b`** (and first About/rollback). Old stubs/run.sh/mpv/gptokeyb were killed at 21:31:41 and app cleanly relaunched; clean re-capture used.
- **Update PASS:** available 21:30:17 → ready 21:30:24 → restart 21:30:30 → **app/b 26.12.21b seq26122102 commit 7fb42e5; app/a stays 26.12.21**. About **`Tern TV 26.12.21b · 完整版`** + **`发布于 2026-12-21 · 当天第 2 版`** + `程序: app/b · 26.12.21b`; What's New `已更新到 Tern TV 26.12.21b` + 3 notes; update.json/app/b WHATS_NEW **962 B `0983063e…`**; marker; rollback `回退到 26.12.21？` cancelled; start log; lua0.

## Y2 — radio info card bounds, 8 runs (DOS386/mono/amber/modern × sleep off/on) — PASS

- Card bottom border y **692–693** (outer 694). **No-sleep retro last ink 688 → 3 clear pixel rows** (designed 5 px gap); **DOS386 sleep ink 679 (12 clear)**; **mono/amber sleep 681 (10 clear)**; **modern ink 674/666**; hint panel top 710 retro / 704 modern → **16 / 10 px gap**. 4th row **`L2+R2 同按 静音`** fully inside, visibly clear in all themes; sleep row below; no overlap. (Pixel gaps thresholded from screenshots; glyph ink differs slightly from nominal coordinates.)

## Y3 — radio listen_only=1 START — PASS; TV unchanged; normal X1 regression PASS

- **Radio listen_only=1 (REPLAY↔SomaFM):** pending START → previous at **~0.078 s after press** (dt 0.578; warn_delta0, brightness204; no 0.35 s wait/no screen-off); **dark first START → brightness 61 peek only** (play delta0); **peek START → previous at ~0.079 s**, brightness61, peek continues 1.5 s then dark by 2.5 s. **TV listen_only pending START → previous ~0.079 s unchanged.**
- **Normal radio X1 regression:** single previous **~0.428 s**; double START warning **+0.733 s**, **play delta 0** (not previous); pending q no-op; dark q → 61 peek; peek q → 0 re-dark; B → 204/trim1. `radioDark` pending/dark/peek unchanged; normal double-tap unaffected; lua0. **No TV dark/peek regression beyond pending; no second consecutive listen-only peek tested.**

## Limits

All input **uinput keyseq**, not physical gamepad/gptokeyb; single-tap timing includes 0.5 s uinput setup; Y2 gaps measured from thresholded screenshots; sleep timer synthetic `sleep_timer=1`; **X2 Ogg separate title/artist / X3 FLAC not re-run** (Task-167/170 limits stand; X3 absent-not-stale/no guard); **real Wi-Fi radio-off open; no 2h soak**; old user app/a collision/invalid early screenshots documented above; 8 short Y2 runs, no long runs; Y3 measured once each direction.

## Final state — restored ACTUAL pre-task baseline (not a6464cd6)

`sha256sum -c` all OK: settings **`7536f79d…5032a`**, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents **`5c362e7b…7536`**, resume **`ebdbe11f…42ed`**; **dos386, vol 100, play_info off, hwdec1, play_hints off, channel_banner1, listen_only0, sleep0, source iptv4_2, watch 566 s + history 3590**. app/a 26.12.21, **app/b 26.12.21b**; base18; update.json 962 B `0983063e…`; marker `tern-tv-26.12.21b`; app/b WHATS_NEW same; ES active, brightness204, route .1, no procs; backup **`642b18e2…b9c4`** kept; temp fixtures removed; no repo edits.
