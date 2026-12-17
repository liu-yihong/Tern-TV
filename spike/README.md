# Tern TV — Phase 0 spike scripts

These are throw-away probe scripts, not the app. They run **stock mpv 0.34** on the NGP45HT with the
SDL/KMSDRM env exported by each runner script. Copy with `dev.py put` to `/tmp/tern_*` and run the shell runner.

| File | Probe |
|---|---|
| `s1_osd.lua`, `fonts.conf`, `s1_run.sh` | S1 — idle window, full-screen ASS list, CJK via private FONTCONFIG_FILE |
| `s2_cycle.lua`, `s2_url.txt`, `s2_run.sh` | S2 — idle → loadfile playback → stop → idle in one process |
| `s3_overlay.lua`, `make_s3_raw.py`, `s3_overlay.raw`, `s3_run.sh` | S3 — overlay-add BGRA raw bitmap (id 0–63) |
| `s4_input.lua`, `s4_run.sh` | S4 — uinput keyboard → mpv Lua key bindings |
| `s5_failover.lua`, `s5_run.sh` | S5 — dead URL `end-file`/timeout signal probe |
| `s7_measure.sh` | S7 — `/proc` CPU and RSS samples during the S2 cycle |

Evidence lives in `../verification/`; the results summary is `../verification/phase0-results.md`.
