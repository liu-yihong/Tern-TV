# Tern TV beta 2027-01-02 — uiux31: smoother goodbye, safer updates, What's New stays (full + lean)

**Release status: release prepared — awaiting publication.** Final artifacts are built and verified locally; **this release is not yet published, and no uiux31 tag, CI run or device result is claimed.** uiux30 remains the latest published release: [uiux30](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux30) — release **489620297**, PUBLISHED **2026-12-20T01:49:32Z**, tag `uiux30` = `1a357c1`, build `b095fc1`; hashes unchanged; **device validation ALL PASS (Task-97)**; fixed uiux29 updater validated end-to-end; uiux29 historical caveat resolved going forward.

**Build:** `uiux31` — `Tern TV 2027.01.02 (uiux31)`; `Config.APP_SEQ = 31`; `min_seq` stays 18; build id `tern-tv-beta-20270102-uiux31`; final build commit **`456f066`**; target tag `uiux31` not created yet; bundle `e02791f8e6bf`. Audit: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md) · [remediation map](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit7-remediation.md) · [release record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/uiux31-release.md) · [audit evidence](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png).

## Update notes (exact `notes_zh`, also shown in the app)

1. `退出动画更顺，关于页提示更统一。`
2. `更新中途退出更安全，更新后操作更跟手。`
3. `更新内容可随时回看；若仍提示更新未完成，重启即可。`

Written for users, per the [release-notes style](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md): at most 3 lines, ~30 characters each, what you notice or do, plus an old-updater reassurance.

## What's new

- **A smoother goodbye on DOS 386.** Pressing 退出 now visibly wipes the channel list to black from the top down before the terminal lines, instead of a short blue flash. Other themes unchanged.
- **About overview footer matches across themes.** Modern and retro both show `A 检查新版本`, `X 重播开机动画`, `Y 查看更新内容` (only when notes exist), `L1/R1 切换`, `B 返回` — B last. On DOS 386/amber/green/mono, Y now also opens the current build's update notes.
- **Quitting during a bundle update is safer.** A newly downloaded hardware bundle stays `.staged` until the app update has committed; the stub swaps it in only when `.ready`. Quit during `正在校验和安装…` and the next launch still runs the old app with the old bundle; retry to complete.
- **The first screen responds at once after a bundle update.** Old-bundle removal and legacy leftover cleanup run asynchronously, so keys are responsive on the first list screen.
- **Your What's New notes stay with the build.** A later check finding an even newer version no longer erases the notes for the build you are running; About → `查看更新内容：Y` still opens this build's notes.
- **Leaner downloads.** Internal `docs/` are no longer shipped; the README and INSTALL in the zip are short user pages (README 56 lines, INSTALL 56 lines), with release history kept in the repository CHANGELOG/docs.

