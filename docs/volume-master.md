# Master volume — ALSA Master is the single volume master (26.12.21c)

**Status: implemented in 26.12.21c — cut/built 2026-12-21T04:17:43Z; PUBLISHED 2026-12-21T04:28:23Z (release 490703004; tag/main `db52e2b`; build `3ba3e27`; cut `8da6f14`; CI 50728075506/50728066818; 7 uploaded assets; anonymous verification PASSED)

## Why

The read-only device check (Task-182) found saved in-app `settings.volume=100` while the system ALSA Master was **40%** — the app had never touched ALSA. `/etc/asound.conf` is absent; `/storage/.config/asound.conf` defines default asym→plug→softvol→dmix→hw:0,0, softvol control **Master Playback Volume** card 0 min −40 / max 0 / res 101. `amixer -c 0 sget Master` shows Simple mixer control 'Master',0, pvolume, 0–100, Front Left/Right Playback **40 [40%] [-24.00dB]**. numid=47 is the **same** element as simple Master (only Master; no SoftMaster/PCM/hardware Master; one ALSA stage); `cget numid=47` values=40,40, dB min −40 step 0.40, mute=0. `amixer` is `/usr/bin/amixer`, no Pulse server, `wpctl` absent. **So 26.12.21c makes ALSA Master the single volume master; the app mirrors it.**

## Behavior

- **ALSA mode** (auto probe succeeds, or forced): startup reads ALSA Master → `settings.volume` mirror (no save at startup), sets mpv `volume=100` (or **mpv 0** at Master 0); log `volume master: ALSA Master=<v>% (mpv 100%)`. Volume keys and L2/R2 write **ALSA Master only** in 5% steps from a fresh read/clamp; readback mirrored to `settings.volume`; old 2 s save debounce/OSD/toast/log retained. **mpv is never add/set in ALSA mode** except the 0% digital-zero floor described below. A write failure logs and keeps the level (no false OSD).
- **0% digital-zero floor — do NOT say mpv stays 100 always:** ALSA Master 0 alone is only −40 dB. In ALSA mode **Master 0 → mpv volume=0**, and any Master >0 → mpv volume=100 (startup, successful steps, chord restore). So 0% is true silence; >0 plays at the system level. With mpv fallback (probe failed/forced), legacy behaviour: mpv volume follows `settings.volume`.
- **Mute is mpv-only, never ALSA:** L2+R2 within **200 ms** restores pre-chord ALSA level (and mpv floor) then toggles mpv mute; chord again unmutes; a single volume key while muted unmutes + steps. If the restore-write fails, it logs, clears the chord, **does not toggle mute**, and returns error.
- **Boot/quit sounds:** `sound_volume()=100` in ALSA mode (`settings.volume` in mpv fallback); BootSound applies **60% scale once** so clip = 60% of master; gates use **fresh `is_audible()`** (ALSA fresh read >0; settings fallback) plus old muted/boot_sound checks. At ALSA 0 clips are skipped. Quit clip same rule. **No double attenuation** when ALSA Master <100 (clip uses mpv 100 × 60% once).
- **Sleep fade remains mpv-only:** mpv 100→0→100 during the final minute; ALSA/settings untouched (at ALSA 0 mpv 0/restore 0).
- **Startup probe only:** ALSA probe runs at `apply_startup`. Live external mixer changes are read on **every volume key** and on boot/quit gates, but the `settings.volume` mirror and mpv floor only resync on the next key/startup (external crossing zero is rare — documented limit).

## Selection / env / fallback

- **`TERN_VOLUME_BACKEND`:** `mpv` → legacy mpv path, no ALSA probe; `alsa` → try ALSA; unset/empty → auto probe at `apply_startup`.
- **`TERN_AMIXER`** (default `amixer`) and **`TERN_ALSA_CARD`** (default `0`); card/control are shell-quoted when unsafe.
- **ALSA I/O:** `io.popen` `LC_ALL=C amixer -c 0 sget Master` / `... sset Master N%`; parses Front Left Playback raw `[pct%]`; write readback tolerance **±1**.
- **Fallback:** probe fail or forced `mpv` → legacy mpv path using `settings.volume` + fallback log. Fallback can still **double-attenuate** if ALSA Master <100 (mpv fallback volume below system master) — documented limit; prefer ALSA where the softvol control exists.

## Limits

ALSA probe is startup-only; live external mixer changes resync `settings.volume`/mpv floor only on next key/startup; no `io.popen` timeout (local amixer is fast); mpv fallback may double-attenuate if ALSA Master <100; mute is mpv-only; audit UIs retained. **Device validation Task-187 is PASS with limits (Task-187, 2026-12-21) — update PASS (app/a 26.12.21c + app/b 26.12.21b); startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, clamp100, external20→25, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged40+mpv mute; boot/quit one --volume=60 at ALSA40/20, zero at ALSA0; sleep fade mpv100→70 with ALSA40 + extend restore; limits: uinput not physical gamepad, ES uinput volume keys did not change ALSA, audibility not ear-tested, sleep synthetic, no 2h soak.** Tests: new `tests/test_volume_alsa.py` 22 + independent `tests/test_volume_alsa_acceptance.py` 15; post-cut `test_versioning_ui` 22; full **960 OK / 30 skipped**; SPDX local 127 (tracked clean 105 after commit); 22 modules; tv 2,400; glyphs 979/979/6584. Artifacts: full 27,505,349 B `8d39624c…97f2`; lean 3,655,072 B `2b20b020…4871`; update 987 B `7da822b3…2c0a`; `SHA256SUMS` 7,845 B `249296c3…bd07` 82 lines (25 update lines ending `7da822b3`); target 7 uploaded, no auto. Notes: `音量改为与系统 Master 同步：应用显示的就是系统真实音量。` / `0% 仍为真正静音；提示音只按系统音量播放，不再重复衰减。` / `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`
