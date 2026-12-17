# Tern TV — Phase 5: modern visual chrome

**Status (2026-12-15): Phase 5a done — modern ASS theme chrome implemented (wanted item).**

- `modern_chrome(out)` (called from themed_data only for theme=modern) adds before the text: bordered/filled list and detail panes, selected-row highlight bar, footer rule, modal outer frame + header band + divider.
- Palette modern dark blue-grey via ASS BGR colors. Retro bitmap chrome unchanged.
- Evidence: `verification/phase5a-chrome-notes.md`, screens `p5a_e_modern_list.png`, `p5a_e_modern_settings.png`, `p5a_installed_modern.png`; 16/16 regression rerun `p5a_regression_run.txt`.
- Release zip rebuilt.

## Separate device note
- SD/FAT I/O errors observed: `verification/device-sd-ioerror-notes.md`; no Tern code fix. Recommend backup + fsck.

## Phase 5b — modern top bar redesign
- Modern list gets a full-width header band (22,8,980×60) with border + divider; the source/count line is now right-aligned at (992,28) fs27 inside it instead of left-aligned at y58 above the tabs.
- Tabs stay at y94; dialog chrome unchanged. Screenshot `verification/p5b_top_list.png`; notes `verification/phase5b-topbar-notes.md`.
