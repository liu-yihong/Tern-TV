# Tern TV mascot

Pixel tern in two styles. **Sleek** is the brand: icon, list header, splash and loader. **Cute** is for friendly moments: first run, empty lists and About.

| File | What it is |
|---|---|
| `tern-mascot-v2.png` | Overview of every sprite, frame and theme |
| `tern-mascot-in-app-v2.png` | Sprites placed on the device screenshots |
| `mascot.lua` | Sprite rows, animation timings and theme palettes, with `M.outlined()` to add the outline ring. **Adopted in `uiux8`:** the runtime copy + ASS/bitmap renderer lives in `src/mascot.lua`; keep the data block in sync with this art source |
| `tern-sprites-<theme>.png` | 1× transparent sprite sheet per theme (outline baked in) |
| `tern-sprites.json` | Frame rectangles for the sheets (same layout in every theme) |
| `tern-idle-sleek.gif`, `tern-idle-cute.gif` | Idle animation: blink and crest flick |
| `tern-loader-modern.gif`, `tern-loader-amber.gif` | Flap loader for the connecting card |
| `tern-tv-icon-64/128/256/512.png` | App icon, 32 px art scaled with nearest neighbour |
| `tern-tv.png` | 300×200 EmulationStation image, a candidate to replace `deploy/tern-tv.png` |

## Rules

- Scale by whole numbers only (×2 on the 1024×768 screen equals one retro pixel), with no smoothing.
- Draw the outline in themes whose palette has one (modern, amber, green, mono). DOS 386 needs none.
- Use the `_dim` palettes for decoration that sits behind content, such as the glide in the side panel.
- No mascot over playing video; the connecting card is the only playback place.

## Suggested placement

| Place | Sprite | Scale |
|---|---|---|
| List header, before the source name | `sleek` | ×2 |
| Side panel, bottom corner, when there is space | `glide_up` in the `_dim` palette | ×4 |
| Splash and About | `sleek` lockup with `idle_sleek` | ×4–×6 |
| Connecting card | `loader` | ×3 |
| First run, empty 收藏 / 最近 | `perch_cute` or `cute` with `idle_cute` | ×4 |

## Adopted in uiux8 (2026-12-18)

- Runtime: [`src/mascot.lua`](../src/mascot.lua) (rows/timelines/palettes + renderer), [`src/bitmap.lua`](../src/bitmap.lua) `Canvas:fill_hex`, wired into `src/tv.lua`; full design and evidence in [`docs/mascot-adoption.md`](../docs/mascot-adoption.md).
- List header sleek ×2; side-panel dim glide ×4; splash `idle_sleek` ×4/×5; About `idle_sleek` ×4; connecting-card animated loader ×3 (card 620×212); first-run `perch_cute` ×4; empty 收藏/最近 `idle_cute` ×4. No mascot over playing video.
- Retro header grew 52 → 59 virtual px for the mascot so it clears the tab strip; the artwork itself is unchanged.
- `deploy/tern-tv.png` is now `mascot/tern-tv.png` (EmulationStation image); `deploy/icons/` carries the 64/128/256/512 icons and `deploy/make_icon.py` copies them from this folder.
- Green/DOS386/mono dim colours are derived at runtime (62 % toward the theme background, outline off) because only `modern_dim`/`amber_dim` are supplied.
