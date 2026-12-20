# Tern TV — AUDIT-4 remediation map

**Audit:** [AUDIT-4.md](../reports/AUDIT-4.md) — 2026-12-18; audited git `49e03b4`, build `tern-tv-beta-20261218-uiux14`.
**Remediation build:** `tern-tv-beta-20261218-uiux15` (Tern TV `2026.12.18 (uiux15)`).

- **Fixed, off-device verified (291 tests, 1 skipped):** R1, R2, R3, UX-K–UX-S.
- **Still open:** R4 = P10/N16 — the modified gptokeyb vendor source and complete per-library licence texts for the copied runtime closure remain unavailable (unchanged from uiux14).
- **Verification:** **291 tests, OK (1 skipped)** (285 before this pass + 6 R2 tests); 36 new AUDIT-4 tests in `tests/test_audit4_night.py` (13), `tests/test_audit4_ui.py` (17) and `tests/test_audit4_r2.py` (6); existing night/listen-only/splash/menu/UI tests were updated for the deliberate behaviour changes. Baseline audit now **4 pass / 56 fail / 4 errors** of 64 (the stored `tests/baseline_results.txt` was refreshed; the old names/menu-order made one error become a failure).
- **Glyphs:** 539 UI-source chars, unifont/fusion 927 entries (the new `亮` in the R3 wording was added); `make_glyphs_atlases.py --check` passes.

## Night-time and sleep findings (R1, R3, UX-K, UX-L)

| ID | Disposition | Verification |
|---|---|---|
| R1 | **Fixed.** A key during the final-minute warning now EXTENDS instead of cancelling: it logs `sleep timer extended by key: <k> -> N min`, calls `arm_sleep_timer()` again (new deadline = key time + the full `settings.sleep_timer`; `sleepSeq` makes the old warning/fire timers stale), restores any faded volume and shows `睡眠已延长 N 分钟`. The warning repeats one minute before the new deadline; more than one extension works. Cancelling for good is the `睡眠定时 = 关` setting row. B (raw `x`) remains an immediate stop everywhere (safe, no all-night playback). | **Dedicated:** `tests/test_audit4_night.py::TestR1SleepExtend` (4) — twice-extended 30 min timer with repeated warning and stale-timer checks; analog key; B stop; sleepDark wake. `tests/test_audit3_power.py` updated (old cancel assertions replaced by extend assertions). **Device:** 15-min timer in listen-only: warning at 11:50:43; DOWN at 11:50:58 → `sleep timer extended by key: DOWN -> 15 min`, `sleep fade: volume restored to 90`, `sleep timer armed: 15 min`, `listen-only: screen woken for 5 s`, `play message: 睡眠已延长 15 分钟` (shot 191); original deadline 11:51:43 passed with 0 `sleep timer fired` lines and mpv still running at 11:52:15; brightness 0 after the peek ended. (Log transcribed in `sleep-session-excerpt.log`.) |
| R3 | **Fixed (documented in-setting).** `睡眠结束后` description is `到点停止或退出；退出会回到 ES 并亮屏。` (21 chars) — the setting now says that exiting restores brightness and EmulationStation lights the screen. No reliable EmuELEC blank API was available to call, so the audit's second option was taken. | **Dedicated:** `tests/test_audit4_night.py::TestR3SleepEndDescription` — asserts 回到 ES + 亮屏 + ≤30 chars and full retro fit. |
| UX-K | **Fixed.** In listen-only with the screen off (`state.listenDark`), the first key press only wakes the screen for 5 s (banner + hints) and is consumed — it no longer performs its normal action (DOWN/L1/R1 do not zap, A does not pause, Y does not favourite, SELECT does not cycle overlays; analog stick keys i/k/j/m included). Presses during the following 5 s peek act normally. B (`x`) is the deliberate exception: while playing it stops at once (still with the normal wake/stop safety). | **Dedicated:** `tests/test_audit4_night.py::TestUXKFirstPressWakesOnly` (4) — all 14 normal keys only wake and are consumed including delayed actions; analog keys; peek actions (DOWN/A/Y/R2) work; B stops. `tests/test_audit3_power.py` updated. **Device:** with listen-only dark at 11:36:47, first DOWN → brightness 204 + `listen-only: screen woken for 5 s` at 11:36:53, no new play line, channel 河南卫视 unchanged (shot 190); second DOWN during the peek → `play 吉林卫视 line 1/5` at 11:36:57, `zap-to-loaded: 1170 ms`; peek ended 11:36:58 → brightness 0. |
| UX-L | **Fixed.** The listen-only sleep warning no longer wakes the screen (no full-brightness flash). Instead the screen stays dark and the volume fades from the current mpv volume to 0 in 10 steps every 6 s over the final minute (`sleep fade: ...`); `settings.volume` is untouched. The captured volume is restored on extend/re-arm, stop, timer fire, leaving listen-only and disarming. With the screen already awake (peeking) the warning is shown normally and still fades. | **Dedicated:** `tests/test_audit4_night.py::TestUXLSleepWarningNoFlash` (4) — dark warning + exact 72→0 ten-step fade and settings untouched + volume restored at fire; awake-peek warning; extend restores volume and a later warning fades again; no fade outside listen-only. **Device:** warning 11:50:43 with brightness **0**: `sleep fade: starting at volume 90`, `90 -> 81 (1/10)`, `90 -> 72 (2/10)`, `90 -> 63 (3/10)`; no backlight change until the extend key; extend restored volume 90 and later `sleep fade` started again on the re-armed timer only after 14 min (not waited). Harness covers the full 10-step fade and fire restore. |

