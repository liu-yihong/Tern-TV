# Tern TV beta 2027-01-02 — uiux31: smoother goodbye, safer updates, What's New stays (full + lean)

**Prepared release notes — pre-build; not yet built or published.** This is the working title/notes for uiux31; final hashes, sizes, assets and CI facts are added only after the build. **No uiux31 zips, hashes, tag, release, CI run or device validation exist yet.** uiux30 remains the latest published release (release 489620297; PUBLISHED 2026-12-20T01:49:32Z; tag `uiux30` = `1a357c1`; build `b095fc1`; hashes unchanged; **device validation ALL PASS, Task-97**).

**Build:** `uiux31` — `Tern TV 2027.01.02 (uiux31)`; `Config.APP_SEQ = 31`; `min_seq` stays 18; build id `tern-tv-beta-20270102-uiux31`; tag `uiux31` not created yet. Audit: [AUDIT-7.md](../AUDIT-7.md) · [remediation map](../docs/audit7-remediation.md) · [release record](../docs/uiux31-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `退出动画更顺，关于页提示更统一。`
2. `更新中途退出更安全，更新后操作更跟手。`
3. `更新内容可随时回看；若仍提示更新未完成，重启即可。`

These follow the short, user-facing [release-notes style](../docs/release-notes-style.md): at most 3 lines, about 30 characters each, what you notice or do, and a plain-language old-updater reassurance.

## What's new

- **A smoother goodbye on DOS 386.** Press 退出 on the DOS 386 theme: the channel list now visibly wipes to black from the top down before the terminal lines appear, instead of a short blue flash. Other themes are unchanged.
- **The About overview footer is the same in modern and retro themes.** Both show `A 检查新版本`, `X 重播开机动画`, `Y 查看更新内容` (only when there are notes), `L1/R1 切换`, `B 返回` — with B last. On DOS 386/amber/green/mono, Y now also opens the current build's update notes.
- **Quitting during a bundle update is safer.** The new hardware bundle is staged and is not swapped in until the app update has committed. If you quit during `正在校验和安装…`, the next launch still runs the old app with the old bundle; the update can be retried.
- **The first screen is responsive right after a bundle update.** Removing the old bundle and cleaning legacy update files now run in the background, so the first list screen responds to keys immediately.
- **Your What's New notes stay with the build.** A later check that finds an even newer version no longer replaces the notes for the build you are running: About → `查看更新内容：Y` still opens this build's notes.
- **Smaller, cleaner downloads.** Internal docs are no longer shipped in the zip, and the shipped README/INSTALL are short user pages (README 56 lines, INSTALL 56 lines). Release history stays in the repository's CHANGELOG/docs.

## Updating from uiux30

- **uiux30 → uiux31 (in-app; device validation pending):** 设置 → 维护 → 检查新版本 or About → 概览 → A; available dialog → 下载并安装 → ready → 立即重启. Expected toast/notes dialog `已更新到 Tern TV 2027.01.02 (uiux31)`; About shows app `uiux31`; the running uiux30 app contains the fixed updater validated on uiux29→uiux30, so no old `更新未完成` false error is expected. **Not yet run on device — no uiux31 device PASS is claimed.**
- The third note line covers users whose older build's updater still shows a false `更新未完成`: the download has completed; restart Tern TV to use the new version. The fixed uiux29+ updater does not show that false error.
- **uiux29 or older:** use the same in-app path when `min_seq` permits (18); uiux17 and older install a full/lean zip manually per [deploy/INSTALL.txt](../deploy/INSTALL.txt). Keep a state backup and the previous zip.
- **Full vs lean:** full keeps hardware decode + runtime licence texts; lean has no `gate3a-mpv` and shows 硬件解码 不可用. No new hardware bundle, third-party component or source archive in uiux31.

## Device validation plan — pending; no claim

1. **Update:** clean uiux30 → uiux31 via the fixed updater (available 3 notes → 下载 → ready → 立即重启); app/UI `uiux31` seq 31; no false `更新未完成`; trial/resume consumed; state restored. Planned evidence path `verification/uiux31-update-20261220/` or later dated dir (git-ignored).
2. **U1:** DOS 386 goodbye — list visibly wipes to black before the terminal; **U6:** modern/retro About footer parity and Y opens notes only when present.
3. **U2:** start a bundle update, quit during `正在校验和安装…`; next launch runs the old app **and** old bundle; retry to commit → new bundle + app.
4. **U5:** after a bundle update the first screen responds immediately; cleanup logs show async OK.
5. **U7:** What's New/About Y still shows this build's notes after a newer check overwrites `.selfupdate/update.json`.
6. **Physical volume buttons:** one press changes volume by exactly 5 %, no second firmware change; mute chord checked.
7. **Optional/deferred:** `radio-stations.m3u` playback is deferred and untracked; no radio source is added. **Plan only — no uiux31 device result is claimed.**

## Not yet claimed / pending

**No uiux31 zips, sizes, SHA-256 hashes, SHA256SUMS lines, published timestamp, tag, GitHub release, CI run or device PASS exist yet.** Planned release set is the usual **9 assets = 7 uploaded + 2 auto**: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, reused old-name source archive (unchanged uiux16 bytes), and `tern-update.json` **uploaded last**. The final release notes/body, hashes and checks are completed after the build. **uiux30 remains the latest published release with unchanged facts/hashes** (Task-97 device ALL PASS; fixed uiux29 updater validated end-to-end; uiux29 historical caveat resolved going forward; uiux28 partial history unchanged).

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. §6 Beyond IPTV/radio deferred (`radio-stations.m3u` untracked/not committed); optional issue QR not implemented; AUDIT-6 §5.2/§5.4 remain not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. Audit record: [AUDIT-7.md](../AUDIT-7.md), [audit7-evidence/](../audit7-evidence/), [audit7-ui-evidence.png](../audit7-ui-evidence.png). Previous release: [docs/uiux30-release.md](../docs/uiux30-release.md); [uiux29-release.md](../docs/uiux29-release.md).
