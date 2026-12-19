# Tern TV — audit V6

**Build:** git `d47293e`, `uiux23` (`Config.APP_SEQ = 23`, 2026.12.25), audited 2026-12-19.
**Scope:** everything since V5 (`uiux15`). That covers the V5 fixes, the in-app updater (`APP-UPDATE-GUIDE.md`), and the boot animation, boot sounds, four-tab About, mute and quit (`LAUNCH-ABOUT-MUTE.md`). About 7,200 lines changed in 46 files.
**Method:**
- Ran the full suite on Linux from a clean copy outside your folder: **510 tests, OK (22 skipped)**.
- Static checks.
- Code review of every new module.
- Reproductions with the real `selfupdate.sh` and stub.
- **35 screenshots** of the new screens in all five themes, from the harness running the real Lua.

No device runs; no project files were changed.
**Evidence:** `audit6-ui-evidence.png` (labelled), plus the raw contact sheets in `audit6-evidence/`.

## Summary

The two guides were implemented faithfully, and most of it works. The stub launcher is the tested version, boot animations run in all five themes, the About QR code scans, and the mute chord passes all seven cases. Three things need fixing first:

- **T1 · The quit goodbye never animates.** Its timer never redraws, so for the full second you see one still frame. In DOS 386 that frame is a plain blue screen, which reads as a freeze. One-line fix.
- **T2 · A failed hardware-decode download leaves a half-applied update.** The new app is installed *before* the bundle download. If that download fails, the app says "当前版本不受影响", but the next launch runs the new build with the old bundle. Reproduced.
- **T3 · The diagnostics export leaks IPTV logins.** Query strings are hidden, but Xtream-style URLs keep the username and password in the path (`/live/alice/S3cr3tPw/1234.ts`). That file is meant to be attached to public GitHub issues.

Smaller items:
- downloaded update zips and the old bundle are never deleted (T4);
- `SOURCE.txt` goes stale after a bundle update (T5);
- the automatic update check never runs for auto-play users (T6);
- R2 closes About (T7);
- four UI polish items (UX-W to UX-Z).

The end of the report answers your second question: what else Tern TV could stream. **Internet radio** and **a home media server (Jellyfin)** fit best. A ready-to-use list of 12 suggested stations is in **`radio-stations.m3u`** (§6.1); it already works as an ordinary Tern TV source.

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| T1 | Medium | Goodbye frame never changes | 1 line |
| T2 | Medium | Half-applied update after a bundle download failure | reorder 4 calls |
| T3 | Medium | Diagnostics keep credentials in URL paths | redaction rule + tests |
| T4 | Low | Update zips, `.part` files and the old bundle stay on the SD card | cleanup steps |
| T5 | Low | `SOURCE.txt` stale after a bundle update | copy one file |
| T6 | Low | Auto update check skipped whenever a channel is playing at the 15 s mark | one more trigger |
| T7 | Low | R2 (volume up) closes About and the licence viewer | remove two keys |
| UX-W | Low | Mute badge text overflows its box and is clipped | 1 tag |
| UX-X | Low | Retro 致谢 lines cut mid-word, licence names lost | two-line rows |
| UX-Y | Polish | Mascot straddles border lines in the quit dialog | move sprite |
| UX-Z | Polish | Leftover / missing copy in About and the quit dialog | text |

---

## 1. Status of V5 and the two guides

| Item | Status |
|---|---|
| V5 S1–S3, F1 (hide a line), F2 (full/lean), L (licence package), UX-T/U/V | **Closed.** Their test files pass (`test_audit5_*`); device records are in `docs/` |
| `APP-UPDATE-GUIDE.md` | **Implemented.** `deploy/stub.sh` is the guide's tested version unchanged; `selfupdate.sh` and `selfupdate.lua` follow it, plus a `SOURCE.txt` copy added after a device finding. Real device updates are recorded up to `uiux23`. See T2, T4–T6 |
| `LAUNCH-ABOUT-MUTE.md` §1 Boot animation | **Works.** Five themes; playback starts behind the animation, muted until the reveal (`bootanim.lua`). Any key skips, and SELECT opens Settings on the DOS screen. Speed, frequency and migration rules as specified |
| §1.8 Boot sounds | **Implemented** as designed: synthesised on the device (`bootsound.lua`, cached in `.cache/`) and played by a second mpv. Only the volume handling was checked in the harness; the sound itself needs a device ear check |
| §2 About | **Works.** Four tabs; the QR decodes to `https://github.com/liu-yihong/Tern-TV` in modern, DOS and mono screenshots. See T3, T7, UX-X, UX-Z |
| §3 Mute | **Works**, and the chord logic matches the tested design. See UX-W |
| §4 Quit and separate settings | Dialog, silent sleep-timer exit and the settings split all work. **The goodbye animation does not** (T1) |
| Static checks | No globals written; all shell scripts pass `bash -n`; `tv.lua` has **65** spare locals (111 at V4, 79 at V5) |

