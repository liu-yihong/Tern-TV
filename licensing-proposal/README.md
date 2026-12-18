# Tern TV — licence package you can adopt

> **Adoption status (2026-12-18, AUDIT-5 pass): adopted, option A for gptokeyb.**
> The canonical implementation now lives in the repository: `LICENSE`
> (GPL-3.0-or-later), `THIRD_PARTY.md` §0/§1/§2.4/§2.6, `assets/licenses/GPL-2.0.txt`,
> `assets/SOURCE.txt`, `github-build/scripts/collect_runtime_licenses.sh`,
> `github-build/scripts/make_source_archive.sh`, the
> `gate3a_make_bundle.sh --collect-licenses` wiring in
> `github-build/.github/workflows/gate1b-mpv.yml`, and
> `tools/add_spdx_headers.py`. **Adoption status and what is still outstanding**
> (runtime licence texts and the source archive are generated on the Ubuntu build
> runner and were not generated for the existing `gate3a-mpv` artifact yet; SPDX
> headers and `SOURCE.txt` placeholders still have to be applied/filled) are
> documented in [`docs/licensing.md`](../docs/licensing.md). This folder is kept
> as the proposal of record; the copies of `collect_runtime_licenses.sh` and
> `SOURCE.txt` here are the originals, superseded by the repository paths above.

This closes AUDIT-5 **S4** (and the older R4 / P10 / N16). It is based on your `THIRD_PARTY.md` as of `c8b5e2f` and the uiux15 zip. It is a practical compliance plan, **not legal advice**.

## What is still open

| # | Gap (from `THIRD_PARTY.md` §1 and §2.6) | Why it matters |
|---|---|---|
| 1 | `bin/gptokeyb` is the **vendor firmware binary** with your 4-byte patch, and the vendor's source (with its `ArcadeExit` handler) isn't public | It is GPL-2.0-or-later. Anyone you give it to is entitled to its corresponding source, which you can't supply |
| 2 | `gate3a-mpv/lib/` holds **78 libraries**; 65 of them are copied from the Ubuntu build host (the other 13 are built from source), without their licence texts | Most of their licences (MIT, BSD, zlib, LGPL, Apache…) require the notice to travel with the binary |
| 3 | GPL/LGPL binaries (mpv, FFmpeg, gptokeyb, LGPL libraries) are shipped with pins and patches, but **no source and no written offer** | GPL-2.0 expects the source to accompany the binary, or a written offer for it |
| 4 | **Tern TV's own code has no licence** | Without one, nobody else may legally copy or modify it, even though the source is in the zip |

## Adopt this

### 1. gptokeyb: stop shipping the vendor binary

**Why it has to go.** `bin/gptokeyb` is the firmware's binary with your 4-byte patch. It is GPL-2.0-or-later, so recipients are entitled to its source. That source includes the vendor's `ArcadeExit` handler, which isn't public, so you can't supply it. Whatever you ship instead, `THIRD_PARTY.md` has to describe it exactly: the source you point to must build the binary you ship. A byte-identical rebuild of the vendor binary from public code isn't possible, because the vendor code isn't in it.

**Step 1 — Check PortMaster's gptokeyb on the handheld** (over SSH, about 15 minutes, nothing installed):

| # | Check | Command or action | Pass |
|---|---|---|---|
| 1 | It is installed | `ls -l /roms/ports/PortMaster/gptokeyb* /storage/roms/ports/PortMaster/gptokeyb*`; `cat …/PortMaster/control.txt` (where ports get `$GPTOKEYB`) | A `gptokeyb` (and maybe `gptokeyb2`) exists |
| 2 | It runs on this firmware | `file gptokeyb` → aarch64; `ldd gptokeyb` → no "not found" (needs SDL2; gptokeyb2 also needs libevdev) | All libraries resolve |
| 3 | Switchable test | Temporarily change one launcher line to `GPK_BIN="${TERN_GPTOKEYB:-$GAMEDIR/bin/gptokeyb}"`, then launch with `TERN_GPTOKEYB=/roms/ports/PortMaster/gptokeyb` | `launcher.log` shows `gptokeyb_bin=…/PortMaster/gptokeyb` |
| 4 | Every mapping in `tern.gptk` | A, B, X, Y, L1, R1, L2, R2, START, SELECT, D-pad tap and **hold-repeat**, both sticks (list moves; in playback the sticks do nothing) | Same behaviour as today |
| 5 | **The old crash** | Press BACK/M-Fn (button 17) alone, then hold it, in the list and in playback | No `gptokeyb exited rc=139` in the log |
| 6 | Kill switch | You export `HOTKEY=guide`. Press SELECT+START and BACK+START during playback | mpv is **not** killed |
| 7 | Short soak | Ten minutes of normal use | No `gptokeyb exited` lines |

