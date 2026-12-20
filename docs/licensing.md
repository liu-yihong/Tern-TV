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

State after uiux21: **applied** — all covered files carry an SPDX line and `python tools/add_spdx_headers.py --check` prints OK (**74** in a public checkout; **96** in the development tree including the private build scripts). uiux18 added `src/selfupdate.lua`, `deploy/stub.sh`, `deploy/selfupdate.sh`; uiux19/uiux20 added no new covered files. uiux21 adds 11 covered own-code modules (`src/about.lua`, `bootanim.lua`, `bootconfig.lua`, `bootinfo.lua`, `bootmodern.lua`, `bootseq.lua`, `bootsound.lua`, `credits.lua`, `qr_repo.lua`, `quit.lua`, `volume.lua`), `tools/gen_about_data.py`, and three test files (`tests/test_uiux21_{about,boot,mute}.py`); `src/credits.lua`/`src/qr_repo.lua` are generated own data and carry GPL SPDX like the other modules. `segno==1.6.6` is a dev/build-only BSD-3 dependency (not shipped; only the generated QR matrix is included). No third-party component, runtime licence text, hardware bundle or source archive changed for uiux21; glyph atlases regenerated to 974/974/6588; 21 application source modules; `src/tv.lua` 2,400 lines; 510 tests OK (13 skipped); PUBLISHED 2026-12-19T08:18:01Z (release 488903738; tag `uiux21` = `a9a75e6`; build commit `37dde08`; final full 289 payload files / 27,715,864 B / `f51534df…0781`; lean 119 / 3,865,459 B / `b0676573…ff9b`; `tern-update.json` 1,011 B / `98519f17…c6ef`; `SHA256SUMS` 1,870 B / `8302e5a2…84c7`; `--verify` OK), anonymous latest/download URLs/hashes, source HEAD and GitHub asset digests verified; GitHub Actions `Tests` green at `a9a75e6` (uiux21 run 50464412263, main run 50464409817; both success 2026-12-19T08:18Z); real uiux20→uiux21 update PASS + feature smoke PASS (2026-12-19; known open defects recorded in `docs/uiux21-release.md`; not claimed fully polished); uiux20 is the previous published release. Design guide `LAUNCH-ABOUT-MUTE.md`; `launch-about-mute/` mockups are committed reference assets and are not shipped.

