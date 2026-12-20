# Tern TV — audit V7

**Build:** git `757d95b`, `uiux29` (`Config.APP_SEQ = 29`, 2026.12.31), audited 2026-12-20.
**Scope:** everything since V6 (`d47293e`, `uiux23`): the AUDIT-6 fixes, "What's New", 7-day watch stats, hardware volume keys, the modern log-scroll fix, and the boot-time clean-up for devices updated by older updaters. About 3,900 lines changed in 34 files.
**Method:**
- Ran the full suite on Linux from a clean copy outside your folder: **625 tests, OK (22 skipped)**.
- Static checks, including the new FFI `statvfs` struct against glibc's layout.
- Re-ran every V6 reproduction against the new code: goodbye frames, the updater order, redaction, the mute badge.
- Code review of the changes.
- Screenshots of the changed screens in all five themes, from the harness running the real Lua.

No device runs; no project files were changed.
**Evidence:** `audit7-ui-evidence.png` (labelled), plus raw sheets in `audit7-evidence/`.

## Summary

**All seven V6 findings and all four V6 UI items are fixed**, along with most of the hygiene list. Two V6 suggestions were added: What's New and watch stats. This is the cleanest audit so far: **no Medium findings.**

What's left is small:

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| U1 | Low | DOS 386 goodbye: the "wipe" is invisible (blue painted on blue), so the first 0.25 s is a plain blue screen | 2 lines |
| U2 | Low | A staged hardware bundle is marked ready *before* the app is committed; quitting or losing power in between gives a new bundle with the old app | move one marker |
| U3 | Low | uiux29's update notes don't warn uiux28 users about the false 更新未完成 their old updater shows; notes are written for developers | text |
| U4 | Low | `README.md` (254 KB) and `INSTALL.txt` (483 lines) have become release logs, and about 375 KB of internal docs ship in every zip and update download. The About QR sends users to that README | docs + one build rule |
| U5 | Low | After a bundle update, the old bundle is deleted with a blocking `rm -rf` on the Lua thread | async call |
| U6 | Polish | Retro About footer lacks `Y 查看更新内容` and orders hints differently from modern | text |
| U7 | Polish | The current build's What's New disappears once a check finds a newer release | keep notes per build |

**Device check to add:** press the *physical* volume buttons during playback. The test injected key events; if the firmware also handles those buttons, one press would change the volume twice.

---

## 1. Status of V6

| V6 item | Status | How verified |
|---|---|---|
| **T1** goodbye frozen | **Fixed.** The tick now redraws | Over one second: modern 11, amber 10, DOS 386 6, mono 5 distinct frames (V6: 1 each). The DOS wipe itself is still invisible (U1) |
| **T2** half-applied update | **Fixed.** Commit last: fetch → stage bundle → stage app; a failure after `stage-bundle` removes `gate3a-mpv.new` and the staged `SOURCE` | Code; `test_audit6_updater.py`. A narrow window remains (U2) |
| **T3** diagnostics leak | **Fixed.** New `redact_diagnostics_text` keeps only scheme, host, port and file extension | Tested 12 forms on the real function: Xtream `/live/u/p/1.ts` → `http://line.example.tv:8080/…/*.ts`; `/movie/`, `/series/`; `user:pass@`; query tokens; RTMP keys; IPv6 hosts; upper-case schemes; URLs inside log lines. Plain text stays readable |
| **T4** leftovers | **Fixed.** One `.part` per SHA-256, zips deleted after use, `clean_parts`, and `gate3a-mpv.old` plus legacy files removed after a passed trial (and for devices updated by older updaters) | Code; tests. See U5 for *how* it deletes |
| **T5** stale `SOURCE.txt` | **Fixed.** `stage-bundle` stashes the full zip's `SOURCE.txt`; app-only updates use the new `SOURCE-full.txt`; `--verify` checks they match | Code; build checks |
| **T6** auto check skipped | **Fixed.** Also runs when playback stops or the list returns | Code (`auto_check_on_list`, three call sites) |
| **T7** R2 closes About | **Fixed.** L2/R2 now change the volume in About | Code |
| **UX-W** mute badge | **Fixed** in all five themes | Screenshots |
| **UX-X** credits | **Fixed.** Two-line rows; the licence is on the first line | Screenshots |
| **UX-Y** mascot on lines | **Fixed.** Inside the card or below the rule | Screenshots |
| **UX-Z** copy | **Fixed.** Overview now says `许可：GPL-3.0-or-later · 见“许可”`; quit dialog falls back to `resume.txt`; manual rollback shows `已回退到 …` | Screenshots; code |
| Hygiene | **Done.** `statvfs` via FFI (struct is 112 bytes with the same field offsets as glibc on 64-bit Linux); old-version sound cache pruned; quit sound waits for the player with a 600 ms cap; midnight-spanning watch sessions split per day | Code; a C `offsetof` check |
| Suggestions | **What's New** (one-time dialog after an update, plus About → Y) and **7-day watch stats** (`观看：今天 48 分 · 本周 …`) added. Issue QR not added. Radio deferred; `radio-stations.m3u` is in the folder but not committed to git | Screenshots |
| Static | No globals written; all shell scripts pass `bash -n`; `tv.lua` 2,400 lines with **64** spare locals (V6: 65) | — |

