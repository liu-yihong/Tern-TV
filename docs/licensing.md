# Licensing — AUDIT-5 L adoption status

Applied 2026-12-18 on top of `uiux15`. This is a practical compliance record,
not legal advice. The component inventory and the operative licence statements
are in [THIRD_PARTY.md](../THIRD_PARTY.md); the proposal this follows is
[licensing-proposal/README.md](../licensing-proposal/README.md) and
[AUDIT-5.md](../AUDIT-5.md) §L / §L1.

## Decisions adopted

| Gap (AUDIT-5 L) | Decision / implementation |
|---|---|
| Tern TV's own code had no licence | **GPL-3.0-or-later.** `LICENSE` at the repo root (official GNU GPL v3 text, 35,149 B, sha256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`, fetched from <https://www.gnu.org/licenses/gpl-3.0.txt> on 2026-12-18). `THIRD_PARTY.md` §0 states the licence; `README.md` has a Licence section. Glyph atlases stay SIL OFL 1.1 and `src/pinyin_data.lua` stays MIT. |
| `bin/gptokeyb` was the vendor firmware binary with a 4-byte patch and no public source | **Option A — not shipped.** The release payload no longer contains gptokeyb. `deploy/tern-tv.sh` searches `/roms/ports/PortMaster/gptokeyb`, `/storage/roms/ports/PortMaster/gptokeyb`, an optional user-placed `$GAMEDIR/bin/gptokeyb`, then `/usr/bin/gptokeyb` as a last resort with a warning in `launcher.log`. Tern TV ships only its own `tern.gptk`. See `THIRD_PARTY.md` §1. |
| 65 Ubuntu libraries copied into `gate3a-mpv/lib/` had no licence texts | `github-build/scripts/collect_runtime_licenses.sh` writes `gate3a-mpv/licenses/runtime/<package>.copyright` + `LIBRARIES.tsv`; wired into `gate3a_make_bundle.sh --collect-licenses` and the Gate 1b workflow (below). |
| GPL/LGPL binaries had pins but no source or written offer | `github-build/scripts/make_source_archive.sh` + `assets/SOURCE.txt` template + workflow steps (below). |
| GPLv2 text was copied out of the hardware bundle, so a lean zip would lose it | Copied to `assets/licenses/GPL-2.0.txt` (18,092 B, sha256 `8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643`, identical to `gate3a-mpv/licenses/COPYING.GPLv2`). `assets/licenses/*` is copied to `ports/tern-tv/licenses/` by the release build. |


## Files added / changed

