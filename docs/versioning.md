# Versioning — flight numbers in practice (first flight 26.12.20)

**Implemented 2026-12-20.** The scheme in [VERSIONING.md](../reports/VERSIONING.md) is live in the tools and display code, and the first flight **`26.12.20`** was **cut, built and PUBLISHED 2026-12-20T08:20:34Z** — release **489830051**, tag/main **`v26.12.20` = `7557cf2`** (build commit `e59d472`). `release/cuts.txt` records the cut. **Device validation Task-142 is PASS (2026-12-20; actual baseline restored; limits noted below — no open failures).** This page records the implementation, usage and the first flight.

## First flight — published record

| Item | Value |
|---|---|
| Version / label | **`26.12.20`** |
| `Config.APP_VERSION` / `APP_BUILD` | `26.12.20` / `26.12.20` (alias) |
| `seq` | **`26122001`** |
| Build id | **`tern-tv-26.12.20`** |
| Final build commit | **`e59d472`** |
| GitHub PUBLISHED | **2026-12-20T08:20:34Z** |
| Release | **489830051** |
| Tag / main | **`v26.12.20`** = **`7557cf2`** |
| CI at `7557cf2` | **tag run 50601227332**, **main run 50601058734** (both green, 2026-12-20T08:20Z) |
| Cut / update `published` field | **2026-12-20T08:14:01Z** (build/cut time; GitHub publication is 08:20:34Z) |
| `release/cuts.txt` | `26.12.20` (one version) |
| Manifest `created_utc` | `2026-12-20T08:13:55Z` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** (unchanged) |
| Full zip | `tern-tv-26.12.20-full.zip` — **27,493,503 B**, 236 payload files, sha256 `4b97b3944aa861d2a61bab8fe7da2ee7e1d88d72ed365daa913b96ad1d7d8ae6` |
| Lean zip | `tern-tv-26.12.20-lean.zip` — **3,643,233 B**, 66 payload files, sha256 `868ce76b9e95144a937e54582b8068df8b5e49c558e9a672e6b44bc91c74289b` |
| Update JSON | `tern-update.json` — **981 B**, sha256 `733ba31c31cfdde8809caf41227dbbc95945268495ca92dc58a4f3b416a6e536`; schema 1, seq 26122001, version/label 26.12.20, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-20T08:14:01Z` |
| Sidecars | 92 B each: full `1644d8ef20ccaad9ec0e7537f1f52865dd065a370fbdd268ee7a089d0a011c7f`; lean `974f9d2c431f4ab0ed2c77ce092e34e37167902b4443bd16d3aae5b85c047238` |
| Source archive | reused `tern-tv-beta-20261218-uiux16-source.tar` — 281,842,225 B / `0fee7eee…a3d2` (unchanged) |
| Tag / title | **`v26.12.20`** / **`Tern TV 26.12.20`** (live) |
| Live asset URLs | `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-tv-26.12.20-{full,lean}.zip`; `…/v26.12.20/tern-update.json`; `…/v26.12.20/SHA256SUMS` |
| `SHA256SUMS` | **6,502 B**, sha256 `addffcc360b0d2d68f1b3247c9d0ae3c5b43b3f3dba89afaf5d9c46a3749e648`; **67 lines**, 20 `tern-update.json` lines ending `733ba31c` (appended first-flight full / lean / update; old lines kept) |
| Live asset set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json`); the live API has **no auto source archives** — do not claim 9/auto assets |

`VERSION` in both zips: `build=tern-tv-26.12.20`, `seq=26122001`, `version=26.12.20`, `label=26.12.20`, `commit=e59d472`. Both zips verify OK (236 full / 66 lean payload files; 238 / 68 entries including manifest + manifest.sha256); **0 `docs/` entries**. README 5,018 B / 57 lines and INSTALL 3,476 B / 56 lines ship. `--verify-update-json` OK. **Live verification:** anonymous `/download/v26.12.20/` full/lean/update 200 + matching sha; `SHA256SUMS` 200 (6,502 B); source HEAD 200; latest/download JSON build `tern-tv-26.12.20`, seq 26122001, label 26.12.20, min_seq 18, full URL under `v26.12.20`.

