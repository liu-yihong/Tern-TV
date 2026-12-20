# Tern TV 26.12.20

_First flight: date-based versions (full + lean)._

**Status: first flight cut and built — pre-publish; not yet tagged or published.** No `v26.12.20` tag, GitHub release, live asset URLs, CI runs or device validation are claimed yet. `published=2026-12-20T08:14:01Z` in `tern-update.json` is the cut/build time, not a GitHub publication claim. **uiux36 remains the previous published release** (release 489780871; PUBLISHED 2026-12-20T06:55:43Z; tag/main `uiux36` = `5f7e1d0`; build `6456121`; CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219; **device validation Task-136 PASS with limits**). uiux35 previous (Task-128 ALL PASS); uiux34/33 historical PARTIAL.

**Identity:** version = label **`26.12.20`**; `Config.APP_VERSION = APP_BUILD = "26.12.20"`, `Config.APP_SEQ = 26122001`; **build id `tern-tv-26.12.20`**; **build commit `e59d472`**; `release/cuts.txt` = `[26.12.20]`; bundle `e02791f8e6bf`; `min_seq` stays **18**. Target tag **`v26.12.20`**; title **`Tern TV 26.12.20`**; asset URLs `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-tv-26.12.20-{full,lean}.zip` and `…/v26.12.20/tern-update.json`.

## What this is — flight numbers

