# Tern TV uiux9 — retro logo size fix, previous channel, sleep timer, and soak acceptance

Date: 2026-12-18. Build: `tern-tv-beta-20261218-uiux9` (`Tern TV 2026.12.18 (uiux9)`).

This pass follows the uiux8 mascot adoption. The user asked to: (1) make the retro top-left corner logo the same size as modern, (2) run the 2-hour soak acceptance test, and (3) proceed with the recommended quick features — previous channel and sleep timer.

## 1. Retro corner logo size (user feedback)

The retro canvas is 512×384 and every canvas pixel is doubled on the 1024×768 screen. uiux8 drew the header `sleek` at **×2 canvas pixels**, which is **4× screen pixels** — visually twice the modern `sleek ×2` (46×32 screen px). The modern corner was right; the retro one was too big.

- **Fix (uiux9):** retro list header uses `sleek ×1` (46×32 screen px, the same as modern `sleek ×2`). Because the logo is now 23×16 virtual px again, the original **52 px header** is restored: tabs at y29 (underline 46–47, divider 49), panels at y52 (300 high), list rows at 57, details at 58. The uiux8 59 px header/tab shift is reverted; no mascot overlaps `♦收藏` any more.
- Modern header is unchanged: `sleek ×2` at (24,20), source title at x80. Retro `sleek ×1` at (4,5), source title follows at x=4+width+5 (32 for the outlined themes, 30 for DOS 386 raw rows).
- Regression test: `test_mascot.py` now asserts the retro header mascot fills ≤24×16 virtual px (so ≤48×32 screen px) and the tab strip text is still present. Device proof: `verification/uiux9-mascot-soak-20261218/shots/120_mono_list_logo_small.png` (mono, actual device theme) — corner logo is the same 46×32 screen size as modern.

## 2. Soak acceptance test (N1)

Run on the **NGP45HT**, 2026-12-18, on the logo-fix candidate (`tv.lua` SHA-256 `67482c0394e64608731db491d8026f9f63eaa8a84d4149b4e00e016acdffc131`; startup line still says `Tern TV ... (uiux8)` before the uiux9 version bump). State at start: user theme **mono**, source `guovin_api.m3u`, **CCTV-4** channel line 1/5, hardware decode ON (rkmpp-copy), timeout 20 s, auto-failover ON.

- **Duration:** 131 samples every 60 s → 7800 s = **2 h 10 min** (plus the recorded start/end timestamps).
- **Flaky Wi-Fi simulation:** the `uiux9` acceptance went beyond a passive soak. Seven periods of **12 s WAN loss** were injected at +5, +25, +45, +65, +85, +105 and +125 min by replacing the default route with an unreachable next hop (`192.168.0.254`), then restoring `192.168.0.1`. The LAN route stayed up, so the SSH monitor continued. This validates N1's 'repeated drops recover' on real hardware, not just off-device.
- **Monitor:** every sample recorded elapsed time, RSS, CPU ticks, thermal temp, log line count and mpv PID (same PID throughout = no mpv restart). Every recovery was decoded from `tern.log`: `stable playback 30s; line-try memory reset to line 1` before the drop, `end-file reason=eof`, `eof reconnect same line 1`, `start-file`, `playback-restart` — line-1 memory reset and same-line recovery after each drop.

### Result

**PASS — 2 h 10 min 9 s, 131 samples, 7/7 induced WAN outages recovered on line 1 with no manual action.**

- 131 samples from elapsed 0 s to 7809 s (130.2 min span). One mpv PID `3118549` in every sample — no mpv restart. RSS 173.2–213.4 MB, thermal 57.3–60.2 °C, CPU ticks delta 257,172.
- In the soak window: **7 `end-file reason=eof error=none` → 7 `eof reconnect same line 1` → 7 `playback-restart`**, each followed by `stable playback 30s; line-try memory reset to line 1`. All seven new loads were `play CCTV-4 line 1/5`; no failover to another line, no `暂时无法播放` screen, no `error=` other than `none`.
- The first induced outage was also preceded by a manual pre-soak outage test at 22:47:34 (route flap 12 s; EOF 22:48:02); that recovery is included in the 8 EOF reconnects in the full log but outside the soak sample window. It confirmed the route-drop method and the same-line recovery before the long soak started.
- After the last recovery (00:54:16) the stream remained loaded through the final sample at 00:59:54; the soak monitor wrote `DONE` at 00:59 and the default route was back on 192.168.0.1 after every outage.
- This closes the two-hour N1 'flaky Wi-Fi' acceptance item on real hardware. It does not replace the separate N4 single-line 60 s buffering-card check.

