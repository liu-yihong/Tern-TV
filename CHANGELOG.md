## 2026-12-19 — post-release renderer split (source-only; uiux16 assets unchanged)

Follow-up to the closed AUDIT-5 pass. No release zip/source tar was rebuilt. Details: [docs/renderer-split.md](docs/renderer-split.md).

- **Extraction:** `src/tv.lua` 3,498 → 2,283 lines. New `src/modernview.lua` (595 lines) holds the complete ModernUI table and modern list/modal/first-run renderer; new `src/retroview.lua` (737 lines) holds `draw_bitmap_volume/list/modal/splash`. A Ctx getter/callback contract passes reassigned view data (tabs, rows, channels, allChannels, sourceName, hiddenLines) at call time. testapi, the JIT-off names and renderer entry points are unchanged; no globals.
- **Guards:** `tests/test_audit4_r2.py` now loads 9 modules standalone and caps each at 1,200 lines; the tv.lua cap is tightened from 3,500 to 2,400. `tests/test_uiux12_fixes.py` spies on `jit.off` and pins the same old-ARM64 identity set (15 calls: 10 tv.lua functions + 5 `Overlays.*`); `tests/test_audit5_s3.py` also type-checks `draw_bitmap_volume`. `ModernUI.render` was not in the old JIT-off list and remains absent (no behaviour change).
- **Verification:** **407 tests, OK (6 skipped)**; pre/post behaviour snapshots for 5 themes × 13 states (65 captures) equal after HH:MM normalisation; 30-extra-locals loadfile, SPDX check and diff check pass. `tv.lua` headroom remains 79 extra top-level locals.

## 2026-12-18 — uiux16: AUDIT-5 remediation (S1–S4, UX-T–UX-V, F1, F2, L)

Builds `tern-tv-beta-20261218-uiux16-full.zip` and `tern-tv-beta-20261218-uiux16-lean.zip` (`Tern TV 2026.12.18 (uiux16)`). Details: [docs/audit5-remediation.md](docs/audit5-remediation.md).

- **S1:** analog stick keys i/k/j/m are dropped before `Power.ambient_key()` while playing — no dark wake and no sleep-timer extension from drift; they still map to the D-pad outside playback.
- **S2:** link sources are recorded in `$HOME/sources_links.txt` and refreshed by the updater (dynamic totals); re-adding the same URL replaces its file instead of `_2`; sources screen adds `SELECT 删除` with a file-naming confirmation, built-ins protected and a safe current-source fallback.
- **F1:** line picker `SELECT 隐藏线路` (confirm, last-line warning, `已隐藏线路 3，还剩 9 条`); `$HOME/hidden_lines.txt` (key + query-less URL match); filtering before every buildRows; remembered goodlines cleared; 设置 → 维护 → 已隐藏线路 restores.
- **F2:** `build_release.py --variant full|lean|both` makes `…-full.zip` (~27.6 MB) and `…-lean.zip` (~3.7 MB) with variant manifest and checks; launcher always exports `TERN_HWDEC_BUNDLE=1/0`; app shows `硬件解码（实验） 不可用` with no-op + description, About edition label; INSTALL switching note.
- **UX-T/U/V:** actionable update-failure copy; listen-only peek at 30% brightness (204→61) with full restore on stop; centred splash with footer 14 px below the checklist.
- **S3:** tv.lua writes zero globals (21 compatibility globals removed); local `src/testapi.lua` registry for the harness; overlays use `Ctx.ModernUI`; 3,498 lines, headroom 79.
- **L:** GPL-3.0-or-later LICENSE + SPDX on all project-owned files; GPL-2.0 text in `assets/licenses/`; THIRD_PARTY/README/docs rewritten; vendor gptokeyb removed (option A: PortMaster gptokeyb first, then optional local, then firmware with warning); runtime-licence collector + source-archive helper + workflow wiring + SOURCE.txt template/substitution added. The 2026-12-18 workflow then generated the runtime texts (78 libraries: 65 packaged across 63 packages, 13 built-from-source, 63 copyright files, 0 MISSING; `LIBRARIES.tsv`) and the source archive `tern-tv-beta-20261218-uiux16-source.tar` (281,842,225 B, sha256 `0fee7eee…30a3d2`); new gate3a tar sha256 `cf9950a4…edf64b` (29,457,533 B, 170 files). `SOURCE.txt` now uses the GitHub latest-release URL and GitHub issues contact; the source tar is published as an asset of the uiux16 release, so that URL resolves. Lean ships no third-party GPL binaries.
- **Verification:** **407 tests, OK (6 skipped)**; clean-copy 407 OK (21 skipped without the git-ignored bundle); baseline 4/56/4 unchanged. Device: clean full + clean lean candidates installed, UX-U 0→61→0→204, lean settings 不可用/no-op (shots 201–203), gptokeyb from PortMaster, stock mpv in lean, S2 shell probe 10/10; state restored. uiux16 zips were clean-installed and re-smoked (uiux16 startup; full TERN_HWDEC_BUNDLE=1/mode=hw; lean TERN_HWDEC_BUNDLE=0/mode=stock; About shot 205); final pre-licence-materials state restored. The licence-materials rebuild changes only the full bundle’s licence files/docs (see release notes for the final hashes).
- **Published after the build (2026-12-19):** `liu-yihong/Tern-TV` is public; the [uiux16 release](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux16) is live (not draft or prerelease) with 6 uploaded assets — full zip, lean zip, source tar, `SHA256SUMS`, two zip `.sha256` sidecars — plus GitHub's 2 auto-generated source archives; anonymous `releases/latest/download/…` links resolve. GitHub Actions `Tests` is green: `uiux16` branch run [50418494541](https://github.com/liu-yihong/Tern-TV/actions/runs/50418494541) and `main` run [50417101907](https://github.com/liu-yihong/Tern-TV/actions/runs/50417101907), both at `1f989cd` (Python 3.11 and 3.13). The released zips and source tar are unchanged by these post-release, repo-only docs edits.
- **Follow-up device verification (2026-12-19, over SSH, final full e470):** S1 dark/warning sticks, F1 hide→update→restart→restore, S2 add/re-add/update/delete/built-in guard, and UX-T WAN-blackhole all-failed copy passed; L1 mappings, D-pad hold repeat (23 key pairs), BACK/F10 hold, kill-switch combos (same mpv PID) and both sticks (list move; in-play no-op) passed through a uinput virtual gamepad + PortMaster gptokeyb with zero gptokeyb exits. The 2-hour hwdec + 7×12 s WAN-drop soak passed (131 samples over 2 h 10 min, same mpv PID 1134966, gptokeyb 0 exits, RSS 236→255 MB (min 203, max 256), 57.3–62.4 °C, 48.0% of one core, all 7 × 12 s WAN outages reconnected on the same line 5). See [docs/audit5-followup-20261219.md](docs/audit5-followup-20261219.md).
- **Closed by the user (2026-12-18 evening CST):** the real physical-controller confirmation pass was completed after the virtual-gamepad SSH pass. Remaining (non-audit): further tv.lua renderer extraction (completed by the post-release split above).