**Step 2 — Decide by the result:**

| Result | Do this | What you ship | What `THIRD_PARTY.md` says |
|---|---|---|---|
| All seven pass | **A. Use PortMaster's gptokeyb as is** | Nothing | §1 "not shipped" (text below) |
| PortMaster isn't installed on some target devices, but its gptokeyb passes where it is | **B. Build it yourself, unmodified** | Your build of `PortsMaster/gptokeyb` at a pinned commit, from your GitHub Actions workflow | "Built from … at commit X, unmodified", with its source in the source archive |
| A check fails on something small (for example button 17, or a NULL setting) | **B′. Patch PortMaster's source** | Your build with a small, real source patch (for example ignore button 17, or check the value before using it) | "Built from … at commit X with `gptokeyb-tern.patch`", with the patch and source in the archive. This is then a genuinely modified PortMaster gptokeyb |
| gptokeyb fails in ways that aren't small | Try **gptokeyb2** (it describes itself as backwards-compatible), then A or B | As above | As above |
| Nothing works | **C.** Keep the patched vendor binary on your own device only | Not in public zips | — |

The launcher's search order then becomes: PortMaster's copy → your bundled build (B/B′) → firmware `/usr/bin/gptokeyb`, with a log warning that BACK may crash it.

Launcher change for A, falling back to B/B′ (replacing the `GPK_BIN=` lines in `deploy/tern-tv.sh`):

```sh
GPK_BIN=""
for c in "/roms/ports/PortMaster/gptokeyb" "/storage/roms/ports/PortMaster/gptokeyb" \
         "$GAMEDIR/bin/gptokeyb"; do
    if [ -x "$c" ]; then GPK_BIN="$c"; break; fi
done
# Last resort: firmware binary (known to crash on BACK/M-Fn; logged).
if [ -z "$GPK_BIN" ] && [ -x /usr/bin/gptokeyb ]; then
    GPK_BIN=/usr/bin/gptokeyb
    echo "$(date '+%m-%d %H:%M:%S') WARN: using firmware gptokeyb (BACK may crash it)" >> "$LOGFILE"
fi
```

Ready-to-paste `THIRD_PARTY.md` §1 for **option A**:

> ## 1. gptokeyb — not shipped
> Tern TV does not include gptokeyb. The launcher uses PortMaster's gptokeyb (`/roms/ports/PortMaster/gptokeyb`), which PortMaster installs and distributes under its own licence (GPL; source: https://github.com/PortsMaster/gptokeyb). If PortMaster is not installed, the launcher falls back to the firmware's `/usr/bin/gptokeyb`. Tern TV only ships its mapping file `tern.gptk`, which is Tern TV's own file.

For **option B / B′**, keep the current table and replace "Source availability" with:

> **Source:** built from https://github.com/PortsMaster/gptokeyb at commit `<pin>` by `github-build/scripts/build_gptokeyb.sh` (unmodified; for B′: with `gptokeyb-tern.patch`, which is also in the archive). The source tarball (`gptokeyb-<pin>.tar.gz`, sha256 `<…>`) is in the release's source archive (see `SOURCE.txt`). Licence: GPL-2.0-or-later, `ports/tern-tv/licenses/GPL-2.0.txt`.

### 2. Runtime libraries: generate the texts at build time

Add one step to the hardware-bundle workflow, right after `gate3a_make_bundle.sh` and before `SHA256SUMS` is written:

```sh
bash github-build/scripts/collect_runtime_licenses.sh "$OUT/gate3a-mpv" --sources "$OUT/runtime-src"
```

