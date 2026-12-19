# Tern TV off-device test harness

Deterministic regression tests for the AUDIT.md / AUDIT-2 findings and the UI/UX rules. They run the **real** `tern-tv/src/*.lua` inside lupa's LuaJIT 2.1 runtime with a fake mpv Lua API (`mp_stub.lua`). No mpv, no network and no `/storage/roms` path is needed; each test gets a fresh scratch HOME/playlist/source dir under `tern-tv/tests/.tmp/`.

## How to run

From the repository root (a clean clone needs only the one dev dependency):

```sh
python -m pip install -r requirements-dev.txt
python tests/run_tests.py                 # all 407 tests (6 skipped on Windows)
python tests/test_audit.py -v             # 64 audit tests
python tests/test_extras.py -v            # 36 UI/UX + extra coverage tests
python tests/test_modules.py -v           # 18 module tests
python tests/test_audit2.py -v            # 12 AUDIT-2 regression tests
python tests/test_audit2_low.py -v        # 22 AUDIT-2 low/UX regression tests
python tests/test_audit3.py -v             # 8 follow-up tests (tab underline, stop log, splash)
python tests/test_audit3_power.py -v       # 22 AUDIT-3 P1/P4/UX-F/UX-J tests
python tests/test_audit3_linecheck.py -v   # 13 AUDIT-3 P5/P8/UX-C tests
python tests/test_audit3_search_auto.py -v # 13 AUDIT-3 P6/P9/UX-A tests
python tests/test_audit3_ui.py -v          # 8 AUDIT-3 low UI tests
python tests/test_audit3_p2_retro.py -v    # 4 AUDIT-3 P2 retro/frame tests
python tests/test_audit4_night.py -v       # 13 AUDIT-4 R1/R3/UX-K/UX-L tests
python tests/test_audit4_ui.py -v          # 17 AUDIT-4 low UI tests
python tests/test_audit4_r2.py -v          # 6 AUDIT-4 R2 module/headroom tests
python tests/test_audit5_small.py -v        # 17 AUDIT-5 S1/UX-T/UX-U/UX-V tests
python tests/test_audit5_f1.py -v           # 17 AUDIT-5 F1 hidden-line tests
python tests/test_audit5_sources.py -v      # 32 AUDIT-5 S2 link-source tests
python tests/test_audit5_release.py -v      # 32 AUDIT-5 F2/L1 release variant tests
python tests/test_audit5_licensing.py -v    # 15 AUDIT-5 L licence package tests
python tests/test_audit5_s3.py -v           # 2 AUDIT-5 S3 zero-globals/testapi tests
python tests/run_baseline.py              # audit suite vs pre-audit snapshots
```

`requirements-dev.txt` pins `lupa==2.9`, which bundles LuaJIT 2.1 (imported as `lupa.luajit21`). If lupa is already present at `<workspace>/.tools/lupa` (the original dev layout, outside the repo), `lua_harness.py` still falls back to it; `PYTHONPATH` is not needed once `requirements-dev.txt` is installed.

On Windows PowerShell the default `python` and `py` command both work; the commands are otherwise the same. CI runs these commands on `ubuntu-latest` for Python 3.11 and 3.13 (see below).

`run_baseline.py` runs only `test_audit.py` against the pre-audit snapshots. Failures there are expected (the snapshots are the old code). It exits 1 for that normal outcome; `--expect-regressions` flips it to exit 0 only when the snapshots still produce at least one failure or error (CI uses that). Other options: `--baseline-dir DIR`, `--results FILE`.

The same checks run in GitHub Actions on every push, pull request and manual dispatch: `.github/workflows/tests.yml` (ubuntu-latest, Python 3.11 + 3.13) installs `requirements-dev.txt`, runs `python tests/run_tests.py` and `python tests/run_baseline.py --expect-regressions`.

## Files

