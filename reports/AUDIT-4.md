# Tern TV — audit V4

**Audited:** git `49e03b4`, build `tern-tv-beta-20261218-uiux14` (`Tern TV 2026.12.18 (uiux14)`), 2026-12-18.
**Compared with:** [AUDIT-3.md](AUDIT-3.md) (git `5ce267d`, `uiux12`).

## Summary

This is the cleanest round so far. Every AUDIT-3 finding I re-tested is fixed, and the test suite now passes on Linux: **255 of 255, no skips**. That is the first independent Linux run since P2. The two High items from V3 are closed: the screen can't stay black after a crash, and the retro tests really test the retro screens. Rebuilding the hardware-decode mpv with a current LuaJIT removes the cause of the uiux12 crash, not just its symptom.

Nothing High is left. What remains is mostly about how the new night-time features behave when someone is half asleep:

- **R1:** one key press in the last minute cancels the sleep timer for the rest of the night.
- **UX-K:** in listen-only mode, the key that wakes the screen also performs its action.
- **UX-L:** the sleep warning flashes the screen to full brightness for 5 s in listen-only mode.

The structural risk is unchanged and closer: `tv.lua` is 4,821 lines, and your notes say only about 4 local variables of headroom remain before LuaJIT refuses to load it (R2).

| | High | Medium | Low |
|---|---:|---:|---:|
| Code and behaviour (R) | 0 | 2 | 2 |
| UI and UX (UX-) | 0 | 1 | 8 |

## How this was checked

- I copied the repository at `49e03b4` and ran the suite on Linux (lupa 2.9, LuaJIT 2.1): **255 tests, OK**. The launcher-trap probe that is skipped on Windows runs here and passes.
- I re-tested AUDIT-3 findings independently with the harness and the real `guovin_full` playlist (1,584 channels).
- I probed the new code paths: backlight saving, the warning and peek in listen-only, the sleep warning and cancel, zap timing, focus after an automatic update, and line-check headers.
- I rendered 38 screens in all five themes, including the menu, search and remembered query, sorted line check, the 10-row play settings, listen-only and sleep overlays, the banner and info card with sleep time, the splash, and mono results.
- I read `docs/audit3-remediation.md`, `docs/uiux13-luajit-rebuild.md` and the uiux14 release notes.
- **Not done:** nothing was run on the handheld, and no project file was changed.

---

## Status of AUDIT-3

| ID | Status | How I know |
|---|---|---|
| P1 listen-only black screen after crash | **Fixed** | Re-tested: brightness is saved to `.backlight_saved` (204) before going dark and restored on the next start. 0 is never taken as the original. The launcher's exit trap also restores it, and its Linux probe passes. Your device `kill -9` run recovered 204 |
| P2 retro tests passed by fallback | **Fixed** | Re-tested: all 255 pass on Linux, and every boot fails if the retro fallback is logged |
| P3 LuaJIT workaround too narrow | **Fixed** | Per notes: the bundle was rebuilt with LuaJIT 2.1 tip (`2.1.1795877850`); the stock binary dates from 2025-10-13, after the upstream fixes |
| P4 sleep timer lights the screen | **Fixed**, with follow-ups | Re-tested: in listen-only the screen stays dark after the stop, and a `睡眠结束后` setting offers 停止播放 / 退出 Tern TV. See R1 and UX-L |
| P5 line check used other headers | **Fixed** | Code: `-A` = channel UA or `Mozilla/5.0`, `-e` only when a Referer is set; non-HTTP lines show `不支持测速` |
| P6 focus jumps after automatic update | **Fixed** | Re-tested: 风云足球 (row 9) stays focused after the reload |
| P7 `tv.lua` too big | **Open, worse** | 4,821 lines (was 4,242). See R2 |
| P8 `line_times.txt` grows | **Fixed** | Per tests |
| P9 two updates at once | **Fixed** | Per tests: one shared busy flag, `正在自动更新…` |
| P10 licence texts | **Partial** | 4 of the missing texts added (MPP ×2, libdrm, libdisplay-info); the modified gptokeyb source and the rest of the runtime still need texts |
| UX-A search hard to reach | **Fixed** | Render: `搜索频道` is first, and the last query reopens with its results |
| UX-B mono glide falls apart | **Fixed** | Render: grey outline, whole bird visible |
| UX-C line-check wording | **Fixed** | Render: sorted fastest first, `最快`, `超时` vs `失败`, full IPv6 hosts, original line numbers kept |
| UX-D retro results overflow | **Fixed**, with residual | Render: 8 px padding. The mono fallback is now per whole name, which creates a new unevenness (UX-N) |
| UX-E simulated splash | **Fixed**, with residual | Render: `准备就绪`, all ticks and real values from the first frame. See UX-P |
| UX-F listen-only warning | **Fixed**, with follow-up | Render: `只听模式 · 屏幕将在 3 秒后关闭 · B 停止`. See UX-K |
| UX-G two hint rows on the card | **Fixed** | Trace: the bar is hidden while the card is up |
| UX-H zap gap | **Fixed** | Trace in 0.1 s steps: cover and `→ CCTV-2` from the first press until the card appears at 0.7 s |
| UX-I retro pinyin line | **Fixed** | Render (amber) |
| UX-J sleep time invisible | **Fixed** | Render: `睡眠 30 分钟` in the banner (modern, amber, mono) and the info card |

