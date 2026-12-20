# Tern TV beta 2027-01-03 — uiux32: keep What's New after old-updater transition (full + lean)

**Prepared release description — pre-build; not yet published.** No uiux32 zips, hashes, tag, GitHub release, CI run or device PASS exist yet. **uiux31 remains the latest published release**: [uiux31](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux31) — release **489638513**, PUBLISHED **2026-12-20T02:24:58Z**, tag `uiux31` = `fa11c40`, build `456f066`; hashes unchanged; **device validation PARTIAL (Task-106): update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on the old-updater transition; physical volume buttons not pressable; state restored**. uiux30 is previous published (ALL PASS Task-97; fixed uiux29 updater validated end-to-end).

**Build (target):** `uiux32` — `Tern TV 2027.01.03 (uiux32)`; `Config.APP_SEQ = 32`; `min_seq` stays 18; build id `tern-tv-beta-20270103-uiux32`; final build commit/tag `uiux32` not created yet. Audit: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md) · [remediation map](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit7-remediation.md) · [release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux32-release.md) · [audit evidence](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png).

## Update notes (exact `notes_zh`, also shown in the app)

1. `退出动画更顺，关于页提示更统一。`
2. `更新中途退出更安全，更新内容可随时回看。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, plus an old-updater reassurance.

## What's fixed in uiux32

- **What's New stays readable after an update installed by an older updater.** On the real uiux30→uiux31 device run (Task-106), the update was staged by uiux30's old stage-app, so no per-build `WHATS_NEW.json` was written for the new slot. The notes initially showed via the old `update.json`, but a later check for an even newer version replaced it, and About → `查看更新内容：Y` then had nothing to show. That is the one U7 gap.
- **uiux32 bootstrap fix:** on first start, before any newer update check, Tern TV snapshots a matching `.selfupdate/update.json` (the running build's notes) into the new app copy as `WHATS_NEW.json` when missing, via atomic write; logs `saved slot whats new for <build>`. The uiux31+ stage-app copy remains for later transitions. **No other UI changes vs uiux31** — U1 visible DOS 386 goodbye, U6 About footer parity, U2 `.staged`→`.ready` bundle safety, U5 async cleanup and the matching layout all stay. No new hardware bundle, third-party component, licence or source archive change.

## Device status — uiux31 PARTIAL; uiux32 validation pending

**uiux31 (Task-106, `verification/uiux31-update-20261220/report.md`):** update PASS (clean uiux30 app/a → uiux31 app/b via fixed updater; ready/立即重启; no false error), What's New PASS, U6 PASS, U1 PASS (one intermediate wipe frame sampled; no flat blue), U5 PASS (128.5 MB dummy old bundle removed async; first screen responsive), U2 PASS (real `.staged` / `.ready` stage flow), smoke PASS; **U7 FAIL on uiux30→uiux31 (bootstrap gap fixed here)**; physical volume buttons could not be pressed (no operator; uinput only 90→95→90; no firmware volume daemon identified); state restored; uiux31 app/b installed. **No full uiux31 device PASS is claimed.**

**uiux32 planned (pending — no claim):** real uiux31 → uiux32 update; **U7 re-test**: `WHATS_NEW.json` present in the new slot after the old-updater transition (or bootstrap snapshot), a fake newer `update.json` must not remove About→Y → `更新内容 · uiux32`; second launch no auto notes; U1/U6/U5/U2 spot; physical volume buttons if an operator is available; state restore. Planned evidence `verification/uiux32-update-20261220/` or later dated dir (git-ignored). **Plan only.**

## Updating

1. **uiux31 → uiux32 (in-app; device validation pending):** 设置 → 维护 → 检查新版本 or About → 概览 → A; available dialog → 下载并安装 → ready → 立即重启. Expected `已更新到 Tern TV 2027.01.03 (uiux32)`; About shows `uiux32`; the uiux31 app contains the fixed updater (validated end-to-end on uiux29→uiux30), so no old `更新未完成` false error is expected. **Not yet run on device — no uiux32 device PASS is claimed.**
2. **If you are on an older build whose updater still shows a false `更新未完成`:** the download has completed; restart Tern TV to use the new version (the third note says the same). uiux29 and newer include the fixed updater.
3. **uiux29 or older:** same in-app path where `min_seq` permits (18); **uiux17 and older** install a full/lean zip manually — see [deploy/INSTALL.txt](https://github.com/liu-yihong/Tern-TV/blob/main/deploy/INSTALL.txt). Back up state and keep a previous zip.
4. **Full vs lean:** full keeps hardware decode + runtime licence texts; lean (no `gate3a-mpv`) shows 硬件解码 不可用. The zips stay docs-free with short README/INSTALL as in uiux31.
5. **Rollback:** in-app 设置 → 维护 → 回退到上一版本 when an older usable copy exists; manually reinstall a previous zip (remove `ports/tern-tv/app/` to return to the base install).

## Pending artifacts (none claimed yet)

- **No uiux32 zip, size, SHA-256, `SHA256SUMS` line, `tern-update.json`, tag, GitHub release, CI run or device PASS exists yet.** Planned set is the usual **9 assets = 7 uploaded + 2 auto**: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (keeps all history, appends uiux32 lines), reused old-name source archive (unchanged uiux16 bytes), and `tern-update.json` uploaded **last**; plus GitHub's 2 auto source archives. README (short) + INSTALL ship; `docs/` does not; README ≤16,384 B and INSTALL ≤60 lines are enforced by the build. Sizes, payload counts, SHA-256 values, `SHA256SUMS` size/hash and final `published` timestamp are written only after the build; then anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests, and CI at the release commit are verified before publication.

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. §6 Beyond IPTV/radio deferred (`radio-stations.m3u` untracked/not committed); optional issue QR not implemented; AUDIT-6 §5.2/§5.4 remain not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. **uiux31 is the latest published release** (release 489638513; 2026-12-20T02:24:58Z; tag `uiux31` = `fa11c40`; build `456f066`; hashes unchanged; device PARTIAL as above); uiux30 previous published (ALL PASS Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. Audit record: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md), [audit7-evidence](https://github.com/liu-yihong/Tern-TV/tree/main/audit7-evidence), [audit7-ui-evidence.png](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png). Prepared notes: [release/tern-tv-beta-20270103-uiux32.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270103-uiux32.release-notes.md).