## Downloads (tag-pinned; release prepared — not yet published)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20270102-uiux31-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux31/tern-tv-beta-20270102-uiux31-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,477,137 B** | `aab2fba813faef574258097ddfb61d717bcdd097989a11b21b307f2626e77aff` |
| [`tern-tv-beta-20270102-uiux31-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux31/tern-tv-beta-20270102-uiux31-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,626,857 B** | `e48bb297e1c003f4d274e49cbc75f5077cc2e23a3e60a82750d288ffeb950aec` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux31/tern-update.json) | update metadata: schema 1, seq 31, min_seq 18, tag-pinned uiux31 URLs, `bundle_id=e02791f8e6bf`, `published=2026-12-20T02:22:05Z` (build time) | **940 B** | `0b449a06ae2b81e5539faf7e9c93f176f0774fba1df80df5e47a3ab6b404ce6c` |
| [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux31/tern-tv-beta-20261218-uiux16-source.tar) | companion source archive — identical uiux16 bytes reused under the original filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` (**4,780 B**, sha256 `2af4781b098fb7b9df6720de23d8fe008f9648e9cb568b909d286db8dc982610`) and the two zip `.sha256` sidecars (104 B each; full sidecar sha256 `84207f8629e54580a2afaff993cc7e0140d03a6152471650d90dd0c54fb5bccb`, lean sidecar sha256 `9f06f77dc7d202ee1c98aa2f076837937efa3e39948bca1e6023631da5ad150b`) are attached. `SHA256SUMS` keeps all historical entries and appends the uiux31 full/lean/`tern-update.json` lines; `tern-update.json` appears **fourteen** times: uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, uiux22 `3df7e05e…`, uiux23 `51b1eba6…`, uiux24 `9caa27ef…`, uiux25 `13590e5f…`, uiux26 `1f06b3c7…`, uiux27 `18722f0d…`, uiux28 `f8ab428d…`, uiux29 `9cf5a84b…`, uiux30 `1d99eab4…`, **uiux31 `0b449a06…` — use the uiux31 line**. Previous copies: 997 / 1,288 / 1,579 / 1,870 / 2,161 / 2,452 B (uiux18–uiux23), 2,743 B uiux24, 3,034 B uiux25, 3,325 B uiux26, 3,616 B uiux27, 3,906 B uiux28, 4,198 B uiux29, 4,489 B uiux30; current is **4,780 B**. Local verification: `--verify` OK (**236 full / 66 lean payload files**); `--verify-update-json` OK; VERSION `commit=456f066`; manifest created `2026-12-20T02:21:58Z`. Both zips have **0 `docs/` entries** and ship README (4,772 B) + INSTALL (56 lines); full zip 238 / lean zip 68 entries. Reused old-name source archive and unchanged hardware bundle (`bundle_id e02791f8e6bf`). Release set: full zip, full sidecar, lean zip, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json` (upload last) = 7 uploaded + 2 auto = **9 assets**. **Tag, publication, anonymous-URL/digest checks, CI and device validation are still pending — nothing claimed yet.**

## Updating

1. **uiux30 → uiux31 (in-app; device validation pending):** 设置 → 维护 → 检查新版本 or About → 概览 → A; available dialog → 下载并安装 (app update is the lean zip, 3,626,857 B, sha `e48bb297…0aec`; update JSON 940 B, sha `0b449a06…ce6c`) → ready → 立即重启. Expected `已更新到 Tern TV 2027.01.02 (uiux31)`; About shows `uiux31`; the uiux30 app contains the fixed updater so no old `更新未完成` false error is expected. **Not yet run on device — no uiux31 device PASS is claimed.**
2. **If you are on an older build whose updater still shows a false `更新未完成`:** the download has completed; restart Tern TV to use the new version (the third note says the same). uiux29 and newer include the fixed updater.
3. **uiux29 or older:** same in-app path where `min_seq` permits (18); **uiux17 and older** install a full/lean zip manually — see [deploy/INSTALL.txt](https://github.com/liu-yihong/Tern-TV/blob/main/deploy/INSTALL.txt). Back up state and keep a previous zip.
4. **Full vs lean:** full keeps hardware decode + runtime licence texts; lean (no `gate3a-mpv`) shows 硬件解码 不可用. No new hardware bundle, third-party component or source archive in uiux31. Zips are smaller than uiux30 (full 236 / 27,477,137 B vs 300 / 27,870,353 B; lean 66 / 3,626,857 B vs 130 / 4,020,021 B) because internal docs are no longer shipped.
5. **Rollback:** in-app 设置 → 维护 → 回退到上一版本 when an older usable copy exists; manually reinstall a previous zip (remove `ports/tern-tv/app/` to return to the base install).

## Device validation plan — pending; no claim

1. **Update:** clean uiux30 → uiux31 via the fixed updater (available 3 notes → 下载 → ready → 立即重启); app/UI `uiux31` seq 31; no false `更新未完成`; trial/resume consumed; state restored. Planned evidence path `verification/uiux31-update-20261220/` or later dated dir (git-ignored).
2. **U1:** DOS 386 goodbye — list visibly wipes to black before the terminal; **U6:** modern/retro About footer parity and Y opens notes only when present.
3. **U2:** start a bundle update, quit during `正在校验和安装…`; next launch runs the old app **and** old bundle; retry to commit → new bundle + app.
4. **U5:** after a bundle update the first screen responds immediately; cleanup logs show async OK.
5. **U7:** What's New/About Y still shows this build's notes after a newer check overwrites `.selfupdate/update.json`.
6. **Physical volume buttons:** one press changes volume by exactly 5 %, no second firmware change; mute chord checked.
7. **Optional/deferred:** `radio-stations.m3u` playback is deferred and untracked; no radio source is added.

**Plan only — no uiux31 device result is claimed.**

## Limits / history

Update JSON is not signed (trust is HTTPS to GitHub plus a sha256 fetched over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. §6 Beyond IPTV/radio deferred (`radio-stations.m3u` untracked/not committed); optional issue QR not implemented; AUDIT-6 §5.2/§5.4 remain not requested/not implemented. README/INSTALL are now short shipped pages — release history belongs in CHANGELOG/docs, not there. **uiux30 is the latest published release** (release 489620297; 2026-12-20T01:49:32Z; tag `uiux30` = `1a357c1`; build `b095fc1`; device ALL PASS Task-97; hashes unchanged); uiux29 previous published (Task-92 PASS-with-caveat history; fixed updater validated end-to-end in uiux30); uiux28 partial history; uiux27 ALL PASS history. Audit record: [AUDIT-7.md](https://github.com/liu-yihong/Tern-TV/blob/main/AUDIT-7.md), [audit7-evidence](https://github.com/liu-yihong/Tern-TV/tree/main/audit7-evidence), [audit7-ui-evidence.png](https://github.com/liu-yihong/Tern-TV/blob/main/audit7-ui-evidence.png). Prepared notes: [release/tern-tv-beta-20270102-uiux31.release-notes.md](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20270102-uiux31.release-notes.md).
