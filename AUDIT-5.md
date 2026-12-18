# Tern TV — audit V5

**Audited:** git `c8b5e2f`, build `tern-tv-beta-20261218-uiux15` (`Tern TV 2026.12.18 (uiux15)`), 2026-12-18.
**Compared with:** [AUDIT-4.md](AUDIT-4.md) (git `49e03b4`, `uiux14`).
**Revised:** 2026-12-18, adding the three items you asked for: an adoptable licence package (L), removing a wrong line from a channel (F1), and full and lean release zips (F2). Revised again the same day: L1 guide for replacing gptokeyb, and Tern TV's own licence set to **GPL-3.0-or-later**. See "Requested additions".

## Summary

Every AUDIT-4 item except the licence texts is fixed. The biggest change is structural: `tv.lua` is split into seven modules and is down to 3,170 lines. LuaJIT now has room for 111 more top-level variables (I confirmed: 111 load, 112 fail), where V4 had 4. The new modules write no globals. The full suite, now **291 tests, passes on Linux** with nothing skipped.

Nothing High is open. The two Medium findings:

- **S1:** the analog sticks wake the dark screen and extend the sleep timer. Playback deliberately ignores the sticks because of drift, but the new night-time code runs before that filter. A drifting stick can keep the device playing all night.
- **S2:** a source added by link is a one-time download. It never refreshes, adding it again makes a duplicate, and there is no way to remove a source in the app.

| | High | Medium | Low |
|---|---:|---:|---:|
| Code and behaviour (S) | 0 | 2 | 2 |
| UI and UX (UX-) | 0 | 0 | 3 |

**Requested additions** (specified in this revision, not findings):

- **L:** an adoptable licence package, with the ready-to-use files in `licensing-proposal/`. The main step is to stop shipping the vendor gptokeyb binary; **L1** is a step-by-step guide for checking PortMaster's gptokeyb on your device and choosing the replacement. Tern TV's own code is licensed **GPL-3.0-or-later**.
- **F1:** hide a line that turns out to be a different channel, from the line picker. It survives playlist updates and can be restored.
- **F2:** build every release as a full zip (27.3 MB, with your hardware-decode mpv) and a lean zip (about 3.7 MB, where 硬件解码 is greyed out).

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
| S4 | R4/P10 still open: modified gptokeyb source and per-library texts for the copied runtime | Adopt the licence package in **L** below |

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

## Requested additions

### L. Licence package you can adopt (closes S4)

The complete plan, with ready-to-paste `THIRD_PARTY.md` text, is in **`licensing-proposal/README.md`**. It isn't legal advice. Four gaps remain open today. The plan in short:

| Gap | Adopt |
|---|---|
| `bin/gptokeyb` is the vendor firmware binary with your 4-byte patch, and its source isn't public | **Stop shipping it.** Check PortMaster's gptokeyb on the device and pick a replacement using the guide in **L1** below |
| 65 Ubuntu libraries in `gate3a-mpv/lib/` ship without licence texts | Run **`collect_runtime_licenses.sh`** in the bundle workflow. It writes each library's Debian copyright file and a `LIBRARIES.tsv` into `gate3a-mpv/licenses/runtime/`, and fails the build if one is missing. Tested here on Ubuntu 24.04 libraries, including a dpkg diversion. Optionally build mpv without X11, Wayland and PulseAudio, which should drop a large part of those libraries |
| GPL/LGPL binaries ship with pins but no source and no written offer | Publish `tern-tv-<build>-source.tar` next to each full zip (upstream tarballs at the pins, patches, scripts, Ubuntu source packages). Ship **`SOURCE.txt`** (template provided) pointing to it, with a three-year written offer as a fallback |
| Tern TV's own code has no licence | **Decided: GPL-3.0-or-later.** Add the GPL-3.0 text as `LICENSE`, an SPDX header to each file you wrote, and a licence note in `README` and `THIRD_PARTY.md` (ready text and headers in `licensing-proposal/README.md` §4). The glyph atlases stay OFL-1.1 and `pinyin_data.lua` keeps its MIT notice |

`build_release.py` should then require `LICENSE` (GPL-3.0) and `SOURCE.txt` in both zips, check for the SPDX header in every `src/*.lua`, and `LIBRARIES.tsv` in the full zip. The GPLv2 text should move into `assets/licenses/`, because today it is copied out of the hardware bundle and a lean build would lose it. With gptokeyb option A, the **lean zip ships no third-party GPL binaries at all**.

### L1. gptokeyb: how to replace the vendor binary

**Why it has to go.** `bin/gptokeyb` is the firmware's binary with your 4-byte patch. It is GPL-2.0-or-later, so recipients are entitled to its source. That source includes the vendor's `ArcadeExit` handler, which isn't public, so you can't supply it. Whatever you ship instead, `THIRD_PARTY.md` has to describe it exactly: the source you point to must build the binary you ship. A byte-identical rebuild of the vendor binary from public code isn't possible, because the vendor code isn't in it.

**Step 1 — Check PortMaster's gptokeyb on the handheld** (over SSH, about 15 minutes, nothing installed):