**Exact update notes (`notes_zh`, 3 lines):**

1. `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。`
2. `关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The first line is the one-time transition note (26.12.20 looks older than 2027.01.07 but is newer); the third is the **scoped** old-updater warning for uiux28-and-older (`min_seq` 18 still lets them jump to the first flight). See [release-notes-style.md](release-notes-style.md) §5.

## Device validation — PASS (Task-142, 2026-12-20; limits noted)

**Evidence `verification/versioning-26.12.20-20261220/report.md` (git-ignored). Overall PASS — old uiux36 app/a → first flight app/b 26.12.20; actual pre-task baseline restored; 26.12.20 left in app/b.**

- **Update PASS (old updater uiux36 → 26.12.20):** old About `Tern TV 2027.01.07 (uiux36) · 完整版`; About A → old updater dialog **`新版本 26.12.20`** with 3 notes incl. the transition line; download 3.5 MB → ready → restart. **app/b `build=tern-tv-26.12.20 seq=26122001 version=26.12.20 label=26.12.20 commit=e59d472`**; app/a stays uiux36; stub runs app/b; `selfupdate: started updated build 26.12.20 (notes)`; old bundle cleanup OK; app/trial absent; no app.zip; lua_errors=0 hw_fallback=0 new_cmp=0. update.json **981 B `733ba31c…`**; app/b/WHATS_NEW.json **981 B same sha**; marker `tern-tv-26.12.20`; SOURCE app/b full; resume_once captured old uiux36 list.
- **What's New / About / diagnostics PASS:** `06` title **`已更新到 Tern TV 26.12.20`** (no uiux/parentheses) + exact 3 notes; About Y `更新内容 · 26.12.20`; `08` overview **`Tern TV 26.12.20 · 完整版`**, **`发布于 2026-12-20`**, `程序: app/b · 26.12.20` — no `uiux36`, no `2027.01.07`, no `+dev`; exported diagnostics line 34 **`版本详情: 26.12.20 · seq 26122001 · 构建 tern-tv-26.12.20 · commit e59d472`**; About latest actual **`已是最新版本 · 26.12.20`** (literal includes 版本; superset of the planned wording).
- **Rollback dialog PASS (cancelled):** `回退到 uiux36？` + `当前版本 26.12.20 将不再自动启动。` — old target keeps old label `uiux36` while current is `26.12.20`; B cancelled, no rollback; app/a uiux36 still, app/b still 26.12.20 seq 26122001.
- **Start log + second launch PASS:** start log **`Tern TV 26.12.20 start — source=/storage/roms/TV/radio-stations.m3u …`** (no `(uiux36)`); second launch boots straight to the list, **no auto What's New**, no new `started updated` line, marker remains `tern-tv-26.12.20`.
- **Spot radio/TV PASS:** radio-acceptance 23 channels/9 groups; **RP-AAC320** real ICY **`Parra for Cuva - Luhya`**; **SomaFM MP3 + PLS** full radio screen + waiting, `TernTV/1.0` UA (PLS 1100 ms); radio `vid="no"`; TV guovin_full 1584 channels → CCTV-1 video (1280×720 H.264, `vid="auto"`); `play_info=on` shows the TV overlay per actual baseline.
- **Final state PASS — actual baseline restored:** **actual pre-task state differed from the Task-136 snapshot:** settings **`932791e6…`**, source **`/storage/roms/TV/radio-stations.m3u`** (`f2556189…`), **`play_info=on`**, `watch 2026-12-20 seconds=28` + `history=2026-12-19=3590`, recents **`3660f2f6…`**, resume **`f5e8ba6f…`**. The run backed up/restored this **actual** state (backup sha **`35d5a24b…59fc`**) — not the old `8bdcec…`/`iptv4_2`/3590 snapshot; all five `sha256sum -c` checks OK; theme dos386, vol 70. Final: app/a uiux36, **app/b 26.12.20 seq26122001 commit e59d472**, base uiux18; update.json/WHATS_NEW 981 B `733ba31c…`; marker `tern-tv-26.12.20`; no app.zip; SOURCE app/b full; trial/bad/rolled/resume/gate3a-mpv.old absent; gate3a-mpv `e02791f8…` / 15 files; `radio-acceptance.m3u` 6,793 B `5a2520f5…`; `radio-stations.m3u` `f2556189…`; WAV hashes unchanged; ES active, brightness 204, no Tern/mpv/gptokeyb; no repo/git edits.
- **Limits / notes:** actual pre-task baseline was not the task-text snapshot; restored actual per report (a Task-136-snapshot restore would be a separate decision); About latest literal is `已是最新版本 · 26.12.20`; diagnostics version/seq/build/commit is in the exported diagnostics file (line 34) — the on-screen 系统 tab lists hardware/software fields + export hint; boot animation/DOS boot line was skipped for capture (start log verified); actual baseline restored, not the stale snapshot. **No open failures.**

## The scheme at a glance

- **Format:** `YY.MM.DD` + optional lower-case `b`–`z`; regex `^\d{2}\.\d{2}\.\d{2}[b-z]?$`. `26.12.20` is the first flight of 20 Dec 2026 (bare = flight 1); `26.12.20b` second; `26.12.21` next day. Lower-case only; `a` is not a valid suffix.
- **Date = UTC day the release was cut** (the build day). It matches `published` in `tern-update.json`. Publication may slip a day: keep the version, `published` records the real time; re-cut only if rebuilding.
- **A cut version is never reused**, even if unpublished. `release/cuts.txt` lists every cut (comments allowed); git tags `v<flight>` are the published record. Gaps are fine; max 26 flights per day.
- **`seq` is derived, not maintained:** `seq = YYMMDD × 100 + flight` (bare 1, `b` 2, … `z` 26). `26.12.20` → `26122001`; `26.12.20b` → `26122002`; `26.12.21` → `26122101`. A later date always wins; a later flight the same day wins.
- **Why it looks older:** `26.12.20` vs `2027.01.07`; `26.12.20` sorts before `2027.01.07` as text. The updater compares `seq` only: **26122001 > 36**. Don't "fix" the date to look larger.

## `--cut`: one command picks the version

From the repo root:

```sh
python tools/build_release.py --cut --update-json \
  --note-zh "版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。" \
  --note-zh "关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。" \
  --note-zh "从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。"
