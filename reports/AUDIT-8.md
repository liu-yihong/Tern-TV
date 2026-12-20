# Tern TV — audit V8

**Build:** git `a6940f4`, `uiux33` (`Config.APP_SEQ = 33`, 2027.01.04), audited 2026-12-19. uiux33 is built but **not published yet**; uiux32 is the latest release.
**Revision 2 (re-checked at `e0bb093`):** V1 is **resolved** by `feac252` and `e0bb093`; see §2. The other findings are unchanged.
**Scope:** 13 commits since V7 (`757d95b`, `uiux29`): the AUDIT-7 fixes (uiux31–32), the mpv "custom build" label (uiux30) and the new **radio listening mode** (uiux33). 82 files, +7,400 / −1,280 lines, most of it tests, fixtures and docs.
**Method:**
- Full suite on Linux from a clean `git archive` copy outside your folder: at `a6940f4`, **695 tests, 1 failure, 22 skipped** (V1). At `e0bb093`, **695 tests, OK (22 skipped)**.
- SPDX check, `bash -n` on every deploy script.
- Re-ran the V7 reproductions.
- Checked mpv's own source for what `media-title` returns (V2).
- Screenshots of every radio screen in all five themes, from the harness running the real Lua. Retro playback overlays are ASS, rendered here with Noto Sans rather than the device's pixel font.

No device runs; no project files were changed.
**Evidence:** `audit8-ui-evidence.png` (labelled), plus raw sheets in `audit8-evidence/`.

## Summary

All seven V7 findings are fixed, and the physical volume-button check passed on your device. Radio mode works well: one clear listening screen, now-playing titles shown the moment they arrive, and TV mode left untouched (21 + 3 + 7 new tests).

**Before publishing uiux33, fix V2.** V1 (the CI failure) is already resolved.

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| V1 | ~~Medium (CI)~~ **Resolved** | Captured radio fixtures were stored as LF but their recorded hashes were for CRLF, so the suite failed on every fresh clone. `feac252` and `e0bb093` re-record the LF bytes; a clean clone now passes | done |
| V2 | **Medium (radio)** | With no ICY title, the `media-title` fallback shows the **stream's file name** as the song: `index.m3u8`, `playlist.m3u8`, `replaynewszh-128.mp3`… That covers 7 of the 23 acceptance stations, and every station until its first title arrives | a few lines |
| V3 | Low | A `.staged` bundle left by an interrupted update is never cleaned at start, and a later app-only update can promote it to `.ready` | small |
| V4 | Low (UI) | In radio mode the 已暂停 card covers the station name, while `● ON AIR` and the level bars stay lit | small |
| V5 | Low (UX) | Radio wording stops at the list: the picker, list footer, quit dialog and About still say 线路 / 测线 / 看了 / 继续看 / 观看 | text |
| V6 | Low (UI) | The DOS 386 goodbye wipe is now visible, but it wipes a **hard-coded fake list** (频道 01–15, `A 播放`), not the list that was on screen | small |
| V7 | Low (device check) | ICY titles reach the app as raw bytes; Chinese stations that send GBK would show garbled text | small |
| V8 | Improvement | Radio keeps the screen fully lit and video decoding on; radio is detected only from the file name | design |

---

## 1. Status of V7

| V7 item | Status | How verified |
|---|---|---|
| **U1** DOS goodbye invisible | **Fixed:** the list is drawn, then wiped to black | Frames at 0.1 / 0.2 s show the wipe. But the list is fake (V6) |
| **U2** bundle ready before app | **Fixed:** `stage-bundle` writes `.staged`; `stage-app` renames it to `.ready` after its commit; the stub only swaps `.ready` | Code. A leftover `.staged` is not cleaned (V3) |
| **U3** update notes | **Fixed:** notes are now user-facing, with an old-updater line; new `docs/release-notes-style.md` | uiux33 `notes_zh` |
| **U4** docs bloat | **Fixed:** `README.md` 56 lines, `INSTALL.txt` 55 lines; release history moved to `docs/releases/` and `CHANGELOG.md`; `build_release.py` never ships `docs/` and `--verify` caps README (16 KB) and INSTALL (60 lines) | Files; build code. Lean zip 3.63 MB (was about 4.0 MB) |
| **U5** blocking `rm -rf` | **Fixed:** old-bundle and legacy-file cleanup now run as async subprocesses and log the result | Code |
| **U6** retro About footer | **Fixed:** same set and order as modern, B last, Y only when notes exist | Screenshot |
| **U7** What's New lost | **Fixed:** `stage-app` copies the notes to `<slot>/WHATS_NEW.json`; a one-time bootstrap covers devices updated by older updaters | Code; your uiux32 device pass |
| Device check: volume keys | **Closed:** a physical press changes the volume once (your record `1b8ec84`) | — |
| Static | `tv.lua` still 2,400 lines and no new main-chunk locals (64 spare); all deploy scripts pass `bash -n`; SPDX check OK | — |

