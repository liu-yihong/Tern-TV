# Tern TV 26.12.21c

_Flight 2026-12-21c — ALSA Master is the single volume master; app mirrors system volume (full + lean)._

**Status: PUBLISHED 2026-12-21T04:28:23Z** — [release v26.12.21c](https://github.com/liu-yihong/Tern-TV/releases/tag/v26.12.21c): release **490703004**; tag/main `v26.12.21c` = **`db52e2b`**; build commit **`3ba3e27`**; cut auto-commit **`8da6f14`**; not draft/prerelease; latest; live title exact **`Tern TV 26.12.21c`**; **7 uploaded assets** (no auto source archives); **anonymous verification PASSED**; **CI green at `db52e2b`:** tag run **50728075506**, main run **50728066818**. `published=2026-12-21T04:17:43Z` in `tern-update.json` is cut/build time; GitHub publication is 04:28:23Z. **Device validation Task-187 is PENDING/in progress — no 26.12.21c device/UX PASS claimed.** **26.12.21b is the previous published flight** (release 490660263; PUBLISHED 2026-12-21T03:25:58Z; tag/main `v26.12.21b` = `1ffae78`; build `7fb42e5`; CI 50720921235/50720917455; 7 uploaded assets; Task-177 PASS with limits).

**Identity:** version = label **`26.12.21c`**; seq **26122103**; build id **`tern-tv-26.12.21c`**; code/build commit **`3ba3e27`**; cut auto-commit **`8da6f14`**; cuts `[26.12.20, 26.12.20b, 26.12.20c, 26.12.21, 26.12.21b, 26.12.21c]`; bundle `e02791f8e6bf`; min_seq 18; manifest `created_utc=2026-12-21T04:17:36Z`; target tag **`v26.12.21c`**; title **`Tern TV 26.12.21c`**; target URLs `/releases/download/v26.12.21c/…`.

## Update notes (exact `notes_zh`, 3 lines)

1. `音量改为与系统 Master 同步：应用显示的就是系统真实音量。`
2. `0% 仍为真正静音；提示音只按系统音量播放，不再重复衰减。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

## What changed — ALSA Master is the single volume master

- **Read-only device finding (Task-182):** saved in-app `settings.volume=100` while system ALSA Master was **40%**; the app had never touched ALSA. `/etc/asound.conf` absent; `/storage/.config/asound.conf` uses asym→plug→softvol→dmix→hw:0,0, softvol **`Master Playback Volume`** card0 min −40/max 0/res101; `amixer -c 0 sget Master` = Master 0–100, Front Left/Right 40 [40%] [-24.00dB]; numid=47 is the same element (only Master, one ALSA stage); no Pulse, no wpctl. [reports/volume-master-readonly-20261221.md](https://github.com/liu-yihong/Tern-TV/blob/main/reports/volume-master-readonly-20261221.md).
- **ALSA mode:** startup reads ALSA Master → `settings.volume` mirror (no save at startup), mpv volume=100 (or **mpv 0 at Master 0**); log `volume master: ALSA Master=<v>% (mpv 100%)`. Volume keys/L2+R2 write **ALSA Master only** in 5% steps from fresh read/clamp; readback mirrors `settings.volume`; old 2 s save debounce/OSD/toast/log; write failure logs/keeps level/no false OSD; **mpv never add/set in ALSA mode except the 0% floor**. `TERN_VOLUME_BACKEND` `mpv` forces legacy/no-probe, `alsa` tries, unset/empty auto at `apply_startup`; `TERN_AMIXER` default `amixer`, `TERN_ALSA_CARD` default 0; shell-quoted card/control; `io.popen LC_ALL=C amixer … sget/sset Master`; readback ±1; fallback log + legacy mpv path.
- **0% = mpv digital zero floor:** ALSA Master 0 alone is only −40 dB. In ALSA mode Master 0 → **mpv volume=0**; any Master >0 → **mpv volume=100** (startup, steps, chord restore). 0% is true silence; **do not claim mpv always stays 100**. mpv fallback retains legacy `settings.volume`.
- **Mute is mpv-only, never ALSA:** L2+R2 within 200 ms restores pre-chord ALSA level (and mpv floor), then toggles mpv mute; chord again unmutes; single volume key while muted unmutes + steps; restore-write failure logs/clears chord/does not toggle mute/returns error.
- **Boot/quit sounds:** `sound_volume()=100` in ALSA mode (`settings.volume` in mpv fallback); BootSound 60% scale **once** → clip = 60% of master; gates use **fresh `is_audible()`** (ALSA fresh read >0; settings fallback) + old muted/boot_sound checks; at ALSA 0 clips skipped. **Sleep fade remains mpv-only** (mpv 100→0→100; at ALSA 0 mpv0/restore0), ALSA/settings untouched.
- **Limits:** ALSA probe is **startup-only**; live external mixer changes are read on every volume key and boot/quit gates, but the `settings.volume` mirror/mpv floor resync only on next key/startup (external crossing zero rare); no `io.popen` timeout (local amixer fast); **mpv fallback may double-attenuate if ALSA Master <100**; mute mpv-only; audit UIs retained. **Device validation Task-187 is PENDING/in progress — no 26.12.21c PASS claimed.**
- **Tests:** full suite **960 OK / 30 skipped** (pre-cut 959 + post-cut versioning_ui 22 = 960): new `test_volume_alsa.py` 22 + independent `test_volume_alsa_acceptance.py` 15; `test_versioning_ui.py` 22. **SPDX local 127** (tracked clean 105 after commit); 22 modules; tv 2,400; glyphs 979/979/6584.
- **Docs/evidence:** [docs/volume-master.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/volume-master.md) · [reports/volume-master-readonly-20261221.md](https://github.com/liu-yihong/Tern-TV/blob/main/reports/volume-master-readonly-20261221.md).

## Final artifacts (PUBLISHED 2026-12-21T04:28:23Z; release 490703004; tag/main `v26.12.21c` = `db52e2b`; 7 uploaded assets; verified live)

- **Full** `tern-tv-26.12.21c-full.zip`: **237 payload / 239 entries, 27,505,349 B, sha256 `8d39624c48fdc216f5811935e5635cc8830fb293b5c894a266b439eef0a597f2`**.
- **Lean** `tern-tv-26.12.21c-lean.zip`: **67 payload / 69 entries, 3,655,072 B, sha256 `2b20b020be4bf31725975fd2a5607b6f2077aa585b49af0e2ea943f94fc74871`**.
- **Update** `tern-update.json`: **987 B, sha256 `7da822b3a85a3313ca7dc3b28d87ac437fb9be3f012a99d6f528102cdd7b2c0a`**; seq 26122103, version/label 26.12.21c, min_seq 18, bundle e02791f8e6bf, published 2026-12-21T04:17:43Z; `--verify-update-json` OK.
- **Sidecars 93 B:** full `f71c2cbb13e866ae14ebf878165862bc2d20a639944ec58a6b6a6dd9de2fb418`; lean `a178f12d176aec3cde96967e6526f41ac0f319a362b3ddb6b7957a58b82668f3`.
- **`SHA256SUMS` 7,845 B, sha256 `249296c37bb10509ae3e885dbf885e12ed90a25cfd45df3ef1227d4ac8f3bd07`; 82 lines; 25 `tern-update.json` lines ending `7da822b3`** (76→79→82; old kept). Source archive reused 281,842,225 B `0fee7eee…a3d2`. **Live asset set: 7 uploaded assets, no auto source archives; anonymous verification PASSED** (full/lean/update 200 + sha; SHA256SUMS 200 7,845 B; source HEAD 200).

## Verification

Zips/update JSON verify OK; VERSION `build=tern-tv-26.12.21c seq=26122103 version=26.12.21c label=26.12.21c commit=3ba3e27`; README 5,018 B/57 lines; INSTALL 3,476 B/56 lines; 0 `docs/` entries. **No `v26.12.21c` tag/GitHub/live URL/CI/device claim yet.** No pre-cut CI run claimed. 26.12.21b previous-published facts unchanged (release 490660263; PUBLISHED 2026-12-21T03:25:58Z; tag/main `1ffae78`; build `7fb42e5`; cut auto-commit `a53dd31`; CI green at `1ffae78`: tag 50720921235, main 50720917455; 7 assets; anonymous verification PASSED; Task-177 PASS with limits). **Device validation Task-187 is PENDING/in progress — no 26.12.21c PASS claimed.**

## Publication record — PUBLISHED

- **Release:** **490703004**, PUBLISHED **2026-12-21T04:28:23Z**, not draft/prerelease, latest; live title **`Tern TV 26.12.21c`**; **7 uploaded assets** (no auto source archives); anonymous verification PASSED; **tag/main `v26.12.21c` = `db52e2b`**; build `3ba3e27`; cut `8da6f14`; **CI green at `db52e2b`:** tag 50728075506, main 50728066818. **Device validation: PENDING — Task-187 in progress; no 26.12.21c PASS claimed.**

## Device validation — PENDING (Task-187 in progress; no 26.12.21c PASS claimed)

1. Update 26.12.21b → 26.12.21c; What's New 3 notes; About `Tern TV 26.12.21c · 完整版` + `发布于 2026-12-21 · 当天第 3 版`; update 987 B; rollback `回退到 26.12.21b？`; state restore.
2. ALSA Master mirror: boot saved volume=100 vs Master 40 mismatch corrected; volume keys write ALSA only; readback/mirror/OSD; 0% → mpv0 true silence, >0 → mpv100; mute mpv-only/chord restore; boot/quit 60% once/fresh is_audible; sleep fade mpv-only; fallback env/forced mpv; live external change read on key; limits above.
3. X2/X3/radio/pending checks carried; real Wi-Fi radio-off open; no 2h soak.

## Limits / history

ALSA probe startup-only; live external mixer changes only resync mirror/mpv floor on next key/startup; no io.popen timeout; mpv fallback may double-attenuate if ALSA Master <100; mute mpv-only; audit UIs retained. Device validation pending Task-187; no 2h soak; real Wi-Fi radio-off open. No new third-party component, licence text, hardware bundle or source archive. Update JSON not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` informational; hardware decode opt-in/default OFF; radio mode filename-convention only. Docs/fixtures repo-only; README/INSTALL short shipped pages. **26.12.21b is the previous published flight** (490660263; 2026-12-21T03:25:58Z; tag/main `1ffae78`; build `7fb42e5`; cut `a53dd31`; CI 50720921235/50720917455; 7 assets; anonymous verification PASSED; Task-177 PASS with limits). **26.12.21c is PUBLISHED (release 490703004; tag/main `v26.12.21c` = `db52e2b`; build `3ba3e27`; cut `8da6f14`; CI green at `db52e2b`: tag 50728075506, main 50728066818; 7 uploaded assets; anonymous verification PASSED). Device validation is PENDING (Task-187 in progress) — no 26.12.21c device/UX PASS claimed.**
