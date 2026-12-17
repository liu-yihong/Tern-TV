# Tern TV beta 2026-12-17 — optional hardware decode (experimental)

- Gate 3b opt-in setting: 设置 → 播放设置 → 硬件解码(实验), default **关**; restart Tern after toggling.
- Private mpv bundle (Gate3a, SDL2 removed) under ports/tern-tv/gate3a-mpv; uses device SDL 2.28.5 and `--vo=sdl --hwdec=rkmpp-copy`.
- Automatic fallback to `/usr/bin/mpv --hwdec=no` if bundle missing or private mpv exits non-zero.
- 10-minute 1080p UI soak: 25fps, 0 drops, CPU 49.27%, last60 58.13°C; feature regression 23/23; baseline 16/16; audible confirmed by user.
- All previous features remain; default playback is still stock software mpv.
- Install: merge release zip into /storage/roms; keep existing state files. Rollback: set option to off and restart, or reinstall tern-tv-beta-20261215.zip.

## Acceptance (2026-12-17)

PASS — installed from zip (153/153 manifest files); default-off launch verified, then UI enabled hardware decode and restarted; ~6 min mixed 1080p session with 2 zaps, 12 s pause/resume, stop and quit: 25 fps, 0 drops, active CPU 49.64%, temp 54.19–59.05°C; separate 720p25 CCTV-5+ check (45 samples, 0 drops, CPU 32.55%). dmesg clean; ES active. Setting left ON on this unit; release default stays OFF. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv/docs/hardware-decode-acceptance.md`.
