# Licensing — AUDIT-5 L adoption status

Applied 2026-12-18 on top of `uiux15`. This is a practical compliance record,
not legal advice. The component inventory and the operative licence statements
are in [THIRD_PARTY.md](../THIRD_PARTY.md); the proposal this follows is
[licensing-proposal/README.md](../licensing-proposal/README.md) and
[AUDIT-5.md](../AUDIT-5.md) §L / §L1.

> **Repository note (2026-12-18):** `github-build/` is a separate **private build repository**. It is git-ignored here and is not part of the public Tern TV repository or its history; every `github-build/...` path below refers to that private repo. See "Run the licence-material workflow on GitHub.com" for the ready manual workflow and the download/integration steps.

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

**Superseded source versions (observed 2026-12-18).** On the first run, apt-get
source failed only for `gcc-12=12.3.0-1ubuntu1~22.04.4`: the runner still had
the .4 `libgcc-s1`/`libstdc++6`, but Ubuntu had already superseded .4 with .5
in its source index (other 64 sources fetched normally). The collector now
falls back to Launchpad for that exact version: it downloads
`<src>_<ver>.dsc` and every file listed in its `Files:` block from
`https://launchpad.net/ubuntu/+archive/primary/+files/`, verifies the dsc’s
`Checksums-Sha256` block, and puts the files into `--runtime-src` alongside the
apt-get results. It never silently substitutes a different version. If both
apt-get and Launchpad fail, the workflow still fails (problems > 0). The
fallback URL can be overridden with `TERN_LAUNCHPAD_FILES_URL` for mirrors.

**Tested:** the collector logic was tested in the proposal on Ubuntu 24.04
x86_64 with 15 host libraries plus one built-from-source stand-in, including a
dpkg diversion (`libfreetype.so.6`), 0 problems. On the Windows workstation,
`gate3a_make_bundle.sh`, `collect_runtime_licenses.sh` and
`make_source_archive.sh` pass ShellCheck 0.12.0 at warning level, and
`gate1b-mpv.yml` parses with PyYAML and its new `run:` blocks pass ShellCheck.
**Partially exercised:** a 2026-12-18 private-repo run reached this collector on
the Ubuntu 22.04 arm runner: 78 libraries, 65 packaged, 13 built-from-source,
63 copyright files; the only failure was the superseded `gcc-12` source above,
now handled by the Launchpad fallback. A clean rerun (including
`make_source_archive.sh`) is still needed. **Not yet tested:** `--sources` with
fresh `deb-src` entries, and a real `make_source_archive.sh` run (WSL and Git
Bash are blocked here, so `bash -n`/execution of the scripts was not possible).
Run the workflow once and check it exits 0 before relying on it.

## Run the licence-material workflow on GitHub.com

**The helper is not in the public Tern TV source tree; it lives in the separate
private github-build repository.** The private repo is git-ignored here and no
build-chain file is in Tern TV's history. Tern TV's public repo carries a
manual workflow that fetches that private repo with a read-only token, so you
can run everything from the public repo's Actions tab.

### Option 1 (recommended) — run from Tern TV's Actions tab

The workflow is `.github/workflows/licence-materials.yml` in this repository.
It needs the read-only token once:

1. Create a fine-grained PAT limited to the private `github-build` repo with
   **Contents: Read and Actions: Read** (a classic PAT with `repo` scope also works;
   Actions: Read is needed to find/download the gate1b-mpv artifact). Add it in
   Tern TV → **Settings → Secrets and variables → Actions → New repository
   secret** as `GH_BUILD_TOKEN`.
2. Tern TV → **Actions → Licence materials - runtime texts + source archive →
   Run workflow**. Inputs: `build_repo` (default `liu-yihong/github-build`;
   change it to the actual owner/name), `build_ref` (default `main`) and
   `gate1b_run` (the Gate 1b run number, e.g. `8`; leave blank for the latest
   successful Gate 1b run). The job uses `ubuntu-22.04-arm` (standard arm64
   GitHub-hosted runner).
3. It checks out Tern TV (for `LICENSE`), checks out the private build repo,
   downloads the **gate1b-mpv artifact** from the chosen Gate 1b workflow run
   (artifacts are runtime files, not in git), extracts it to
   `artifact-gate1b/gate1b-mpv`, installs the runtime library package set,
   enables `deb-src`, derives Gate 3a from it, runs
   `scripts/gate3a_make_bundle.sh --src github-build/artifact-gate1b/gate1b-mpv --out github-build/dist/gate3a-mpv --collect-licenses --runtime-src github-build/dist/runtime-src`,
   then `scripts/make_source_archive.sh --name tern-tv-source --runtime-src github-build/dist/runtime-src`.