## R2 — `tv.lua` split and LuaJIT local headroom

`tv.lua` was at LuaJIT's hard limit: **4 extra top-level locals** could be added before `loadfile` failed with `main function has more than 200 local variables` (measured by appending dummy `local __probe_i = i` declarations and loading the result with lupa). The file was 4,821 lines at the audit and 4,890 after AUDIT-4 part 1.

**Result: 111 extra locals of headroom** (main-chunk top-level locals 196 → 89; first failure at 112 appended probes), `tv.lua` **3,170 lines** (−1,720). New modules (2,015 lines total):

| Module | Lines | Responsibility |
|---|---:|---|
| `src/config.lua` | 128 | paths, W/H/SHOW/buffer constants, app version/build, settings enums/names/orders/toggle ids, `MODERN`/`THEMES`, menu items, source keyboard rows/shortcuts, codec maps, log months, keys, listen warning text |
| `src/util.lua` | 303 | atomic write + fsync, redaction, log trim/make, uptime, basename/esc/utf8/uth, colour conversion, chrome helpers, ass text units, number/codec formatting, settings cycle, hidden-group helpers, log classification/wrapping, subprocess runner |
| `src/power.lua` | 337 | backlight init/set/restore, clock+battery text, listen-only wake/enter/leave, sleep remaining, sleep fade/restore, arm sleep timer, ambient key (sleep-dark wake, R1 extension, UX-K first-press wake) |
| `src/linecheck.lua` | 220 | line_times load/save/init, status sentinels + text, fastest line, display order, IPv6 url host, probe start |
| `src/search.lua` | 131 | find_channels/pinyin matching, last query load/save/open/remember/forget/key |
| `src/autoupdate.lua` | 232 | due/stamp, auto update run, update_all_sources, cancel, first-run recommended download |
| `src/overlays.lua` | 664 | `draw_play_overlay`, `draw_modern_overlay`, `draw_play_stats`, overlay style/box helpers, hints, banner, play messages, volume OSD, play stats sampling, decoder label, the three repaint timers |

`tv.lua` keeps shared `state`, keys/screens, modern + bitmap lists/modals/splash and the source/line/settings UI; module instances share a late-bound `Ctx` table wired at the tail of `tv.lua` (callbacks such as `Ctx.render`, `save_settings`, `load_source`, `play_row`, `stop_playback`), and compatibility wrappers/state fields are kept so existing tests and the `draw_play_overlay` `state` upvalue keep working. The ARM64 old-LuaJIT JIT-off list now also covers the module render functions. The new modules load standalone via `require` (with a stubbed `mp` for factory construction).

**Verification:** `tests/test_audit4_r2.py` (6): each of the 7 modules loads standalone; moved pure helpers behave; factories construct standalone with a stubbed mp and expose interfaces (incl. IPv6 `url_host`, non-HTTP `不支持测速`, modern `overlay_style`, 3 timers); `tv.lua` < 4,821 and ≤ 3,500 lines; `loadfile` succeeds with 30 appended top-level locals; a real harness boot loads all modules and keeps public renderer names / the `draw_play_overlay` `state` upvalue / settings rows. **Headroom guard:** the test only guarantees ≥30 locals; measurable headroom is 111.

**Residual:** modules reference the shared `mp` global directly (as before in `tv.lua`) — standalone `require` works without mp, calling mp-dependent functions needs the stub. `Power.init_backlight()` now runs slightly later at startup (after settings/data load); log ordering changes, containment tests pass. `state.LINE_*` sentinels moved to module-local constants. `tv.lua` is still a large coordinator (3,170 lines) but no longer near the compile cliff; future features should add modules rather than top-level locals.

