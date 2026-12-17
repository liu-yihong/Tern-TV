# Gate4 — post-release acceptance on the TV

**Status 2026-12-17: PASS.** `tern-tv-beta-20261217.zip` was installed from the archive into `/storage/roms`, then accepted with hardware decode enabled and normal zapping/pause/exit use. The shipped default remains **off**; the setting was left **on** on this unit after the trial.

## From-zip install check

- ZIP SHA-256 `7e22e26e…` verified on device before install; extracted to `/storage/roms`; manifest 153/153 match; `zipfile.testzip` clean; tv.lua f1add165 0755, launcher 8d223e11 0755, gate3a-mpv/bin/mpv 1bb1cf93 0755. Settings was not in the payload and remained default off. ES restarted active.
- First launch stayed on stock: log `hwdec requested=0 -> stock mpv --hwdec=no`, `/usr/bin/mpv`; list screenshot `gate4_accept_default_off_installed.png`.
- Then 设置 → 播放设置 → 硬件解码(实验) → RIGHT was used: `hwdec=1`, screenshot `gate4_accept_setting_on_installed.png`; after restart log `hwdec requested=1 bundle=1 -> rkmpp-copy`.

## Mixed acceptance session (~6 min, 1080p)

- 14:22:16 重庆卫视 → 14:24:20 zap 东方卫视 (540 ms to loaded) → 14:26:26 zap 东南卫视 (1000 ms to loaded); pause 14:27:30 → resume 14:27:42; stop to list 14:28:15 (120 ms); quit from menu 14:28:26, mpv rc=0.
- 357 valid 1-second probe samples, all **1920×1080 25 fps**, **drop 0**, `fmt=rkmpp-copy`; active-play CPU avg **49.64%**, temp **54.19–59.05 °C** (mean 57.15), cpu0 2016000 kHz throughout, RSS 167864→226204 KB, FDs 62–64.
- Evidence: `verification/gate4_accept_{stats,series,events,tern,launcher}.*`, screenshots `gate4_accept_play_1080.png`, `gate4_accept_play_zap1.png`, `gate4_accept_list_after_stop.png`.

## Residual 720p check

- Current 720p25 CCTV-5+ URL via resume: 1280×720 25 fps, 45 valid samples, 0 drops, rkmpp-copy; CPU 32.55%, temp 55.44–56.07 °C, freq 2016 MHz, RSS 148176→162564 KB; stop→list 80 ms; quit rc0. Screenshot `gate4_accept_720_cctv5p.png`.

## Closure

- dmesg tails during both runs: no error/thermal/mpp lines. ES active; no app processes after tests.
- Final state: hardware setting **ON** on this unit (release default stays OFF); resume restored to last mixed-session channel; release archive SHA-256 archived alongside (`release/tern-tv-beta-20261217.zip.sha256`, `release/SHA256SUMS`, `release/tern-tv-beta-20261217.accepted.txt`). Previous release preserved: `tern-tv-beta-20261215.zip` sha256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

Summary: `verification/gate4_acceptance_summary.txt`.