| # | Check | Command or action | Pass |
|---|---|---|---|
| 1 | It is installed | `ls -l /roms/ports/PortMaster/gptokeyb* /storage/roms/ports/PortMaster/gptokeyb*`; `cat …/PortMaster/control.txt` (where ports get `$GPTOKEYB`) | A `gptokeyb` (and maybe `gptokeyb2`) exists |
| 2 | It runs on this firmware | `file gptokeyb` → aarch64; `ldd gptokeyb` → no "not found" (needs SDL2; gptokeyb2 also needs libevdev) | All libraries resolve |
| 3 | Switchable test | Temporarily change one launcher line to `GPK_BIN="${TERN_GPTOKEYB:-$GAMEDIR/bin/gptokeyb}"`, then launch with `TERN_GPTOKEYB=/roms/ports/PortMaster/gptokeyb` | `launcher.log` shows `gptokeyb_bin=…/PortMaster/gptokeyb` |
| 4 | Every mapping in `tern.gptk` | A, B, X, Y, L1, R1, L2, R2, START, SELECT, D-pad tap and **hold-repeat**, both sticks (list moves; in playback the sticks do nothing) | Same behaviour as today |
| 5 | **The old crash** | Press BACK/M-Fn (button 17) alone, then hold it, in the list and in playback | No `gptokeyb exited rc=139` in the log |
| 6 | Kill switch | You export `HOTKEY=guide`. Press SELECT+START and BACK+START during playback | mpv is **not** killed |
| 7 | Short soak | Ten minutes of normal use | No `gptokeyb exited` lines |

**Step 2 — Decide by the result:**

| Result | Do this | What you ship | What `THIRD_PARTY.md` says |
|---|---|---|---|
| All seven pass | **A. Use PortMaster's gptokeyb as is** | Nothing | §1 "not shipped" (text in `licensing-proposal/README.md`) |
| PortMaster isn't installed on some target devices, but its gptokeyb passes where it is | **B. Build it yourself, unmodified** | Your build of `PortsMaster/gptokeyb` at a pinned commit, from your GitHub Actions workflow | "Built from … at commit X, unmodified", with its source in the source archive |
| A check fails on something small (for example button 17, or a NULL setting) | **B′. Patch PortMaster's source** | Your build with a small, real source patch (for example ignore button 17, or check the value before using it) | "Built from … at commit X with `gptokeyb-tern.patch`", with the patch and source in the archive. This is then a genuinely modified PortMaster gptokeyb |
| gptokeyb fails in ways that aren't small | Try **gptokeyb2** (it describes itself as backwards-compatible), then A or B | As above | As above |
| Nothing works | **C.** Keep the patched vendor binary on your own device only | Not in public zips | — |

The launcher's search order then becomes: PortMaster's copy → your bundled build (B/B′) → firmware `/usr/bin/gptokeyb`, with a log warning that BACK may crash it. A snippet is in `licensing-proposal/README.md`.

### F1. Remove a wrong line from a channel

**Problem.** Some playlists list a line under the wrong channel: `CCTV-5` line 3 actually shows another station. Today the only remedies are to keep skipping it, or to edit the `.m3u`, which the next update overwrites.

**Design.**

| Part | Behaviour |
|---|---|
| **Entry point** | In the line picker (`线路选择`, opened with X), add **`SELECT 隐藏线路`** to the hint bar. SELECT is unused in the picker today (`picker_key` handles ↑↓, L1/R1, Y, A, B, START, X) |
| **Confirmation** | `隐藏 CCTV-5 的线路 3？` / `112.30.73.119 · 以后不再显示，也不会自动换到这条线路。可在 设置 → 维护 → 已隐藏线路 恢复。` with buttons `取消` (focused) and `隐藏`, using the same `state.confirm` dialog as `清除记忆线路` |
| **On the last line** | The dialog adds `这是最后一条线路，隐藏后 CCTV-5 会从列表中消失。` |
| **After hiding** | Toast `已隐藏线路 3，还剩 9 条`. The picker stays open on the next line, and its title reads `10 条线路 · 已隐藏 1` |
| **Persistence** | `$HOME/hidden_lines.txt`, one `channel key<TAB>URL` per line, written with `Util.write_atomic`. It is a separate file, so playlist updates and `恢复默认设置` don't wipe it |
| **Matching** | Hide a line when its key matches and either the exact URL matches, or the URL without its query string (`?…`) matches. Many IPTV lines rotate tokens in the query, and the second rule keeps the line hidden after an update |
| **Where it applies** | Filter `channels` before every `lib.buildRows(...)` call (`tv.lua` lines 93, 225, 250 and 356). Then the list, the picker, line counts, `row_mode=line`, failover (`try_next_line`), `最快` and the line-check order all simply never see the line. Rows merged across groups share the same key, so the line disappears from every group at once |
| **Remembered line** | If the hidden URL is the channel's remembered line (`goodlines[key]`), clear it, as the failure path already does |
| **Restore** | Settings → 维护 → **`已隐藏线路`**, value `N 条`. It opens a list of `CCTV-5 · 112.30.73.119` rows with `A 恢复` and `B 返回`, built like the existing `隐藏分组` screen |
| **Retro themes** | Same strings and keys, drawn by the bitmap picker and modal code |

