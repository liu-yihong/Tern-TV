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
| `README.md` | New `## Licence` section; the old N16 gaps section updated to the adopted state and remaining items; folder table rows. Download section and published-release status added (2026-12-19). |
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
**Completed for uiux16 (2026-12-18):** a private-repo run reached this collector on
the Ubuntu 22.04 arm runner: 78 libraries, 65 packaged, 13 built-from-source,
63 copyright files; the only failure was the superseded `gcc-12` source above,
which is now handled by the Launchpad fallback. After that fallback was added,
the rerun completed successfully — including `--sources` with fresh `deb-src`
entries and a real `make_source_archive.sh` run — and its artifacts are recorded
under "What was produced for uiux16" below (workflow exit 0; hashes in this
file and `release/SHA256SUMS`).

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

### What was produced for uiux16 (run completed 2026-12-18)

The private-repo **Licence materials - runtime texts + source archive (fast, no rebuild)** workflow completed successfully after the Launchpad fallback (see "Superseded source versions" above). The downloaded artifacts are in `github-build/license_materials/` on the workstation.

- **Gate 3a bundle (with runtime licence texts):** `gate3a-mpv.tar.gz` sha256 `cf9950a47e9bfd87267dfc911dba5384f267b0513b6319a4111af59c88edf64b`, 29,457,533 B, 170 files (was 106 before this run). Added `licenses/runtime/`: `LIBRARIES.tsv` (78 library rows: 65 packaged across 63 packages, 13 built-from-source, **0 MISSING**), 63 `<package>.copyright` files. Replaced `github-build/artifact-gate3a/gate3a-mpv/` and its tar/sha256 locally.
- **Source archive:** `tern-tv-beta-20261218-uiux16-source.tar`, 281,842,225 B, sha256 `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2`. It contains `SOURCES.txt`, upstream source archives at the pins, the two patches, the build scripts + Gate 1b workflow, `LICENSE`, `README.txt`, `SHA256SUMS`, and `ubuntu-sources/` (including the exact `gcc-12 12.3.0-1ubuntu1~22.04.4` `.dsc`/orig/debian sources fetched via the Launchpad fallback). Copied to `release/tern-tv-beta-20261218-uiux16-source.tar`; the tar itself is git-ignored (`.gitignore` `*.tar`) and only its `.sha256` sidecar is committed. **Published:** uploaded to the [uiux16 GitHub release](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux16), which is public (not a draft or prerelease); 6 uploaded assets (full zip, lean zip, source tar, `SHA256SUMS`, two zip `.sha256` sidecars) plus GitHub's 2 auto-generated source archives, and the anonymous `releases/latest/download/…-source.tar` URL resolves. The released files are unchanged by post-release documentation edits.
- **`SOURCE.txt` values used for the uiux16 builds:** `TERN_SOURCE_URL=https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar`, `TERN_SOURCE_SHA256=0fee7eee…30a3d2`, `TERN_CONTACT=https://github.com/liu-yihong/Tern-TV/issues`. The source tar and both zips are attached to the uiux16 release, so that URL resolves; for a later release with a different tag/contact, rebuild with different env values.
- **Release enforcement:** `tools/build_release.py` now requires `gate3a-mpv/licenses/runtime/LIBRARIES.tsv` in the full variant, rejects any `MISSING` row, and checks every packaged package has a `<package>.copyright`. The full zip grew to 264 payload files / ~27.6 MB. The lean zip is unchanged in content (94 files, ~3.7 MB) and still ships no third-party GPL binaries.
- **uiux17 (2026-12-19; PUBLISHED 2026-12-19T05:04:30Z):** no third-party binary, hardware-bundle or source-archive bytes changed. The identical source archive bytes keep the **original uiux16 filename** `tern-tv-beta-20261218-uiux16-source.tar` (281,842,225 B, sha256 `0fee7eee…30a3d2`) and are attached to the uiux17 release as well as uiux16; there is no new-named source tar or source sidecar. Both uiux16 and uiux17 zips' `SOURCE.txt` point to `releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar`, which resolves now that uiux17 is the latest release (anonymous HTTP 200; HEAD length 281,842,225 B). uiux17 payload: full 269 files / 27,602,510 B, sha256 `9da99348268ba777c75f9b54331ed3cd971a93795b0f73d2ecce84bda96cf60b`; lean 99 files / 3,752,144 B, sha256 `a8ff22e6a33166c801f4b7f4b31df8fa8ca4edcf1a7234e07aeb2b0fba893a58`; the growth vs uiux16 is the two renderer modules and split docs. The final full zip was smoke-tested on the NGP45HT — see [uiux17-release.md](uiux17-release.md). The uiux17 release has 8 assets: 6 uploaded (full, lean, reused old-name source archive, `SHA256SUMS` 706 B, two zip `.sha256` sidecars 104 B each) + GitHub's 2 auto source archives; anonymous latest/download URLs were verified HTTP 200 and full/lean SHA-256 matched. GitHub Actions `Tests` is green at `1ed726e`: `uiux17` branch run [50446746355](https://github.com/liu-yihong/Tern-TV/actions/runs/50446746355) and `main` run [50446744970](https://github.com/liu-yihong/Tern-TV/actions/runs/50446744970) (2026-12-19T05:04Z). These docs updates are a post-release commit on `main`; no CI run for it is claimed here.
- **Published / CI (2026-12-19):** the uiux16 release is live with all assets and the `SOURCE.txt` URL resolves; the public tree has 310 entries and zero `github-build/` paths, and GitHub detects the licence as GPL-3.0. GitHub Actions `Tests` is green: the `uiux16` branch run [50418494541](https://github.com/liu-yihong/Tern-TV/actions/runs/50418494541) and the `main` run [50417101907](https://github.com/liu-yihong/Tern-TV/actions/runs/50417101907), both at `1f989cd` (Python 3.11 and 3.13). **Follow-up device pass (2026-12-19):** S1/S2/F1/UX-T/L1 and the 2-hour hwdec + Wi-Fi-drop soak passed over SSH with raw key injection and a uinput virtual gamepad (see [audit5-followup-20261219.md](audit5-followup-20261219.md)); the user reported the real physical-controller confirmation complete (2026-12-18 evening CST); the post-release renderer split followed (tv.lua 2,283 lines; [renderer-split.md](renderer-split.md)).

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

State after uiux20: **applied** — all covered files carry an SPDX line and `python tools/add_spdx_headers.py --check` prints OK (**59** in a public checkout; **81** in the development tree including the private build scripts; uiux18 added `src/selfupdate.lua`, `deploy/stub.sh` and `deploy/selfupdate.sh` after the uiux17 renderer split; uiux19 and uiux20 add no new covered files — uiux20 edits existing `src/selfupdate.lua` — so the counts are unchanged). The script stays idempotent for later files. uiux19 adds no third-party component, runtime licence text or source-archive change (the unchanged old-name uiux16 source archive is reused; the About-only fix adds no source file), and its final artifacts are built and verified — full 275 payload files / 27,645,858 B / sha256 `133aab97…4125`; lean 105 payload files / 3,795,478 B / sha256 `d30f6e78…1054`; `tern-update.json` 914 B / sha256 `33b75f5c…e6c09`; `--verify`/`--verify-update-json` OK. uiux19 is **PUBLISHED 2026-12-19T06:47:46Z** as the latest release (tag `uiux19` = `8391504`; 9 assets = 7 uploaded + 2 auto; anonymous latest/download URLs/hashes and GitHub asset digests verified; `SHA256SUMS` 1,288 B / sha256 `0e058987…5f53`; GitHub Actions `Tests` green at `8391504`: `uiux19` branch run 50456262144, `main` run 50456260150, both success 2026-12-19T06:47Z). uiux18 is the previous published release. **Real uiux18→uiux19 device rehearsal: CORE UPDATE PASS; post-update toast/auto-resume defect found and fixed in uiux20 and verified fixed by the real uiux19→uiux20 device update: PASS** (evidence `verification/uiux20-update-20261219/report.md`; finding `verification/uiux19-update-20261219/report.md`, git-ignored). These post-release docs edits are a follow-up commit; no CI run for them is claimed. uiux18 added no third-party component, runtime licence text or source-archive change: the identical uiux16 source archive is reused under its old filename and is attached to the uiux18 release too; the new own-code launcher/updater files are GPL-3.0-or-later and listed in `SOURCE.txt`/`THIRD_PARTY.md`. Final uiux18 artifacts are verified and **published 2026-12-19T06:05:56Z** as the latest release (9 assets = 7 uploaded + 2 auto; anonymous latest/download URLs/hashes and GitHub digests verified; hashes in `release/SHA256SUMS` and the release notes). GitHub Actions `Tests` is green at `2dabf4e` (`uiux18` branch run 50452368192 / `main` run 50452366967, 2026-12-19T06:05Z); the publication/docs commit `90116ba` is green on `main` (Tests run [50452923994](https://github.com/liu-yihong/Tern-TV/actions/runs/50452923994), Python 3.11 and 3.13, 2026-12-19T06:12Z; no separate `uiux18`-branch run at 90116ba is claimed). The final full zip was installed on the NGP45HT and passed the real latest auto/manual check (candidate §12 evidence retained). These task-22 docs edits are a follow-up commit, with no CI run for them claimed. **uiux20 (2026-12-22; PUBLISHED 2026-12-19T07:09:38Z; tag `uiux20` = `a52f332`; build commit `458fc35`):** no third-party component, runtime licence text, hardware-bundle or source-archive change; the unchanged old-name uiux16 archive is reused; the About-only fix and the cross-version resume fix edit existing own code only. `APP_VERSION=2026.12.22`, `APP_BUILD=uiux20`, `APP_SEQ=20`, `min_seq=18`; final artifacts are built and verified — full 276 payload files / 27,658,679 B / sha256 `f2067302…f546`; lean 106 payload files / 3,808,290 B / sha256 `d189bfc0…d19a`; `tern-update.json` 965 B / sha256 `091dd0c6…c6fa`; `SHA256SUMS` 1,579 B / sha256 `c3e3643d…ac1c`; `--verify`/`--verify-update-json` OK. uiux20 is published as the latest release (9 assets = 7 uploaded + 2 auto; anonymous latest/download URLs/hashes and GitHub asset digests verified; `SHA256SUMS` 1,579 B / sha256 `c3e3643d…ac1c`; GitHub Actions `Tests` green at `a52f332`: `uiux20` branch run 50458217284, `main` run 50458215192, both success 2026-12-19T07:09Z). uiux19 is the previous published release; **real uiux19→uiux20 device update: PASS** (cross-version resume/toast fix + About fix verified; evidence `verification/uiux20-update-20261219/report.md`, git-ignored). These post-release docs edits are a follow-up commit; no CI run for them is claimed.

## Updating a later release

1. Run `python tools/add_spdx_headers.py --check` after code additions (expect OK); apply with the script if new files were added.
2. Collect fresh materials on the Ubuntu runner using **Licence materials - runtime texts + source archive (fast, no rebuild)** (or the full Gate 1b workflow). Check the collector prints `problems: 0`.
3. Replace `github-build/artifact-gate3a/gate3a-mpv/` (and its tar + sha256) with the new bundle and update the hashes/counts here and in `THIRD_PARTY.md`.
4. Copy `tern-tv-source.tar` to `release/tern-tv-<build>-source.tar` with a matching `.sha256`, then rebuild both variants with `TERN_SOURCE_URL`, `TERN_SOURCE_SHA256` and `TERN_CONTACT` set (see table below) and run `--verify`. Attach the full zip, lean zip and source tar to the GitHub Release.
5. If the release is not the repository's latest release, use its exact asset URL in `TERN_SOURCE_URL` and rebuild. Update the status paragraphs in README/THIRD_PARTY/docs when the facts change.

### Filling `assets/SOURCE.txt`

| Placeholder | Full variant | Lean variant |
|---|---|---|
| `{BUILD_ID}` | release build id, e.g. `tern-tv-beta-20261218-uiux16` | same |
| `{VARIANT}` | `full` | `lean` |
| `{GPL_COMPONENTS}` | e.g. `mpv 0.42.0 (GPL-2.0-or-later); FFmpeg/ffmpeg-rockchip RELEASE 9.1 (GPL-3.0-or-later); libplacebo 7.387.0 (LGPL-2.1-or-later); Ubuntu runtime libraries under GPL/LGPL (see licenses/runtime/LIBRARIES.tsv)` | `none — the lean zip contains no third-party GPL/LGPL binaries` |
| `{SOURCE_URL}` | public URL of the published `tern-tv-<build>-source.tar` | URL of the Tern TV repository source archive at the release tag |
| `{SOURCE_SHA256}` | sha256 printed by `make_source_archive.sh` | sha256 of that repository archive |
| `{CONTACT}` | a monitored contact address for the three-year written offer — uiux16 used the GitHub issues URL above; change it if you have a better address | same |

The `assets/SOURCE.txt` wording covers both variants: the full variant's
archive is the companion source tar; the lean variant's fields point at the
repository tag and it ships no third-party GPL binaries. `{CONTACT}` has no automatic default — uiux16 used the GitHub issues URL above; change it if you have a better monitored address.

## Repository boundary

`github-build/` (build scripts, pins, the gate1b/gate3a artifacts and the licence/source helpers) lives only in the separate private build repository. It is listed in `.gitignore`, is not tracked, and no commit in this public repository contains it. `tools/build_release.py` reads a local private `github-build/artifact-gate3a/gate3a-mpv/` when assembling the full zip, but the public source tree and the lean zip do not need it.
