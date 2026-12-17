# Tern TV off-device test harness

Deterministic regression tests for the audit findings. They run the **real**
`tern-tv/src/*.lua` inside lupa's LuaJIT 2.1 runtime (`.tools/lupa`) with a fake
mpv Lua API (`mp_stub.lua`). No mpv, no network and no `/storage/roms` path is
needed; every test gets a fresh scratch HOME/playlist/source dir under
`tern-tv/tests/.tmp/`.

## How to run

PowerShell, from the workspace root:

```powershell
$env:PYTHONPATH = "$PWD/.tools/lupa"
python tern-tv/tests/test_audit.py -v        # 58 core audit tests (F1..U9)
python tern-tv/tests/test_extras.py -v       # 19 extra coverage tests
python -m unittest discover -s tern-tv/tests -p "test_*.py" -v   # 95 including modules/extras
python tern-tv/tests/run_tests.py             # same as discover, one command
python tern-tv/tests/run_baseline.py          # same audit suite vs shipped .orig snapshots
```

`PYTHONPATH` may be omitted: `lua_harness.py` appends `<repo>/.tools/lupa` to
`sys.path` when `lupa` is not importable. The harness imports
`lupa.luajit21.LuaRuntime` (LuaJIT 2.1).

## Files

| file | purpose |
|---|---|
| `mp_stub.lua` | deterministic fake mpv API: key bindings, events, property observers, timers, overlays, commands, async subprocess, `mp.utils.file_info`, plus instrumented `io.open`/`os.rename`/`os.execute`/`io.popen` |
| `lua_harness.py` | `LuaHarness` + `HarnessTestCase`: temp HOME, env (`TERN_HOME`, `TERN_PLAYLIST`, `TERN_TV_DIR`, `TERN_SPLASH_MS=0`), fixtures, `.press()`, `.emit_*()`, `.advance()`, `.screen`, `.logs`, `.loads()`, `.async_calls`/`.complete_subprocess()`, write-audit helpers |
| `test_audit.py` | 58 audit regression tests (assert desired audit behaviour) |
| `test_modules.py` | data-lib's 18 focused module tests (owned by data-lib) |
| `test_extras.py` | 19 extra coverage tests for F9/F12/F14/F15/F18/F20/F21/F22 and U1/U2/U4/U5/U6/U8/U9/U10/U11/U12/U13 |
| `run_tests.py` | runs all `test_*.py` |
| `run_baseline.py` | builds `tests/.tmp/baseline_src` from `.tools/*.orig.lua` and runs the audit suite unchanged against the shipped code |
| `baseline_results.txt` | recorded 6 pass / 47 fail / 5 error baseline run |

## Driving the app from Python

```python
from lua_harness import LuaHarness, DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, FAST
h = LuaHarness(MULTILINE_PLAYLIST, settings=FAST)  # timeout=10
h.press("A")                      # semantic pad names: A B X Y START SELECT L1/R1 L2/R2 UP DOWN LEFT RIGHT
eid = h.emit_start_file()         # start-file with playlist_entry_id = current loadfile entry
h.emit_file_loaded(eid)
h.emit_playback_restart(eid)      # F6: 'opened' work only happens here
h.emit_end_file("eof", entry_id=eid)
h.set_prop("paused-for-cache", True)
h.advance(12.1)                   # run timers up to +12.1 s deterministically
print(h.last_load, h.screen_visible, h.screen, h.logs)
h.cleanup()
```

Raw mpv key names (lowercase `c/x/p/f/q/z/l/r/v/b`) also work with `press()`;
uppercase names are the pad buttons from `deploy/tern.gptk` (`A`=c, `B`=x,
`X`=p, `Y`=f, `START`=q, `SELECT`=z).

Helpers worth knowing: `h.loads()` (all `loadfile` URLs), `h.last_load`,
`h.commands`, `h.stop_count`, `h.overlays()`, `h.volume_screen`, `h.logs`,
`h.read_home(name)`, `h.write_playlist()`, `h.set_playlist(content, mtime=...,
size=...)`, `h.write_tv_file()` / `h.refresh_sources()`, `h.set_env()`,
`h.restart()` (new Lua state over the same HOME — app restart),
`h.async_calls` + `h.complete_subprocess(status=..., stdout=...)`,
`h.file_writes()/direct_writes()/renames_to()` for F10.

Seed files: `settings=`, `recents=[...]`, `favorites=[...]`,
`goodlines={key:url}`, `resume="..."`, `tv_files={name:content}`, `log_text=...`,
`preload_script=...` (Lua run before tv.lua), `playlist_in_tv=True` (put main.m3u
inside TERN_TV_DIR so the source picker lists it with the others),
`playlist=None` (missing playlist → U3 first-run).

### mp stub details that tests rely on

- `mp.command_native_async({name='subprocess', args={...}, ...}, cb)` is recorded;
  `h.complete_subprocess(status=0, stdout=..., stderr=...)` invokes
  `cb(success, result, error)` with `result.status/stdout/stderr` (mpv shape).
  Async commands are never executed for real.
- `mp.commandv('loadfile', url, 'replace')` increments `playlist_entry_id`;
  `h.entry_id()` is the current one. Tests pass it to `emit_*`. A stale event
  test passes the old id explicitly.
- `mp.command('stop')` sets `idle-active=true` (like mpv after the stop takes
  effect); `h.set_prop('paused-for-cache', True/False)` fires observers.