---

## 2. Findings

### T1 · Medium — The goodbye shows one frozen frame

`quit.lua:162`: `goodbye_tick` checks the time and reschedules itself, but never draws. The only frame is the one `quit_app()` renders at t = 0. In the harness, each theme's goodbye produces **1 distinct frame over a full second**, while the boot animation produces 11 in 2.7 s. What you see for that second:

| Theme | Frozen frame |
|---|---|
| DOS 386 | a plain blue screen (the wipe hasn't started), which looks like the app hung |
| 琥珀终端 | a lone `$` |
| 经典黑白 | `正在保存设置…` on the dither background |
| 现代 | the tern and `晚安`, motionless |

**Why tests missed it:** `test_uiux21_boot.py` checks the goodbye *state* and the quit timing, and calls `draw_quit` directly, but never checks that frames change over time.

**Fix:**
```lua
goodbye_tick = function()
  local g = state.goodbye
  if not g or not g.active then return end
  if Util.uptime_ms() - g.started >= (g.duration or GOODBYE_MS) then api.finish_goodbye(); return end
  api.draw_goodbye()
  mp.add_timeout(0.08, goodbye_tick)
end
```
**Test:** per theme, the frames at 0.1 s and 0.6 s must differ.

### T2 · Medium — A failed bundle download leaves a half-applied update

When a full-edition device needs a bundle update, `selfupdate.lua:318–333` runs:
1. fetch the lean zip;
2. **`stage-app`, which commits the new slot and writes `trial`**;
3. fetch the full zip;
4. `stage-bundle`.

If step 3 or 4 fails, `finish_err` shows `下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。` That isn't true: the next launch runs the new build with the old bundle. Reproduced with the real `selfupdate.sh` and stub in that order, with the bundle URL failing:

```
1 fetch app:    OK fetch 7296
2 stage-app:    OK stage-app a tern-tv-beta-20261221-uiux24
3 fetch bundle: FAIL network rc=22
4 on disk:      slot a = build=…uiux24 seq=24 | trial = …uiux24
5 next launch:  would run …/ports/tern-tv/app/a
6 leftovers:    app.zip  full.zip.part  progress
```

**Fix: commit last.**
1. Fetch the app zip.
2. If a bundle is needed, fetch the full zip, then `stage-bundle`.
3. Then `stage-app`.

If `stage-app` fails after `stage-bundle`, remove `gate3a-mpv.new`, so a failure anywhere leaves the device exactly as it was and the message is true.

**Test:** bundle fetch failure → no new slot, no `trial`, no `gate3a-mpv.new`.

### T3 · Medium — The diagnostics export keeps credentials in URL paths

About → 系统 → Y writes `tern-diagnostics-*.txt` and says `URL 查询参数与 userinfo 已隐藏`. `Util.redact_text` (`util.lua:56–65`) handles queries and `user:pass@`, but not paths. Tested on the real function:

| Input | Output |
|---|---|
| `http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts` | **unchanged** |
| `http://alice:S3cr3tPw@host.example/live.m3u8` | `http://***@host.example/live.m3u8` ✓ |
| `https://cdn.example/hls/index.m3u8?token=abc123&uid=9` | `…/index.m3u8?[redacted]` ✓ |
| `http://host.example/get.php?username=alice&password=…` | `…/get.php?[redacted]` ✓ |

The `/live|movie|series/<user>/<pass>/<id>` form is the usual layout for Xtream-style IPTV services, and link sources make such URLs likely in the logs.

**Fix:** for diagnostics, reduce every URL to the scheme, host, port and file extension, e.g. `http://line.example.tv:8080/…/*.ts`. The extension is enough to tell HLS, TS and MP4 apart when reading a bug report. Keep `redact_url` for any other use.

**Tests:** the four rows above, plus `/movie/` and `/series/` forms.

### T4 · Low — Update files are never cleaned up

| Left behind | Size | Where |
|---|---|---|
| `.selfupdate/app.zip` | ≈3.7 MB | after every update |
| `.selfupdate/full.zip` | ≈27.6 MB | after a bundle update |
| `*.part` from an interrupted download | up to the same | until the same name is fetched again |
| `gate3a-mpv.old` | the whole previous bundle, tens of MB (its compressed archive is 29.5 MB) | until the *next* bundle swap |

A stale `app.zip.part` from an older release also makes the first retry for a newer release fail. `-C -` appends to it, and the size check then rejects the result. The retry after that works.

**Fix:**
- After `stage-app` commits, delete `app.zip`; after `stage-bundle`, delete `full.zip`.
- Name each part file after its SHA-256 (`app-<sha12>.zip.part`), so a partial file is only ever resumed by the same file.
- Delete `gate3a-mpv.old` once the new build has passed its trial: `on_started()` can start a one-line `rm -rf` subprocess.

### T5 · Low — `SOURCE.txt` can describe the wrong binaries

`SOURCE.txt` is specific to each build: it names the source archive for that build's GPL binaries. A full device takes the lean zip as its app update, and `selfupdate.sh:91` then copies the **base install's** `SOURCE.txt` into the new slot:
- **Bundle unchanged:** the archive still matches, but 关于 → 许可 → `SOURCE.txt` shows the old `Build:` line.
- **Bundle changed** (the case `stage-bundle` exists for): the new binaries are installed, but `SOURCE.txt` still points at the old archive.

**Fix:** in `stage-bundle`, also copy `ports/tern-tv/SOURCE.txt` from the full zip into the new slot. For app-only updates of a full device, ship the full variant's text in both zips as `SOURCE-full.txt` and install the matching one.

### T6 · Low — The automatic update check rarely runs for auto-play users

`tv.lua:2400` calls `maybe_auto_check` once, 15 s after launch, and `selfupdate.lua:413` returns early if a channel is playing. With 启动时 = 直接播放上次频道, a channel is nearly always playing at 15 s, so 自动检查新版本 effectively never runs.

**Fix:** also call `maybe_auto_check()` from `stop_playback()` and when the list is shown. It keeps its own once-per-24 h stamp, so no extra requests are made.

### T7 · Low — R2 closes About

`about.lua:489` and `:497` treat `b`/`B` as "close". But B is mapped to `x`, and **`b` is R2 (volume up)**. So R2 closes About and the licence viewer, while L2 does nothing there.

**Fix:** drop `b`/`B` from both lines and pass `v`/`b` to `Volume.volume_key`, as the list does.

---

## 3. UI and UX

Screenshots come from the harness running the real Lua: retro screens from the bitmap frame, modern and playback overlays rendered from their ASS with libass. `audit6-ui-evidence.png` shows each finding.

### Works well

- **Boot animations:**
  - each theme reads clearly at 1024×768;
  - the mono welcome box with its icon row and the DOS self-test are convincing;
  - real values only (sources, channels, last channel, mpv and LuaJIT versions).
- **About → 许可:** covers all four parts of GPL-3.0's "Appropriate Legal Notices", and **the QR code decodes** even from a half-size screenshot.
- **Mute OSD:** clear (`静音` with a crossed speaker); the hint strip reads `L2/R2 音量 · 同按 静音`.
- **设置 → 外观:** speed and frequency rows appear only when 开机动画 is on, and no row overlaps the description area any more (fixed in `d5c1a9f`).
- **Quit dialog:** calm. Focus starts on 继续看, and the sleep timer exits silently.

### UX-W · Mute badge text overflows its box

`overlays.lua:108–117`: the box spans x = 942–1016, but the text is **centre**-anchored (`\an5`) at x = 1008. So `静音` covers about x = 991–1025: past the box's right edge, and clipped at the screen edge. The same happens in every theme.

**Fix:** anchor it right (`\an6`) at x + w − 8. Also consider 20 px text: the badge is only 24 px tall on a 4-inch screen.

### UX-X · Retro 致谢 lines are cut mid-word

In the retro themes, credit lines run past 480 px and stop at the canvas edge with no ellipsis, e.g. `SDL2 · … (SDL-release-2.28.5-0-g15ead9a40) · zli` and `… · SIL Open`. The licence, the most important part, is the first thing lost. Modern ellipsizes, which still drops it.

**Fix:** two-line rows. Line 1 has the name and licence (`Liberation Sans · SIL OFL 1.1`); line 2, dimmed, has the version or file, fitted with `…`.

### UX-Y · Mascot sits on border lines in the quit dialog

- **Modern:** the TV straddles the card's top border.
- **Amber** (and the other retro themes): the title rule runs through the tern.

**Fix:** move the sprite fully inside: below the border in modern, below the rule in retro.

### UX-Z · Copy leftovers

- **About → 概览:** still says `开源许可见 THIRD_PARTY.md` (`about.lua:193`), although the 许可 tab now covers it. Replace with `许可：GPL-3.0-or-later · 见“许可”`.
- **Quit dialog:** shows `最后：` only after something has been played in this session. Fall back to the channel in `resume.txt`, so the line reads `最后：CCTV-1 综合` right after launch too.
- **Manual rollback (回退到上一版本):** restarts silently. Show `已回退到 uiux22` once, as the automatic rollback already does.

---

## 4. Hygiene

| Item | Note |
|---|---|
| `tv.lua` local headroom | 65 spare (111 → 79 → 65). Fine for now; keep moving screens into modules as the renderer split did |
| `bootinfo.lua` uses `io.popen("df -kP …")` | It's a fork and exec on the Lua thread, at every launch (boot context) and every About visit. Use LuaJIT FFI `statvfs` (the hook `opts.statvfs` already exists; nothing passes it) |
| Boot/quit sound cache | `.cache/boot-*-g<N>.wav` files are never pruned when the theme, speed or generator version changes. At most a few MB; prune files whose `g<N>` isn't current |
| Quit sound subprocess | `detach = true` but `capture_stdout/stderr` stay on, so mpv keeps reading the pipes. Pass `capture = false` for detached players |
| Watch time | A session that runs past midnight loses its time (`roll_day()` resets the running counter at stop). Split the session at midnight instead. Cosmetic |

---

## 5. Suggested new functions (small)

1. **"What's new" after an update.** `tern-update.json` already carries `notes_zh`. Show them once after the post-update restart, under the `已更新到…` toast. Re-show from 关于 → 概览 with a `查看更新内容` line.
2. **Issue QR in About → 系统.** Next to `Y 导出诊断信息`, a second static QR for `…/Tern-TV/issues/new`: export the file, then scan to report. Generated like `qr_repo.lua`.
3. **Watch stats.** `watch_time.txt` exists; keep 7 days instead of 1 and show `今天 48 分钟 · 本周 5 小时` in 概览. It's local only.
4. **Rollback confirmation toast** (UX-Z).

---

## 6. Beyond IPTV: what else Tern TV could stream

Tern TV is a list UI around a single mpv, and mpv plays almost any HTTP stream or file: HLS, MPEG-TS, MP4, MP3, AAC, Opus, FLAC. So most ideas are **new kinds of source** that produce the same rows the app already shows: favourites, recents, search, sleep timer and listen-only all keep working. The limits are the device (1024×768, no Python, keyboard is on-screen), the network, and the law (no DRM, no circumventing paid services).

| Idea | How it fits | Feasibility | Effort |
|---|---|---|---|
| **Internet radio (收音机)** | The free, community-run Radio Browser directory has a JSON API (`/json/stations/search`, by name, tag, country or language; no key) on several mirrors. Fetch a list with `curl` (as `update_sources.sh` does) and turn it into an M3U-style source: stations become channels, tags become groups. mpv exposes the ICY "now playing" title in its `metadata` property (`icy-title`), so the banner can show the current song | **High.** Same playback path; audio only; listen-only and the sleep timer suit radio perfectly | Low |
| **Home media server (Jellyfin, Emby)** — legal VoD of your own films and shows | Log in once (`/Users/AuthenticateByName` returns an access token), browse libraries as groups, play the item's stream URL directly; the server can transcode to H.264 when a file is too heavy for the device. Report progress back so "continue watching" works across devices | **High.** Plain HTTP and JSON (`mp.utils.parse_json`), with direct play through mpv | Medium |
| **Podcasts and audiobooks** | Add an RSS feed URL (through the existing 输入链接). A small Lua pass picks out `<item>` titles and `<enclosure url>`. Remember the position per episode, offer 1.0×/1.25×/1.5× (mpv `speed`; its pitch correction is on by default), and support `.m4b` chapters | **High** for audio; XML parsing is simple for RSS | Medium |
| **VoD entries in M3U lists** | Many IPTV lists mix in films with a real length. When `duration` > 0, switch the keys: ←→ seek ±10 s, L1/R1 ±60 s, a progress bar and resume position. Line switching stays on X for these | **High.** The only work is a "seekable" playback mode | Medium |
| **Local files (SD card, USB drive)** | A folder browser over e.g. `/storage/roms/videos` and `/storage/roms/music`: playlists, embedded cover art, gapless albums. `.lrc` lyrics are possible for your own files | **High** | Low–medium |
| **Network shares (SMB, NFS)** | Mount through the firmware's network-share support if it has one, then browse as a local folder. Direct `smb://` in mpv depends on the firmware's FFmpeg build | **Medium.** Device check needed | Low if the firmware mounts |
| **"Send a link from your phone"** | A tiny LAN-only web page served from the handheld, with its address shown as a QR code: paste a stream or playlist URL on the phone instead of typing it on the on-screen keyboard. Protect it with a short PIN shown on screen | **Medium.** Needs a small HTTP server on the device (BusyBox `httpd` if present) | Medium |
| Online video sites via yt-dlp | mpv can call yt-dlp, but the launcher disables it (`--ytdl=no`), the firmware has no Python, and sites change often. Fragile; also check each site's terms | **Low.** Optional "advanced" add-on at most | — |
| Paid or DRM services (Netflix, Disney+, VIP tiers of iQIYI/Youku/Tencent, Spotify, QQ Music, NetEase) | Protected with DRM or locked to their own apps | **Not feasible** and not appropriate to work around | — |

**Recommendation:**
1. Start with **internet radio**: it reuses the IPTV source path almost unchanged.
2. Then a **"seekable" playback mode**, which unlocks VoD entries, podcasts, local files and Jellyfin at once.
3. Then **Jellyfin** as the flagship VoD source.

Generalise "source" into a small interface (`list()`, `rows()`, `play_url(row)`, `refresh()`), with today's M3U as the first implementation. Note that Jellyfin URLs and tokens are exactly the kind of secret T3 must keep out of the diagnostics file.

### 6.1 Suggested stations: `radio-stations.m3u`

`radio-stations.m3u`, in the project folder, is an ordinary Tern TV source, so radio can be tried today without any code change:
- **Install:** copy it to `/storage/roms/TV/` and choose it under 节目源.
- **Parser check:** with the real parser in the harness it loads as **12 stations in 3 groups** (中文电台 / 新闻 / 音乐), and A starts the first one.
- **Decoders:** everything here is MP3, AAC or FLAC, which both mpv builds already decode.

| Group | Station | Format | Address source |
|---|---|---|---|
| 中文电台 | 香港电台第一台 · 新闻（粤语） | playlist link → stream | RTHK's own FAQ for internet radio devices (`rthk.hk/live1.m3u`) |
| 中文电台 | 香港电台第二台 · 流行（粤语） | playlist link → stream | same (`live2.m3u`) |
| 中文电台 | 香港电台第四台 · 古典音乐 | playlist link → stream | same (`live4.m3u`) |
| 新闻 | BBC World Service · English | HLS, AAC 96k | public BBC HLS list (worldwide `ww` pool), updated July 2026 |
| 音乐 | SomaFM Groove Salad | HLS, AAC 128k | SomaFM's own HLS stream page |
| 音乐 | SomaFM Drone Zone | MP3 128k | SomaFM's `ice1` relay, as listed in public stream lists |
| 音乐 | SomaFM Indie Pop Rocks | MP3 128k | same |
| 音乐 | Radio Paradise · 综合 | MP3 128k | Radio Paradise's MP3 stream, as documented in the Goodvibes player notes |
| 音乐 | Radio Paradise Mellow · 无损 | FLAC, about 1 Mbit/s | Radio Paradise's stream-links page |
| 音乐 | FIP | AAC 192k | Radio France Icecast (`icecast.radiofrance.fr`) |
| 音乐 | FIP Jazz | AAC 192k | same |
| 音乐 | France Musique | AAC 192k | same |

**Notes:**
- **Not yet played on the handheld.** Run device check 6, and drop any entry that fails from your network.
- **RTHK entries are `.m3u` playlist links.** mpv opens them and plays the stream inside, and Tern TV follows the new entry (its `start-file` handler records each new entry id). Still, test these first. If one stalls on 正在连接, replace it with the direct stream address mpv logs on a desktop.
- **No mainland broadcasters yet.** I found no published, stable stream address for CNR (中国之声, 经济之声, 音乐之声) or provincial stations; they mostly stream through their own apps and players. Rather than guessing, add them later through the radio source in §6, searching the directory by name.
- **Radio Browser's API is blocked to automated fetching** (robots rules), so this list was not pulled from it. A built-in radio source on the handheld can still use the API, which is meant for player apps.
- **FLAC** sounds best but uses about 1 Mbit/s; on weak Wi-Fi prefer the MP3 or AAC entries.
- Radio fits **只听模式** and the **sleep timer**. Next steps for the radio source: an ICY "now playing" line (§6), and a 收音机 tab or icon so radio is distinct from TV.


---

## 7. Suggested order

1. **Quick wins:**
   - T1 (one line, plus the frame-change test);
   - T7;
   - UX-W (one tag).
2. **Updater robustness** (T2, T4, T5 together): commit last, clean up, keep `SOURCE.txt` right. One release, then test it with a deliberately broken full asset on a prerelease.
3. **Privacy:** T3, before anyone attaches a diagnostics file to an issue.
4. **Smaller items:**
   - T6;
   - UX-X, UX-Y, UX-Z;
   - the hygiene table.
5. **New sources** (§6): radio first. `radio-stations.m3u` lets you try radio before writing any code.

## 8. Device checks

1. After T1: the goodbye visibly animates in all five themes, and any key still quits at once.
2. After T2: publish a prerelease whose full zip is missing, update a full device with `TERN_UPDATE_URL`, and confirm the error leaves the old build running at the next launch.
3. After T3: export diagnostics with a link source containing `/live/<user>/<pass>/…` and read the file.
4. UX-W: the mute badge over a bright picture, at 100 % brightness.
5. Boot and quit sounds: an ear check through the speaker and headphones; `detach` accepted by both mpv builds.
6. `radio-stations.m3u`: play every entry for 30 s, in both editions, on your usual Wi-Fi. Note any that fail or stall, especially the three RTHK playlist links, and the CPU load of the FLAC entry.

## Sources

- [Radio Browser API (de1 mirror)](https://de1.api.radio-browser.info/)
- [Radio Browser Stations API — OpenAPI listing](https://apis.io/apis/radio-browser/radio-browser-stations-api/)
- [Jellyfin authentication overview](https://www.mintlify.com/jellyfin/jellyfin/api/authentication/overview)
- [mpv script reading `icy-title` from the `metadata` property](https://gist.github.com/alecwbr/c84381559ded9ed8553dc53dc251b416)
- [RTHK FAQ: paths for internet radio devices](https://gbcode.rthk.hk/TuniS/www.rthk.hk/faq/preview/index_e.html)
- [SomaFM Groove Salad HLS streams](https://hls.somafm.com)
- [Radio Paradise stream links, quoted on the moOde forum](https://moodeaudio.org/forum/showthread.php?pid=16540)
- [Radio France FIP stream URLs (Roon community)](https://community.roonlabs.com/t/new-fip-streaming-url/87335)
- [Radio France HiFi AAC stream list](https://dev.to/jvconseil/les-nouveaux-flux-hifi-hd-de-radio-france-2g76)
- [BBC radio HLS stream list (updated July 2026)](https://gist.github.com/bpsib/67089b959e4fa898af69fea59ad74bc3)
- [Goodvibes notes: Radio Paradise MP3 stream](https://sources.debian.org/src/goodvibes/0.8.3-2/docs/notes/metadata.md)
- [SomaFM `ice1` stream URLs in a public list](https://forum.loopypro.com/discussion/comment/593585/)