4. Success looks like the collector printing `problems: 0` and the job ending
   green. Download two artifacts from the run page:
   - **gate3a-mpv** — `gate3a-mpv.tar.gz` + `.sha256` with
     `licenses/runtime/LIBRARIES.tsv` and `<package>.copyright` inside;
   - **tern-tv-source** — `tern-tv-source.tar` + `.sha256` (upstream archives at
     the pins, patches, scripts/workflow, Ubuntu source packages, `LICENSE`,
     `SOURCES.txt`, `SHA256SUMS`).

Nothing from the Gate 1b run needs to be committed: both workflows download the
artifact themselves. If the workflow says no successful Gate 1b run was found,
check the private repo name, the workflow file name and the token's Actions:
Read permission, or enter the run number (e.g. `8`) in `gate1b_run`. If that
run predates the current gate1b, run the full **Gate 1b - mpv rkmpp/DRM/GLES
bundle (aarch64)** workflow again (it also runs the licence/source steps). The
private repo also contains a secret-free copy of this fast workflow with name
**Licence materials - runtime texts + source archive (fast, no rebuild)**; it
uploads the same artifacts and reads the `gate1b-mpv` artifact directly with
its own `actions: read` token.

### After either workflow — put the material into the release

1. Extract the new `gate3a-mpv.tar.gz` over `tern-tv/github-build/artifact-gate3a/gate3a-mpv/` in the private repo (replace the bundle; keep its tar + sha256 in `artifact-gate3a/`).
2. Copy `tern-tv-source.tar` to `tern-tv/release/tern-tv-beta-20261218-uiux16-source.tar` (or a later build id), upload it to a public release location and record its URL + sha256.
3. Rebuild both zips with real fields (set `TERN_CONTACT` to a monitored address for the written offer):
   ```
   TERN_SOURCE_URL=https://github.com/<owner>/Tern-TV/releases/download/<tag>/tern-tv-beta-20261218-uiux16-source.tar \
   TERN_SOURCE_SHA256=<sha256 from tern-tv-source.tar.sha256> \
   TERN_CONTACT=<real monitored contact> \
   python tools/build_release.py tern-tv-beta-20261218-uiux16 --variant both
   ```
   Run `--verify` on both zips, then upload full zip + source tar (+ lean zip) to the release.
4. Update `THIRD_PARTY.md` §2.6, this file's status, the README status line, the bundle counts/hashes; move docs out of “not yet generated”.

> The runtime texts and source archive have **not been generated by the assistant** (this workstation has no Ubuntu/arm64 dpkg environment and no network to GitHub). The workflows and runbook are prepared; they have not been run on GitHub.com yet.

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
3. **`SOURCE.txt` placeholders are auto-filled per zip.** `tools/build_release.py` ships `LICENSE` → `ports/tern-tv/LICENSE` and `assets/SOURCE.txt` → `ports/tern-tv/SOURCE.txt` in both variants and substitutes `{BUILD_ID}`, `{VARIANT}`, `{GPL_COMPONENTS}` per artifact and `{SOURCE_URL}` / `{SOURCE_SHA256}` / `{CONTACT}` from `TERN_SOURCE_URL` / `TERN_SOURCE_SHA256` / `TERN_CONTACT`. Without those env values the built uiux16 zips carry the honest defaults `（本版本尚未随附源码包）` / `（尚未提供）` / `Tern TV 维护者（见仓库提交记录）`; set the env values for a real public release. Leftover braces fail the build.
4. **SPDX headers are applied.** `python tools/add_spdx_headers.py --check` prints OK in this development tree, including the private build scripts (74 covered files while `github-build/` is present; a public checkout covers the remaining 52 files). `tests/test_audit5_s3.py` confirms the new `src/testapi.lua` carries one too. The separately generated glyph/pinyin files carry OFL-1.1 / MIT identifiers.
5. **`assets/bin/gptokeyb` is deleted from the repository** (and from the release payload); the empty `assets/bin/` directory is gone. Earlier builds (through uiux15) still contain the vendor binary and must not be redistributed.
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

State after uiux16: **applied** — all covered files carry an SPDX line and `python tools/add_spdx_headers.py --check` prints OK (52 in a public checkout; 74 in the development tree including the private build scripts). The script stays idempotent for later files.

## Finishing the full release

1. Run `python tools/add_spdx_headers.py --check` after any code additions (expect OK); apply with the script if new files were added.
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

## Repository boundary

`github-build/` (build scripts, pins, the gate1b/gate3a artifacts and the licence/source helpers) lives only in the separate private build repository. It is listed in `.gitignore`, is not tracked, and no commit in this public repository contains it. `tools/build_release.py` reads a local private `github-build/artifact-gate3a/gate3a-mpv/` when assembling the full zip, but the public source tree and the lean zip do not need it.
