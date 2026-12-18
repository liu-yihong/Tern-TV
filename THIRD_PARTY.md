# Tern TV — third-party components, licences and source

Applies to Tern TV beta zips built from this tree after the 2026-12-17 audit
remediation (findings F14 and F22). It lists each third-party component
shipped in the zip, the exact source pin, any local patch, and where its
licence text lives. Zip paths below are relative to the extracted archive
(`ports/tern-tv/...`).

Tern TV's own files (`src/*.lua`, `deploy/*`, `docs/*`, `tools/*`) are not
third-party components and are outside the scope of this file. This is a
compliance inventory, not legal advice.

## Quick reference

| Component | Shipped as | Pin / version | Licence | Licence text in the zip |
|---|---|---|---|---|
| gptokeyb (modified) | `ports/tern-tv/bin/gptokeyb` | EmuELEC 4.7 firmware build; stock sha256 `7da634f0…`, Tern sha256 `1ec6ebfb…` | GPL-2.0-or-later | `ports/tern-tv/licenses/GPL-2.0.txt`; also `gate3a-mpv/licenses/COPYING.GPLv2` |
| mpv (modified) | `ports/tern-tv/gate3a-mpv/bin/mpv` | hbiyik/mpv `mpp` @ `a803550…` (mpv 0.42.0) | GPL-2.0-or-later (`-Dgpl=true`) | `gate3a-mpv/licenses/LICENSE.GPL`, `LICENSE.LGPL` |
| FFmpeg / ffmpeg-rockchip (modified) | `gate3a-mpv/bin/ffmpeg`, `ffprobe`, `gate3a-mpv/lib/libav*`, `libsw*` | nyanmisaka/ffmpeg-rockchip `9f4b3ed…` (RELEASE 9.1) | GPL-3.0-or-later (`--enable-gpl --enable-version3`) | `gate3a-mpv/licenses/COPYING.GPLv3` (+ `COPYING.GPLv2`, `COPYING.LGPLv2.1`, `COPYING.LGPLv3`) |
| Rockchip MPP (jellyfin-mpp fork) | `gate3a-mpv/lib/librockchip_mpp.so.1` | nyanmisaka/mpp `jellyfin-mpp` @ `848b885…` | Apache-2.0 and MIT | `ports/tern-tv/licenses/MPP-Apache-2.0.txt`, `MPP-MIT.txt` (added uiux14; see §2.6) |
| Rockchip RGA (jellyfin-rga fork) | `gate3a-mpv/lib/librga.so.2` | nyanmisaka/rk-mirrors `jellyfin-rga` @ `1d330cc…` | Apache-2.0 | `gate3a-mpv/licenses/COPYING` |
| libplacebo | `gate3a-mpv/lib/libplacebo.so.387` | haasn/libplacebo `275f7de…` (v7.387.0) | LGPL-2.1-or-later | `gate3a-mpv/licenses/LICENSE` |
| libdrm | `gate3a-mpv/lib/libdrm.so.2` | 2.4.123 | MIT | `ports/tern-tv/licenses/libdrm-MIT.txt` (added uiux14; see §2.6) |
| libdisplay-info | `gate3a-mpv/lib/libdisplay-info.so.1` | 0.1.1 | MIT | `ports/tern-tv/licenses/libdisplay-info-MIT.txt` (added uiux14; see §2.6) |
| LuaJIT | `gate3a-mpv/lib/libluajit-5.1.so.2` | LuaJIT v2.1 tip `b82d612…` (reports `LuaJIT 2.1.1795877850`) | MIT | `gate3a-mpv/licenses/LuaJIT-COPYRIGHT.txt` |
| SDL2 | **not bundled** | device SDL 2.28.5 (`SDL-release-2.28.5-0-g15ead9a40`) | zlib (system) | n/a — provided by the device firmware |
| Fonts ×4 | `ports/tern-tv/fonts/` | see §3 | SIL OFL 1.1 ×3, Apache-2.0 ×1 | `ports/tern-tv/licenses/` (four texts) |
| pypinyin data | `ports/tern-tv/src/pinyin_data.lua` (generated) | pypinyin 0.55.0 `pinyin_dict.json` | MIT | `ports/tern-tv/licenses/pypinyin-MIT.txt` |
| Other runtime libraries | `gate3a-mpv/lib/` | ldd closure from the Ubuntu 22.04 build host | per-library upstream licences | not all copied — see §2.6 |