| File | What it does |
|---|---|
| `LICENSE` | GNU GPL v3 text; Tern TV's own code is GPL-3.0-or-later. Shipped as `ports/tern-tv/LICENSE`. |
| `assets/licenses/GPL-2.0.txt` | GPL v2 text, copied from the Gate 3a bundle's `COPYING.GPLv2`; shipped as `ports/tern-tv/licenses/GPL-2.0.txt` by the existing `assets/licenses/*` rule. |
| `THIRD_PARTY.md` | Rewritten §0 (own licence), §1 (gptokeyb option A, not shipped), §2.4 (source archive/`SOURCE.txt`), §2.6 (runtime licence texts + honest build status), §5 note. Pins/components in §2.1–2.5, 2.7, 3, 4 unchanged. |
| `README.md` | New `## Licence` section; the old N16 gaps section updated to the adopted state and remaining items; folder table rows. Status/release prose elsewhere is for the lead's release update. |
| `assets/SOURCE.txt` | `SOURCE.txt` template for both variants; the release build maps it to `ports/tern-tv/SOURCE.txt`. Placeholders: `{BUILD_ID}`, `{VARIANT}`, `{GPL_COMPONENTS}`, `{SOURCE_URL}`, `{SOURCE_SHA256}`, `{CONTACT}`. |
| `github-build/scripts/collect_runtime_licenses.sh` | Collector from the proposal; for every `gate3a-mpv/lib/*` finds the owning Ubuntu package, copies `/usr/share/doc/<pkg>/copyright`, writes `licenses/runtime/LIBRARIES.tsv`; `--sources DIR` downloads Ubuntu source packages. Exits 2 if a text or source is missing. Added a guard that `--sources` must be outside the bundle. |
| `github-build/scripts/gate3a_make_bundle.sh` | New `--collect-licenses` / `--runtime-src DIR` options (env `GATE3A_COLLECT_LICENSES`, `GATE3A_RUNTIME_SRC`). They run the collector **before** `SHA256SUMS` and `gate3a-mpv.tar.gz` are built, so the collected texts are checksummed and shipped. Default off, so the historical byte-identical derivation path still works. |
| `github-build/.github/workflows/gate1b-mpv.yml` | New step enabling `deb-src` + `dpkg-dev`; the Gate 3a step now runs `gate3a_make_bundle.sh --collect-licenses --runtime-src dist/runtime-src`; new steps run `make_source_archive.sh` and upload `tern-tv-source`. |
| `github-build/scripts/make_source_archive.sh` | Builds `dist/<name>.tar` (+ `.sha256`): pinned upstream archives (MPP, RGA, ffmpeg-rockchip, mpv, libdrm, libdisplay-info, LuaJIT; libplacebo tree with submodules), patches, all build scripts + Gate 1b workflow, `LICENSE`, and the Ubuntu source packages from `dist/runtime-src`. Writes `SOURCES.txt`, `README.txt`, `SHA256SUMS`. |
| `tools/add_spdx_headers.py` | Adds `SPDX-License-Identifier: GPL-3.0-or-later` to project-owned source files (`--check`, `--dry-run`, `--list`). See “SPDX headers” below. |
| `licensing-proposal/README.md` | Short adoption-status note prepended; proposal text kept for history. |
| `tests/test_audit5_licensing.py` | 15 licence regression tests: GPL-3.0 text/hash, GPL-2.0 asset, SOURCE placeholders, THIRD_PARTY option A + honest status, README licence note, collector-before-SHA256SUMS/tar wiring, workflow/source-archive helper contents, SPDX helper rules, OFL/MIT identifiers on generated data and generators. |

## What the collector and workflow do

`gate3a_make_bundle.sh --collect-licenses --runtime-src dist/runtime-src` runs
`scripts/collect_runtime_licenses.sh dist/gate3a-mpv --sources dist/runtime-src`
after the bundle is derived (SDL2 stripped, `GATE3A_SDL2.txt` added) and
**before** `SHA256SUMS` and the tarball are written. For each file in
`gate3a-mpv/lib/`:

- a file owned by an Ubuntu package gets its Debian copyright text copied to
  `gate3a-mpv/licenses/runtime/<package>.copyright` and a row in
  `gate3a-mpv/licenses/runtime/LIBRARIES.tsv` (file, package, version, source
  package, first `License:` field, host copy matches yes/no);
- a file no package owns is a gate-script build and is recorded as
  `built-from-source` (FFmpeg's libav*/libsw* libraries, libplacebo, libdrm,
  libdisplay-info, LuaJIT, MPP, RGA — covered by `THIRD_PARTY.md` §2.1–2.5);
- the exact Ubuntu source packages (`apt-get source --download-only`) go to
  `dist/runtime-src/` (outside the device bundle) and are then copied into the
  source archive by `make_source_archive.sh`.

The collector exits 2 (and the workflow fails) if any packaged library has no
copyright file or its source package cannot be fetched. The workflow enables
`deb-src` beforehand because the Ubuntu runner images do not enable it by
default. `gate3a_make_bundle.sh` also requires that `--runtime-src` is outside
the bundle so the Ubuntu sources never get tarred into the device bundle.

