# Tern TV — release / update notes style

These notes are the short Chinese lines in `tern-update.json` → `notes_zh`. The same lines are shown in the app's **available** dialog (before download), in **What's New** after the update, and from **About → 查看更新内容：Y**; reuse them in release notes. Write for the person deciding whether to update, not for the commit log.

## Rules

- **At most 3 lines (hard cap: <= 3).** The dialogs show at most the first three `notes_zh` lines. **Aim for about 30 Chinese characters per line (target ~<= 30)** — at most what fits on one dialog line at 1024×768. Two short lines are usually better than three long ones.
- **Say what the user notices or does**, not how it was fixed. Visible changes, a fixed symptom, or an action (重启、重新选择节目源). Leave out code, function names, file names, hashes, commit IDs, CI runs, seq/min_seq, `hash stub`, `stdout`, `selfupdate`, `manifest`, `bundle_id`.
- **Put the most important user-visible change first.** If the user must do something, give it its own short line. An optional `升级到 uiuxXX。` line goes last.
- **No release internals:** no `PUBLISHED`, release IDs, asset counts, tag/build IDs, checksums or test counts. Those belong in the release record and CHANGELOG.
- **Include an old-updater warning when relevant.** If users on an older build will see a known false error or warning from their old updater, say so in plain language: which old version, what they may see, and what to do. Do not leave them guessing or make them think the update failed. Historical example (AUDIT-7 U3, for uiux28 → uiux29): `从 uiux28 更新时仍可能看到这条提示：重启 Tern TV 即可使用新版本。` The fixed uiux29 updater was validated end-to-end on uiux29 → uiux30, so that warning is not needed for later transitions.
- **`notes_zh` is the source of truth:** keep the same wording in What's New, the release notes and the GitHub release body. Use Chinese for `notes_zh`; plain full-width punctuation; no trailing blank line.

## Good examples

uiux29 — a short symptom line plus the old-updater warning:

1. `修复：更新完成后可能误报“更新未完成”。`
2. `从 uiux28 更新时仍可能看到这条提示：重启 Tern TV 即可使用新版本。`

uiux30 — user-visible change first, optional upgrade line last:

1. `播放器版本显示为“custom build”，不再出现 -UNKNOWN。`
2. `升级到 uiux30。`

## Avoid

- Developer wording / internals: `修复更新界面在校验阶段误报失败的问题：更新脚本改用哈希比较，并按标准输出判断成功。`
- More than 3 lines, or a line that wraps past one dialog row.
- Any `hash stub`, `stdout OK parser`, `selfupdate.sh`, commit, CI, release number, byte count or SHA-256.
- A false warning that only applies to an old updater (e.g. keep the uiux28 → uiux29 warning scoped to that transition).

## Where the notes are set

- When building: `python tools/build_release.py --update-json --note-zh "…" --note-zh "…"` (repeat `--note-zh` once per line; at most three) writes `notes_zh` to `release/tern-update.json`.
- `release/README.md` is the artifact/publish checklist; `release/*.release-notes.md` and `release/GITHUB_RELEASE_DESCRIPTION.md` are the longer user-facing pages that reuse these lines.
- Before publishing, test the dialog at 1024×768 (available, What's New, About Y) and confirm the three-line cap. Keep the old-updater paragraph next to the release's updating instructions when it applies.