## 1. gptokeyb (modified) — GPL-2.0-or-later

**Upstream project:** EmuELEC/gptokeyb — https://github.com/EmuELEC/gptokeyb
(licence file: https://github.com/EmuELEC/gptokeyb/blob/main/LICENSE.md).
The upstream source header (Copyright 2021, Kris Henriksen; modified for
EmuELEC by Shanti Gilbert and Nikolai Wuttke) releases it under the GNU
General Public License, **version 2 or (at your option) any later version**.
The full GPLv2 text ships as `ports/tern-tv/licenses/GPL-2.0.txt` (copied
from the canonical `COPYING.GPLv2` in the FFmpeg bundle, also present as
`ports/tern-tv/gate3a-mpv/licenses/COPYING.GPLv2`).

**What is shipped:** `ports/tern-tv/bin/gptokeyb`, 133,664 bytes, mode 755.
It is a Tern-private copy of the firmware's `/usr/bin/gptokeyb` on
NGP45HT / EmuELEC 4.7, not a fresh upstream build. The vendor binary contains
an `ArcadeExit` handler that is not present in the public upstream
`main.cpp`; the Tern patch below only disables one branch of that vendor
handler. All standard gptk mappings are unchanged.

| Binary | Bytes | sha256 |
|---|---:|---|
| stock firmware `/usr/bin/gptokeyb` | 133,664 | `7da634f0ea25b4d28af87695da8bff10fbda363ccdc304880c937ae65fd63f3a` |
| Tern `ports/tern-tv/bin/gptokeyb` | 133,664 | `1ec6ebfbc572df77361d01d9ed39e460158a03533ac5ee255b8bed8ac16e9b6f` |

**The one-instruction change:** file offset **0x7bc0** (virtual address
0x407bc0), bytes `1f 44 00 71` → `1f fc 03 71`, i.e. `cmp w0, #0x11` →
`cmp w0, #0xff`. This stops joystick button 17 (the pad's BACK/M-Fn/F10 key,
not Tern's SELECT) from entering the vendor ArcadeExit branch, which
dereferenced a NULL `AppToKill` (`strcmp(NULL, "none")` SIGSEGV). The file
is otherwise byte-identical to the stock binary. Evidence and reproduction:
`docs/phase-13.md`, `verification/p13_gptokeyb_crash_diagnosis.md`,
`verification/p13_private_launcher_run.txt`.

Reproduce the patch from the stock binary:

```sh
python3 - <<'PY'
from pathlib import Path
p = Path('gptokeyb')
b = bytearray(p.read_bytes())
assert bytes(b[0x7bc0:0x7bc4]) == bytes.fromhex('1f440071'), 'unexpected stock bytes'
b[0x7bc0:0x7bc4] = bytes.fromhex('1ffc0371')
p.write_bytes(b)
PY
sha256sum gptokeyb   # expect 1ec6ebfbc572df77361d01d9ed39e460158a03533ac5ee255b8bed8ac16e9b6f
```

**Source availability (important):**

- The public upstream source is https://github.com/EmuELEC/gptokeyb under
  GPL-2.0-or-later. A reference copy of upstream `main.cpp` used during
  analysis is at `work/tv_migration/probes/controls/gptokeyb_upstream_main.cpp`
  in the project tree (outside the release zip). It does **not** contain the
  vendor ArcadeExit code.
- The vendor build's complete source tree is **not** included in this
  repository or in the release zip. Tern's change is only the documented
  4-byte binary edit; no source-level patch exists in this tree.
- GPL-2.0-or-later entitles recipients to the corresponding source. Before
  distributing this patched binary beyond the current device, the distributor
  should accompany it with the matching vendor source (or a from-source
  rebuild that applies the same button-index check to the ArcadeExit handler),
  or switch to an unmodified upstream build. This zip alone does not contain
  that vendor source tree.

## 2. Hardware-decode bundle — `ports/tern-tv/gate3a-mpv/`

**Artifact identity.** Gate 3a candidate (`github-build/artifact-gate3a/gate3a-mpv`);
`gate3a-mpv.tar.gz` sha256 `7e4fb6b88874663878edcd44812dd55000946569aa44a03d59675493ff44f053`
(29,332,733 bytes, 106 files). It is the Gate 1b Route A output (rebuilt
2026-12-18 from the same source pins, now with LuaJIT 2.1 tip) with the Ubuntu
22.04 **SDL2 2.0.20** `libSDL2-2.0.so.0` removed and `GATE3A_SDL2.txt`
added. **No SDL2 is bundled**; the device system SDL 2.28.5 is used
(`GATE3A_SDL2.txt`). `BUILD_INFO.txt` inside the bundle records the pins
below. The previous 2026-12-17 candidate (sha256 `8477e8cc…`, 29,268,612 B,
100 files) was built against apt LuaJIT 2.1.0-beta3; it is superseded and not
shipped. The 2026-12-17 Gate 3a integration/soak results remain in
`docs/hardware-decode-gate3a.md`; the uiux13 rebuild and its device
verification are in `docs/uiux13-luajit-rebuild.md`.

### 2.1 Pinned sources (`BUILD_INFO.txt`)

| Component | Upstream repository | Commit / version | Source tarball sha256 | Locally patched? |
|---|---|---|---|---|
| Rockchip MPP (jellyfin-mpp) | https://github.com/nyanmisaka/mpp — branch `jellyfin-mpp` | `848b885f95587994a53216e435f650041a894e31` | `a48862fd054c930f81135b7cc9f561a0ee1fa6a2094db3f664f9c3a012b24ff8` | no |
| Rockchip RGA (jellyfin-rga) | https://github.com/nyanmisaka/rk-mirrors — branch `jellyfin-rga` | `1d330cc28551943bed3380261a5a9c6fbd58ff53` | `30bd712507fcc6be075cd4aaa2622d46fde203fa6f3418b85d0fc1e2136b8ec4` | no |
| FFmpeg (ffmpeg-rockchip) | https://github.com/nyanmisaka/ffmpeg-rockchip | `9f4b3ed30399f2fb84579c4597482940638e0442` (RELEASE 9.1) | `a05040569bbf2515a8a2a400c632cd6d4b4e638265d258a6b2a138fd47d0d7d9` | **yes** — `gate1b_patch_rkmpp_hwconfig.sh` |
| libplacebo | https://github.com/haasn/libplacebo | `275f7dea27924cdd34ab2e6c20e448b6bc4fab65` (v7.387.0) | commit pin (not recorded in BUILD_INFO) | no |
| libdrm | https://gitlab.freedesktop.org/mesa/drm | 2.4.123 | `a2b98567a149a74b0f50e91e825f9c0315d86e7be9b74394dae8b298caadb79e` | no |
| libdisplay-info | https://gitlab.freedesktop.org/emersion/libdisplay-info | 0.1.1 | `a5aeef57817916286526292ec816a5338c4d3c0094ce91e584fc82b57070a44f` | no |
| mpv | https://github.com/hbiyik/mpv — branch `mpp` | `a803550bc99c8992e48b7f03d76baec3370ca54c` (mpv 0.42.0) | `a88247d709873d5f6205964d005eae37fa46f0caa93cfb153009adea6a83e76f` | **yes** — `gate1b_patch_mpv_rkmpp.sh` |
| LuaJIT | https://github.com/LuaJIT/LuaJIT — v2.1 | `b82d612fe6d4d9901e63cb9fb9d7ddd201b03180` (v2.1 tip, reports `2.1.1795877850`) | `f3d3ac2702e8fac5e7db30d8ac8092e5180113f769d6f5ae0ac88d1f79c2ae9e` | no |

Build host recorded in `BUILD_INFO.txt`: Ubuntu 22.04.5 LTS aarch64, GCC
11.4.0, CMake 3.31.6; build glibc 2.35, payload guarded for device glibc 2.36.
The bundle also contains `mpv_features.txt`, `mpv_hwdec.txt`, `mpv_vo.txt`,
`mpv_gpucontext.txt`, `GATE3A_SDL2.txt`, `BUILD_INFO.txt`, `SHA256SUMS` and
the uiux13 LuaJIT evidence files (`luajit_probe.txt`, `luajit_ldd.txt`,
`luajit_pkgconfig.txt`, `luajit_probe_mpv.log`, `luajit_bundle_sha256.txt`).
The shipped `mpv --version` output (`mpv_features.txt`) reports
`mpv v0.42.0-UNKNOWN`, `libplacebo v7.387.0`, `FFmpeg version: a3fb65c`,
`libavcodec 63.24.100`. Use the **`BUILD_INFO.txt` FFmpeg pin**
(`9f4b3ed30399f2fb84579c4597482940638e0442`) when locating source: the
`a3fb65c` string is generated by FFmpeg's build scripts and is not the
`FFMPEG_COMMIT` value (the 2026-12-17 build printed `74cae8a` for the same
pin; both are generated build-id strings, not the commit).

**LuaJIT 2.1 tip (new in uiux13).** LuaJIT comes from the pinned v2.1 tarball
above (`.relver` `1795877850`), built from source with `BUILDMODE=mixed` and
installed into the build prefix (`gate1b_build_luajit.sh`). Its `COPYRIGHT`
text is shipped as `licenses/LuaJIT-COPYRIGHT.txt`. `BUILD_INFO.txt` adds
`LUAJIT_VERSION=2.1.1795877850`, `LUAJIT_LIB=libluajit-5.1.so.2.1.1795877850`
and `LUAJIT_LIB_SHA256=4a682d03…`. The bundled `lib/libluajit-5.1.so.2`
sha256 is `4a682d034f45249b4415620cea865fa779571f26f0278fa2fbbd6749885c8597`
(552,504 B; the old 2026-12-17 bundle had `1d512ebc…`, 514,712 B = apt
LuaJIT 2.1.0-beta3). `luajit_probe.txt` (produced by running the built mpv
with `--script`) reports `lua=Lua 5.1`, `jit=LuaJIT 2.1.1795877850`,
`arch=arm64`, `os=Linux`, `on=true`; `luajit_ldd.txt` shows mpv's
`libluajit-5.1.so.2` resolving to the build prefix. In the uiux13 rebuild 13
bundle files changed vs the 2026-12-17 artifact: the three binaries and six
libav*/libsw* libraries (same sizes and version strings; rebuild timestamps),
`libluajit-5.1.so.2`, `mpv_features.txt`, `BUILD_INFO.txt` and `SHA256SUMS`;
six evidence/licence files were added.

### 2.2 FFmpeg / ffmpeg-rockchip patch

`github-build/scripts/gate1b_patch_rkmpp_hwconfig.sh` deletes the
`AV_CODEC_HW_CONFIG_METHOD_HW_FRAMES_CTX |` line from
`libavcodec/rkmppdec.h`, then rebuilds/reinstalls. Without this, the
2026-10-25 refactor advertises HW_FRAMES_CTX with `hwaccel=NULL`; mpv 0.42's
`avcodec_get_hw_frames_parameters()` returns ENOENT and `ff_get_format`
fails, falling back to software. Removing the flag selects the
HW_DEVICE_CTX path. Verbatim:

```bash
#!/usr/bin/env bash
# Gate 2 workaround for the 2026-10-25 ffmpeg-rockchip rkmpp refactor:
# rkmpp_dec_hw_configs advertises HW_FRAMES_CTX, but hwaccel=NULL (no frame_params).
# mpv 0.42 then calls avcodec_get_hw_frames_parameters() -> ENOENT and falls back to software.
# Removing HW_FRAMES_CTX makes mpv use the HW_DEVICE_CTX path (AV_HWDEVICE_TYPE_RKMPP).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/.build/gate1/ffmpeg"
H="$SRC/libavcodec/rkmppdec.h"
test -f "$H"
grep -q "AV_CODEC_HW_CONFIG_METHOD_HW_DEVICE_CTX" "$H"
if grep -q "AV_CODEC_HW_CONFIG_METHOD_HW_FRAMES_CTX" "$H"; then
  sed -i '/AV_CODEC_HW_CONFIG_METHOD_HW_FRAMES_CTX |/d' "$H"
  cd "$SRC"
  make -j"$(nproc)"
  make install
else
  echo "HW_FRAMES_CTX already absent"
fi
if grep -q "AV_CODEC_HW_CONFIG_METHOD_HW_FRAMES_CTX" "$H"; then echo "patch failed"; exit 1; fi
grep -nE "AV_CODEC_HW_CONFIG_METHOD_HW_(DEVICE|FRAMES)_CTX" "$H"
```

### 2.3 mpv patch

`github-build/scripts/gate1b_patch_mpv_rkmpp.sh` is run after extracting
mpv at the pinned commit. It (1) adds `rkmpp_create_standalone()` using
`AV_HWDEVICE_TYPE_RKMPP` and wires it into `hwcontext_fns_rkmpp.create_dev`
(the old `drm_create_standalone` had the wrong device type for the copy-back
path), and (2) renames the rkmpp overlay driver to `drmprime_rkmpp-overlay`
and registers it in `ra_hwdec_drivers[]`. Verbatim:

```bash
#!/usr/bin/env bash
# Gate 2 follow-up: fix the hbiyik/mpv rkmpp copy-back device type and register
# its rkmpp-specific DRM overlay driver (defined but missing from ra_hwdec_drivers[]).
set -euo pipefail
SRC="${1:?usage: $0 <mpv source>}"
python3 - "$SRC" <<'PY'
import sys
from pathlib import Path
root = Path(sys.argv[1])

p = root / 'video/drmprime.c'
s = p.read_text()
if 'rkmpp_create_standalone' not in s:
    needle = ('const struct hwcontext_fns hwcontext_fns_rkmpp = {\n'
              '    .av_hwdevice_type = AV_HWDEVICE_TYPE_RKMPP,\n'
              '    .create_dev = drm_create_standalone,\n'
              '};')
    if needle not in s:
        raise SystemExit('rkmpp hwcontext_fns block not found')
    add = ('static struct AVBufferRef *rkmpp_create_standalone(struct mpv_global *global,\n'
           '        struct mp_log *log, struct hwcontext_create_dev_params *params)\n'
           '{\n'
           '    AVBufferRef *ref = NULL;\n'
           '    av_hwdevice_ctx_create(&ref, AV_HWDEVICE_TYPE_RKMPP, NULL, NULL, 0);\n'
           '    return ref;\n'
           '}\n\n')
    s = s.replace(needle, add + needle.replace('.create_dev = drm_create_standalone,', '.create_dev = rkmpp_create_standalone,'))
    p.write_text(s)

q = root / 'video/out/hwdec/hwdec_drmprime_overlay.c'
s = q.read_text()
old = ('const struct ra_hwdec_driver ra_hwdec_drmprime_rkmpp_overlay = {\n'
       '    .name = "drmprime-overlay",')
new = old.replace('"drmprime-overlay"', '"drmprime_rkmpp-overlay"')
if new not in s:
    if old not in s:
        raise SystemExit('rkmpp overlay driver block not found')
    q.write_text(s.replace(old, new))

w = root / 'video/out/gpu/hwdec.c'
s = w.read_text()
if '&ra_hwdec_drmprime_rkmpp_overlay,' not in s:
    old = '    &ra_hwdec_drmprime_rkmpp,\n#endif'
    if old not in s:
        raise SystemExit('ra_hwdec_drivers rkmpp anchor not found')
    w.write_text(s.replace(old, '    &ra_hwdec_drmprime_rkmpp,\n    &ra_hwdec_drmprime_rkmpp_overlay,\n#endif', 1))
PY
grep -q "rkmpp_create_standalone" "$SRC/video/drmprime.c"
grep -q "drmprime_rkmpp-overlay" "$SRC/video/out/hwdec/hwdec_drmprime_overlay.c"
grep -q "&ra_hwdec_drmprime_rkmpp_overlay," "$SRC/video/out/gpu/hwdec.c"
echo "mpv rkmpp copy-back device type + overlay registration patched"
```

### 2.4 Where the full source and build recipes are

- The full source trees are not copied into the release zip. Fetch each
  project from the repository above at the exact commit, e.g.
  `https://github.com/<owner>/<repo>/archive/<commit>.tar.gz`, and verify
  against the sha256 in `BUILD_INFO.txt`. Apply the two patches printed
  above to a fresh extraction.
- The full build and patch scripts are in the project source tree (not in
  the release zip) under `github-build/scripts/`: `gate1_build_ffmpeg.sh`,
  `gate1b_build_libdrm.sh`, `gate1b_build_libdisplayinfo.sh`,
  `gate1b_build_libplacebo.sh`, `gate1b_build_luajit.sh`,
  `gate1b_verify_luajit.sh`, `gate1b_luajit_probe.lua`, `gate1b_build_mpv.sh`,
  `gate1b_patch_rkmpp_hwconfig.sh`, `gate1b_patch_mpv_rkmpp.sh`,
  `gate1b_package_bundle.sh`, `gate3a_make_bundle.sh`, plus
  `.github/workflows/gate1b-mpv.yml` and `github-build/README.md`.
  Design/gate notes: `docs/hardware-decode-gate1.md`,
  `hardware-decode-gate2.md`, `hardware-decode-gate3a.md`,
  `hardware-decode-gate3b.md`, `hardware-decode-gate4.md`,
  `docs/uiux13-luajit-rebuild.md`.
- LuaJIT is built from the pinned tarball
  `https://github.com/LuaJIT/LuaJIT/archive/b82d612fe6d4d9901e63cb9fb9d7ddd201b03180.tar.gz`
  (`sha256sum -c` against the value above), with default `BUILDMODE=mixed`:
  `make -C <src> -j$(nproc) PREFIX=<prefix>` then `make -C <src> install
  PREFIX=<prefix>`; this installs `libluajit-5.1.so.2.1.1795877850`,
  `luajit.pc` and the headers into the build prefix. `gate1b_verify_luajit.sh`
  then proves the installed mpv links and loads it (`ldd`, a `--script`
  probe). `gate3a_make_bundle.sh` derives `gate3a-mpv` from `gate1b-mpv` by
  removing every `libSDL2*` and adding `GATE3A_SDL2.txt`.
- The ffmpeg-rockchip source is built with `--enable-gpl --enable-version3
  --enable-libdrm --enable-rkmpp --enable-rkrga --enable-openssl --enable-zlib
  --disable-autodetect --disable-ffplay --enable-shared` (see
  `gate1_build_ffmpeg.sh`); mpv with `-Dgpl=true -Dlua=luajit
  -Dsdl2-video=enabled -Dalsa=enabled -Dvulkan=disabled` etc. (see
  `gate1b_build_mpv.sh`).

### 2.5 Licence texts shipped in `gate3a-mpv/licenses/`

| File | sha256 | Component / licence |
|---|---|---|
| `COPYING` | `58f1fdce…` | Rockchip RGA — Apache License 2.0 (matches `rga/COPYING` in the pinned source) |
| `COPYING.GPLv2` | `8177f975…` | FFmpeg — GNU GPL v2 text |
| `COPYING.GPLv3` | `8ceb4b9e…` | FFmpeg — GNU GPL v3 text (build is GPLv3-or-later via `--enable-version3`) |
| `COPYING.LGPLv2.1` | `246041b6…` | FFmpeg — GNU LGPL v2.1 text |
| `COPYING.LGPLv3` | `da7eabb7…` | FFmpeg — GNU LGPL v3 text |
| `LICENSE` | `b3aa400a…` | libplacebo — LGPL v2.1 text (libplacebo is LGPL-2.1-or-later) |
| `LICENSE.GPL` | `edaef632…` | mpv — GNU GPL v2 text (mpv is GPLv2-or-later with `-Dgpl=true`) |
| `LICENSE.LGPL` | `72b67211…` | mpv — GNU LGPL v2.1 text |
| `LuaJIT-COPYRIGHT.txt` | `6cda3076…` | LuaJIT — MIT licence text (upstream `COPYRIGHT`, 2,935 B) |

### 2.6 Licence-text coverage gaps (read before wider redistribution)

The bundle's `licenses/` directory has the nine texts above, not one text
per binary. uiux14 adds four more texts outside the bundle, under
`ports/tern-tv/licenses/` (copied from `assets/licenses/` by the release
build): `MPP-Apache-2.0.txt` (9,805 B, upstream `LICENSES/Apache-2.0`),
`MPP-MIT.txt` (1,372 B, upstream `LICENSES/MIT`), `libdrm-MIT.txt` (1,364 B,
the MIT notice from the 2.4.123 `xf86drm.c` header) and
`libdisplay-info-MIT.txt` (1,089 B, upstream 0.1.1 `LICENSE`). Specifically:

- **LuaJIT** (MIT) is now covered: its upstream `COPYRIGHT` text is shipped
  as `gate3a-mpv/licenses/LuaJIT-COPYRIGHT.txt` (added in uiux13; the old
  bundle had no LuaJIT text).
- **Rockchip MPP** (jellyfin-mpp fork) is Apache-2.0 / MIT; its source tree's
  `LICENSES/Apache-2.0` and `LICENSES/MIT` are now shipped as
  `ports/tern-tv/licenses/MPP-Apache-2.0.txt` / `MPP-MIT.txt` (uiux14; they
  are not inside `gate3a-mpv/licenses/`).
- **libdrm** (2.4.123) and **libdisplay-info** (0.1.1) are MIT; their texts
  are now shipped as `ports/tern-tv/licenses/libdrm-MIT.txt` and
  `libdisplay-info-MIT.txt` (uiux14; not inside `gate3a-mpv/licenses/`).
- `gate3a-mpv/lib/` also holds the ldd dependency closure copied from the
  Ubuntu 22.04 build host (e.g. ALSA, libass, X11/xcb, PulseAudio, systemd,
  OpenSSL, libgcrypt, freetype, fontconfig, harfbuzz, fribidi, glib, dbus,
  zlib, zstd, lzma, brotli, EGL/GL dispatch, Wayland, …). Each keeps its
  upstream licence; per-library licence texts were not all copied. See
  `gate3a-mpv/SHA256SUMS` for the exact files and the upstream projects for
  their terms.
- SDL2 is **not** bundled (device SDL 2.28.5, zlib licence); the stock
  `/usr/bin/mpv` 0.34 fallback is not bundled either. Both come from the
  device firmware and are outside this zip.
- If the release is redistributed widely, add the remaining per-library
  licences of the copied runtime libraries and resolve the gptokeyb vendor
  source issue (§1), or reduce the `lib/` payload to what is actually needed.
  The MPP / libdrm / libdisplay-info texts were added in uiux14.

### 2.7 Not shipped: samples and probe script (F22)

The gate bundle directory originally carried three H.264/HEVC test
samples (~5.7 MB) and `run_mpv_probe.sh`. The release build excludes:

- `gate3a-mpv/samples/` — `h264_1080p_5s.h264`, `h264_720p_5s.h264`,
  `h265_720p_5s.hevc`;
- `gate3a-mpv/run_mpv_probe.sh`;
- any other test video extension or probe/smoke/test-video script
  (defence in depth in `tools/build_release.py`).

`gate3a-mpv/SHA256SUMS` in the zip is filtered to the shipped files only, so
it stays consistent with the payload (the original sums for the excluded
files remain in the source tree's `github-build/artifact-gate3a/gate3a-mpv/`).
The `gate3a-mpv.tar.gz` archive itself is not part of the release zip.

## 3. Fonts — `ports/tern-tv/fonts/`

| Font file | Font | Licence | Upstream / copyright | Text in `ports/tern-tv/licenses/` |
|---|---|---|---|---|
| `LiberationSans-Regular.ttf` | Liberation Sans Regular | SIL Open Font License 1.1 | © 2012 Red Hat, Inc.; https://github.com/liberationfonts | `OFL-1.1.txt` |
| `DroidSansFallbackFull.ttf` | Droid Sans Fallback | Apache License 2.0 | © 2008 The Android Open Source Project | `Apache-2.0.txt` |
| `unifont-18.0.02.otf` | GNU Unifont 18.0.02 | SIL Open Font License 1.1 (as shipped) | GNU Unifont project; https://unifoundry.com/unifont/ | `Unifont-OFL-1.1.txt` |
| `fusion-pixel-12px-proportional-zh_hans.ttf` | Fusion Pixel Font, 12 px proportional, zh_hans | SIL Open Font License 1.1 | © 2022 TakWolf; https://github.com/TakWolf/fusion-pixel-font | `FusionPixel-OFL-1.1.txt` |

`fonts.conf` points fontconfig at the Tern TV `fonts/` directory. The four
licence texts are copied verbatim from `assets/licenses/` by the release
build; the font binary files are copied from `assets/fonts/`.

## 4. pypinyin data — MIT

`src/pinyin_data.lua` is generated from pypinyin 0.55.0 `pinyin_dict.json` (MIT, Copyright (c) 2016 mozillazg and contributors) by `spike/make_pinyin_data.py`. Only the character-to-reading data (toneless, multiple readings kept) is shipped; no pypinyin Python code is bundled. The source wheel is <https://pypi.org/project/pypinyin/0.55.0/>. The verbatim MIT licence is `assets/licenses/pypinyin-MIT.txt`, copied to `ports/tern-tv/licenses/pypinyin-MIT.txt` by the release build. This mapping is used by the English/pinyin channel search (`src/pinyin.lua`).

## 5. Other notes

- **Default IPTV lists/streams are not software components of Tern TV.**
  The updater downloads third-party playlists from the URLs in
  `deploy/update_sources.sh` (Guovin/iptv-api, YueChan/Live, iptv-org).
  Their availability and the rights to the streams they list are not
  verified here and are not covered by this document.
- **Third-party code/data in `src/`:** the Lua UI, launcher, updater,
  build script and docs are Tern TV's own files; `src/pinyin_data.lua` is
  generated pinyin data from pypinyin (MIT, see §4).
- **Build tooling** (Python 3 standard library only) is not part of the
  release zip payload; no third-party Python packages are bundled.
- **Changes in the uiux13 release** (relative to uiux12): the
  `gate3a-mpv` hardware bundle is rebuilt with LuaJIT 2.1 tip (`2.1.1795877850`),
  adding `licenses/LuaJIT-COPYRIGHT.txt` and the five `luajit_*` evidence
  files; `libluajit-5.1.so.2` (`4a682d03…`), `bin/mpv`, ffmpeg/ffprobe and the
  six rebuilt libav*/libsw* libraries differ; all pins are unchanged except
  the new LuaJIT pin. App content otherwise equals uiux12 (only `APP_BUILD`
  becomes `uiux13`; the version-gated uiux12 JIT workaround stays in code and
  is dormant on this LuaJIT). The 2026-12-17 audit-remediation changes
  (fallback.conf, THIRD_PARTY.md, GPL-2.0.txt, launcher/updater/gptk, samples
  and probe exclusion) are unchanged from uiux12.
- **Changes in the uiux14 release** (AUDIT-3 remediation, relative to uiux13):
  the app fixes P1, P2, P4, P5, P6, P8, P9 and UX-A–UX-J (see
  `docs/audit3-remediation.md`); `deploy/tern-tv.sh` gains the backlight
  restore trap; `assets/licenses/` gains the four MPP / libdrm /
  libdisplay-info texts above, copied to `ports/tern-tv/licenses/`; the
  glyph atlases are regenerated to 926 entries for the new UI strings
  (准备就绪, 即将停止, 睡眠结束后, 失败, 不支持测速, 最快 etc.). The gate3a-mpv
  binary bundle and LuaJIT 2.1.1795877850 from uiux13 are unchanged.
