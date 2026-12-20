# Tern TV beta 2027-01-03 — uiux32: keep What's New after old-updater transition (full + lean)

**Prepared release notes — pre-build; not yet built or published.** No uiux32 zips, hashes, tag, release, CI run or device validation exist yet. **uiux31 remains the latest published release** (release 489638513; PUBLISHED 2026-12-20T02:24:58Z; tag `uiux31` = `fa11c40`; build `456f066`; hashes unchanged; **device validation PARTIAL, Task-106: update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on the old-updater transition; physical volume buttons not pressable; state restored**).

**Build (target):** `uiux32` — `Tern TV 2027.01.03 (uiux32)`; `Config.APP_SEQ = 32`; `min_seq` stays 18; build id `tern-tv-beta-20270103-uiux32`; final build commit/tag `uiux32` not created yet. Audit: [AUDIT-7.md](../AUDIT-7.md) · [remediation map](../docs/audit7-remediation.md) · [release record](../docs/uiux32-release.md); uiux31 device report: `verification/uiux31-update-20261220/report.md` (git-ignored).

## Update notes (exact `notes_zh`, also shown in the app)

1. `退出动画更顺，关于页提示更统一。`
2. `更新中途退出更安全，更新内容可随时回看。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](../docs/release-notes-style.md): at most 3 lines, about 30 characters each, what you notice or do, with an old-updater reassurance.

## What's fixed in uiux32

- **What's New stays readable after an update that was installed by an older updater.** On the uiux30→uiux31 device run (Task-106), the update was staged by uiux30's old stage-app, so no per-build notes file was written for the new slot. The notes showed at first via the old `update.json`, but a later check for an even newer version replaced that file, and About → `查看更新内容：Y` then had nothing to show. This is the one U7 gap.
- **uiux32 bootstrap fix:** on first start, before any newer update check, Tern TV snapshots a matching `.selfupdate/update.json` (the running build's own notes) into the new app copy as `WHATS_NEW.json` when that file is missing. The uiux31+ stage-app copy remains, so later transitions keep the notes in the slot; the bootstrap closes the older-updater gap. Log line: `saved slot whats new for <build>`.
- **No other UI changes vs uiux31:** U1 visible DOS 386 goodbye, U6 About footer parity, U2 `.staged`→`.ready` bundle safety, U5 async cleanup and the uiux31 layout all stay. No new hardware bundle, third-party component, licence or source archive change.

## Device status — uiux31 PARTIAL; uiux32 validation pending

**uiux31 (Task-106):** update PASS (clean uiux30 app/a → uiux31 app/b via fixed updater; ready/立即重启; no false error), What's New PASS, U6 PASS, U1 PASS (one intermediate wipe frame sampled; no flat blue), U5 PASS (128.5 MB dummy old bundle removed async; first screen responsive), U2 PASS (real `.staged` / `.ready` stage flow), smoke PASS; **U7 FAIL on uiux30→uiux31**; physical volume buttons could not be pressed (no operator; uinput only 90→95→90; no firmware volume daemon identified); state restored; uiux31 app/b installed. **No full uiux31 device PASS is claimed.**

**uiux32 planned (pending — no claim):** real uiux31 → uiux32 update; **U7 re-test**: `WHATS_NEW.json` present in the new slot after the old-updater transition (or bootstrap snapshot), a fake newer `update.json` must not remove About→Y → `更新内容 · uiux32`; second launch no auto notes; U1/U6/U5/U2 spot; physical volume buttons if an operator is available; state restore. Planned evidence `verification/uiux32-update-20261220/` or later dated dir (git-ignored). **Plan only.**

## Pending artifacts (none claimed yet)

- **No uiux32 zip, size, SHA-256, `SHA256SUMS` line, `tern-update.json`, tag, GitHub release, CI run or device PASS exists yet.** Planned set is the usual **9 assets = 7 uploaded + 2 auto**: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, reused old-name source archive (unchanged uiux16 bytes), and `tern-update.json` uploaded last. README (short) + INSTALL ship; `docs/` does not; README ≤16,384 B and INSTALL ≤60 lines are enforced by the build.
- **uiux31 remains the latest published release** (release 489638513; 2026-12-20T02:24:58Z; tag `uiux31` = `fa11c40`; build `456f066`; hashes unchanged; device PARTIAL as above). uiux30 previous published (ALL PASS Task-97; fixed uiux29 updater validated end-to-end; uiux29 caveat resolved going forward); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS.

## Limits / history

Update JSON is not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in/default OFF. §6 Beyond IPTV/radio deferred (`radio-stations.m3u` untracked/not committed); optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. Audit record: [AUDIT-7.md](../AUDIT-7.md), [audit7-evidence/](../audit7-evidence/), [audit7-ui-evidence.png](../audit7-ui-evidence.png). Previous release: [docs/uiux31-release.md](../docs/uiux31-release.md).
