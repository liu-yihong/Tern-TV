# Tern TV — architecture (Phase 0 view)

This is the historical Phase 0 design record, kept for the original single-process decision. The shipped app has since added a shared modern UI module (`src/ui.lua`), a retro bitmap renderer with five themes, four settings tabs and optional hardware decode (`gate3a-mpv`, default OFF). For the current state see the README; for device evidence see `docs/device-uiux-20261217.md`.

**Status:** design under test. **Scope:** NGP45HT only. **No hardware decoding in this phase.**

## Core decision

One process: **mpv** owns the screen for the whole session and runs the Tern TV UI as a Lua script.

```
launcher (env + SDL/KMSDRM settings + gptokeyb)
  └─ /usr/bin/mpv  (stock 0.34, --idle --force-window --vo=sdl --hwdec=no --osc=no)
       ├─ playback: software decode → SDL output (same as today)
       ├─ Lua UI: tv.lua — list, tabs, settings, dialogs (ASS overlay for modern)
       ├─ loadfile <url> to play · stop to return to the idle list
       ├─ mp.add_timeout / events for watchdog, failover, status
       └─ same data files (settings.txt, favorites.txt, recents.txt, goodlines.txt, resume.txt)
```

## Why

- Remove the screen handoff (measured 600–653 ms to return to the list; `setMode` ~322–325 ms).
- Remove the per-zap mpv restart (same process; `loadfile`).
- UI can stay visible over live video.
- Event-driven redraw instead of a constant 30 fps Love loop.

## Environment rules (verified)

- The port launcher must export:
  `SDL_VIDEODRIVER=kmsdrm`, `SDL_AUDIODRIVER=alsa`,
  `SDL_VIDEO_EGL_DRIVER=/usr/lib/libmali/libEGL.so.1`, `SDL_VIDEO_GL_DRIVER=/usr/lib/libmali/libGLESv2.so.2`,
  and `LD_LIBRARY_PATH` with `/usr/lib/libmali` first. Phase 0 uses the current launcher's exports; the Tern TV launcher will set its own path later. Never launch mpv from a bare shell without the SDL env (`SDL_CreateWindow failed` → segfault 139).
- `--script` works together with `--load-scripts=no` (verified).
- App files belong in **Tern TV's own directory** on `/storage`; stock OS files are read-only and are not replaced.
- Keep a capped launcher restart (single-process crash protection); do not inherit the old two-program loop.

## UI rendering

- Modern: ASS events via `mp.create_osd_overlay('ass-events')`; call `o:update()`. CJK via `FONTCONFIG_FILE`.
- Retro (later): bitmap software renderer → BGRA → `overlay-add`; documented in mpv 0.34, untested on `vo=sdl` yet.
- Idle window: verified with Latin ASS text. Full-screen CJK list and geometry during live video remain Phase 0 checks.

## Non-goals for Phase 0

- Full UI rewrite, feature parity, release/deployment.
- Hardware decoding, custom FFmpeg/mpv builds, DRM/EGL contexts, zero-copy.
- Replacing any stock OS file.

## Later (not committed)

1. Build product UI on stock mpv.
2. Optional hardware-decode phase: bundle a custom mpv when the build environment and MPP decode gate are both proven; the Lua UI should carry over.