- `io.open`/`os.rename`/`os.remove`/`os.execute`/`io.popen` are wrapped: writes
  are logged, rename-over-existing follows POSIX semantics (the device is
  Linux; the Windows CRT would otherwise fail and hide the atomic path),
  `ls -1 $TERN_TV_DIR/*.m3u*` lists `h.tv_names`, and `os.execute` never runs a
  real shell. `/storage/roms/TV/` paths are mapped to the temp TV dir.
- `mp.utils.file_info` returns real `{mtime=int, size=int, is_file=true}` for
  fixture files (LuaJIT sees Python dicts as userdata, so mtime is passed as a
  number and size read by `io.open`).
- Overlay capture: main overlay is `h.screen` (empty if hidden), volume OSD is
  `h.volume_screen`; invalid UTF-8 in captured text is replaced by `?`.

## Coverage map (58 tests)

| finding | class | what is asserted |
|---|---|---|
| F1 cache | `TestF1CacheInvalidation` (4) | mtime change, size-only change, unchanged cache reused, other source re-read after its file changed |
| F2 recovery | `TestF2StreamRecovery` (6) | eof retries same line once then fails over; error fails over; `缓冲中…` on `paused-for-cache` and next line after ~12 s; recovery clears; auto-failover off → failure dialog; initial watchdog intact |
| F3 malformed playlist | `TestF3MalformedPlaylist` (4) | lone cut-off UTF-8 byte at EOL boots and keys work; cleanText on truncated 2/3/4-byte sequences; injected parse error falls back to empty state with keys bound; empty playlist is not a black screen |
| F4 non-blocking | `TestF4NonBlockingNetwork` (6) | URL add launches async `subprocess` curl (no os.execute/io.popen), validates `.part`, renames; curl failure → async wget; HTML rejected; B cancels and late callback ignored + `.part` removed; update is async `sh update_sources.sh <progress> <cancel>` with `正在下载 i/8 name`; B writes cancel file and shows 已取消 |
| F5 stale events | `TestF5StaleEvents` (4) | B during connect returns to list and late file-loaded/playback-restart/end-file ignored; stale file-loaded from line 1 does not save goodline or cancel line 2 watchdog; stale end-file from old channel/entry does not skip new channel's first line; stale playback-restart ignored |
| F6 playback-restart | `TestF6PlaybackRestart` (3) | file-loaded keeps 正在连接, saves no goodline/resume; opened-only stream still times out; playback-restart with wrong entry ignored |
| F7 playback feedback | `TestF7PlaybackFeedback` (3) | Y keeps hint strip + shows 已收藏, still intact after toast expiry; X on single-line shows 仅 1 条线路 without leaving playback; Y keeps info card |
| F8 recents | `TestF8RecentsOrderAndFavouriteTarget` (3) | Y during playback favourites the playing channel, not stale row; L1 zaps through frozen recents order; list Y uses selection |
| F10 durability | `TestF10StateDurability` (3) | settings/favorites/recents/goodlines/resume written via `.tmp` + rename (never direct truncating write); volume debounced 2 s after last change; tern.log trimmed at startup to ~32 KiB tail on a whole line |
| F11 resume | `TestF11ResumeFallback` (4) | resume.txt URL first then `key=`/`group=`; URL rotation → key+group match and last-played marker; group renamed → key-only fallback; legacy URL-only file still works |
| F13 schemes | `TestF13UrlSchemeAllowlist` (4) | M3U and TXT keep only allowlisted schemes (case-insensitive http/https/rtmp*/rtsp*/rtp/udp/srt/mms*) in order; unsafe URLs never reach mpv |
| F16/F17 grouping | `TestF16F17LineGroupingAndFailover` (3) | interleaved same-key lines collapse into one row and fail over; per-line mode lists each line but fails over via logical row; A on `(2/2)` plays line 2 and fails over to untried line 1 |
| U3 first run | `TestU3FirstRunEmptyState` (3) | `还没有节目源` + only `A 下载推荐源` / `X 添加链接` hints; X opens add dialog; A starts recommended download, shows progress, loads downloaded playlist and closes to list |
| U7 scrolling | `TestU7ListScrolling` (3) | 20-source list: viewport only draws 13 rows, selection scrolls into view on screen, L1 pages back; 20-line picker: 14 rows, scrolls, selected row y ≤ 700, L1 page; picker opens focused on remembered good line and A plays it |
| U9 controls | `TestU9PlaybackControls` (5) | UP/DOWN zap channels and no longer toggle info; LEFT/RIGHT switch lines (X still next line); SELECT cycles hints → info → off → hints; START stops to list and opens menu only on list; A toggles pause without reloading |

## Results

Latest verification run (2026-12-17, after the final Noto/progress/detail fix):

- `test_audit.py`: **58 / 58 pass**
- full discovery (`test_audit.py` + `test_modules.py` + `test_extras.py`): **95 / 95 pass**
- baseline run via `run_baseline.py` (same suite against `.tools/*.orig.lua`):
  **6 pass / 47 fail / 5 error** — see `baseline_results.txt`. The 6 baseline
  passes are the guard tests: legacy URL-only resume, unchanged cache reuse,
  error failover, initial watchdog, list Y selection, A pause toggle.

Run the suite again after any tv.lua change:

```powershell
$env:PYTHONPATH = "$PWD/.tools/lupa"; python tern-tv/tests/run_tests.py
```

## Notes

- The progress parser was fixed after the test run: it now takes the newest
  appended `PROGRESS` line and recognises `ok`/`fail` without Lua-pattern
  alternation; `test_extras.py` covers both the append contract and the
  `已完成 i/N name` text. The HTML sniff is now case-insensitive too.
- `tests/.tmp/` is scratch space. `probe_*` dirs are ignored leftovers from an
  early tempfile probe with a Windows ACL that resists deletion.
