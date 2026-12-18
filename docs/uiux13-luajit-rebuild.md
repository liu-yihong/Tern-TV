# uiux13 — `gate3a-mpv` rebuilt with LuaJIT 2.1 tip (ARM64 JIT fixes) (2026-12-18)

Build: `tern-tv-beta-20261218-uiux13` (`Tern TV 2026.12.18 (uiux13)`). Feature set is unchanged from uiux12: this is the Route A fix for the ARM64 LuaJIT root cause found during the uiux12 amber playback-exit incident. No app logic changed apart from the build id; the uiux12 workaround stays in code and is dormant.

## Why

- The 2026-12-17 hardware-decode bundle (`gate3a-mpv`) linked Ubuntu 22.04 apt **LuaJIT 2.1.0-beta3** (`libluajit-5.1.so.2` sha256 `1d512ebc…`, 514,712 B). Stock `/usr/bin/mpv` embeds LuaJIT 2.1.2.
- On aarch64 that old JIT has the ARM64 LDP/STP-fusion miscompile family. uiux12 logged the impossible `attempt to perform arithmetic on local 'y' (a string value)` in `draw_play_stats` and shipped a version-gated workaround: `jit.off(f, true)` for the tv.lua render entry points, only when `jit.version == "LuaJIT 2.1.0-beta3"` (see [uiux12-fixes.md](uiux12-fixes.md)). AUDIT-3 P3 recommended rebuilding the bundle against a current LuaJIT v2.1 as the real fix.
- **Route A (chosen):** rebuild `gate3a-mpv` from the same pinned build chain with **LuaJIT v2.1 tip built from source**, then re-package, install and validate. The system-LuaJIT `LD_PRELOAD` check from the investigation was only a diagnostic; the device is not switched to system LuaJIT.

## Pinned LuaJIT source

| Item | Value |
|---|---|
| Upstream | https://github.com/LuaJIT/LuaJIT — `v2.1` tip |
| Commit | `b82d612fe6d4d9901e63cb9fb9d7ddd201b03180` |
| Tarball | `https://github.com/LuaJIT/LuaJIT/archive/${LUAJIT_COMMIT}.tar.gz` |
| Tarball sha256 | `f3d3ac2702e8fac5e7db30d8ac8092e5180113f769d6f5ae0ac88d1f79c2ae9e` |
| Version | `.relver` = `1795877850` → `jit.version` = **`LuaJIT 2.1.1795877850`**, `pkg-config --modversion luajit` = `2.1.1795877850` |
| Build | default `BUILDMODE=mixed` (`make -C src -j$(nproc) PREFIX=…` then `make install PREFIX=…`) |
| Installed library | `libluajit-5.1.so.2` → `libluajit-5.1.so.2.1.1795877850`, 552,504 B, sha256 `4a682d034f45249b4415620cea865fa779571f26f0278fa2fbbd6749885c8597` |

The upstream ARM64 fixes for LuaJIT PR #1075 (`0fa2f1cb`, `b8c6ccd5`) are ancestors of this tip (checked with the GitHub compare API). The uiux12 workaround matches only `"LuaJIT 2.1.0-beta3"`, so the new version leaves the JIT on for every function. mpv's meson check `dependency('luajit', version: '>= 2.0.0')` accepts `2.1.1795877850`.

## Build-chain changes (`tern-tv/github-build/`)