---

## 2. Findings

### U1 · Low — The DOS 386 goodbye wipe is invisible

`bootseq.lua:266–269`: for t < 250 ms the DOS goodbye fills the screen top-down with `'bg'`, the theme's own blue, on a fresh canvas that is already blue. Nothing else is drawn underneath. So after 退出 the screen turns plain blue for a quarter second, then cuts to the black `Saving settings … OK` terminal (evidence row 2: identical frames at 0, 0.1 and 0.2 s).

**Fix:** draw the list (or keep the last list frame) first, then wipe with black:
```lua
if t < 250 then
  draw_list_frame(c)                                   -- what was on screen
  c:fill_hex(0, 0, 512, math.floor(384 * t / 250), '000000')
  return
end
```
**Test:** at t = 100 ms, the top rows are black and the lower rows still show the list.

### U2 · Low — A staged bundle can be swapped in without its app

`stage-bundle` ends by writing `gate3a-mpv.new/.ready` (`selfupdate.sh:157`). `stage-app` then unpacks, verifies and commits the slot, which takes a few seconds on the SD card. The stub swaps in any `.ready` bundle at the next launch (`stub.sh:22`). If the app is quit or the battery dies during `正在校验和安装…` after `stage-bundle`, the next launch runs the **new bundle with the old app**: the same mismatch T2 removed, in a smaller window.

**Fix:** let `stage-bundle` write `.staged`, and have `stage-app` rename it to `.ready` *after* its own commit rename. The stub keeps swapping only on `.ready`. A `.staged` left by an interrupted run is removed by the next `stage-bundle`.

### U3 · Low — The uiux29 notes leave uiux28 users guessing

`tern-update.json` for uiux29:
> 修复更新界面在校验阶段误报失败的问题：更新脚本改用哈希比较，并按标准输出判断成功。 / 升级到 uiux29。

A uiux28 device reads these notes in the "new version" dialog, then runs its *old* updater, which still shows the false `更新未完成 … 当前版本不受影响` (your own Task-92 record confirms it). The notes don't tell them that restarting completes the update. The wording is also for developers.

**Suggested notes_zh:**
1. `修复：更新完成后可能误报“更新未完成”。`
2. `从 uiux28 更新时仍可能看到这条提示：重启 Tern TV 即可使用新版本。`

**For future releases:** write notes for users. Say what they will notice, not how it was fixed. Keep each line to about 30 characters, because the dialog shows at most three.

### U4 · Low — README and INSTALL have turned into release logs

| File | Size | What it is now |
|---|---|---|
| `README.md` | 612 lines, **254 KB** | Opens with release IDs, CI run numbers and hashes for uiux28 and uiux29. It is the GitHub front page, and **the About QR code sends new users there** |
| `deploy/INSTALL.txt` | **483 lines**, 32 KB | Shipped in the zip root. Most of it is per-release publication records ("UIUX29 PUBLISHED … release 489600798 …"), and it contradicts itself (`uiux29 published example; uiux28 is the latest published build`) |
| `docs/` | 63 files, 643 KB (**279 KB compressed**) | Audit and remediation records, shipped in both zips |

About **375 KB compressed, 9 % of the lean zip**, is internal records. The lean zip is also the in-app update download, so every update carries them. Only `ports/tern-tv/**` is installed; the rest is downloaded and thrown away.

**Fix:**
- **README:** ≤ 1 screen covering what Tern TV is, a screenshot, install, update, licence, and links. Move status and release history to `CHANGELOG.md` and `docs/releases/`.
- **INSTALL.txt:** ≤ 60 lines of user steps (install, full vs lean, update, rollback, where settings live).
- **Build rule:** `build_release.py` stops shipping `docs/`; ship `README.md` only if it is the short one. `--verify` fails if `INSTALL.txt` is over a set size.

### U5 · Low — Deleting the old bundle blocks the UI

