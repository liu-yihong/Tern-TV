# Tern TV — Phase 16: audit remediation (2026-12-17)

**Status: implementation complete; device pass recorded 2026-12-17.** This pass works through the external audit in [AUDIT.md](../reports/AUDIT.md). Every finding has a code/doc disposition in [audit-remediation.md](audit-remediation.md); items that need the NGP45HT or a wider legal/release review are called out there rather than claimed as device-verified. The UI/UX follow-up was implemented in full ([ui-ux-remediation.md](ui-ux-remediation.md)) and exercised on the NGP45HT ([device-uiux-20261217.md](device-uiux-20261217.md)). The second audit of that build is tracked in [audit2-remediation.md](audit2-remediation.md).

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
- **F12** launcher adds `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0`; the 10-minute 1080p hardware soak on 2026-12-17 showed the same PID, no errors/failover, RSS +5.0 MB, 66.5% of one core and 58.5–60.2 °C (device report §5; a longer soak is still optional).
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

The audit-pass UI was superseded by the full `UI-UX.md` implementation. See [ui-ux-remediation.md](ui-ux-remediation.md) for the screen-by-screen record: `src/ui.lua` shared primitives/tokens, 13-row channel list and side panel, all-groups picker, 7-row playback info, lower-centre volume/message zone, 0.3 s connecting and 1 s buffering cards, three-button failure card, first-run buttons, 4-tab settings, fast zapping, new wording, and retro underline/colour changes. `[Geo-blocked]`/`[Not 24/7]` are shown as `限地区`/`非全天`; B keeps add-source drafts; A toggles on/off settings rows.

## Verification

See [audit-remediation.md](audit-remediation.md) for the per-finding evidence table. Off-device suite:

At the end of Phase 16 (the UI/UX revision added further changes and tests; current totals are in the [README](../README.md#verification)):
- `tests/test_audit.py`: **64/64 pass** after updating to the revised UI/UX controls and wording.
- `tests/test_modules.py`: **18/18 pass** (parser, cache, library grouping, bitmap FFI).
- `tests/test_extras.py`: **36/36 pass** (fonts/palette/tabbed settings/analog safety/drafts/empty wording/retro overlays/etc.).
- Combined: **119/118 pass** via `tests/run_tests.py`.
- `tests/run_baseline.py`: the 64-test audit suite against the original `src/` snapshots now kept in `tests/baseline/` gives 4 passed / 55 failed / 5 errors — the tests exercise the reported regressions, not current behaviour.
- Device pass 2026-12-17 (plus follow-up): see [device-uiux-20261217.md](device-uiux-20261217.md). The UI/UX screens, playback/failure/first-run/settings flows, retro amber, the updated p4b/p11 regressions, the 10-min soak, malformed-playlist/START fallback and virtual-pad probes were exercised; the user's physical pass covered the real controller, readability/margins, first-time button map and Wi-Fi-off stall.

## Known limits / deferred

- F24: `tv.lua` still renders modern and retro layouts in separate branches (though shared focus/chrome helpers were added). The full single-render refactor is deferred; off-device tests and this README remove two parts of that finding.
- `UI-UX.md` was implemented in the follow-up UI/UX revision: shared `src/ui.lua` primitives, 13-row channel list/side panel, 4-tab settings, fast zapping, connecting/buffering/failure cards and new wording. See [ui-ux-remediation.md](ui-ux-remediation.md); mockups are references, not device screenshots.
- PortMaster packaging (port.json, 640×480 layout, portable paths, control.txt) is a separate wider-release track and was not attempted.
- Legal review of streaming-list rights in F14 is the maintainer's decision; `THIRD_PARTY.md` is a factual notice, not legal advice.
- F12's 10-minute buffer soak and F2's real Wi-Fi-off behaviour were covered by the 2026-12-17 device pass ([device-uiux-20261217.md](device-uiux-20261217.md) §4–§5; the Wi-Fi-off evidence is the user's physical test). A longer F12 soak remains optional, and first-run cancel/partial-failure variants were not re-run on hardware. The licence-text gaps in `THIRD_PARTY.md` §2.6 (MPP, libdrm, libdisplay-info, per-library runtime texts, and the modified gptokeyb vendor source) remain open before wider publication — AUDIT-2 N16.