---

## 2. Findings

### V1 · ~~Medium (CI)~~ Resolved — The test suite failed on a fresh clone

**Resolution (re-checked at `e0bb093`):** you took the other route, and it works. `.gitattributes` still normalises everything to LF. `feac252` and `e0bb093` re-record the LF sizes and hashes (412 / 277 / 2,259 / 6,084 B) in `capture-metadata.json` and the fixtures README, and the README now says each file was "captured CRLF, stored LF".

Verified:
- On a clean `git archive` copy of `e0bb093`, the 7 radio fixture tests pass, and so does the full suite (**695 OK, 22 skipped**).
- The tests also pass with your current working-tree fixtures.
- The three fixtures `git status` still lists as modified are byte-identical to `HEAD`; only the file timestamps are stale.

**One small follow-up:** the stored fixtures no longer contain a single CRLF. When the playlist adapter tests arrive, add one case that converts a fixture to CRLF inside the test (`text.replace("\n", "\r\n")`), so Windows-style playlists stay covered without storing a file git would rewrite.

The original finding follows for the record.

`.gitattributes` says `* text=auto eol=lf`. The radio research fixtures were captured with CRLF line endings, and their byte counts and SHA-256 values in `capture-metadata.json` and `tests/fixtures/radio/README.md` are for those CRLF bytes. Git stores them as LF. Your Windows working copy still has CRLF (`git ls-files --eol` shows `i/lf w/crlf`), so the suite passes there. A fresh clone gets LF:

| File | Recorded bytes | Bytes in a clone | Hash matches |
|---|---:|---:|---|
| `capture-metadata.json` | 6,219 | 6,084 | no → **the test fails here** |
| `radio-browser-m3u-limit3.m3u` | 425 | 412 | no |
| `radio-browser-pls-limit3.pls` | 288 | 277 | no |
| `alondrilich-hk-radio_pls.txt` | 2,334 | 2,259 | no |

`test_radio_acceptance.TestRadioAcceptanceFixtures` therefore fails on Linux. `.github/workflows/tests.yml` runs on `ubuntu-latest`, so **CI turns red as soon as these commits are pushed**. Normalising also strips what the fixtures exist to preserve: the README calls out "CRLF + blank lines" as a format detail a parser must handle.

**Fix:**
1. Add `tests/fixtures/** -text` to `.gitattributes`. Optionally also `radio-acceptance.m3u -text`, so the deployed copy's documented SHA-256 holds on every platform.
2. Re-add the files from the Windows working copy: `git rm --cached -r tests/fixtures/radio && git add tests/fixtures/radio`.
3. Commit, then run the suite once from a fresh Linux clone before tagging.

### V2 · Medium (radio) — File names shown as the song title

When no `icy-title` / `StreamTitle` / `title` is present, `radio_now_playing()` falls back to mpv's `media-title`, rejecting only URLs and the station name. mpv's own source (`player/misc.c` `mp_find_non_filename_media_title`, `player/command.c` `mp_property_media_title`) shows that with no title tag, `media-title` returns the **last path component of the URL**. Tern TV doesn't set `force-media-title`, so the screen shows:

- **HLS stations** (CNR-1, CNR-3, CRI, RTL, 河南新闻广播, BBC, SomaFM HLS): `正在播放 index.m3u8`, `hxfh.m3u8`, `playlist.m3u8`, `bbc_world_service-audio=96000.norewind.m3u8`.
- **Icecast and Shoutcast stations before their first title:** `replaynewszh-128.mp3`, `play.mp3`, `stream.opus`, `aac-320`…
- **HLS-over-TS streams:** possibly `Service01`, ffmpeg's default MPEG-TS service name, because mpv checks `service_name` first.

Evidence row 2 shows the screen with `media-title` set to what mpv returns for the first acceptance station. The current tests only cover a URL and the station name.

**Fix (simplest):** drop the `media-title` fallback; the metadata keys already cover real titles. If you keep it, reject a value equal to `mp.get_property("filename")`, ending in a media or playlist extension (`.m3u8`, `.mp3`, `.aac`, `.ogg`, `.opus`, `.flac`, `.pls`, `.m3u`), or matching `^Service%d+$`.