---

## New findings: code and behaviour

### R1. One key press in the last minute cancels the sleep timer for the night
**Reproduced** (harness) · Medium · Effort: small

When `即将停止 · 按任意键继续` appears, any key cancels the timer completely (`已取消睡眠定时，继续播放`). In my run, playback was still going an hour later. In bed, a key gets pressed by accident, or on purpose to wake the screen in listen-only (UX-K), and then the device plays and drains its battery all night. The setting stays on, but it only re-arms when playback is started again from the list.

**Fix:** treat "continue" as "extend". Re-arm the timer with the chosen length and show `睡眠已延长 30 分钟`, the way TVs ask "still watching?" each time. Cancelling for good belongs in the settings row.

### R2. `tv.lua` is close to failing to load
Medium · Effort: large

`tv.lua` is 4,821 lines. Your remediation notes say the main chunk has about 4 of LuaJIT's 200 local variables left. The next feature that adds a few top-level `local`s will make the file fail to compile, and the app won't start. The harness would catch it, but only after the code is written. The workaround of keeping functions in `state.*` and `status.*` tables is spreading, and it makes the code harder to follow and to test in isolation.

**Fix:** split before the next feature. Suggested modules, each loadable on its own by the harness:
- `power.lua`: backlight, listen-only, sleep timer
- `linecheck.lua`
- `search.lua`
- `autoupdate.lua`
- `overlays.lua`: banner, info card, hints, connecting card

### R3–R4. Low

| ID | Finding | Fix |
|---|---|---|
| R3 | With `睡眠结束后 = 退出 Tern TV` and listen-only on, exiting restores the backlight, so EmulationStation lights up at full brightness in the dark room | When exiting after a sleep in listen-only, restore the brightness but tell ES to blank (if EmuELEC exposes it), or note in the setting's description that ES will turn the screen on |
| R4 | P10 still partial: modified gptokeyb source, and per-library texts for the copied runtime | As in AUDIT-3 |

---

## UI and UX audit

### What works

- **Search is now two presses away** (START, A), and reopening shows the last results right away.
- **Line check is now useful at a glance:** sorted fastest first, `最快` on the best line, `超时` / `失败` / `不支持测速` distinguished, IPv6 hosts complete. The original line numbers are kept, so `线路 2` means the same thing everywhere.
- **Zapping is clean:** the old picture is covered from the first press, and the banner says `→ CCTV-2` until the card takes over.
- **Listen-only explains itself** before going dark.
- **The sleep time is visible** in the banner and the info card, in every theme.
- **The mono theme is whole again:** the outlined glide and the even search padding both work.
- **The splash tells the truth.**

### Checked against the six rules in UI-UX.md

| Rule | Result |
|---|---|
| 1. One thing looks focused | **Pass** |
| 2. Light blue means state | **Pass** |
| 3. Never colour alone | **Pass** (`最快` is a word, not a colour) |
| 4. Every wait shows what, how long, how to leave | **Pass**: connecting, line check, listen-only warning and sleep warning all say what will happen |
| 5. B goes back one step | **Pass** |
| 6. Nothing below the Small size | **Pass**. Mono's 12 px remains by design |

![UI evidence](audit4-ui-evidence.png)

### UX-K. Waking the screen in listen-only also performs the key's action
**Reproduced** (harness) · Medium · Effort: small

While the screen is dark, any key wakes it for 5 s, and the same key does its normal job. Pressing ↓ to see what's playing also changes the channel (a new load starts in my run), A pauses, Y adds a favourite and B stops. Only SELECT is harmless, and nothing tells the user that. Remote and set-top conventions are the opposite: the first press only wakes.

**Fix:** while dark, the first press only wakes the screen (banner and hints for 5 s), and presses during those 5 s act normally. B can stay an exception and stop at once, since stopping is safe.

### UX-L. In listen-only, the sleep warning flashes the screen to full brightness
**Reproduced** (harness) · Low · Effort: small

When the last minute starts, the screen goes from 0 to full brightness (204) for 5 s to show `即将停止 · 按任意键继续`, then goes dark again. Someone listening in the dark is probably asleep or nearly so, and a full-brightness flash is the thing most likely to wake them. Combined with R1, a reflex press during that flash cancels the timer.

**Fix:** in listen-only, give the warning without light. Fade the volume down over the last minute and keep the screen dark. If a visual warning is wanted, wake at a low brightness (say 20%), not the saved value.

### UX-M–UX-S. Also Low

