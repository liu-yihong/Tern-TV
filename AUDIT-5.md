# Tern TV — audit V5

**Audited:** git `c8b5e2f`, build `tern-tv-beta-20261218-uiux15` (`Tern TV 2026.12.18 (uiux15)`), 2026-12-18.
**Compared with:** [AUDIT-4.md](AUDIT-4.md) (git `49e03b4`, `uiux14`).

## Summary

Every AUDIT-4 item except the licence texts is fixed. The biggest change is structural: `tv.lua` is split into seven modules and is down to 3,170 lines. LuaJIT now has room for 111 more top-level variables (I confirmed: 111 load, 112 fail), where V4 had 4. The new modules write no globals. The full suite, now **291 tests, passes on Linux** with nothing skipped.

Nothing High is open. The two Medium findings:

- **S1:** the analog sticks wake the dark screen and extend the sleep timer. Playback deliberately ignores the sticks because of drift, but the new night-time code runs before that filter. A drifting stick can keep the device playing all night.
- **S2:** a source added by link is a one-time download. It never refreshes, adding it again makes a duplicate, and there is no way to remove a source in the app.

| | High | Medium | Low |
|---|---:|---:|---:|
| Code and behaviour (S) | 0 | 2 | 2 |
| UI and UX (UX-) | 0 | 0 | 3 |

## How this was checked

- I copied the repository at `c8b5e2f` and ran the suite on Linux (lupa 2.9, LuaJIT 2.1): **291 tests, OK**.
- I re-tested AUDIT-4 findings independently with the harness and the real `guovin_full` playlist.
- I re-checked earlier fixes after the module split: zap cover and banner, crash-safe backlight, focus after an automatic update.
- I measured the local-variable headroom by appending top-level locals to `tv.lua`.
- I rendered 35 screens in modern, amber, mono and DOS 386, including the sources screen, update failures, first-run failure, the maintenance tab, groups and the failure dialog.
- I read `docs/audit4-remediation.md` and the uiux15 release notes.
- **Not done:** nothing was run on the handheld, and no project file was changed.

---

## Status of AUDIT-4

| ID | Status | How I know |
|---|---|---|
| R1 one key cancels the sleep timer | **Fixed** | Re-tested: a key during the warning re-arms the full 15 minutes (`睡眠已延长 15 分钟`), and the timer then fires on time |
| R2 `tv.lua` near the local limit | **Fixed** | 3,170 lines; headroom 111 (verified); 7 modules with no global writes |
| R3 exit lights ES | **Fixed** (documented) | The `睡眠结束后` description now says exiting lights the screen |
| R4 licence texts | **Open** | Unchanged: gptokeyb source and full runtime texts |
| UX-K wake key also acts | **Fixed** | Re-tested: the first ↓ in the dark only wakes the screen (no load), the next one acts, and B still stops at once |
| UX-L sleep warning flashes the screen | **Fixed** | Re-tested: brightness stays 0; volume fades 80 → 72 → 64 → … → 0 over the minute and is restored afterwards |
| UX-M cut-off descriptions | **Fixed** | Render: all fit in amber, mono and DOS 386 |
| UX-N mono mixed sizes | **Fixed** | Render: every channel name is 16 px |
| UX-O `画质优先` values | **Fixed** | Render: `关` / `开` |
| UX-P splash bar always 100% | **Fixed** | Render |
| UX-Q hint bar blinks | **Fixed** | Trace: hidden from the first zap press |
| UX-R `睡眠结束后` with timer off | **Fixed** | Render: dimmed, with `（需开启睡眠定时）` |
| UX-S `Y 大小写` in search | **Fixed** | Render: hint gone in modern and retro |

---

## New findings: code and behaviour

### S1. The analog sticks wake the dark screen and extend the sleep timer
**Reproduced** (harness) · `tv.lua:2836-2855`, `power.lua:ambient_key` · Medium · Effort: small

During playback, the sticks (raw keys `i`/`k`/`j`/`m`) are ignored, so that a drifting stick can't change channels. The comment says so. But `Power.ambient_key()` now runs *before* that filter, and its own comment notes it also covers the stick keys. So a stick event:

- **during the sleep warning** extends the timer: the log shows `sleep timer extended by key: k -> 15 min`. With a drifting stick the timer may never fire.
- **in listen-only with the screen off** wakes it to full brightness: `listen-only: screen woken for 5 s`. With drift, that happens again and again through the night.

Normal playback is unaffected: a stick press there still does nothing.

**Fix:** in `key_handler`, drop `i`/`k`/`j`/`m` while playing *before* `Power.ambient_key()`, so the sticks never wake the screen or extend the timer. Add the stick keys to the UX-K and R1 tests as keys that must have no effect.

### S2. Sources added by link are one-time snapshots
`tv.lua:source_add_submit`, `source_add_unique_dest`, `autoupdate.lua` · Medium · Effort: medium

`添加节目源` with an `http(s)` link downloads the file once into `/storage/roms/TV/` (as its own name, or `net_<time>.m3u`), and the link isn't stored anywhere. As a result:

- **It never refreshes.** `Y 全部更新` and the automatic update only fetch the eight built-in sources. A personal or community playlist whose stream addresses rotate goes stale, and its lines stop working.
- **Re-adding the link to refresh it creates a duplicate:** `name_2.m3u`, then `name_3.m3u`.
- **There is no way to remove a source in the app.** The sources screen offers only `A 使用  X 添加  Y 全部更新`, so a bad or duplicate source stays until the file is deleted over SSH.

