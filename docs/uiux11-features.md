# Tern TV uiux11 — line check, pinyin/English search, volume levelling, listen-only mode

Date: 2026-12-18. Build: `tern-tv-beta-20261218-uiux11` (`Tern TV 2026.12.18 (uiux11)`). EPG was explicitly deferred; this pass does the four other medium/large candidates requested after uiux10.

## 1. Search — English + pinyin (菜单 → 搜索频道)

**Entry:** `START → 搜索频道` is the new 6th item in the main menu (appended after 退出 so existing menu indexes/actions stay unchanged). **uiux14 update:** search is now the first START menu item and the last query is remembered — see [audit3-remediation.md](audit3-remediation.md) (UX-A).

**UI:** a search input screen with the existing 5×10 keyboard (reused `SOURCE_KB_ROWS`), a live result count, then a results list. `A` on the keyboard appends a character; `X` deletes; `Y` toggles upper case; `SELECT` clears; `START` shows results; `B` returns. In results: ↑↓, L1/R1, `A 播放`, `B 返回搜索`. Search covers all visible groups (`allRows`); hidden groups stay hidden. `A` plays the selected result with the search result list as the zap list and sets `state.tab` to the result's group for a sensible return. Both modern and retro renderers are implemented.

**Pinyin matching (the online research):** [pinyin-match](https://github.com/xmflswood/pinyin-match) (MIT) is a common CJK pinyin-search design because it supports full pinyin, initials, mixed abbreviations, polyphones and partial final syllables while matching only from a syllable boundary (their examples: `cjc`, `cengjingcanghai`, `cengjingcangha`, `zengjingcang`; `engjingcanghai` is false). We implemented that model in Lua:

- `src/pinyin_data.lua` — 26,704 characters, generated from **pypinyin 0.55.0** `pinyin_dict.json` (MIT) by `spike/make_pinyin_data.py`; each codepoint has one or more toneless readings (`重庆` → 重 `zhong,chong,tong`; 乐 `le,yue`; 长 `zhang,chang`; 行 `xing,hang,heng`). Licence text: `assets/licenses/pypinyin-MIT.txt`; attribution in THIRD_PARTY §4.
- `src/pinyin.lua` — `M.match(name, query)` returns a score (0 = no match). Direct substring search is case-insensitive and ignores spaces/punctuation; then an ASCII query is matched against a DP over name tokens: full readings (`chongqing`, `hunan`, `yinyuepindao`), initials (`cq`, `hnws`, `yl`), mixed initials/full (`chongq`, `cqws`), and a partial final syllable. All readings of polyphonic characters are tried, so both `chongqing` and `zhongqing` find 重庆卫视. Matching starts at any character boundary, not inside a syllable (like pinyin-match). Direct ASCII matches rank before pinyin; earlier start index then source order.
- On-screen keyboard is ASCII, so the first scope handles English and pinyin letters. A Chinese query that reaches the matcher (e.g. via a paste path) also works through the direct substring check, but there is no Chinese IME on the on-screen keyboard. Per-character readings are used (not phrase-disambiguation tables), so ambiguous names may produce extra results — intentional recall-first behaviour.
- Query normalization strips spaces and punctuation, e.g. `chong qing` finds 重庆. Search result count is live while typing; `START` enters the list even when empty (shows 没有找到匹配的频道); `B` returns to the input text.

## 2. Line check — 测线

**Where:** open a channel's line picker (`X`), press **Y 测线** (the picker footer now lists `Y 测线`). The probe runs on **all lines of the current channel**. A whole-group/favourites sweep is not part of this pass.

- Sequential async subprocess: `curl -fsSL --connect-timeout 4 --max-time 8 --range 0-65535 -o /dev/null -w %{time_starttransfer} <url>` via `run_subprocess_async` (non-blocking). A small range is requested so this measures connect/first-byte latency, not a full stream download. Success = exit 0 + number (ms); anything else = -1 and shown as `超时`.
- The picker label becomes `线路 2 · 0.1 秒`; failures show `线路 3 · 超时`. Progress is in the header (`测线 1/5 · 5 条线路` modern) or the shell hint prefix (retro). Closing the picker increments `lineCheckSeq`, so in-flight callbacks are ignored and no further lines are started.
- Results are persisted by URL in `line_times.txt` (`<ms>\t<epoch>\t<url>`), valid 7 days, so stale/rotated URLs naturally drop out. `state.fastest_line_index(row)` picks the fastest successful result **only when no remembered goodline exists**; `settings.goodlines` still has priority. Manual line selection from the picker is unchanged.
- Device run on 重庆卫视 (guovin_full): 5 lines → line 1 785 ms, line 2 123 ms, lines 3–5 failed/timeout; shown as 0.8 秒 / 0.1 秒 / 超时, and the 5 entries were in `line_times.txt`. (The file was removed with the restored test state.)

## 3. Volume levelling — 音量均衡

- New play-settings row (8th, right after 睡眠定时), default 关 (`volume_level=0|1`). Description: `平衡不同频道的音量（mpv dynaudnorm）。`
- `apply_playback_options()` sets mpv's `af` property to `dynaudnorm` when on and clears it (`""`) when off; it is applied at startup, at every `play_line`, and after reset defaults. Toggling it in settings takes effect at the next playback (settings are not reachable during playback).
- Harness: on + play → `get_prop('af') == 'dynaudnorm'`; toggle off via settings, replay → empty. Device: log `playback options: ... volume_level=on` and no `set af failed`; settings screenshot shows the row.
- This is loudness evening via mpv's built-in FFmpeg `dynaudnorm`; no per-channel gain numbers are stored. If the filter is unavailable on a player, mpv logs set-af failure and audio still plays without it.

## 4. Listen-only mode — 只听模式

- New play-settings row (9th, after 音量均衡), default 关 (`listen_only=0|1`). Message: `只听模式: 开（下次播放生效）`. Description: `只听声音：关闭视频并熄灭屏幕，按 B 停止恢复。`
- While playing: `apply_playback_options()` sets `vid=no`; the backlight brightness is saved at load from `/sys/class/backlight/backlight/brightness` and written **0**. On B stop (`stop_playback`/`finish_stop`), fail-list path and normal shutdown (mpv `shutdown` event), brightness is restored to the saved value and `vid` back to `auto`. The value is not changed while not playing. `TERN_BACKLIGHT_PATH` overrides the sysfs path for tests/other hosts.
- Device: brightness 204 → 0 while playing, log `listen-only: backlight off (was 204)` and `playback options: ... listen_only=on`; after B → `listen-only: backlight restored 204`, brightness 204, playback options `listen_only=off`. Harness covers the same plus `vid` no/auto.
- Safety: a normal stop/restart/quit restores the panel; a forced kill (`kill -9`) while the screen is off may leave the brightness at 0 until the next app start/reboot. The setting persists, so turn it off (or press B) before killing. The app is on AC in these tests; battery drain with `vid=no` was not separately measured.

## Verification

- **192/192 tests** pass: 182 uiux10 + 10 new `tests/test_uiux11_features.py` — pinyin matcher full/initial/mixed/polyphone/English/negative + 2 UI flows (modern pinyin `cq`, retro mono English `cctv5`) + no-result/return; line check timing persistence/fastest line and failure/restart + retro picker; volume_level on/off `af`; listen-only vid/backlight restore and off-default. Clean-copy 192/192.
- Glyph atlases regenerated for the new strings: unifont/fusion **924** entries, fallback 6638; `make_glyphs_atlases.py --check` passes 538 UI-source chars.
- Device evidence: `verification/uiux11-features-20261218/INDEX.md` + `shots/140–146` + `tern-uiux11.log`; theme amber, guovin_full, 1584 channels. State restored: amber, guovin_full, ABCNewsLive1.us@SD (News), volume 90, auto_update=1, ES active, no processes, brightness 204, line_times.txt removed.
- Still open: EPG (deferred); N8 partial / N16 open unchanged. Search first scope is per-character pinyin (no phrase disambiguation), no Chinese IME; line check is per-channel only; listen-only battery runtime not measured.