`collect_runtime_licenses.sh` (in this folder) does the following:
- For each file in `gate3a-mpv/lib/`, it finds the owning Ubuntu package, copies its `/usr/share/doc/<pkg>/copyright` into `gate3a-mpv/licenses/runtime/` and writes `LIBRARIES.tsv` (file, package, version, source package, first `License:` field, whether the bundled copy matches the host copy).
- Files no package owns (FFmpeg, mpv, MPP, RGA, libplacebo, libdrm, libdisplay-info, LuaJIT) are listed as `built-from-source`, still covered by §2.
- `--sources` also downloads each library's exact Ubuntu source package for the source archive (section 3).
- It exits non-zero if any library is unresolved or has no copyright file, so the build can fail instead of shipping without texts.

**Tested** on Ubuntu 24.04 (x86_64) with 15 host libraries plus one stand-in for a built-from-source library. All resolved, including a library behind a dpkg diversion (`libfreetype.so.6`), and the run finished with 0 problems. **Not tested:** the 22.04 aarch64 runner and `--sources`, which needs `deb-src` lines. Run it once there and check that it exits 0.

**Optional, but it shrinks the problem:** many of those 65 libraries come in only because mpv was built with X11, Wayland and PulseAudio support. Your device uses KMSDRM, SDL and ALSA. That pulls in the whole X11/xcb family, `libwayland-*`, `libdecor`, `libpulse*`, and through PulseAudio also `libsndfile`, `libFLAC`, `libvorbis*`, `libopus`, `libsystemd`, `libdbus`, `libapparmor`, `libgcrypt`, … Building mpv with `-Dx11=disabled -Dwayland=disabled -Dpulse=disabled` should drop a large part of the closure. That means fewer files, a smaller full zip and fewer licences. Confirm with `ldd` before and after.

Ready-to-paste replacement for `THIRD_PARTY.md` §2.6:

> ### 2.6 Libraries copied from the build host
> Every library in `gate3a-mpv/lib/` that comes from an Ubuntu 22.04 package is listed in `gate3a-mpv/licenses/runtime/LIBRARIES.tsv` with its package, version and source package, and its Debian copyright file (licence texts and notices) is shipped as `gate3a-mpv/licenses/runtime/<package>.copyright`. The exact Ubuntu source packages are in the release's source archive (see `SOURCE.txt`). Libraries built from source by the gate scripts are covered by §2.1–2.5.

### 3. Source archive and `SOURCE.txt`

With every **full** release, publish `tern-tv-<build>-source.tar` next to the zip, in the same place you host the zip. It should contain:

- the upstream source tarballs at the pinned commits, as your build scripts already download them, plus their sha256;
- your two patches, the build scripts and the workflow (`github-build/scripts/`, `.github/workflows/gate1b-mpv.yml`);
- the Ubuntu source packages fetched by `collect_runtime_licenses.sh --sources`;
- gptokeyb's source, if you chose option B.

Ship `SOURCE.txt` (template in this folder) in both zips at `ports/tern-tv/SOURCE.txt`, with the placeholders filled in at build time. It points to the archive and adds a three-year written offer as a fallback. Publishing the source next to the binary, with a fallback offer, covers both GPL-2.0 components (mpv, gptokeyb) and the GPL-3.0 FFmpeg build.

