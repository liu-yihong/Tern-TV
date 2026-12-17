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
- Off-device suite after the new regressions: **116/116** (64 audit + 34 extras + 18 modules); baseline audit against the pre-fix snapshot 4/55/5.

## Still not verified on hardware

- D-pad hold-repeat (U1) via a real/virtual gamepad and the new analog-stick `i/k/j/m` safety under gptokeyb — the pass used the raw keyboard injector, which bypasses gptokeyb. (`= repeat` config is present; old p13 evidence only covers the binary.)
- Buffering card after a real mid-playback stall / Wi-Fi-off (F2). The card and countdown are covered off-device; losing Wi-Fi would also cut SSH. Use the audit's Wi-Fi-off check next.
- 10-minute buffer soak (F12), broken-playlist START → `fallback.conf` exit (F3), a first-time user's button-map test, HDMI crop margins, and Small-text readability at normal holding distance (UI-UX §9).
- First-run `下载推荐源` was not run to completion (to avoid rewriting the device's real sources); only its buttons and add-source path were exercised.
