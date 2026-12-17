# Tern TV — Phase 0 spike

**Goal:** prove the firmware's mpv 0.34 can host the Tern TV UI. If S1, S2 and S4 pass, the architecture is viable; S3/S6 decide how retro themes are drawn.
**Status (2026-12-15):** Phase 0 complete — S1–S7 pass (S5 requires `--ytdl=no`). S7: RSS plateaus at ~119 MB after ~4 cycles in a 10-cycle soak. Gate met → architecture viable. Details: `../verification/phase0-results.md`.

| # | Check | Pass criterion |
|---|---|---|
| S1 | `--idle --force-window --vo=sdl` window + ASS overlay | full-screen list overlay visible, CJK correct with `FONTCONFIG_FILE` |
| S2 | `loadfile` → playback → `stop` → idle | window persists, overlay redraws immediately, no flicker |
| S3 | `overlay-add` BGRA on `vo=sdl` | retro mock visible, crisp at 1024×768 |
| S4 | Input: keyboard via gptokeyb → mpv binding, or `--input-gamepad=yes` | every button reaches a Lua handler |
| S5 | Failover signals: `end-file` reason=error + timeout with no video/audio params | dead URL detected; audio-only not misclassified |
| S6 | Render cost: full-screen ASS redraw per key; BGRA rebuild | no visible lag on repeated ↑/↓ |
| S7 | Memory and CPU: idle list, 720p playback, zap soak | no growth; idle CPU near 0 |

## Notes / corrections adopted

- Use the launcher SDL/KMSDRM env always.
- Do not delete the capped restart protection; only the old two-program loop goes away.
- Baseline for later feature parity is the current device UI (v3.5), not older docs.
- Timing targets are estimates until S2/S6/S7: stream connect still takes its own time.
- Hardware decoding is out of scope here (requires build env, custom mpv, MPP validation).
- Fonts are already subsetted; no font work is on this phase's critical path.
