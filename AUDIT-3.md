# Tern TV — audit V3

**Audited:** git `5ce267d`, build `tern-tv-beta-20261218-uiux12` (`Tern TV 2026.12.18 (uiux12)`), 2026-12-18.
**Compared with:** [AUDIT-2.md](AUDIT-2.md) (git `e137750`, `uiux5`).

## Summary

The AUDIT-2 work is solid. Every N and UX finding I re-tested is fixed, and the two-hour flaky-Wi-Fi soak on the handheld closes the most important one (N1). Since then the app has gained search, line check, previous channel, a sleep timer, a clock and battery, automatic source updates, volume levelling, listen-only mode and the mascot. Most of these work well.

The problems are now in two places:

- **The new features that touch the device itself.** Listen-only mode can leave the screen permanently black after a crash (P1). Sleep timer and listen-only work against each other (P4).
- **The safety net.** Seven retro tests pass on your Windows machine only because the retro renderer fails there and the app falls back to the modern one. On Linux, which is what the CI workflow and the handheld run, they fail (P2).

| | High | Medium | Low |
|---|---:|---:|---:|
| Code and behaviour (P) | 2 | 5 | 3 |
| UI and UX (UX-) | 0 | 2 | 8 |

## How this was checked

- I copied the repository at `5ce267d` and ran the suite on Linux with lupa 2.9 (LuaJIT 2.1): **188 of 195 pass, 7 fail** (P2). One more test errored only because my copy left out `deploy/icons/`, so it isn't counted.
- I re-tested V2 findings independently with the harness, and with real playlists (`guovin_full` 1,584 channels, `iptvorg_us`, `iptvorg_zho`).
- I probed each new feature in the harness and read its code.
- I rendered 48 screens across all five themes, including search, line check, settings, connecting, splash, About, empty lists and first run.
- I read the remediation and feature notes in `docs/` (uiux6–uiux12) and the device evidence they cite.
- **Not done:** nothing was run on the handheld, and no project file was changed. Timings are from a desktop CPU.

---

## Status of AUDIT-2

"Re-tested" means I reproduced the old problem and it is gone. "Per notes" means I relied on your tests and device notes.

| ID | Status | How I know |
|---|---|---|
| N1 lines run out in long sessions | **Fixed** | Re-tested: 6 drops 30 s apart reconnect line 1 every time, no failure screen. Your 2 h 10 min device soak with 7 Wi-Fi cuts confirms it |
| N2 duplicate channels across groups | **Fixed** | Per notes and device shots 81/83. `CCTV-5` now shows all 10 lines from both groups |
| N3 hint bar over video | **Fixed** | Re-tested (render): opaque panel, all 7 actions visible |
| N4 buffering promise | **Fixed** | Per notes (60 s wait with `正在等待信号恢复`) |
| N5 held D-pad floods loads | **Fixed** | Re-tested: 42 presses in 3 s → 2 loads (was 11) |
| N6 source list parse on open | **Fixed** | Per notes and device shots |
| N7 no flush before rename | **Fixed** | Code: `fsync` via FFI before every rename |
| N8 `tv.lua` too big | **Worse** | Now 4,242 lines (3,466 after uiux6). See P7 |
| N9–N13 | **Fixed** | N10 re-tested (info-only → both → hidden → hints); others per notes |
| N14, N15 | **Fixed** | `requirements-dev.txt`, baselines in `tests/baseline/`, version strings |
| N16 licence texts | **Open** | Unchanged, as your notes say |
| UX1 hint bars drop items | **Fixed** | Re-tested in every new screen; nothing is cut |
| UX2 codec shows `H` | **Fixed** | Per notes and device shot 79 |
| UX3 old picture while zapping | **Mostly fixed** | A 0.3 s gap remains (UX-H) |
| UX4 mono mixed font sizes | **Fixed for UI text** | 538 UI characters all in both atlases (`--check` passes; my own check finds 0 missing). Channel names still mix (UX-D) |
| UX5–UX12 | **Fixed** | UX5, UX6, UX7 re-tested by render in amber, mono, DOS 386 and green; others per notes |

