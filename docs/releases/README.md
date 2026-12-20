# Tern TV — releases and history

**uiux33 release prepared — awaiting publication (target 2027-01-04, `Tern TV 2027.01.04 (uiux33)`, seq 33, min_seq 18, build id `tern-tv-beta-20270104-uiux33`, final build commit `432d63e`):** radio listening mode — filename convention (`radio`/`电台`/`广播`), dedicated full-screen modern+retro listening screen all 5 themes, now-playing metadata, radio hints/cards/`电台信息`/list wording, `曲` glyph; [radio-mode.md](../radio-mode.md) · [release record](../uiux33-release.md) · [notes](../../release/tern-tv-beta-20270104-uiux33.release-notes.md) · [radio-acceptance.md](../radio-acceptance.md). **695 tests OK (22 skipped); SPDX 111; glyphs 975/975/6587; tv 2,400.** Final artifacts verified: full 27,483,673 B / `9ac344e4…` (236 payload); lean 3,633,382 B / `a5cd7942…` (66 payload); update 971 B / `2013b26b…`; SHA256SUMS 5,362 B / `77450e98…`. **No uiux33 tag/release/published URL/CI/device/UX claim yet; radio-mode UX acceptance pending.**

**Latest published: uiux32 — Tern TV 2027.01.03 (U7 bootstrap: keep What's New after old-updater transition), published 2026-12-20T02:46:43Z (release 489650078; tag `uiux32` = `c6a4444`; CI green at `c6a4444`: uiux32 run 50572112174, main run 50572110147; both success 2026-12-20T02:46Z; anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified).** **uiux32 device validation (Task-110) — ALL PASS:** clean uiux31 app/b → uiux32 app/a; What's New 3 notes; app/a `WHATS_NEW.json` 922 B; **U7 bootstrap PASS** (delete → relaunch → recreate/log); **fake newer uiux33 `update.json` PASS** (About Y remains; Y → `更新内容 · uiux32` real notes); smoke PASS; state restored. **Physical volume buttons user-confirmed working** (the user physically pressed KEY_VOLUMEUP/DOWN after the device run; uinput injection 90→95→90; no firmware volume daemon). **uiux32 ALL PASS; uiux31 historical PARTIAL (U7 FAIL fixed in uiux32; U1/U6/U2/U5 PASS Task-106).** See the [uiux32 release record](../uiux32-release.md), [uiux32 release notes](../../release/tern-tv-beta-20270103-uiux32.release-notes.md), and [CHANGELOG.md](../../CHANGELOG.md). **uiux31 is the previous published release (2027.01.02, published 2026-12-20T02:24:58Z; device PARTIAL Task-106: update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition, fixed uiux32; physical volume buttons user-confirmed working; state restored).** **uiux30 is the earlier published release (2027.01.01, published 2026-12-20T01:49:32Z).** Download builds from [GitHub Releases](https://github.com/liu-yihong/Tern-TV/releases).

This folder keeps the long-form release history that used to fill the repo-root README:

- **[README-history.md](README-history.md)** — full snapshot of the old README at uiux30 (statuses, hashes, CI and device records); relative links adjusted for this folder. Historical; current state is in CHANGELOG/release records.
- **[install-history.txt](install-history.txt)** — old `deploy/INSTALL.txt` with per-release publication records and build notes. For install/update steps use [deploy/INSTALL.txt](../../deploy/INSTALL.txt).

## Release records

Newest first. Each record contains artifacts, hashes, what changed, verification and device status at that release.

- **uiux33** — 2027-01-04, **release prepared — awaiting publication** (final build commit `432d63e`; target seq 33 / `tern-tv-beta-20270104-uiux33`, bundle `e02791f8e6bf`; **no tag/release/published URL/CI/device/UX claim**): radio listening mode (full-screen modern+retro listening screen across 5 themes, now-playing metadata, radio hints/cards/`电台信息`/list wording, filename convention; 23-entry/9-group acceptance corpus). Final artifacts verified: full 27,483,673 B / `9ac344e4…` (236), lean 3,633,382 B / `a5cd7942…` (66), update 971 B / `2013b26b…`, SHA256SUMS 5,362 B / `77450e98…`; tests 695 OK (22 skipped), SPDX 111, glyphs 975/975/6587; app radio-mode UX acceptance pending: [record](../uiux33-release.md) · [radio-mode](../radio-mode.md) · [notes](../../release/tern-tv-beta-20270104-uiux33.release-notes.md) · [GITHUB body](../../release/GITHUB_RELEASE_DESCRIPTION.md)
- **uiux32** — 2027-01-03, PUBLISHED 2026-12-20T02:46:43Z, release 489650078, tag `uiux32` = `c6a4444` (U7 bootstrap after uiux31 device PARTIAL; build commit `3d40dca`; CI green at `c6a4444`; anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; device validation ALL PASS (Task-110; U7 bootstrap + fake-newer survival; smoke; state restored; physical volume buttons user-confirmed working — the user physically pressed KEY_VOLUMEUP/DOWN): [record](../uiux32-release.md) · [notes](../../release/tern-tv-beta-20270103-uiux32.release-notes.md) · full 236 / 27,478,820 B / `12be0cc7…479e`; lean 66 / 3,628,552 B / `4a28826a…85f4`; update 922 B / `a66283c9…dc67`; `SHA256SUMS` 5,071 B / `fb52c5b1…73e0`
- **uiux31** — 2027-01-02, PUBLISHED 2026-12-20T02:24:58Z, release 489638513, tag `uiux31` = `fa11c40` (AUDIT-7 U1–U7; build commit `456f066`; **device PARTIAL Task-106 — update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on old-updater transition, fixed uiux32; physical volume buttons user-confirmed working; state restored**): [record](../uiux31-release.md) · [notes](../../release/tern-tv-beta-20270102-uiux31.release-notes.md) · full 236 / 27,477,137 B / `aab2fba8…7aff`; lean 66 / 3,626,857 B / `e48bb297…0aec`; update 940 B / `0b449a06…ce6c`; `SHA256SUMS` 4,780 B / `2af4781b…2610`
- **uiux30** — 2027-01-01, published 2026-12-20T01:49:32Z: [record](../uiux30-release.md) · [notes](../../release/tern-tv-beta-20270101-uiux30.release-notes.md)
- **uiux29** — 2026-12-31, published 2026-12-20T01:12:30Z: [record](../uiux29-release.md) · [notes](../../release/tern-tv-beta-20261231-uiux29.release-notes.md)
- **uiux28** — 2026-12-30, published 2026-12-20T00:50:16Z: [record](../uiux28-release.md) · [notes](../../release/tern-tv-beta-20261230-uiux28.release-notes.md)
- **uiux27** — 2026-12-29, published 2026-12-19T22:18:06Z: [record](../uiux27-release.md) · [notes](../../release/tern-tv-beta-20261229-uiux27.release-notes.md)
- **uiux26** — 2026-12-28, published 2026-12-19T21:53:49Z: [record](../uiux26-release.md) · [notes](../../release/tern-tv-beta-20261228-uiux26.release-notes.md)
- **uiux25** — 2026-12-27, published 2026-12-19T18:46:04Z: [record](../uiux25-release.md) · [notes](../../release/tern-tv-beta-20261227-uiux25.release-notes.md)
- **uiux24** — 2026-12-26, published 2026-12-19T18:27:25Z: [record](../uiux24-release.md) · [notes](../../release/tern-tv-beta-20261226-uiux24.release-notes.md)
- **uiux23** — 2026-12-25, published 2026-12-19T17:06:27Z: [record](../uiux23-release.md) · [notes](../../release/tern-tv-beta-20261225-uiux23.release-notes.md)
- **uiux22** — 2026-12-24, published 2026-12-19T16:47:05Z: [record](../uiux22-release.md) · [notes](../../release/tern-tv-beta-20261224-uiux22.release-notes.md)
- **uiux21** — 2026-12-23, published 2026-12-19T08:18:01Z: [record](../uiux21-release.md) · [notes](../../release/tern-tv-beta-20261223-uiux21.release-notes.md)
- **uiux20** — 2026-12-22, published 2026-12-19T07:09:38Z: [record](../uiux20-release.md) · [notes](../../release/tern-tv-beta-20261222-uiux20.release-notes.md)
- **uiux19** — 2026-12-21, published 2026-12-19T06:47:46Z: [record](../uiux19-release.md) · [notes](../../release/tern-tv-beta-20261221-uiux19.release-notes.md)
- **uiux18** — 2026-12-20, published 2026-12-19T06:05:56Z: [record](../uiux18-release.md) · [notes](../../release/tern-tv-beta-20261220-uiux18.release-notes.md)
- **uiux17** — 2026-12-19, published 2026-12-19T05:04:30Z: [record](../uiux17-release.md) · [notes](../../release/tern-tv-beta-20261219-uiux17.release-notes.md)

Earlier notes (uiux16 and before) are in [release/](../../release/) and the full chronological log is in [CHANGELOG.md](../../CHANGELOG.md). For the old README text as written, including pre-uiux17 releases, see [README-history.md](README-history.md).

## Related records

- [docs/audit6-remediation.md](../audit6-remediation.md) — AUDIT-6 remediation map
- [docs/uiux32-release.md](../uiux32-release.md) — uiux32 published release record (latest published)
- [docs/uiux31-release.md](../uiux31-release.md) — uiux31 previous published release record (device PARTIAL)
- [docs/uiux30-release.md](../uiux30-release.md) — uiux30 previous published release record
- [docs/audit7-remediation.md](../audit7-remediation.md) — AUDIT-7 remediation map (U1–U7)
- [release/README.md](../../release/README.md) — release artifacts and current publish state
- [CHANGELOG.md](../../CHANGELOG.md) — all changes, newest first