**Tests to add:**
- Hiding removes the line from picker, list count and failover.
- It survives a source reload with a new query string.
- The last line removes the row.
- Restore brings it back.
- A hidden remembered line clears `goodlines`.
- Both renderers show the hint and the dialog.

### F2. Two release zips: full and lean

**Measured (uiux15 zip, 27.34 MB):** `gate3a-mpv/` takes **23.63 MB** of it (54 MB uncompressed, 78 libraries). Fonts take 3.01 MB, Lua 0.42 MB, everything else 0.28 MB. A lean zip should therefore be **about 3.7 MB**.

**Design.**

| Part | Change |
|---|---|
| **Build** | `tools/build_release.py --variant full\|lean\|both` (default `both`). Lean leaves out every `ports/tern-tv/gate3a-mpv/…` entry and the bundle-only licence texts. `payload()` no longer fails when the bundle is absent for a lean build |
| **Names** | `tern-tv-<build>-full.zip` and `tern-tv-<build>-lean.zip`, each with its own `.zip.sha256`. `release/SHA256SUMS` and the release notes list both, with sizes |
| **Manifest and checks** | `manifest.json` gains `"variant"`. `REQUIRED_ARCS` and `EXEC_ARCS` become per-variant, since the full list includes `gate3a-mpv/bin/mpv`. `verify_release()` fails a lean zip that contains any `gate3a-mpv/` path, and a full zip that lacks the bundle |
| **Launcher** | Always export whether the bundle is present: `TERN_HWDEC_BUNDLE=1/0` (`[ -x "$HW_BUNDLE/bin/mpv" ]`). Today `HW_AVAILABLE` is only computed when hardware decode is requested. The existing fallback (`hwdec requested but bundle missing`) stays |
| **App** | When `TERN_HWDEC_BUNDLE=0`, the `硬件解码（实验）` row is dimmed (the same style as `睡眠结束后（需开启睡眠定时）`) with the value `不可用` and the description `精简版不含硬件解码组件；需要时请安装完整版。` ←/→ shows `精简版不支持硬件解码` and **doesn't change the saved setting**, so installing the full zip later restores it. 关于 shows `完整版` / `精简版` next to the build |
| **Switching variants** | Unzipping lean over a full install leaves `gate3a-mpv/` in place, and the app reports full because it goes by the folder, not the zip. Add to `INSTALL.txt`: `换成精简版：删除 ports/tern-tv/gate3a-mpv/ 文件夹。` |

**Tests to add:**
- Build both variants into a temp folder and verify each.
- The lean zip has no `gate3a-mpv/` path but has `GPL-2.0.txt`, `LICENSE` and `SOURCE.txt`.
- With `TERN_HWDEC_BUNDLE=0`, the row is dimmed and ←/→ leaves `settings.hwdec` unchanged in both renderers.
- The launcher exports the flag (the bash probe that already runs on Linux).

---

## Engineering improvements

1. **Run the 2-hour soak with hardware decode on.** It is still outstanding since uiux13 changed the LuaJIT inside that mpv, and the longest run so far is the 15-minute sleep test.
2. **Push to a remote** so CI runs the suite on Linux; it would be green today (291/291).
3. **Make the compatibility globals local (S3)** once tests use module interfaces.
4. **Next extraction from `tv.lua`:** the list, modal and splash renderers for both themes are most of what remains in its 3,170 lines.

## Suggested new features

| Feature | Why | Effort |
|---|---|---|
| **Refreshable link sources, with remove** | Completes S2. F1 hides single *lines*; this removes whole *sources* | Medium |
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
| 2 | F1, then S2 with source freshness | F1 is self-contained; together they cover wrong lines and stale or unwanted sources |
| 3 | L and F2 together | Both touch `build_release.py`, the launcher and `THIRD_PARTY.md`. The lean zip with PortMaster's gptokeyb is the easiest one to make fully compliant |
| 4 | UX-T, UX-U, UX-V | Copy and layout, about an hour together |
| 5 | Hardware soak, CI remote, S3 | Engineering hygiene |

## Device checks

1. In listen-only with the screen dark, nudge the left stick: does the screen wake (S1)?
2. With a 15-minute sleep timer, nudge the stick during the last minute: is the timer extended (S1)?
3. Add the same playlist link twice from `添加节目源`: do you get a `_2` copy (S2)?
4. Turn Wi-Fi off and run `Y 全部更新`: read the message (UX-T).
5. Run the 2-hour soak with hardware decode on and Wi-Fi drops.
6. Run the seven gptokeyb checks in L1 and pick the matching row of its decision table.
7. After F1: hide a wrong line, run `Y 全部更新`, and confirm it stays hidden. Then restore it from 维护.
8. After F2: install the lean zip into a clean `ports/tern-tv/`. `硬件解码` shows `不可用`, playback uses stock mpv, and the launcher log shows `TERN_HWDEC_BUNDLE=0`.