```

- `--cut` computes `next_flight()` from **git tags `v…` + `release/cuts.txt`** (not from `Config`), appends the chosen version to `release/cuts.txt`, writes `APP_VERSION`/`APP_BUILD`/`APP_SEQ` into `src/config.lua`, then builds `tern-tv-<version>-{full,lean}.zip` as `tern-tv-<version>`. The command above also writes `release/tern-update.json` with the three notes.
- `--dry-run` prints the chosen version/build id/seq and writes **nothing**. To preview: `python tools/build_release.py --cut --dry-run`.
- `--cut` cannot be combined with a positional `BUILD_ID`/`--build-id`, `--verify`, `--verify-update-json`, or a non-empty `TERN_BUILD_ID` env (`--cut` chooses the version/build id); it also refuses when the day's flights are exhausted.
- The cut itself is recorded even if the build is never published (`release/cuts.txt`); that is the point of rule 4. Commit `cuts.txt` with the release docs so the next cut sees it.
- First cut on 2026-12-20 produced **`26.12.20`** (`seq 26122001`): `release/cuts.txt` = `26.12.20`; `src/config.lua` now has `APP_VERSION = "26.12.20"`, `APP_BUILD = "26.12.20"`, `APP_SEQ = 26122001`.

## `--verify`: four flight checks (plus warnings)

`python tools/build_release.py --verify <zip>` and `--verify-update-json release/tern-update.json` apply these once the version is flight-shaped (`^\d{2}\.`; old 4-digit legacy versions keep their old verification without flight checks):

1. Version matches the regex and is a **real calendar date** (`26.02.30` rejected).
2. `seq == flight_seq(version)` and build id `tern-tv-<version>`; `label == version` where applicable.
3. Version is **not already a published tag** `v<version>`.
4. `seq` is higher than the **latest published release** (highest `v…` flight seq or legacy `uiuxNN` tag; legacy max was 36).

- **`--allow-published`** re-verifies an already tagged/published flight release: it skips the duplicate-tag check and excludes that version's own tag from the "latest published" comparison (so `v26.12.20` can be checked after creation).
- **Published-date warning (non-fatal):** if the `published` date differs from the flight version's date by more than one day, verify prints `WARNING: published date … differs from flight version date … by more than one day`; it does not fail the check.
- Other checks (unchanged): manifest/payload completeness and hashes, variant rules, bundle SHA256SUMS, `VERSION` vs `src/config.lua` (skip with `--no-config-check`), optional `--previous-update-json` seq-greater check, update JSON sizes/hashes/URLs/bundle_id. `--check-config` requires update JSON to match current config.
- Result on first flight: full/lean **VERIFY OK** (236 / 66 payload), **VERIFY UPDATE JSON OK** (`tern-tv-26.12.20 seq 26122001`). SHA lines were checked against `release/` files (20 update lines; historical lines kept).

## Identity, display and dev builds

- **Tag / assets / title:** tag **`v26.12.20`**, title **`Tern TV 26.12.20`**, asset URLs under `/releases/download/v26.12.20/…`; `releases/latest/download/tern-update.json` unchanged. Old tags `uiux16`…`uiux36` stay untouched.
- **`VERSION` / build id:** `tern-tv-26.12.20`; VERSION has `build`, `seq`, `version`, `label`, `commit`; `APP_BUILD` remains an alias of `APP_VERSION` (and the zip label), canonical build id is `tern-tv-<version>`.
- **Release identity:** a flight build is a **release** only when `APP_DIR/VERSION` matches the running version/build/seq (synthetic VERSION written by `--cut`/build). `Util.version_meta()` handles identity; `Util.flight_info()` parses dates/flights and supports `+dev` round-trip.
- **Dev builds:** a working-tree harness, hand-copied `src/`, or a missing/mismatched `VERSION` reports **`26.12.20+dev`** and About shows **`开发版 · 尚未发布`** (with `版本日期 2026-12-20`); `seq` stays the last cut (`26122001`). A test build cannot be mistaken for a published one. Old 4-digit versions are never dev-suffixed — rollback targets keep the legacy `2027.01.07 (uiux36)` style.
- **About:** `Tern TV 26.12.20 · 完整版`; below it `发布于 2026-12-20` (and `· 当天第 N 版` for b…z). Diagnostics keep version, `seq`, build id and commit. Boot lines show `26.12.20`; up-to-date / available / What's New / toast / after-update / start log use the flight version; rollback to an old target still shows its old label.
- **Old-device migration:** uiux18–36 compare `seq` with their own 18–36; `26122001 > 36`, `min_seq` stays 18; the stub accepts any digit string and shell `[ -gt ]` handles it (below 2³¹ until 2100). Old devices show `label` from the manifest, which equals `26.12.20`.

## Old → new map

The full label↔version map is in [CHANGELOG.md](../CHANGELOG.md) (`## Old → new version map`). Summary: `uiux16` = 2026.12.18, `uiux17` = 2026.12.19, `uiux18` = 2026.12.20, … `uiux29` = 2026.12.31, `uiux30` = 2027.01.01, … **`uiux36` = 2027.01.07 = published 2026-12-20**. The first flight `26.12.20` is a new identity, not a rename of uiux36; the previous published release remains uiux36. Old tags and old release records are historical and unchanged.

