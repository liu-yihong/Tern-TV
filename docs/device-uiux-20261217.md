# Tern TV — device pass over the UI/UX build (2026-12-17)

**Device:** XIFAN NGP45HT, EmuELEC 4.7 (kernel 6.1.118), 1024×768 KMSDRM, SSH as root at 192.168.0.157.  
**Build installed:** `tern-tv-beta-20261217-uiux2` (`release/tern-tv-beta-20261217-uiux2.zip`; SHA in `release/SHA256SUMS`).  
**mpv:** private `gate3a-mpv` 0.42.0 with `--hwdec=rkmpp-copy` (the device's original `hwdec=1` was kept ON for the pass).  
**Source data:** the device's real `guovin2.m3u` — 633 channels / 300 rows / 37 tabs; 10 sources in the picker.

The pass used the installed launcher (`/storage/roms/ports_scripts/tern-tv.sh`) directly over SSH, stopping EmulationStation first, then the proven `/tmp/keyinject.py` + `ffmpeg -f kmsgrab` capture workflow. Screenshots are in `verification/uiux-device-20261217/shots/` (ignored evidence folder).

## Safety and restore

- Before installing, `/storage/roms/ports/tern-tv`, `ports_scripts/tern-tv.sh`, `gamelist.xml` and the icon were archived on-device and pulled to `.tools/device-uiux/pre-uiux.tar.gz` (SHA-256 `9405dedeef20d8ac5d95defbf4e5de60dcb4e6230e9ada81ec9efe9420ee3eb3`). The old installed `tv.lua` was the 2,240-line pre-audit build (`f1add165…`).
- Original state files were copied to `/storage/roms/.tern-uiux-test/` and `.tools/device-uiux/state-before/`: `theme=amber`, `hwdec=1`, `volume=75`, source `guovin2.m3u`, resume `CCTV-5+`-era URL. Test-only state (modern theme, extra favourite, test playlist) was removed and these five files were restored at the end; EmulationStation was confirmed `active`.
- The temporary empty playlist `/storage/roms/TV/zz_uiux_empty.m3u` was removed. No real source was updated or added; the add-source pass only typed/cancelled a draft.

## Device-only bugs found and fixed

1. **L1/R1 page on the channel list crashed.** `page_move` read `MODERN_LIST_SHOW`, which is local to the `ModernUI` closure, so on hardware it resolved to nil: `tv.lua: page_move: attempt to perform arithmetic on local 'show' (a nil value)`, then a black screen. Fixed by using the 13-row modern window directly. A new off-device regression test covers R1/L1 paging by 13 on a 300-row list.
2. **Real mpv only puts `playlist_entry_id` on `start-file`/`end-file`.** Our F6 filter expected an id on `file-loaded`/`playback-restart` too. On device both arrive with no id, so they were logged as stale: the connecting card stayed up over a playing picture and the 20 s watchdog later failed over a healthy channel. Fixed `event_current`: compare ids when present; for no-id events accept only after a current `start-file` set `state.entryId`. Added realistic no-id tests (accepted after start-file; ignored before any start-file).
3. **Tab strip overflow.** Long group names pushed the right `>` arrow off-screen and cut a neighbour (`上海频` on 广东频道); the same fixed 7-tab window overflowed in the bitmap renderer. Both renderers now grow a measured window that always fits 976 px / 504 virtual px with arrows. Screenshot `10` (modern) and `37` (amber retro) show the fit.
4. **Retro favourite glyph.** The bitmap atlas has no `♥`; the first amber screenshot showed `?广东民生`. Retro now uses the atlas's `♦` (modern still uses `♥`).
5. **Retro settings value margin.** The selected `← 每频道一行 →` sat on the focus fill edge; right edge moved from 504 to 500 virtual px.

Fallout was limited to test scripts too: `p4b` expected 301 rows (actual 300) and checked a debounced volume save after 0.5 s (needs ~2 s); `p11` expected 271 rows (actual 270) and the same 0.5 s wait. Scripts updated; no product failures in the final runs.

## What was exercised on the device

| Area | Result |
|---|---|
| Modern channel list | `01`, `02`, `10`: title/source, `第 N / 35 组`, underlined tab, 13 rows, scrollbar, number/`►`/`♥`, `N 线路` values, side-panel group/lines/last-played; `►` followed the played row. |
| Group navigation | `03`: R1 paged 13 rows (row 11 → 24, top 12) with no Lua error after fix. `04`–`06`: ←→ tab switch, `全部分组` content-only picker with counts, `►` current, jump to 广东频道, 12-row window. |
| Line picker | `07`: `线路选择 — 广东体育`, `3 条线路`, rows `线路 1/2/3` + hostnames (no cut URL), yellow focus. Played line 2 from it. |
| Connecting / playing | `08`: `正在连接 广东体育`, `线路 2/3，已等待 1 秒（最多 20 秒）`, `B 取消`, `→ 换下一条线路` over real video. After the event fix, `13` shows banner `广东民生 / 线路 1/1` and hints; log: `file-loaded` → `playback-restart` → `resume saved` → `play-to-loaded: 410 ms`. |
| Playback info | `14`: seven rows with real values — 1280×720 25 帧, H 硬解 1.0M, AAC 132k, 1.68 MB/s, 27.8 秒, 0, +0.000 秒. No overlap with banner. |
| Volume | `15`: lower-centre box x302..722/y628..688, `音量 [blocks] 80`, info card still readable; settings saved `volume=80`. |
| SELECT cycle | `14` both, `16` clean video after second press (`play_hints=off`, `play_info=off`), `13` after the cycle returned to hints; log `play overlay: both/off/hints`. |
| Feedback / pause | `17`: `已收藏 广东民生` lower-centre toast; `20`: `已暂停` card with `A 继续 / B 返回`; `21`: B returned to the list with row 5 focused, `►` last, `♥` favourite. |
| Fast zapping | Two Down presses 0.35 s apart: first target loaded immediately, only the last target loaded at +0.5 s (`play 大湾区卫视` → `play 广州综合`, 2 loads for 2 presses); `18` shows connecting 广州综合, `19` shows video after `play-to-loaded: 3750 ms`, `zap-to-loaded: 3930 ms`. |
| Failure card | 广东体育's three lines all failed on the real network: `12` shows `广东体育 暂时无法播放`, `3 条线路都无法打开。可能是网络不稳定，或这个节目源已失效。`, hint, `重新连接` focused + `播放下一个频道` + `返回列表`. Choosing `播放下一个频道` played 广东民生. |
| Menu / About / Quit | `22` menu (`节目源`, `重新读取当前源`, `设置`, `关于`, `退出`); `34` About shows `v0.42.0-UNKNOWN · Lua UI · 1024×768`, current decoder `硬件解码 (rkmpp-copy)`, requested setting; `35` quit confirm `继续看` focused; right+A exited cleanly (`quit from menu`, mpv rc=0). |
| Settings tabs | `23` 播放 (6 rows, focused value `← 开 →`, description), `24` 硬件解码 explanation `…当前使用：硬件解码 (rkmpp-copy)。`, `25` 列表, `26` 外观 (modern omits 扫描线/启动画面), `27` 维护; R1 switched tabs in order. |
| Confirm / logs / sources | `28`: clear-lines confirm with safe `保留` focus; `29`: 82-line app log viewer, newest first; `30`: 节目源 `共 10 个`, `► guovin2`, channel counts; `31`–`33`: add-source default `https://`, shortcut row, R1 inserts `www.`, B returns and reopening keeps `https://www.a`. |
| First run | Temporary empty playlist: `40` `还没有节目源` + explanatory lines + `下载推荐源 / 输入链接 / 退出`; `41` 输入链接 opens add-source; `42` 退出 opens quit confirm with safe focus. |
| Retro amber | `36` (before glyph fix) → `37` (after): 15-row pixel list, underlined current tab, fitted strip, `♦` favourite, same values/side panel/hints; `38`–`39`: same four settings tabs, rows, descriptions and safe-focus confirm work in bitmap mode (`bitmap modal render failed` count 0). |
| Idle cost | `[bench] startup` 140–210 ms, `render` 10–80 ms; `stop-to-list` 10 ms; no `Lua error` in any launcher log across the pass. |

## Device regression scripts (reused)

- `spike/p4b_regression.sh` (scratch HOME `/tmp/tern_reg`, copy of installed src, direct mpv): **16/16 PASS** (`verification/.../p4b_regression_run.txt`). Covers modern startup 633/300/37, settings → 列表 mode toggle, 外观 theme → dos386, clean quit, relaunch with saved settings, source switch to `live`, refresh current source, dead-line → working-line failover with `file-loaded`/`playback-restart`/resume, volume +5/log/save, no Lua errors, no leftover mpv.
- `spike/p11_feature_regression.sh` (scratch `/tmp/tern_feat11`): **24/24 PASS** (`p11_feature_regression_run.txt`). Covers hidden-group startup (633 channels, 270 rows, 35 tabs), start modes first/auto, playback options, persistent hints + new SELECT cycle, list volume, auto_failover=off, 播放/列表/外观/维护 tabs, aspect change, log source toggle, add-source local copy.
- The first run of each script failed only on the stale expectations/timing listed above (p4b 15/16, p11 22/24); after the script fixes both are green. Running them copied no state into the installed tree.
- Off-device suite after the new regressions and retro-overlay tests: **119/118** (64 audit + 36 extras + 18 modules); baseline audit against the pre-fix snapshot 4/55/5.

## Still not verified on hardware (first pass — superseded below)

The list below records what the **first pass** had not covered. The second pass (§1–§5) and the user's physical checks then covered these: controller hold/analog safety, the Wi-Fi-off buffering path, the 10-minute soak, malformed-playlist/START fallback, first-run `下载推荐源`, HDMI margins, Small-text readability and the first-time button map. Kept as the pass record; the authoritative results are in the second-pass sections and [README.md](../README.md#device-checks-completed-2026-12-17).

- D-pad hold-repeat (U1) via a real/virtual gamepad and the new analog-stick `i/k/j/m` safety under gptokeyb — the pass used the raw keyboard injector, which bypasses gptokeyb. (`= repeat` config is present; old p13 evidence only covers the binary.)
- Buffering card after a real mid-playback stall / Wi-Fi-off (F2). The card and countdown are covered off-device; losing Wi-Fi would also cut SSH. Use the audit's Wi-Fi-off check next.
- 10-minute buffer soak (F12), broken-playlist START → `fallback.conf` exit (F3), a first-time user's button-map test, HDMI crop margins, and Small-text readability at normal holding distance (UI-UX §9).
- First-run `下载推荐源` was not run to completion (to avoid rewriting the device's real sources); only its buttons and add-source path were exercised.

---

## Second pass — follow-up to the user's physical checks (same day)

The user completed the physical checks (real-controller hold and stick drift, readability, HDMI margins, first-time button map, Wi-Fi-off stall) and reported they matched the expected behaviour. The automatable follow-ups below were then run over SSH.

### 1. Controller hold-repeat and analog safety (U1/U9)

- An isolated `gptokeyb` probe with an evdev virtual gamepad (same tern.gptk, installed private gptokeyb) produced: A → `KEY_C`; a D-pad tap → one `KEY_DOWN`; a **1.8 s D-pad hold → 23** `KEY_DOWN` press/release pairs; a held left-stick Y axis (1.5 s) → **one** `KEY_K` only. This confirms `= repeat` on the D-pad and the one-shot analog mapping emitted by gptokeyb.
- The earlier **user physical test** is the authoritative end-to-end result for the actual controller and gamepad path. Our integrated virtual-pad attempts under the launcher were inconclusive: gptokeyb did not pick up the synthetic controller in that setup (isolated probe did), so no product change is claimed from those attempts. `/storage/.config/SDL-GameControllerDB/gamecontrollerdb.txt` was restored byte-identical (`8ab14911…b50d55`).
- Shots `44`–`46` are the virtual-pad attempts (selection unchanged); they are diagnostic, not a pass claim.

### 2. F3 malformed playlist + dead-UI START fallback

- Saved `guovin_api.m3u` (SHA-256 `77c85870…c046841`), appended a channel whose name ends in a lone `0xE2` byte and launched through the real launcher: **804 channels / 332 rows / 38 tabs**, zero Lua errors, UI usable; START opened the menu (`47`, `48`). The playlist was restored byte-identical afterwards.
- A temporary copy of the launcher pointing at `/tmp/broken_startup.lua` (which raises an error before any key bindings) logged `[broken_startup] Lua error: … simulated startup failure before key bindings`. Pressing START (`q`) via keyinject exited the dead session via `fallback.conf`: **`Exiting... (Quit)`**, `mpv exit rc=0`, no processes left, EmulationStation active. No installed file was changed for this test.

### 3. First-run `下载推荐源` end-to-end

- Ran with an isolated `TERN_TV_DIR=/storage/roms/.tern-uiux-test/firstrun_tv` and a temporary empty saved playlist, so the user's real source directory was untouched.
- Pressing A on the focused `下载推荐源` button showed `正在更新 7/8：iptvorg_tw.m3u` with `B 取消更新` (`51`), completed all 8 downloads in ~4 s (`source update: ok=8 fail=0 cancelled=false`), and auto-opened `guovin_api` (803 channels) with the modern list (`52`).
- Cancel and partial-failure variants were covered off-device, not re-run on hardware. The temporary TV directory was removed.

### 4. Controlled mid-playback stall attempt

- Blackholing the playlist host (`173.208.234.146`) had no effect because the HLS media came from `198.204.234.58`. Blackholing the media host produced EOF/error handling, not a `paused-for-cache` transition: log shows `播放中断，正在重连…`, then `end-file reason=error`, `goodline removed after failure: 广东珠江`, `failover next line 2`, and line 2 played (`play-to-loaded: 580 ms`).
- No buffering card was independently captured this way. The card/countdown are covered off-device, and the **user's Wi-Fi-off test** is the hardware evidence for the buffering path. Both blackhole routes were removed; `ip route` is back to the normal default+LAN entries.

### 5. 10-minute playback soak

- Started 17:39:18 CST on the amber build playing **广东珠江 line 2** (hardware `rkmpp-copy`), 21 samples every 30 s for 600 s; raw CSV is `verification/uiux-device-20261217/soak.csv`.
- mpv PID `2536424` stayed alive for the whole run and was still the same process at the end; CPU time went 15770 → 55699 ticks = **399.3 s CPU over 600 s = 66.5%** of one core (all threads), block temperature 58.5–60.2 °C with no rising trend (59.05 → 59.61 °C).
- RSS 231,532 → 236,544 kB, i.e. **+5.0 MB (+2.2%)** over 10 minutes (still rising by ~0.25 MB per 30 s at the end — small but worth a longer soak); no OOM, no process restart.
- `tern.log` stayed at the same 42 lines (no errors, no failover, no key events), no `Lua error`; `58` (mid) and `59` (end) show the stream still playing at 1920×1080, H 硬解 2.2M, 28 s buffer.
- Caveat: one 10-minute run on one 1080p stream; this is not the 32 MiB/0-back-buffer long soak (F12) in its original multi-hour sense — launcher already applies those two flags.

### 6. Retro playback overlay gap found and fixed (post-`uiux2`)

- While testing the user's amber theme, the legacy ASS overlay path was still the old one: 10-row `实时信息`, `缓冲中…`, `B/START 返回`, old hint wording and top/old volume layout. This was not covered by the first pass (which checked retro list/settings only) and had been left behind; it is now rewritten:
  - `播放信息` has the same 7 rows and values as modern (`画面/视频/音频/网速/缓冲/丢帧/音画同步`, frame rate joined to resolution, bitrate to codec);
  - connecting card respects the 0.3 s visibility flag and shows `正在连接 <name>` / `线路 i/n，已等待 N 秒（最多 T 秒）` / `B 取消` / `→ 换下一条线路`;
  - buffering card respects the 1 s visibility flag and shows `网络较慢，正在缓冲` + countdown or `正在等待信号恢复`;
  - paused card `已暂停` with `A 继续 / B 返回`; lower-centre `已收藏 …` messages and `音量` OSD now use the modern 420×60 zone at y 628;
  - hint strip uses the new map (`B 返回`, `SELECT 信息/隐藏`, `L1/R1 换台`, `X 换线`) and drops items from the end to fit, like modern.
- Verified on device in amber with Unifont/theme colours: `53` list after fix, `54` banner + new hint strip, `55` seven-row info, `56` lower-centre volume with info card (no overlap). Modern overlays are unchanged and the 118 off-device tests pass (36 extras include the new retro-overlay tests for amber and mono).
- This changes `tv.lua` after the `uiux2` archive; `uiux4` added the underline clearance in §7, and the final archive after the wording fix in §8 is **`tern-tv-beta-20261217-uiux5`** (see `release/SHA256SUMS`).

### 7. Tab underline clearance and the U+231E/U+231F suggestion (uiux4)

- On the amber bitmap list the 4-screen-px underline sat at virtual rows 44–46 while the 16 px tab glyphs occupy through row 45: pixel zoom of `37` showed the line touching/clipping the bottoms of the current group name (e.g. `央视频道`). This is the reported "underlined group tab hides group name".
- **U+231E (BOTTOM LEFT CORNER) / U+231F (BOTTOM RIGHT CORNER) are not available in any bundled font** — checked cmap coverage of Liberation Sans Regular, Droid Sans Fallback, Unifont 18 and Fusion Pixel: all four lack both codepoints. Drawn via `U.text` they would be missing/tofu on the device, and the bitmap atlas has no such glyphs. They were therefore not used; the same corner idea could be drawn as rectangles if a bracket-style focus is still preferred.
- Instead the retro tab labels were raised one virtual pixel (y 30 → 29) and the underline moved to y 46–47 with 2 virtual rows (exactly 4 screen px on the 2× canvas), leaving a clear row above the divider at y 49. Verified by pixel crop of `61`; `60` is the first y-46-only attempt. Modern underline already has clear space below the glyphs and is unchanged.
- No separate **video-resolution** setting exists: 播放 has `画面比例` (原始/填满裁切/拉伸) and the bitrate cap described in §8, which is not a resolution cap. The info card shows the native stream resolution (e.g. 1920×1080) and SDL scales it to the 1024×768 panel. Adding a true resolution preference would require HLS variant filtering (or an output-scale control), not just another mpv flag.

### 8. Video-resolution investigation and wording fix (uiux5, user-approved option 2)

- **What mpv can do:** only `--hls-bitrate` exists (`options.rst`); it selects HLS variants by **BANDWIDTH**, not resolution. FFmpeg's HLS `struct variant` stores only `bandwidth`; mpv's demux_lavf selection compares `variant_bitrate`. There is no resolution selector in the bundled stack.
- **What the live sources offer:** read-only sampling through the device's network:
  - `guovin_api`: 31 sampled channels → 12 valid `#EXTM3U`; 2 were master playlists, **each with only one variant**; none had a `RESOLUTION=` attribute.
  - `guovin2`: 24 sampled → 19 valid; 2 single-variant masters; none multi-variant.
  - Working CCTV-2 and 广东珠江 URLs resolve to **direct media playlists** (segments directly, no `#EXT-X-STREAM-INF`).
  - So the current source has one effective resolution per channel; a resolution menu would be inert there. A real one would need our own HLS master parsing/variant choice (only helps future multi-variant sources).
- **Chosen fix (option 2):** renamed `清晰度上限` → **`码率上限`**; values are now `不限` / `5 Mbps` / `2.5 Mbps` / `1 Mbps`; description: `限制多码率 HLS 的最大带宽；单码率源不受影响，不限表示不限制。`; the change confirmation says `码率上限: …`. Behaviour (the `hls-bitrate` cap) is unchanged; old ASS fallback labels were updated too. `tests/test_extras.py` now asserts the new label, absence of `清晰度上限`, the description and the `1 Mbps` value; 118 tests pass.
- Verified on the device in amber (`62`): the focused row reads `码率上限`, `← 不限 →`, and the full description fits on one line; pressing RIGHT gives `← 1 Mbps →`, `码率上限: 1 Mbps` and `bitrate=1000000` in settings (`63`). The test value was reverted and the user's pre-test state restored.
- Deferred (not implemented): resolution-aware HLS master prefetch, output downscale, transcoding. The old `清晰度上限` wording was misleading because most current streams are single-variant.
