# Tern TV — Phase 2 themes

**Status (2026-12-15): Phase 2b-2 installed — all retro screens (list + all dialogs) now bitmap.**

## Working
- `settings.theme`: modern / dos386 / amber / green / mono; settings screen item 主题; persisted; reset to modern by 恢复默认设置.
- Retro themes recolour + refont + resize the ASS UI and add an ASS-drawn background: DOS 386 blue (Unifont), amber, green, mono (Fusion Pixel, white bg / black text).
- Screenshot evidence: `verification/p2_dos386.png`, `p2_amber.png`, `p2_green.png`, `p2_mono.png`, `p2_switch_dos.png`; notes `verification/phase2a-theme-notes.md`.

## Not yet (Phase 2b)
- Bitmap pixel-exact renderer → BGRA overlay-add; fixed cell grid; box drawing; inverted selection; scanlines/splash.
- Per-theme contrast tuning.

## Readability (P3, 2026-12-15)
All ASS font literals scaled ×1.25; list row pitch 36 px and 15 visible rows (was 18). Menu/settings/picker/confirm verified at 1024×768. See `verification/p3-font-size-notes.md`.
## Backlog (not next)
- **Visual chrome / boxes** — content + detail panels, selection highlight bar, dialog frames/backdrops (flat ASS text-only currently; ASS vector drawing or BGRA overlay can do it). User asked to keep it on the list but not reprioritise. See `docs/backlog.md`.

## Phase 2b-1 — bitmap terminal renderer (2026-12-15)
- `src/bitmap.lua` (512×384 virtual → ×2 BGRA 1024×768 via `overlay-add` id 55) + `src/glyphs_unifont.lua` (772 glyphs, Unifont 16px).
- Retro main list now drawn via bitmap: framed list/detail panels, inverted selection bar, footer, toast slot.
- Dialog/settings/menu/picker screens remain ASS-rendered with retro palette; open/close swaps overlay cleanly. Playing removes both overlays and stopping returns to bitmap list.
- Fixed `utf8chars` UTF-8 decoder (bitmap fitting was blank before).
- See `verification/phase2b-notes.md`; installed and smoke-tested.
- Still missing: bitmap dialogs, Fusion mono glyphs, scanlines/splash, dynamic glyph coverage.

## Phase 2b-2 — bitmap dialogs (2026-12-15)
- `draw_bitmap_modal()` now draws confirm / fail / settings / source picker / about / menu / line picker as bitmap boxes with title rules, framed buttons, → / ← selection bars and footer hints.
- `render()` routes all retro modal states through bitmap; modern remains the ASS UI.
- Device-tested all modal screens and the all-lines-failed dialog; installed and smoke-tested (final settings theme=modern). Screens `verification/p2b2_*.png`; notes in `verification/phase2b-notes.md`.