- `.github/workflows/gate1b-mpv.yml`: removed `libluajit-5.1-dev` from apt; added `LUAJIT_COMMIT`/`LUAJIT_SHA256` env pins; new step **Build LuaJIT 2.1 tip (ARM64 LDP/STP JIT fixes)** after libplacebo and before mpv; new step **Verify mpv loads prefix LuaJIT 2.1 tip at runtime**; final steps run `gate3a_make_bundle.sh` and upload both **gate1b-mpv** and **gate3a-mpv** artifacts.
- New `scripts/gate1b_build_luajit.sh`: cached tarball + `sha256sum -c`, clean extract, build/install into `$ROOT/.build/gate1/prefix`; asserts installed files, `pkg-config` values (prefix/libdir/pc file, `>= 2.0.0`, not `2.1.0-beta3`, modversion == `.relver`), `luajit -v`, real `.so` basename; writes `luajit_pkgconfig.txt` and appends deterministic `LUAJIT_VERSION` / `LUAJIT_LIB` / `LUAJIT_LIB_SHA256` to `BUILD_INFO.txt`.
- New `scripts/gate1b_verify_luajit.sh` + `scripts/gate1b_luajit_probe.lua`: `readelf` NEEDED + `ldd` exact prefix path; then runs the built mpv headlessly with `--no-config --load-scripts=no --idle=yes --vo=null --ao=null --script=…` and asserts the real `jit.version`/arch/status from inside mpv; writes `luajit_probe.txt`, `luajit_probe_mpv.log`, `luajit_ldd.txt`.
- `scripts/gate1b_build_mpv.sh`: before `meson setup` asserts pkg-config `luajit` resolves to the prefix (not apt/system) and `>= 2.0.0`; `-Dlua=luajit` unchanged.
- `scripts/gate1b_record_info.sh`: adds `LUAJIT_COMMIT`/`LUAJIT_SHA256` to `BUILD_INFO.txt`.
- `scripts/gate1b_package_bundle.sh`: copies the LuaJIT evidence + `licenses/LuaJIT-COPYRIGHT.txt`; asserts the `ldd` closure resolves `libluajit-5.1.so.2` to the prefix and that the bundled library sha256 equals the prefix lib; writes `luajit_bundle_sha256.txt`.
- New `scripts/gate3a_make_bundle.sh`: deterministic Gate 3a derivation from `gate1b-mpv` — strips every `libSDL2*`, adds the unchanged 376-byte `GATE3A_SDL2.txt` (`c01bf09e…`), rebuilds `SHA256SUMS`, writes `gate3a-mpv.tar.gz` + `.sha256`; validated to reproduce the old gate3a artifact exactly from old gate1b3 (100/100 files).

## New Gate 3a artifact

