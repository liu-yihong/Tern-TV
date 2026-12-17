# Tern TV off-device test harness

Deterministic regression tests for the audit and UI/UX findings. They run the **real** `tern-tv/src/*.lua` inside lupa's LuaJIT 2.1 runtime (`.tools/lupa`) with a fake mpv Lua API (`mp_stub.lua`). No mpv, no network and no `/storage/roms` path is needed; each test gets a fresh scratch HOME/playlist/source dir under `tern-tv/tests/.tmp/`.

## How to run

From the workspace root (the runner self-adds `.tools/lupa` when present):

```powershell
$env:PYTHONPATH = "$PWD/.tools/lupa"
python tern-tv/tests/run_tests.py             # all 118 tests
python tern-tv/tests/test_audit.py -v        # 64 audit tests
python tern-tv/tests/test_extras.py -v       # 36 UI/UX + extra coverage tests
python tern-tv/tests/test_modules.py -v      # 18 module tests
python tern-tv/tests/run_baseline.py          # audit suite vs pre-fix .orig snapshots
```

`PYTHONPATH` may be omitted: `lua_harness.py` appends `<repo>/.tools/lupa` to `sys.path` if needed.

## Files

| file | purpose |
|---|---|
| `mp_stub.lua` | Deterministic fake mpv API: key bindings, events, property observers, timers (fake `/proc/uptime` follows the fake clock), overlays, commands, async subprocess, `mp.utils.file_info`, instrumented `io.open`/`os.rename`/`os.execute`/`io.popen`. |
| `lua_harness.py` | `LuaHarness` + `HarnessTestCase`: temp HOME, env, fixtures, `.press()`, `.emit_*()`, `.advance()`, `.screen`/`.plain_overlay()`, `.logs`, `.loads()`, `.async_calls`/`.complete_subprocess()`, write-audit helpers. |
| `test_audit.py` | 64 tests covering the audit fixes plus the UI-UX control/screen semantics (fast zapping, SELECT cycle, first-run, failure, buffering, L1/R1 paging, real-mpv no-id events). |
| `test_extras.py` | 36 tests for fonts/palette/static files, tabbed settings, analog safety, drafts/shortcuts, U17 labels, empty wording, confirms, F4 progress, U8 cards, U10 geometry, retro playback overlays (amber/mono). |
| `test_modules.py` | 18 focused module tests (parser, allowlist, atomic cache, row grouping, bitmap FFI). |
| `run_tests.py` | Runs all `test_*.py`. |
| `run_baseline.py` | Builds `tests/.tmp/baseline_src` from `.tools/*.orig.lua` and runs the 64-test audit suite against the shipped code. |
| `baseline_results.txt` | Recorded baseline: 4 pass / 55 fail / 5 error for the 64-test audit suite. |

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

## Coverage (118 tests)

- **Audit core (`test_audit.py`, 64):** F1 cache, F2 EOF/stall recovery (1 s buffering card + countdown), F3 malformed/parse fallback, F4 async add/update/cancel/validation, F5/F6 entry identity and playback-restart (including real-mpv events without entry ids), F7/F8 feedback/recents/fast zap, F10 durability, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, U3 first run, U7 scrolling incl. L1/R1 13-row paging, U9 playback controls/SELECT cycle.
- **UI/UX + extras (`test_extras.py`, 36):** static launcher/gptk checks, Noto absence + Droid/Liberation runs, palette tokens, focus bars across dialogs, tabbed settings and A-toggle, first-run buttons, add-source draft/shortcuts, U10 lower-centre zone, U11 omitted scanline/splash, U12 content-only group picker, U15–U17, wording/confirmations, F4 progress summary, U8 connecting/failure cards, retro (amber/mono) seven-row overlay, buffering/paused/volume/message zones and Unifont pixel rendering.
- **Modules (`test_modules.py`, 18):** cleanText bounds, URL allowlist, atomic cache, non-adjacent row merging, logical row/failover, bitmap `ffi.cast('int', 420)`.

## Results

- `tests/run_tests.py`: **118 / 118 pass** (64 audit + 36 extras + 18 modules), deterministic rerun.
- `tests/run_baseline.py`: **4 pass / 55 fail / 5 error** of 64 audit tests against the shipped `.tools/*.orig.lua` snapshots — the tests exercise the reported regressions.
- Not a device test: real NGP45HT checks (hold-repeat, Wi-Fi-off stall, buffer soak, broken-playlist fallback, UI readability, mockup comparison, HDMI margins) remain in the README / `docs/ui-ux-remediation.md`.