**Test:** set `media-title` to `index.m3u8` and `filename` to the same value; the screen must show `等待曲目信息…`.

### V3 · Low — Leftover `.staged` bundle

If an update is interrupted after `stage-bundle` and before `stage-app` commits, `gate3a-mpv.new/` with `.staged` stays on the card: tens of MB, and nothing removes it at start. It is cleared only by the next `stage-bundle`. Meanwhile, `stage-app` promotes **any** `.staged` it finds. If the next release needs no bundle download (its `bundle_id` equals the running bundle, e.g. a reverted bundle), that app-only update renames the stale tree to `.ready`, and the stub swaps in a bundle from a different release.

**Fix:** in `on_started()`, async-remove a `gate3a-mpv.new` that has `.staged` (no update is in flight at start). And/or write the bundle id into `.staged`; pass the expected id to `stage-app`, which promotes only on a match and deletes otherwise.

### V4 · Low (UI) — Pause collides with the listening screen

The paused card keeps its TV position (centred, about y = 280–400 on the 1024×768 screen). On the radio screen that is exactly where the station name (y = 286) and `正在播放` (y = 392) sit, so it cuts the name in half in every theme (evidence row 3). Meanwhile `● ON AIR` and the level bars stay lit, so the screen says "on air" while nothing is playing.

**Fix:** in radio mode, show pause in place, without the card: swap `● ON AIR` for `Ⅱ 已暂停` in the dim colour, flatten or dim the bars, and the A hint already reads `继续`. Do the same for buffering: `● 缓冲中` and dim bars, keeping the existing card only when it offers 换地址.

### V5 · Low (UX) — Radio wording stops at the list

Radio mode renames lines to 地址 in the list and playback, but other places still use TV words:

| Place | Now | Suggested in radio |
|---|---|---|
| List footer | `X 线路` | `X 地址` |
| Line picker | `线路选择 — …`, `1 条线路`, `线路 1`, `Y 测线`, `SELECT 隐藏线路`, `A 播放此线路` | `播放地址 — …`, `1 个地址`, `地址 1`, `Y 测速`, `SELECT 隐藏地址`, `A 收听此地址` |
| Quit dialog | `今天看了 48 分钟`, `继续看` | `今天听了 48 分钟`, `继续听` |
| About overview | `观看：今天 48 分` | `收听：…` (or neutral `播放时长：…` for both) |

The settings maintenance entry the empty state points to (`START → 设置 → 维护`) should say 地址 too. One `term(radio, "线路", "地址")` helper used everywhere would keep this from drifting. Alternatively, keep 线路 in both modes: what matters is consistency, not which word.

### V6 · Low (UI) — The DOS goodbye wipes a fake list

`draw_dos_list()` in `bootseq.lua` paints a hard-coded screen: header `第 1 / 4 组`, rows `频道 01 … 频道 15`, `1 条线路`, footer `A 播放 …`. The quit happens from the user's real list, so for a quarter second it is replaced by a different one (evidence row 5: a radio list turns into `频道 04 … 15` with `A 播放`).

**Fix:** keep the real list on screen and wipe over it. Either let the goodbye canvas call the retro list renderer (`env.draw_list(c)`), or leave the last list bitmap displayed and draw the growing black rectangle as an overlay for 250 ms. If neither is easy, wipe from the last bitmap frame captured at quit.

### V7 · Low (device check) — ICY titles may not be UTF-8

mpv converts the charset only for text subtitles (`demux_lavf.c convert_charset`). ICY `StreamTitle` bytes reach Lua unchanged. Many mainland Chinese Shoutcast and Icecast servers send GBK, which would render as garbage or empty boxes in libass, and `fit_ass_text` would cut multi-byte sequences.

**Fix:** check the title is valid UTF-8 (a 10-line Lua validator in `util.lua`). If it isn't, show `电台直播` instead of mojibake, and log the station once. GBK decoding can come later if real stations need it.

**Device check:** play the CN groups of `radio-acceptance.m3u` and a few Chinese Icecast stations, and look at the title.

### V8 · Improvement — Make radio lighter and easier to find