**Lean variant:** with gptokeyb option A it ships no third-party GPL binaries at all. Its `SOURCE.txt` then just points to the Tern TV repository at the release tag (Tern TV's own GPL-3.0 code is already in the zip as readable Lua); no separate source archive is needed.

### 4. Licence for Tern TV itself: GPL-3.0-or-later (chosen)

Tern TV's own code is licensed **GPL-3.0-or-later**. Anyone may use, change and share it. Anyone who distributes a changed version, including a handheld vendor preinstalling it in firmware, must publish that version's source under the same licence.

Not everything in the repository is "your code", so the licence applies by part:

| Part | Files | Licence |
|---|---|---|
| **Your code** | `src/*.lua` (except the two files in the next row), `deploy/*`, `tools/*`, `tests/*` | **GPL-3.0-or-later** |
| **Data derived from third-party work** | `src/glyphs_*.lua` (rendered from Unifont and Fusion Pixel), `src/pinyin_data.lua` (from pypinyin) | Kept under their source licences: **OFL-1.1** for the glyph atlases, **MIT** for `pinyin_data.lua` (keep pypinyin's notice). Both can be shipped alongside GPL-3.0 code. Check whether either font declares a Reserved Font Name, which a modified copy may not use |
| **Art and docs** | mascot sprites and icons, `docs/`, `README` | A separate choice, for example **CC BY 4.0**. The name "Tern TV" and the logo can stay reserved as your brand |

**Compatibility.** Nothing Tern TV ships conflicts with this choice:

| Component | Its licence | With Tern TV under GPL-3.0-or-later |
|---|---|---|
| mpv (runs the Lua UI) | GPL-2.0-or-later | Compatible; "or later" allows GPLv3 |
| FFmpeg-rockchip build | GPL-3.0 | Same licence |
| gptokeyb (if shipped, option B/B′) | GPL-2.0-or-later | Compatible; it is a separate program anyway |
| MPP, RGA, libplacebo, libdrm, LuaJIT, Ubuntu libraries | various permissive and LGPL | Compatible |
| Fonts | OFL-1.1, Apache-2.0 | Shipped alongside; unaffected |

**Files to add:**

1. `LICENSE` at the repository root: the unmodified GPL-3.0 text from <https://www.gnu.org/licenses/gpl-3.0.txt>. Copy it into the zip as `ports/tern-tv/LICENSE`.
2. A notice at the top of each file you own. For Lua:
   ```lua
   -- Tern TV — live TV for retro handhelds
   -- Copyright (C) 2026 <your name or handle>
   -- SPDX-License-Identifier: GPL-3.0-or-later
   ```
   Use `#` for shell and Python. `make_glyphs_atlases.py` should write `-- SPDX-License-Identifier: OFL-1.1` and the font's name and copyright into each generated `glyphs_*.lua`.
3. A "Licence" section in `README` and in `THIRD_PARTY.md` §0:
   > Tern TV is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY. See `LICENSE`. Glyph atlases: SIL OFL 1.1; pinyin data: MIT; third-party components: see below.
   >
   > 中文：Tern TV 以 GNU GPL 第 3 版或更高版本授权发布。字形数据遵循 SIL OFL 1.1，拼音数据遵循 MIT，第三方组件见下文。
4. In the source archive (§3), Tern TV's own source is now also covered. Because the zip ships the Lua files as readable source, publishing the repository at the tagged commit is enough for Tern TV itself.

**What this means for you in practice:** you keep full rights to your own code and may also release it under other terms later. Contributors' changes come in under GPL-3.0-or-later unless you ask them to agree to something else, so decide now if you want a simple contributor note (for example "contributions are accepted under the project licence").

### 5. Make the build enforce it (`tools/build_release.py`)

- Move the GPLv2 text into `assets/licenses/GPL-2.0.txt`. Today it is copied from `gate3a-mpv/licenses/COPYING.GPLv2`, so a lean build would lose it.
- Add `LICENSE` (the GPL-3.0 text) and `ports/tern-tv/SOURCE.txt` to `REQUIRED_ARCS` for both variants, and check that every `src/*.lua` starts with an SPDX line. For the full variant, also require `gate3a-mpv/licenses/runtime/LIBRARIES.tsv`, and fail the build if any line in it says `MISSING`.
- Fill the `SOURCE.txt` placeholders (`{BUILD_ID}`, `{VARIANT}`, `{GPL_COMPONENTS}`, `{SOURCE_URL}`, `{SOURCE_SHA256}`, `{CONTACT}`) during the build.

## Result per variant

| Content | Lean | Full |
|---|---|---|
| Tern TV `LICENSE` (GPL-3.0-or-later) | ✓ | ✓ |
| Fonts (OFL ×3, Apache ×1), pypinyin (MIT) | ✓ | ✓ |
| gptokeyb | none (option A) or GPL text + source (B) | same |
| mpv, FFmpeg, MPP, RGA, libplacebo, libdrm, libdisplay-info, LuaJIT texts | — | ✓ (already shipped) |
| Ubuntu runtime libraries | — | `licenses/runtime/` + `LIBRARIES.tsv` (new) |
| `SOURCE.txt` | ✓ (no GPL binaries with option A) | ✓ + source archive |

Files in this folder: `README.md` (this plan), `collect_runtime_licenses.sh` (build step), `SOURCE.txt` (template).