| file | purpose |
|---|---|
| `mp_stub.lua` | Deterministic fake mpv API: key bindings, events, property observers, timers (fake `/proc/uptime` follows the fake clock), overlays, commands, async subprocess, `mp.utils.file_info`, instrumented `io.open`/`os.rename`/`os.execute`/`io.popen`. |
| `lua_harness.py` | `LuaHarness` + `HarnessTestCase`: temp HOME, env, fixtures, `.press()`, `.emit_*()`, `.advance()`, `.screen`/`.plain_overlay()`, `.logs`, `.loads()`, `.async_calls`/`.complete_subprocess()`, write-audit helpers. |
| `test_audit.py` | 64 tests covering the first-audit (`AUDIT.md`) fixes plus the UI-UX control/screen semantics (fast zapping with the AUDIT-2 0.4 s quiet window, the single-line 60 s buffering wait, SELECT cycle, first-run, failure, buffering, L1/R1 paging, real-mpv no-id events, startup log). |
| `test_audit2.py` | 12 tests for the second audit (`AUDIT-2.md`): N1 long-session recovery (2), N2 channel in two groups and cross-group failover (3), N3 hint-bar panel (1), UX1 hint bars never truncated (4, incl. retro), UX4 glyph atlases (2). |
| `test_audit2_low.py` | 22 further AUDIT-2 tests: N6 source-list counts (1), N9 group counts (1), N10 SELECT cycle (1), N12/UX2 info card (3), N13 write amplification (2), UX3 connecting cover (1), UX5 retro first run/hints (2), UX6 empty lists (2), UX7 About (2), UX8 content-sized panels (1), UX9 group display (1), UX10 hidden groups (1), UX11 add-source geometry/hint order (2), UX12 wording (2). |
| `test_extras.py` | 36 tests for fonts/palette/static files, tabbed settings, analog safety, drafts/shortcuts, U17 labels, empty wording, confirms, F4 progress, U8 cards, U10 geometry, retro playback overlays (amber/mono), About (UX7), hidden-group ordering (UX10) and the AUDIT-2 wording changes. |
| `test_audit3.py` | 8 follow-up tests for uiux7: retro settings-tab label/underline geometry, clarified `end-file` stop log, splash duration (1 s default/3 s), staged checklist/progress detail, detail-off compact card, any-key skip, splash settings cycle/persist, modern still omits splash rows. |
| `test_mascot.py` | 9 mascot adoption tests: sprite sizes/outlines/frame timelines, integer-scaled ASS colours, modern header + dim glide + no mascot over video, animated loader and connecting cover, About/first-run/empty mascots, retro bitmap header/glide/About, retro splash + loader, deploy image/icon hashes, retro header sleek ×1 logo size. |
| `test_uiux9_features.py` | 6 uiux9 tests: START previous-channel toggle + top-centre chip, line switch does not replace previous, B still stops; sleep-timer setting cycling, 15 min viewing-session stop with toast (zapping does not reset), off by default. |
| `test_uiux10_features.py` | 7 uiux10 quick-win tests: modern header clock+battery+充电+30 s refresh, retro mono clock+battery, clock without battery sysfs; auto-update off by default, maintenance row toggle starts async updater, startup reload + `.auto_update_last` 6 h skip, deferred reload during playback. |
| `test_uiux11_features.py` | 10 uiux11 feature tests: pinyin matcher full/initials/mixed/polyphone/English/negatives; search modern pinyin cq cq and retro cctv5, no-result/B return; line check timing persistence/fastest default, failure/restart, retro picker; volume_level dynaudnorm on/off; listen-only vid/backlight restore and off-default. |
| `test_uiux12_fixes.py` | 3 uiux12 stability tests: old ARM64 LuaJIT (simulated 2.1.0-beta3) logs render-JIT workaround while global JIT stays on; 2.1.2 leaves JIT/log untouched; stop after overlay both clears state.stats/statsData/help; stop with play_info=on clears state. |
| `test_modules.py` | 18 focused module tests (parser, allowlist, atomic cache, row grouping incl. per-(group, channel) rows and group counts, logical row/failover, bitmap FFI/canvas). |
| `run_tests.py` | Runs all `test_*.py`. |
| `run_baseline.py` | Builds `tests/.tmp/baseline_src` from `tests/baseline/*.orig.lua` plus the other live `src/*.lua` and runs the 64-test audit suite against the pre-audit code. |
| `baseline/` | The four immutable pre-audit snapshots (`tv.orig.lua`, `data.orig.lua`, `library.orig.lua`, `bitmap.orig.lua`) and their [provenance/hashes](baseline/README.md). |
| `baseline_results.txt` | Recorded baseline: **4 pass / 56 fail / 4 errors** for the 64-test audit suite (uiux15 refresh). |