| ID | Finding | Evidence | Fix |
|---|---|---|---|
| UX-M | **Retro settings descriptions are cut off.** `睡眠结束后` ends at `…回到 Emulat` and `睡眠定时` loses its last character, with no ellipsis. With 10 play rows, the description also sits right under the last row | Panel UX-M (amber, green) | Shorten to one line of ≤ 30 characters, for example `到点后停止播放，或退出回到 EmulationStation。`. Add a test that every description fits the retro width |
| UX-N | **Mono results now alternate sizes.** A name with any character outside the 12 px atlas is drawn entirely at 16 px, so `湖南爱晚` and `睢宁三农` stand out between 12 px rows | Panel UX-N | In mono, draw every channel name at the fallback size, or add the current source's characters to the 12 px atlas when sources update |
| UX-O | **`卡顿时降低画质` is answered with `画质优先` / `流畅优先`.** The label was renamed to a yes/no question, but the values were not | Panel UX-O | Values `关` / `开`, with the description explaining what 开 skips |
| UX-P | **The splash bar is always 100%.** The splash is honest now, but a full progress bar is decoration that still reads as "loading" | Panel UX-P | Drop the bar and keep the four ticks and the `按任意键立即进入` line, or turn the splash off by default |
| UX-Q | **The hint bar blinks off when the connecting card appears.** It is visible under the cover from 0 to 0.6 s, then hidden from 0.7 s (UX-G) | Trace | Hide the bar from the first zap press, not when the card appears |
| UX-R | **`睡眠结束后` stays editable when `睡眠定时` is 关**, with no hint that it does nothing | Render | Dim the row and show `（需开启睡眠定时）` while the timer is off |
| UX-S | **The search keyboard offers `Y 大小写`, but search ignores case** (`CCTV5` and `cctv5` match the same way) | Render, `pinyin.match` | Hide the Y hint in search, or use Y for something useful there, such as `Y 收藏` on results |

---

## Engineering improvements

1. **Split `tv.lua` now (R2).** It is the one item that can stop the app from starting, and any new feature will add more top-level code than the headroom allows.
2. **Soak the rebuilt hardware bundle.** uiux13 changed the LuaJIT inside the hardware-decode mpv, and the evidence so far is a 6-minute 1080p run plus the 15-minute sleep test. Repeat the 2-hour flaky-Wi-Fi soak with hardware decode on, because the uiux12 crash came from that bundle.
3. **Push to a remote** so the Linux CI workflow actually runs on every commit; this audit's run shows it would be green today.
4. **Add a layout test for retro text widths** (UX-M). The harness already records `_BITMAP_TEXTS`, so it can measure each string against the panel width.

## Suggested new features

| Feature | Why | Effort |
|---|---|---|
| **Sleep "still listening?" extend** | Completes R1 and UX-L | Small |
| **First press only wakes** | Completes UX-K | Small |
| **Favourites export / import** | `favorites.m3u` in `/storage/roms/TV/`, so favourites survive a reinstall and can be shared between devices | Small |
| **Favourites order** | Move a favourite up or down with L1/R1 in 收藏 | Small |
| **Check lines for all favourites** | Run line check on favourites after each automatic update, so the first line is already the fastest when you press play | Medium |
| **Volume fade on sleep** | A gentle fade over the last minute instead of a hard stop, in every mode, not just listen-only | Small |
| **Backup settings** | Copy settings, favourites and sources to `/storage/roms/TV/tern-backup/` from 维护, and restore them after a reinstall | Small |

**Deferred: programme guide (EPG now/next).** It is on hold until it is clear how many sources provide a usable guide. Of the six playlists I have cached, three advertise one (`x-tvg-url`). `guovin_full` points to its own guide; `iptvorg_us` and `iptvorg_zho` both point to the same US guide (`epg.kanya.io/us`), so it is unlikely to cover the Chinese channels. The three community lists (`yuechan_gntv`, `yuechan_hunan`, `mirrors`) have no guide, and almost no `tvg-id`s. A cheap first step when you revisit it: have `update_sources.sh` log whether each source has a guide URL and how many of its channels have a `tvg-id`, so the decision rests on your real sources.

## Suggested order

| Step | Items | Why |
|---|---|---|
| 1 | R1, UX-K, then UX-L | Small fixes that make the night-time features dependable |
| 2 | R2 split, then the hardware soak | Makes room for new features; confirms the new LuaJIT under load |
| 3 | UX-M to UX-S, R3 | Polish, about an hour each |

## Device checks

1. In listen-only, press ↓ once while the screen is dark: does the channel change (UX-K)?
2. In listen-only with a 15-minute timer, watch the start of the last minute: the screen should flash to full brightness for about 5 s (UX-L).
3. Press one key during the sleep warning, then wait another 30 minutes: does playback continue (R1)?
4. Open 设置 → 播放 in amber and move to `睡眠结束后`: is the description cut off (UX-M)?
5. Run a 2-hour soak with hardware decode on and Wi-Fi drops, as in uiux9.