- **Screen and battery:** the listening screen stays fully lit for as long as the user listens; in the mono theme that's a white screen for hours. You already have 只听模式, which turns off video and the screen. In radio mode, dim to black after about 60 s without input (any key wakes it; B still stops). Or at least add `START 熄屏` to the radio hints. Also set `vid=no` for radio sources, so stations with cover art or a video track don't decode pictures nobody sees.
- **Sleep timer:** radio is the main bedtime use. A one-press `SELECT → 睡眠定时` from the radio info card would help.
- **Detection:** radio mode depends on `radio`, `电台` or `广播` in the file name. That misses radio entries inside TV playlists (iptv-org and AlonDrilich lists mark them `radio="true"` or with a 广播 group). It also catches TV lists that merely contain the word, e.g. `rai-radiotelevisione.m3u`. More robust: decide per **playback**. If mpv's `track-list` has no video track a few seconds after `file-loaded`, show the listening screen; keep the file-name rule as the default for list wording. Also mention the rule next to 添加节目源 (`文件名含“电台”即进入电台模式`), since nothing in the app tells users today.
- **Hints:** the retro radio hint row drops to 18 px (TV: 20 px) to fit seven items; it is the smallest text in the app. Shorten `L2/R2 音量 · 同按 静音` to `L2/R2 音量` (the mute badge already shows the state) and keep 20 px.

---

## 3. UI and UX

### Works well

- **The listening screen:** strong hierarchy in every theme: a small `Tern TV · 电台` mark, `正在收听`, the station name at 64 px, an accent rule, then the track. It reads from across the room. `等待曲目信息…` plus `电台直播` is a calm empty state.
- **The list:** `电台 · 第 1 / 9 组` in the header, `A 收听`, and `1 个播放地址` make the mode obvious without a new layout.
- **The info card:** shrinks to the three rows that make sense for audio (音频 / 网速 / 缓冲) and is titled `电台信息`.
- **The connecting card:** with one address, the `n/m` and the 换地址 hint are dropped. Nothing is offered that can't be done.
- **`曲` added to both pixel fonts:** no fallback glyph in the heading.
- **V7 fixes:** the About footer now matches across themes, and the DOS goodbye has a visible wipe.

### To improve

1. **V2:** file names as song titles. This is the most visible radio bug.
2. **V4:** the pause card over the station name; ON AIR while paused.
3. **V5:** one term per mode, everywhere.
4. **V6:** wipe the real list.
5. **Level bars:** the seven bars never move, so they read as a frozen meter. Either step them once a second while audio plays (the 1 Hz redraw is already there), flat when paused or buffering, or replace them with a static wave mark that doesn't imply a live level.
6. **Info card:** in radio mode it covers `● ON AIR`. Drop it a row (y ≈ 110) or move it to the left.

---

## 4. Hygiene

| Item | Note |
|---|---|
| Harness code in production | `radio_now_playing()` parses the **Python repr** of the harness's metadata object (`'key': 'value'` regex) when it isn't a Lua table. Have the harness pass a real Lua table (`h._to_lua`, as `set_meta` already does) and delete that branch |
| What's New probe | Both About renderers call `SelfUpdate.whats_new()` on every redraw, which reads and parses up to two JSON files. Cache it once when About opens |
| `notes_zh` line 3 | `若更新时仍提示更新未完成，重启即可。` Correct for uiux28-and-older users (`min_seq` 18 still lets them jump straight to uiux33), but your own style guide asks for a scoped line: `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` Line 2's `支持收藏与换台` describes things that already worked; `电台列表改用“收听 / 播放地址”等提示。` is clearer |
| README | Doesn't mention radio mode, uiux33's headline feature. Add one bullet and the file-name rule. The README image points into `audit6-evidence/`; move it to `docs/img/` so the audit folders can be pruned. Drop the internal heading "(AUDIT-5 L)" |
| Doc numbers | `docs/radio-mode.md` says "SPDX … all 111 covered files"; a clean Linux copy reports 89. Its "695 tests, OK" is now true on Linux too (V1 resolved). Counts taken from the Windows working tree include files git doesn't have; measure from a clean clone before writing them down |

---

## 5. Suggested order

1. **V2** (file-name titles), then publish uiux33. ~~V1~~ is done.
2. **V4, V5, V6:** UI polish, one small release.
3. **V3, V7:** updater tidy-up and the UTF-8 guard.
4. **V8:** screen-off or auto-dim for radio and `vid=no` first; audio-only auto-detect later.

## 6. Device checks

1. **The radio checklist in `docs/radio-acceptance.md`**, not yet run. Watch especially the HLS groups (V2) and the CN stations' titles (V7).
2. **Pause, buffering and SELECT** on the radio screen, in one retro theme and in modern (V4).
3. **Quit from a radio list** in DOS 386: the real list should wipe (V6).
4. **Battery:** one hour of radio with the screen on vs. 只听模式, to size the V8 auto-dim.
5. **CI:** when you push `e0bb093`, confirm `tests.yml` is green on `ubuntu-latest`. A local clean-copy run already passes.
