# Tern TV — Phase 6: retro tail (2026-12-16)

**Status: done** — mono Fusion Pixel atlas, CRT scanlines, startup splash, lazy broad glyph fallback. Full 16-check regression was intentionally skipped per user instruction; targeted retro verification done (below) plus installed launcher smoke.

## 1. Mono Fusion Pixel 12 atlas
- New `src/glyphs_fusion.lua`: 786 glyphs rendered at 12px from `assets/fonts/fusion-pixel-12px-proportional-zh_hans.ttf`, same 16-row bitmap contract as Unifont.
- `bitmap.lua` picks Fusion for `theme=mono`, Unifont for the other bitmap themes (`Bitmap.new(theme, opts)`). Text width and drawing both use the active atlas; the CJK baseline-shift cache is keyed by glyph table so it is safe when switching atlases.
- Old TVLive parity: mono text is now the 12px pixel font; row layout/settings/list/detail remain intact.
- Screens: `verification/p5c_mono_off_list.png`, `p5c_mono_scan_on_fixed.png`, `p5c_fallback_real.png`.

## 2. CRT scanlines
- New setting `扫描线` (default off). Persisted as `scanlines=0/1` in `settings.txt`; shown in both bitmap and ASS settings UI.
- `Bitmap.new(theme, { scanlines = true })` → `present()` dims every odd **virtual** row to ~87.5% (14% darkening, old TVLive-like), then 2× nearest expansion → 2px dark/2px bright bands.
- Every retro theme (mono included); modern has no bitmap and is unaffected.
- Settings list is now 9 items: 主题, 连接超时, 记忆可用线路, 显示序号, 列表模式, 扫描线, 启动画面, 清除记忆线路, 恢复默认设置.
- Verified with a real UI toggle: started DOS with scanlines=0, settings → 扫描线 → 开; `settings.txt` became `scanlines=1`; after menu exit values persisted; log: `setting changed`, `quit from menu`, no errors.
- Pixel-diff confirms effect: DOS on/off differs at 392,916 pixels; mono differs at 360,388 pixels. Screens: `p5c_dos_before_list.png` vs `p5c_dos_scan_on_fixed.png`; `p5c_mono_off_list.png` vs `p5c_mono_scan_on_fixed.png`.

## 3. Startup splash
- New setting `启动画面` (default on). Shown once on cold start for DOS 386 / amber / green (old TVLive parity: mono excluded). Duration 0.55s; any key skips; `TERN_SPLASH_MS` env is a test-only override.
- `draw_bitmap_splash()` uses the current theme + scanline setting: framed 512×384 screen, top strip Tern TV / 启动中, centered Tern TV + loading subtitle + source summary + 按任意键继续.
- Screens: `verification/p5c_dos_splash.png`, `p5c_dos_after_splash.png`. Settings state shows the new rows and warning message placed below the 9 rows (`p5c_dos_settings_msg.png`, `p5c_modern_settings_9.png`).

## 4. Lazy broad glyph fallback
- New `src/glyphs_fallback.lua`: 6,774 real Unifont 16px glyphs for codepoints outside the 786 curated UI/playlist set (CJK Unified 4E00–9FFF, Ext-A 3400–4DBF, kana/punctuation/fullwidth, Latin ext); notdef boxes filtered out so unknown glyphs still show `?`.
- Lookup order: active atlas → other atlas (so mono can borrow Unifont for a missing char) → lazily loaded fallback → `?`. `glyphs_fallback.lua` is only `require`d on first missing codepoint; mpv log line `bitmap: fallback glyph atlas loaded` confirms.
- Standalone Lua measurement on device: fallback load 0.054s, RSS 2.3 → 5.3 MB, 602,572 bytes. Normal UI never loads it.
- Fixture `spike/p5c_fallback_fixture.m3u` contains rare chars 鑫 / 淼 / 焱 (absent from both base atlases). With cache cleared, mono list/detail renders them via Unifont fallback: `verification/p5c_fallback_real.png`.

## Generator / build
- `spike/make_glyphs_atlases.py` regenerates `glyphs_unifont.lua` (786), `glyphs_fusion.lua` (786), `glyphs_fallback.lua` (6,774) from the current UI strings + playlists.
- Deployed with `tools/deploy_to_device.py`; all source `lua -e assert(loadfile(...))` checks passed (`TV_SYNTAX_OK`, `BITMAP_OK`); installed launcher smoke (modern default) passed (`p6_installed_modern.png`).
- Release zip rebuilt after docs: see hash in `phase6-retro-release.txt` / final build log.
## Benchmark instrumentation (2026-12-16)
- Added low-overhead `[bench]` log lines to `tv.lua` (startup, play-to-loaded, zap-to-loaded, stop-to-list) using `/proc/uptime`; used for the Tern vs LÖVE v3.5 performance comparison in `docs/performance-comparison.md`.
- First-frame follow-up: launcher now logs mpv `cplayer=v` (including `first video frame after restart shown`) and supports a test-only `TERN_MPV_EXTRA` env hook. Initial channel-start gap was not reproduced after repeat measurement; no default mpv flags changed. See `verification/phase6-first-frame-investigation.md`.