---

## New findings: code and behaviour

### P1. Listen-only can leave the screen black for good after a crash
**Reproduced** (harness) · `tv.lua:121-134`, `4190` · **High** · Effort: small

The app reads the backlight brightness once, when the script starts, and treats it as "the original". Listen-only then writes `0`. If mpv dies while the screen is off, the next launch reads `0` as the original. That includes an `rc=139` crash like the one in the uiux12 incident, after which the launcher restarts the app automatically. From then on, "restoring" writes `0` again: after play and B, the log says `backlight restored 0`. The launcher doesn't restore the backlight either. The user is left on a black screen with sound only, and EmulationStation stays black after exit.

**Fix:**
1. Before turning the screen off, write the real brightness to `$HOME/.backlight_saved`.
2. At start, if that file exists, restore it and delete it. Never accept `0` as the original; use `max_brightness / 2` instead.
3. Have `tern-tv.sh` do the same restore in its exit trap, so a crash is covered even if the app never starts again.

### P2. Seven retro tests pass only because the retro renderer fails on Windows
**Reproduced** · `tv.lua:199`, `tests/mp_stub.lua:47-53` · **High** · Effort: small

Retro frames are written to the fixed path `/tmp/tern_frame.raw`, which the stub doesn't redirect:

- **On Linux** that path works, the retro screen is drawn as a bitmap, and these tests fail. They look for list text in the modern overlay, which is empty in retro: `test_any_key_skips_the_splash_immediately`, `test_appearance_rows_cycle_and_persist`, `test_custom_three_second_splash_stays_until_three_seconds`, `test_default_one_second_splash_shows_staged_checklist_and_progress`, `test_detail_off_keeps_the_compact_brand_card`, `test_retro_splash_has_idle_sleek_and_animated_loader` and `test_retro_picker_shows_line_time_and_y_hint`.
- **On Windows**, `/tmp` doesn't exist, so the write fails. The app then logs `retro bitmap render unavailable` and falls back to modern, and the tests pass. Pointing the frame path at a folder that doesn't exist made all seven pass on Linux too.

This means retro tests on your machine mostly exercise the fallback, not the retro screen. That is the same class of failure as the uiux12 incident, and the tests can't see it. The CI workflow runs on `ubuntu-latest`, so it would be red, but the repository has no remote, so it has never run.

**Fix:**
- Map the frame path into the test temp folder (stub `map_path`, or a `TERN_FRAME_PATH` variable).
- Make every retro test fail if `retro bitmap render unavailable` appears in the log.
- Rewrite the seven tests to read `_BITMAP_TEXTS`.
- Run the suite on Linux (WSL is enough) before each release.

### P3. The LuaJIT workaround covers one build and part of the code
`tv.lua:136-149`, `4227-4236` · Medium · Effort: medium

The uiux12 fix turns JIT off only for render functions, and only when `jit.version` is exactly `LuaJIT 2.1.0-beta3` (the hardware-decode bundle). The bug it works around is in ARM64 code generation, so it can strike any hot loop: pinyin matching, playlist parsing, `buildRows`. Upstream fixed two LDP/STP fusion bugs in 2025: issue 1056 in June and issue 1075 in August. That means older builds of the 2.1 branch, not just beta3, can be affected. I couldn't tell how old the stock mpv's `2.1.2` is.

**Fix:**
- The real fix is to rebuild the gate3a mpv bundle against a current LuaJIT v2.1, since you already build it yourselves.
- Check the stock mpv's LuaJIT commit date. If it predates August 2025, apply the same workaround to it.
- Until then, keep logging the impossible-type errors with tracebacks, as uiux12 does.