**Tested:** the collector logic was tested in the proposal on Ubuntu 24.04
x86_64 with 15 host libraries plus one built-from-source stand-in, including a
dpkg diversion (`libfreetype.so.6`), 0 problems. On the Windows workstation,
`gate3a_make_bundle.sh`, `collect_runtime_licenses.sh` and
`make_source_archive.sh` pass ShellCheck 0.12.0 at warning level, and
`gate1b-mpv.yml` parses with PyYAML and its new `run:` blocks pass ShellCheck.
**Not yet executed/tested:** the Ubuntu 22.04 aarch64 runner, `--sources` with
fresh `deb-src` entries, and a real `make_source_archive.sh` run (WSL and Git
Bash are blocked here, so `bash -n`/execution of the scripts was not possible).
Run the workflow once and check it exits 0 before relying on it.

## Status of the build in this tree — what is NOT done yet

The repo-side package is complete, but the generated artefacts are not:

1. **Runtime licence texts are not generated for the existing bundle.**
   `github-build/artifact-gate3a/gate3a-mpv/licenses/runtime/` does not exist.
   The collector needs Ubuntu `dpkg`/`apt` on the build host; the release zip
   is assembled on Windows from `artifact-gate3a/gate3a-mpv/`. The existing
   full-zip coverage therefore remains open until the Gate 1b workflow is
   re-run (or the collector is run on an Ubuntu 22.04 aarch64 host with the
   same packages) and the new `gate3a-mpv` replaces the artifact.
2. **No source archive exists yet.** `tern-tv-<build>-source.tar` has not been
   built or published; `SOURCE_URL` / `SOURCE_SHA256` in `SOURCE.txt` cannot
   be filled truthfully until it is. Run `make_source_archive.sh` on the
   runner (the workflow does) and publish the artifact next to the full zip.
3. **`SOURCE.txt` placeholders are not auto-filled.** `tools/build_release.py`
   (release work in this pass; not edited here) now ships `LICENSE` →
   `ports/tern-tv/LICENSE` and `assets/SOURCE.txt` → `ports/tern-tv/SOURCE.txt`
   in both variants (`tests/test_audit5_release.py` covers this), but it copies
   the template as-is. A zip built before the placeholders are filled contains
   literal `{BUILD_ID}` etc. — fill them before publishing.
4. **SPDX headers are not applied yet.** Other agents are editing `src/`,
   `tests/` and `deploy/` in this pass, so `tools/add_spdx_headers.py` was
   created and tested (`--list`, `--check`) but **not run** on the tree.
5. **`assets/bin/gptokeyb` is deleted from the repository** (and from the
   release payload) in this pass; the empty `assets/bin/` directory is gone.
   Earlier builds (through uiux15) still contain the vendor binary and must
   not be redistributed.
6. **Glyph atlases / pinyin data** keep their source licences and carry their
   own SPDX identifiers: `src/glyphs_*.lua` start with
   `-- SPDX-License-Identifier: OFL-1.1` plus the font attribution, and
   `src/pinyin_data.lua` starts with `-- SPDX-License-Identifier: MIT`.
   `spike/make_glyphs_atlases.py` emits those OFL lines on regeneration (the
   legacy `spike/make_glyphs_unifont.py` was updated too), and
   `spike/make_pinyin_data.py` emits the MIT line.

## SPDX headers

`tools/add_spdx_headers.py` covers project-owned code only:

- `src/*.lua` except `src/glyphs_*.lua` and `src/pinyin_data.lua` (OFL-1.1 /
  MIT data);
- `tools/*.py` (including the script itself), `tests/*.py` (top level only),
- `deploy/*.sh`, `deploy/*.py`,
- `github-build/scripts/*.sh`, `*.py`, `*.lua`.

It inserts the SPDX line after a shebang (or at line 1), uses `--` for Lua and
`#` for Python/shell, skips files that already have an `SPDX-License-Identifier`
line, preserves line endings, and is idempotent. Not covered: docs/README, art,
config/text files, `spike/` probes.

