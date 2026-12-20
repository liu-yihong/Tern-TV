# Tern TV beta 2027-01-03 — uiux32: keep What's New after old-updater transition (full + lean)

**Status: release prepared — awaiting publication.** Final artifacts are built and verified locally; **no uiux32 tag, GitHub release, published URL, CI run or device validation is claimed yet.** **uiux31 remains the latest published release** (release 489638513; PUBLISHED 2026-12-20T02:24:58Z; tag `uiux31` = `fa11c40`; build `456f066`; hashes unchanged; **device validation PARTIAL, Task-106: update/What's New/U6/U1/U5/U2/smoke PASS; U7 FAIL on the old-updater transition; physical volume buttons not pressable; state restored; uiux31 app/b**).

**Build:** `uiux32` — `Tern TV 2027.01.03 (uiux32)`; `Config.APP_SEQ = 32`; `min_seq` stays 18; build id `tern-tv-beta-20270103-uiux32`; **final build commit `3d40dca`**; target tag `uiux32` not created yet; bundle `e02791f8e6bf`; manifest created `2026-12-20T02:43:52Z`; VERSION `commit=3d40dca`. Audit: [AUDIT-7.md](../AUDIT-7.md) · [remediation map](../docs/audit7-remediation.md) · [release record](../docs/uiux32-release.md); uiux31 device report: `verification/uiux31-update-20261220/report.md` (git-ignored).

## Update notes (exact `notes_zh`, also shown in the app)

1. `退出动画更顺，关于页提示更统一。`
2. `更新中途退出更安全，更新内容可随时回看。`
3. `若更新时仍提示更新未完成，重启即可。`

Short, user-facing, per the [release-notes style](../docs/release-notes-style.md): at most 3 lines, about 30 characters each, what you notice or do, with an old-updater reassurance.

## What's fixed in uiux32

- **What's New stays readable after an update that was installed by an older updater.** On the uiux30→uiux31 device run (Task-106), the update was staged by uiux30's old stage-app, so no per-build notes file was written for the new slot. The notes showed at first via the old `update.json`, but a later check for an even newer version replaced that file, and About → `查看更新内容：Y` then had nothing to show. That is the one U7 gap.
- **uiux32 bootstrap fix:** on first start, before any newer update check, Tern TV snapshots a matching `.selfupdate/update.json` (the running build's notes) into the new app copy as `WHATS_NEW.json` when that file is missing, via atomic write; logs `saved slot whats new for <build>`. The uiux31+ stage-app copy remains, so later transitions keep the notes in the slot; the bootstrap closes the older-updater gap.
- **No other UI changes vs uiux31:** U1 visible DOS 386 goodbye, U6 About footer parity, U2 `.staged`→`.ready` bundle safety, U5 async cleanup and the matching layout all stay. No new hardware bundle, third-party component, licence or source archive change. **664 tests, OK (22 skipped)**; SPDX 108 covered.

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20270103-uiux32-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux32/tern-tv-beta-20270103-uiux32-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,478,820 B** | `12be0cc7fb8f3d10a98a2d961296f505655a9ffdafcfa445bfd0686f5188479e` |
| [`tern-tv-beta-20270103-uiux32-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux32/tern-tv-beta-20270103-uiux32-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,628,552 B** | `4a28826a4aac5b57355c022a4cfcf94c1b5c8e000f32a75e734793c79e1c85f4` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux32/tern-update.json) | update metadata: schema 1, seq 32, min_seq 18, tag-pinned uiux32 URLs, `bundle_id=e02791f8e6bf`, `published=2026-12-20T02:43:59Z` (build time) | **922 B** | `a66283c988b00833f6f5e0973cac99683d32c297281991bd7e4456eee438dc67` |
| [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux32/tern-tv-beta-20261218-uiux16-source.tar) | companion source archive — identical uiux16 bytes reused under the original filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` (**5,071 B**, sha256 `fb52c5b12a1e04c747381793ba4a3af9a604b31a6610d70836eaf6d8fcb073e0`) and the two zip `.sha256` sidecars (104 B each; full sidecar sha256 `7cf93c10244ce64c5845ed2b6403a7a124acbf714f8c3ece9d3e5a65e7ddef12`, lean sidecar sha256 `198d2136a4ccc1618e20d95656685083617f9f7b1d2aa22bafd5a28255aaadd4`) are attached. `SHA256SUMS` keeps all historical entries and appends the uiux32 full/lean/`tern-update.json` lines; `tern-update.json` now appears **fifteen** times: uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, uiux22 `3df7e05e…`, uiux23 `51b1eba6…`, uiux24 `9caa27ef…`, uiux25 `13590e5f…`, uiux26 `1f06b3c7…`, uiux27 `18722f0d…`, uiux28 `f8ab428d…`, uiux29 `9cf5a84b…`, uiux30 `1d99eab4…`, uiux31 `0b449a06…`, **uiux32 `a66283c9…` — use the uiux32 line**. Previous copies: 997 / 1,288 / 1,579 / 1,870 / 2,161 / 2,452 B (uiux18–uiux23), 2,743 B uiux24, 3,034 B uiux25, 3,325 B uiux26, 3,616 B uiux27, 3,906 B uiux28, 4,198 B uiux29, 4,489 B uiux30, 4,780 B uiux31; current is **5,071 B**. Local verification: `--verify` OK (**236 full / 66 lean payload files**); `--verify-update-json` OK; VERSION `commit=3d40dca`; manifest created `2026-12-20T02:43:52Z`. Both zips have **0 `docs/` entries** and ship README (4,772 B) + INSTALL (56 lines); full zip 238 / lean zip 68 entries. Reused old-name source archive and unchanged hardware bundle (`bundle_id e02791f8e6bf`). Release set: full zip, full sidecar, lean zip, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json` (upload last) = 7 uploaded + 2 auto = **9 assets**. **Tag, publication, anonymous-URL/digest checks, CI and device validation are still pending — nothing claimed yet.**

## Device status — uiux31 PARTIAL; uiux32 validation pending

**uiux31 (Task-106):** update PASS (clean uiux30 app/a → uiux31 app/b via fixed updater; ready/立即重启; no false error), What's New PASS, U6 PASS, U1 PASS (one intermediate wipe frame sampled; no flat blue), U5 PASS (128.5 MB dummy old bundle removed async; first screen responsive), U2 PASS (real `.staged` / `.ready` stage flow), smoke PASS; **U7 FAIL on uiux30→uiux31**; physical volume buttons could not be pressed (no operator; uinput only 90→95→90; no firmware volume daemon identified); state restored; uiux31 app/b installed. **No full uiux31 device PASS is claimed.**

**uiux32 planned (pending — no claim):** real uiux31 → uiux32 update; **U7 re-test**: `WHATS_NEW.json` present in the new slot after the old-updater transition (or bootstrap snapshot), a fake newer `update.json` must not remove About→Y → `更新内容 · uiux32`; second launch no auto notes; U1/U6/U5/U2 spot; physical volume buttons if an operator is available; state restore. Planned evidence `verification/uiux32-update-20261220/` or later dated dir (git-ignored). **Plan only.**

## Updating from uiux31

- **uiux31 → uiux32 (in-app; device validation pending):** 设置 → 维护 → 检查新版本 or About → 概览 → A; available dialog → 下载并安装 (app update is the lean zip, 3,628,552 B, sha `4a28826a…85f4`; update JSON 922 B, sha `a66283c9…dc67`) → ready → 立即重启. Expected `已更新到 Tern TV 2027.01.03 (uiux32)`; About shows app `uiux32`; the uiux31 app contains the fixed updater validated on uiux29→uiux30, so no old `更新未完成` false error is expected. **Not yet run on device — no uiux32 device PASS is claimed.**
- The third note line covers users whose older build's updater still shows a false `更新未完成`: the download has completed; restart Tern TV to use the new version. The fixed uiux29+ updater does not show that false error.
- **uiux29 or older:** use the same in-app path when `min_seq` permits (18); uiux17 and older install a full/lean zip manually per [deploy/INSTALL.txt](../deploy/INSTALL.txt). Keep a state backup and the previous zip.
- **Full vs lean:** full keeps hardware decode + runtime licence texts; lean has no `gate3a-mpv` and shows 硬件解码 不可用. Same docs-free payload sizing as uiux31 (236 / 66 payload).

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. §6 Beyond IPTV/radio deferred (`radio-stations.m3u` untracked/not committed); optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. **uiux31 is the latest published release** (release 489638513; 2026-12-20T02:24:58Z; tag `uiux31` = `fa11c40`; build `456f066`; device PARTIAL Task-106); uiux30 previous published (ALL PASS Task-97); uiux29 previous PASS-with-caveat history; uiux28 partial; uiux27 ALL PASS. Audit record: [AUDIT-7.md](../AUDIT-7.md), [audit7-evidence/](../audit7-evidence/), [audit7-ui-evidence.png](../audit7-ui-evidence.png). Previous release: [docs/uiux31-release.md](../docs/uiux31-release.md).