## 2026-12-18 — uiux15: AUDIT-4 remediation (R1–R4, UX-K–UX-S)

Build `tern-tv-beta-20261218-uiux15` (`Tern TV 2026.12.18 (uiux15)`). Details: [docs/audit4-remediation.md](docs/audit4-remediation.md).

- **Night-time (R1/R3/UX-K/UX-L):** a key during the final-minute sleep warning now extends the timer (`睡眠已延长 N 分钟`, re-arms full chosen length, warning repeats, B stops at once) instead of cancelling for the night. While listen-only is dark the first key only wakes (5 s banner+hints) and is consumed; presses during the peek act normally; B stops at once. The listen-only sleep warning no longer flashes the screen — the screen stays dark and volume fades over the final minute, restored on extend/stop/fire. `睡眠结束后` description notes exit returns to ES and lights the screen.
- **R2 — `tv.lua` split, headroom restored:** new `src/config.lua`, `util.lua`, `power.lua`, `linecheck.lua`, `search.lua`, `autoupdate.lua`, `overlays.lua`; `tv.lua` 4,890 → 3,170 lines; LuaJIT main-chunk local headroom **4 → 111** (first failure at 112 appended locals; was 5); `tests/test_audit4_r2.py` guards modules/size/headroom.
- **Low UI (UX-M–UX-S):** all settings descriptions fit ≤29 chars / 480 px on retro; mono every channel name uses 16 px fallback (no mixed sizes); `卡顿时降低画质` values are 关/开; always-100 % splash bar removed (ticks + real values + 按任意键立即进入 stay); hint bar hides from first zap press; `睡眠结束后` dimmed + `（需开启睡眠定时）` while timer off; `Y 大小写` removed from search hints. Glyphs: unifont/fusion 927 (539 UI chars; added 亮).
- **Verification:** **291 tests, OK (1 skipped)**; clean-copy 291 tests, OK (1 skipped); baseline 4 pass / 56 fail / 4 errors. Device: candidate uiux15 on NGP45HT — startup 210 ms / render 40 ms; UX-K first dark DOWN woke only (11:36:53) and second DOWN zapped to 吉林卫视 (11:36:57); 15-min listen-only timer warned 11:50:43 with brightness 0 + fade 90→81→72→63, DOWN extended 11:50:58 (`睡眠已延长 15 分钟`, shot 191), original deadline passed with mpv alive; settings shot 193, search shot 194; state restored. `verification/uiux15-audit4-20261218/INDEX.md`.
- **Still open:** R4/P10 (gptokeyb vendor source, complete runtime licence texts); no new 2-hour soak; no Linux/CI run of the 291-test suite (WSL unavailable).

## 2026-12-18 — uiux14: AUDIT-3 remediation (P1–P10, UX-A–UX-J)

Build `tern-tv-beta-20261218-uiux14` (`Tern TV 2026.12.18 (uiux14)`). Details: [docs/audit3-remediation.md](docs/audit3-remediation.md). P3 was fixed in uiux13.