### P4. The sleep timer turns the screen back on in listen-only mode
**Reproduced** · `tv.lua:2933-2950` · Medium · Effort: small

With listen-only on and a 15-minute timer, the timer stops playback. Stopping restores the backlight to 204, and the app sits on the channel list at full brightness until someone presses a key. At night that is the opposite of what a sleep timer is for, and the handheld keeps running on battery.

**Fix:**
- Add a setting for what happens when the timer ends: `停止播放` / `退出 Tern TV` (back to EmulationStation, which has its own screen-off).
- In listen-only, keep the screen off after the timer.
- One minute before the end, show `即将停止 · 按任意键继续`.

### P5. Line check measures a different request from playback
`tv.lua:3432` · Medium · Effort: small

The probe calls `curl` with curl's own User-Agent and no Referer. Playback sends `Mozilla/5.0`, or the channel's own `#EXTVLCOPT`/`#EXTHTTP` User-Agent and Referer (18 channels in `iptvorg_us`, 5 in `iptvorg_zho`). Servers that block curl therefore report `超时` for lines that play fine, and the result now chooses the first line to play when no remembered line exists. `rtmp`, `rtsp` and `udp` lines (10 across my playlists) always fail the probe.

**Fix:**
- Pass `-A` and `-e` with the same values `apply_http_options` uses.
- Skip non-HTTP lines with `不支持测速` instead of marking them failed.
- See UX-C for the wording.

### P6. An automatic update moves the list back to the first row
**Reproduced** · `tv.lua:3785-3795` · Medium · Effort: small

With `自动更新节目源` on, I moved to row 9 of 央视付费频道 (风云足球). When the update finished, the list reloaded and focus jumped to row 1 (文化精品), with the toast `节目源已自动更新`. The tab is kept but the row isn't. Someone scrolling a long group loses their place without having done anything.

**Fix:** after the reload, find the focused channel again by key and group, as resume already does. Or defer the reload until the list has been idle for 10 s, or until the next time the list opens.

### P7. `tv.lua` has outgrown its own structure
Medium · Effort: large

`tv.lua` is now 4,242 lines. The main chunk has hit LuaJIT's limit of 200 local variables. The workarounds store functions in data tables: `state.find_channels`, `state.save_line_times`, `state.fastest_line_index`, `status.set_backlight_off`, `auto_update.run`. Every new feature makes the next one harder to add, and this is N8 getting worse.

**Fix:** split by feature, starting with the parts that have no screen of their own:
- `search.lua`, wrapping `pinyin`
- `linecheck.lua`
- `power.lua`: backlight, sleep timer, listen-only
- `autoupdate.lua`
- `overlays.lua`

`tv.lua` keeps state, keys and screens. Each module gets a small interface that the harness can load on its own.

### P8–P10. Low

| ID | Finding | Fix |
|---|---|---|
| P8 | `line_times.txt` never drops results older than 7 days; they are only ignored when read. Playlist URLs with rotating tokens make it grow without limit, and it is read in full at every start | Drop expired entries in `save_line_times` |
| P9 | The automatic update and the manual `Y 全部更新` can run at the same time. The manual path doesn't check `autoUpdateBusy`, so the same 8 files download twice and the last `mv` wins | Share one busy flag, and show `正在自动更新…` if the user starts a manual update meanwhile |
| P10 | N16 is still open: licence texts for Rockchip MPP, libdrm, libdisplay-info and the modified gptokeyb source | As in AUDIT-2 |

---

## UI and UX audit

### What works

- **Search is well built.** It reuses the add-source keyboard, so there is nothing new to learn. The live count (`找到 23 个频道`) appears while typing, and results show group and line count. Pinyin initials (`hn`, `cq`) work, and matching is fast: under 4 ms for 589 names, about 20 ms for the worst queries over 1,857 names on a desktop.
- **The list header now shows time and battery** without crowding the source name or group position.
- **The mascot fits in.** Sizes match between modern and retro, the side-panel glide is dimmed so it never competes with content, nothing is drawn over playing video, and the connecting card's loader is a nice touch.
- **Line check shows progress** (`测线 4/10`) and results stay on the line rows.
- **The `START 上一台` chip** appears only when there is a previous channel.
- **All nine play settings fit on one page** without scrolling.
- **Hint bars:** none of the bars in the new screens I rendered drops an item.

