# Tern TV — licences, third-party components and source

> **Repository note (2026-12-18):** `github-build/` is a separate **private build repository**. It is git-ignored and is not part of the public Tern TV repository or its history; all `github-build/...` paths in this file refer to that private repo. The GitHub Actions runbook is in [docs/licensing.md](docs/licensing.md#run-the-licence-material-workflow-on-githubcom).

Applies to Tern TV beta zips built from this tree after the AUDIT-5 licence
package (2026-12-18) in addition to the 2026-12-17 audit remediation (F14,
F22) and the uiux14 text additions. It lists each third-party component
shipped in the zip, the exact source pin, any local patch, and where its
licence text lives. Zip paths below are relative to the extracted archive
(`ports/tern-tv/...`). This is a compliance inventory, not legal advice.

## 0. Tern TV's own licence — GPL-3.0-or-later

Tern TV's own code is licensed **GPL-3.0-or-later**: it is free software; you
can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, either version 3
of the License, or (at your option) any later version. It is distributed in
the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. The
full licence text is in `LICENSE` (repository root; shipped as
`ports/tern-tv/LICENSE`).

中文：Tern TV 以 GNU GPL 第 3 版或更高版本授权发布。字形数据遵循 SIL OFL 1.1，拼音数据遵循 MIT，第三方组件见下文。

The licence applies by part:

| Part | Files | Licence |
|---|---|---|
| Tern TV code | `src/*.lua` except the rows below; `deploy/*` scripts, `tools/*`, `tests/*` | **GPL-3.0-or-later** (SPDX: `GPL-3.0-or-later`) |
| Data derived from third-party work | `src/glyphs_*.lua` (rendered from Unifont and Fusion Pixel), `src/pinyin_data.lua` (from pypinyin) | Kept under their source licences: **SIL OFL 1.1** for the glyph atlases, **MIT** for `pinyin_data.lua` (see §3 and §4) |
| Art and docs | mascot sprites and icons, `docs/`, `README.md` | Not covered by the GPL-3.0-or-later code grant; their terms are unchanged. The name "Tern TV" and the logo remain the project's brand |

Own source files are marked with `SPDX-License-Identifier: GPL-3.0-or-later`.
`tools/add_spdx_headers.py` adds the identifier (as `--` for Lua, `#` for
Python/shell, after any shebang) and is idempotent; `--check` reports any
covered file that is missing it. Do not add it to the generated glyph
atlases or `pinyin_data.lua`: they carry their own identifiers instead —
`-- SPDX-License-Identifier: OFL-1.1` (with the font attribution) in
`src/glyphs_*.lua`, emitted by `spike/make_glyphs_atlases.py`, and
`-- SPDX-License-Identifier: MIT` in `src/pinyin_data.lua`, emitted by
`spike/make_pinyin_data.py`.

Third-party components make up the rest of this file. Tern TV's own files are
not third-party components; the sections below cover everything else that is
shipped. This is a compliance inventory, not legal advice.

## Quick reference

| Component | Shipped as | Pin / version | Licence | Licence text in the zip |
|---|---|---|---|---|
| Tern TV own code | `ports/tern-tv/src/` (except the generated data), `ports_scripts/tern-tv.sh` (uiux18 stub launcher), `ports/tern-tv/run.sh`, `ports/tern-tv/selfupdate.sh`, `ports/tern-tv/update_sources.sh`, `ports/tern-tv/tern.gptk`, `ports/tern-tv/fallback.conf`, `ports/tern-tv/VERSION` | this tree | GPL-3.0-or-later | `ports/tern-tv/LICENSE` |
| gptokeyb | **not shipped** — PortMaster's copy or the device firmware's `/usr/bin/gptokeyb` is used at run time (option A) | n/a (not in this zip) | GPL-2.0-or-later (PortMaster's / firmware's own copy) | none for gptokeyb; Tern TV ships only its mapping file `ports/tern-tv/tern.gptk` (the GPL-2.0 text still ships for the GPL-2.0 mpv/FFmpeg components) |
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
| Other runtime libraries | `gate3a-mpv/lib/` | ldd closure from the Ubuntu 22.04 build host | per-library upstream licences | `gate3a-mpv/licenses/runtime/<package>.copyright` + `LIBRARIES.tsv` from the collector; see §2.6 for this build's status |

## 1. gptokeyb — not shipped (option A)

**Tern TV does not include gptokeyb.** The launcher (`ports_scripts/tern-tv.sh`)
starts PortMaster's gptokeyb, which PortMaster installs and distributes under
its own licence: GPL-2.0-or-later (its source ships the GNU GPL v2 text as
`LICENSE.md`), source https://github.com/PortsMaster/gptokeyb. If PortMaster
is not installed, the launcher falls back to the device firmware's
`/usr/bin/gptokeyb` and writes a warning to `launcher.log` (that copy is known
to crash on BACK/M-Fn). Tern TV only ships its own mapping file
`ports/tern-tv/tern.gptk`; no gptokeyb binary is in the zip.

**Search order in the launcher (option A):**

1. `/roms/ports/PortMaster/gptokeyb` (PortMaster's copy)
2. `/storage/roms/ports/PortMaster/gptokeyb` (same, for installs on that path)
3. `$GAMEDIR/bin/gptokeyb` — only if the user placed a gptokeyb there; Tern TV
   does not ship one and nothing is in the zip
4. `/usr/bin/gptokeyb` — device firmware fallback, logged as
   `WARN: using firmware gptokeyb (BACK may crash it)` because BACK/M-Fn can
   crash it

No bundled gptokeyb build exists in this tree or in the zip; the launcher log
records the chosen path as `gptokeyb_bin=…`.

**Why it is not shipped.** Builds through `uiux15` shipped
`ports/tern-tv/bin/gptokeyb`, a copy of the EmuELEC 4.7 firmware
`/usr/bin/gptokeyb` with a one-instruction patch (file offset 0x7bc0) that
stops joystick button 17 from entering the vendor `ArcadeExit` handler. That
binary is GPL-2.0-or-later, but the vendor handler's source is not public, so
its corresponding source could not be supplied. Under AUDIT-5 L1 option A the
vendor binary is removed from the payload and from the repository; earlier
builds that contain it are superseded and should not be redistributed. The
patch record from those builds is kept in `docs/phase-13.md` and
`verification/p13_gptokeyb_crash_diagnosis.md`.

**If a later build bundles its own gptokeyb (option B/B′).** It must build
from https://github.com/PortsMaster/gptokeyb at a pinned commit, ship that
source and any patch with its sha256 in the release source archive (§2.4), and
replace this section with the exact commit, patch and source location. None
of that applies to this build.

**The mapping file.** `tern.gptk` is Tern TV's own file and is licensed
GPL-3.0-or-later with the rest of Tern TV's code (§0).


## 2. Hardware-decode bundle — `ports/tern-tv/gate3a-mpv/`

**Artifact identity.** Gate 3a candidate (`github-build/artifact-gate3a/gate3a-mpv`);
`gate3a-mpv.tar.gz` sha256 `cf9950a47e9bfd87267dfc911dba5384f267b0513b6319a4111af59c88edf64b`
(29,457,533 bytes, 170 files). It is the Gate 1b Route A output (rebuilt
2026-12-18 from the same source pins, now with LuaJIT 2.1 tip) with the Ubuntu
22.04 **SDL2 2.0.20** `libSDL2-2.0.so.0` removed and `GATE3A_SDL2.txt`
added; the uiux16 rebuild also adds the runtime licence texts (§2.6). **No SDL2 is bundled**; the device system SDL 2.28.5 is used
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

**Release source archive and `SOURCE.txt` (AUDIT-5 L).** Every full release is
to be published with a companion `tern-tv-<build>-source.tar` next to the zip,
and the zip carries `ports/tern-tv/SOURCE.txt` (template: `assets/SOURCE.txt`).
`SOURCE.txt` names the archive URL and sha256, lists the GPL/LGPL components,
and has a three-year written offer as a fallback. Its placeholders (`{BUILD_ID}`,
`{VARIANT}`, `{GPL_COMPONENTS}`, `{SOURCE_URL}`, `{SOURCE_SHA256}`, `{CONTACT}`)
are filled by `tools/build_release.py` at build time. For uiux16 they are set to
`https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar`,
sha256 `0fee7eee…30a3d2`, and `https://github.com/liu-yihong/Tern-TV/issues`;
see `docs/licensing.md`. `github-build/scripts/make_source_archive.sh`
assembles the archive on the Ubuntu build host from:

- the upstream source archives at the pins in §2.1 (downloaded and verified
  against the sha256 values in `BUILD_INFO.txt`; libplacebo is cloned at its
  pinned commit with submodules because its pin has no recorded tarball
  sha256);
- the two patch scripts, the build scripts and the Gate 1b workflow (listed
  below);
- the Ubuntu source packages fetched by `collect_runtime_licenses.sh --sources`
  into `github-build/dist/runtime-src/`.

It writes a `SOURCES.txt` manifest (URL and sha256 for every upstream
archive) and a `SHA256SUMS` over the archive. See `docs/licensing.md` for the
adoption status and exact commands. With option A (§1) the lean zip ships no
third-party GPL binaries and needs no source archive: its `SOURCE.txt` only
points at the Tern TV repository at the release tag.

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
  `gate1b_package_bundle.sh`, `gate3a_make_bundle.sh`,
  `collect_runtime_licenses.sh`, `make_source_archive.sh`, plus
  `github-build/.github/workflows/gate1b-mpv.yml` and `github-build/README.md`.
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
  removing every `libSDL2*`, adding `GATE3A_SDL2.txt` and, with
  `--collect-licenses` (the workflow default), running the runtime-licence
  collector before it rebuilds `SHA256SUMS` and writes the tarball.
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

### 2.6 Licence texts for the copied runtime libraries and status

**Already covered (§2.5).** The bundle's `licenses/` directory has the nine
texts above, not one text per binary. uiux14 adds four more texts outside the
bundle, under `ports/tern-tv/licenses/` (copied from `assets/licenses/` by the
release build): `MPP-Apache-2.0.txt` (9,805 B, upstream `LICENSES/Apache-2.0`),
`MPP-MIT.txt` (1,372 B, upstream `LICENSES/MIT`), `libdrm-MIT.txt` (1,364 B,
the MIT notice from the 2.4.123 `xf86drm.c` header) and
`libdisplay-info-MIT.txt` (1,089 B, upstream 0.1.1 `LICENSE`). Specifically:

- **LuaJIT** (MIT) is covered: its upstream `COPYRIGHT` text is shipped
  as `gate3a-mpv/licenses/LuaJIT-COPYRIGHT.txt` (added in uiux13; the old
  bundle had no LuaJIT text).
- **Rockchip MPP** (jellyfin-mpp fork) is Apache-2.0 / MIT; its source tree's
  `LICENSES/Apache-2.0` and `LICENSES/MIT` are shipped as
  `ports/tern-tv/licenses/MPP-Apache-2.0.txt` / `MPP-MIT.txt` (uiux14; they
  are not inside `gate3a-mpv/licenses/`).
- **libdrm** (2.4.123) and **libdisplay-info** (0.1.1) are MIT; their texts
  are shipped as `ports/tern-tv/licenses/libdrm-MIT.txt` and
  `libdisplay-info-MIT.txt` (uiux14; not inside `gate3a-mpv/licenses/`).
- **FFmpeg, mpv, libplacebo and RGA** keep their texts in
  `gate3a-mpv/licenses/` (§2.5).
- SDL2 is **not** bundled (device SDL 2.28.5, zlib licence); the stock
  `/usr/bin/mpv` 0.34 fallback is not bundled either. Both come from the
  device firmware and are outside this zip.

**Ubuntu runtime libraries — the AUDIT-5 L collector.** `gate3a-mpv/lib/`
also holds the ldd dependency closure copied from the Ubuntu 22.04 build host
(e.g. ALSA, libass, X11/xcb, PulseAudio, systemd, OpenSSL, libgcrypt,
freetype, fontconfig, harfbuzz, fribidi, glib, dbus, zlib, zstd, lzma, brotli,
EGL/GL dispatch, Wayland, …). Each keeps its upstream licence. The licence
package covers them as follows:

- `github-build/scripts/collect_runtime_licenses.sh <bundle_dir> [--sources <dir>]`
  runs on the Ubuntu build host. For every file in `gate3a-mpv/lib/` it finds
  the owning Ubuntu package (`dpkg -S`), copies the Debian copyright file to
  `gate3a-mpv/licenses/runtime/<package>.copyright`, and writes
  `gate3a-mpv/licenses/runtime/LIBRARIES.tsv` (file, package, version, source
  package, first `License:` field, whether the bundled copy matches the host
  copy). The 13 libraries built from source by the gate scripts (FFmpeg's
  seven libav*/libsw* libraries, libplacebo, libdrm, libdisplay-info, LuaJIT,
  MPP, RGA) are listed as `built-from-source` and are covered by §2.1–2.5.
  It exits non-zero if any packaged library is unresolved or has no copyright
  file.
- `--sources <dir>` additionally downloads the exact Ubuntu source package
  for each packaged library (`apt-get source --download-only <src>=<version>`).
  The workflow writes these to `github-build/dist/runtime-src/` and
  `make_source_archive.sh` includes them in the release source archive (§2.4).
- In `github-build/.github/workflows/gate1b-mpv.yml` a step enables `deb-src`,
  and the Gate 3a derivation runs as `bash scripts/gate3a_make_bundle.sh
  --collect-licenses --runtime-src dist/runtime-src`, so the texts are in the
  bundle before `SHA256SUMS` and the tarball are written. The workflow then
  builds and uploads the source archive.

**26.12.21 flight — PUBLISHED 2026-12-21T02:14:18Z (release 490611535; tag/main `7e08ac4`; build commit `eed65a7`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED) (2026-12-21; version/label 26.12.21, seq 26122101, build id `tern-tv-26.12.21`, commit `eed65a7`, bundle `e02791f8e6bf`, min_seq 18; NOT yet tagged or published):** no new third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. **AUDIT-10 X1** radio START single tap 上一台 / double tap 熄屏 (tap-only redesign; HW mpv 0.42 only `press`); **X2** Ogg `Artist - Title` composition; **X3** FLAC titles absent not stale — no guard; **X4** wake texts/info-card mute chord/hint padding; W2 accepted; naming-rule hint/audio-only detection deferred; real Wi-Fi radio-off open; no 2h soak. 22 application modules; `src/tv.lua` 2,400 lines; **glyphs 979/979/6584** (new glyph 击). **Full pre-cut suite 890 OK / 30 skipped**; new `test_audit10_regressions.py` 27; `test_audit9_acceptance.py` 24; `test_audit9_regressions.py` 26; `test_radio_mode_ui.py` 21. **SPDX local 122** (tracked clean 100 after commit). Docs: [docs/audit10-remediation.md](docs/audit10-remediation.md), [reports/AUDIT-10.md](reports/AUDIT-10.md), [docs/versioning.md](docs/versioning.md). **26.12.20c is the previous published flight; 26.12.21 is PUBLISHED 2026-12-21T02:14:18Z (release 490611535; tag/main `v26.12.21` = `7e08ac4`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED); device validation Task-170 is PASS with limits (Task-170, 2026-12-21) — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; multi-address radio hints PASS; X2 normal ICY quick PASS; limits: uinput input not physical gamepad, double-tap tested 0.18 s gap, Ogg composition/FLAC not re-run, real Wi-Fi radio-off open, no 2h soak.**

**26.12.20c third flight — PUBLISHED 2026-12-20T23:46:08Z (release 490515773; tag/main `v26.12.20c` = `9969790`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED; build commit `6126b6e`; seq 26122003; version/label 26.12.20c, build id `tern-tv-26.12.20c`, bundle `e02791f8e6bf`, min_seq 18):** no new third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. **AUDIT-9 W1 radio title filter, W3 retro 20 px hints, W4 START radio screen-off** fixed; W2 accepted/deferred; W4 audio-only detection deferred (filename rule unchanged); radio START no longer previous channel / `上一台` chip hidden; TV START unchanged. 22 application source modules (`memtrim.lua` included); `src/tv.lua` 2,400 lines. **Full suite 854 OK / 30 skipped**; new `test_audit9_regressions.py` 26 + independent `test_audit9_acceptance.py` 16; `test_radio_mode_ui.py` 21 updated. **SPDX local 121** covered files (tool OK; tracked clean 99 after commit); glyphs 978/978/6585 unchanged. Docs: [docs/audit9-remediation.md](docs/audit9-remediation.md), [reports/AUDIT-9.md](reports/AUDIT-9.md), [docs/versioning.md](docs/versioning.md). **26.12.20b is the previous published flight; device validation Task-163 is PASS with limits (2026-12-20) — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained (limitation; harness proves filter); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak.**

**26.12.20b second flight — PUBLISHED 2026-12-20T20:19:45Z (release 490372713; tag/main `v26.12.20b` = `44ec880`; CI green at `44ec880`: tag 50674913745, main 50674892184; 7 uploaded assets; anonymous verification PASSED; 2026-12-20; version/label 26.12.20b, seq 26122002, build id `tern-tv-26.12.20b`, commit `d472f65`, bundle `e02791f8e6bf`, min_seq 18):** no new third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. P0 guarded heap trim (`src/memtrim.lua`) + P1 software-path thread cap (`deploy/tern-tv.sh`) — see [docs/memory-efficiency.md]. 22 application source modules; **post-cut full suite 811 OK / 30 skipped** (pre-cut 809/30); new `test_memtrim.py` 25 + `test_memtrim_launcher.py` 10 (4 bash skip Win; Linux CI run 50672784033 on `d472f65`); **SPDX local 119**; **glyphs unchanged 978/978/6585**; tv 2,400. No corpus change. Docs: [docs/memory-efficiency.md](docs/memory-efficiency.md), [docs/versioning.md](docs/versioning.md), [VERSIONING.md](reports/VERSIONING.md). **26.12.20 is the previous published flight; device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; limits noted; [record](reports/memory-efficiency/device-validation-26.12.20b.md).**

**26.12.20 first flight — PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`) (2026-12-20; version/label 26.12.20, seq 26122001, build id `tern-tv-26.12.20`, commit `e59d472`, bundle `e02791f8e6bf`, min_seq 18; PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`); device validation pending):** no new third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **775 tests, OK (26 skipped on Windows; four shell-updater tests skip here and run on Linux CI)**; **SPDX local 116 / clean tracked 94 after commit** (22 untracked `github-build/` scripts; historical 111 = dirty-tree count); glyphs 978/978/6585 (`期`/`构` promoted); no corpus change. Date-based versioning implemented in `e59d472`; docs: [docs/versioning.md](docs/versioning.md), [VERSIONING.md](reports/VERSIONING.md), [docs/release-notes-style.md](docs/release-notes-style.md). **uiux36 remains the previous published release (historical); 26.12.20 PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`; 7 uploaded assets; CI green at `7557cf2`: tag run 50601227332, main run 50601058734); device validation Task-142 PASS — update/What's New/About/diagnostics/rollback/start log/radio/TV spots PASS; actual baseline restored; limits noted; no open failures.**

**uiux36 PUBLISHED 2026-12-20T06:55:43Z (release 489780871; tag/main `5f7e1d0`; build `6456121`) — radio polish + AUDIT-8 fixes (2027-01-07; `Tern TV 2027.01.07`, uiux36, seq 36, min_seq 18, build id `tern-tv-beta-20270107-uiux36`; bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **740 tests, OK (26 skipped on Windows; 4 shell updater tests skipped here run on Linux CI)**; glyphs 976/976/6587 (new U+2161 `Ⅱ` in unifont + fusion). **SPDX counts corrected:** clean tracked basis **92 after commit** (89 previously tracked covered files + 3 new test files), **local 114** incl. 22 untracked `github-build/` scripts; historical `111` was a dirty-tree measurement (see audit8 record). No corpus data change (`radio-acceptance.m3u` 6,793 B / `5a2520f5…`; JSON 16,818 B / `2465ff8e…`); no new licence/third-party obligation. AUDIT-8 V3–V7 fixed, V8 easy `vid=no`; deferred items in the audit8 record; hygiene/README changes, image moved to `docs/img/sheet-boot-about.png`. uiux35 is previous published with **Task-128 ALL PASS**; uiux34 previous historical PARTIAL. **uiux36 PUBLISHED 2026-12-20T06:55:43Z (release 489780871; tag/main `5f7e1d0`; build `6456121`) — final build `6456121`; full 27,489,889 B / `17054b3c…`; lean 3,639,607 B / `807dc9bf…`; update 999 B / `d02ad1c1…`; SHA256SUMS 6,235 B / `a9a51b37…`; CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219 (both success 2026-12-20T06:56Z); uiux36 device validation Task-136 PASS — in-scope V3/V4/V5/V6/V8 PASS, with limits (V7 harness-only, buffering harness-only, V6 one wipe frame sampled); state restored; uiux36 left in app/a; no open fixed-item failures** Docs: [docs/uiux36-release.md](docs/uiux36-release.md), [docs/audit8-remediation.md](docs/audit8-remediation.md), [docs/radio-mode.md](docs/radio-mode.md), [docs/radio-acceptance.md](docs/radio-acceptance.md).

**uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`) (2027-01-06; `Tern TV 2027.01.06`, uiux35, seq 35, min_seq 18, build id `tern-tv-beta-20270106-uiux35`; final build commit `064b1ac`; bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **SPDX check OK — all 111 covered files carry SPDX-License-Identifier**; glyphs 975/975/6587 (unique 6588); **695 tests, OK (22 skipped on Windows)**. Radio metadata follow-up only: `src/overlays.lua` `radio_meta_candidate()` applies the junk/station-base-name guard to metadata `icy-title`/`StreamTitle`/`title` too (plus `media-title` still requires clean `Artist - Title`); fixes uiux34 Task-124's remaining `Dance Wave!`/`Unknown`. No corpus data change (6,793 B / `5a2520f5…`; JSON 16,818 B / `2465ff8e…`); no new third-party/licence/source obligation. uiux34 previous published facts/hashes unchanged but its radio device validation **Task-124 is PARTIAL** (23/23 audio loaded; SomaFM UA PASS; 2 metadata junk values; fixed in uiux35; Task-128 ALL PASS). **Final artifacts verified: full 236 payload / 27,485,823 B / `544ec747…`; lean 66 / 3,635,556 B / `44ea2036…`; update 964 B / `facf320d…`; SHA256SUMS 5,944 B / `6bd1d1e2…` (61 lines; 18 update lines ending `facf320d`); source archive/hardware bundle unchanged. **uiux35 is PUBLISHED 2026-12-20T05:58:25Z — release 489750480; tag/main `fd1c144`; build `064b1ac`; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278 (both success 2026-12-20T05:58Z); uiux35 radio-mode device validation Task-128 ALL PASS — no open item.** Docs: [docs/uiux35-release.md](docs/uiux35-release.md), [docs/radio-mode.md](docs/radio-mode.md), [docs/radio-acceptance.md](docs/radio-acceptance.md).

**uiux34 PUBLISHED 2026-12-20T05:33:52Z (release 489738077; tag/main `bf35d68`) (2027-01-05; `Tern TV 2027.01.05`, uiux34, seq 34, min_seq 18, build id `tern-tv-beta-20270105-uiux34`; final build commit `c770100`; bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **SPDX check OK — all 111 covered files carry SPDX-License-Identifier**; glyphs 975/975/6587 (unique 6588); **695 tests, OK (22 skipped on Windows)**. Radio follow-up only: `src/overlays.lua` clean `Artist - Title` media-title fallback; `radio-acceptance.m3u` (6,793 B / `5a2520f5…`) / `.json` (16,818 B / `2465ff8e…`) add `TernTV/1.0` UA override for the two SomaFM entries (same 23 link-only entries; no audio/logos copied; fixtures unchanged; no new third-party/licence/source obligation). uiux33 previous published facts/hashes unchanged, but its radio device validation **Task-120 is PARTIAL** (21/23 play; 2 SomaFM 403; metadata fallback issue; fixed in uiux34; uiux34 Task-124 PARTIAL (23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 ALL PASS)). Final artifacts verified: full 236 payload / 27,484,897 B / `4b2b792b…`; lean 66 / 3,634,619 B / `ea48335d…`; update 969 B / `d71bad85…`; SHA256SUMS 5,653 B / `6633d1b6…` (58 lines; 17 update lines ending `d71bad85`); source archive/hardware bundle unchanged. **uiux34 is PUBLISHED 2026-12-20T05:33:52Z — release 489738077; tag/main `bf35d68`; build `c770100`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605 (both success 2026-12-20T05:33Z); radio-mode device validation Task-124 is PARTIAL — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values (`Dance Wave!`, `Unknown`); fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 ALL PASS — no open radio-mode acceptance item.** Docs: [docs/uiux34-release.md](docs/uiux34-release.md), [docs/radio-mode.md](docs/radio-mode.md), [docs/radio-acceptance.md](docs/radio-acceptance.md).

**uiux33 PUBLISHED 2026-12-20T04:52:46Z (2027-01-04; `Tern TV 2027.01.04`, uiux33, seq 33, min_seq 18, build id `tern-tv-beta-20270104-uiux33`; final build commit `432d63e`; bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **SPDX check OK — all 111 covered files carry SPDX-License-Identifier**; glyphs **975/975/6587** (unique 6588; `曲` promoted to the existing Unifont/Fusion atlases — no new font or licence); **695 tests, OK (22 skipped on Windows)** — full suite verified locally; new radio tests 21 + 3 + 7 (`test_radio_mode_ui.py`, `test_radio_mode_source.py`, `test_radio_acceptance.py`). **Radio listening mode** is a UI/presentation change only: no new third-party component or runtime licence; the acceptance corpus `radio-acceptance.m3u` / `radio-acceptance.json` is link-only (no audio/logos copied; streams remain broadcasters'); playlist-format fixtures under `tests/fixtures/radio/` are repo-only (Radio Browser public-domain exports, AlonDrilich CC0 data, derived plain text) and not shipped; jiexiang code/presets, ASX and hi5/RPyRadio/gao lists were not copied. `radio-stations.m3u` untracked; no new UIUX asset/logo pipeline. Final artifacts: full 236 payload / 27,483,673 B / `9ac344e4…ca97`; lean 66 / 3,633,382 B / `a5cd7942…c4fe`; update 971 B / `2013b26b…c2e1`; SHA256SUMS 5,362 B / `77450e98…caa5`; source archive unchanged; hardware bundle unchanged. **uiux33 is PUBLISHED 2026-12-20T04:52:46Z — release 489717150; tag/main `e0bb093`; build `432d63e`; 9 assets = 7 uploaded + 2 auto; CI green at `e0bb093`: uiux33 run 50583791989, main run 50583786489 (both success 2026-12-20T05:02Z); tag moved a6940f4→feac252→e0bb093 for tests-only Linux fixture LF/hash fixes (no app/artifact/hash change); device validation Task-120 PARTIAL — 21/23 play; 2 SomaFM 403; metadata fallback issue; fixed in uiux34 PUBLISHED 2026-12-20T05:33:52Z (release 489738077; tag/main `bf35d68`); uiux34 Task-124 PARTIAL (23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 ALL PASS); no open radio-mode acceptance item.** Docs: [docs/radio-mode.md](docs/radio-mode.md), [docs/radio-acceptance.md](docs/radio-acceptance.md), [docs/uiux33-release.md](docs/uiux33-release.md).


**uiux32 PUBLISHED 2026-12-20T02:46:43Z (2027-01-03; `Tern TV 2027.01.03`, uiux32, seq 32, min_seq 18, build id `tern-tv-beta-20270103-uiux32`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new third-party/licence/source obligations. 21 application source modules; **SPDX check OK — all 108 covered files carry SPDX-License-Identifier**; glyphs unchanged 974/974/6588; **664 tests, OK (22 skipped on Windows)** — full suite verified locally (uiux32 U7 bootstrap; `test_audit7_updates.py` 14 U7 tests OK). **U7 bootstrap fix:** `on_started()` snapshots matching `.selfupdate/update.json` to `APP_DIR/WHATS_NEW.json` when missing, before newer checks; uiux31+ stage-app copy remains; closes the old-updater gap found on uiux30→uiux31 (Task-106). **uiux31 device PARTIAL (Task-106): update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition; physical volume buttons user-confirmed working; state restored; uiux31 app/b.** **Final build commit `3d40dca`:** full **236 / 27,478,820 B / `12be0cc7…479e`**; lean **66 / 3,628,552 B / `4a28826a…85f4`**; update **922 B / `a66283c9…dc67`**; `SHA256SUMS` **5,071 B / `fb52c5b1…73e0`** (52 lines; 15 update lines ending `a66283c9`); sidecars 104 B (`7cf93c10…ef12` / `198d2136…add4`); `--verify`/`--verify-update-json` OK; 0 `docs/` entries; README 4,772 B + INSTALL 56 lines shipped; 9 assets = 7 uploaded + 2 auto (update last). **Published 2026-12-20T02:46:43Z (release 489650078; tag `uiux32` = `c6a4444`); anonymous latest/download URLs/hashes, SHA256SUMS, source HEAD and GitHub asset digests verified; CI green at `c6a4444`: uiux32 run 50572112174, main run 50572110147 (both success 2026-12-20T02:46Z); uiux31→uiux32 device validation (Task-110) ALL PASS — clean uiux31 app/b → uiux32 app/a; What's New 3 notes; app/a WHATS_NEW.json 922 B; **U7 bootstrap PASS** (delete + relaunch → log saved slot whats new for uiux32; recreated 922 B); **fake newer uiux33 update.json PASS** (About Y remains; Y → 更新内容 · uiux32 real notes); smoke PASS; state restored; physical volume buttons user-confirmed working; uiux31 historical PARTIAL (U7 fixed uiux32).** **uiux31 is previous published unchanged (hashes); uiux30 previous ALL PASS Task-97; radio deferred (`radio-stations.m3u` untracked); no new UIUX features.** See [docs/uiux32-release.md](docs/uiux32-release.md), [docs/audit7-remediation.md](docs/audit7-remediation.md), [docs/uiux31-release.md](docs/uiux31-release.md), [docs/selfupdate.md](docs/selfupdate.md).

**uiux31 PUBLISHED 2026-12-20T02:24:58Z (2027-01-02; `Tern TV 2027.01.02`, uiux31, seq 31, min_seq 18, final build commit `456f066`, build id `tern-tv-beta-20270102-uiux31`, bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new third-party/licence/source obligations. 21 application source modules; **SPDX check OK — all 108 covered files carry SPDX-License-Identifier**; glyphs unchanged 974/974/6588; **664 tests, OK (22 skipped)** (full suite verified locally). Final artifacts verified locally: full **236 payload files / 27,477,137 B / `aab2fba813faef574258097ddfb61d717bcdd097989a11b21b307f2626e77aff`**; lean **66 / 3,626,857 B / `e48bb297e1c003f4d274e49cbc75f5077cc2e23a3e60a82750d288ffeb950aec`**; update **940 B / `0b449a06ae2b81e5539faf7e9c93f176f0774fba1df80df5e47a3ab6b404ce6c`**; `SHA256SUMS` **4,780 B / `2af4781b098fb7b9df6720de23d8fe008f9648e9cb568b909d286db8dc982610`** (49 lines; 14 update lines ending `0b449a06`); sidecars 104 B each (`84207f86…bccb` / `9f06f77d…e150b`); `--verify` OK; 0 `docs/` entries; README 4,772 B + INSTALL 56 lines shipped. Content — AUDIT-7 U1–U7: U1 DOS386 goodbye visible (list then black wipe), U6 About footer parity, U2 staged bundle `.staged`→`.ready` only after app commit, U5 async old-bundle/legacy cleanup, U7 slot `WHATS_NEW.json` + fallback, U4 docs no longer shipped / short README/INSTALL / `--verify` caps, U3 user-facing notes style; old README/INSTALL archived in [docs/releases/README.md](docs/releases/README.md). New suites: `test_audit7_ui.py` 7, `test_audit7_updates.py` 14, `test_audit7_packaging.py` 9. **Published 2026-12-20T02:24:58Z (release 489638513; tag `uiux31` = `fa11c40`; CI green at `fa11c40`: uiux31 run 50570214282, main run 50570212054; both success 2026-12-20T02:24Z); anonymous latest/download URLs/hashes, SHA256SUMS, source HEAD and GitHub asset digests verified; uiux30→uiux31 device validation (Task-106) PARTIAL — update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on the old-updater transition (fixed in uiux32 (published, build 3d40dca)); physical volume buttons user-confirmed working; state restored; no full uiux31 device PASS; uiux30 previous published unchanged (device ALL PASS Task-97); radio deferred (`radio-stations.m3u` untracked); no new UIUX features beyond U1/U6.** See [docs/audit7-remediation.md](docs/audit7-remediation.md), [docs/uiux31-release.md](docs/uiux31-release.md), [docs/release-notes-style.md](docs/release-notes-style.md), [docs/selfupdate.md](docs/selfupdate.md).

**uiux30 PUBLISHED 2026-12-20T01:49:32Z (2027-01-01; `Tern TV 2027.01.01`, uiux30, seq 30, final build commit `b095fc1`, build id `tern-tv-beta-20270101-uiux30`; release 489620297; tag `uiux30` = `1a357c1`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK — all 105 covered files carry SPDX-License-Identifier**; glyphs **974/974/6588**; **628 tests, OK (18 skipped)** = 625 + 3. Content: About 系统 `播放器` row `mpv v0.42.0 (custom build)` from raw `mpv v0.42.0-UNKNOWN` (`mpv_label`; other versions unchanged); raw `播放器原始版本: mpv v0.42.0-UNKNOWN` kept in diagnostics; UNKNOWN explanation (pinned hbiyik/mpv commit `a803550bc99c8992e48b7f03d76baec3370ca54c` tarball build; not an error); 3 tests + year-bump test expectations. Final full 300 / 27,870,353 B / `36f717c9…2cab`; lean 130 / 4,020,021 B / `c43d5857…d311`; update 906 B / `1d99eab4…9525`; SHA256SUMS 4,489 B / `16cf7e05…e983`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `1a357c1` (uiux30 run 50566974775, main run 50566972485; both success 2026-12-20T01:49Z); **uiux30 device validation (Task-97, verification/uiux30-update-20261220/report.md) — PASS: fixed uiux29 updater worked end-to-end cleanly (uiux29 app/b → uiux30 app/a; available 4020021 → ready `新版本 uiux30 已就绪`; NO false error/new cmp; RIGHT+A → restart requested -> quit 75; app/a uiux30 seq30 b095fc1; started updated build uiux30 (notes) 19:54:05; normal 立即重启 exercised; trial/resume consumed; app.zip absent); What's New dialog `已更新到 Tern TV 2027.01.01 (uiux30)` both notes + marker + About Y → `更新内容 · uiux30` + second launch no auto notes; About 系统 `播放器 mpv v0.42.0 (custom build)` no UNKNOWN; diagnostics 19,894 B has custom label + raw `播放器原始版本: mpv v0.42.0-UNKNOWN`; watch/log/VOLUME smoke PASS; final state restored (app/a uiux30, app/b uiux29, base18). **uiux29 caveat resolved going forward; fixed updater validated end-to-end.** uiux29 is previous published unchanged (device PASS-with-caveat); uiux28 partial; uiux27 ALL PASS. **The fixed uiux29 updater worked end-to-end on uiux29→uiux30 (Task-97 PASS).** §5.2/§5.4 not requested/not implemented; §6 radio deferred; §5 otherwise §5.1/§5.3 + earlier UX-Z toast. **Live title note:** corrected manually to exact title; body updated from GITHUB description. See [docs/uiux30-release.md](docs/uiux30-release.md) / [docs/selfupdate.md](docs/selfupdate.md).

**uiux29 PUBLISHED 2026-12-20T01:12:30Z (2026-12-31; `Tern TV 2026.12.31`, uiux29, seq 29, final build commit `3a052e0`, build id `tern-tv-beta-20261231-uiux29`; release 489600798; tag `uiux29` = `8f5d383`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK — all 104 covered files carry SPDX-License-Identifier**; glyphs **974/974/6588**; **625 tests, OK (18 skipped)** = 622 + 3. Content: update staging false-error fix — hash stub compare (`deploy/selfupdate.sh`; no `cmp`) + stdout-OK parser (`src/selfupdate.lua`; stderr only error detail); 3 new tests. Final full 299 / 27,851,264 B / `faad6bc3…f248`; lean 129 / 4,000,941 B / `24395051…e8e4`; update 894 B / `9cf5a84b…ab66`; SHA256SUMS 4,198 B / `4a6598ee…c3f6`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `8f5d383` (uiux29 run 50563582236, main run 50563580257; both success 2026-12-20T01:12Z); **uiux29 device validation (Task-92, verification/uiux29-update-20261219/report.md) — PASS-with-caveat: staging/recovery PASS (uiux28 app/a → uiux29 app/b; old uiux28 updater still shows false `更新未完成` / cmp error; staging committed; recovery via reconstructed resume_once → started uiux29 notes); What's New/About Y/second-launch/watch/modern log/VOLUME keys smoke PASS; fixed updater files (selfupdate.sh a1408590…, selfupdate.lua 45474dc2… match uiux29 zip) + sandbox PASS (rc0 stdout OK 44 B, stderr 0 B, stub 05d8f52a→96e2a6a4, zip consumed); final state restored. Normal 立即重启 from old uiux28 updater not exercised; fixed updater validated by files + sandbox + tests; future updates fixed; no unqualified uiux29 device PASS.**; uiux28 is previous published unchanged (device partial: feature checks PASS; update-UI anomaly fixed here); uiux27 ALL PASS history unchanged. **Caveat:** uiux28→uiux29 is still staged by old uiux28 updater; false `更新未完成` may appear even though staging commits; next launch applies uiux29. §5.2/§5.4 not requested/not implemented; §6 radio deferred; §5 otherwise §5.1/§5.3 + earlier UX-Z toast. See [docs/uiux29-release.md](docs/uiux29-release.md) / [docs/selfupdate.md](docs/selfupdate.md).

**uiux28 PUBLISHED 2026-12-20T00:50:16Z (2026-12-30; `Tern TV 2026.12.30`, uiux28, seq 28, final build commit `82999e3`, build id `tern-tv-beta-20261230-uiux28`; release 489588807; tag `uiux28` = `7339e91`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK — all 103 covered files carry SPDX-License-Identifier**; glyphs **974/974/6588**; **622 tests, OK (18 skipped)** = 584 + 38 new. Content: modern log scroll fix; `VOLUME_UP`/`VOLUME_DOWN` hardware volume keys; §5.1 What's New; §5.3 7-day watch stats. Final full 298 / 27,835,753 B / `d82b74b5…708e`; lean 128 / 3,985,441 B / `84e2a9d0…b220`; update 919 B / `f8ab428d…3eaf`; SHA256SUMS 3,906 B / `5aa3527d…4a94`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `7339e91` (uiux28 run 50561520531, main run 50561517907; both success 2026-12-20T00:50Z); **uiux28 device validation (Task-88) partial: feature checks PASS; update-UI anomaly fixed in uiux29; no full uiux28 update PASS claimed**; uiux27 is previous published with device ALL PASS (Task-80); §5.2/§5.4 not requested/not implemented; §6 radio deferred; §5 otherwise §5.1/§5.3 + earlier UX-Z toast. See [docs/uiux28-release.md](docs/uiux28-release.md) / [docs/audit6-remediation.md](docs/audit6-remediation.md).

**uiux27 PUBLISHED 2026-12-19T22:18:06Z (2026-12-29; `Tern TV 2026.12.29`, uiux27, seq 27, final build commit `05fe3f8`, build id `tern-tv-beta-20261229-uiux27`; release 489497627; tag `uiux27` = `be0aa25`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; SPDX check OK all 100 covered files; glyphs **974/974/6588**. Content: T4/T5 boot migration for old-updater transitions (legacy `.selfupdate` zip/part cleanup; full-edition current `SOURCE-full.txt` → `SOURCE.txt` promotion after trial success); fixes uiux26 device T4/T5 FAIL (old uiux25 updater staging). **584 tests, OK (18 skipped)** = 576 + 8 migration tests. Final full 297 / 27,813,308 B / `9d2b108d…771a`; lean 127 / 3,963,003 B / `29954b0a…c065`; update 907 B / `18722f0d…1821`; SHA256SUMS 3,616 B / `d976f908…6545`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `be0aa25` (uiux27 run 50546897038, main run 50546895021; both success 2026-12-19T22:18Z); **uiux27 device validation (Task-80, verification/uiux27-update-20261219/report.md) — ALL PASS: update PASS (uiux25 app/a → uiux27 app/b seq27 `05fe3f8`; pre-uiux26 tree restored; toast; resume/trial consumed; no fallback; About app/b uiux27); **T4 PASS** (`.selfupdate` only last_check/progress/update.json; app.zip absent; no *.part/full.zip/gate3a-mpv.old/SOURCE-full.staged; `cleaned legacy update leftovers: 1`); **T5 PASS** (`app/b/SOURCE.txt` and `SOURCE-full.txt` = Build uiux27 Variant full; viewer uiux27 full; `promoted SOURCE-full.txt for tern-tv-beta-20261229-uiux27`; base SOURCE stays uiux18); **T1 mono PASS** (8,405 B dither at t+0.2 s vs 2,388 B black at t+0.6 s; natural c→all 2.04 s, SND=0 c+1.47; any-key +0.53 s → SND=0 c+0.75/all gone c+1.21); **T3 PASS** (`alice`/`S3cr3tPw`/`TOKEN9`=0; URLs `http://line.example.tv:8080/…/*.ts`; 节目源 10 before/after; diag deleted); **T7 PASS** (About/viewer 90→95→90 stay; B closes); **UX-W PASS** (badge fits); **UX-Z PASS** (copy; fresh quit `最后：笑傲江湖`); final state five hashes OK; watch 174 s; settings mono/vol90/retro/both/sleep0; ES active brightness 204; no processes; uiux27 app/b, app/a uiux25, base uiux18; `.selfupdate` 907 B `18722f0d`; no app.zip; SOURCE uiux27 full.**; uiux26 is previous published (device partial: T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL — fixed here); §6 radio deferred; §5 not implemented except UX-Z toast. See [docs/uiux27-release.md](docs/uiux27-release.md) / [docs/audit6-remediation.md](docs/audit6-remediation.md).

**uiux26 PUBLISHED 2026-12-19T21:53:49Z (2026-12-28; `Tern TV 2026.12.28`, uiux26, seq 26, final build commit `3d95d9a`, build id `tern-tv-beta-20261228-uiux26`; release 489481455; tag `uiux26` = `0af5f3c`):** no new third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK — all 100 covered files carry SPDX-License-Identifier**; glyphs **974/974/6588** unchanged. AUDIT-6 remediation T1–T7/UX-W–Z/hygiene; T5 adds `SOURCE-full.txt` (GPL source-availability text for the full variant) to both zips and syncs the full-edition slot's `SOURCE.txt`. 576 tests, OK (18 skipped); full 296 / 27,796,979 B / `7f4bd6ab…a23b`; lean 126 / 3,946,669 B / `c1fabb59…bc51`; update 986 B / `1f06b3c7…5009`; SHA256SUMS 3,325 B / `64652d9a…ef41`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `0af5f3c` (uiux26 run 50544459491, main run 50544457082; both success 2026-12-19T21:53Z). **Rebuild history:** initial 82db13e build failed Linux CI on T5; fixed `ef43812`; rebuilt from snapshot `3d95d9a`; old release 489476167 removed. **uiux26 device validation (Task-75) is partial:** update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4 cleanup FAIL (app.zip remains; old uiux25 updater) and T5 SOURCE FAIL (SOURCE.txt old uiux18; SOURCE-full.txt correct) — both fixed in uiux27 boot migration; no full uiux26 device PASS claimed. **§6 radio deferred — no radio source or `radio-stations.m3u` in the build; §5 not implemented except UX-Z toast.** uiux25 is the previous published release. See [docs/uiux26-release.md](docs/uiux26-release.md) / [docs/audit6-remediation.md](docs/audit6-remediation.md).

**uiux26 rebuild history:** initial 82db13e build failed Linux CI on T5; fixed `ef43812`; rebuilt from snapshot `3d95d9a`; old release 489476167 removed; final tag/main `0af5f3c` 21:53:49Z; CI green at `0af5f3c` (uiux26 run 50544459491, main run 50544457082; both success 2026-12-19T21:53Z); `ef43812` run 50544074550 success. Device validation partial (Task-75): update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL — fixed in uiux27 boot migration; no full uiux26 device PASS.

**uiux25 PUBLISHED 2026-12-19T18:46:04Z (2026-12-27; `Tern TV 2026.12.27`, uiux25, seq 25, final build commit `e52555f`, build id `tern-tv-beta-20261227-uiux25`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules, SPDX **96 covered / 74 public** and glyphs **974/974/6588** unchanged. Content: quit-sound skip-abort fix only (non-detached; `on_done`/`g.sound_done`; goodbye waits at `GOODBYE_MS` cap +600 ms; any-key/error abort kills the child) + tests/docs and uiux24 device-record correction. 510 tests OK (13 skipped); `test_uiux21_boot.py` 19 OK; full 293 payload files / 27,770,398 B / `87f98f36…bf10`; lean 123 / 3,919,989 B / `68572097…f99a`; `tern-update.json` 897 B / `13590e5f…1302`; `SHA256SUMS` 3,034 B / `e0c4fe11…698d`; `--verify`/`--verify-update-json` OK. No uiux25 release/tag/published URL/CI/device claim yet; uiux24 is the previous published release. **uiux24 device record corrected (Task-61): update PASS; natural tail PASS; any-key skip FAIL — known defect in PUBLISHED uiux24, fixed in uiux25; old uiux23 natural also full; Task-54 cut/skip claims wrong.** See [README What changed in uiux25](README.md) / [docs/uiux25-release.md](docs/uiux25-release.md) / [docs/uiux24-release.md](docs/uiux24-release.md).

**uiux24 PUBLISHED 2026-12-19T18:27:25Z (2026-12-26; `Tern TV 2026.12.26`, uiux24, seq 24, final build commit `3802f6c`, build id `tern-tv-beta-20261226-uiux24`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules, SPDX **96 covered / 74 public** and glyphs **974/974/6588** unchanged. Content is only the quit-sound natural-tail fix `605ff98` (now in uiux24 published; not in uiux23 published artifacts) plus version/docs. 510 tests OK (13 skipped); final full 292 payload files / 27,758,484 B / `7edb03c1…97cf`, lean 122 / 3,908,064 B / `41fba23b…e7d8`, `tern-update.json` 867 B / `9caa27ef…0585`, `SHA256SUMS` 2,743 B / `53666e41…6c2c`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `6f02ff9` (uiux24 run 50523578190, main run 50523576530; both success 2026-12-19T18:27Z). **uiux24 device record corrected (Task-61): update PASS; natural tail PASS; any-key skip FAIL (known defect, fixed in uiux25 PUBLISHED 2026-12-19T18:46:04Z); old uiux23 natural also full; Task-54 cut/skip claims wrong.** uiux23 is the previous published release. See [README What changed in uiux24](README.md) / [docs/uiux24-release.md](docs/uiux24-release.md) / [docs/uiux23-hardening.md](docs/uiux23-hardening.md).

**uiux23 PUBLISHED 2026-12-19T17:06:27Z (2026-12-25; `Tern TV 2026.12.25`, uiux23, seq 23, final build commit `45d7970`, build id `tern-tv-beta-20261225-uiux23`):** no new third-party component, runtime licence text, hardware bundle or source archive; the two fixes are own code (`src/bootinfo.lua` per-node `type=Battery` read; `src/about.lua` SOURCE runtime fallback to `HOME/SOURCE.txt`). 21 application source modules, SPDX **96 covered / 74 public** and glyphs **974/974/6588** unchanged. 510 tests OK (13 skipped); final full 290 payload files / 27,737,640 B / `43161e49…8220`, lean 120 / 3,887,230 B / `58aad802…f7d7`, `tern-update.json` 897 B / `51b1eba6…15bf`, `SHA256SUMS` 2,452 B / `916b215c…a293`; `--verify`/`--verify-update-json` OK. **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `8f28200` (uiux23 run 50515080450, main run 50515078438; both success 2026-12-19T17:06Z). **uiux23 device validation PASS (2026-12-19): real uiux22→uiux23 update PASS; battery/SOURCE fixes PASS; all spot regressions PASS.** uiux22 is the previous published release. uiux22 device validation: update PASS; 6 PASS / 2 FAIL (battery row missing; SOURCE `Variant: lean`), both fixed and verified in uiux23 device PASS. See [README What changed in uiux23](README.md) / [CHANGELOG.md](CHANGELOG.md).

**uiux22 PUBLISHED 2026-12-19T16:47:05Z (2026-12-24; version 2026.12.24, uiux22, seq 22, build id `tern-tv-beta-20261224-uiux22`, final build commit `b5d5eeb`; release 489262205; tag `uiux22` = `84237a0`):** no new third-party component, runtime licence text, hardware bundle or source archive; 21 application source modules, SPDX **96 covered / 74 public** and glyph atlases **974/974/6588** unchanged. `launch-about-mute/` reference mockups/prototypes are committed (48 files, README + SPDX headers, relative paths; reference only and **not shipped**); `LAUNCH-ABOUT-MUTE.md` is committed at repo root. 510 tests OK (13 skipped); final full 289 payload files / 27,726,062 B / `e83445ad…5b11`, lean 119 / 3,875,652 B / `384aa409…1834`, `tern-update.json` 990 B / `3df7e05e…4ad5`, `SHA256SUMS` 2,161 B / `765c83ad…b349`; `--verify`/`--verify-update-json` OK. **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `84237a0` (uiux22 run 50513069458, main run 50513068558; both success 2026-12-19T16:47Z). The uiux21→uiux22 device validation (2026-12-19): update PASS; defect fixes 6 PASS / 2 FAIL (battery row missing; SOURCE still Variant: lean) — both fixed and verified in uiux23 device PASS.** uiux21 is the previous published release. The 8 uiux21 device defects are fixed in uiux22; see [README What changed in uiux22](README.md) / [CHANGELOG.md](CHANGELOG.md).

**Status for the uiux16 build (2026-12-18).** The Ubuntu 22.04-arm licence-material workflow completed after the Launchpad exact-source fallback. The bundle now at `github-build/artifact-gate3a/gate3a-mpv/` includes `licenses/runtime/`: `LIBRARIES.tsv` (78 libraries: 65 packaged across 63 packages, 13 built-from-source, **0 `MISSING`**) and 63 `<package>.copyright` files. The full zip contains them; `tools/build_release.py --verify` now requires the TSV, rejects any `MISSING` row, and requires a `.copyright` for every packaged package. The companion `release/tern-tv-beta-20261218-uiux16-source.tar` (281,842,225 B, sha256 `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2`) contains the pinned upstream archives, both patches, the build scripts + workflow, `LICENSE`, `SOURCES.txt`, `SHA256SUMS`, and `ubuntu-sources/` (including the exact gcc-12 12.3.0-1ubuntu1~22.04.4 sources via Launchpad). `SOURCE.txt` in the zips is filled with the GitHub latest-release URL for that archive, its sha256 and the GitHub issues URL as contact. **Published:** the source archive, both zips, `SHA256SUMS` and the two zip `.sha256` sidecars are uploaded to the [uiux16 GitHub release](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux16) (6 uploaded assets plus GitHub's 2 auto-generated source archives), and the anonymous latest-release URL resolves. The released assets are unchanged by post-release documentation edits; `github-build/` is not in the public tree. **uiux17 (2026-12-19; PUBLISHED 2026-12-19T05:04:30Z):** the hardware bundle and third-party sources are unchanged; the identical source archive bytes keep the original uiux16 filename `tern-tv-beta-20261218-uiux16-source.tar` (sha256 0fee7eee…30a3d2) and are attached to the uiux17 release as well as uiux16, so the `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar` URL referenced by both uiux16 and uiux17 zips resolves (anonymous HTTP 200; HEAD length 281,842,225 B). The uiux17 release is live (not draft/prerelease; latest) with 8 assets = 6 uploaded + 2 auto source archives; anonymous latest/download URLs were verified HTTP 200 and full/lean SHA-256 matched; GitHub Actions `Tests` is green at `1ed726e` (runs 50446746355 and 50446744970). **uiux18 (2026-12-20; PUBLISHED 2026-12-19T06:05:56Z):** no third-party component, runtime licence text or hardware-bundle change — the identical uiux16 source archive (`tern-tv-beta-20261218-uiux16-source.tar`, sha256 0fee7eee…30a3d2) is reused under its old filename and is attached to the uiux18 release too (no new-named source tar/sidecar), so the shared `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar` URL keeps resolving (anonymous HEAD 200, length 281,842,225 B). The new own-code files shipped by uiux18 — the stub `ports_scripts/tern-tv.sh`, `ports/tern-tv/run.sh`, `ports/tern-tv/selfupdate.sh` and generated `ports/tern-tv/VERSION` — are GPL-3.0-or-later under the same `ports/tern-tv/LICENSE` and are listed in `SOURCE.txt`; no licence text or third-party inventory changes. Final uiux18 artifacts are built and verified: full 274 payload files / 27,632,145 B / sha256 `80b058a29a458766410ffaf4bfe39c944927ad3d6fad9d3e7b3dec990df4b12a`; lean 104 payload files / 3,781,777 B / sha256 `efa978ad017aa18b813d6c9385863c6bfb2cc3f466bff64c12133a88216430bf`; `tern-update.json` 942 B / sha256 `1b16e6386196cbf0aa313193a3932695410421c0d31850b9ea91172f48b52607`; the release is **published 2026-12-19T06:05:56Z** as the latest release (not a draft or prerelease; 9 assets = 7 uploaded + 2 auto-generated source archives). Anonymous `releases/latest/download/…` URLs for full, lean and `tern-update.json` returned HTTP 200 with matching SHA-256; `SHA256SUMS` 200; GitHub asset digests and update JSON build/seq/label/bundle match. GitHub Actions `Tests` is green at `2dabf4e`: `uiux18` branch run [50452368192](https://github.com/liu-yihong/Tern-TV/actions/runs/50452368192) and `main` run [50452366967](https://github.com/liu-yihong/Tern-TV/actions/runs/50452366967) (both success, 2026-12-19T06:05Z). The publication/docs commit `90116ba` is green on `main`: Tests run [50452923994](https://github.com/liu-yihong/Tern-TV/actions/runs/50452923994) (Python 3.11 and 3.13, 2026-12-19T06:12Z; no separate `uiux18`-branch run at 90116ba is claimed). The final full zip was installed on the NGP45HT and passed the real latest auto/manual check (candidate §12/sandbox evidence retained). These task-22 docs edits are a further follow-up commit; no CI run for them is claimed. **uiux19 (2026-12-21; PUBLISHED 2026-12-19T06:47:46Z; tag `uiux19` = `8391504`; build commit `8dca68c`):** no third-party component, runtime licence text or hardware-bundle change — the hardware bundle is unchanged and the identical old-name uiux16 source archive is reused; the uiux18 own-code list is unchanged (no new source files for the About-only fix). `Config.APP_VERSION=2026.12.21`, `APP_BUILD=uiux19`, `APP_SEQ=19`, `min_seq=18`; final build `tern-tv-beta-20261221-uiux19` (commit `8dca68c`) is verified: full **275 payload files, 27,645,858 B, sha256 `133aab975042da7e594aa9bdbd289e3058e3bd8f4c75951167a8db9c98644125`**; lean **105 payload files, 3,795,478 B, sha256 `d30f6e787ca61d822b3de3be6913c2fae4232ea9c2468dbd96231c9c83210d54`**; `tern-update.json` **914 B, sha256 `33b75f5cec28f5e180bc7d9eb38a0f081c2d6a7fd120c045f3eb3a4a4f0e6c09`** (`--verify`/`--verify-update-json` OK). It is published as the latest release (9 assets = 7 uploaded + 2 auto; anonymous latest/download URLs/hashes, `SHA256SUMS` 1,288 B / sha256 `0e058987…5f53`, and GitHub asset digests verified; GitHub Actions `Tests` green at `8391504`: `uiux19` branch run 50456262144, `main` run 50456260150, both success 2026-12-19T06:47Z). uiux18's published record above is history. **Real uiux18→uiux19 device rehearsal (NGP45HT): CORE UPDATE PASS (download/stage/立即重启/About A in place, hwdec stayed on, state restored), but the post-update toast/auto-resume was dropped** because uiux18 `restart_now` wrote `resume_once` with the old full build id while uiux19 accepted only its own id; **fixed in uiux20** (`on_started` honors a previous-build marker only when a matching `app/trial` was removed; stray old markers still ignored) and **verified fixed by the real uiux19→uiux20 device update: PASS** (old `resume_once` accepted, toast `已更新到 Tern TV 2026.12.22 (uiux20)` captured, About `app/b · uiux20` + A latest in place, state restored; evidence `verification/uiux20-update-20261219/report.md`). Finding evidence: `verification/uiux19-update-20261219/report.md` (git-ignored). These post-release docs edits are a follow-up commit; no CI run for them is claimed. **uiux20 (2026-12-22; PUBLISHED 2026-12-19T07:09:38Z; tag `uiux20` = `a52f332`; build commit `458fc35`):** no third-party component, runtime licence text, hardware-bundle or source-archive change — the hardware bundle is unchanged and the identical old-name uiux16 source archive is reused; the uiux18 own-code list is unchanged (the fix edits existing `src/selfupdate.lua`, no new source file). `Config.APP_VERSION=2026.12.22`, `APP_BUILD=uiux20`, `APP_SEQ=20`, `min_seq=18`; final build `tern-tv-beta-20261222-uiux20` (commit `458fc35`) is verified: full **276 payload files, 27,658,679 B, sha256 `f20673021a38a9080374dc9adb18d5d88395e2e77e85b3ef5b2f05bdcdddf546`**; lean **106 payload files, 3,808,290 B, sha256 `d189bfc0741ffdf67307930083a4a8b8ba9b395ac893a26588403abe8efad19a`**; `tern-update.json` **965 B, sha256 `091dd0c65b4e724c3eb424de290e7f2dc7e9b01a48d0e2a9922ca530fdbec6fa`** (`--verify`/`--verify-update-json` OK); `SHA256SUMS` 1,579 B / sha256 `c3e3643da6fd530aae50a287409416731883b8418a3f1acee2aeeaf08391ac1c`. It is published as the latest release (9 assets = 7 uploaded + 2 auto; anonymous latest/download URLs/hashes, `SHA256SUMS` 1,579 B / sha256 `c3e3643d…ac1c`, and GitHub asset digests verified; GitHub Actions `Tests` green at `a52f332`: `uiux20` branch run 50458217284, `main` run 50458215192, both success 2026-12-19T07:09Z). uiux19's published record above is history; **real uiux19→uiux20 device update: PASS** (cross-version resume/toast fix + About fix verified; evidence `verification/uiux20-update-20261219/report.md`, git-ignored). These post-release docs edits are a follow-up commit; no CI run for them is claimed. **uiux21 (2026-12-23; PUBLISHED 2026-12-19T08:18:01Z; release 488903738; tag `uiux21` = `a9a75e6`; build commit `37dde08`):** no new third-party component, runtime licence text, hardware-bundle or source-archive change — the unchanged bundle (`bundle_id e02791f8e6bf`) and identical old-name uiux16 source archive are reused. uiux21 adds 11 own-code modules (`about`, `bootanim`, `bootconfig`, `bootinfo`, `bootmodern`, `bootseq`, `bootsound`, `credits`, `qr_repo`, `quit`, `volume`) and the dev/build-only generator `tools/gen_about_data.py`; `src/qr_repo.lua` (segno 1.6.6, BSD-3, QR data only) and `src/credits.lua` (generated from this file + `LIBRARIES.tsv`) are generated own data and carry GPL-3.0-or-later SPDX. segno is **not shipped**; only the generated QR matrix is included. The three glyph atlases were regenerated for the new UI strings (**974/974/6588**, SIL OFL 1.1/Apache as before). SPDX: **96 covered / 74 public**. `LAUNCH-ABOUT-MUTE.md` is the design guide (at repo root); `launch-about-mute/` mockups are committed reference assets and are not shipped. Final artifacts: full 289 payload files / 27,715,864 B / `f51534df…0781`; lean 119 / 3,865,459 B / `b0676573…ff9b`; `tern-update.json` 1,011 B / `98519f17…c6ef`; `SHA256SUMS` 1,870 B / `8302e5a2…84c7`; `--verify`/`--verify-update-json` OK; anonymous latest/download URLs/hashes, source HEAD and GitHub asset digests verified; GitHub Actions `Tests` green at `a9a75e6` (uiux21 run 50464412263, main run 50464409817; both success 2026-12-19T08:18Z). **Real uiux20 (app/b) → uiux21 (app/a) update PASS + feature smoke PASS (2026-12-19); known open defects are recorded in `docs/uiux21-release.md` — not claimed fully polished.** uiux20 is the previous published release. Rebuild history: first build commit `28683bc` / tag `b52a8ae` had empty `src/volume.lua`; Linux CI failed, old release deleted before any device install; fixed `37dde08`, rebuilt `a9a75e6`.

What the package fixes in this tree: the vendor gptokeyb binary is no longer shipped (§1), Tern TV's own code has a licence (§0), the GPL-2.0 text no longer depends on the hardware bundle (it is in `assets/licenses/`), and the copied Ubuntu runtime libraries now carry their Debian copyright texts and exact source packages. Note that the mpv build already passes `-Dx11=disabled -Dwayland=disabled -Dpulse=disabled` yet the ldd closure still contains X11/xcb, Wayland and PulseAudio libraries; trimming the closure is a separate optimisation, not something this licence package does.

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
- **Tern TV's own files in `src/`:** the Lua UI, launcher, updater, build
  scripts and docs are Tern TV's own files under GPL-3.0-or-later (§0);
  `src/pinyin_data.lua` is generated pinyin data from pypinyin (MIT, see §4),
  and `src/glyphs_*.lua` are rendered glyph atlases from the OFL fonts (§3).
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
- **AUDIT-5 licence package (2026-12-18, applied on top of uiux15):**
  Tern TV's own code is now licensed GPL-3.0-or-later with `LICENSE` at the
  root and SPDX headers added by `tools/add_spdx_headers.py`; the modified
  vendor gptokeyb is no longer shipped (option A, §1); `assets/licenses/`
  gains `GPL-2.0.txt`; the runtime-library licence collector, its workflow
  wiring, the source-archive helper and the `SOURCE.txt` template are added
  (§2.4, §2.6). The runtime texts and source archive for the uiux16
  `gate3a-mpv` artifact were generated by the workflow on 2026-12-18 — see §2.6
  and `docs/licensing.md`.
