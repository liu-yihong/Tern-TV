# Tern TV beta 2026-12-18 — mascot adoption (`uiux8`)

**Build:** `tern-tv-beta-20261218-uiux8` (supersedes uiux7/uiux6)  
**ZIP SHA-256:** `eac7b30e8b96f81c6429962c7c858973f706a21becaf11c8c981a9a34665b37b`  
**Base:** `tern-tv-beta-20261217.zip` (accepted beta; hardware decode opt-in, default OFF).

The supplied mascot art package in `mascot/` is now part of the app. Full design, rules, placements and evidence: [docs/mascot-adoption.md](docs/mascot-adoption.md).

## What changed

- **Runtime art:** `src/mascot.lua` carries the sprite rows, animation timelines and theme palettes from `mascot/mascot.lua` plus an adoption layer (`M.ass` ASS-vector rectangles, `M.bitmap` retro canvas pixels, `M.frame` timelines, derived `_dim` palettes). `src/bitmap.lua` adds `Canvas:fill_hex`. Only the ASCII rows are used at runtime — no PNG decode; integer scaling only, outline in modern/amber/green/mono (none in DOS 386), `_dim` only for decoration. The supplied rows reproduce the modern/amber/green/mono sprite sheets pixel-for-pixel (6879 pixels each, 0 mismatches; mono dither parity even → white).
- **Sleek brand:** list header before the source name (×2); splash `idle_sleek` ×4 top-right in detail mode and ×5 centred in compact mode; About `idle_sleek` ×4 bottom-right with an idle ticker.
- **Cute moments:** first-run `perch_cute` ×4 (modern card and retro card); empty 收藏/最近 `idle_cute` ×4 with 0.16 s idle ticker; hidden/other empty groups do not show it.
- **Side panel:** `glide_up` ×4 in `_dim` at the bottom-right corner when the content leaves room. Modern/amber use supplied `modern_dim`/`amber_dim`; green/DOS386/mono derive a dim palette (62 % toward the theme background, outline off, dither → 808080).
- **Connecting card:** animated `loader` ×3 at 10 fps; the card grows **620×148 at (202,286) → 620×212 at (202,246)** to make room. The full-screen old-picture cover, banner, `B 返回列表` and `→ 换下一条线路` are unchanged; no mascot is drawn over playing video after the card closes (the loader is the only playback placement).
- **Retro header clearance:** the amber list header grew **52 → 59 virtual px**; sleek sits at (4,2), tabs moved to y36 (underline 53–54, divider 56), panels start y59 (height 293) and rows start y64. The first device attempt showed the mascot overlapping `♦收藏` (shot 101); the taller header fixes it (102), and 15 rows still fit.
- **Brand deploy assets:** `deploy/tern-tv.png` is now the mascot 300×200 EmulationStation image; `deploy/icons/tern-tv-icon-{64,128,256,512}.png` ship under `ports/tern-tv/icons/`; `deploy/make_icon.py` copies from `mascot/` instead of drawing the old placeholder.

## Verification

- **168/168 tests** (`tests/run_tests.py`): the 160 prior tests plus **8 new** `tests/test_mascot.py` (renderer module, ASS integer scaling/palette, modern header + dim glide + no mascot over video, loader animation + cover, About/firstrun/empty, retro bitmap header/glide/About, retro splash + loader, deploy image/icon hashes). Clean-copy tree (no `.tools`, only src/tests/deploy/mascot/docs) also 168/168. Baseline unchanged: 4 pass / 55 fail / 5 errors.
- **Device 2026-12-18 (NGP45HT, uiux8 code):** `verification/mascot-device-20261218/INDEX.md` — 14 shots: 100 splash, 101 first header attempt (overlap bug), 102 fixed amber list, 103 amber About, 104 amber empty, 105 normal playback (no mascot), `connect_frame_11/12` amber loader animation frames, 107 modern list, 108 modern About, 109 modern empty, `modern_connect_07`, 111 modern first run, 112 amber first run. 0 Lua errors; state restored to amber / guovin_api / CCTV-2 / 央视频道, ES active. Final uiux8 zip installed and hash-verified (startup `Tern TV 2026.12.18 (uiux8)`).
- Not separately device-observed: green/dos386/mono palettes and full idle blink cycles (off-device tests); final-version screenshot.

## Still open from earlier passes

- AUDIT-2: N1–N7, N9–N15 and UX1–UX12 fixed; **N8 partial** (tv.lua module split deferred); **N16 open** (third-party licence texts / vendor source). UI/UX and mascot are not blocked on those.
- p4b/p11 device scripts were not rerun on uiux6–uiux8; the 168-test suite is the regression evidence.

## Install / rollback

Follow `deploy/INSTALL.txt` (in the zip). State files are not in the zip and were preserved on the test device. Hardware decoding stays default OFF; keep `tern-tv-beta-20261217.zip` for rollback.