**Fix:**
1. Record each link source as `name<TAB>url` in `$HOME/sources_links.txt`, and let the update refresh those too. `update_sources.sh` can read the file, since it already handles one name and URL at a time.
2. Re-adding a known URL replaces its file instead of making `_2`.
3. Add `SELECT 删除` on the sources screen for user-added files, with a confirmation that names the file. Keep the built-in eight protected, or let them be hidden instead.

### S3–S4. Low

| ID | Finding | Fix |
|---|---|---|
| S3 | `tv.lua` still defines 21 global functions (`draw_play_overlay`, `ModernUI`, `toggle_fav` …), kept as compatibility wrappers for tests. The modules themselves are clean | Move the tests to the module interfaces, then make the wrappers local |
| S4 | R4/P10 still open: modified gptokeyb source and per-library texts for the copied runtime | As before |

---

## UI and UX audit

### What works

- **The night-time flow is right now.** In listen-only, the screen stays dark through the warning and the volume fades out. A key extends the timer and says so, and the first press in the dark only wakes the screen.
- **Settings read cleanly in every theme.** One-line descriptions fit, and the dependent `睡眠结束后` row is dimmed with its reason while the timer is off.
- **Mono is consistent:** channel names are all 16 px, and chrome stays 12 px.
- **Search and the splash are tidier.** No misleading hint, no fake progress.
- **Zapping is calm:** the hint bar goes away on the first press and the cover and `→ name` banner take over.

### Checked against the six rules in UI-UX.md

| Rule | Result |
|---|---|
| 1. One thing looks focused | **Pass** |
| 2. Light blue means state | **Pass** |
| 3. Never colour alone | **Pass** (the dimmed row also says why) |
| 4. Every wait shows what, how long, how to leave | **Pass**, except the update failures below, which say what failed but not what to do (UX-T) |
| 5. B goes back one step | **Pass** |
| 6. Nothing below the Small size | **Pass** |

![UI evidence](audit5-ui-evidence.png)

### UX-T–UX-V. Low

| ID | Finding | Evidence | Fix |
|---|---|---|---|
| UX-T | **Update failures don't help.** On first run, a failed download says `更新失败：无法获取新列表。原节目源仍可使用`, but there is no source yet. When all 8 sources fail, the sources screen shows the same sentence, with no hint that the network is the likely cause | Render (panels above), `autoupdate.lua:88`, `137` | First run: `下载失败。请检查网络后重试，或选 输入链接。` All failed: `8 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。` Some failed: name how many |
| UX-U | **A wake in the dark is at full brightness.** Waking the listen-only screen, or extending the timer from the dark, lights it to the saved level (204) for 5 s. That is the brightest moment of the night | Harness | Peek at a lower level (say 30% of the saved value); stopping still restores the full level |
| UX-V | **The splash has a gap where the bar was.** Removing the 100% bar left an empty band between the checklist and `按任意键立即进入` (amber, green) | Render | Move the footer up, or centre the card vertically |

---

## Engineering improvements

1. **Run the 2-hour soak with hardware decode on.** It is still outstanding since uiux13 changed the LuaJIT inside that mpv, and the longest run so far is the 15-minute sleep test.
2. **Push to a remote** so CI runs the suite on Linux; it would be green today (291/291).
3. **Make the compatibility globals local (S3)** once tests use module interfaces.
4. **Next extraction from `tv.lua`:** the list, modal and splash renderers for both themes are most of what remains in its 3,170 lines.

## Suggested new features

| Feature | Why | Effort |
|---|---|---|
| **Refreshable link sources, with remove** | Completes S2 | Medium |
| **Source freshness in the sources screen** | `guovin_full` hasn't changed since 2026-08-27 (see `epg-investigation/`), and nothing in the app shows that. Show each source's last download date and when its content last changed (`3 天前更新 · 113 天未变化`), so stale sources are visible | Small |
| **Sleep fade in every mode** | The new fade only runs in listen-only. A gentle fade before the stop is nicer with the picture on too | Small |
| **Favourites export / import and order** | Unchanged from V3/V4; favourites are still lost on reinstall and appear in the order they were added | Small |
| **Check lines for all favourites** after each update | Unchanged from V4 | Medium |
| **Backup settings** to `/storage/roms/TV/tern-backup/` from 维护 | Unchanged from V4 | Small |

The programme guide stays deferred. If you revisit it, `epg-investigation/guide_report.sh` measures your real sources and candidate guides on the handheld.

## Suggested order

| Step | Items | Why |
|---|---|---|
| 1 | S1 | Small and affects the night-time features you just finished |
| 2 | S2 with source freshness | The main remaining gap in source management |
| 3 | UX-T, UX-U, UX-V | Copy and layout, about an hour together |
| 4 | Hardware soak, CI remote, S3 | Engineering hygiene |

## Device checks

1. In listen-only with the screen dark, nudge the left stick: does the screen wake (S1)?
2. With a 15-minute sleep timer, nudge the stick during the last minute: is the timer extended (S1)?
3. Add the same playlist link twice from `添加节目源`: do you get a `_2` copy (S2)?
4. Turn Wi-Fi off and run `Y 全部更新`: read the message (UX-T).
5. Run the 2-hour soak with hardware decode on and Wi-Fi drops.
