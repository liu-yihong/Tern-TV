# AUDIT-5 follow-up — on-device checks of uiux16 (2026-12-18 evening CST; 2026-12-19 UTC)

Follow-up to [audit5-remediation.md](audit5-remediation.md), run over SSH on the NGP45HT on 2026-12-18 18:49 – 21:35 CST (times below are CST; UTC is +6 h). The final public **full** uiux16 zip (`e4707113…`; full hardware-decode bundle + runtime licence texts) was installed for the pass (the device had been on the old lean install). After the pass the user's baseline settings/state were restored and the device was left on its pre-test lean install (the full e470 install was used for the follow-up tests; see the evidence INDEX for the exact restored hashes).

This pass did **not** change app code or any release asset. It supplies the device evidence that was previously harness-only. Controller input was supplied by a **uinput virtual gamepad** through the real SDL → PortMaster gptokeyb → uinput keyboard → tv.lua path (the test-only SDL mapping and tv.lua diagnostics were reverted: tv.lua sha256 `63d6bc2c…f2bdb`, SDL DB `8ab14911…b50d55`). Raw list keys were injected with the uinput keyboard helper. The user reported the real physical-controller confirmation pass complete after this SSH pass (2026-12-18 evening CST); a real Wi-Fi radio-off remains un-repeated in the recorded evidence.

Full local evidence: `verification/uiux16-audit5-followup-20261218/INDEX.md` (git-ignored) + logs/shots 300–358 there.

## Results

| Check | Result |
|---|---|
| **S1** raw stick keys i/k/j/m in listen-only dark: no wake, no log, no play/fade change; normal DOWN wakes at 61 → 5 s → 0 | **PASS** |
| **S1** sticks during the 15-min sleep warning: no wake, no extension, fade continues (100→90→80); normal DOWN extends 15 min, restores volume 100, wakes at 61, shows `睡眠已延长 15 分钟`, then back to dark with marker 204 | **PASS** (`s1_warning_sticks.txt`, shot 303) |
| **F1** hide CCTV-6 line 5 via picker confirm → hidden_lines.txt; `Y 全部更新` (8 OK, source reload 1584→1583) kept it hidden; restart kept it; Settings → 维护 → 已隐藏线路 → A restored it (`0 条`, file 0 B, list 5 lines) | **PASS** (shots 304–314b) |
| **S2** add link, re-add same URL (no `_2`; `已更新链接源：result.m3u`), Y update total=9, DELETE confirm + delete file/record, built-in guard `内置节目源不能删除` | **PASS** (shots 315–322) |
| **UX-T** WAN blackholed: 8 × FAIL, `ok=0 fail=8 total=8`; exact `8 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。`; guovin_full sha unchanged; route restored | **PASS** (shot 323; WAN route blackhole, not real Wi-Fi-off) |
| **L1** all mappings & D-pad repeat & F10/BACK & kill-switch combos via the virtual gamepad; isolated probe PASS | **PASS** (see below) |
| **2-hour soak** full uiux16 hwdec, 131 samples, 7 × 12 s WAN outages | ****PASS** (see below)** |

## L1 detail (PortMaster gptokeyb, option A)

- **Isolated probe** (same tern.gptk): A→KEY_C, B→KEY_X, X→KEY_P, Y→KEY_F, L1→KEY_L, R1→KEY_R, L2→KEY_V, R2→KEY_B, START→KEY_Q, SELECT→KEY_Z; D-pad arrows; 1.8 s D-pad hold → **23** KEY_DOWN pairs; each stick axis → one key (LY down/up=K/I, LX left/right=J/M; RY down=K, RX right=M); **F10/button 17 → no key, process alive**, A after F10 still works; SELECT+START and F10+START → process alive.
- **Integrated launcher**: A played CCTV-6, B stopped playback; X opened line picker, Y toggled favourites (file 0→CCTV-6→0), START opened menu, SELECT opened 全部分组, L1/R1 paged 1↔16, L2/L2/R2 changed volume 95/90/95; D-pad tap and hold moved selection (hold: 23 KEYEV handler calls, 23-row movement, observed wrap); both sticks moved the list/switched tabs and did **nothing** during playback; BACK17 hold in list+playback, SELECT+START and BACK17+START during playback all kept the **same mpv PID** with zero `gptokeyb exited` lines.
- The **10-minute gptokeyb survival** requirement is covered by the 2-hour soak (same launcher/gptokeyb; check `gptokeyb exited` = 0).

## 2-hour soak detail

`- Run: 19:23:29 → 21:34:29 CST (T0 = 1797643409); **131 samples**, elapsed 0 → 7,809 s (2 h 10 min 09 s; 60–61 s spacing). Final marker `soak2h.done` present; `DONE` row in the CSV.
- **Process:** mpv PID **1134966** for every sample (no zeros, no restart); gptokeyb PID 1134953. Launcher log: **0** `gptokeyb exited`, **1** `gptokeyb started`, **0** `mpv exit`, **0** `Lua error`, **0** `restart cap`, **0** `hwdec launcher failed`. `TERN_HWDEC_BUNDLE=1`, mode=hw, `--hwdec=rkmpp-copy`.
- **RSS:** 235,908 → **254,696 kB**; min 203,004 kB (sample 7, after the first reconnect), max 256,144 kB. Final is +18,788 kB (+8.0%) vs first sample; +51.7 MB vs the post-reconnect low.
- **Temperature:** 57,315 → 62,384 mC max (57.3–62.4 °C); last 60,717 mC.
- **CPU:** ticks 708 → 375,886 = 375,178 ticks = 3,751.8 s over 7,809 s = **48.0% of one core**.
- **WAN outages:** 7 × 12 s at +300 s, +1500, +2700, +3900, +5100, +6300, +7500 s (route → 192.168.0.254, then restored to 192.168.0.1; final `ip route` = 192.168.0.1). After every outage, `tern.log` shows `end-file reason=eof error=none`, `eof reconnect same line 5`, `play CCTV-6 line 5/5`, `play message: 播放中断，正在重连…` → exactly **7** EOF reconnects, **0** failovers, **0** stops, **0** restarts. The outage CSV `after_lines` was sampled 2 s after route restore (before the reconnect appeared in the log); e.g. 44→44 then reconnect logged at 20:08:51. All seven eventually reconnected and playback resumed on the same line 5. `soak_tern.log`, `soak2h-outages.csv`, `soak2h.csv`.
- After the soak the baseline settings were intact (`theme=amber, hwdec=1, sleep_timer=0, auto_update=1, listen_only=0, volume=100, source=guovin_full`); resume was CCTV-6. The 10-minute gptokeyb survival requirement is covered by this 2 h soak (same gptokeyb, 0 exits).
`

## Physical confirmation / not repeated

- **User-reported closure (2026-12-18 evening CST):** after this SSH pass the user reported the real physical-controller confirmation pass complete. The recorded automated controller evidence remains the uinput virtual gamepad through the same SDL→PortMaster gptokeyb→uinput keyboard→tv.lua path.
- Real Wi-Fi radio off / actual hotspot drop was not repeated in the recorded SSH pass; UX-T used a WAN default-route blackhole so SSH stayed up.
- UX-V splash layout / F2 lean About labels were not re-shot in this follow-up (already covered in the earlier uiux16 pass; the release build is unchanged).
- No app-code or release-asset change in this pass; the published zips and source archive remain the ones recorded in [release/README.md](../release/README.md).