## Low UI findings (UX-M–UX-S)

| ID | Disposition | Verification |
|---|---|---|
| UX-M | **Fixed.** All settings descriptions shortened to one line: worst case 29 chars and ≤480 virtual px in every retro theme (amber/green/dos386/mono). Retro description y is 326 for the 10-row play tab (below the y297–318 focus band) and 318 elsewhere. `睡眠定时` now reads `开始播放后计时，到点自动停止；每次从列表播放重新计时。` and `睡眠结束后` reads `到点停止或退出；退出会回到 ES 并亮屏。`. | **Dedicated:** `tests/test_audit4_ui.py::TestUXMDescriptions` — every row of every tab measured in all retro themes, rendered `_BITMAP_TEXTS` contains the full description, and 10-row clearance verified. |
| UX-N | **Fixed.** In mono every channel name is now drawn and measured in the 16 px Unifont fallback face (`name_width`/`name_text` keyed on the canvas theme) — results, list rows, detail-panel wrapped name and retro picker title. Generic chrome/counts remain 12 px Fusion. No more alternating sizes. | **Dedicated:** `tests/test_audit4_ui.py::TestUXNMonoNames` — pixel-font run capture across all 4 name sites; widths updated. `tests/test_audit3_ui.py` updated. |
| UX-O | **Fixed.** `卡顿时降低画质` values are now `关` / `开` (`quality`→关, `smooth`→开; internal ids retained), with `关：不跳过；开：跳过部分画面解码运算，适合卡顿设备。` and settings message `卡顿时降低画质: 关/开`. | **Dedicated:** `tests/test_audit4_ui.py::TestUXODecode` (modern+amber). Existing `test_extras`/`test_audit3_ui` updated. |
| UX-P | **Fixed.** Removed the always-100 % progress bar/track and `启动进度` label from the retro splash; kept the four real accent ticks, real loaded values, `准备就绪` and the `按任意键立即进入` footer. Modern/mono never show a splash. | **Dedicated:** `tests/test_audit4_ui.py::TestUXPSplash` — three splash themes; no 100 % / 启动进度, ticks + any-key stay. `tests/test_audit3.py::TestSplashFeedback` updated. |
| UX-Q | **Fixed.** Both `draw_modern_overlay` and `draw_play_overlay` include `state.zapPending` in the hint-bar condition, so the bottom hint bar disappears on the first zap press (instead of when the connecting card appears), stays hidden through the 0.4–0.7 s gap/card, and returns after load/cancel. | **Dedicated:** `tests/test_audit4_ui.py::TestUXQHintBarZap` — trace modern+amber+mono + cancel. |
| UX-R | **Fixed.** While `睡眠定时 = 关`, the `睡眠结束后` row stays present/editable at index 10 but is dimmed and its label shows `（需开启睡眠定时）`; focused row keeps the normal focus colours; the suffix/dim clear when the timer is on. Both renderers. | **Dedicated:** `tests/test_audit4_ui.py::TestUXRDisabledSleepEnd` — modern+amber+mono dim/hint/index. |
| UX-S | **Fixed.** Removed the misleading `Y 大小写` hint from both search keyboard views (modern + retro); the add-source keyboard still advertises its working `Y 大小写`. Y is a harmless no-op on search results (no mis-advertised action). | **Dedicated:** `tests/test_audit4_ui.py::TestUXSSearchHints` — search vs add-source hint texts in modern/amber/mono. |

## R4 / P10 — still open

As in AUDIT-3: the modified gptokeyb's vendor source (the `ArcadeExit` handler code is not in the public upstream) and per-library licence texts for the whole copied runtime closure remain unavailable. This pass did not change them. See [THIRD_PARTY.md](../THIRD_PARTY.md) §1 and §2.6.

## Engineering items from AUDIT-4

1. **Split `tv.lua` now (R2)** — done: 7 modules, headroom 4 → 111, line count 4,890 → 3,170, headroom guard test added.
2. **Soak the rebuilt hardware bundle** — not repeated for 2 hours in this pass. The only long run was the 15-minute listen-only sleep-timer session (no errors; playback continued past the original deadline after the extension). The hardware bundle is unchanged from uiux13/14 (whose 6-minute 1080p soak passed).
3. **Push to a remote so Linux CI runs** — not done at the uiux15 pass (no remote configured in this workspace then); done later: the repository is public and the `Tests` workflow is green on GitHub (Python 3.11 and 3.13; see the uiux16 entry in [README.md](../README.md)). The independent Linux run reported by the audit (255/255) predates this pass; the new 291-test suite was not run on Linux here (WSL is unavailable on this host). The 36 new tests are plain Python/LuaJIT and part of `run_tests.py`.
4. **Add a layout test for retro text widths (UX-M)** — done: `TestUXMDescriptions` measures every description in all retro themes and checks the rendered lines.