**uiux32 PUBLISHED 2026-12-20T02:46:43Z (2027-01-03; `Tern TV 2027.01.03`, uiux32, seq 32, min_seq 18, build id `tern-tv-beta-20270103-uiux32`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **SPDX check OK — all 108 covered files carry SPDX-License-Identifier** (`python tools/add_spdx_headers.py --check`); glyphs unchanged 974/974/6588; **664 tests, OK (22 skipped on Windows)** — full suite verified locally (uiux32 U7 bootstrap; `test_audit7_updates.py` 14 U7 tests OK). **U7 bootstrap fix:** `on_started()` snapshots matching `.selfupdate/update.json` to `APP_DIR/WHATS_NEW.json` when missing, before newer checks; uiux31+ stage-app copy remains; closes the old-updater gap found on uiux30→uiux31 (Task-106). **uiux31 device PARTIAL (Task-106): update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition; physical volume buttons user-confirmed working; state restored; uiux31 app/b.** **Final build commit `3d40dca`:** full **236 / 27,478,820 B / `12be0cc7…479e`**; lean **66 / 3,628,552 B / `4a28826a…85f4`**; update **922 B / `a66283c9…dc67`**; `SHA256SUMS` **5,071 B / `fb52c5b1…73e0`** (52 lines; 15 update lines ending `a66283c9`); sidecars 104 B (`7cf93c10…ef12` / `198d2136…add4`); `--verify`/`--verify-update-json` OK; 0 `docs/` entries; README 4,772 B + INSTALL 56 lines shipped; 9 assets = 7 uploaded + 2 auto (update last). **Published 2026-12-20T02:46:43Z (release 489650078; tag `uiux32` = `c6a4444`); anonymous latest/download URLs/hashes, SHA256SUMS, source HEAD and GitHub asset digests verified; CI green at `c6a4444`: uiux32 run 50572112174, main run 50572110147 (both success 2026-12-20T02:46Z); uiux31→uiux32 device validation (Task-110) ALL PASS — clean uiux31 app/b → uiux32 app/a; What's New 3 notes; app/a WHATS_NEW.json 922 B; **U7 bootstrap PASS** (delete + relaunch → log saved slot whats new for uiux32; recreated 922 B); **fake newer uiux33 update.json PASS** (About Y remains; Y → 更新内容 · uiux32 real notes); smoke PASS; state restored; physical volume buttons user-confirmed working; uiux31 historical PARTIAL (U7 fixed uiux32).** **uiux31 is previous published unchanged (hashes); uiux30 previous ALL PASS Task-97; radio deferred (`radio-stations.m3u` untracked); no new UIUX features.** See [uiux32-release.md](uiux32-release.md), [audit7-remediation.md](audit7-remediation.md), [uiux31-release.md](uiux31-release.md), [selfupdate.md](selfupdate.md).

**uiux31 PUBLISHED 2026-12-20T02:24:58Z (2027-01-02; `Tern TV 2027.01.02`, uiux31, seq 31, min_seq 18, final build commit `456f066`, build id `tern-tv-beta-20270102-uiux31`, bundle `e02791f8e6bf`):** no third-party component, runtime licence text, hardware bundle or source archive change; no new licence obligations. 21 application source modules; **SPDX check OK — all 108 covered files carry SPDX-License-Identifier** (`python tools/add_spdx_headers.py --check`); glyphs unchanged 974/974/6588; **664 tests, OK (22 skipped)** (full suite verified locally). Final artifacts verified locally: full **236 / 27,477,137 B / `aab2fba813faef574258097ddfb61d717bcdd097989a11b21b307f2626e77aff`**; lean **66 / 3,626,857 B / `e48bb297e1c003f4d274e49cbc75f5077cc2e23a3e60a82750d288ffeb950aec`**; update **940 B / `0b449a06ae2b81e5539faf7e9c93f176f0774fba1df80df5e47a3ab6b404ce6c`**; `SHA256SUMS` **4,780 B / `2af4781b098fb7b9df6720de23d8fe008f9648e9cb568b909d286db8dc982610`** (49 lines; 14 update lines ending `0b449a06`); `--verify` OK; 0 `docs/` entries; README 4,772 B + INSTALL 56 lines shipped. Content — AUDIT-7 U1–U7: U1 DOS386 goodbye visible; U6 About footer parity; U2 `.staged`→`.ready` after stage-app commit; U5 async cleanup; U7 per-build `WHATS_NEW.json`; U4 docs no longer shipped, short README 56 lines/4,772 B + INSTALL 56 lines/3,476 B, archived old README/INSTALL under [releases/README.md](releases/README.md); U3 notes style at [release-notes-style.md](release-notes-style.md). **Published 2026-12-20T02:24:58Z (release 489638513; tag `uiux31` = `fa11c40`; CI green at `fa11c40`: uiux31 run 50570214282, main run 50570212054; both success 2026-12-20T02:24Z); anonymous latest/download URLs/hashes, SHA256SUMS, source HEAD and GitHub asset digests verified; uiux30→uiux31 device validation (Task-106) PARTIAL — update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on the old-updater transition (fixed in uiux32 (published, build 3d40dca)); physical volume buttons user-confirmed working; state restored; no full uiux31 device PASS; uiux30 previous published unchanged (device ALL PASS Task-97); radio deferred (`radio-stations.m3u` untracked); no new UIUX features beyond U1/U6.** See [audit7-remediation.md](audit7-remediation.md), [uiux31-release.md](uiux31-release.md), [selfupdate.md](selfupdate.md).

**uiux30 PUBLISHED 2026-12-20T01:49:32Z (2027-01-01; `Tern TV 2027.01.01`, uiux30, seq 30, final build commit `b095fc1`, build id `tern-tv-beta-20270101-uiux30`; release 489620297; tag `uiux30` = `1a357c1`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK all 105 covered files** (`python tools/add_spdx_headers.py --check`); glyphs 974/974/6588; **628 tests OK (18 skipped)** = 625 + 3. Content: display-only About 系统 `播放器` row `mpv v0.42.0 (custom build)` from raw `mpv v0.42.0-UNKNOWN`; raw provenance `播放器原始版本: mpv v0.42.0-UNKNOWN` retained in diagnostics `[关于 / 系统]`; no licence/bundle/source change. (UNKNOWN = custom hbiyik/mpv tarball build's git-describe suffix, not an error; pinned commit `a803550bc99c8992e48b7f03d76baec3370ca54c`; device mpv --version confirms.) Final full 300 / 27,870,353 B / `36f717c9…2cab`; lean 130 / 4,020,021 B / `c43d5857…d311`; update 906 B / `1d99eab4…9525`; SHA256SUMS 4,489 B / `16cf7e05…e983`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `1a357c1` (uiux30 run 50566974775, main run 50566972485; both success 2026-12-20T01:49Z); **uiux30 device validation (Task-97, verification/uiux30-update-20261220/report.md) — PASS: fixed uiux29 updater worked end-to-end cleanly (uiux29 app/b → uiux30 app/a; available 4020021 → ready `新版本 uiux30 已就绪`; NO false error/new cmp; RIGHT+A → restart requested -> quit 75; app/a uiux30 seq30 b095fc1; started updated build uiux30 (notes) 19:54:05; normal 立即重启 exercised; trial/resume consumed; app.zip absent); What's New dialog `已更新到 Tern TV 2027.01.01 (uiux30)` both notes + marker + About Y → `更新内容 · uiux30` + second launch no auto notes; About 系统 `播放器 mpv v0.42.0 (custom build)` no UNKNOWN; diagnostics 19,894 B has custom label + raw `播放器原始版本: mpv v0.42.0-UNKNOWN`; watch/log/VOLUME smoke PASS; final state restored (app/a uiux30, app/b uiux29, base18). **uiux29 caveat resolved going forward; fixed updater validated end-to-end.** uiux29 is previous published unchanged (device PASS-with-caveat); uiux28 partial; uiux27 ALL PASS. **The fixed uiux29 updater worked end-to-end on uiux29→uiux30 (Task-97 PASS).** §5.2/§5.4 not requested/not implemented; §6 radio deferred (`radio-stations.m3u` untracked); §5 otherwise §5.1/§5.3 + earlier UX-Z toast. **Live title note:** corrected manually to exact title; body updated from GITHUB description. See [docs/uiux30-release.md](uiux30-release.md), [docs/selfupdate.md](selfupdate.md).

**uiux29 PUBLISHED 2026-12-20T01:12:30Z (2026-12-31; `Tern TV 2026.12.31`, uiux29, seq 29, final build commit `3a052e0`, build id `tern-tv-beta-20261231-uiux29`; release 489600798; tag `uiux29` = `8f5d383`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK all 104 covered files** (`python tools/add_spdx_headers.py --check`); glyphs 974/974/6588; **625 tests OK (18 skipped)** = 622 + 3. Content: update staging false-error fix — hash stub compare + stdout-OK parser; 3 new tests; no source/licence text change. Final full 299 / 27,851,264 B / `faad6bc3…f248`; lean 129 / 4,000,941 B / `24395051…e8e4`; update 894 B / `9cf5a84b…ab66`; SHA256SUMS 4,198 B / `4a6598ee…c3f6`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `8f5d383` (uiux29 run 50563582236, main run 50563580257; both success 2026-12-20T01:12Z); **uiux29 device validation (Task-92, verification/uiux29-update-20261219/report.md) — PASS-with-caveat: staging/recovery PASS (uiux28 app/a → uiux29 app/b; old uiux28 updater still shows false `更新未完成` / cmp error; staging committed; recovery via reconstructed resume_once → started uiux29 notes); What's New/About Y/second-launch/watch/modern log/VOLUME keys smoke PASS; fixed updater files (selfupdate.sh a1408590…, selfupdate.lua 45474dc2… match uiux29 zip) + sandbox PASS (rc0 stdout OK 44 B, stderr 0 B, stub 05d8f52a→96e2a6a4, zip consumed); final state restored. Normal 立即重启 from old uiux28 updater not exercised; fixed updater validated by files + sandbox + tests; future updates fixed; no unqualified uiux29 device PASS.**; uiux28 is previous published unchanged (device partial: feature checks PASS; update-UI anomaly fixed here); uiux27 ALL PASS history unchanged. **Caveat:** uiux28→uiux29 is still staged by old uiux28 updater; false `更新未完成` may appear even though staging commits; next launch applies uiux29. §5.2/§5.4 not requested/not implemented; §6 radio deferred (`radio-stations.m3u` untracked); §5 otherwise §5.1/§5.3 + earlier UX-Z toast. See [docs/uiux29-release.md](uiux29-release.md), [docs/selfupdate.md](selfupdate.md).

**uiux28 PUBLISHED 2026-12-20T00:50:16Z (2026-12-30; `Tern TV 2026.12.30`, uiux28, seq 28, final build commit `82999e3`, build id `tern-tv-beta-20261230-uiux28`; release 489588807; tag `uiux28` = `7339e91`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK all 103 covered files** (`python tools/add_spdx_headers.py --check`); glyphs 974/974/6588; **622 tests OK (18 skipped)** = 584 + 38 new. Content: modern log scroll; `VOLUME_UP`/`VOLUME_DOWN` bindings; §5.1 What's New; §5.3 7-day watch stats; no source/licence text change. Final full 298 / 27,835,753 B / `d82b74b5…708e`; lean 128 / 3,985,441 B / `84e2a9d0…b220`; update 919 B / `f8ab428d…3eaf`; SHA256SUMS 3,906 B / `5aa3527d…4a94`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `7339e91` (uiux28 run 50561520531, main run 50561517907; both success 2026-12-20T00:50Z); **uiux28 device validation (Task-88) partial: feature checks PASS; update-UI anomaly fixed in uiux29; no full uiux28 update PASS claimed**; uiux27 is previous published with device ALL PASS (Task-80); §5.2/§5.4 not requested/not implemented; §6 radio deferred (`radio-stations.m3u` untracked); §5 otherwise §5.1/§5.3 + earlier UX-Z toast. See [docs/uiux28-release.md](uiux28-release.md), [docs/audit6-remediation.md](audit6-remediation.md).

**uiux27 PUBLISHED 2026-12-19T22:18:06Z (2026-12-29; `Tern TV 2026.12.29`, uiux27, seq 27, final build commit `05fe3f8`, build id `tern-tv-beta-20261229-uiux27`; release 489497627; tag `uiux27` = `be0aa25`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; SPDX check OK all 100 covered files (`python tools/add_spdx_headers.py --check` OK); glyphs 974/974/6588; **584 tests OK (18 skipped)** = 576 + 8 migration tests. Content: T4/T5 boot migration for old-updater transitions (legacy `.selfupdate` zip/part cleanup; full-edition current `SOURCE-full.txt` → `SOURCE.txt` promotion); fixes uiux26 device T4/T5 FAIL (old uiux25 updater). Final full 297 / 27,813,308 B / `9d2b108d…771a`; lean 127 / 3,963,003 B / `29954b0a…c065`; update 907 B / `18722f0d…1821`; SHA256SUMS 3,616 B / `d976f908…6545`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `be0aa25` (uiux27 run 50546897038, main run 50546895021; both success 2026-12-19T22:18Z); **uiux27 device validation (Task-80, verification/uiux27-update-20261219/report.md) — ALL PASS: update PASS (uiux25 app/a → uiux27 app/b seq27 `05fe3f8`; pre-uiux26 tree restored; toast; resume/trial consumed; no fallback; About app/b uiux27); **T4 PASS** (`.selfupdate` only last_check/progress/update.json; app.zip absent; no *.part/full.zip/gate3a-mpv.old/SOURCE-full.staged; `cleaned legacy update leftovers: 1`); **T5 PASS** (`app/b/SOURCE.txt` and `SOURCE-full.txt` = Build uiux27 Variant full; viewer uiux27 full; `promoted SOURCE-full.txt for tern-tv-beta-20261229-uiux27`; base SOURCE stays uiux18); **T1 mono PASS** (8,405 B dither at t+0.2 s vs 2,388 B black at t+0.6 s; natural c→all 2.04 s, SND=0 c+1.47; any-key +0.53 s → SND=0 c+0.75/all gone c+1.21); **T3 PASS** (`alice`/`S3cr3tPw`/`TOKEN9`=0; URLs `http://line.example.tv:8080/…/*.ts`; 节目源 10 before/after; diag deleted); **T7 PASS** (About/viewer 90→95→90 stay; B closes); **UX-W PASS** (badge fits); **UX-Z PASS** (copy; fresh quit `最后：笑傲江湖`); final state five hashes OK; watch 174 s; settings mono/vol90/retro/both/sleep0; ES active brightness 204; no processes; uiux27 app/b, app/a uiux25, base uiux18; `.selfupdate` 907 B `18722f0d`; no app.zip; SOURCE uiux27 full.**; uiux26 is previous published (device partial: T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL — fixed here); §6 radio deferred; §5 not implemented except UX-Z toast. See [docs/uiux27-release.md](uiux27-release.md), [docs/audit6-remediation.md](audit6-remediation.md).

**uiux26 PUBLISHED 2026-12-19T21:53:49Z (2026-12-28; `Tern TV 2026.12.28`, uiux26, seq 26, final build commit `3d95d9a`, build id `tern-tv-beta-20261228-uiux26`; release 489481455; tag `uiux26` = `0af5f3c`):** no new third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; **SPDX check OK — all 100 covered files carry SPDX-License-Identifier** (`python tools/add_spdx_headers.py --check` OK); glyphs 974/974/6588; 576 tests OK (18 skipped). AUDIT-6 remediation T1–T7/UX-W–Z/hygiene; T5 adds `SOURCE-full.txt` (full-variant GPL source-availability text) to both zips and syncs full-edition `SOURCE.txt`; **§6 radio deferred — no radio source/`radio-stations.m3u` in the build; §5 not implemented except UX-Z toast.** Full 296 / 27,796,979 B / `7f4bd6ab…a23b`; lean 126 / 3,946,669 B / `c1fabb59…bc51`; update 986 B / `1f06b3c7…5009`; SHA256SUMS 3,325 B / `64652d9a…ef41`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `0af5f3c` (uiux26 run 50544459491, main run 50544457082; both success 2026-12-19T21:53Z). **Rebuild history:** initial 82db13e failed Linux CI on T5; fixed `ef43812`; rebuilt from `3d95d9a`; old release 489476167 removed. The **uiux26 device validation (Task-75) is partial:** update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4 cleanup FAIL (app.zip remains; old uiux25 updater) and T5 SOURCE FAIL (SOURCE.txt old uiux18; SOURCE-full.txt correct) — both fixed in uiux27 boot migration; no full uiux26 device PASS claimed. uiux25 is previous published. See [docs/uiux26-release.md](uiux26-release.md), [docs/audit6-remediation.md](audit6-remediation.md).

**uiux26 rebuild history:** initial 82db13e build failed Linux CI on T5; fixed `ef43812`; rebuilt from snapshot `3d95d9a`; old release 489476167 removed; final tag/main `0af5f3c` 21:53:49Z; CI green at `0af5f3c` (uiux26 run 50544459491, main run 50544457082; both success 2026-12-19T21:53Z); `ef43812` run 50544074550 success. Device validation partial (Task-75): update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL — fixed in uiux27 boot migration; no full uiux26 device PASS.

**uiux25 PUBLISHED 2026-12-19T18:46:04Z (2026-12-27; `Tern TV 2026.12.27`, uiux25, seq 25, final build commit `e52555f`, build id `tern-tv-beta-20261227-uiux25`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; SPDX **96 covered / 74 public** (`python tools/add_spdx_headers.py --check` OK); glyphs 974/974/6588; 510 tests OK (13 skipped); `test_uiux21_boot.py` 19 OK. Content: quit-sound skip-abort fix only (non-detached; `on_done`/`g.sound_done`; goodbye waits at `GOODBYE_MS` cap +600 ms; any-key/error abort kills the child) + tests/docs and uiux24 device-record correction. Final full 293 payload files / 27,770,398 B / `87f98f36…bf10`; lean 123 / 3,919,989 B / `68572097…f99a`; `tern-update.json` 897 B / `13590e5f…1302`; `SHA256SUMS` 3,034 B / `e0c4fe11…698d`; `--verify`/`--verify-update-json` OK. No uiux25 release/tag/published URL/CI/device claim yet; uiux24 is the previous published release. **uiux24 device record corrected (Task-61): update PASS; natural tail PASS; any-key skip FAIL — known defect in PUBLISHED uiux24, fixed in uiux25; old uiux23 natural also full; Task-54 cut/skip claims wrong.** See [README What changed in uiux25](../README.md), [docs/uiux25-release.md](uiux25-release.md), [docs/uiux24-release.md](uiux24-release.md).

**uiux24 PUBLISHED 2026-12-19T18:27:25Z (2026-12-26; `Tern TV 2026.12.26`, uiux24, seq 24, final build commit `3802f6c`, build id `tern-tv-beta-20261226-uiux24`):** no third-party component, runtime licence text, hardware bundle or source archive change; 21 application source modules; SPDX **96 covered / 74 public** (`python tools/add_spdx_headers.py --check` OK); 510 tests OK (13 skipped); glyphs 974/974/6588. Content is only the quit-sound natural-tail fix `605ff98` (now in uiux24 published; not in uiux23 published artifacts) plus version/docs. Final full 292 payload files / 27,758,484 B / `7edb03c1…97cf`, lean 122 / 3,908,064 B / `41fba23b…e7d8`, `tern-update.json` 867 B / `9caa27ef…0585`, `SHA256SUMS` 2,743 B / `53666e41…6c2c`; `--verify`/`--verify-update-json` OK. Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `6f02ff9` (uiux24 run 50523578190, main run 50523576530; both success 2026-12-19T18:27Z). **uiux24 device record corrected (Task-61): update PASS; natural tail PASS; any-key skip FAIL (known defect, fixed in uiux25 PUBLISHED 2026-12-19T18:46:04Z); old uiux23 natural also full; Task-54 cut/skip claims wrong.** uiux23 is the previous published release. See [README What changed in uiux24](../README.md), [docs/uiux24-release.md](uiux24-release.md) and [CHANGELOG.md](../CHANGELOG.md).

**uiux23 PUBLISHED 2026-12-19T17:06:27Z (2026-12-25; `Tern TV 2026.12.25`, uiux23, seq 23, final build commit `45d7970`, build id `tern-tv-beta-20261225-uiux23`):** no third-party component, runtime licence text, hardware bundle or source archive change; the two fixes are own code (`src/bootinfo.lua` battery per-node read; `src/about.lua` SOURCE runtime fallback). SPDX remains **96 covered / 74 public** (`python tools/add_spdx_headers.py --check` OK); 21 application source modules; 510 tests OK (13 skipped); glyphs 974/974/6588; final full 290 payload files / 27,737,640 B / `43161e49…8220`, lean 120 / 3,887,230 B / `58aad802…f7d7`, `tern-update.json` 897 B / `51b1eba6…15bf`, `SHA256SUMS` 2,452 B / `916b215c…a293`; `--verify`/`--verify-update-json` OK. **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `8f28200` (uiux23 run 50515080450, main run 50515078438; both success 2026-12-19T17:06Z). **uiux23 device validation PASS (2026-12-19): real uiux22→uiux23 update PASS; battery/SOURCE fixes PASS; all spot regressions PASS.** uiux22 is the previous published release. uiux22 device validation: update PASS; 6 PASS / 2 FAIL (battery row missing; SOURCE `Variant: lean`), both fixed and verified in uiux23 device PASS. See [README What changed in uiux23](../README.md), [docs/uiux23-release.md](uiux23-release.md) and [CHANGELOG.md](../CHANGELOG.md).

**uiux22 PUBLISHED 2026-12-19T16:47:05Z (2026-12-24; version 2026.12.24, uiux22, seq 22, build id `tern-tv-beta-20261224-uiux22`, final build commit `b5d5eeb`; release 489262205; tag `uiux22` = `84237a0`):** no third-party component, runtime licence text, hardware bundle or source archive change. SPDX remains **96 covered / 74 public** (`python tools/add_spdx_headers.py --check` OK); 21 application source modules; 510 tests OK (13 skipped); glyphs 974/974/6588. The `launch-about-mute/` reference mockups/prototypes are committed with SPDX headers (48 files, README, relative paths) and are not shipped; `LAUNCH-ABOUT-MUTE.md` is at repo root. Final full 289 payload files / 27,726,062 B / `e83445ad…5b11`, lean 119 / 3,875,652 B / `384aa409…1834`, `tern-update.json` 990 B / `3df7e05e…4ad5`, `SHA256SUMS` 2,161 B / `765c83ad…b349`; `--verify`/`--verify-update-json` OK. The 8 uiux21 device defects are fixed in uiux22; **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `84237a0` (uiux22 run 50513069458, main run 50513068558; both success 2026-12-19T16:47Z). The uiux21→uiux22 device validation (2026-12-19): update PASS; defect fixes 6 PASS / 2 FAIL (battery row missing; SOURCE still Variant: lean) — both fixed and verified in uiux23 device PASS.** uiux21 is the previous published release. See [README What changed in uiux22](../README.md), [docs/uiux22-release.md](uiux22-release.md) and [CHANGELOG.md](../CHANGELOG.md).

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
