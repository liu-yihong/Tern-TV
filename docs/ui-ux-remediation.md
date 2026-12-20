# Tern TV — UI/UX revision (UI-UX.md implementation)

**Scope:** implements [UI-UX.md](../reports/UI-UX.md) (which replaces audit U1–U13 and adds U14–U17). It builds on the audit remediation in [audit-remediation.md](audit-remediation.md) and [phase-16.md](phase-16.md). The revision shipped in `tern-tv-beta-20261217-uiux5` and was exercised on the NGP45HT on 2026-12-17 — see [device-uiux-20261217.md](device-uiux-20261217.md); the user's physical pass covered the remaining UI-UX §9 checks (real controller, readability, HDMI margins, first-time button map, Wi-Fi-off stall). Findings raised by the second audit of that build are tracked in [audit2-remediation.md](audit2-remediation.md).

## Design system

- **One module:** `src/ui.lua` (copied from the supplied `ui-ux-mockups/ui.lua`, adapted so list items accept named fields) provides `U.text`, `U.width`, `U.fit`, `U.wrap`, `U.list`, `U.hints`, `U.buttons`, `U.window`, `U.rect`, `U.box` and the modern tokens `U.T`.
- **Palette:** `U.T` = canvas `05090D`, panel `0E1820`, raised `1B2D39`, line `35586A`, text `F0F3F5`, dim `AAB8C2`, accent `9CD7FF`, danger `FF9999`, focusBg `FFD54A`, focusFg `10181F`. Modern drawing no longer uses literal colours; the final ASS for every list/dialog comes through `U`.
- **Type:** Latin in Liberation Sans and Chinese in Droid Sans Fallback at 1.2× (`U.text` switches runs), using the bundled fonts only. Sizes are Title 36 / Body 30 / Small 26. The separate Noto font added during the audit pass was removed; `THIRD_PARTY.md` and the release no longer list it.
- **Layout:** 24 px side margins, title centre y 36, tabs y 86, hints y 732; modern channel rows 44 px (13 rows, up from 15 smaller rows); dialogs use a 60 px button; shared list has a focus bar, right-aligned value, automatic scrolling and position bar.
- **Playback zones:** banner top-left (24,24), 7-row info card top-right (598,24), centring card for connecting/buffering/paused at y 286, shared lower-centre zone y 628–688 for volume or short message, hint strip y 732.

## Controls and interaction

| Area | Implemented behaviour |
|---|---|
| Channel list | ↑↓ move (D-pad `= repeat`); ←→ previous/next group; A play; X line picker; Y favourite; L1/R1 page; L2/R2 volume; SELECT all groups; START menu. B on root does nothing. |
| Playback | ↑↓ previous/next channel; ←→ previous/next line; A pause/resume; B back/cancel connect; X next line; Y favourite the playing channel; L1/R1 channel; L2/R2 volume; SELECT hints → hints+info → hidden; START back. |
| Settings/dialogs | ↑↓ move; ←→ change value / 2-button choice; A choose or switch on/off; B back; L1/R1 settings tabs or list page; SELECT clears add-source text; START confirms typing otherwise back. |
| Fast zapping | First UP/DOWN/L1/R1 press loads immediately; further presses inside the same 0.5 s burst only update the banner name and load last at +0.5 s. |
| Analog sticks | Dedicated one-shot keys `i/k/j/m`; behave as arrows outside playback and are ignored during playback, so drift cannot zap, switch line or open the info card. |
| Select cycle | Default `play_hints`/`play_info` decide the starting state; SELECT cycles hints-only → both → hidden → hints-only and persists both settings. |
| Confirmation safety | Focus starts on the safe choice (继续看 / 保留 / 取消); LEFT/RIGHT or UP/DOWN moves between buttons; A activates; B cancels. |

## Screens

