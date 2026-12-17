# Tern TV — Gate 3b: opt-in hardware decode setting, launcher fallback, 10-min UI soak

**Status 2026-12-17: PASSED (opt-in only, default OFF).** Tern TV now has 设置 → 播放设置 → 硬件解码(实验) , saved as `hwdec=1|0`; the updated stock launcher reads it at startup. Default is off. Hardware uses the Gate3a bundle and system SDL2/SDL VO with `--hwdec=rkmpp-copy`; stock `/usr/bin/mpv --hwdec=no --vo=sdl` remains the fallback. No release/deployment manifest was made.

## Changed files (deployed)

- `tern-tv/src/tv.lua` sha **f1add165…**: `settings.hwdec=false`; parse/save `hwdec=1|0`; new item 6 in `playback_settings_items`: `硬件解码(实验)` showing `开(重启)`/`关`; left/right toggle logs `hardware decode setting: on|off (restart required)`; 6-item navigation; reset defaults sets false; footer notes Tern restart required.
- `tern-tv/deploy/tern-tv.sh` → device `/storage/roms/ports_scripts/tern-tv.sh` sha **8d223e11…**: reads `^hwdec=1$` from settings (also test env override `TERN_HWDEC`); if requested and `$GAMEDIR/gate3a-mpv/bin/mpv` exists uses `mode=hw` with `LD_LIBRARY_PATH=/usr/lib/libmali:$GAMEDIR/gate3a-mpv/lib:/emuelec/lib:/emuelec/lib32`, `--hwdec=rkmpp-copy`, and the private binary; otherwise `/usr/bin/mpv --hwdec=no`. Non-zero hardware exit triggers one automatic stock retry (`USE_HW=0`) with a log line; missing bundle also logs WARN and uses stock.
- Bundle remains `/storage/roms/ports/tern-tv/gate3a-mpv` (Gate3a SDL2-stripped tar sha 8477e8cc…). Trial launcher `gate3a-launcher.sh` was removed; stock file now carries the feature. Snapshot pre-change launcher was 5eedc9f4…, tv.lua 0f3226e9…; settings restored to c65de2ca….

## Settings / fallback tests

- **Default off**: no hwdec setting → launcher log `hwdec requested=0 -> stock mpv --hwdec=no`; `/usr/bin/mpv` is running.
- **UI toggle on**: settings → 播放设置 → 硬件解码(实验) → right: screenshot `gate3b_settings_hw_on.png` shows `开(重启)`, `hwdec=1`; after exit+relaunch launcher log `hwdec requested=1 bundle=1 -> rkmpp-copy`, process is gate3a-mpv mpv with `--hwdec=rkmpp-copy`; playing logs `Using hardware decoding (rkmpp-copy).`, `VO: [sdl] 1920x1080 yuv420p`.
- **UI toggle off**: screenshot `gate3b_settings_hw_off.png`, `hwdec=0`; after exit+relaunch `hwdec requested=0 -> stock mpv --hwdec=no` and `/usr/bin/mpv --hwdec=no`.
- **Missing bundle**: temporarily renamed `gate3a-mpv` with hwdec=1 → log `WARN: hwdec requested but bundle missing; falling back to stock mpv` and `hwdec requested=1 -> stock mpv --hwdec=no`; stock process ran. Restored.
- **Failure fallback**: temporarily replaced bundle `bin/mpv` with a script exiting 42 → log `fake-hw-failure`, `mpv exit rc=42`, `hwdec launcher failed rc=42 -> automatic fallback to stock mpv`, then mode=stock `/usr/bin/mpv --hwdec=no`. Real binary restored (sha 1bb1cf93…).

## 10-minute 1080p UI soak (setting on)

- 600 s, 1920×1080 H.264 25 fps 重庆卫视 HLS, actual Tern UI via updated launcher (`--script=/tmp/gate2_mpv_probe.lua` in TERN_MPV_EXTRA for metrics).
- 609 valid samples: **25 fps all, drop 0, fmt=rkmpp-copy**. CPU avg **49.27%** one core (last60 49.20%). SoC 54.815–58.495 °C, last60 mean **58.13 °C**. cpu0 2016000 kHz throughout; no thermal trip.
- RSS 172316→402176 KB; growth flattens last 2 min (401120 → 401384 → 402176) — likely cache/allocator. FDs 62→63.
- dmesg 1811→1817: six new input-device lines only; no new mpp/thermal errors. UI exit rc=0; ES active.

## Final state

Default-off snapshot restored (`settings.txt` sha c65de2ca…, no hwdec line); updated tv.lua and launcher are deployed; ES active, no app processes; temp runner removed. Test evidence: `verification/gate3b_*`, `gate3a_ui_soak_1080_*`, screenshots. Not a release.

**Human audible check (2026-12-17): PASS** — the user confirmed they heard audio during the Gate3b live UI test. **Remaining before release (Gate 4):** maybe longer generic RSS watch; package the Gate3a bundle + new source/launcher into a signed manifest/release, document rollback, decide whether default remains off.