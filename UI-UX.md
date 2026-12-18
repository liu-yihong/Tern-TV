# Tern TV UI and UX revision

**Date:** 2026-12-17  **Canvas:** 1024×768  **Status:** design spec, not yet built into the app

This replaces the "UI and UX findings" section (U1–U13) of `AUDIT.md`. The audit said what was wrong. This says what each screen should become, with wording, sizes, colours and build order.

The mockups are in `ui-ux-mockups/`. They were rendered at full size with your two bundled fonts and your real playlists. `ui.lua` in the same folder is the drawing code that produced the modern ones. None of this has run on the handheld yet.

## What changes

| | Now | Revised |
|---|---|---|
| Focus | Yellow text, or a bar at 1.39:1 contrast | One solid yellow bar everywhere, 12.7:1 |
| Smallest Chinese text | 14 px tall | 20 px tall |
| Chinese next to Latin text | Looks smaller | Matched, with no new font file |
| Colours | Literals, several entered in reverse order | One table, written once as RGB |
| Channel names | Cut at 26 and 16 characters | Cut only when out of room; full name in the side panel |
| Long lists | Two run off the screen | One shared list that always scrolls |
| Groups | One step at a time through up to 78 tabs | SELECT opens a full group list |
| ↑ ↓ in playback | ↑ toggles an info card, ↓ does nothing | Change channel |
| First run | A dead end | One button downloads sources |
| Failure | `返回` focused, no reason given | Says why, `重新连接` focused, offers the next channel |

**One trade-off:** larger text means 13 channels per page in the modern theme instead of 15. L1/R1 paging and the group list make up for it. Retro themes keep 15.

## Corrections and additions to the audit

- **U4, text size:** I suggested adding a new font. You don't need one. Drawing Chinese at 1.2× the Latin size with the bundled Droid font matches the two scripts.
- **U14 (new):** Retro themes highlight the current tab and the focused row the same way, so two things look focused. Underline the tab instead.
- **U15 (new):** In settings, A does nothing on on/off rows. It should switch them.
- **U16 (new):** Pressing B while adding a source discards the typed link. Keep it as a draft.
- **U17 (new):** `[Geo-blocked]` and `[Not 24/7]` sit untranslated inside channel names. Show them as `限地区` and `非全天`.

---

## 1. Rules

1. **Exactly one thing looks focused.** Yellow fill means "you are here" and is used for nothing else, apart from button names in hints.
2. **Light blue means state:** current tab, favourite, last played, current value.
3. **Never use colour alone.** Focus also changes fill and weight; state also has a symbol or word.
4. **Every wait shows what is happening, for how long, and how to leave.**
5. **B always goes back one step.** Returning to a list restores the same row.
6. **Nothing a person must read is smaller than the Small size.**

## 2. Foundations

### Colour (modern theme)

| Token | RGB | Use | Contrast on panel |
|---|---|---|---:|
| `canvas` | `05090D` | Screen background | |
| `panel` | `0E1820` | Lists, cards, dialogs | |
| `raised` | `1B2D39` | Unfocused buttons | |
| `line` | `35586A` | Borders, empty volume blocks | decorative |
| `text` | `F0F3F5` | Main text | 16.1 |
| `dim` | `AAB8C2` | Secondary text | 8.8 |
| `accent` | `9CD7FF` | State | 11.6 |
| `danger` | `FF9999` | Error text | 8.8 |
| `focusBg` / `focusFg` | `FFD54A` / `10181F` | Focus fill / text on it | 12.7 |

Convert to ASS order in one place only:

```lua
local function ass(rgb) return rgb:sub(5, 6) .. rgb:sub(3, 4) .. rgb:sub(1, 2) end
```

### Type

| Name | Latin `\fs` | Chinese `\fs` | Chinese height | Use |
|---|---:|---:|---:|---|
| Title | 36 | 43 | 29 px | Screen title, channel name in the side panel |
| Body | 30 | 36 | 24 px | Rows, buttons, messages |
| Small | 26 | 31 | 20 px | Hints, values, details |

Use two weights only: regular, and bold for titles and focus. `U.text` in `ui.lua` switches font and size for Chinese runs. `U.width` measures real glyph widths, and was within 2 px on six test strings.

