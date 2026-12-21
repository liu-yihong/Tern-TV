# 26.12.21c device validation — Task-187 PASS with limits (ALSA Master volume)

**Verdict: Update PASS; startup sync PASS; VOLUME_UP/DOWN + L2/R2 → ALSA Master + OSD + mpv 100 PASS; clamp/external/between-launch PASS; 0% true-silence floor PASS; mute chord ALSA-unchanged PASS; boot/quit sounds exactly once at ALSA 40 and skipped at 0 PASS; sleep fade mpv-only PASS. ES/system volume keys NOT demonstrated (limit). No FAIL.** Release 490703004, PUBLISHED 2026-12-21T04:28:23Z, tag/main `v26.12.21c` = `db52e2b`, build `3ba3e27`, cut `8da6f14`; CI 50728075506/50728066818; 7 assets; anonymous verification PASSED. **Update result: app/a 26.12.21c seq26122103 commit 3ba3e27; app/b stays 26.12.21b seq26122102; base18.**

**Evidence:** [volume-master-device-evidence-26.12.21c/](volume-master-device-evidence-26.12.21c/) — report.md, summary.csv, 09-cleanup.txt, About/available/What's New/rollback, vol_up45/ext_up25/zero/zero_up5/mute/sleep_extend/clamp100/L2_35/relaunch20_up25, quit_confirm_Q20. Local/git-ignored: verification/volume-master-26.12.21c-20261221/ (+ evidence tar 682,543 B).

## Update & startup sync — PASS

- Baseline 22:31:30: ES active, no Tern app; app/a 26.12.21, app/b 26.12.21b; **ALSA Master raw40/40 = 40% = −24.00 dB**; settings `7536f79d…5032a`, vol100, watch566, recents `5c362e7b…7536`, resume `ebdbe11f…42ed`; dos386, boot_sound=both, boot_anim=anim, quit_anim=1, volume_scope=play, source iptv4_2; backup **`4908c145…4df8`** + ALSA files.
- Available bytes=3655072 22:32:40 → ready 22:32:47 → restart 22:32:52 → **app/a 26.12.21c seq26122103 commit 3ba3e27**; app/b stays 26.12.21b; start log **`volume master: ALSA Master=40% (mpv 100%)`**; lua0. About `Tern TV 26.12.21c · 完整版` + `发布于 2026-12-21 · 当天第 3 版` + `程序: app/a · 26.12.21c`; 3 notes; update.json/app/a WHATS_NEW 987 B `7da822b3…`; rollback `回退到 26.12.21b？` cancelled; ALSA after update 40.
- **Startup sync table:** ALSA40 (saved100) → log `ALSA Master=40% (mpv 100%)`, mpv100.0, settings40; Q20 relaunch ALSA20 → log mpv100, settings20; **ALSA0 → log `ALSA Master=0% (mpv 0%)`, mpv0.0, settings0**; C ALSA40. So 0% = mpv digital-zero floor; >0 = mpv100.

## Keys/OSD/clamp/external — PASS

- VOLUME_UP → **ALSA45** (−22 dB), mpv100, OSD45; VOLUME_DOWN → 40; L2 → **35**, R2 → 40. set100 → UP stays 100/OSD100. set20 → UP → **25**/OSD25. Down×5 25→0 with **mpv0.0**, mute false, OSD0; UP from 0 → **ALSA5/mpv100/OSD5**. relaunch at20 → UP25/settings25. B at0 → UP 0→5, mpv0→100. Settings mirror/OSD immediate; settings.txt 2 s debounced (rapid steps lag; settled correct).

## Mute chord — PASS

`v,b` gap 0.12 s: **ALSA stays 40 both ways**, mpv mute true→false→true, OSD 静音; single R2 while muted unmutes + steps **45**/mpv100. Mute is mpv-only.

## Boot/quit sounds — PASS

Boot at ALSA40/20/40: **exactly one child** `mpv … --volume=60 … boot-dos386-retro-g1.wav`; boot at ALSA0: **zero children**. Quit at ALSA40 (proper Q20 exit): one `--volume=60 … quit-dos386-standard-g1.wav`, exit OK; quit at ALSA0: zero children, exit OK. 60 = BootSound 100×0.6 **once** (not ear-tested).

## Sleep fade — PASS (mpv-only)

Synthetic sleep_timer=2 listen_only=1: warning; `sleep fade: starting at volume 100`; **mpv 100→90→80→70 at 6 s**, **ALSA stayed 40/settings40**; UP extend restores mpv100, `sleep timer extended`; stop ALSA40/settings40 brightness204. Fade is mpv-only. Not tested: volume-key while dark/fade; full 10-step to 0; fade at ALSA0; natural 2-min fire.

## Limits

All input **uinput key injection** (`keyops.py`/`keyinject_a5.py`), **not physical gamepad/hardware volume buttons**; key round-trip ~1.0 s (incl. 0.5 s setup), not latency measurement. OSD from screenshots; mpv volume/mute via test-only IPC; **audibility not ear-tested** (0% true digital-zero verified by mpv=0, not listening). **ES/system uinput VOLUME_UP/DOWN did NOT change ALSA (stayed 40) with ES active and no Tern** — not demonstrated; physical buttons untested; app mirrors external amixer changes (set20→UP25; launch at20/at0). Mute chord tested at 0.12 s gap (>200 ms steps twice by design); settings disk mirror 2 s debounce; sleep synthetic (1-min fade not applicable); **no 2h soak; real Wi-Fi radio-off open; fallback/no-timeout unchanged harness**. A/B/C harness exits lacked quit-confirm and timed out (not exit evidence); Q20/Q0 proper exits validated.

## Final state — actual baseline restored

`sha256sum -c` all OK: settings **`7536f79d…5032a`**, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `5c362e7b…7536`, resume `ebdbe11f…42ed`; **vol100, watch566** + history 3590; dos386, boot_sound=both, boot_anim=anim, quit_anim=1, volume_scope=play, play_info off, hwdec1, play_hints off, listen_only0, sleep_timer0, source iptv4_2. **ALSA Master 40/40, 40%, −24.00 dB original.** app/a 26.12.21c, app/b 26.12.21b, base18; update.json 987 B `7da822b3…`; marker 26.12.21c; app/a WHATS_NEW same; ES active brightness204 route .1 no procs; backup `4908c145…4df8` kept; no repo edits.