This is the first release under [VERSIONING.md](https://github.com/liu-yihong/Tern-TV/blob/main/VERSIONING.md): the version is the **UTC date the release was cut**, not an invented counter. `26.12.20` is the first flight of 20 Dec 2026; a second release the same day is `26.12.20b`, then `c`…; next day is `26.12.21`. See [docs/versioning.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/versioning.md) for the full scheme, `--cut`/`--verify` usage, first-flight record and limits.

**`26.12.20` is NEWER than `2027.01.07 (uiux36)` even though it looks older.** The updater compares `seq` only: **26122001 > 36**; `min_seq` stays 18, so uiux18–36 devices offer the update normally. Old devices show `label` from the manifest (= `26.12.20`); old tags `uiux16`…`uiux36` are untouched. The old→new map is in [CHANGELOG.md](https://github.com/liu-yihong/Tern-TV/blob/main/CHANGELOG.md).

## Update notes (exact `notes_zh`, 3 lines)

1. `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。`
2. `关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The first line is the one-time transition note (26.12.20 vs 2027.01.07). The third is the **scoped** old-updater warning for uiux28-and-older; `min_seq` 18 still lets them jump to this flight. See [release-notes-style.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md) §5.

## What changed in 26.12.20

- **Versioning implementation (`e59d472`):** `tools/build_release.py` has `flight_seq`/`next_flight`, `--cut` (picks the next flight from git `v…` tags + `release/cuts.txt`, appends `cuts.txt`, writes `APP_VERSION`/`APP_BUILD`/`APP_SEQ` in `src/config.lua`, then builds `tern-tv-<version>`), flight `--verify` checks (valid date, `seq = YYMMDD×100 + flight`, build id/label, not an already-published tag, `seq` above the latest published release; `--allow-published` for re-verifying one's own tag; a >1-day `published`-vs-version-date warning is non-fatal), and the `release/cuts.txt` ledger. First cut: `26.12.20` / `26122001`.
- **Display migration:** `Util.flight_info`/`version_meta`; About shows the flight and published date (`发布于 2026-12-20`; `当天第 N 版` for b…z); update available/up-to-date/What's New/after-update/rollback/start log/boot lines use the flight version; diagnostics keep version, seq, build id and commit; old 4-digit rollback labels keep their legacy style. Dev/non-release builds report **`26.12.20+dev`** and `开发版 · 尚未发布` unless `APP_DIR/VERSION` matches the cut.
- **Tests / counts:** **775 tests OK (26 skipped on Windows; four shell-updater tests skip here and run on Linux CI)**; new `test_versioning.py` **18** + `test_versioning_ui.py` **17**; existing UI tests updated. **SPDX local 116 / clean tracked 94 after commit** (22 untracked `github-build/` scripts; historical 111 was a dirty-tree count); **glyphs 978/978/6585** (`期`/`构` promoted); 21 modules; `src/tv.lua` 2,400.
- **Release hygiene:** README minimal pointer updated (flight docs); **README 57 lines / 5,018 B**, **INSTALL untouched 56 lines / 3,476 B**; no release logs/hashes in README; `docs/` not shipped. No new third-party component, licence text, hardware bundle or source archive.

## Final artifacts (pre-publish; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-26.12.20-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-tv-26.12.20-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,493,503 B** | `4b97b3944aa861d2a61bab8fe7da2ee7e1d88d72ed365daa913b96ad1d7d8ae6` |
| [`tern-tv-26.12.20-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-tv-26.12.20-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv` | **3,643,233 B** | `868ce76b9e95144a937e54582b8068df8b5e49c558e9a672e6b44bc91c74289b` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20/tern-update.json) | update metadata | **981 B** | `733ba31c31cfdde8809caf41227dbbc95945268495ca92dc58a4f3b416a6e536` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**236 full / 66 lean payload files**; 238 / 68 entries incl. `manifest.json` + `manifest.sha256`; **0 `docs/` entries**); VERSION `build=tern-tv-26.12.20`, `seq=26122001`, `version=26.12.20`, `label=26.12.20`, `commit=e59d472`; manifest `created_utc=2026-12-20T08:13:55Z`; README **5,018 B / 57 lines**, INSTALL **3,476 B / 56 lines**.
- `tern-update.json`: schema 1, seq **26122001**, version **26.12.20**, label **26.12.20**, min_seq **18**, `published=2026-12-20T08:14:01Z` (cut/build time), `bundle_id=e02791f8e6bf`; tag-pinned `v26.12.20` URLs; exact notes. **`--verify-update-json` OK.**
- **`SHA256SUMS` now 6,502 B, sha256 `addffcc360b0d2d68f1b3247c9d0ae3c5b43b3f3dba89afaf5d9c46a3749e648`**: **67 lines** (actual count: 64 before + 3 appended); 20 `tern-update.json` lines ending `733ba31c`; old lines kept; first-flight full/lean/update appended. Sidecars 92 B: full `1644d8ef20ccaad9ec0e7537f1f52865dd065a370fbdd268ee7a089d0a011c7f`; lean `974f9d2c431f4ab0ed2c77ce092e34e37167902b4443bd16d3aae5b85c047238`. Source archive unchanged.
- **Target release set: 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 6,502 B, reused source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target tag `v26.12.20` is **not created yet**.

## Publication checklist (pending)

1. Create tag **`v26.12.20`** at the release commit (`e59d472`) and a draft GitHub release titled **`Tern TV 26.12.20`**; paste this description.
2. Upload the 7 assets: full zip (27,493,503 B, `4b97b394…8ae6`), full `.sha256` (92 B), lean zip (3,643,233 B, `868ce76b…289b`), lean `.sha256` (92 B), `SHA256SUMS` (6,502 B, `addffcc3…e648`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (981 B, `733ba31c…e536`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit v26.12.20 --draft=false --latest`; verify anonymous latest/download URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 26122001/version 26.12.20/bundle `e02791f8e6bf`; record CI runs at `e59d472`/the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No live/CI/device claim until then.

## Device validation — pending (no 26.12.20 PASS claimed)

1. Real uiux36 device update to `26.12.20` (seq 26122001 > 36, min_seq 18): About/available dialog shows `26.12.20`, the 3 notes incl. transition line, What's New, About Y; update.json 981 B / VERSION; old uiux36 slot stays rollback target with its old label.
2. About shows `Tern TV 26.12.20` + `发布于 2026-12-20` (and `当天第 N 版` only for b…z); dev harness shows `+dev` / `开发版`; rollback target labels remain legacy; boot/start log/diagnostics.
3. V3 stale `.staged` cleanup still works after the label/seq change; sequence migration on old uiux18–36 devices (`26122001 > 36`); state restore.

## Limits / history

Update JSON is not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in/default OFF. Radio mode is filename-convention only; V8 auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection and 20 px retro hint remain deferred from uiux36. Docs/fixtures repo-only; README/INSTALL short shipped pages, no release logs/hashes. `AUDIT-8.md`, `audit8-evidence/`, `audit8-ui-evidence.png` and `radio-stations.m3u` remain untracked and are not modified. **uiux36 is the previous published release** (release 489780871; PUBLISHED 2026-12-20T06:55:43Z; tag/main `5f7e1d0`; build `6456121`; CI green at `5f7e1d0`; device Task-136 PASS with limits). **26.12.20 is the first flight; tag/release/live URLs/CI/device checks are still pending — not yet published.**