- **P1 backlight crash safety:** `$HOME/.backlight_saved` written before the screen goes off, restored at app start or by `tern-tv.sh` cleanup (EXIT/TERM/INT), never accept 0 (max_brightness/2 fallback). **P4:** sleep_end 停止播放/退出 Tern TV setting, 1-minute `即将停止 · 按任意键继续` warning with any-key cancel, listen-only stays dark after a sleep stop. **UX-F:** 3 s `只听模式 · 屏幕将在 3 秒后关闭 · B 停止` warning and 5 s wake-on-key peek. **UX-J:** `睡眠 N 分钟` in the info card and banner.
- **P2 tests:** `TERN_FRAME_PATH` redirect into each test root (+ Windows UCRT ffi adapter in the stub), automatic fail-on-`retro bitmap render unavailable` after every boot, and the seven retro tests now read `_BITMAP_TEXTS`; new `test_audit3_p2_retro.py`. **P5/P8/UX-C:** line-check curl uses the playback `-A`/`-e`; `不支持测速` for non-http(s); `超时` vs `失败`; IPv6 hosts; `最快` + healthy-first display order with a display→original map; expired `line_times.txt` entries pruned.
- **P6/P9/UX-A:** auto reload preserves the focused channel (immediate+deferred); shared update busy flag (`正在自动更新…`); 搜索频道 is now the **first START menu item** and the last query is remembered. **Low UI:** UX-B mono side-panel outline; UX-D retro search padding + whole-name 16 px fallback; UX-E real splash state (`准备就绪`, all ticks, 100 %); UX-G no hint bar behind the connecting card; UX-H zap cover + `→ name` pending banner through the 0.4–0.7 s gap; UX-I retro pinyin help line.
- **Licences (P10 partial):** new `assets/licenses/` MPP-Apache-2.0, MPP-MIT, libdrm-MIT, libdisplay-info-MIT texts, shipped under `ports/tern-tv/licenses/`. Glyphs regenerated: unifont/fusion 926, `--check` 540 chars.
- **Verification:** **255 tests, OK (1 skipped — bash launcher probe on Windows)**; old tests updated for the deliberate menu/splash/listen-only/picker changes. Clean-copy 255 tests, OK (1 skipped). Device: startup 240 ms / render 50 ms; menu shot 181 (搜索频道 first); listen-only 3 s warning → 0 with saved 204 → kill -9 hardware mpv → rc=137, stock fallback, `recovered saved backlight 204 after unclean exit`; 5 s peek then 0 again; 15-min sleep timer (`睡眠 15 分钟` shots 184, `即将停止 · 按任意键继续` shot 185, stop-to-list 40 ms shot 186); state restored. `verification/uiux14-audit3-20261218/INDEX.md`.
- **Still open:** P7 `tv.lua` module split (deferred; ~4,821 lines), gptokeyb vendor source + complete runtime licence coverage, and no Linux/CI run of the new suite (WSL unavailable).

## 2026-12-18 — uiux13: `gate3a-mpv` rebuilt with LuaJIT 2.1 tip (ARM64 JIT fixes)

Build `tern-tv-beta-20261218-uiux13` (`Tern TV 2026.12.18 (uiux13)`). Details: [docs/uiux13-luajit-rebuild.md](docs/uiux13-luajit-rebuild.md). No feature changes from uiux12.

- **Route A:** rebuilt the opt-in hardware-decode `gate3a-mpv` bundle with pinned LuaJIT v2.1 tip (`b82d612…`, tarball sha `f3d3ac27…`) built from source (`LuaJIT 2.1.1795877850`) instead of apt `libluajit-5.1-dev` 2.1.0-beta3. LuaJIT PR #1075 ARM64 LDP/STP fixes are in the tip; the version-gated uiux12 JIT-off workaround stays in code but is dormant → JIT fully on.
- **Build chain:** new `gate1b_build_luajit.sh`, `gate1b_verify_luajit.sh` + `gate1b_luajit_probe.lua`, `gate3a_make_bundle.sh`; workflow removes `libluajit-5.1-dev`, adds LuaJIT pins/steps and uploads both `gate1b-mpv` and `gate3a-mpv`; record/package scripts record + ship the LuaJIT pin, evidence and MIT COPYRIGHT.
- **New bundle:** `gate3a-mpv.tar.gz` sha256 `7e4fb6b8…`, 29,332,733 B, 106 files (was `8477e8cc…`, 100). `libluajit-5.1.so.2` sha256 `4a682d03…`, 552,504 B; probe `LuaJIT 2.1.1795877850`, arch=arm64, on=true. SDL2 still stripped (system SDL 2.28.5). 13 files changed vs uiux12 (LuaJIT, binary/libav rebuilds), 6 files added (`luajit_*`, LuaJIT copyright); pins unchanged.
- **Verification:** 195/195 tests (unchanged); clean-copy 195/195; shellcheck+actionlint clean. Device: installed uiux13; hardware launch `mode=hw … rkmpp-copy`; startup 230 ms / render 40 ms; **no** `JIT disabled` line; play 河南卫视 1080p rkmpp-copy; stop-to-list 50 ms; three extra cycles 530–600 ms load / 50–60 ms stop, 0 bitmap failures; 6-minute soak: 12 samples over 331 s, temp 57.3–60.2 °C, RSS 232.8→239.8 MB, ≈50.0% of one core, 0 errors; state restored. Evidence `verification/uiux13-luajit-20261218/INDEX.md`.
- Not proven: rc=139 from the uiux12 incident was not reproduced (soak/quit rc=0); no 2 h soak repeated. N16: LuaJIT MIT text now shipped; other gaps remain.

