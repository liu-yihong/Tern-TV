# Tern TV — audit remediation map

This maps every finding in [AUDIT.md](../AUDIT.md) to what was changed and how it is verified. **Device** means the behaviour still needs the NGP45HT check; no device was used for this pass.

## Functional findings

| ID | Disposition | Verification |
|---|---|---|
| F1 | `source_file()` supplies real mtime+size to both cache paths; `CACHE_VERSION=2`; other sources revalidate on switch. | `TestF1CacheInvalidation` 4/4; device mtime/size test in audit also passed off-device. |
| F2 | EOF → one same-line reconnect then failover; `paused-for-cache` → `缓冲中…` + 12 s switch; launcher `--network-timeout=15`. | `TestF2StreamRecovery` 6/6. **Device:** Wi-Fi-off freeze/reason check pending. |
| F3 | `cleanText` bounds `s:byte(...) or 0`; playlist load/parse `pcall` with empty-list error state; `fallback.conf` + `--input-conf`; launcher. | `TestF3MalformedPlaylist` 4/4. **Device:** START on a broken playlist pending. |
| F4 | Async mpv `subprocess`: add source (curl→wget, validate before rename) and updater (progress file last-line poll, cancel file, `正在下载 i/8`). | `TestF4NonBlockingNetwork` 6/6 (stub). **Device:** actual curl/wget run pending. |
| F5 | `start-file` records `playlist_entry_id`; wrong-entry `file-loaded`/`playback-restart`/`end-file` ignored; new load clears old id; B during connect finishes via idle poll. | `TestF5StaleEvents` 4/4. |
| F6 | `file-loaded` logs only; loaded/connecting/goodline/resume/banner/hints/stats move to `playback-restart`. | `TestF6PlaybackRestart` 3/3. |
| F7 | `toast_render` routes to `show_play_message` while playing; Y/X use it; overlay strip survives toast timer. | `TestF7PlaybackFeedback` 3/3. |
| F8 | Freeze `state.playList`/`playListIndex` at playback start; L1/R1 zap frozen order; Y uses `state.playRow`; return follows last key. | `TestF8RecentsOrderAndFavouriteTarget` 3/3. |
| F9 | All `.m3u/.m3u8/.txt` listed; add accept rules; HTML/0-channel validation before copy/rename; updater only falls back to wget when curl failed and rejects nonzero wget. | `TestF4NonBlockingNetwork` HTML/cancel cases; static review of `deploy/update_sources.sh`; local `.txt/.m3u8` covered in `tests/test_extras.py`. |
| F10 | Atomic `.tmp`+rename for settings, goodlines, resume, cache, favourites, recents; tern.log startup trim (64 KiB→~32 KiB tail); volume debounce 2 s. | `TestF10StateDurability` 3/3; module atomic tests. |
| F11 | `resume.txt` = URL line, `key=`, `group=`; URL → key+group → key fallback; legacy URL-only still works. | `TestF11ResumeFallback` 4/4. |
| F12 | Launcher adds `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0`. | Launcher diff/static test. **Device:** 10-min soak pending. |
| F13 | URL scheme allowlist (case-insensitive) in both M3U and TXT parsers; local/internal schemes rejected. | `TestF13UrlSchemeAllowlist` 4/4; module tests. |
| F14 | `THIRD_PARTY.md` documents gptokeyb patch/GPL and mpv/FFmpeg commits, patches/source, fonts, notices; shipped in zip. | `tests/test_extras.py` checks inclusion; factual review from Build info/gates. Legal review remains a maintainer decision. |
| F15 | Hide-groups string backslash-escapes `\` and `|`, still parses legacy values. | `tests/test_extras.py` escape round-trip and toggle. |
| F16/F17 | Channel rows merge all same-key lines (non-adjacent); per-line rows keep one row each but playback uses `lib.logicalRow` for failover. | `TestF16F17LineGroupingAndFailover` 3/3; module tests 5. |
| F18 | About shows actual `hwdec-current`/`hwdec` decoder and Phase 16; Playback Settings shows restart/active status from hardware state. | `tests/test_extras.py` with stub props. **Device:** real hwdec label pending. |
| F19 | `bitmap.lua` uses `ffi.cast("int", 420)`. | Module test passes; stub checks cdata<int>. |
| F20 | gptokeyb supervisor exponential backoff 0.3→30 s, resets after 10 s stable. | Static test/launcher review. **Device:** not run. |
| F21 | `log()` redacts URL userinfo/query; HTTP header values logged only as present/absent. | `tests/test_extras.py` token/UA not in log. |
| F22 | `build_release.py`: unique build ID (arg/env/UTC timestamp), no overwrite, excludes `samples/` + `run_mpv_probe.sh`, includes fallback/THIRD_PARTY/Noto. | Build run + payload/zip assertions (`tests/test_extras.py` / release check). |
| F23 | `git init` at project root, `.gitignore` for artifacts/evidence/temp; source/docs/tools tracked. | `git status` + commit; large artifacts left on disk untracked rather than deleted. |
| F24 | Off-device LuaJIT harness and 95 tests; README/current docs rewritten. Modern/retro render branches are **not fully merged** — deferred. | Test runner green; README updated. |

## UI and UX findings

| ID | Disposition | Verification |
|---|---|---|
| U1 | D-pad `= repeat` for up/down/left/right; analog remains one-shot. | `tests/test_extras.py` parses `tern.gptk`. **Device:** hold-↓ check pending. |
| U2 | Shared `focus_bar()` (opaque yellow `#FFD54A`, dark text `#10181F`) on main list, settings, playback settings, source/list/group/tab pickers, menus, confirm/fail buttons, keyboard. | `tests/test_extras.py` asserts focus bar + dark text in each modern list. **Device:** visual eyeball pending. |
| U3 | Empty state `还没有节目源`; only A/X hints; A starts updater and loads first source; X opens add. | `TestU3FirstRunEmptyState` 3/3. |
| U4 | Modern uses bundled Noto Sans SC for Latin+CJK; smallest info/hint/footer/detail sizes raised; playback strip shortened to fit 972 px. | `tests/test_extras.py` checks font file/family coverage + Noto in theme output and hint width; **Device:** measured screenshot pending. |
| U5 | `MODERN` RGB palette + `C()` conversion; runtime remap of old literals; errors/warnings/keys/empty blocks/focus intentional. | `tests/test_extras.py` checks remapped colours; **Device:** visual pending. |
| U6 | List names measured/fitted; detail panel wraps full name (up to 3 lines) and drops URL. | `tests/test_extras.py` long-name scenario. |
| U7 | Source/line lists scroll (13/14 modern, 11/12 bitmap), L1/R1 page, line picker opens on current/remembered and centres. | `TestU7ListScrolling` 3/3. |
| U8 | Connecting has timeout + B cancel; failover wording by reason; failure dialog has Retry/Next/Back with Retry focused and reason text. | `tests/test_extras.py` connecting/failure dialog; F2 tests. **Device:** real error-message wording pending. |
| U9 | Playback ↑/↓ zap, ←/→ line, X next-line compatibility, SELECT hints→info→off, START back/list menu, A pause; analog sticks use separate keys ignored in playback. | `TestU9PlaybackControls` 5/5; `TestU9AnalogDriftSafety` 1/1. START remains contextual (list=menu, playback=back); full unification not claimed. |
| U10 | Modern volume OSD bottom-centre (y648). | `tests/test_extras.py` geometry check. |
| U11 | Modern scanlines/splash shown as `仅复古主题` and ignored; retro splash text `准备就绪`; default delay 250 ms. | `tests/test_extras.py`. |
| U12 | SELECT opens scrolling tab picker; last-played `●` badge. | `tests/test_extras.py`; F11 tests cover badge. |
| U13 | `重新读取当前源`; dynamic hwdec labels/About decoder; modern restart note; top duplicate hints removed. | `tests/test_extras.py`; static UI review. |

## Cross-cutting

- **`UI-UX.md` design spec:** the audit U1–U13 dispositions above are implemented, and the spec's palette/yellow focus bar/analog-safety were adopted. The spec's wider redesign (settings tabs, fast-zapping, 13-row layout, exact mockup wording) is not fully built and remains design work; `ui-ux-mockups/` are references, not current screenshots.
- **PortMaster compatibility** was not attempted: it is explicitly conditional on publishing through PortMaster and needs device work (640×480, portable paths, control.txt, packaging).
- **Evidence:** `tests/baseline_results.txt` records 6 passed / 47 failed / 5 errors for the original code under the audit suite, versus 58/58 now.
- **Not verified on hardware:** all audio/video timing, real Wi-Fi-off, hardware decode label, gptokeyb repeat feel, focus/contrast on the actual panel, real Noto font rendering. See README device checklist.