- `github-build/artifact-gate3a/gate3a-mpv.tar.gz` — **29,332,733 B**, sha256 **`7e4fb6b88874663878edcd44812dd55000946569aa44a03d59675493ff44f053`**, 106 files (105 `SHA256SUMS` entries); sidecar sha matches. (Old: 29,268,612 B, `8477e8cc…`, 100 files.)
- Raw Gate 1b from the same run: `gate1b-mpv.tar.gz` 29,952,893 B sha256 `fcb884ee14bd57278ee33518ece29fbd2468be2f446568cf0ea890d51bb95ed4` (106 files, includes bundled Ubuntu SDL2).
- New files vs old gate3a: `licenses/LuaJIT-COPYRIGHT.txt`, `luajit_probe.txt`, `luajit_probe_mpv.log`, `luajit_ldd.txt`, `luajit_pkgconfig.txt`, `luajit_bundle_sha256.txt`. No file was removed. SDL2 is still **not** bundled (`libSDL2-2.0.so.0` stripped; `GATE3A_SDL2.txt` unchanged, sha256 `c01bf09e…`).
- `lib/libluajit-5.1.so.2` is now `4a682d03…` (552,504 B). Runtime probe (`luajit_probe.txt`): `lua=Lua 5.1`, `jit=LuaJIT 2.1.1795877850`, `arch=arm64`, `os=Linux`, `on=true`, `mpv=mpv v0.42.0-UNKNOWN`.
- 13 existing files changed: `bin/mpv`, `bin/ffmpeg`, `bin/ffprobe`, `lib/libavcodec.so.63`, `lib/libavdevice.so.63`, `lib/libavfilter.so.12`, `lib/libavformat.so.63`, `lib/libavutil.so.61`, `lib/libswresample.so.7`, `lib/libluajit-5.1.so.2`, `mpv_features.txt`, `BUILD_INFO.txt`, `SHA256SUMS`. The six libav/libsw objects and the three binaries are rebuilds of the same pins (identical sizes and version strings; only hashes/build timestamps differ). `mpv_features.txt` now says `built on Dec 18 2026 09:42:46` and `FFmpeg version: a3fb65c` (the 2026-12-17 build printed `74cae8a`; that string is generated by FFmpeg's build scripts — the `BUILD_INFO.txt` pin `9f4b3ed…` is unchanged). All other source pins are unchanged.

## Verification

- Incoming zip/tar hashes and sidecars verified; all 105 `SHA256SUMS` entries passed both off-device and on the TV; tar member modes retain `0755` on `bin/*` and `run_mpv_probe.sh`.
- Device `ldd` (with the hardware launcher's `LD_LIBRARY_PATH`): `libluajit-5.1.so.2 => /storage/roms/ports/tern-tv/gate3a-mpv/lib/libluajit-5.1.so.2`, `libSDL2-2.0.so.0 => /usr/lib/libSDL2-2.0.so.0` (system SDL 2.28.5).
- Runtime probe from the **installed** bundle on the TV: `jit=LuaJIT 2.1.1795877850`, `arch=arm64`, `on=true`, `mpv=mpv v0.42.0-UNKNOWN` (`rc=0`).
- Off-device: **195/195 tests** (unchanged from uiux12), clean-copy 195/195; syntax check clean; shellcheck 0.12 and actionlint 1.7.12 clean on the new workflow/scripts.

### Device evidence (NGP45HT, 2026-12-18, amber, guovin_full, hwdec=1)

- Installed the candidate `tern-tv-beta-20261218-uiux13` zip; installed `tv.lua` sha256 `0d62d425…` (uiux13 build id), `gate3a-mpv/lib/libluajit-5.1.so.2` `4a682d03…`, `gate3a-mpv/bin/mpv` `2dd160de…`.
- Launch: launcher `hwdec requested=1 bundle=1 -> rkmpp-copy`, `mode=hw bin=…/gate3a-mpv/bin/mpv`; `Tern TV 2026.12.18 (uiux13) start — source=/storage/roms/TV/guovin_full.m3u … theme=amber`; `[bench] startup: 230 ms since script load; render 40 ms`.
- **No** `LuaJIT … JIT disabled …` workaround line and **no** bitmap-list/modal failures: `grep -c` over `tern.log` + `launcher.log` = 0; the JIT is fully on (probe above).
- Playback: `play 河南卫视 line 1/5`; `file-loaded`; `playback-restart`; launcher `Using hardware decoding (rkmpp-copy).`; `VO: [sdl] 1920x1080 yuv420p`; `[bench] play-to-loaded: 580 ms`; screenshot `171_uiux13_play_hw_amber.png` (list: `170_uiux13_list_amber.png`).
- Stop: `stop requested` → `[bench] stop-to-list: 50 ms` → `end-file reason=stop error=none (stop requested; normal)`. Three additional play/stop cycles: play-to-loaded 560/550/530 ms, stop-to-list 60/50/50 ms, all `end-file reason=stop error=none`; 0 bitmap failures, 0 fallback, 0 `JIT disabled` lines.
- 6-minute hardware soak (12 samples, 331 s) on 河南卫视, continuing the same playing session: temp 57.3–60.2 °C, RSS 232,828→239,768 KB, CPU ≈50.0% of one core (16,560 ticks / 331 s at 100 Hz), log_lines 71→72 (only the normal `stable playback 30s…` line); 0 bitmap failures, 0 `JIT disabled` lines, 0 fallbacks. Across the session `launcher.log` has 5× `Using hardware decoding (rkmpp-copy).` and 5× `VO: [sdl] 1920x1080 yuv420p`. After the soak, B stop: `[bench] stop-to-list: 60 ms`, `end-file reason=stop error=none (stop requested; normal)`. (The `SDL_CreateRenderer failed` → `Using opengles2` pair at startup is the normal SDL renderer fallback seen in earlier gate logs, not a failure of this build.)
- Device state restored from the snapshot `state-before-uiux13` (settings/goodlines/favorites/recents/resume byte-identical), ES active, no tern/mpv/gptokeyb processes left; brightness 204.

## Install / rollback

- Install like any beta zip (`deploy/INSTALL.txt`); the zip includes the new `gate3a-mpv` bundle. Hardware decode remains opt-in and default OFF; on this unit the saved state has `hwdec=1`.
- Rollback: reinstall `tern-tv-beta-20261217.zip` (kept), or set hardware decode off. Keep `tern-tv-beta-20261218-uiux12.zip` until the new build is accepted.
- Residual: the rc=139 exit seen once in the uiux12 incident was not reproduced before or after this change (all cycles/quits were rc=0); this rebuild addresses the LuaJIT cause, not a proven rc=139 fix. If rc=139 recurs, turn hardware decode off. No 2-hour soak was repeated for uiux13 (the 2 h 10 min soak belongs to uiux9).
- N16: LuaJIT's MIT `COPYRIGHT` is now shipped in `gate3a-mpv/licenses/`; other N16 licence gaps (MPP, libdrm, libdisplay-info, some runtime libs, gptokeyb vendor source) remain — see [THIRD_PARTY.md](../THIRD_PARTY.md) §2.6.

Evidence (local, gitignored): `verification/uiux13-luajit-20261218/INDEX.md`; screenshots 170–171.
