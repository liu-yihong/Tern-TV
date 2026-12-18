# Tern TV — backlog (captured from user discussion)

Items here are **wanted / on the list**. They are not abandoned; they are simply not being forced ahead of the current sequence.

## UI visual chrome — boxes / panels / dialog frames

- **Status:** **implemented in Phase 5a (2026-12-15) for the modern ASS theme.** Retro bitmap chrome was completed in Phase 2b-2.
- **Context:** The current Tern TV UI is flat ASS text. Functional modal states exist (settings, confirm, failure, line picker) but have no surrounding box/border/backdrop; the list has no content/detail panel boxes and the selection is text colour only.
- **Goal:** framed content box for the channel list, separate detail panel, a visible selection/highlight bar, header/footer separators, dialog boxes with title strip + border + dim backdrop + framed 取消/确定 buttons. Theme-aware (modern + DOS 386 / amber / green / mono).
- **Feasibility:** good — ASS `\p1` vector drawing is already used for theme backgrounds (and could draw rectangles/borders), or BGRA overlay-add for pixel-exact retro chrome. Flat ASS shapes, no true blur. Overlay redraw is key-driven so cost should be low.
- **User note (2026-12-15):** wants modern-theme visual chrome; does not want to force it as the next task. Keep it on the roadmap.
- **Current scope:** modern ASS theme content/detail frames, selection bar, dialog frames/backdrop added in Phase 5a. Slightly rounded panels/true translucent blur remain out of scope (flat ASS shapes).
- **Done when:** list/detail frames and dialog boxes render on device in all themes without reducing legibility.
> 2026-12-15 update: retro bitmap themes have framed panels/dialog boxes (Phase 2b-2). **Modern-theme visual chrome is a wanted item, not a cancelled/rejected one** — still on the roadmap, just not forced to be next.
> 2026-12-15 Phase 5a: modern-theme visual chrome implemented — bordered list/detail panes, selected-row bar, dialog outer frame + header band. Backlog item closed.
## Retro tail (mono Fusion atlas, CRT scanlines, splash, glyph fallback)
- **Status:** implemented in Phase 6 (2026-12-16). See `docs/phase-6.md`.
## Hardware video decoding (shipped as an opt-in setting)
- **Status:** Gates 0–4 **PASSED** 2026-12-17 (Gate 0 MPP smoke, Gate 1a ffmpeg-rockchip, Gate 1b mpv bundle, Gate 2 playback/efficiency, Gate 3a/3b UI integration + fallback, Gate 4 release). Hardware decode now ships as `设置 → 播放 → 硬件解码（实验）`, default **OFF**, using the bundled `gate3a-mpv` (rkmpp-copy, requires a restart); stock `/usr/bin/mpv --hwdec=no` remains the fallback. Copy-back only — zero-copy/direct DRM_PRIME import is still not done. See `docs/hardware-decode-gate4.md` and the README's Current facts.
- **Corrected scope:** hardware decode is the goal; a custom `mpv` + `ffmpeg-rockchip` (MPP/rkmpp) build is only the enabler, not an mpv replacement for its own sake.
- Notes: RK3562 VPU (H.264/HEVC), `/dev/mpp_service` present, stock mpv has no rkmpp; prior audit points to ffmpeg-rockchip + pinned mpv + DRM/GL/overlay paths.
- **See `docs/hardware-decode-plan.md` for gates, evidence and rollback.**