- **5.1 Channel list:** title is the source name; top-right is `第 N / M 组`; current tab is bright with a 4 px light-blue underline; 13 rows with number, `►` last played, `♥` favourite, name and one value (`N 线路`, `限地区`, `非全天` or combined). Side panel wraps the full name over up to four lines, then group, line count/remembered line, region/非全天 status, 已收藏 and 上次播放. No URL and no repeated hints. Long English names are fitted by measured width.
- **5.2 All groups:** SELECT opens `全部分组` (content groups only) at the current group, with per-group channel counts, `►` current mark, 12-row window, L1/R1 paging, A jump and B back.
- **5.3 Playback:** volume moved to lower centre (302..722 × 628..688); info card is `播放信息` with 7 rows (画面, 视频, 音频, 网速, 缓冲, 丢帧, 音画同步); frame rate joins resolution, bitrate joins codec; the channel banner holds `线路 i/N`; Y says `已收藏 <name>` / `已取消收藏 <name>`; X on a single-line channel says `这个频道只有 1 条线路`.
- **5.4 Connecting/buffering:** connecting card appears only after 0.3 s (`正在连接 <name>`, `线路 i/N，已等待 N 秒（最多 T 秒）`, `B 取消`, `→ 换下一条线路`); hidden at playback-restart. `paused-for-cache` shows `网络较慢，正在缓冲` after 1 s with `N 秒后自动换到线路 i` (or `正在等待信号恢复` when one line / auto-failover off); line switches at 12 s.
- **5.5 Failure:** title `<name> 暂时无法播放`; reason lines (e.g. `5 条线路都没有响应。可能是网络不稳定，或这个节目源已失效。`), hint `如果多个频道都打不开，请到“节目源”更新。`; buttons `重新连接`, `播放下一个频道`, `返回列表`, first focused; retry starts from line 1.
- **5.6 First run/empty lists:** status card `还没有节目源` with the exact explanatory line, `下载推荐源` / `输入链接` / `退出` buttons; A runs the updater with in-card progress and opens `guovin_api`; B cancels. Empty 收藏/最近/hidden-group states use the wording from §6 and show no selection bar.
- **5.7 Settings:** four tabs (播放/列表/外观/维护) switched by L1/R1, no tab scrolling. 播放: 自动换线, 连接超时, 画面比例, **码率上限** (renamed from 清晰度上限 after the device-side resolution investigation; values 不限 / 5 Mbps / 2.5 Mbps / 1 Mbps; it is an HLS bandwidth cap for multi-variant sources), 解码策略, 硬件解码（实验）. 列表: 列表模式, 显示序号, 隐藏分组, 启动时, 记忆可用线路. 外观: 主题, 扫描线, 启动画面, 频道名牌, 操作提示, 播放信息, 音量显示 (scanlines hidden in modern; splash hidden in modern/mono). 维护: 清除记忆线路, 查看运行日志, 恢复默认设置. Focused rows show `← value →`; the bottom line explains the focused setting. A also toggles on/off rows.
- **5.8 Sources/lines/add:** sources use the shared list with `共 N 个`, `►` on the in-use source and `N 个频道` values; lines show `线路 i` + host, `►` on the remembered line, and open scrolled to the remembered/current row. Updating shows `正在更新 i/8：name` with B cancel and the §6 result wording. Add source starts with `https://`, has a `快捷词` row (https://, www., .m3u, .m3u8, /storage/roms/TV/, inserted with L1/R1), keeps a draft when B is pressed, and uses the revised bad-download message.

## Wording and retro

- All §6 table strings were applied: empty states, connecting, failover timeout/refused/stalled, failure title/detail/buttons, quit/clear/reset confirmations with safe focus, `重新读取当前源`, update result, bad download, hardware-decode help line, and `不限` for resolution. Source badges `[Geo-blocked]` / `[Not 24/7]` are translated to `限地区` / `非全天` in values and details, and stripped from displayed names (U17).
- **Retro §7:** keeps the bitmap renderer, 15 rows and pixel fonts; current tab is underlined (not filled); list title/side panel/row values/hints/empty/first-run/confirm/fail/source/group/line wording mirror modern; source and line lists use the scrolling windows; weak colours were raised in `bitmap.lua` (`amber.dim C88200`, `green.dim 6EC86E`, `dos386.danger FFAAAA`). `THEMES` is now generated from `Bitmap.PAL`, so the ASS overlay palette cannot drift from the bitmap palette.

## Verification

- Off-device LuaJIT harness at the time of the UI/UX revision: **119/118 pass** via `tests/run_tests.py` — 64 audit tests, 36 UI/UX & extra-coverage tests, 18 module tests. The tests run the real `src/*.lua` with the mpv stub and were updated to the revised screens/controls/wording; the 36 extras include retro playback-overlay checks for amber and mono. Later AUDIT-2 work adds `tests/test_audit2.py`; the current totals and commands are in the [README](../README.md#verification).
- `tests/run_baseline.py`: the 64-test audit suite against the pre-audit snapshots in `tests/baseline/` gives 4 passed / 55 failed / 5 errors.
- Device scripts `spike/p4b_regression.sh` and `spike/p11_feature_regression.sh` were updated for tabbed settings, the new SELECT cycle and row positions; on the device on 2026-12-17 they ran **16/16** and **24/24** PASS after their stale expectations/timings were fixed (device report).
- **Device pass 2026-12-17:** see [device-uiux-20261217.md](device-uiux-20261217.md). The screens, playback/overlay/failure/first-run/settings/add-source flows, fast zapping and amber retro theme were exercised on the NGP45HT; p4b = 16/16 and p11 = 24/24. The pass caught and fixed three real-device issues the stub could not: L1/R1 page crash, real-mpv events without entry ids leaving the connecting card up, and tab-strip overflow / retro heart glyph. A second pass then rewrote the retro playback overlay (it had been left on the old 10-row wording), tested a malformed UTF-8 playlist and dead-script START fallback, completed the first-run download end-to-end in an isolated source dir, ran gptokeyb virtual-pad probes, and soaked playback for 10 minutes (same PID, no errors; RSS +5.0 MB, 66.5% one core, 58.5–60.2 °C). The user's physical checks covered the real controller, readability/margins, first-time button map and Wi-Fi-off stall. All items requested for the handheld have now been exercised; first-run cancel/partial-failure were not re-run on hardware. No mockup is claimed as a device screenshot.