Raw data: `verification/uiux9-mascot-soak-20261218/soak2h.csv`, `soak2h-outages.csv` and the device `tern.log` excerpt (all local, gitignored).

Device state was snapshotted before the soak (`state-before-soak`: mono, guovin_api, CCTV-4) and restored afterwards. ES returned to active with no app processes before the uiux9 install.

## 3. Previous channel — START in playback

`START` in playback is now the previous-channel toggle; **B still stops playback and returns to the list** (uiux8 had START also stopping). The 7-item bottom hint bar is already full at 976 px and could not accept a 154 px eighth item, so the control has its own small **top-centre chip `START 上一台`**, fitting the empty gap between the channel banner (ends x424) and the info card (starts x598): chip box x432–592 at y30, text centred at (512,53), 24 px. It is shown only when hints are on (`state.help`) and a previous channel exists; it hides while the connecting card covers the screen.

- Memory: `state.lastRow` (last successfully loaded channel, set at playback-restart) and `state.prevPlay = {key, group}`. `play_row` remembers the channel being left (`state.playRow or state.lastRow`) before loading the next one; `play_line` taken by line switch/failover/reconnect does not call `play_row`, so previous-channel memory is not overwritten by a line change.
- `play_previous()` searches the frozen play list, then the current rows, by key **and group** (N2 duplicates in different groups stay distinct). START twice toggles back. With no previous it shows `没有上一台` and does not reload or stop. If the previous channel is in another group after a tab change it says `上一台不在当前分组` rather than secretly changing tabs.
- Device hint: the chip appears only after you actually change channel (when a previous exists); first play has no previous. The control stays in the same place beside the channel banner.

## 4. Sleep timer

New row **`设置 → 播放 → 睡眠定时`** (last play row): `关 / 15 分钟 / 30 分钟 / 60 分钟 / 90 分钟 / 120 分钟`, persisted as `sleep_timer=` (default `0`; invalid values normalised to 0). Description: `开始播放后计时，到点自动停止播放；每次从列表开始播放重新计时。` The settings message shows `睡眠定时: 15 分钟（开始播放后计时）`.

- Semantics: **viewing-session length**. `arm_sleep_timer()` runs when `play_row` starts playback from a non-playing state (manually or auto-start) and schedules the timer. Zapping (D-pad), a line switch, failover/reconnect do not call the arm path with `was_playing == false`, so the deadline is **not reset**. B stop ends that session; the next playback arms a fresh full interval. A fired timer shows the list toast `睡眠定时已到，已停止播放` and stops playback; the setting itself stays at the chosen minutes for the next viewing session.
- No extra key is added: set it in the settings page before playing. Off by default. Reset defaults sets it back to 0. The four existing quick-win candidates outside this pass (clock/battery, automatic update, line check, search, EPG) were not added.

## 5. Verification

- Full harness: **175/175** tests — 168 from uiux8 + **6** in `tests/test_uiux9_features.py` (previous channel toggle/chip, line switch preserves previous, B stop; sleep row cycling, 900 s stop with toast and zapping not resetting, off by default) + **1** new mascot regression (retro header sleek ×1).
- UI glyph atlases regenerated for the new strings (`睡眠定时`, `上一台`, `没有上一台`, etc.): unifont/fusion 901 entries, fallback 6661; `make_glyphs_atlases.py --check` passes (511 UI-source chars).
- Device: see `verification/uiux9-mascot-soak-20261218/INDEX.md` for the logo proof, soak CSVs and post-soak feature shots.
- Leftovers: N8 (tv.lua module split deferred), N16 (third-party licence texts/vendor source) remain open; N4 single-line 60 s buffering-card device check not repeated in this pass; green/DOS386/mono full mascot sweep still off-device only apart from the mono list screenshot.