### Layout

- 24 px side margins. Title centred on y 36, tabs on y 86, hints on y 732.
- List rows are 44 px tall, and 46–52 px in dialogs.
- Playback has five fixed zones, so overlays cannot collide:

| Zone | Content |
|---|---|
| Top left | Channel name and line |
| Top right | Playback info |
| Centre | Connecting, buffering, paused |
| Lower centre, y 628–688 | Volume **or** a short message, newest wins |
| Bottom, y 704–756 | Button hints |

## 3. Shared components

| Component | Behaviour |
|---|---|
| **List** | Used for channels, lines, sources, groups and settings. Focus bar, right-aligned value, automatic scrolling, position bar when there is more |
| **Tabs** | Current tab is bright with a 4 px light-blue underline, never filled |
| **Button** | 60 px tall, verb-first label. Focused is yellow, others are outlined |
| **Hint bar** | Button name in yellow, action in white. Drops items from the end if space runs out |
| **Status card** | Title, one detail line, and the buttons that work now |
| **Message** | One line in the lower centre, 2.5 s |

The scrolling rule, which fixes the source and line lists:

```lua
function U.window(focus, top, count, show)
  if focus < top then top = focus elseif focus > top + show - 1 then top = focus - show + 1 end
  return math.max(1, math.min(top, math.max(1, count - show + 1)))
end
```

## 4. Buttons

| Button | Channel list | Playback | Dialogs and settings |
|---|---|---|---|
| ↑ ↓ | Move, hold to repeat | **Previous / next channel** | Move |
| ← → | Previous / next group | **Previous / next line** | Change value or button |
| A | Play | Pause / resume | Choose, or **switch on/off** |
| B | Nothing (root) | Back to list, or cancel connecting | Back |
| X | Choose line | Next line | Add source |
| Y | Favourite | Favourite the **playing** channel | Update sources |
| L1 / R1 | Page | Previous / next channel | Page, or switch settings tab |
| L2 / R2 | Volume | Volume | |
| SELECT | **All groups** | **Hints → hints + info → hidden** | Clear text |
| START | Menu | Back to list, unchanged for now | Confirm when typing, otherwise back |

Three details matter here:

- **Hold to repeat.** Add `up = repeat` and the same for down, left and right in `tern.gptk`.
- **Keep stick drift out of playback.** ↑ ↓ will now change channel, so map the sticks to separate keys (for example `left_analog_up = i`) and treat those as arrows only outside playback.
- **Fast zapping.** Play the first press at once. For further presses within 0.5 s, update the channel name but load only the last one. This also stops a held button from opening a dozen streams.

The hint strip stays on until hidden, as you chose in Phase 11. TV guidelines usually fade it after about 5 seconds.

## 5. Screens

### 5.1 Channel list
![Channel list](ui-ux-mockups/list.png)

- The title is the source name. The total channel and row counts go, and the group position replaces them.
- Each row shows number, `►` last played, `♥` favourite, name, then one value: `限地区`, `非全天` or `5 线路`.
- The side panel shows the full name on up to four lines, then group, lines, and favourite or last-played state. The URL and the repeated hints go.
- `收藏` and `最近` remain the first two tabs.

With long English names: [list_us.png](ui-ux-mockups/list_us.png). **Code:** `render` list branch, `modern_chrome`, `tab_strip`.

### 5.2 All groups (new)
![All groups](ui-ux-mockups/groups.png)

SELECT opens it on the current group. A jumps there, B returns. In `iptvorg_us`, the 76 groups fit on 6 pages, instead of up to 39 presses of ← or →.

### 5.3 Playback
![Playback](ui-ux-mockups/play.png)

- Volume moves to the lower centre, so it no longer covers the info card.
- The info card goes from 10 rows to 7. Frame rate joins resolution, video bitrate joins codec, and the line number is already in the channel banner.
- Every action gets a visible answer. Y shows `已收藏 CCTV-1`. X on a single-line channel shows `这个频道只有 1 条线路`.

**Code:** `draw_play_overlay`, `draw_play_stats`, `draw_volume_osd`, `on_play_key`. Audit items F7 and F8 belong here.

