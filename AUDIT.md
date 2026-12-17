# Tern TV audit

**Date:** 2026-12-17  **Version audited:** `src/` and `deploy/` as shipped in `tern-tv-beta-20261217.zip` (the app code and launcher match by hash)

## Summary

The design is sound. One long-lived mpv process starts fast, returns to the list fast, and has been soak-tested. The weak points are what happens when something goes wrong (a playlist changes, a stream stops, a file is malformed), and how readable the default "modern" theme is.

| | High | Medium | Low |
|---|---:|---:|---:|
| Functional, security, release | 4 | 10 | 10 |
| UI and UX | 3 | 6 | 4 |

**Fix these first:**

1. **Updated playlists are ignored.** The cache never notices that a file changed, so `Y 更新` reports success while most sources keep showing old channels. (F1)
2. **Nothing recovers a stream that stops.** A stalled stream freezes for 60 seconds, then drops to the list with no message. (F2)
3. **One bad playlist can lock the user out.** The app shows a black screen and ignores every button. (F3)
4. **Downloads freeze the interface**, for up to about 60 seconds with no message when adding a source. (F4)
5. **Holding the D-pad probably does not scroll**, in lists of up to 264 channels. (U1)

F1 and F3 should ship together. Today the stale cache sometimes hides the F3 crash, so fixing F1 alone would expose it.

## How this was checked

- I read all the Lua, the launcher, and the updater, deploy and release scripts, plus the project docs and device evidence.
- I ran the real `src/` code in two ways: under a stub that drives keys and events, and in desktop mpv 0.37 with local test streams.
- I used five of the eight managed playlists, downloaded today, as test data. UI screens were rendered with your own fonts and compared with your device screenshots.
- **Not done:** nothing was run on the NGP45HT, and I changed none of your project files. Hardware decoding was reviewed only through your existing logs.

Each finding is marked **Reproduced** (I saw it happen), **Code** (clear from reading, not run) or **Device check** (needs confirming on the handheld).

---

## Functional findings: High

### F1. The playlist cache never notices changes
**Reproduced, fix tested** · `tv.lua:42-43`, `tv.lua:352-354`, `data.lua:245-246`, `data.lua:273-274` · Effort: small

The cache compares the file's modification time and size, but the caller never supplies them. Both sides are always `0`, so the check always passes.

- Replacing a playlist and restarting still loads the old one. In real mpv, a file changed from 90 to 238 channels kept loading 90.
- After `Y 更新`, only the *currently selected* source is re-read. Any other source that has been opened before keeps its old channels.
- The only workaround is `刷新当前源`, once per source.

```lua
local utils = require("mp.utils")
local function source_file(path)
  local i = utils.file_info(path) or {}
  return { name = basename(path), file = path, real = path, mtime = i.mtime, size = i.size }
end
```

Use this for both `sf` and `nsf`, and raise `CACHE_VERSION` to 2 so existing caches are discarded. With this change the same test loaded 238 channels, and the cache still worked on the next start.

### F2. No recovery when a live stream ends or stalls
**Reproduced** · `tv.lua:2202-2207`, `tv.lua:1468-1475` · Effort: medium

The timeout watchdog covers only the initial connection. After `file-loaded`, nothing watches the stream.

| Test stream | What the user gets |
|---|---|
| Server closes the connection | Straight back to the channel list. No message, no retry, no failover |
| Server stops sending data | Frozen picture for 60 s with no buffering indicator, then the same silent return |

In the stall case mpv reported `reason=eof`, not `error`, so automatic line switching never ran. These were plain TS streams. HLS may behave differently, so test both.