## Not done / residual risks

- R4/P10 remains open (gptokeyb vendor source, full runtime licence texts).
- No new 2-hour hardware soak with induced Wi-Fi drops; the AUDIT-4 device session exercised listen-only, sleep extension and the 15-minute timer, not a long flaky-Wi-Fi soak.
- The new suite was not run on Linux in this session (WSL unavailable); it passes 291 tests on Windows with 1 skipped bash-probe test. CI had not run on GitHub at that pass; the `Tests` workflow is green now (see the uiux16 entry in [README.md](../README.md)).
- `tv.lua` remains a 3,170-line coordinator (no longer near the 200-local compile limit). Further module extraction (especially list/modals/splash) is still advisable before large features.

## Device checks

The uiux15 device pass ran on the NGP45HT on 2026-12-18 (amber, guovin_full, hwdec=1, 11:36–11:53 CST). The candidate zip was `tern-tv-beta-20261218-uiux15.zip` sha256 `8ed9e0cc…` (27,366,536 B, 194 payload files); installed `src/tv.lua` sha256 `2b5795ad…`, `config.lua` `c4399cc5…`. Screenshots/logs: `verification/uiux15-audit4-20261218/` (gitignored).

1. **UX-K:** with `listen_only=1` playing 河南卫视: brightness 0 at 11:36:47. First DOWN → 204 at 11:36:53, `listen-only: screen woken for 5 s`, **no new play line**, channel unchanged (shot 190). Second DOWN during the 5 s peek → `play 吉林卫视 line 1/5` at 11:36:57, `zap-to-loaded: 1170 ms`; `peek ended; screen off again` at 11:36:58, brightness 0.
2. **UX-L + R1:** 15-minute timer armed 11:36:43. Warning at 11:50:43: brightness stayed **0**; `sleep timer warning: 1 min left`, `sleep fade: starting at volume 90`, `90 -> 81 (1/10)`, `90 -> 72 (2/10)`, `90 -> 63 (3/10)`. DOWN at 11:50:58 → `sleep timer extended by key: DOWN -> 15 min`, `sleep fade: volume restored to 90`, `sleep timer armed: 15 min`, `listen-only: backlight restored 204`, `listen-only: screen woken for 5 s`, `play message: 睡眠已延长 15 分钟`; shot 191 shows `睡眠已延长 15 分钟` and the `睡眠 15 分钟` banner. At 11:51:03 peek ended → brightness 0. The original deadline 11:51:43 passed: at 11:52:15 brightness 0, hardware mpv still running (1 process), `grep -c 'sleep timer fired'` = 0.
3. **UX-M / UX-O / UX-R / R3:** amber settings shot 193 (睡眠结束后 focused row): `睡眠结束后（需开启睡眠定时）` + `停止播放`, full description `到点停止或退出；退出会回到 ES 并亮屏。`, `卡顿时降低画质 关`, all 10 rows visible; shot 192 is the page top.
4. **UX-S:** search keyboard shot 194: hint bar `A 输入  X 删除  SELECT 清空  START 查看  B 返回` — no `Y 大小写`; pinyin help lines remain.
5. **State:** after `hard_clean` restored `state-before-uiux15`; all five hashes matched (settings `64959952…`, goodlines `38e556fe…`, favorites `e3b0c442…`, recents `76e43747…`, resume `fe9f45a4…`), theme amber, listen_only=0, sleep_timer=0, sleep_end=stop, hwdec=1, volume=90; ES active; no tern/mpv/gptokeyb processes; brightness 204; `.backlight_saved` absent. See `device_checks.txt`.

**Not separately device-observed this pass (harness only):** R3 exit-to-ES brightness note, UX-L awake-peek/non-listen-only fade and full 10-step fade/fire, UX-N mono names, UX-P splash, UX-Q hint-bar timing, UX-R unfocused-dim and all-tab description fit, UX-K analog keys, `sleep_end=exit`, and R2 (module split/headroom). No new 2-hour flaky-Wi-Fi soak; only the 15-minute listen-only timer session above.