### Checked against the six rules in UI-UX.md

| Rule | Result |
|---|---|
| 1. One thing looks focused | **Pass** in every new screen |
| 2. Light blue means state | **Pass** |
| 3. Never colour alone | **Pass** |
| 4. Every wait shows what, how long, how to leave | **Partly.** Line check and connecting pass. Listen-only gives no notice before the screen goes dark (UX-F). The splash shows waiting that isn't real (UX-E) |
| 5. B goes back one step | **Pass** (search results → keyboard → list) |
| 6. Nothing below the Small size | **Pass** |

![UI evidence](audit3-ui-evidence.png)

### UX-A. Search is hard to reach
Medium · Effort: small

`搜索频道` is the sixth menu item, after `退出` (panel UX-A). Getting there takes START, five downs and A, seven presses before typing starts. Exit is normally last in a menu, and search is one of the most useful new features.

**Fix:**
- Put `搜索频道` first in the menu, or second after `节目源`.
- Add a direct key in the list. R2 is a candidate, but in the list L2/R2 currently change volume, so pick a key you're willing to repurpose.
- Remember the last query.

### UX-F. Listen-only gives no warning and no way to peek
Medium · Effort: small

Pressing A turns the screen black at once. Nothing says why or how to get the picture back, and zapping happens blind: the banner is drawn but can't be seen.

**Fix:**
- Show `只听模式 · 屏幕将在 3 秒后关闭 · B 停止` before turning the screen off.
- Wake the screen for 5 s on any key (banner and hints), then turn it off again.

### UX-B–UX-E, UX-G–UX-J. Low

| ID | Finding | Evidence | Fix |
|---|---|---|---|
| UX-B | **The mono side-panel glide falls apart.** The dim palette turns the outline off, and white on white hides the body and bill. What's left is a floating wing, tail and head | Panel UX-B (render) | Keep a light-grey outline for `mono_dim`, map W to the dither, or skip the decoration in mono |
| UX-C | **Line-check wording.** Every failure reads `超时`, including refused and not-found lines. IPv6 hosts show as `[2409`. The fastest line isn't marked, and results aren't sorted | Panel UX-C (render) | `超时` vs `失败`, `IPv6` for bracketed hosts, `最快` on the best line |
| UX-D | **Retro search results overflow.** `卫视频道 · 5 条` runs into the frame and cuts `条线路`. In mono, channel names with characters outside the 12 px atlas (for example `睢`) are drawn in the 16 px fallback | Panel UX-D (render, mono and amber) | Fit the right column with 8 px padding. In mono, draw names in the fallback size throughout, or add names from the current source to the atlas |
| UX-E | **The splash's progress is simulated.** The four steps and the bar advance on a timer, but everything is loaded before the first frame (startup is about 200 ms on the device). By default it adds 1 s per launch in amber, green and DOS 386 | Panel UX-E (render), `tv.lua:1258-1300` | Show the real state (all ✓ at once) for the branding time. Or keep only the logo and `按任意键进入`, and make the detailed card opt-in |
| UX-G | **Two hint rows disagree on the connecting card.** The card says `B 返回列表  → 换下一条线路`; the bar below says `B 返回  ←→ X 换线` | Render `m_zap_connecting` | Hide the bottom bar while the card is up |
| UX-H | **Small gap while zapping.** For 0.4 s the banner shows the new name over the old picture (the N5 wait). Then, from 0.4 to 0.7 s after loading starts, the banner disappears and the old picture is uncovered | Harness trace, 0.1 s steps | Draw the cover and banner as soon as the load starts. Mark the waiting banner as pending (`→ CCTV-2`) |
| UX-I | **Retro search leaves out the pinyin help line** that modern shows (`拼音可输入全拼…`) | Renders | Add it under the count, as in modern |
| UX-J | **The sleep timer is invisible once set.** There is no remaining time anywhere; `sleepDeadline` is stored but never shown | Code | Show `睡眠 23 分钟` in the info card and the banner |