## Driving the app

```python
from lua_harness import LuaHarness, MULTILINE_PLAYLIST, FAST
h = LuaHarness(MULTILINE_PLAYLIST, settings=FAST)
h.press("A")                      # semantic pad names; raw names also work
h.advance(0.4)                    # connecting card appears after 0.3 s
h.finish_load()                   # start-file -> file-loaded -> playback-restart
h.press("SELECT")                 # hints -> hints+info -> hidden
h.emit_end_file("error")          # failure dialog
print(h.last_load, h.screen_visible, h.plain_overlay(), h.logs)
h.cleanup()
```

Seeds: `settings`, `recents`, `favorites`, `goodlines`, `resume`, `tv_files`, `log_text`, `preload_script`, `playlist_in_tv=True`, `playlist=None`.

Key details tests rely on:

- `mp.command_native_async({name='subprocess', ...}, cb)` is recorded; `complete_subprocess(status=..., stdout=...)` invokes the callback with mpv's result shape.
- `loadfile` increments `playlist_entry_id`; emit events with `h.entry_id()`; stale tests pass old ids.
- `mp.command('stop')` sets `idle-active=true`; `set_prop('paused-for-cache', True/False)` fires observers.
- I/O is wrapped: writes/renames are logged; `ls -1` uses `h.tv_names`; `os.execute` never runs a real shell; `/storage/roms/TV/` maps to the temp TV dir.
- `mp.utils.file_info` returns real `{mtime,int,size}` for fixtures.
- Overlays: `h.screen` = main ASS overlay; `h.volume_screen` = volume OSD. Modern `U.text` splits Latin/CJK into separate ASS font runs, so use `plain()` / `h.plain_overlay()` for mixed-language assertions.
- Zaps load after **0.4 s without another press** (AUDIT-2 N5): tests that press UP/DOWN/L1/R1 and expect a load advance ~0.45 s. The buffering card waits 60 s when there is no other line to try (N4); multi-line rows still switch at 12 s.
- AUDIT-3 P2: the harness sets `TERN_FRAME_PATH` to `<test root>/tern_frame.raw` and registers `assertNoRetroFallback` after every boot (use `boot(..., expect_retro_fallback=True)` for the deliberate fallback test). On Windows `mp_stub.lua` adds a UCRT `ffi.C` adapter so `bitmap.lua`'s `Canvas:present` really writes the frame; Linux keeps the POSIX `ffi.C` path.

## Coverage (407 tests)

