# Tern TV

Tern TV is a **standalone TV app for the XIFAN NGP45HT** (RK3562 / EmuELEC 4.7 / 1024×768).
It puts the channel list, settings and playback UI inside **one long-lived mpv process** — stock mpv 0.34 hosts a Lua UI — so there is no screen handoff and no player restart when zapping.

**Status: AUDIT-2 remediation + follow-ups + mascot + uiux13 — `tern-tv-beta-20261218-uiux13` (2026-12-18).** The second external audit ([AUDIT-2.md](AUDIT-2.md)) is worked through in [docs/audit2-remediation.md](docs/audit2-remediation.md) (`uiux6`): **N1–N7, N9–N15 and UX1–UX12 are fixed and verified off-device; N8 is partial** (the `tv.lua` module split is deferred) and **N16 remains an open third-party licence gap**. `uiux7` fixed the settings-tab underline and stop-log wording and added the configurable staged splash. `uiux8` adopted the [mascot art](mascot/README.md). `uiux9` corrected the retro header logo, passed the 2 h 10 min soak acceptance and added START 上一台 + 睡眠定时. **`uiux10` adds clock + battery in the list header and the opt-in 维护 → 自动更新节目源 background updater; `uiux11` adds line check (测线), English/pinyin search, volume levelling and listen-only mode (EPG deferred)** ([docs/uiux10-features.md](docs/uiux10-features.md)). `uiux12` added the old-LuaJIT JIT workaround; **`uiux13` rebuilds the hardware `gate3a-mpv` bundle with LuaJIT 2.1 tip (`2.1.1795877850`)** — no feature changes. **195 off-device tests pass.** Device evidence: `uiux5` → [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md), `uiux6` → [docs/audit2-remediation.md](docs/audit2-remediation.md#device-checks-audit-2), `uiux7` → [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md), `uiux8` → [docs/mascot-adoption.md](docs/mascot-adoption.md), `uiux9` → [docs/uiux9-features.md](docs/uiux9-features.md), `uiux10` → [docs/uiux10-features.md](docs/uiux10-features.md), `uiux11` → [docs/uiux11-features.md](docs/uiux11-features.md), `uiux12` (stability fix) → [docs/uiux12-fixes.md](docs/uiux12-fixes.md), `uiux13` (LuaJIT 2.1 rebuild) → [docs/uiux13-luajit-rebuild.md](docs/uiux13-luajit-rebuild.md). Hardware decode remains opt-in and default OFF; the stock `/usr/bin/mpv --hwdec=no` route stays the safe fallback.

## What changed in the AUDIT-2 pass

- **Playback:** stable-playback line-memory reset so a long evening does not end in a false can't-play screen (N1); a 60 s waiting card for single-line channels, extended while the cache still grows (N4); a 0.4 s quiet window for zapping so a held D-pad opens one stream, not one every 0.5 s (N5); info-only SELECT now cycles to both then hidden (N10); the info card is shorter and shows `-` until the codec is known (N12); an opaque panel behind the playback hint bar (N3); short codec names `H.264` / `AAC` (UX2); the old channel's picture is covered while connecting (UX3); `B 返回列表` wording on connecting/buffering cards (UX12).
- **Channels, sources and UI:** one row per (group, channel) pair, with every line of the channel available for failover — `guovin_full` 体育频道 is back to 17 channels (N2); group counts show channels, not streams (N9); source-list counts come from the cache header without parsing on the UI thread and show `—` until a source has been opened (N6); humanised group labels with a resolution tag (UX9); `显示中`/`已隐藏` hidden-group list with hidden rows last (UX10); hint bars that no longer drop items (UX1); retro first-run / empty lists and shared hint content (UX5, UX6); content-sized cards (UX8); About rewritten for viewers (UX7); add-source 26 px chips and 84 px key column (UX11).
- **Reliability and cost:** fsync before rename for every state file (N7 — `/storage/roms` is exfat, no journal); one append handle for `tern.log` and no rewriting of unchanged goodlines/resume/recents (N13); retro frames reuse one pair of bitmap buffers (N11); both glyph atlases regenerated so no UI character falls back to a different font (UX4).
- **Engineering and docs:** old pre-redesign ASS screens, dead helpers and the old playback-settings page removed; a retro renderer failure now falls back to the modern renderer (N8, partial — module split still deferred); `requirements-dev.txt` (`lupa==2.9`), pre-audit snapshots in `tests/baseline/`, a clean-clone-capable `tests/run_baseline.py` and a GitHub Actions test workflow (N14); stale status text fixed in code, README and docs (N15); [CHANGELOG.md](CHANGELOG.md) added. N16 is unchanged and open — see [Third-party licence gaps](#third-party-licence-gaps-n16-open).

The per-finding evidence, what was and was not tested, and the open device checks are in [docs/audit2-remediation.md](docs/audit2-remediation.md); the three follow-up fixes (underline, stop-log wording, splash) are in [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md); the mascot adoption (art rules, placements, renderer, tests and device evidence) is in [docs/mascot-adoption.md](docs/mascot-adoption.md).

## What changed in uiux13 — `gate3a-mpv` rebuilt with LuaJIT 2.1 tip (2026-12-18)

- **Real fix for the uiux12 incident cause:** the hardware-decode bundle `gate3a-mpv` is rebuilt from source with pinned LuaJIT v2.1 tip (`b82d612…`, `LuaJIT 2.1.1795877850`) instead of Ubuntu's apt LuaJIT 2.1.0-beta3. The ARM64 LDP/STP JIT fixes (PR #1075) are in this tip; the version-gated uiux12 render-JIT workaround stays in code but is dormant (`jit.version` no longer matches), so the JIT is fully on.
- New bundle artifact: `gate3a-mpv.tar.gz` sha256 `7e4fb6b8…` (29,332,733 B, 106 files); `libluajit-5.1.so.2` sha `4a682d03…`, 552,504 B (was `1d512ebc…`, 514,712 B). All other pins/build flags are unchanged; the bundle is still SDL2-stripped. New evidence: `luajit_probe.txt` (`jit=LuaJIT 2.1.1795877850`, arch=arm64, on=true), `luajit_ldd.txt`, `luajit_pkgconfig.txt`, `luajit_bundle_sha256.txt`, `luajit_probe_mpv.log`, and `licenses/LuaJIT-COPYRIGHT.txt` (MIT). Workflow/scripts: `gate1b_build_luajit.sh`, `gate1b_verify_luajit.sh`, `gate1b_luajit_probe.lua`, `gate3a_make_bundle.sh`; the Gate 1b workflow now derives and uploads both bundles.
- **Verification:** 195/195 tests (unchanged), clean-copy 195/195; shellcheck + actionlint clean. On the TV (amber, guovin_full, `hwdec=1`): installed bundle reports `LuaJIT 2.1.1795877850`; launch `mode=hw … rkmpp-copy`, startup 230 ms / render 40 ms, **no** `JIT disabled` line; play 河南卫视 1080p (`Using hardware decoding (rkmpp-copy).`, `VO: [sdl] 1920x1080 yuv420p`); stop-to-list 50 ms; three more play/stop cycles 530–600 ms load / 50–60 ms stop with 0 bitmap failures; 6-minute soak: 12 samples over 331 s, temp 57.3–60.2 °C, RSS 232.8→239.8 MB, ≈50.0% of one core, 0 errors. Details [docs/uiux13-luajit-rebuild.md](docs/uiux13-luajit-rebuild.md), evidence `verification/uiux13-luajit-20261218/INDEX.md`. No feature changes; EPG/N16 remain as before (LuaJIT MIT text now shipped).

## What changed in uiux12 — stability fix (2026-12-18)

- **User report:** after quitting amber playback, UI looked mixed amber/modern and the app restarted. Log: `bitmap list render failed: tv.lua:2167: attempt to perform arithmetic on local 'y' (a string value)` inside `draw_play_stats`, where `y` is a numeric literal; then launcher `mpv exit rc=139` → automatic hardware→stock fallback (the 'restart').
- **Root cause:** device is aarch64; stock mpv embeds **LuaJIT 2.1.2**, gate3a hardware mpv 0.42 embeds old **LuaJIT 2.1.0-beta3**. The impossible local type is the signature of ARM64 LuaJIT JIT miscompiles (LuaJIT PR #1075 / Kong ARM64 report). Intermittent; exact sequence did not reproduce in ~10 fresh attempts.
- **Fix:** on old ARM64 LuaJIT only, `jit.off(f, true)` for tv.lua render entry points (bitmap list/modal/splash, play stats/overlay, modern overlays, render) while Canvas loops stay JIT; startup 200 ms / render 40 ms and stop-to-list 110–230 ms (vs 50 ms full JIT). Stock 2.1.2 untouched (190 ms / 40 ms). Clear `state.stats`/`statsData` in stop_playback/finish_stop. On any remaining bitmap failure remove both ASS + bitmap overlays, clear overlay state, flush JIT, log xpcall traceback, then fall back modern (no mixed frame).
- **Tests:** 195/195 (192 + 3 `tests/test_uiux12_fixes.py`: simulated old ARM64 JIT logs workaround, 2.1.2 untouched, state reset after both/info stop); clean-copy 195/195. Details [docs/uiux12-fixes.md](docs/uiux12-fixes.md), evidence `verification/uiux12-fix-20261218/INDEX.md`.

## What changed in uiux11 (2026-12-18)

- **Line check (测线):** in a channel's line picker press **Y 测线**. Sequential async curl probes (64 KiB range, connect timeout 4 s, max-time 8 s, `time_starttransfer`) show `线路 2 · 0.1 秒` or `线路 3 · 超时` in the picker, with progress and cancel on close. Latencies persist by URL in `line_times.txt` for 7 days; the fastest healthy line is the initial choice only when no remembered goodline exists. Scope is the current channel's lines (no whole-group sweep).
- **Search — English + pinyin:** `START → 搜索频道` (new 6th menu item) opens a 5×10 keyboard + live result count, then a results list (`A` play, `B` back). `src/pinyin.lua` + `src/pinyin_data.lua` (26,704 chars from pypinyin 0.55.0) implement the pinyin-match model: full pinyin (`chongqing`), initials (`cq`, `hnws`), mixed/partial final syllable (`chongq`), all polyphone readings (`chongqing` and `zhongqing`), direct ASCII (`cctv5`), punctuation/space-insensitive queries, boundary-only matches. Both modern and retro screens; hidden groups stay hidden; selecting a result switches its tab. No Chinese IME; phrase-level pinyin disambiguation is intentionally not used.
- **Volume levelling:** new play row 音量均衡 (default 关). Sets mpv `af` to `dynaudnorm` or clears it; applied at startup/next playback. `volume_level=0|1`.
- **Listen-only mode:** new play row 只听模式 (default 关). While playing sets `vid=no` and writes backlight brightness 0 (saving the original, 204 on the device); B stop / fail / shutdown restore brightness and `vid=auto`. `listen_only=0|1`; `TERN_BACKLIGHT_PATH` for tests. Force-kill while screen off may keep brightness 0 until next start.
- **Verification:** **192/192 tests** (182 uiux10 + 10 `tests/test_uiux11_features.py`: pinyin matcher + search flows modern/retro, line check timing/persist/fastest/restart/retro, volume_level af on/off, listen-only vid/backlight restore/off default), clean-copy 192/192, glyphs regenerated (unifont/fusion 924, fallback 6638, `--check` 538 chars). pypinyin data MIT in `assets/licenses/pypinyin-MIT.txt` / THIRD_PARTY §4. Device evidence: `verification/uiux11-features-20261218/INDEX.md` (shots 140–146 + log): pinyin `cq` results, line check 重庆卫视 0.8/0.1 秒 + 3 超时, volume_level=on, listen-only brightness 204→0→204. EPG deferred.

## What changed in uiux10 — quick wins (2026-12-18)

- **Clock + battery in the list header:** both modern and retro headers now show a right-hand cluster such as `第 1 / 36 组  01:24  100% 充电`. Clock is `os.date("%H:%M")`; capacity comes from `/sys/class/power_supply/battery/capacity` and 充电 from battery/AC status being `Charging`; a missing battery path leaves the clock alone. 10 s cache; 30 s list repaint (skipped in playback/splash/modals); source title fit becomes dynamic so the cluster cannot overlap it. Path overrides for tests: `TERN_BATTERY_CAPACITY_PATH`, `TERN_BATTERY_STATUS_PATH`, `TERN_AC_STATUS_PATH`.
- **自动更新节目源 (opt-in):** new 4th row in 设置 → 维护, default 关, `auto_update=0|1`. When on, starts at 1.5 s after launch (or immediately when toggled on if due), using a headless async `update_sources.sh` with distinct `.auto_update_progress/.auto_update_cancel` files (no source picker, never collides with manual Y 全部更新). Successful `OK <current source>` reloads the current source preserving the tab; if playback is active the reload is deferred to `finish_stop`. `SUMMARY ok=N fail=M` is logged, OK>0 writes `.auto_update_last` for a 6 h throttle; failures write no stamp and keep old files. Toast `节目源已自动更新` when the list is showing; reset defaults sets 0.
- **Verification:** **182/182 tests** (175 uiux9 + 7 `tests/test_uiux10_features.py`: 3 clock/battery — modern+charging+30 s refresh, retro, missing battery; 4 auto-update — off default, settings toggle starts updater, startup reload + 6 h stamp skip restart, deferred reload during playback). Glyphs regenerated: unifont/fusion 902, fallback 6660, `--check` 513 chars. Device: `verification/uiux10-quickwins-20261218/INDEX.md` — amber/modern header shots 130/133, settings row 131, on state 132; real device auto update `ok=8 fail=0` in ~5 s then reloaded guovin_api; TV sources backed up/restored and state restored to amber/CCTV-4.

## What changed in uiux9 (2026-12-18)

- **Retro corner logo size (user feedback):** the retro canvas doubles every pixel, so uiux8's `sleek ×2` in the list header was 4× screen pixels and looked twice as large as the modern header. **uiux9 uses `sleek ×1` for the retro header (46×32 screen px, same as modern ×2)** and restores the original 52 px header: tabs y29, underline 46–47, divider 49, panels y52, rows y57, details y58. The uiux8 59 px header/tab shift is reverted; no overlap, full 15 rows. Tested in `tests/test_mascot.py` (≤24×16 virtual px).
- **Soak acceptance — PASS:** NGP45HT, mono theme, `guovin_api`, CCTV-4 line 1/5, rkmpp-copy, 2 h 10 min / 131 samples. Seven 12 s default-route outages (unreachable next hop, then restored) at +5/25/45/65/85/105/125 min were all recovered **same line 1**: 7× `end-file reason=eof error=none` → `eof reconnect same line 1` → `playback-restart`, each followed by `stable playback 30s; line-try memory reset to line 1`. One mpv PID throughout; RSS 173.2–213.4 MB; temp 57.3–60.2 °C; no fail screen. This closes the N1 two-hour device check. Raw CSV/log: `verification/uiux9-mascot-soak-20261218/`.
- **Previous channel — `START 上一台`:** START in playback now toggles to the previous channel (B still stops). Because the 7-item hint bar is already full, the new chip sits top-centre at x432–592, y30–76 (between banner and info card), shown when hints are on and a previous channel exists; text `START 上一台`. `state.lastRow` + `state.prevPlay={key,group}`; `play_row` remembers the channel being left; line switch/failover/reconnect call `play_line` directly and do not overwrite it. Matches by key and group; no previous → `没有上一台`; different group after a tab change → `上一台不在当前分组`.
- **Sleep timer — `设置 → 播放 → 睡眠定时`:** off / 15 / 30 / 60 / 90 / 120 分钟 (`sleep_timer`, default 0). Viewing-session length: armed when playback starts from a non-playing state, **not reset by zapping or line switches**; at expiry it stops playback and shows `睡眠定时已到，已停止播放`; B stop ends the session and the next play arms the full interval again. Reset defaults sets 0. The settings message is `睡眠定时: 15 分钟（开始播放后计时）`.
- **Verification:** **175/175 tests**: 168 prior + 6 new `tests/test_uiux9_features.py` (previous toggle/chip, line switch, B stop; sleep row cycling, 900 s stop + zapping not resetting, off by default) + 1 mascot regression (retro logo sleek ×1). Glyph atlases regenerated for the new strings: unifont/fusion 901 entries, fallback 6661, `--check` passes 511 UI-source chars. Device evidence: `verification/uiux9-mascot-soak-20261218/INDEX.md`.


## What changed in the mascot pass (`uiux8`)

- **[mascot/](mascot/README.md) art adopted:** `src/mascot.lua` is the runtime copy of the sprite rows/timelines/palettes plus ASS-vector and retro-bitmap renderers; `src/bitmap.lua` gained `Canvas:fill_hex`. Integer scaling only; outline in modern/amber/green/mono (never DOS 386); `_dim` palette for the side-panel glide; **no mascot over playing video** — the connecting loader is the only playback use.
- **Placements:** list header `sleek` ×2 (retro header 52 → 59 virtual px so it clears the tabs; panels shift to y59 and rows to y64); side-panel `glide_up` dim ×4 when content leaves room; splash `idle_sleek` ×4/×5; About `idle_sleek` ×4 with a 0.16 s idle ticker; connecting `loader` ×3 animated at 10 fps on the grown 620×212 card; first-run `perch_cute` ×4; empty 收藏/最近 `idle_cute` ×4. Green/DOS386/mono dim palettes are derived at runtime (62 % toward background, no outline).
- **Brand assets:** `deploy/tern-tv.png` is now `mascot/tern-tv.png`; `deploy/icons/tern-tv-icon-{64,128,256,512}.png` are shipped under `ports/tern-tv/icons/`; `deploy/make_icon.py` copies them from `mascot/` instead of drawing the old placeholder.
- **Tests/evidence:** 8 new `tests/test_mascot.py` tests (168 total). Device: `verification/mascot-device-20261218/INDEX.md` — shots 100–112 and loader frames 11/12/modern_connect_07. The first device attempt showed the retro header mascot overlapping `♦收藏` (shot 101); the taller header fixed it (102).

## Earlier changes (Phase 16 and the UI/UX revision, 2026-12-17)

- Playlist caches compare mtime **and** size; malformed UTF-8 and parse errors no longer lock the UI. Live streams recover from EOF (one same-line reconnect, then failover) and stall (`网络较慢，正在缓冲`, a countdown card, then a line switch — now 60 s when there is no other line to try, N4).
- Network downloads for adding/updating sources run through mpv subprocesses with progress and cancel; state files are written atomically (now fsynced, N7), volume is debounced and `tern.log` is trimmed.
- Event identity uses `playlist_entry_id`; `playback-restart` is the first-frame signal; stale events can no longer touch a new channel.
- Modern UI follows [UI-UX.md](UI-UX.md): one shared `src/ui.lua` layout component, one deliberate RGB palette, a yellow focus bar with dark text, mixed Liberation Sans + Droid Sans Fallback (CJK at 1.2×), 13 rows of 44 px, scrolling lists, 4-tab settings, 0.3 s connecting / 1 s buffering cards, fast zapping and the revised wording. Retro bitmap themes keep their own renderer and shared palettes.
- Hardware decode is opt-in (`设置 → 播放 → 硬件解码（实验）`, default OFF) via the bundled `gate3a-mpv` (rkmpp-copy) and requires a restart; Gate 0–4 passed on 2026-12-17 ([docs/hardware-decode-gate4.md](docs/hardware-decode-gate4.md)). Stock mpv 0.34 stays the default and the automatic fallback.
- The off-device harness had **118 tests at the end of that pass**; AUDIT-2 adds 34 (152), uiux7 adds 8 (160), uiux8 adds 8 (168), uiux9 adds 7 (175) uiux10 adds 7 (182) uiux11 adds 10 (192), uiux12 adds 3 (195) and uiux13 adds none (195 today). Device pass: [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md) (2026-12-17, on `uiux5`).

## Folders

| Path | Contents |
|---|---|
| `AUDIT-2.md` | Second external audit (2026-12-18) of the `uiux5` build: N1–N16 code findings, UX1–UX12 UI/UX findings, suggested fixes and device checks. |
| `AUDIT.md`, `UI-UX.md` | First audit report and the UI/UX design spec (the earlier inputs). |
| `CHANGELOG.md` | Change history by pass/release. |
| `docs/audit2-remediation.md` | Finding-by-finding AUDIT-2 disposition (N1–N16, UX1–UX12), verification and open device checks. |
| `docs/followup-20261218-uiux7.md` | Follow-up fixes for uiux7: settings-tab underline clearance, clarified stop log, configurable splash with loading detail; verification and device evidence. |
| `docs/mascot-adoption.md` | Mascot art adoption (uiux8; uiux9 retro ×1 correction): art rules, runtime renderer, placements, tests and device evidence. |
| `docs/uiux9-features.md` | uiux9: retro logo size fix, 2 h 10 min soak acceptance, previous channel, sleep timer. |
| `docs/uiux10-features.md` | uiux10: clock/battery list-header display, opt-in automatic source update, tests and device evidence. |
| `docs/uiux11-features.md` | uiux11: line check, English/pinyin search, volume levelling, listen-only mode; tests and device evidence. |
| `docs/uiux12-fixes.md` | uiux12: amber playback-exit error investigation (ARM64 old-LuaJIT miscompile), JIT-off render workaround, state cleanup, fallback cleanup. |
| `docs/uiux13-luajit-rebuild.md` | uiux13: `gate3a-mpv` rebuilt against LuaJIT 2.1 tip (`2.1.1795877850`), new bundle evidence, device validation. |
| `mascot/` | Supplied mascot art package: source rows/palettes, sprite sheets, GIFs, icon set and EmulationStation image. |
| `deploy/icons/` | Mascot app icons 64/128/256/512 shipped under `ports/tern-tv/icons/`. |
| `docs/audit-remediation.md` | First-audit finding-by-finding disposition, verification and device evidence. |
| `docs/ui-ux-remediation.md` | How the UI/UX revision maps to `UI-UX.md` (controls, screens, wording, retro changes, checks). |
| `docs/device-uiux-20261217.md` | NGP45HT device pass over the UI/UX build: screenshots index, found/fixed bugs, regression results, remaining checks. |
| `docs/phase-16.md` | What changed for first-audit remediation and how it was verified off-device. |
| `docs/architecture.md` | The historical Phase 0 design record (single-process mpv, Lua UI); see README for the current state. |
| `src/` | Tern TV Lua source (`tv.lua`, `data.lua`, `library.lua`, `ui.lua`, `bitmap.lua`, glyph atlases). |
| `deploy/` | Launcher, fallback input bindings, gamepad map, updater, install notes and port image. |
| `tests/` | Off-device LuaJIT harness: 64 audit tests, 36 UI/UX & extra tests, 18 module tests, 34 AUDIT-2 tests (`test_audit2.py` 12 + `test_audit2_low.py` 22), 8 follow-up tests (`test_audit3.py`), 9 mascot tests (`test_mascot.py`), 6 uiux9 feature tests (`test_uiux9_features.py`) 7 uiux10 quick-win tests (`test_uiux10_features.py`) 10 uiux11 feature tests (`test_uiux11_features.py`) and 3 uiux12 stability tests (`test_uiux12_fixes.py`); baseline comparison. |
| `tests/baseline/` | Four immutable pre-audit snapshots (`tv/data/library/bitmap.orig.lua`) with provenance and SHA-256, used by `run_baseline.py`. |
| `requirements-dev.txt` | The one test dependency (`lupa==2.9`, which bundles LuaJIT 2.1). |
| `.github/workflows/tests.yml` | GitHub Actions: runs the test suite and the baseline check on every push, pull request and manual dispatch. |
| `assets/` | Bundled fonts (Liberation Sans + Droid Sans Fallback for modern; Unifont/Fusion Pixel for retro), patched gptokeyb, licence texts. |
| `tools/` | Release builder (unique build IDs, excludes test probes/samples) and dev deploy helper. |
| `THIRD_PARTY.md` | Third-party notices, modifications and source availability (see §2.6 gaps — N16). |
| `verification/` | Device evidence from earlier phases (retained; untracked large captures). |
| `spike/` | Probe scripts from Phase 0, atlas generator and device regression helpers. |

## Current facts

- The display is 1024×768 over KMSDRM; the app runs as root; `/` is read-only squashfs and `/storage` is writable. `/storage/roms` is exfat (confirmed by `mount` on the device; no journal).
- Stock mpv 0.34.0 (LuaJIT, libass, SDL VO) remains the default; hardware decode via the bundled `gate3a-mpv` (rkmpp-copy) is opt-in and requires a restart. Gate 0–4 passed earlier; the uiux13 hardware bundle embeds LuaJIT 2.1 tip (`2.1.1795877850`, rebuilt 2026-12-18); see `docs/hardware-decode-gate4.md` and `docs/uiux13-luajit-rebuild.md`.
- `设置 → 播放 → 硬件解码（实验）` is default OFF (explanation below the list names the decoder in use). The launcher reads `hwdec=1` at startup and automatically falls back to stock mpv if the bundle is missing or exits non-zero.
- Tern TV reads `/storage/roms/TV/*.m3u`, `*.m3u8` and `*.txt`. The updater manages its eight remote sources; `更新` is asynchronous and can be cancelled.
- Launcher: `--network-timeout=15`, `--input-conf=fallback.conf` (`q quit` for a dead Lua UI), 15–30 s gptokeyb restart back-off, D-pad key repeat, and separate analog-stick keys (`i/k/j/m`, one-shot and ignored during playback so drift cannot change channel).
- Fonts: modern draws Latin in Liberation Sans and Chinese in Droid Sans Fallback at 1.2× via `src/ui.lua` (no new font file); retro themes use Unifont / Fusion Pixel via the bitmap renderer (atlases regenerated for all UI strings, UX4).
- App/build identity: `Tern TV 2026.12.18 (uiux13)` in About and the startup log; release build `tern-tv-beta-20261218-uiux13`. Hardware bundle: `gate3a-mpv` rebuilt with LuaJIT 2.1.1795877850.

## Verification

Off-device, from the repository root (a clean clone needs only the one dev dependency):

```sh
python -m pip install -r requirements-dev.txt
python tests/run_tests.py          # 195 tests
python tests/run_baseline.py       # 64 audit tests vs the pre-audit snapshots: 4 pass / 55 fail / 5 errors
```

- `tests/run_tests.py` — **195 / 195 pass** (uiux13 unchanged from uiux12): 64 audit + 36 UI/UX & extras + 18 modules + 12 AUDIT-2 + 22 AUDIT-2 low/UX + 8 follow-up + 9 mascot + 6 uiux9 features + 7 uiux10 quick wins + 10 uiux11 features + 3 uiux12 stability fixes (simulated old ARM64 LuaJIT JIT-off log; 2.1.2 untouched; stats/help/statsData reset on stop from both and info mode).
- `tests/run_baseline.py` — runs `test_audit.py` against the four pre-audit snapshots in `tests/baseline/` (moved into the repo from the old out-of-tree `.tools/*.orig.lua`, N14): **4 pass / 55 fail / 5 errors** of 64. The failures are expected — they show the suite catches the audited regressions. `--expect-regressions` exits 0 only for that expected outcome and is what CI uses.
- CI: `.github/workflows/tests.yml` runs both on `ubuntu-latest` for Python 3.11 and 3.13 on every push, pull request and manual dispatch. The workflow has not yet run on GitHub; a local clean-clone check was done instead.
- Clean-clone check: a file set built only from git-tracked plus new non-ignored files (no `.tools/`), with lupa 2.9 installed from the pinned requirement, gave **152/152** (uiux6), 160/160 (uiux7), 168/168 (uiux8), 175/175 (uiux9), 182/182 (uiux10), **192/192** (uiux11), **195/195** (uiux12) and **195/195** (uiux13); baseline **4/55/5** remains (`--expect-regressions` exit 0). `tests/README.md` covers the harness API, files and coverage; `tests/baseline/README.md` records snapshot provenance and SHA-256.
- The tests run the real `src/*.lua` under LuaJIT with a deterministic mpv stub: F1 cache invalidation, F2 EOF/stall recovery (12 s multi-line countdown; 60 s single-line wait), F3 malformed input, F4 async add/update, F5/F6 event identity and first frame, F7/F8 feedback and recents, F10 durability, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, the UI/UX controls/screens/wording, and the AUDIT-2 regressions (N1 long session, N2 cross-group rows, N3 hint panel, UX1 hint truncation, UX4 atlases; plus N6/N9/N10/N12/N13, UX2/UX3 and UX5–UX12 in `test_audit2_low.py`).
- The original dev layout with lupa at `<workspace>/.tools/lupa` still works as a fallback; it is no longer required.

## Device checks (completed 2026-12-17)

These were run on the `uiux5` build.

The first device pass, the follow-up over SSH and the user's physical checks are recorded in [device-uiux-20261217.md](docs/device-uiux-20261217.md). In short:

1. **U1 hold / analog safety** — user's physical controller pass matched; isolated gptokeyb probe gave 23 D-pad key repeats during a 1.8 s hold and one axis key for a held stick.
2. **F2 Wi-Fi-off stall** — user's physical pass matched (buffering card/countdown); our controlled host blackhole produced EOF reconnect/failover, not a stall, so the user's check is the hardware evidence for the card.
3. **F12 soak** — 10-minute 1080p hardware-decode playback: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% of one core, block temp 58.5–60.2 °C. A longer soak is still optional.
4. **F3 broken playlist** — malformed UTF-8 playlist parsed without error; dead-script START fallback exited cleanly (`mpv exit rc=0`).
5. **UI/UX §9** — user judged Small text readable and HDMI edges not cropped; bench startup 130–280 ms, render 10–80 ms, stop-to-list 10 ms.
6. **First-time button map** — user's first-time-user pass completed and matched.
7. **First run / sources / settings / failure / fast zap** — exercised on hardware; see the device report.

Not re-run on hardware in that pass: first-run cancel/partial-failure variants (covered off-device), a real add-source network download (draft and local-copy flows were exercised), and the gptokeyb supervisor restart back-off (F20).

## Device checks for AUDIT-2 (`uiux6`)

The `uiux6` device pass ran on the NGP45HT on 2026-12-18. Local evidence (gitignored): `verification/audit2-device-20261218/INDEX.md` and `shots/` (19 shots 70–88; shot 77 is a superseded pre-`—` capture). State was snapshotted and restored; 0 Lua errors; EmulationStation active.

The **`uiux7` follow-up checks** (2026-12-18, same device): shot 90 = detailed splash mid-animation (3 s setting, `正在读取节目源…`, 42%); 91 = list after the splash; 92 = 外观 settings with 启动画面 / 启动画面时长 / 启动画面详情; 93 = fixed settings-tab underline with a clear row; startup log `splash: duration=1000ms detail=on` for the default; `end-file reason=stop error=none (stop requested; normal)` after B in playback. Evidence: `verification/followup-device-20261218/INDEX.md` (local, gitignored) and [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md).

The **`uiux8` mascot checks** (2026-12-18, same device): shots in `verification/mascot-device-20261218/INDEX.md` — 100 splash, 102 amber list (after fixing 101's header/tab overlap), 103 amber About, 104 amber empty, loader frames 11/12, 107 modern list, 108 modern About, 109 modern empty, modern_connect_07, 111 modern first run, 112 amber first run; normal playback shows no mascot. Device state restored; 0 Lua errors; final uiux8 archive installed and hash-verified.

The **`uiux9` checks** (2026-12-18): mono list with the retro logo at sleek ×1 (shot 120), the 2 h 10 min soak CSV/outage CSV/log and the post-soak previous-channel + sleep-timer evidence are in `verification/uiux9-mascot-soak-20261218/INDEX.md`. N1 is now device-closed; N4 single-line 60 s buffering card was not repeated in this pass.

The **`uiux10` quick-win checks** (2026-12-18, same device, amber): shots 130 (amber clock/battery, `01:21 100% 充电`), 133 (modern header), 131 (维护 → 自动更新节目源 focused, off), 132 (on). Real auto-update run: `auto update: ok=8 fail=0` in ~5 s, reloaded guovin_api (803 channels), stamp written; whole `/storage/roms/TV` backed up to `.tern-uiux-test/TV_before_uiux10auto` before and restored afterwards, stamp removed, state restored to amber/CCTV-4, ES active, no processes. See `verification/uiux10-quickwins-20261218/INDEX.md`.

The **`uiux11` feature checks** (2026-12-18, same device, amber, guovin_full 1584 channels): shots 140–142 search input/cq/results (`search: cq -> 3 channels`; 重庆卫视 → 重庆新闻 → 新白娘子传奇), 143–144 line picker before/after 测线 (`line 1 785 ms, line 2 123 ms, 3–5 failed`; shows 0.8 秒/0.1 秒/超时), 145 音量均衡 on, 146 只听模式 on. Device: listen-only brightness 204→0 while playing, B → restored 204; log volume_level=on/listen_only=on; no set af/vid failed. See `verification/uiux11-features-20261218/INDEX.md`. State restored (amber, guovin_full, ABCNewsLive1.us@SD News, volume 90, auto_update=1), brightness 204, line_times.txt removed, ES active.

The **`uiux13` LuaJIT rebuild** (2026-12-18, same device, amber, guovin_full, hardware decode ON): installed bundle probe `LuaJIT 2.1.1795877850` (arch=arm64, JIT on); launcher `mode=hw … rkmpp-copy`, `Using hardware decoding (rkmpp-copy).`, `VO: [sdl] 1920x1080 yuv420p`; startup 230 ms / render 40 ms; no `JIT disabled for UI render functions` line; stop-to-list 50 ms; three more cycles 530–600 ms load / 50–60 ms stop with 0 bitmap failures; 6-minute soak: 12 samples over 331 s, temp 57.3–60.2 °C, RSS 232.8→239.8 MB, ≈50.0% of one core, 0 errors; shots 170–171; state restored. Evidence: `verification/uiux13-luajit-20261218/INDEX.md`.

The **`uiux12` stability fix** (2026-12-18, NGP45HT, amber, guovin_full, hardware mpv / LuaJIT 2.1.0-beta3): incident log 02:22:57 `tv.lua:2167 attempt to perform arithmetic on local 'y' (a string value)` then 02:23:07 `mpv exit rc=139` → auto fallback stock. After fix: log `JIT disabled for UI render functions`; startup 200–210 ms / render 40 ms; five stop-to-list cycles 40–50 ms on the final build (early candidate 110–230 ms), 0 bitmap failures; stock mpv (LuaJIT 2.1.2) keeps JIT on (190 ms / 40 ms) with no workaround line. Evidence: `verification/uiux12-fix-20261218/INDEX.md`, shots 160–161. State restored afterwards.

Observed on the device:

- **N2 / N9** — `guovin_full` 体育频道 lists CCTV‑5, CCTV‑5+, 广东体育, 风云足球 (shot 81); `全部分组` shows `体育频道 17 个` (83).
- **N3, N12, UX1, UX2** — the playback hint bar has its opaque panel and all 7 actions incl. `L2/R2 音量`; info card `H.264 硬解`, `AAC 132k`, 296 px (79). Hint lists fit on the list (76), add-source (78) and retro add-source (72); add-source chips are 26 px with 84 px keys (78).
- **N5** — 20 fast DOWN repeats produced exactly one new load (play count 1→2).
- **N6** — uncached sources show `—`, then the count after opening in the same session (`guovin_full 1584`, `iptvorg_us` 1538; 82/84/86). First-open timing was not measured.
- **N7** — `/storage/roms` is **exfat** (no journal; the audit called it FAT); on-device FFI probe `open`→fd 3, `fsync`→0. A power-cut persistence test was not done.
- **N15** — startup log `Tern TV 2026.12.17 (uiux6) start — …`, exactly one `[bench] startup` per launch; About has no `Phase 16` (70).
- **UX3** — connecting CETV-4 is drawn over a full-screen canvas cover; no old picture or logo (80).
- **UX6** — retro empty 收藏 uses the full pane with footer `A 去看 央视频道 ←→ 分组 SELECT 全部分组 START 菜单`; pressing A jumped to 央视频道 (73).
- **UX7** — amber About: app build, `播放器 mpv 0.42`, decoder, data dir, `节目源 10 个 · 频道 803 个`, `开源许可见 THIRD_PARTY.md` (70).
- **UX9 (partly)** — tabs `Animation · Kids · Religious`, `Music · Religious`, `未分类` (85); the resolution tag was harness-only.
- **UX10** — 隐藏分组 `显示中` → after hiding Movies `已隐藏 1 组`, Movies moved last and focused with value `已隐藏` (87/88).
- **UX11** — add-source `快捷词`/chips 26 px, 84 px keys with right padding (78).
- **UX12 (partly)** — `B 返回列表` (80); `卡顿时降低画质` and contextual `A 切换` / no-A hints (74/75); the log-viewer Y label was harness-only.

Not separately device-observed (off-device tests only): N1 (2-hour flaky-Wi-Fi session), N4 (real Wi-Fi-off 60 s wait), N8's retro-failure→modern fallback, N10's info-only→both SELECT step, N11 (amber hold timing), N13 (write counts), UX4 (mono character sizes), UX5 (retro first-run card), UX8 (card heights), UX9's resolution tag, UX12's log Y label. The per-check table is in [docs/audit2-remediation.md](docs/audit2-remediation.md#device-checks-audit-2).

## Third-party licence gaps (N16, open)

[THIRD_PARTY.md](THIRD_PARTY.md) documents the third-party components, modifications and source availability, and ships in the release. Its §2.6 gaps remain **open**: licence texts for Rockchip MPP, libdrm and libdisplay-info and not all of the copied runtime libraries are in `gate3a-mpv/licenses/`, and the modified gptokeyb contains vendor code (`ArcadeExit`) whose complete source tree is not available. This is fine for private use. Before wider publication, add the missing licence texts and either ship the matching vendor source, rebuild from source with the same button-index check, or switch to an unmodified upstream gptokeyb — or obtain legal advice. This build does not change that status.

## Next step

Install the `uiux13` build with `deploy/INSTALL.txt`. uiux13 re-validated the hardware bundle (LuaJIT 2.1.1795877850, rkmpp-copy playback, clean stop/cycles, soak, state restored) — details in [docs/uiux13-luajit-rebuild.md](docs/uiux13-luajit-rebuild.md). Remaining device checks are those listed as not separately device-observed above (N4, N10, N11, UX4, UX5, UX8, the partial UX9/UX12 items; uiux7 any-key skip/new-setting cycling; uiux8 green/dos386/mono mascot sweep and idle blink; uiux9 sleep-timer expiry; uiux10 clock/battery timer and auto-update 6 h skip partly harness-only). uiux11 search, line check, volume-level setting and listen-only brightness cycle were exercised on the device; uiux12 JIT-off workaround exercised over five hardware stop cycles and stock remains untouched. The hardware mpv rc=139 exit crash was not reproduced separately; if it recurs, turn hardware decode off. EPG remains deferred. Publish more widely only after the N16 licence work in [THIRD_PARTY.md](THIRD_PARTY.md) §2.6.
