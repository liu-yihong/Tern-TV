# Renderer split — post-AUDIT-5 / uiux16 follow-up

Status: **complete** (2026-12-19). The split was developed after uiux16 and is first shipped in **uiux17** (build `tern-tv-beta-20261219-uiux17`); the uiux16 zips and source tar remain untouched. Published 2026-12-19T05:04:30Z in the [uiux17 release](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux17): full zip 269 payload files, 27,602,510 B, sha256 `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b`; lean zip 99 payload files, 3,752,144 B, sha256 `a8ff22e6a33166c801f4b7f4b31df8fa8ca4edcf1a7234e07aeb2b0fba893a58`; the source archive is reused byte-identically under its original uiux16 filename (`tern-tv-beta-20261218-uiux16-source.tar`, `0fee7eee…30a3d2`), attached to the uiux17 release as well. Anonymous latest/download URLs and full/lean SHA-256 values were verified; GitHub Actions `Tests` is green at `1ed726e` (runs [50446746355](https://github.com/liu-yihong/Tern-TV/actions/runs/50446746355) and [50446744970](https://github.com/liu-yihong/Tern-TV/actions/runs/50446744970)). See [uiux17-release.md](uiux17-release.md).

## Result

| File | Before | After |
| --- | ---: | ---: |
| src/tv.lua | 3,498 lines | **2,283 lines** |
| src/retroview.lua | — | 737 lines |
| src/modernview.lua | — | 595 lines |

- `tests/test_audit4_r2.py`: tv.lua cap tightened 3,500 → 2,400; all nine src modules ≤1,200 lines and load standalone.
- **407 tests, OK (6 skipped)** — no test count change.
- 0 new globals; the 33-handle testapi contract is unchanged.
- A 5-theme × 13-state snapshot matrix equals the pre-split baseline after HH:MM normalisation (65 captures; see verification/tv-refactor-20261218/).
- Main-chunk local headroom: 79 extra top-level locals, unchanged; the 30-extra-locals loadfile guard passes.
- The old-ARM64 `jit.off` spy still records the same 15 function identities (10 tv.lua functions + 5 `Overlays.*`).

## Modules

### src/retroview.lua

`require("retroview").new(env)` returns exactly:

- `draw_bitmap_volume`
- `draw_bitmap_list`
- `draw_bitmap_modal`
- `draw_bitmap_splash`

It owns the retro list, all bitmap modal screens, the splash and the bitmap volume OSD. The success path still runs `bitmap_present = true; pcall(function() ov:remove() end)` through `env.on_bitmap_presented()`, and the failure log strings are unchanged. `draw_bitmap_volume/list/modal/splash` are still the same function objects exposed through testapi and passed to `jit.off`.

### src/modernview.lua

`require("modernview").new(env)` returns the exact previous ModernUI table:

`render`, `display_name`, `display_group`, `group_resolution`, `message_box`, `group_tabs`, `row_value`, `group_counts`, `active_tab_index`, `name_width`, `name_text`.

It keeps `render_modern`, `render_firstrun`, all helpers, `MODERN_LIST_SHOW = 13`, `SOURCE_COUNT_CACHE`, `source_channel_count` and the mono Unifont atlas cache inside the module, unchanged.

`render()` (the 33-line router in tv.lua), `bitmap_present`, `bitmap_remove` and `SettingsKit` stay in tv.lua.

## Ctx contract

The local view arrays are reassigned at runtime (source switch, hidden-line rebuild, row-mode rebuild), so modules never snapshot them:

- call-time getters: `get_channels`, `get_rows`, `get_tabs`, `get_all_channels`, `get_hidden_lines`, `get_source_name`;
- callbacks: `current_rows`, `clamp_view`, `goodline_index`, `hidden_line_label`, `picker_line_title`, `list_sources`, `on_bitmap_presented`;
- module references/values: `state`, `settings`, `Config`, `Util`, `U`, `Mascot`, `Bitmap`, `log`, `ov`, `lib`, `Power`, `LineCheck`, `Search`, `SettingsKit`, `Overlays`, `EDITION_LABEL`, `source_file`, `data`, `bitmap_remove`;
- `Ctx.ModernUI` is set after `modernview.new(Ctx)` and before `retroview.new(Ctx)`; the existing late-bound callbacks near the end of tv.lua still run before the first render.

`env.get_channels()/get_rows()/get_tabs()/current_rows` already existed for the feature modules. The Ctx getter/callback fields are the only new sharing surface.

## Deliberate non-changes

- No screen text, layout, key handling or state mutation was changed; the snapshot matrix and the 407 tests guard this.
- `ModernUI.render` was **not** in the old `jit.off` list and is still not added; the set is unchanged (15 calls).
- The split commit itself rebuilt no release artifacts and made no version change; uiux17 is the first release containing it. The uiux17 build changes only `APP_VERSION`/`APP_BUILD` (+ release docs) on top of the split.
- No new test methods were added: existing module guards, JIT test and S3 test were extended instead, so the suite remains 407 tests.