- **AUDIT-2 regressions (`test_audit2.py`, 12):** N1 — a 3-line channel with one drop every 30 min for 4 hours keeps recovering and never shows the false failure screen; a drop after a stable session reconnects the same line first. N2 — a channel listed in two groups appears in both (17 rows in 体育频道), and failover from either group uses all 4 lines. N3 — the modern playback hint bar has an opaque panel behind the text. UX1 — playback lists `L2/R2 音量` and truncates nothing; add-source lists `B 返回`; no footer hint list is truncated on any screen (modern and retro). UX4 — every Chinese character and every non-ASCII character used in UI strings exists in both glyph atlases.
- **AUDIT-2 low/UX regressions (`test_audit2_low.py`, 22):** N6 — uncached source shows `—`, count after opening, without a playlist parse; N9 — `全部分组` counts channels (央视 2 个 / 体育 2 个), not stream lines; N10 — info-only SELECT → both → hidden → hints; N12/UX2 — unknown codec `-`, info card 296 px, short codec names and long-description fallback; N13 — one log handle, only changed state files written, replay skips unchanged goodlines/resume; UX3 — full-screen canvas drawn before the connecting card; UX5 — retro first run matches modern without tabs, retro hints include L1/R1 paging and 全部分组; UX6 — empty favourites/recents hide the side panel and offer working hints, retro footer offers a jump; UX7 — modern and retro About content; UX8 — confirm/first-run/failure panels sized to content; UX9 — `Music · Religious` label, `未分类` and resolution tag; UX10 — `显示中`/`已隐藏` words and hidden-last order; UX11 — minimum font 26 px, key grid ends at 960, B 返回 before rare keys; UX12 — log Y target label and settings A hint only on toggle/action rows.
- **Follow-up regressions (`test_audit3.py`, 8):** retro settings-tab label at y30 and underline at y47–48 with a clear row (no overlap); `end-file reason=stop error=none (stop requested; normal)`; default 1 s splash shows the real ready state (all four ticks, 准备就绪) from t=0; the always-100% bar was removed in AUDIT-4 UX-P, no staged headlines at 0.4/0.6/0.8; detail off keeps the compact card (also 准备就绪); 3 s duration respected; any key skips; appearance rows cycle/persist and footer A hints follow row kind; modern omits splash rows. The five splash/appearance tests read `_BITMAP_TEXTS` (P2).
- **Mascot adoption (`test_mascot.py`, 9):** adds retro header logo is sleek ×1 (≤24 virtual px wide, same 46×32 screen size as modern ×2) and restores the 52 px header. Other coverage: `src/mascot.lua` sizes (`modern sleek ×2` 46×32, `perch_cute ×4` 132×132, DOS/dim raw rows 42×28, dim glide 136×64), palettes/outline and `loader`/`idle_sleek` frame timelines; ASS output stays on even coordinates and uses palette orange/outline; modern list header sleek, source title shifted to x80, dim side glide, no orange mascot once video plays; connecting loader changes between frames and disappears after playback-restart while the full-screen cover stays; modern About idle_sleek, first-run perch_cute and empty 收藏 idle_cute; retro amber bitmap header outline/cap pixels, dim glide, About idle_sleek, splash sleek and retro loader; deploy `tern-tv.png` + icons byte-match `mascot/`.
- **uiux9 features (`test_uiux9_features.py`, 6):** START goes to the previous channel (first press with no previous shows 没有上一台 and does not reload/stop), top-centre `START 上一台` chip appears only after a switch, START toggles back, line switch does not overwrite previous memory, B still stops. Sleep timer row appears last in 播放, cycles 0→15→30, saves, cycles back to 关; 15-minute viewing session stops playback at 900 s with `睡眠定时已到，已停止播放`, zapping at 10 min does not reset the deadline; timer is off by default (1000 s playback still running).
- **uiux10 quick wins (`test_uiux10_features.py`, 7):** battery/clock test paths via `TERN_BATTERY_*` (83% + 充电, after 31 s and 42% refresh; mono header 77%; missing path leaves clock); auto update off by default → no async call after 2 s; maintenance row toggle sets `auto_update=1`, message, launches `update_sources.sh` with `.auto_update_progress/.auto_update_cancel`, then toggles off; startup waits 1.5 s, `SUMMARY ok=1 fail=0` reloads new playlist + toast + `.auto_update_last`, restart within 6 h has no call and logs skipped; completion during playback defers reload and B stop applies it.
- **uiux11 features (`test_uiux11_features.py`, 10):** `src/pinyin.lua` matches 重庆卫视 by chongqing/zhongqing/cq/cqws/chongq and 乐 by yue/le, but rejects zzzz/cq-on-CCTV/alpha; search is now the first START menu item (START,A) and reaches `search: cq -> 1 channels`; retro mono searches cctv5; line check async curl argv includes `-A Mozilla/5.0` (and `-e` only with a referer), 超时/失败/最快 wording, time display, line_times.txt, fastest line chosen when no goodline, failures survive restart; volume_level sets mpv af dynaudnorm then clears; listen-only warns 3 s then vid no + brightness 0, any key peeks 5 s, restores 204; defaults vid auto/af empty.
- **AUDIT-3 P1/P4/UX-F/UX-J (`test_audit3_power.py`, 22):** total 22 with one skipped bash-runtime test: saved-backlight crash recovery (204 not 0), invalid/zero rejection + max/2 fallback, normal/shutdown restore, launcher trap static checks, sleep_end stop/exit + row/validation, listen-only sleep keeps dark until a key, exit quits+restores, 1-minute warning (any-key now extends; B stops), 3 s listen-only warning, 5 s wake-on-key peek, sleep remaining in modern/retro info card and banner.
- **AUDIT-3 P5/P8/UX-C (`test_audit3_linecheck.py`, 13):** curl -A/-e parity, non-http(s) 不支持测速 with no curl, 超时 vs 失败, IPv6 hosts both themes, 最快 marker + healthy-first display order + display→original index mapping (goodline survives), 7-day pruning.
- **AUDIT-3 P6/P9/UX-A (`test_audit3_search_auto.py`, 13):** auto reload preserves focused row (immediate + deferred; removed channel clamps; key+group), shared update busy flag (manual blocked, auto skipped, reset on failure), search first menu item, last-query persistence/restart/clear.
- **AUDIT-3 low UI (`test_audit3_ui.py`, 8):** mono dim outline, retro search padding, connecting hides hint bar, zap cover + → pending banner through the gap, retro pinyin help line (mono-name expectations updated by AUDIT-4 UX-N).
- **AUDIT-3 P2 (`test_audit3_p2_retro.py`, 4):** TERN_FRAME_PATH in the test root, real 3,145,728 B frame + overlay-add + bitmap text (no fallback), unusable path logs fallback + draws modern, fallback guard.
- **AUDIT-4 night (`test_audit4_night.py`, 13):** R1 — a warning key extends (`睡眠已延长 N 分钟`, re-arms full length, warning repeats, stale timers ignored), analog key, B stops, sleepDark wake; UX-K — all 14 normal keys only wake + are consumed while dark, analog keys, peek actions work, B stops; UX-L — dark warning stays dark and exact 72→0 ten-step fade, settings untouched, volume restored at fire/extend, no fade outside listen-only; R3 — sleep_end description 回到 ES / 亮屏 / ≤30 chars.
- **AUDIT-4 low UI (`test_audit4_ui.py`, 17):** UX-M every settings description fits all retro themes (rendered text + widths + 10-row clearance); UX-N mono all 4 channel-name sites 16 px Unifont; UX-O decode 关/开; UX-P no 100 % splash bar (3 themes); UX-Q hint bar hidden from first zap press (modern/amber/mono + cancel); UX-R dim + （需开启睡眠定时） when timer off; UX-S no Y 大小写 in search, add-source keeps it.
- **AUDIT-4 R2 (`test_audit4_r2.py`, 6):** all 9 modules (including renderer view modules `modernview` and `retroview`) load standalone and are ≤1,200 lines each, moved pure helpers behave, factories construct with stubbed mp (incl. IPv6 url_host / 不支持测速 / modern overlay_style / 3 timers), tv.lua < 4821 and **≤2400 lines** (tightened after the post-AUDIT-5 renderer split), loadfile with 30 appended top-level locals succeeds, real harness boot loads modules and keeps public names / draw_play_overlay state upvalue / settings rows.
- **AUDIT-5 small (`test_audit5_small.py`, 17):** S1 sticks during warning/listenDark no-op + still D-pad outside playback; UX-T first-run/all-failed (real total)/partial copy; UX-U 30% peek (204→61), peek end 0 + marker, stop/shutdown 204 + marker gone, crash recovery; UX-V centred splash footer. One extra splash layout assertion also lives in test_audit4_ui.py.
- **AUDIT-5 F1 (`test_audit5_f1.py`, 17):** hiddenlines module rules/atomic save; hide → picker/list/failover/最快; query-rotation reload; last-line warning; single-line picker; goodline clear; restore modern/retro; 恢复默认设置 keeps file; merged groups; row_mode=line; all-hidden recovery.
- **AUDIT-5 S2 (`test_audit5_sources.py`, 32):** links registry/safe names/atomic; same-URL replace, no _2; record only after success; SELECT delete confirm/cancel/file+record cleanup; built-ins protected; current-source fallback; dynamic SUMMARY/total; hints and 488 px fit; updater contract. Two POSIX-shell probes skip on Windows; the same probe ran on the device and passed.
- **AUDIT-5 F2/L1 (`test_audit5_release.py`, 32):** builds full+lean in temp and verifies; variant manifest/required/exec/lean-no-gate3a/full-needs-bundle/tamper cases; SOURCE substitution; startup/exclusivity/CLI; launcher flag + gptokeyb option-A static contract (bash probe skipped on Windows); lean hardware row dim/不可用/no-op and About edition labels in modern+retro. Full-variant tests skip when the git-ignored hardware bundle is absent.
- **AUDIT-5 S3 (`test_audit5_s3.py`, 2):** _G snapshot adds zero globals (also across the renderer module split); all 21 old names nil; src/testapi.lua reaches live state/settings/SettingsKit/ModernUI/renderers (including `draw_bitmap_volume`); api.render() works. Other tests now use lua_harness.test_api.
- **AUDIT-5 L (`test_audit5_licensing.py`, 15):** LICENSE/GPL2 hashes, six SOURCE placeholders, option-A THIRD_PARTY text, README licence note, collector-before-SHA256SUMS/tar wiring, workflow/source helper content, SPDX coverage/--check.
- **uiux12 fixes (`test_uiux12_fixes.py`, 3):** simulated `jit.version="LuaJIT 2.1.0-beta3", jit.arch="arm64"` logs `JIT disabled for UI render functions` on boot while `jit.status()` stays true (selective render off); a spy pins the 15 old-ARM64 `jit.off` target identities (10 tv.lua functions incl. the module-returned bitmap renderers + 5 `Overlays.*`), so the renderer split cannot silently drop a JIT-off target; simulated 2.1.2 logs nothing; after playing and pressing SELECT (both overlays), B stop leaves help/stats/statsData false; play_info=on at boot (info only) also clears on stop.
- **Audit core (`test_audit.py`, 64):** F1 cache, F2 EOF/stall recovery (1 s buffering card + 12 s multi-line countdown; 60 s single-line/auto-failover-off wait with `60 秒后停止`), F3 malformed/parse fallback, F4 async add/update/cancel/validation, F5/F6 entry identity and playback-restart (including real-mpv events without entry ids), F7/F8 feedback/recents, F10 durability and startup log, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, U3 first run, U7 scrolling incl. L1/R1 13-row paging, U9 playback controls (0.4 s zap debounce, SELECT cycle, pause), startup-log format (`Tern TV 2026.dd.dd (uiuxN) start`).
- **UI/UX + extras (`test_extras.py`, 36):** static launcher/gptk checks, Noto absence + Droid/Liberation runs, palette tokens, focus bars across dialogs, tabbed settings and A-toggle, first-run buttons, add-source draft/shortcuts, U10 lower-centre zone, U11 omitted scanline/splash, U12 content-only group picker, U15–U17, wording/confirmations, F4 progress summary, U8 connecting/failure cards, retro (amber/mono) seven-row overlay, buffering/paused/volume/message zones and Unifont pixel rendering; AUDIT-2 updates for UX7 About, UX10 hidden-group order/labels, UX12 `B 返回列表` / `卡顿时降低画质`, and N15 `Noto` removal.
- **Modules (`test_modules.py`, 18):** cleanText bounds, URL allowlist, atomic cache, row grouping (`buildRows`, `rowAtChannel`, non-adjacent merging, per-line mode, virtual tabs), logical row/failover, bitmap `ffi.cast('int', 420)`. There is no dedicated module-level assertion for AUDIT-2 N2/N9; N2 is covered by `test_audit2.py` and N9 is reviewed in code (no dedicated count assertion).

