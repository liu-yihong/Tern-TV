# Tern TV mascot adoption — `uiux8`, retro logo corrected in `uiux9` (2026-12-18)

The art package in [`mascot/`](../mascot/README.md) is now wired into the app, tested and deployed. Initial build: **`tern-tv-beta-20261218-uiux8`** (`Tern TV 2026.12.18 (uiux8)`). Current build: **`tern-tv-beta-20261218-uiux9`** — uiux9 corrects the retro corner logo to `sleek ×1` (same 46×32 screen px as modern; original 52 px header restored) after user feedback; other uiux9 features are in [uiux9-features.md](uiux9-features.md).

## What was in the package

`mascot/README.md` defines a pixel tern in two styles: **Sleek** is the brand (icon, header, splash, loader); **Cute** is for friendly moments (first run, empty lists, About). The package provides:

- `mascot.lua` — 12 sprites as ASCII rows, three animation timelines (`idle_sleek`, `idle_cute`, `loader`), palettes for five themes (`modern`, `amber`, `green`, `dos386`, `mono`), `_dim` palettes for `modern`/`amber`, and `M.outlined()` to add the 1-px outline ring (not around antennas).
- `tern-sprites-<theme>.png` + JSON frame rectangles, overview/in-app mockups, two idle GIFs, two loader GIFs, the 300×200 EmulationStation image and 64/128/256/512 icons.

Rules read from the README and followed:

- integer scaling only, no smoothing;
- outline in modern/amber/green/mono (not DOS 386);
- `_dim` palette for decoration behind content (side-panel glide);
- **no mascot over playing video** — the connecting card's loader is the only playback placement;
- suggested placements: list header sleek ×2, side-panel glide ×4 dim, splash/About sleek lockup ×4–×6, connecting loader ×3, first run/empty cute ×4.

Art verification: the ASCII rows + `M.outlined()` reproduced the supplied modern/amber/green/mono sheets **pixel for pixel** (6879 pixels per theme, 0 mismatches; mono dither parity is even pixel → white). DOS 386 has no outline ring; its sheet is narrower so the runtime draws the raw rows rather than copying that sheet's layout.

## How it is wired

- **`src/mascot.lua`** — the runtime copy of the rows/timelines/palettes from `mascot/mascot.lua` plus the adoption layer: `size`, `frame(kind,t)`, `palette/dim_palette`, `ass(out, theme, frame, x, y, scale, dim)` and `bitmap(canvas, theme, frame, x, y, scale, dim)`. Only ASCII rows are used at runtime — no PNG decode and no extra binary assets. If the art is edited, keep `mascot/mascot.lua` and `src/mascot.lua` in sync (the data block is a verbatim copy).
- **`src/bitmap.lua`** — new `Canvas:fill_hex` for arbitrary RRGGBB mascot pixels in retro frames.
- **ASS vector output** — `M.ass` turns each sprite's horizontal colour runs into grouped `{\p1}` vector rectangles (one event per colour), so the modern overlay and the retro ASS playback overlay get the same crisp integer-scaled pixels without a bitmap OSD layer.
- **Retro bitmap output** — `M.bitmap` blits the same colour runs with `fill_hex` into the existing 512×384 canvas before `present`; the reused N11 buffers still apply.
- **Derived dim palettes** — `modern_dim`/`amber_dim` are supplied; `green_dim`, `dos386_dim` and `mono_dim` are derived by blending each colour 62 % toward that theme's background, outline off, dither → `808080`. This keeps the decoration subdued in every theme.
- **Animation** — `M.frame` maps time to the supplied timelines: splash ticker 80 ms, connecting loader ticker 100 ms, About/empty-list idle ticker 160 ms. First-run uses static `perch_cute`; list header uses static `sleek`; side panel uses static `glide_up` in `_dim`.

## Placements

| Place | Sprite / scale | Implementation |
|---|---|---|
| List header, before the source name | modern `sleek` ×2; retro `sleek` ×1 | Modern at (24,20), source title shifts to x=80 (reads 46×32 screen px). Retro canvas pixels are doubled, so **×1** is the same 46×32 screen logo. uiux8 briefly used ×2 there with a taller 59 px header (shots 101/102); user feedback was that the retro corner logo was too big, so **uiux9 restores sleek ×1 and the original 52 px header** (tabs y29, underline 46–47, divider 49, panels 52, rows 57) — no overlap. |
| Side panel bottom corner, when there is space | `glide_up` ×4, `_dim` | Modern at right/bottom inside panel when `sy` leaves 12 px; retro at (504−mw, 344−mh) when detail text leaves 6 px. Uses `modern_dim`/`amber_dim` or the derived dim palette. |
| Splash | `idle_sleek` ×4 (detail) / ×5 (compact) | Detail: top-right of the boot card; compact: centred above the Tern TV title. Driven by the splash ticker with elapsed time. |
| About | `idle_sleek` ×4 | Modern panel bottom-right; retro modal bottom-right; idle ticker repaints every 160 ms. |
| Connecting card | `loader` ×3, animated | Card grew **620×148 at (202,286) → 620×212 at (202,246)** to make room; loader at top, 10 fps ticker; old-picture cover, banner and hints unchanged. Both modern and retro. |
| First run | `perch_cute` ×4 | Modern card right side; retro first-run card right side. |
| Empty 收藏 / 最近 | `cute` (`idle_cute`) ×4 | Modern left pane lower area; retro full pane lower-right; idle ticker; all-hidden/other empty groups do not show it. |
| App icon / EmulationStation image | mascot `tern-tv.png` + icons | `deploy/tern-tv.png` is now the mascot 300×200 image (builder maps it to `ports_scripts/images/tern-tv.png`); `deploy/icons/tern-tv-icon-{64,128,256,512}.png` are shipped under `ports/tern-tv/icons/`; `deploy/make_icon.py` now copies from `mascot/` instead of drawing the old placeholder. |

No mascot is drawn during playback after the connecting card closes; module/placement tests assert the modern orange disappears once the stream loads. The connecting loader is the only playback use, per the art rules.

## Verification

- **168/168 tests** (`tests/run_tests.py`): the 160 tests from uiux7 plus **8 new** in `tests/test_mascot.py`: module sizes/outlines/timelines; ASS integer-scaled palette output; modern header + dim glide + no-mascot-over-video; connecting loader animation + cover; About/first-run/empty mascots; retro bitmap header/dim glide/About; retro splash + loader; deploy image/icon hashes.
- Pre-audit baseline unchanged: 4 pass / 55 fail / 5 errors of 64.
- **Device 2026-12-18 (NGP45HT, uiux8 code):** see `verification/mascot-device-20261218/INDEX.md`. Shots: 100 splash with sleek top-right; 101 first amber header attempt (mascot overlapped the tab strip — caught on device); 102 fixed taller header/list with dim glide; 103 amber About idle sleek; 104 amber empty 收藏 cute; 105/106 normal playback (no mascot over video); `connect_frame_11/12.png` amber connecting loader at two animation frames; 107 modern list header+glide; 108 modern About; 109 modern empty 收藏; `modern_connect_07.png` modern connecting loader; 111 modern first run; 112 amber first run. 0 Lua errors.
- **Not separately device-observed:** green/dos386/mono variants (atlas-independent vector/bitmap rendering is covered by tests); full idle blink cycles (module timelines + tickers tested; loader animation observed in frames); sound off/other edge states unaffected.
- Device state restored: amber, guovin_api, CCTV-2 / 央视频道; ES active; no app processes. Final uiux8 zip installed and hash-verified (see release notes).