---

## Engineering improvements

1. **Make the test run trustworthy first (P2).** Redirect the frame path, add a test that fails on retro fallback, and run on Linux. Push to a remote so the CI workflow actually runs.
2. **Persist every change the app makes to the device (P1).** The rule: anything written outside `$HOME`, like the backlight, is saved first and restored by the launcher. That covers the backlight now and anything similar later.
3. **Rebuild gate3a mpv with a current LuaJIT (P3).** That fixes the cause instead of switching JIT off function by function.
4. **Split `tv.lua` (P7)**, starting with the modules that have no screen.
5. **Keep the soak test.** The 2-hour soak with induced outages was the most convincing evidence in this round. Repeat it with hardware decode on, since the `rc=139` crash came from that bundle.

## Suggested new features

| Feature | Why | Effort |
|---|---|---|
| **EPG now/next** | Still the biggest missing piece for a TV app. Both main sources advertise one (`x-tvg-url` in `guovin_full` and `iptvorg_zho`), and 1,619 entries in `guovin_full` carry `tvg-id`. Let `update_sources.sh` turn the XMLTV into a small `now/next` file per `tvg-id` for 24 h, so Lua never parses XML | Large |
| **After sleep: exit to EmulationStation** | Completes P4; the handheld then follows ES's own screen-off | Small |
| **Search from the list, with history** | Completes UX-A; the last 5 queries as chips under the keyboard | Small |
| **Check lines for all favourites** | Run line check on favourites after an automatic update, so the first line chosen is good before anyone presses play | Medium |
| **Export / import favourites** | `收藏` saved as `favorites.m3u` in `/storage/roms/TV/`, so they survive a reinstall and appear as a source | Small |
| **Favourites order** | Move a favourite up or down with L1/R1 in 收藏 | Small |
| **Peek in listen-only** | Completes UX-F | Small |

## Suggested order

| Step | Items | Why |
|---|---|---|
| 1 | P1, P2 | One can brick the screen; the other hides retro regressions |
| 2 | P4, P5, P6, UX-A, UX-F | Small fixes that make the new features behave as people expect |
| 3 | P3 | Rebuild the hardware-decode bundle |
| 4 | P7, with the Low items and EPG | EPG is much easier once search, line check and power live in their own modules |

## Device checks

1. Turn on listen-only, start a channel, then kill mpv (`kill -9`). Relaunch from ES: is the screen back (P1)?
2. Turn on listen-only with a 15-minute sleep timer and let it run out: what is on screen afterwards (P4)?
3. Run line check on a channel that has `#EXTVLCOPT:http-user-agent` lines and compare with playback (P5).
4. Turn on automatic update, scroll to row 20 of a group, and wait for the update to finish (P6).
5. Type a 6-letter pinyin query in search with `guovin_full` loaded and note any lag.
6. Print `jit.version` from the stock mpv and find its build date (P3).
7. Run `python tests/run_tests.py` under WSL or another Linux to confirm the 7 failures (P2).

## Sources

- [LuaJIT ARM64 LDP/STP fusion fix (issue 1075), Tarantool backport, Aug 2025](https://lists.tarantool.org/tarantool-patches/20250827091711.13681-1-skaplun@tarantool.org)
- [LuaJIT ARM64 LDP/STP misaligned fusion fix (issue 1056), Tarantool backport, Jun 2025](https://lists.tarantool.org/tarantool-patches/20250626151224.27925-1-skaplun@tarantool.org)