### 5.4 Connecting and buffering
![Connecting](ui-ux-mockups/connecting.png)

- Show the connecting card only after 0.3 s, so fast channels don't flash it.
- Hide it when the picture appears, not when the stream opens (audit F6).
- Show the [buffering card](ui-ux-mockups/buffering.png) after 1 s without data, with a countdown to the automatic line change. This needs the stall detection from audit F2.
- With one line, or with `自动换线` off, the detail line reads `正在等待信号恢复`.

### 5.5 Playback failed
![Failure](ui-ux-mockups/fail.png)

`重新连接` is focused. It retries from the first line. `播放下一个频道` moves on without going back to the list.

### 5.6 First run and empty lists
![First run](ui-ux-mockups/firstrun.png)

- `下载推荐源` runs the updater with progress, then opens `guovin_api`. It needs the background downloads from audit F4, otherwise the screen freezes.
- No selection bar and no hints for buttons that do nothing.
- Empty 收藏, 最近 and hidden-group states get one line each (section 6).

### 5.7 Settings
![Settings](ui-ux-mockups/settings.png)

Sixteen rows plus a six-row subpage become four tabs, switched with L1/R1. No tab needs scrolling.

| Tab | Items |
|---|---|
| 播放 | 自动换线, 连接超时, 画面比例, 清晰度上限, 解码策略, 硬件解码 |
| 列表 | 列表模式, 显示序号, 隐藏分组, 启动时, 记忆可用线路 |
| 外观 | 主题, 扫描线, 启动画面, 频道名牌, 操作提示, 播放信息, 音量显示 |
| 维护 | 清除记忆线路, 查看运行日志, 恢复默认设置 |

- The focused row shows `← 值 →`, and a line at the bottom explains it.
- Hide 扫描线 in the modern theme, and 启动画面 in modern and mono, where they do nothing.

### 5.8 Sources, lines and adding a source
![Sources](ui-ux-mockups/sources.png)

- Sources and lines both use the shared list. The source in use is marked `►` and shows its channel count.
- The line picker opens on the remembered line and shows `线路 2` with the host name, not a cut-off URL.
- While updating: `正在更新 3/8：iptvorg_zho`, with B to cancel.
- **Adding a source:** keep the keyboard, start with `https://` filled in, and add a row of shortcuts: `https://`, `www.`, `.m3u`, `.m3u8`, `/storage/roms/TV/`. Keep the text if the user presses B.

## 6. Wording

| Where | Now | Revised |
|---|---|---|
| No sources | 未找到直播源。请把 .m3u 放到 /storage/roms/TV/ | **还没有节目源** / 下载推荐源后就可以开始看电视，需要联网。 |
| No favourites | 此标签没有频道 | 还没有收藏。在频道上按 Y 即可收藏。 |
| No recents | 此标签没有频道 | 还没有播放记录。看过的频道会出现在这里。 |
| All groups hidden | 此标签没有频道 | 所有分组都已隐藏。按 START，在设置中重新显示。 |
| Connecting | 正在连接 CCTV-1... | **正在连接 CCTV-1** / 线路 2/5，已等待 6 秒（最多 20 秒） |
| Line timed out | 线路 1 无响应，正在尝试 2/5 | 线路 1 没有响应，正在换到线路 2 |
| Line refused | 线路 1 无响应，正在尝试 2/5 | 线路 1 无法打开，正在换到线路 2 |
| Stalled | *(nothing)* | **网络较慢，正在缓冲** / 8 秒后自动换到线路 2 |
| All lines failed | 所有线路均无法播放 | **CCTV-1 暂时无法播放** / 5 条线路都没有响应。可能是网络不稳定，或这个节目源已失效。 |
| Failure buttons | 重试 · 返回 | 重新连接 · 播放下一个频道 · 返回列表 |
| Quit | 确定退出 Tern TV？ 取消 · 确定 | 退出 Tern TV？ 继续看 · 退出 |
| Clear lines | 确定清除记忆线路？ 取消 · 确定 | 清除所有记忆线路？下次播放会从第 1 条线路开始。 保留 · 清除 |
| Reset | 确定恢复默认设置？ 取消 · 确定 | 恢复默认设置？收藏和播放记录会保留。 取消 · 恢复默认 |
| Menu item | 刷新当前源 | 重新读取当前源 |
| Update result | 已更新 7 个节目源，1 个节目源更新失败，可能没有联网。 | AUDIT-5 UX-T: first run `下载失败。请检查网络后重试，或选 输入链接。`; all failed `N 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。` |
| Bad download | 链接下载失败，请检查地址 | 没有下载成功。请检查网络和地址，再按 START 重试。 |
| Hardware decoding | 开(重启) | 开 / explained below the list: 重新打开 Tern TV 后生效，当前使用：软件解码 |
| Resolution cap | 最高 | 不限 |

