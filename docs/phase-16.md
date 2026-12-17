# Tern TV — Phase 16: audit remediation (2026-12-17)

**Status: implementation complete off-device.** This pass works through the external audit in [AUDIT.md](../AUDIT.md). Every finding has a code/doc disposition in [audit-remediation.md](audit-remediation.md); items that need the NGP45HT or a wider legal/release review are called out there rather than claimed as device-verified.

## What changed

### Reliability and data

- **F1** cache identity uses real `mtime` + `size`; `CACHE_VERSION=2`; all three source extensions are listed.
- **F2** `end-file` EOF triggers one same-line reconnect and then failover; `paused-for-cache` shows `缓冲中…` and switches line after 12 s; the launcher sets `--network-timeout=15`.
- **F3** `cleanText` never reads past a truncated UTF-8 sequence; playlist load/parse are wrapped in `pcall` with an empty-list error state; `fallback.conf` (`q quit`) plus `--input-conf` gives a way out if Lua dies at load time.
- **F4** add-source downloads and the eight-source updater use `mp.command_native_async`/`subprocess`; add-source validates before accepting; update polls an appended progress file, reports `正在下载 i/8 name`, and B writes the cancel file / reports `正在取消更新…`.
- **F5/F6** `start-file` records `playlist_entry_id`; stale `file-loaded`, `playback-restart` and `end-file` events are ignored; all opened/ready work moved to `playback-restart`; stopping polls `idle-active`.
- **F7/F8** Y/X feedback goes through `show_play_message`; playback freezes the row order used by L1/R1; Y favourites `state.playRow`.
- **F9** sources list `.m3u/.m3u8/.txt`; local and downloaded sources are parsed and rejected if empty/HTML; curl and wget exit statuses are both enforced by the updater.
- **F10** settings, goodlines, resume, cache, favourites and recents write via `.tmp` + rename; tern.log is trimmed at startup to a bounded tail; volume saves 2 s after the last change.
- **F11** resume keeps URL first for compatibility, then `key=` and `group=`; it falls back to key+group and then key when addresses or groups change.
- **F12** launcher adds `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0` (device soak still to repeat).
- **F13** playlist URLs are restricted to streaming schemes (`http(s), rtmp(s/t/e), rtsp(s), rtp, udp, srt, mms(h/t)`); `file/av/edl/...` never reach mpv.
- **F14** `THIRD_PARTY.md` covers modified gptokeyb, the mpv/FFmpeg bundle build/patches, fonts and source availability; it ships in the release.
- **F15** hidden-group values use backslash escaping for `|` and `\\`, while old unescaped settings still parse.
- **F16/F17** channel mode merges all same-key lines even when non-adjacent; per-line mode keeps one row per line but plays a logical merged row so failover still works.
- **F18** About/Playback Settings read the actual `hwdec`/`hwdec-current` state and show the running decoder, phase and restart-needed status.
- **F19** bitmap `open()` passes `ffi.cast("int", 420)`.
- **F20** launcher gptokeyb supervisor backs off 0.3 s → 30 s, resetting after 10 s of stable uptime.
- **F21** logs redact URL queries/userinfo, and HTTP header values are logged only as present/absent.
- **F22** release builder uses a unique timestamp/env build ID, refuses to overwrite an existing zip and excludes `gate3a-mpv/samples` and `run_mpv_probe.sh`; probe/test video no longer ships.
- **F23** a local git repository and `.gitignore` track source/docs/tools; large artifacts stay on disk but untracked.

### UI/UX

- **U1** `tern.gptk` adds `= repeat` for D-pad up/down/left/right; analog stick stays one-shot.
- **U2** every modern list and button uses one shared opaque yellow focus bar (`#FFD54A`) with dark text (`#10181F`), replacing low-contrast text-only selection. Colours follow the modern token table in `UI-UX.md`.
- **U3** empty state says `还没有节目源` with only `A 下载推荐源   X 添加链接`; A starts the updater and loads the first downloaded source; X opens the add dialog.
- **U4** modern ASS/overlays use bundled **Noto Sans SC** for Latin and Chinese; the smallest info/hint/footer/detail sizes were raised and the playback strip shortened to fit.
- **U5** modern colours are defined as RGB in `MODERN` and converted at output; the historical reversed literals are remapped once (soft-red errors, light-blue accent, yellow warnings, dark slate keys, slate empty blocks, cyan focus).
- **U6** list names are cut by measured width; the detail panel wraps the full name across up to three lines and no longer shows a truncated URL.
- **U7** source and line lists keep a `top` window and auto-scroll/paginate; the line picker opens on the playing/remembered line and is centred on it.
- **U8** connecting text includes the timeout and `按 B 取消`; failover messages distinguish timeout/error/EOF/stall; the failure dialog has `重试`, `下一个频道`, `返回`, with `重试` focused by default and a reason in the title text.
- **U9** playback: ↑/↓ zap, ←/→ switch lines (X kept as next-line compatibility), SELECT cycles hints → info → off, START returns to the list (START opens the menu on the list). Analog stick keys (`i/k/j/m`) work like arrows outside playback only, so drift cannot zap or open the info card.
- **U10** modern volume OSD moved from top-right to bottom-centre, clear of the info card/banner.
- **U11** modern settings show scanlines/splash as `仅复古主题` and ignore changes; retro splash says `准备就绪` and the default auto-dismiss delay is 250 ms.
- **U12** SELECT on the list opens a scrolling group picker; the last-played channel gets a `●` badge.
- **U13** menu label is `重新读取当前源`; hwdec value reflects actual decoder (`开(已启用)`/`开(需重启)`/`关(需重启)`); modern Playback Settings includes the restart note; duplicate top hints were removed from modern modals.

## Verification

See [audit-remediation.md](audit-remediation.md) for the per-finding evidence table. Off-device suite:

- `tests/test_audit.py`: **58/58 pass** (real `src/*.lua` under LuaJIT with an mpv stub).
- `tests/test_modules.py`: **18/18 pass** (parser, cache, library grouping, bitmap FFI).
- `tests/test_extras.py`: **19/19 pass** (F9/F12/F14/F15/F18/F20/F21/F22, U1/U2/U4/U5/U6/U8/U9/U10/U11/U12/U13).
- Combined: **95/95 pass** via `tests/run_tests.py`.
- `tests/run_baseline.py`: the same audit suite against the original `src/` snapshot fails 47 tests and errors 5 — the tests exercise the reported regressions, not current behaviour.
- No device run was performed in this pass. The audit's four device checks remain listed in the README and are not marked verified here.

## Known limits / deferred

- F24: `tv.lua` still renders modern and retro layouts in separate branches (though shared focus/chrome helpers were added). The full single-render refactor is deferred; off-device tests and this README remove two parts of that finding.
- `UI-UX.md` is a separate, wider design spec. Its modern token palette, yellow focus bar, and separate analog-stick keys were adopted here; its larger redesign (four settings tabs instead of one list, fast-zapping coalescing, row-count/layout changes and a full wording pass) is **not fully built**. The audit's U1–U13 requirements are addressed, but the mockups should not be treated as implemented screenshots.
- PortMaster packaging (port.json, 640×480 layout, portable paths, control.txt) is a separate wider-release track and was not attempted.
- Legal review of streaming-list rights in F14 is the maintainer's decision; `THIRD_PARTY.md` is a factual notice, not legal advice.
- F12's buffer-size soak and F2's real Wi-Fi-off behaviour are still device checks.