`selfupdate.lua:554` runs `remove_tree(Config.HOME .. "/gate3a-mpv.old")` from `on_started()` through `os.execute("rm -rf …")`, which blocks the Lua thread. `cleanup_legacy_update_files()` also uses `io.popen("ls …")`. After a bundle update the old bundle is a whole tree of binaries and libraries (its archive is 29.5 MB). Deleting it on exFAT can take a noticeable moment, while the first screen after the update is already showing and keys don't respond.

**Fix:** start the deletion as an async subprocess (`Util.run_subprocess_async({"rm", "-rf", path}, …)`) and log the result.

### U6 · Polish — About footer differs between themes

- **Modern:** `A 检查新版本  X 重播开机动画  Y 查看更新内容  L1/R1 切换  B 返回`.
- **Retro** (`retroview.lua:589`): `A 检查新版本  B 返回  L1/R1 切换标签  X 重播开机动画`, with no Y hint, although the overview body says `查看更新内容：Y`.

**Fix:** use the same hint set and order in both, with B last as on every other screen.

### U7 · Polish — The current build's What's New disappears after a newer check

`whats_new()` reads `.selfupdate/update.json` and shows notes only when its `build` matches the running build. The next check that finds a newer release overwrites that file, so About → Y on the current build then has nothing to show.

**Fix:** when `stage-app` commits, also copy the notes to `app/<slot>/WHATS_NEW.json`, and read them from the running copy.

---

## 3. UI and UX

Screenshots come from the harness running the real Lua: retro screens from the bitmap frame, modern ones rendered from their ASS with libass. The evidence image shows each item.

### Works well

- **Goodbye:** animates in every theme. The amber CRT power-off (`$ logout` → `settings saved.` → the squeeze to a line) reads exactly as designed.
- **Mute badge:** the label sits inside its box in all five themes, with readable contrast.
- **About → 致谢:** the two-line rows put the licence up front (`Liberation Sans Regular · SIL OFL 1.1`) with the file or version dimmed below. Easy to scan in both styles.
- **What's New:** a single `关闭` dialog headed `更新内容 · uiux29` with up to three lines, consistent with the update dialogs. After an update, playback resumes only once it's closed, so the notes are actually seen.
- **Quit dialog:** shows the real line `今天看了 48 分钟 · 最后：CCTV-1 综合`, with the mascot inside the card.
- **About → 概览:** the new `观看：今天 48 分 · 本周 48 分` line fits the calm, factual tone of the rest of the page.

### To improve

- **U1:** the DOS goodbye's blank blue quarter-second.
- **U6:** the footer hint mismatch.
- **U3 copy:** update notes in user language. A note is read *before* someone decides to download; "什么变了、对我有什么影响" matters more than how it was fixed.
- **First impression (U4):** the About QR code is a good bridge from the handheld to the project, but it lands on a 254 KB status log. A short README with one screenshot per theme would make that scan worthwhile.
- **Small:** in modern 致谢, the dimmed detail line (file name or version) is noticeably small next to the 26 px rows. It's still readable at 1024×768, but bump it a step if you get feedback. Retro is fine.

---

## 4. Hygiene

| Item | Note |
|---|---|
| `tv.lua` | 64 spare locals, 2,400 lines: stable since V6 |
| `radio-stations.m3u` | Untracked in git. Commit it under `assets/` (or `docs/`) if you want it versioned, and say in the README how to install it |
| Update notes | Keep a short user-facing style rule next to the release tooling (see U3) |
| Volume keys | `VOLUME_UP`/`VOLUME_DOWN` are routed to the same chord-aware volume path as L2/R2. Verified with injected key events only; see the device check |

---

## 5. Suggested order

1. **U3** now: edit `notes_zh` for the next release, since anyone still on uiux28 will read it.
2. **U1, U6:** a few lines each.
3. **U2, U5:** one small updater release.
4. **U4:** README, INSTALL and the build rule; the lean zip and every update download shrink by about 0.37 MB.
5. **U7**, then the deferred items: the radio source (`radio-stations.m3u` already works as a normal source), and optionally the issue QR.

## 6. Device checks

1. **Physical volume buttons during playback:** one press should change the volume by exactly 5 %, with no second change from the firmware. Check the mute chord with both buttons too.
2. **DOS 386 goodbye after U1:** the list visibly wipes to black before the terminal lines.
3. **U2:** start a bundle update and quit during `正在校验和安装…`. The next launch must still run the old app *and* the old bundle.
4. **U5:** after a bundle update, the first screen responds to keys at once.
5. **From the V6 list, still open:** the `radio-stations.m3u` playback check.