```sh
python tools/add_spdx_headers.py            # apply
python tools/add_spdx_headers.py --check    # must print OK before release
python tools/add_spdx_headers.py --dry-run  # preview
```

State at hand-off: **not applied**. The final `--check` reported 66 of 72
covered files missing the header (the count moves while other agents add
files). Only `src/hiddenlines.lua` and files added by this pass
(`tools/add_spdx_headers.py`, `collect_runtime_licenses.sh`,
`gate3a_make_bundle.sh`, `make_source_archive.sh`, `tests/test_audit5_licensing.py`)
already carried one. Run it after all code edits are merged; `--check` must
exit 0 afterwards.

## Finishing the full release

1. Merge code changes; run `python tools/add_spdx_headers.py` and
   `python tools/add_spdx_headers.py --check` (expect `OK`).
2. Push `github-build/` and run the **Gate 1b** workflow. It now runs the
   collector before `SHA256SUMS`/tar and uploads `gate3a-mpv` plus
   `tern-tv-source`. Check the collector prints `problems: 0` and the bundle
   contains `licenses/runtime/LIBRARIES.tsv` with no `MISSING` rows.
3. Replace `github-build/artifact-gate3a/gate3a-mpv/` with the new bundle and
   update the artifact hashes/counts in `THIRD_PARTY.md` §2 and `README.md`.
4. Publish the source archive next to the full zip, named
   `tern-tv-<build>-source.tar` (the workflow artifact is `tern-tv-source`;
   rename, or pass `--name tern-tv-<build>-source` to `make_source_archive.sh`).
   Record its public URL and sha256.
5. Fill `assets/SOURCE.txt` → `ports/tern-tv/SOURCE.txt` (the release build
   should do this; see the table below).
6. Update the status paragraphs in `THIRD_PARTY.md` §2.6 and `README.md` to
   say the runtime texts and source archive are present; then build/verify both
   variants. The lean variant needs no source archive under option A.

### Filling `assets/SOURCE.txt`

| Placeholder | Full variant | Lean variant |
|---|---|---|
| `{BUILD_ID}` | release build id, e.g. `tern-tv-beta-20261218-uiux16` | same |
| `{VARIANT}` | `full` | `lean` |
| `{GPL_COMPONENTS}` | e.g. `mpv 0.42.0 (GPL-2.0-or-later); FFmpeg/ffmpeg-rockchip RELEASE 9.1 (GPL-3.0-or-later); libplacebo 7.387.0 (LGPL-2.1-or-later); Ubuntu runtime libraries under GPL/LGPL (see licenses/runtime/LIBRARIES.tsv)` | `none — the lean zip contains no third-party GPL/LGPL binaries` |
| `{SOURCE_URL}` | public URL of the published `tern-tv-<build>-source.tar` | URL of the Tern TV repository source archive at the release tag |
| `{SOURCE_SHA256}` | sha256 printed by `make_source_archive.sh` | sha256 of that repository archive |
| `{CONTACT}` | a monitored contact address for the three-year written offer (owner must supply; it is not invented here) | same |

The `assets/SOURCE.txt` wording covers both variants: the full variant's
archive is the companion source tar; the lean variant's fields point at the
repository tag and it ships no third-party GPL binaries. `{CONTACT}` has no
default — the project owner has to supply a real contact for the written offer.

## Not changed here

- `tools/build_release.py` (release teammate), `deploy/tern-tv.sh` and
  `src/*.lua` (release / other agents), `release/*`, other audit docs.
- The prose in `README.md` outside the licence sections still reflects
  uiux15 status (`R4/P10 remains open`, the top-line status, etc.); the lead
  updates release/status text. The licence sections added here are the
  authoritative licence state for the AUDIT-5 working tree.
- `github-build/artifact-gate3a/` was not modified; the collector has not been
  run against it.