## 2026-12-18 — uiux12: fix amber playback-exit error (ARM64 LuaJIT JIT workaround)

Build `tern-tv-beta-20261218-uiux12` (`Tern TV 2026.12.18 (uiux12)`). Details: [docs/uiux12-fixes.md](docs/uiux12-fixes.md). No feature changes from uiux11.

- **Incident:** after quitting amber playback, list fell back to modern (looked mixed) and app restarted. `bitmap list render failed: tv.lua:2167: attempt to perform arithmetic on local 'y' (a string value)` (impossible: `y` is numeric literal) then launcher `mpv exit rc=139` → automatic fallback to stock.
- **Cause:** NGP45HT is aarch64; gate3a hardware mpv 0.42 embeds old **LuaJIT 2.1.0-beta3** (stock has 2.1.2). ARM64 LuaJIT JIT miscompile family (LDP/STP fusion, PR #1075; Kong ARM64 report). Intermittent; not reproduced in ~10 fresh attempts.
- **Fix:** old ARM64 LuaJIT only — `jit.off(f, true)` for tv.lua render entry points (bitmap list/modal/splash, play stats/overlay, modern overlays, render); Canvas loops stay JIT. Startup 200 ms/render 40 ms, stop-to-list 110–230 ms (vs 50 ms full JIT); stock untouched. Stop_playback/finish_stop now clear `state.stats` + `state.statsData`; bitmap failure fallback now removes ASS+bitmap overlays unconditionally, clears overlay state, flushes JIT and logs xpcall traceback before modern fallback.
- **Tests:** 195/195 (192 + 3 `tests/test_uiux12_fixes.py`), clean-copy 195/195. Evidence `verification/uiux12-fix-20261218/INDEX.md`; state restored. Hardware mpv rc=139 exit not separately reproduced; if it recurs turn hardware decode off.

## 2026-12-18 — uiux11: line check, English/pinyin search, volume levelling, listen-only

Build `tern-tv-beta-20261218-uiux11` (`Tern TV 2026.12.18 (uiux11)`). Details: [docs/uiux11-features.md](docs/uiux11-features.md). EPG deferred.

- **Search:** main menu → 搜索频道 (6th item); 5×10 keyboard, live result count, results list with A play/B back in modern and retro. `src/pinyin.lua` + `src/pinyin_data.lua` (26,704 chars from pypinyin 0.55.0, MIT) implement the pinyin-match model: full pinyin, initials, mixed/partial final syllable, all polyphone readings, direct ASCII, punctuation/space-insensitive, boundary-only matches. Results switch to the result group's tab. No Chinese IME; no phrase disambiguation.
- **Line check (测线):** Y in line picker probes all lines of the current channel with sequential async curl (64 KiB range, connect timeout 4 s, max-time 8 s, time_starttransfer); shows `线路 2 · 0.1 秒` or `· 超时`, header progress; persists by URL in line_times.txt (7 days); picks fastest healthy line only when no goodline exists. Closing picker cancels via seq. Device: 重庆卫视 5 lines → 785 ms, 123 ms, 3 failures.
- **Volume levelling:** new play row 音量均衡 (8th), mpv `af=dynaudnorm` or clear `""`, applied at startup/next playback, `volume_level=0|1`.
- **Listen-only mode:** new play row 只听模式 (9th), while playing `vid=no` + backlight brightness 0; B stop/fail/shutdown restores original brightness and vid=auto; `listen_only=0|1`; TERN_BACKLIGHT_PATH test override. Device brightness 204→0→204.
- **Tests/docs:** 192/192 (182 + 10 `tests/test_uiux11_features.py`), clean-copy 192/192; atlases unifont/fusion 924, fallback 6638 (`--check` 538 chars). THIRD_PARTY §4 / assets/licenses/pypinyin-MIT.txt for pypinyin data. Device evidence `verification/uiux11-features-20261218/INDEX.md` shots 140–146 + log. State restored: amber, guovin_full, ABCNewsLive1.us@SD, volume 90, auto_update=1, ES active.
- **Still open:** EPG deferred; N8 partial / N16 open. Search per-char pinyin only, line check per-channel only, listen-only battery runtime not measured.

## 2026-12-18 — uiux10 quick wins: clock/battery display + automatic source update

Build `tern-tv-beta-20261218-uiux10` (`Tern TV 2026.12.18 (uiux10)`). Details: [docs/uiux10-features.md](docs/uiux10-features.md).

- **Clock + battery in the list header:** modern and retro headers now end with `第 1 / 36 组  01:24  100% 充电`. Clock `os.date("%H:%M")`; battery `/sys/class/power_supply/battery/capacity`; `充电` when battery/AC status is `Charging`; no battery sysfs → clock alone. 10 s cache; 30 s list repaint (skipped during playback/splash/modals); title fit is dynamic to avoid overlap. Env path overrides for tests: `TERN_BATTERY_CAPACITY_PATH`, `TERN_BATTERY_STATUS_PATH`, `TERN_AC_STATUS_PATH`. Implementation bundles the helper in a table to stay within LuaJIT's 200 main-function locals.
- **自动更新节目源:** 4th row under 设置 → 维护, default 关; `auto_update=0|1`; toggling on shows `自动更新节目源: 开（最多每 6 小时一次）` and can start immediately; startup schedules it at 1.5 s. Headless async `update_sources.sh` with distinct `.auto_update_progress/.auto_update_cancel` files; no source picker; never collides with manual Y 全部更新. `SUMMARY ok=N fail=M` logged; only OK>0 writes `.auto_update_last` (6 h throttle); if current source OK, reload it preserving the tab; during playback reload is deferred until `finish_stop`; toast `节目源已自动更新` when list visible; reset defaults clears it.
- **Tests:** 182/182 (175 + 7 `tests/test_uiux10_features.py`: 3 clock/battery incl. 83→42 after 31 s, 4 auto-update incl. 6 h stamp skip and deferred reload). Glyphs regenerated: unifont/fusion 902, fallback 6660; `--check` 513 chars. Clean-copy 182/182.
- **Device 2026-12-18 (amber):** shots 130 amber header `01:21 100% 充电`, 133 modern header `01:24 100% 充电`, 131 auto-update row (off, shortened description fits), 132 on. Real auto update toggled on: `auto update: ok=8 fail=0` in ~5 s, reloaded guovin_api (803 channels), `.auto_update_last` written. TV directory backed up to `.tern-uiux-test/TV_before_uiux10auto` and restored; stamp removed; state restored to amber/CCTV-4, ES active. Evidence: `verification/uiux10-quickwins-20261218/INDEX.md`.
- **Not started:** line check, search, EPG (medium/large). N8 partial / N16 open unchanged.

## 2026-12-18 — uiux9: retro logo size, 2 h 10 min soak PASS, previous channel, sleep timer

Build `tern-tv-beta-20261218-uiux9` (`Tern TV 2026.12.18 (uiux9)`). Full detail: [docs/uiux9-features.md](docs/uiux9-features.md).

- **Retro corner logo (user feedback):** retro canvas pixels are doubled, so uiux8's header `sleek ×2` was 4× screen px and looked twice as big as modern's `sleek ×2`. uiux9 uses **retro `sleek ×1`** (46×32 screen px, the same as modern), and restores the original **52 px header** (tabs y29, underline 46–47, divider 49, panels y52, rows y57, details y58); the uiux8 59 px header/tab shift is reverted. Regression: mascot test ≤24×16 virtual px + bitmap tab text. Device proof: mono list shot 120.
- **Soak acceptance — PASS:** 2 h 10 min (131 samples, 7809 s span) on NGP45HT, mono theme, CCTV-4 line 1/5, rkmpp-copy. Seven 12 s default-route outages were all recovered on **line 1** (`eof reconnect same line 1` → `playback-restart`, then `stable playback 30s; line-try memory reset to line 1`); one mpv PID throughout; RSS 173.2–213.4 MB; temp 57.3–60.2 °C; no fail screen; all seven loads `play CCTV-4 line 1/5`. Raw data: `verification/uiux9-mascot-soak-20261218/`.
- **Previous channel:** START in playback toggles `上一台` (B still stops). Top-centre chip `START 上一台` (box x432–592, y30–76) appears once a previous exists and hints are on; `state.lastRow`/`prevPlay={key,group}`; zapping remembers the channel left; line switch/failover never overwrite; no previous shows `没有上一台`; cross-group shows `上一台不在当前分组`.
- **Sleep timer:** `设置 → 播放 → 睡眠定时`: 关 / 15 / 30 / 60 / 90 / 120 分钟 (`sleep_timer`, default 0). Arms when playback starts from the list; zapping and line switches do not reset it; expiry stops playback with `睡眠定时已到，已停止播放`; setting persists and reset defaults clears it. Settings message: `睡眠定时: 15 分钟（开始播放后计时）`.
- **Tests:** **175/175** (168 prior + 6 `tests/test_uiux9_features.py` + 1 retro-logo mask test in `tests/test_mascot.py`); atlases regenerated: unifont/fusion 901 entries, fallback 6661, `--check` passes 511 UI-source chars. Clean-copy 175/175.
- **Device state:** snapshot `state-before-soak` (mono, guovin_api, CCTV-4) restored after tests; uiux9 archive installed and hash-verified; ES active. N1 is now device-closed; N4 single-line 60 s buffering-card check not repeated; N8 partial and N16 open.

# Changelog

All notable changes to Tern TV, newest first. Dates are the pass dates (2026). Build IDs are the release build IDs; the per-finding maps and device evidence live in `docs/`. Earlier phase records are in `docs/phase-*.md`.

## 2026-12-18 — mascot art adoption (`uiux8`)

The supplied art package in [mascot/](mascot/README.md) is wired into the app. Build: `tern-tv-beta-20261218-uiux8` (Tern TV `2026.12.18 (uiux8)`). Design, rules, placements and evidence: [docs/mascot-adoption.md](docs/mascot-adoption.md).

- **Runtime:** `src/mascot.lua` copies the sprite rows/timelines/palettes from `mascot/mascot.lua` and adds ASS-vector + retro-bitmap renderers (`M.ass`, `M.bitmap`, `M.frame`, derived `_dim` palettes); `src/bitmap.lua` gains `Canvas:fill_hex`. Integer scaling only, outline only for themes that define one, no mascot over playing video. The supplied rows reproduce the modern/amber/green/mono sprite sheets pixel-for-pixel (6879 px each, 0 mismatch).
- **Placements:** list header sleek ×2; side-panel dim glide ×4 when there is room; splash idle_sleek ×4/×5; About idle_sleek ×4 (0.16 s idle ticker); connecting loader ×3 animated at 10 fps with the card grown 620×148 → 620×212 at (202,246); first-run perch_cute ×4; empty 收藏/最近 idle_cute ×4. The retro list header grows 52 → 59 virtual px so the mascot clears the tabs (tabs y36, underline 53–54, panels 59, rows 64); this was caught on device (shot 101) and fixed (102).
- **Deploy:** `deploy/tern-tv.png` is now the mascot 300×200 EmulationStation image; `deploy/icons/tern-tv-icon-{64,128,256,512}.png` ship under `ports/tern-tv/icons/`; `deploy/make_icon.py` copies them from `mascot/` instead of drawing the old placeholder.
- **Verification:** **168/168 tests** — the 160 prior plus 8 new `tests/test_mascot.py`; clean-copy tree also 168/168. Device 2026-12-18 (uiux8 code): shots 100–112 in `verification/mascot-device-20261218/INDEX.md` (splash, amber/modern list, About, empty, first run; amber loader frames 11/12 and modern_connect_07); normal playback has no mascot; state restored to amber / guovin_api / CCTV-2, ES active.
- **Not separately device-observed:** green/dos386/mono variants and full idle blink cycles (covered off-device); final uiux8 zip installed and hash-verified after the version bump.

## 2026-12-18 — follow-up: settings-tab underline, stop-log wording, splash (`uiux7`)

Three issues reported after `uiux6`; build: `tern-tv-beta-20261218-uiux7` (Tern TV `2026.12.18 (uiux7)`). Details and evidence: [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md).

- **Settings-tab underline** — bitmap settings tabs had labels at y32–47 under an underline at y46–47 and lost their bottom two glyph rows. Labels now sit at y30–45 and the underline at y47–48, leaving a clear row (same rule as channel group tabs). Modern tabs already had clear space.
- **`end-file reason=stop error=`** — this is mpv's normal end-file after the app requested a stop; `error=` was an empty field, not an error. Log now says `end-file reason=stop error=none (stop requested; normal)`; non-stop reasons keep `reason=<reason> error=<error|none>`.
- **Startup splash** — default duration 250 ms → **1 s**; new 外观 rows **启动画面时长** (`1 / 2 / 3 / 5 秒`, default 1) and **启动画面详情** (`开/关`, default 开). Detail mode draws a pixel-theme checklist of the boot stages (`读取设置`, `读取节目源`, `载入频道`, `恢复频道`) with real values, a filling progress bar/percentage and `按任意键立即进入 · N 秒`; detail off keeps the compact card. Any key still skips; `TERN_SPLASH_MS` overrides; modern/mono still omit splash (per UI-UX spec).
- **Verification:** 160/160 tests — the 152 prior tests plus 8 new `tests/test_audit3.py` tests. Atlases regenerated for the new splash strings (898 Unifont + 898 Fusion, 507 UI-source chars covered). Device 2026-12-18 (uiux7): shots 90–93 (3 s detailed splash mid-animation at 42%, list after, appearance rows, fixed settings tabs); default log `splash: duration=1000ms detail=on`; stop log confirmed; 0 Lua errors; state restored to amber / guovin_api / CCTV-2 and ES active. Evidence: `verification/followup-device-20261218/INDEX.md` (local, gitignored).
- **Not separately device-observed (off-device tests):** any-key skip, 1 s visual capture (3 s setting used for shot), new-setting cycling on device.

## 2026-12-18 — AUDIT-2 remediation (`uiux6`)

Second external audit: [AUDIT-2.md](AUDIT-2.md), against git `e137750` / build `tern-tv-beta-20261217-uiux5`. Remediation build: `tern-tv-beta-20261217-uiux6` (Tern TV `2026.12.17 (uiux6)`). Finding-by-finding disposition, verification and the open device checks: [docs/audit2-remediation.md](docs/audit2-remediation.md).

**Result:** N1–N7, N9–N15 and UX1–UX12 fixed and verified off-device (152 tests); **N8 partial**; **N16 open** (unchanged third-party gap). The `uiux6` device pass on 2026-12-18 (local evidence: `verification/audit2-device-20261218/INDEX.md`, shots 70–88) observed N2, N3, N5, N6, N7 (fsync + exfat), N9, N12, N15, UX1, UX2, UX3, UX6, UX7, UX10, UX11 and parts of UX9/UX12 on the NGP45HT. **Not separately device-observed** (off-device only): N1, N4, N8's retro fallback, N10's info-only step, N11, N13, UX4, UX5, UX8, UX9's resolution tag and UX12's log label. Details: [docs/audit2-remediation.md](docs/audit2-remediation.md#device-evidence-uiux6-2026-12-18).

### Fixed — playback

- **N1** Long sessions no longer exhaust their lines: after 30 s of stable playback the failed-line memory resets to the current line, and a later drop reconnects that line first instead of failing over through the remaining lines (false `暂时无法播放` after an evening of drops).
- **N3** The modern playback hint bar now has an opaque panel behind it, so key names and text stay readable over bright video.
- **N4** With no other line to try (single-line channel or `自动换线` off), the buffering card waits up to 60 s and extends the deadline while the demuxer cache is still growing; it says `正在等待信号恢复，60 秒后停止`. Multi-line rows keep the 12 s countdown and switch.
- **N5** Zapping updates the banner on every press but waits for 0.4 s of quiet before loading; a held D-pad or repeated L1/R1 now opens one stream instead of one every 0.5 s. On the device, 20 fast DOWN repeats produced exactly one new load (play count 1→2).
- **N10** The SELECT cycle now goes hints → hints+info → hidden; starting from info-only adds the hints first instead of hiding everything.
- **N12** The info card is shorter (326 → 296 px, no empty space below the 7 rows) and shows `-` instead of `- 软解` until the codec is known.
- **UX2** The info card reads short codec names from `video-format` / `audio-codec-name` (`H.264`, `H.265`, `AAC`) instead of `H`.
- **UX3** While connecting after a channel change, the old channel's picture is covered by an opaque canvas/background in both renderers; the banner and connecting card stay on top of the new name.
- **UX1** Hint bars no longer drop their last items: one entry per action in playback (`↑↓ L1/R1 换台`, `←→ X 换线`, …, `L2/R2 音量`), `B 返回` before rare keys on add-source, and a test that fails if any footer hint list is truncated on any screen.
- **UX12** Connecting and buffering both say `B 返回列表`; the log viewer's Y says `Y mpv 日志` / `Y 应用日志`; `解码策略` is renamed `卡顿时降低画质`; the settings hint says `A 确定` only on rows that open a dialog, `A 切换` on toggles.

### Fixed — channels, sources and lists

- **N2** Channel rows are one per (group, channel) pair; each row carries every line of that channel across groups for failover. `guovin_full` 体育频道 is back to 17 rows (CCTV‑5, CCTV‑5+, 广东体育, 风云足球 included); favourites show a channel once.
- **N6** Source-list channel counts are read from the existing cache header (5 lines) instead of parsing every playlist on the UI thread; a source never opened shows `—`, and the count appears once it has been opened.
- **N9** `全部分组` and tab counts count channels (distinct group/channel pairs), not stream lines.
- **UX5** Retro first run matches modern: the same three lines and buttons, no tab strip or empty side panel; retro list/empty hints share the modern content including `L1/R1 翻页` and `全部分组`.
- **UX6** Empty favourites/recents/all-hidden lists hide the empty side panel and dead actions, and offer a way forward (`A 去看 <first group>`).
- **UX9** Group labels are humanised (`Music;Religious` → `Music · Religious`, `Undefined` → `未分类`) and a trailing resolution becomes a small tag; the raw group string stays the key.
- **UX10** 隐藏分组 shows `显示中` / `已隐藏`, dims hidden rows and moves them to the end; focus stays on the toggled group.
- **UX11** Add-source `快捷词`/chips use the 26 px Small size and the key column is 84 px, restoring right padding.
- **UX7** About leads with the app build (`Tern TV 2026.12.17 (uiux6)`), labels the player separately (`播放器 mpv 0.42`), and lists the decoder, data folder, source/channel count and `开源许可见 THIRD_PARTY.md`.
- **UX8** Confirm, failure and first-run cards are sized to their content instead of a fixed 360 px panel.

### Fixed — reliability, cost and fonts

- **N7** State writes flush the temp file with `fsync` (LuaJIT FFI) before rename in `tv.lua`, `data.lua` and `library.lua`; the device `mount` shows `/storage/roms` is exfat (no journal) and the on-device FFI probe returned `fsync` → 0. A power-cut test was not done.
- **N13** One persistent append handle for `tern.log` (flushed per line) replaces open/append/close per line; unchanged goodlines/resume/recents are no longer rewritten; empty clears are no-ops.
- **N11** Retro frames reuse one module-level pair of bitmap buffers (pix + output) instead of allocating 3.9 MB per frame.
- **UX4** Both glyph atlases were regenerated from every UI string; the 110 Chinese characters that fell back to Unifont in the mono theme are in the Fusion atlas, and the stray underline for `全` is gone. Tests assert every Chinese and non-ASCII UI character exists in both atlases.

### Engineering, docs and tests

- **N8 (partial)** Removed the old pre-redesign ASS screens, dead helpers (`modern_chrome`, `focus_bar`, `tab_strip`, `measure_text`/`fit_text`/`wrap_text`), the old `播放设置` page and the unused `Noto Sans SC` name; `tv.lua` went from 3,760 to 3,466 lines. A retro bitmap failure now falls back to the modern renderer. **Not done:** the full `tv.lua` module split and the "one renderer, two looks" refactor.
- **N14** Added `requirements-dev.txt` (`lupa==2.9`); moved the pre-audit snapshots from out-of-tree `.tools/*.orig.lua` into `tests/baseline/` (with provenance and SHA-256); `tests/run_baseline.py` now defaults to them and has `--expect-regressions`; added `.github/workflows/tests.yml` (ubuntu-latest, Python 3.11 and 3.13) running the suite and the baseline check.
- **N15** Stale text fixed: `tv.lua` header, startup log (`Tern TV 2026.12.17 (uiux6) start`), duplicate `[bench] startup` line, focus-bar comment, About; and in the docs: `docs/audit-remediation.md` device notes reconciled with the device report/README, stale "no hardware run / not run / still pending" wording fixed in `ui-ux-remediation.md`, `phase-16.md`, `deployment.md`, `backlog.md`, `architecture.md` and the device report, README status updated.
- **N16 (open)** Third-party licence gaps in [THIRD_PARTY.md](THIRD_PARTY.md) §2.6 are unchanged: MPP / libdrm / libdisplay-info and other runtime library licence texts are not in the bundle, and the modified gptokeyb's vendor `ArcadeExit` source is not available. Kept visible and linked; not fixed by this build.
- Added [CHANGELOG.md](CHANGELOG.md) (this file) and [docs/audit2-remediation.md](docs/audit2-remediation.md).
- **Tests:** 152/152 pass — 64 audit + 36 UI/UX & extras + 18 modules + **34 new** AUDIT-2 tests: `tests/test_audit2.py` (12: N1 ×2, N2 ×3, N3 ×1, UX1 ×4, UX4 ×2) and `tests/test_audit2_low.py` (22: N6, N9, N10, N12/UX2, N13, UX3, UX5–UX12). `tests/run_baseline.py`: 64 audit tests against the pre-audit snapshots, **4 pass / 55 fail / 5 errors** (unchanged). A clean-clone file set without `.tools/`, with lupa 2.9 installed from `requirements-dev.txt`, gives the same results. CI was not running on GitHub at the uiux6 pass; the `Tests` workflow is green now (see the uiux16 entry above).

## 2026-12-17 — UI/UX revision and device fixes (`uiux5`)

- Implemented [UI-UX.md](UI-UX.md): shared `src/ui.lua` primitives and RGB palette, yellow focus bar, Liberation Sans + Droid Sans Fallback (CJK 1.2×), 13-row list with side panel, all-groups picker, 7-row playback info, lower-centre volume/message zone, 0.3 s connecting / 1 s buffering cards, three-button failure card, first-run buttons, 4-tab settings, fast zapping, revised wording, retro palette/underline/overlay parity.
- Device-pass fixes: real-mpv event identity (no entry ids on `file-loaded`/`playback-restart`), L1/R1 paging crash, tab-strip overflow, retro favourite glyph, retro playback overlays rewritten, tab underline clearance; `清晰度上限` → `码率上限` after the HLS resolution investigation (the live sources were single-variant). See [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md) and [docs/ui-ux-remediation.md](docs/ui-ux-remediation.md).
- Device pass 2026-12-17 (including follow-up): p4b 16/16, p11 24/24, 10-minute 1080p soak (same PID, RSS +5.0 MB, 66.5% one core, 58.5–60.2 °C), malformed-UTF-8 playlist load, dead-script START fallback, first-run download 8/8 in an isolated dir; the user's physical pass covered the real controller, readability/HDMI margins, first-time button map and Wi-Fi-off stall.
- Off-device suite at that point: **118 tests** (64 + 36 + 18); baseline 4/55/5. Superseded by the 152 tests above.

## 2026-12-17 — first-audit remediation (Phase 16)

- Worked through [AUDIT.md](AUDIT.md) F1–F24 and U1–U17 (with the UI/UX follow-up): cache identity (mtime+size), EOF reconnect/failover and stall card, malformed-input safety, async add/update sources, event identity/`playback-restart`, playback feedback/recents, atomic state writes and log trim, resume fallbacks, URL scheme allowlist, line grouping/failover, `ffi.cast` bitmap fix, gptokeyb supervisor back-off, log redaction, licence inventory, unique release builder, local git. See [docs/audit-remediation.md](docs/audit-remediation.md) and [docs/phase-16.md](docs/phase-16.md).
- Added the off-device LuaJIT harness, shared `src/ui.lua` primitives and the automated test suite (118 tests at the end of the pass).

## 2026-12-17 — hardware decode gates 0–4 (`tern-tv-beta-20261217.zip`)

- Gate 0 MPP smoke, Gate 1a ffmpeg-rockchip, Gate 1b mpv 0.42 + libplacebo bundle, Gate 2 playback/efficiency, Gate 3a/3b UI integration and automatic fallback, Gate 4 release: hardware decode ships as an opt-in setting (default OFF) using the bundled `gate3a-mpv` (rkmpp-copy), with stock `/usr/bin/mpv --hwdec=no` as the fallback. Copy-back only; no zero-copy. See [docs/hardware-decode-gate4.md](docs/hardware-decode-gate4.md) and `docs/hardware-decode-plan.md`.

## 2026-12-15 — first beta (`tern-tv-beta-20261215.zip`)

- Phases 0–15: single-process mpv-hosted TV UI, channel list and line picker, sources/update/add, settings, resume/favourites/recents/goodlines, five themes (modern ASS + DOS 386 / amber / green / mono bitmap), hardware-decode groundwork. See `docs/phase-0.md` … `docs/phase-15.md`.