## Testing / counts (first flight)

- **775 tests, OK (26 skipped on Windows; four shell-updater tests skip here and run on Linux CI)** — full local suite; new `tests/test_versioning.py` **18** (math/vectors, cuts, `--cut` temp builds, verify/tamper/allow-published/published warning) and `tests/test_versioning_ui.py` **17** (flight_info/dev detection, About rows modern+retro, self-update messages, rollback, boot lines). Existing UI tests updated for flight display.
- **SPDX:** local working tree **116** covered files (tool reports OK on all 116; includes 22 untracked `github-build/` scripts); clean tracked basis **94 after commit** (92 previously tracked covered + 2 new test files). Historical 111 counts were dirty-tree measurements; see [audit8-remediation.md](audit8-remediation.md).
- **Glyphs 978 / 978 / 6585** — first-flight glyph changes promote `期`/`构` to unifont+fusion and drop those two from fallback; 21 application modules; `src/tv.lua` 2,400 lines. No new third-party component, licence text, hardware bundle or source archive.
- README **57 lines / 5,018 B** (cap 16,384; pointer minimal); INSTALL untouched **56 lines / 3,476 B**; both shipped short pages keep no release logs/hashes. `docs/` is repo-only.

## Limits / publication state

- **Published facts:** release **489830051**, PUBLISHED **2026-12-20T08:20:34Z**, not draft/prerelease, latest; live title `Tern TV 26.12.20`; tag/main `v26.12.20` = `7557cf2`; build `e59d472`; CI green at `7557cf2` (tag 50601227332, main 50601058734); **7 uploaded assets** (no auto source archives), all sizes/digests verified live. `published=2026-12-20T08:14:01Z` in `tern-update.json` is the cut/build timestamp; GitHub publication is 08:20:34Z. **Device validation Task-142 is PASS (update, What's New/About/diagnostics, rollback dialog, start log/second launch, radio/TV spots; actual baseline restored) — limits noted in the Task-142 section; no open failures.**
- `release/cuts.txt` is append-only history; never delete a cut to reuse a version. `--allow-published` is for re-verification only; it does not erase the duplicate-tag rule for new versions.
- The same-day letter scheme has at most 26 flights; `--cut` refuses after `z`. A version cut but not published still consumes its version. Publication date >1 day from version date is a warning only (rule 5).
- Old releases/notes/README logs remain historical and keep their old labels; no retroactive rename. `AUDIT-8.md`, `audit8-evidence/`, `audit8-ui-evidence.png` and `radio-stations.m3u` remain untracked. No code/tests/tools/SHA/sidecars/JSON/zips edits in this docs task beyond the cut already in the working tree; docs + `SHA256SUMS` + new release-note files are for commit.
- **Commit guide:** commit `VERSIONING.md`, `docs/versioning.md`, `docs/release-notes-style.md`, `docs/selfupdate.md`, this release's CHANGELOG/README/release body/notes/README/SHA changes, `release/cuts.txt` and the two `.zip.sha256` sidecars (plus existing code/tests/artifacts from the cut); do **not** commit `AUDIT-8.md` / `audit8-evidence/` / `audit8-ui-evidence.png` / `radio-stations.m3u`. Tag `v26.12.20` = main `7557cf2`; publication is recorded in [release/README.md](../release/README.md) and the live body in [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).

**Related:** [VERSIONING.md](../reports/VERSIONING.md) · [release-notes-style.md](release-notes-style.md) · [selfupdate.md](selfupdate.md) · [CHANGELOG.md](../CHANGELOG.md) · [release/README.md](../release/README.md) · [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md) · [docs/releases/README.md](releases/README.md) · [tests/README.md](../tests/README.md) · [audit8-remediation.md](audit8-remediation.md).
