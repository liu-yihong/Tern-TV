# Tern TV beta 2026-12-18 — uiux13: hardware bundle rebuilt with LuaJIT 2.1 tip (ARM64 JIT fixes)

**Build:** `tern-tv-beta-20261218-uiux13` (supersedes uiux12)  
**ZIP SHA-256:** `a618ea0f3850c90e430e53c860e158920b90a41f5d1907e89a1845e34e523d5b`  
**Size:** 27,321,865 bytes, 181 payload files + manifest.json + manifest.sha256  
**Base:** `tern-tv-beta-20261218-uiux12`; feature set unchanged; hardware decode remains opt-in and default OFF.

Full detail: [docs/uiux13-luajit-rebuild.md](docs/uiux13-luajit-rebuild.md).

## What changed

- **Route A — rebuild the hardware-decode bundle with a newer LuaJIT:** `ports/tern-tv/gate3a-mpv` is built with pinned LuaJIT v2.1 tip `b82d612fe6d4d9901e63cb9fb9d7ddd201b03180` from source (`LuaJIT 2.1.1795877850`) instead of Ubuntu 22.04 apt LuaJIT 2.1.0-beta3. New `libluajit-5.1.so.2` sha256 `4a682d034f45249b4415620cea865fa779571f26f0278fa2fbbd6749885c8597` (552,504 B; old `1d512ebc…` 514,712 B). The ARM64 LDP/STP-fusion fixes from LuaJIT PR #1075 are in this tip.
- The uiux12 workaround (`jit.off(f, true)` for the render entry points, only when `jit.version == "LuaJIT 2.1.0-beta3"`) stays in code and is **dormant**: the new version leaves the JIT fully on. No app feature or logic change; `APP_BUILD` is now `uiux13`.
- **New Gate 3a bundle:** `gate3a-mpv.tar.gz` sha256 `7e4fb6b88874663878edcd44812dd55000946569aa44a03d59675493ff44f053`, 29,332,733 B, 106 files. SDL2 is still stripped (device SDL 2.28.5 is used). Added LuaJIT evidence (`luajit_probe.txt`, `luajit_ldd.txt`, `luajit_pkgconfig.txt`, `luajit_bundle_sha256.txt`, `luajit_probe_mpv.log`) and `gate3a-mpv/licenses/LuaJIT-COPYRIGHT.txt` (MIT). 13 bundle files changed from uiux12 (LuaJIT, rebuilt binaries/libav); all other pins are unchanged.
- **Build chain:** new `gate1b_build_luajit.sh`, `gate1b_verify_luajit.sh` + `gate1b_luajit_probe.lua`, `gate3a_make_bundle.sh`; the Gate 1b workflow removes `libluajit-5.1-dev`, builds/verifies source LuaJIT, derives Gate 3a and uploads both `gate1b-mpv` and `gate3a-mpv`. Validated by actionlint 1.7.12 + shellcheck 0.12.

## Verification

- **195/195** off-device tests (unchanged), clean-copy 195/195, syntax check clean.
- Device (NGP45HT, amber, guovin_full, `hwdec=1`): installed bundle probe `lua=Lua 5.1`, `jit=LuaJIT 2.1.1795877850`, `arch=arm64`, `on=true`; launcher `mode=hw … rkmpp-copy`; startup 230 ms / render 40 ms; **no** `JIT disabled for UI render functions` line and 0 bitmap failures.
- Played 河南卫视 1080p: `Using hardware decoding (rkmpp-copy).`, `VO: [sdl] 1920x1080 yuv420p`; stop-to-list 50 ms. Three further play/stop cycles: play-to-loaded 530–600 ms, stop-to-list 50–60 ms, all `end-file reason=stop error=none`.
- 6-minute soak (12 samples / 331 s): temp 57.3–60.2 °C, RSS 232.8→239.8 MB, ≈50% of one core, 0 errors. Device state restored byte-identical (`state-before-uiux13`); ES active; no processes; brightness 204. Screenshots 170–171; evidence `verification/uiux13-luajit-20261218/INDEX.md` (local).
- Not proven: the intermittent uiux12 `rc=139` exit was not reproduced before or after (all stops rc=0); no 2-hour soak was repeated for uiux13.

## Install / rollback

Follow `deploy/INSTALL.txt`. Keep `tern-tv-beta-20261217.zip` for rollback. `tern-tv-beta-20261218-uiux12.zip` is superseded. Hardware decode remains experimental and default OFF; on this unit the saved state has `hwdec=1` (as before).