In confirmations, focus starts on the safe choice.

## 7. Retro themes

![Amber](ui-ux-mockups/retro.png)

Keep the pixel look, 16-pixel font and 15 rows. Change four things:

1. Underline the current tab instead of filling it.
2. Use the same content, hints and wording as modern.
3. Scroll the source and line lists with `U.window`.
4. Raise three weak colours:

| Theme | Token | Now | Revised | Contrast |
|---|---|---|---|---|
| Amber | `dim` | `965F00` | `C88200` | 3.7 → 6.2 |
| Green | `dim` | `328C32` | `6EC86E` | 4.7 → 9.6 |
| DOS 386 | `danger` | `FF5555` | `FFAAAA` | 4.2 → 7.3 |

`THEMES` in `tv.lua` and `PAL` in `bitmap.lua` both define these themes today. Generate one from the other so they cannot drift.

## 8. Build order

| Step | Work | Size | Done when |
|---|---|---|---|
| 1 | Key repeat, A switches on/off rows, Y and X messages, new wording | Small | Holding ↓ scrolls; every press in playback shows a result |
| 2 | Add `ui.lua`: colours, text, list, buttons, hints | Medium | No colour literals left in modern drawing code |
| 3 | Move every modern list and dialog to the shared list | Medium | 22 lines and 18 sources scroll correctly |
| 4 | Channel list, side panel, group list | Medium | The longest name in the sampled lists shows in full, on 4 lines |
| 5 | Playback zones, new button map, fast zapping | Medium | Volume and info never overlap; stick drift does nothing in playback |
| 6 | First run, failure and buffering cards | Medium | Needs audit F2, F4 and F6 first |
| 7 | Settings tabs, retro changes | Medium | All five themes show the same items |

Steps 1 to 3 fix most of what users will notice. Update `spike/p4b_regression.sh` and `p11_feature_regression.sh` along the way, because they navigate by row position and button.

## 9. Check on the device

1. **Size:** can you read Small text at normal holding distance? If not, raise Small to 28 before anything else.
2. **Speed:** the app logs a `[bench]` render time at startup. Compare it before and after step 3.
3. **Buttons:** let someone who hasn't used the app change channel, change line and go back without help.
4. **HDMI, if you use it:** margins are 24 px. Older TVs may crop the edges, so a "TV margins" setting of about 5% would be a sensible later addition.

## 10. Decisions for you

| Question | My recommendation |
|---|---|
| ↑ ↓ change channel, and info moves to SELECT? This changes a Phase 15 habit | Yes |
| 13 larger rows instead of 15? | Yes, after checking size on the device |
| START in playback: keep as "back", or open playback settings over the video? | Keep for now, revisit after step 7 |

## Guidance used

- **[webos-tv-app](https://github.com/asdf17128/webos-tv-app-skill)** `reference/design.md`: filled focus bar, off-white text, accent reserved for state. Its text sizes were not copied, as they assume a 1080p TV across a room.
- **[tvos-design-guidelines](https://github.com/ehmo/platform-design-skills/blob/main/skills/tvos/SKILL.md)**: focus never by colour alone, focus memory, B always goes back, avoid relying on typing.
- **Design plugin:** `design-critique`, `design-system` and `ux-copy` for the review, token table and wording.
- **VectorLab UI/UX skills:** `empty-states`, `errors`, `verbs`, `loaders` and `surfaces` for states, labels and confirmations. Browser-only rules were skipped.
