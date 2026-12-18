# Tern TV — Gate 3a: trial integration (private mpv + system SDL2 + SDL VO + rkmpp-copy)

**Status 2026-12-17: PASSED.** The actual installed Tern Lua UI now runs on the private mpv using device SDL 2.28.5 (SDL VO) and `--hwdec=rkmpp-copy`. This is a manual trial launcher only — stock launcher, source and settings are unchanged, and hardware decode is not yet exposed as a default setting.

> **2026-12-18 update (uiux13):** the Gate 3a candidate was rebuilt from the same build chain with LuaJIT 2.1 tip (`2.1.1795877850`): new `gate3a-mpv.tar.gz` sha256 `7e4fb6b8…`, 29,332,733 B, 106 files (still SDL2-stripped, system SDL 2.28.5). The 2026-12-17 integration/soak results below describe the original bundle; uiux13's build and device evidence are in [uiux13-luajit-rebuild.md](uiux13-luajit-rebuild.md).

## Candidate bundle

- `tern-tv/github-build/artifact-gate3a/gate3a-mpv.tar.gz` sha256 **8477e8cc7cd330a6884af14370a5cf27b6a31097e069def43bbe6a06b69900bf**, 29,268,612 B; output of Gate1b3 with the Ubuntu **SDL2 2.0.20** `libSDL2-2.0.so.0` removed and `GATE3A_SDL2.txt` added.
- `SHA256SUMS` rebuilt (99 files), `sha256sum -c` on device OK. On device at `/storage/roms/ports/tern-tv/gate3a-mpv`; `ldd` shows `libSDL2-2.0.so.0 => /usr/lib/libSDL2-2.0.so.0` = device **SDL 2.28.5** (`SDL-release-2.28.5-0-g15ead9a40`).
- Trial launcher `/storage/roms/ports/tern-tv/gate3a-launcher.sh` = stock launcher with 4 changes: gate3a-launcher.log; `LD_LIBRARY_PATH=/usr/lib/libmali:$GAMEDIR/gate3a-mpv/lib:/emuelec/lib:/emuelec/lib32`; `MPV_BIN=$GAMEDIR/gate3a-mpv/bin/mpv`; `--vo=sdl --hwdec=rkmpp-copy`. Stock launcher sha `5eedc9f4…` unchanged. Trial launcher is not in gamelist.

## Actual Tern UI smoke

1. Launched with `gate3a-launcher.sh` (same gptokeyb + Tern tv.lua, `TERN_PLAYLIST=guovin2.m3u`, amber theme). List rendered: `gate3a_list_trial_launcher.png`.
2. `c` played CCTV-1 720p25: `file-loaded`, `[bench] play-to-loaded: 340 ms`; log `Using hardware decoding (rkmpp-copy).`, `VO: [sdl] 1280x720 yuv420p`. Screenshot `gate3a_play_trial_launcher.png` (Tern hints visible over video).
3. `r` zapped to CCTV-2: `[bench] zap-to-loaded: 480 ms`, `VO: [sdl] 1920x1080 yuv420p`, again rkmpp-copy.
4. `c` pause: `pause true`; `c` again: `pause false`. `x`: stop, `stop-to-list: 130 ms`. `q` → menu → down×2 → settings: screenshot `gate3a_settings_trial_launcher.png` OK. Then menu → quit confirm: `quit from menu`, launcher `mpv exit rc=0`, no trial processes.
5. Same launcher started a second time for the soak (relaunch OK; resumed selection via resume.txt).
6. Stock files unchanged after smoke: launcher `5eedc9f4…`, `src/tv.lua` `0f3226e9…`, `settings.txt` `c65de2ca…` identical to before. `resume.txt` changed to the last viewed channel (normal Tern state).

## Integrated 300 s UI soaks

| Case | fps / drops | CPU avg (last60) | temp range / last60 | freq |
|---|---:|---:|---|---|
| UI, 1080p25 重庆卫视 HLS | 25 all 307 samples / 0 | 49.19% (49.35%) | 56.69–59.05 °C / 58.26 °C | 2016000 all |
| UI, 720p25 CCTV-2 HLS | 25 / 0 | 32.66% (32.68%) | 52.94–55.44 °C / 54.97 °C | 2016000 all |

- 1080p UI: hwdec rkmpp-copy, `VO: [sdl] 1920x1080 yuv420p`, audio ALSA 48000 stereo, avsync≈0. RSS 177252→339684 KB, FDs 62→63 (general HLS growth; monitor in Gate3b).
- Direct same private mpv SDL no UI (previous control) was CPU 40.7%, temp last60 58.13 °C; UI adds ~8.5pp CPU but temperature is about the same. Previous GPU-VO rkmpp path was last60 71.8 °C. SDL path makes a large difference.
- 1080p run dmesg: 1755→1761 lines; only six new input-device lines. No new mpp/thermal messages. (The two `mpp_collect_msgs ret=-22` seen during the earlier GPU-VO control remain historical.)
- Graceful UI exit rc=0; ES restarted active; no trial processes.

## Not yet (Gate 3b)

Expose it as an optional setting (`设置 → 播放设置 → 硬件解码（实验）`, default off), automatic fallback to stock `/usr/bin/mpv --hwdec=no --vo=sdl`, launcher selection; then longer UI soak and one audible check before any release.

Evidence: `verification/gate3a_*`, logs `gate3a_launcher_final.log`, `gate3a_tern_final.log`; screenshots above; both UI soak stat/series files. Candidate artifact files in `github-build/artifact-gate3a/`.