## Results

- `tests/run_tests.py`: **407 tests, OK (6 skipped)** (64 audit + 36 extras + 18 modules + 12 + 22 AUDIT-2 + 8 follow-up + 9 mascot + 6 uiux9 features + 7 uiux10 quick wins + 10 uiux11 features + 3 uiux12 fixes + 60 AUDIT-3: 22 power + 13 linecheck + 13 search/auto + 8 ui + 4 p2 retro + 36 AUDIT-4: 13 night + 17 ui + 6 r2 + 116 AUDIT-5: 17 small + 17 f1 + 32 sources + 32 release + 15 licensing + 2 s3 + 1 splash layout in test_audit4_ui), deterministic rerun. The 6 skipped tests are POSIX-shell runtime probes on Windows (launcher/backlight trap, link-source shell probe, shell-based release checks); their static contracts still run. The S2 shell probe was also run on the device and passed.
- Post-AUDIT-5 renderer split (2026-12-19): `src/tv.lua` 3,498 → **2,283 lines** with new `src/modernview.lua` (595) and `src/retroview.lua` (737); 407 tests OK (6 skipped), unchanged. A pre/post 5-theme × 13-state snapshot matrix (65 captures; HH:MM-normalised) is equal and the JIT spy above is the permanent guard. See [docs/renderer-split.md](../docs/renderer-split.md).
- `tests/run_baseline.py`: **4 pass / 56 fail / 4 errors** of 64 audit tests (refreshed for the uiux15 test/menu changes) against `tests/baseline/*.orig.lua` — the tests exercise the reported regressions on the pre-audit code. `--expect-regressions` exits 0 for that expected outcome.
- Clean-clone check (only git-tracked plus new non-ignored files, no `.tools/`, lupa 2.9 installed from `requirements-dev.txt`): uiux14 passes **255 tests, OK (1 skipped)** and uiux15 passes **291 tests, OK (1 skipped)** from a minimal clean copy (src + tests + deploy + mascot + docs + assets); uiux16 passes **407 tests, OK (21 skipped)** from a tracked-files clean copy (315 files; no git-ignored hardware bundle, so the 15 full-bundle release tests and 6 POSIX-shell probes skip); baseline 4/56/4. (Earlier: uiux12 195/195.)
- Not a device test: real NGP45HT checks are listed in the README and in [docs/audit2-remediation.md](../docs/audit2-remediation.md#device-checks-audit-2); the 2026-12-17 pass is recorded in [docs/device-uiux-20261217.md](../docs/device-uiux-20261217.md), the 2026-12-18 `uiux6` evidence in `verification/audit2-device-20261218/INDEX.md`, the `uiux7` follow-up evidence in `verification/followup-device-20261218/INDEX.md` and [docs/followup-20261218-uiux7.md](../docs/followup-20261218-uiux7.md), and the `uiux8` mascot evidence in `verification/mascot-device-20261218/INDEX.md` and [docs/mascot-adoption.md](../docs/mascot-adoption.md) (all local, gitignored).
