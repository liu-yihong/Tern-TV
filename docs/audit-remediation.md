# Tern TV — audit remediation map

This maps every finding in [AUDIT.md](../AUDIT.md) to what was changed and how it is verified. **Device** means the behaviour still needs the NGP45HT check. A first device pass over the UI-UX build is recorded in [device-uiux-20261217.md](device-uiux-20261217.md); remaining device checks are listed there.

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
| F18 | About shows actual `hwdec-current`/`hwdec` decoder and Phase 16; Settings → 播放 shows the requested value with an explanation naming the decoder in use. | `tests/test_extras.py` with stub props. **Device:** real hwdec label pending. |
| F19 | `bitmap.lua` uses `ffi.cast("int", 420)`. | Module test passes; stub checks cdata<int>. |
| F20 | gptokeyb supervisor exponential backoff 0.3→30 s, resets after 10 s stable. | Static test/launcher review. **Device:** not run. |
| F21 | `log()` redacts URL userinfo/query; HTTP header values logged only as present/absent. | `tests/test_extras.py` token/UA not in log. |
| F22 | `build_release.py`: unique build ID (arg/env/UTC timestamp), no overwrite, excludes `samples/` + `run_mpv_probe.sh`, includes fallback/THIRD_PARTY/fonts/licenses. | Build run + payload/zip assertions (`tests/test_extras.py` / release check). |
| F23 | `git init` at project root, `.gitignore` for artifacts/evidence/temp; source/docs/tools tracked. | `git status` + commit; large artifacts left on disk untracked rather than deleted. |
| F24 | Off-device LuaJIT harness, shared `src/ui.lua` list/text primitives and a 116-test suite; README/current docs rewritten. Modern/retro still use two renderers (retro bitmap + modern U primitives) rather than one renderer. | Test runner green (116/116); README updated. |

## UI and UX findings

| ID | Disposition | Verification |
|---|---|---|
| U1 | D-pad `= repeat` for up/down/left/right; analog remains one-shot. | `tests/test_extras.py` parses `tern.gptk`. **Device:** hold-↓ check pending. |
| U2 | Shared `U.list`/`U.buttons` focus bar (opaque yellow `#FFD54A`, dark text `#10181F`) on every modern list and button; see `ui-ux-remediation.md`. | `tests/test_extras.py`; **Device:** visual eyeball pending. |
| U3 | First-run status card `还没有节目源` with `下载推荐源`/`输入链接`/`退出`; A downloads, shows progress and opens `guovin_api`; X remains a shortcut. | `TestU3FirstRunEmptyState`; updated audit tests. |
| U4 | Modern uses the bundled Liberation Sans + Droid Sans Fallback (CJK at 1.2× via `U.text`); no new font; Small=26 / Body=30 / Title=36. | `tests/test_extras.py`; **Device:** measured screenshot pending. |
| U5 | `src/ui.lua` `U.T` RGB tokens; modern drawing has no colour literals; old ASS fallback remapped once. | `tests/test_extras.py`; **Device:** visual pending. |
| U6 | 13 rows × 44 px; names fitted by measured width; detail wraps full name (up to 4 lines) and drops URL. | `tests/test_extras.py` long-name scenario. |
| U7 | Shared scrolling list: sources 13, lines 13, groups 12, log 14, settings per-tab; line picker opens on remembered/current line. | `TestU7ListScrolling`. |
| U8 | 0.3 s connecting card with timeout and B cancel; 1 s buffering card with countdown; reason-aware failover wording; failure card `<name> 暂时无法播放`, `重新连接`/`播放下一个频道`/`返回列表`; `重新连接` retries line 1. | updated audit tests; `tests/test_extras.py`; **Device:** real wording/network timing pending. |
| U9 | Playback ↑↓ zap, ←→ line, X next line, SELECT hints→hints+info→hidden, START back/list menu, A pause; fast-zap 0.5 s coalescing; analog sticks `i/k/j/m` ignored in playback. | updated `TestU9PlaybackControls`; `TestU9AnalogDriftSafety`. |
| U10 | Volume OSD in lower-centre zone x302..722 y628..688; messages share that zone newest-wins; info card top-right. | `tests/test_extras.py` geometry. |
| U11 | Modern simply omits scanlines; splash hidden in modern/mono; retro splash `准备就绪`; auto-dismiss 250 ms. | updated `tests/test_extras.py`. |
| U12 | SELECT opens `全部分组` (content groups with counts, `►` current); row `►` marks last played. | updated `tests/test_extras.py`; F11 tests. |
| U13 | `重新读取当前源`; dynamic decoder help; no duplicated top hints; §6 wording throughout. | updated tests + `ui-ux-remediation.md`. |
| U14 | Retro current tab is underlined, never filled. | Retro bitmap code; not run on hardware. |
| U15 | A toggles on/off settings rows as well as LEFT/RIGHT. | `settings_key` and updated extra tests. |
| U16 | B keeps the add-source text as a draft; reopen restores it. | `tests/test_extras.py`. |
| U17 | `[Geo-blocked]`/`[Not 24/7]` shown as `限地区`/`非全天` values, stripped from names. | `tests/test_extras.py`. |

## Cross-cutting

- **`UI-UX.md` design spec:** now implemented as a separate revision (palette, `src/ui.lua` shared primitives, 13-row channels, tabbed settings, fast zapping, wording, retro changes); see [ui-ux-remediation.md](ui-ux-remediation.md). `ui-ux-mockups/` remain references, not device screenshots.
- **PortMaster compatibility** was not attempted: it is explicitly conditional on publishing through PortMaster and needs device work (640×480, portable paths, control.txt, packaging).
- **Evidence:** `tests/baseline_results.txt` records 4 passed / 55 failed / 5 errors for the original code under the 64-test audit suite, versus 64/64 now; the full UI-UX suite is 116/116.
- **Not verified on hardware:** all audio/video timing, real Wi-Fi-off, hardware decode label, gptokeyb repeat feel, focus/contrast and Small-text readability on the actual panel, fast-zap feel and HDMI margins. See README and UI-UX §9.