**Fix:**
- Treat `eof` on a live channel as a failure: reconnect to the same line once, then move to the next line.
- Observe `paused-for-cache`. Show `缓冲中…` immediately, and switch lines after about 10–15 s.
- Set `--network-timeout` to about 15 in the launcher (mpv's default is 60).

### F3. A script error at startup leaves a black screen with no way out
**Reproduced, fix tested** · `data.lua:44-61`, `deploy/tern-tv.sh` · Effort: small

A channel name ending in a cut-off UTF-8 character (a lone `0xE2` byte) crashes the parser. Because parsing runs while the script loads, no keys are ever bound. mpv keeps running, so the launcher sees nothing wrong, and default key bindings are disabled. If that file is the default or saved source, every launch fails the same way until it is replaced.

The trigger is rare: none of the real playlists hit it. But *any* load-time error has the same result, and this device has a history of SD card corruption.

**Fix, in three layers:**
1. In `cleanText`, use `s:byte(i + 1) or 0` and `s:byte(i + 2) or 0`.
2. Wrap playlist loading in `pcall` and fall back to an empty list with an error message.
3. Add `--input-conf="$GAMEDIR/fallback.conf"` containing `q quit`. The app's own bindings take priority, so this only acts when the script is dead. In real mpv it exited the broken session and did not affect START in a healthy one.

### F4. Network work blocks the interface
**Code; commands confirmed by trace** · `tv.lua:1966-1970`, `tv.lua:2025` · Effort: medium

`os.execute` and `io.popen` run on the same thread as the UI.

- **Add source:** up to 30 s of curl plus 30 s of wget, with nothing on screen to say it is working.
- **Update sources:** up to about 320 s in the worst case (8 sources × 20 s curl + 20 s wget). A message shows, but there is no progress and no cancel.
- Buttons pressed while waiting are queued and all fire afterwards.

**Fix:** use `mp.command_native_async` with mpv's `subprocess` command, show `正在下载 3/8`, and let B cancel. Passing arguments as a list also removes the need for shell quoting.

---

## Functional findings: Medium

### F5. Late events are applied to the wrong channel
**Reproduced by injecting events** · `tv.lua:2154-2208` · Effort: medium

Event handlers do not check which stream an event belongs to. The timing windows are short, but slow SD writes inside the key handlers widen them.

| Sequence | Result |
|---|---|
| B pressed just as the stream loads | Stuck on a black playback screen. B no longer works, only L1/R1 recovers |
| Line 1 times out, then its "loaded" event arrives | Line 2 loses its timeout, and is saved as the good line untested |
| Old channel fails just as the user zaps | The new channel's first line is skipped |

**Fix:** record `playlist_entry_id` from `start-file`, and ignore events for any other entry. When B is pressed and `idle-active` is true, return to the list directly.

### F6. "Opened" is treated as "playing"
**Code** · `tv.lua:2154-2169` · Effort: small

`file-loaded` fires before any picture is decoded. At that point the app hides `正在连接`, cancels the timeout and saves the line as good. A stream that opens but never decodes is therefore remembered as the preferred line. Your own `performance-comparison.md` notes that this event is not the first frame. **Fix:** do this work on `playback-restart` instead.

### F7. Y and X give no feedback during playback and erase the hint strip
**Reproduced** · `tv.lua:1055-1058`, `1372`, `1530`, `1539` · Effort: small

`toast_render` calls `render()`, which removes the playback overlay. Pressing Y shows no confirmation and the hint strip vanishes. The same happens with X on a single-line channel, which covers every channel in the iptv-org lists. When the toast timer ends 2.5 s later, it wipes the overlay again. **Fix:** use the existing `show_play_message` while playing.

### F8. In 最近, zapping skips channels and Y favourites the wrong one
**Reproduced** · `tv.lua:1369`, `1494`, `1537-1544` · Effort: small

Playing a channel moves it to the top of 最近, but the app keeps using the old row number. In the test, CCTV-3 was playing and Y favourited CCTV-2. Four presses of L1 then gave CCTV-1, CCTV-1, CCTV-4, CCTV-3. **Fix:** freeze the list order when playback starts, and have Y act on `state.playRow`.

### F9. Sources can be added and then never appear, or be invalid
**Reproduced** · `tv.lua:336`, `1962`, `1974-1983`; `update_sources.sh` · Effort: small

- `.m3u8` and `.txt` files are accepted and copied, but the source list only shows `*.m3u`.
- An HTML error page saved as `.m3u` is accepted as a source with 0 channels. The updater checks for this; the add dialog does not.
- The updater ignores wget's exit status. A download cut off partway can pass the "at least 10 URLs" check and replace a good file. *(Code)*

**Fix:** list all three extensions, parse before accepting, and reject any download whose command failed.

### F10. Settings can be lost on power-off, and the SD card is written heavily
**Reproduced (counts)** · `tv.lua:218`, `317`; `library.lua` · Effort: small

Every state file is truncated and rewritten in place, so losing power mid-write can leave it empty. Each zap opens files for writing 10 times, and each volume step twice. `tern.log` grows by about 390 bytes per zap and is never trimmed. This matters here because `verification/device-sd-ioerror-notes.md` records real card corruption on this device.

**Fix:** write to a temporary file and rename it, save volume 2 s after the last change, and trim `tern.log` at startup.

### F11. The last channel is forgotten when stream addresses change
**Reproduced** · `tv.lua:389-395`, `2164` · Effort: small

`resume.txt` stores only the URL. When an update rotates addresses, the app cannot find the channel. Store the channel key and group as well, and fall back to those.

### F12. Playback can hold about 200 MB of unneeded buffer
**Code, consistent with your soak log** · launcher · Effort: small

mpv keeps up to 50 MB of already-watched video, plus any unused part of its 150 MB forward buffer. Your 10-minute soak grew from 172 to 402 MB and then levelled off, which fits. Nothing in the app seeks backwards. **Fix:** `--demuxer-max-bytes=32MiB --demuxer-max-back-bytes=0`, then repeat the soak.

### F13. Any address type in a playlist is opened, as root
**Code** · `data.lua:172`, `tv.lua:1467` · Effort: small

The parser accepts every `scheme://`, including local and mpv-internal ones such as `file://`, `av://` and `edl://`. The lists come from third parties and mpv runs as root. I did not build an exploit. **Fix:** allow only `http`, `https`, `rtmp`, `rtsp`, `rtp`, `udp` and similar. The sampled lists use only http, https and rtmp.

### F14. The release is missing licence material
**Code** · `assets/bin/gptokeyb`, `tools/build_release.py` · Effort: small

The release ships a *modified* gptokeyb. Its upstream source is marked GPL v2 or later, but the zip has no licence text, notice of the change or source link for it. The private mpv/FFmpeg bundle includes licence texts and commit IDs, but not your patches or where to get the source. Add a `THIRD_PARTY.md` covering both. The default lists also point to third-party streams whose rights you may not be able to verify, so consider that before publishing widely. I'm not a lawyer.

---

## Functional findings: Low

| ID | Finding | Status |
|---|---|---|
| F15 | Groups containing a `|` cannot be hidden, because `|` is the separator in `hide_groups`. None of the sampled lists have one | Reproduced |
| F16 | `每条线路一行` mode silently disables automatic line switching, as each row has only one line | Reproduced |
| F17 | A channel whose lines are not adjacent in the file becomes several rows that cannot fail over to each other (13 of 601 rows in `guovin_full`) | Reproduced |
| F18 | Hardware decoding falls back to software without telling the user. `关于` always says `软件解码`, and still says Phase 14 | Code |
| F19 | `bitmap.lua:203` passes the file mode as a double, so `/tmp/tern_frame.raw` gets an unintended mode (0000 in my test). Use `ffi.cast("int", 420)` | Reproduced |
| F20 | If gptokeyb fails immediately, the launcher restarts it about 3 times a second forever, logging each time. Add a back-off | Code |
| F21 | Stream URLs, including `auth=` and `token=` values, are written to the logs in full | Code |
| F22 | `BUILD_ID` is hard-coded, so rebuilding overwrites a published zip of the same name. The zip also ships 5.7 MB of test video and a probe script | Code |
| F23 | No version control. The folder is 570 MB, of which 455 MB is build artifacts, with several copies of the same bundle | Code |
| F24 | `tv.lua` is 2,239 lines and draws most screens twice (modern and retro), so they drift apart. All regression tests need the device. The README still says no product code until Phase 0 passes | Code |

---

## UI and UX findings

The app is not a web page, so I used only the parts of the web guidance that carry over: focus, contrast, colour use, type size and status messages. TV-specific points come from published TV design guidance.

### High

#### U1. Holding the D-pad probably does not scroll
**Device check** · `deploy/tern.gptk` · Effort: small

gptokeyb repeats a key only if the mapping has an extra `up = repeat` line. Yours has none, and the public gptokeyb source does not enable kernel key repeat either. If so, each row needs its own press, in groups of up to 264 channels and lists with up to 78 tabs.

```
up = up
up = repeat
down = down
down = repeat
```

Do the same for left and right. In playback, make ↑ ignore repeats, or the info card will flicker.

#### U2. Focus is hard to see in the modern theme
**Reproduced** · `tv.lua:254-282` and each modern dialog · Effort: small

- In settings, menus, sources, line picker and the failure dialog, the only focus cue is yellow bold text. There is no bar, and confirm buttons have no outline.
- The main list has a bar, but its contrast against the panel is **1.39:1**. The accessibility minimum for this is 3:1.
- The retro themes do this well, with bars from 4.6:1 to 21:1.

**Fix:** draw one shared, high-contrast bar in every modern list, with dark text on it, as the on-screen keyboard already does.

#### U3. First run is a dead end
**Reproduced** · `tv.lua:1004-1005` · Effort: small

The release has no playlist, and the default `guovin2.m3u` is not one the updater downloads. A new user sees `未找到直播源。请把 .m3u 放到 /storage/roms/TV/`, an empty highlighted row, and button hints that do nothing. The built-in downloader is never mentioned.

**Fix:** show `还没有节目源` with `A 下载推荐源` and `X 添加链接`, and hide the other hints.

### Medium

#### U4. Chinese text is small, and smaller than the Latin text beside it
**Measured on your device screenshots** · Effort: medium

| Element | Character height on the 768-line screen |
|---|---:|
| Info card labels | 14 px |
| Playback hint strip | 15 px |
| Footer hints | 17 px |
| Detail panel | 18 px |

Chinese falls back to a second font that renders smaller at the same size setting, so lines look uneven. TV guidance suggests starting around 24 px on a 1080-line screen. For the handheld, aim for at least 20–22 px. **Fix:** use one font that covers both scripts, such as Noto Sans SC, then raise the smallest sizes. Shorten the hint strip to make room.

#### U5. Some colours are reversed
**Reproduced** · `tv.lua:113`, `904-941`, `1005`, `1074` · Effort: small

ASS colours are written blue-green-red, but several values were entered as red-green-blue.

| Use | Intended (likely) | Shown |
|---|---|---|
| Error text `FF9999` | Soft red | Lavender |
| Accent `9CD7FF` | Light blue | Peach |
| Messages `FFFF66` | Yellow | Cyan |
| Keyboard keys `1B2A31` | Dark slate | Brown |
| Empty volume blocks `3A4D56` | Slate | Brown |

Errors that look lavender do not read as errors. **Fix:** define colours once as RGB and convert them in a helper. If you like the peach accent, keep it, but make it deliberate.

#### U6. Full channel names cannot be read anywhere
**Reproduced with `iptvorg_us`** · `tv.lua:1014`, `1029` · Effort: small

The list cuts names at 26 characters, which leaves about a third of the row empty for Latin names, and the detail panel cuts the *same name* at 16. `Spirit TV (720p) [Not 24/7]` loses its ending in both. **Fix:** cut by measured width, and wrap the full name in the detail panel. Remove the truncated URL, which helps nobody choose a channel.

#### U7. Source and line lists run off the screen
**Reproduced** · `tv.lua:690`, `716`, `947`, `985` · Effort: small

Neither list scrolls. Extra rows print over the footer and then off-screen, and the cursor goes with them.

| List | Modern fits | Retro fits | Today |
|---|---:|---:|---:|
| Sources | about 15 | 12 | 10 installed |
| Lines per channel | 17 | 13 | 5 maximum in sampled lists |

Two more sources is the retro limit. The hidden-groups screen already scrolls, so reuse that code. The line picker should also open on the current or remembered line, not always on line 1.

#### U8. Waiting and failing say too little
**Code and render** · `tv.lua:1201-1208`, `1414`, `1440` · Effort: small

- `正在连接` does not say that B cancels, or how long it will wait.
- Failover always says `无响应`, even when the server refused at once.
- The failure dialog gives no reason and defaults to `返回`. Offer `重试`, `下一个频道` and `返回`, with `重试` focused.

#### U9. Playback buttons do not match TV habits
**Code** · `tv.lua:1593-1606` · Effort: small

↑ toggles a technical info card, while ↓, ← and → do nothing. Most viewers expect up and down to change channel. The left stick shares this mapping, so a nudge or drift toggles the card and writes to the SD card.

**Suggested:** ↑/↓ change channel, ←/→ change line, and info moves to SELECT as a cycle: hints → info → off. START returns to the list during playback but opens the menu elsewhere. One meaning would be better.

### Low

| ID | Finding | Fix |
|---|---|---|
| U10 | The volume box covers the info card's title and its `↑ 隐藏` hint, as both sit top-right | Move one of them |
| U11 | `扫描线` and `启动画面` do nothing in the default theme. The retro splash says `正在加载直播源...` after loading has finished | Hide or grey out settings that don't apply. Drop the delay |
| U12 | Tabs move one at a time through up to 78 groups, with no jump, search or "now playing" mark | Add a group picker and mark the last-played channel |
| U13 | Labels: `刷新当前源` only re-reads the local file; `开(重启)` stays after restarting; modern 播放设置 omits the restart note; several dialogs show the same hints at top and bottom | Rename to `重新读取当前源`, show the actual decoder in use, and remove the duplicates |

**Checked and fine:** modern text contrast is at least 6:1. All retro text passes for its size; amber's dim text is the lowest at 3.7:1, and it is used for action hints, so brighten it if you are editing that theme. The connecting animation is slow enough to be safe. If you plan to use HDMI output, keep text about 5% in from the edges, because footer hints currently sit closer than that.

---

## PortMaster compatibility

Only relevant if you want to publish through PortMaster. Today this is an EmuELEC port for one device, and it works as that. Compared with the [packaging guide](https://portmaster.games/contribute/porting/packaging/), it lacks:

- `port.json`, `gameinfo.xml`, a 640×480 screenshot, and a README that credits the original authors.
- The standard launcher steps: sourcing `control.txt`, `get_controls`, `$GPTOKEYB`, `pm_platform_helper`, `pm_finish`.
- Portable paths. `/storage/roms/...` is hard-coded in `tv.lua`, `fonts.conf` and the launcher.
- Support for 640×480, which must be tested. The layout is fixed at 1024×768.
- Testing on the other listed systems. The patched gptokeyb is tied to one firmware build.

## Suggested order

| Step | Items | Why |
|---|---|---|
| 1. Hotfix | F1, F3, F7, U1, U3 | Small changes with the most visible benefit |
| 2. Reliability | F2, F4, F5, F6, F9, F10 | Makes live TV recover by itself |
| 3. Readability | U2, U4, U5, U6, U7 | One shared list component and one colour table cover most of it |
| 4. Housekeeping | F14, F22, F23, then the rest | Before any wider release. Start with `git init` |

**Worth adding as tests:** the parser and the key and event logic run off-device with a stub of about 40 lines. Good first cases are a changed playlist, a truncated name, a stream that ends, and zapping in 最近.

## Device checks needed

1. Hold ↓ in a long list. Does it keep moving? (U1)
2. Play a channel, then turn off Wi-Fi. How long is the freeze, and what does the log give as `end-file reason`? (F2)
3. Repeat the 10-minute soak with the smaller buffers. (F12)
4. Put a broken playlist in place and confirm START exits with the fallback file. (F3)

## References

- mpv 0.34 manual: [options](https://github.com/mpv-player/mpv/blob/v0.34.0/DOCS/man/options.rst), [events and commands](https://github.com/mpv-player/mpv/blob/v0.34.0/DOCS/man/input.rst), [Lua](https://github.com/mpv-player/mpv/blob/v0.34.0/DOCS/man/lua.rst), and [`demux.c`](https://github.com/mpv-player/mpv/blob/v0.34.0/demux/demux.c) for buffer sizes
- gptokeyb: [key repeat](https://github.com/EmuELEC/gptokeyb#key-repeat) and [licence](https://github.com/EmuELEC/gptokeyb/blob/main/LICENSE.md)
- LuaJIT: [number conversion in C calls](https://luajit.org/ext_ffi_semantics.html#convert_vararg) (F19)
- TV design: [Smashing Magazine](https://smashingmagazine.com/2025/09/designing-tv-principles-patterns-practical-guidance/) (type size, focus) and [Android TV layouts](https://developer.android.com/training/tv/playback/leanback/layouts) (screen edges)
- `modern-web-guidance` guides used: `accessibility`, `color`, `typography`, `motion`, `persistent-toast-notifications`, `visually-stable-mixed-fonts`
