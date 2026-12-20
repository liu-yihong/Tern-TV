# Tern TV — release / update notes style

These notes are the short Chinese lines in `tern-update.json` → `notes_zh`. The same lines are shown in the app's **available** dialog (before download), in **What's New** after the update, and from **About → 查看更新内容：Y**; reuse them in release notes. Write for the person deciding whether to update, not for the commit log.

Versions are **flight numbers** now: `26.12.20` (first flight of 20 Dec 2026), `26.12.20b` (second that day), `26.12.21` (next day). Use the flight number everywhere users see a version — **not `uiuxNN`** (that is a historical label; old records and rollback labels keep it). The scheme and first-flight record are in [VERSIONING.md](../reports/VERSIONING.md) and [docs/versioning.md](versioning.md).

## Rules

- **At most 3 lines (hard cap: <= 3).** The dialogs show at most the first three `notes_zh` lines. **Aim for about 30 Chinese characters per line (target ~<= 30)** — at most what fits on one dialog line at 1024×768. Two short lines are usually better than three long ones.
- **Say what the user notices or does**, not how it was fixed. Visible changes, a fixed symptom, or an action (重启、重新选择节目源). Leave out code, function names, file names, hashes, commit IDs, CI runs, seq/min_seq, `hash stub`, `stdout`, `selfupdate`, `manifest`, `bundle_id`.
- **Put the most important user-visible change first.** If the user must do something, give it its own short line. An optional `升级到 26.12.20。` line goes last.
- **No release internals:** no `PUBLISHED`, release IDs, asset counts, tag/build IDs, checksums or test counts. Those belong in the release record and CHANGELOG.
- **Include an old-updater warning when relevant.** If users on an older build will see a known false error or warning from their old updater, say so in plain language: which old version, what they may see, and what to do. Do not leave them guessing or make them think the update failed. Current case: `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` (scoped to uiux28-and-older; `min_seq` 18 still lets those versions update). Historical example (AUDIT-7 U3, for uiux28 → uiux29): `从 uiux28 更新时仍可能看到这条提示：重启 Tern TV 即可使用新版本。` The fixed uiux29 updater was validated end-to-end on uiux29 → uiux30, so that warning is not needed for later transitions.
- **`notes_zh` is the source of truth:** keep the same wording in What's New, the release notes and the GitHub release body. Use Chinese for `notes_zh`; plain full-width punctuation; no trailing blank line.

## Good examples

**26.12.20 — first flight (date-based versions; transition note + scoped old-updater line):**

1. `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。`
2. `关于页现在显示实际发布日期；同日再发版会带 b、c 等字母。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The first line is required for this one release: `26.12.20` looks older than `2027.01.07` but is newer (§5). The third line is the scoped old-updater warning.

**Historical examples (old `uiuxNN` labels; do not copy the old label style into new notes):**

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
- `uiuxNN` in new user-facing notes — new versions are flight numbers (`26.12.20`, `26.12.20b`, `26.12.21`…). Old labels are only for historical records and rollback targets.

## Where the notes are set

- When cutting: `python tools/build_release.py --cut --update-json --note-zh "…" --note-zh "…" [--note-zh "…"]` writes `notes_zh` to `release/tern-update.json`; `--cut` picks the next flight number, appends `release/cuts.txt` and writes `src/config.lua`. (Before flight numbers, notes were set on a normal build with `--update-json --note-zh`; the flags are the same.)
- `release/README.md` is the artifact/publish checklist; `release/tern-tv-26.12.20.release-notes.md` and `release/GITHUB_RELEASE_DESCRIPTION.md` are the longer pages that reuse these lines (first flight: PUBLISHED 2026-12-20T08:20:34Z; release 489830051; tag/main `v26.12.20` = `7557cf2`).
- Before publishing, test the dialog at 1024×768 (available, What's New, About Y) and confirm the three-line cap. Keep the old-updater paragraph next to the release's updating instructions when it applies.

## 5. One-time transition note — 26.12.20 is newer than 2027.01.07

- **For the first flight only:** start the notes with a line that says so, e.g. `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。` Users comparing the strings may otherwise think `26.12.20` is older.
- **Why updates still work:** the updater compares `seq` only; **26122001 > 36**, `min_seq` stays 18, and old uiux18–36 devices offer the update normally. Old devices show `label` from the manifest (`26.12.20`) in the new-version dialog.
- **Do not repeat this line every release.** `26.12.21` is plainly a later date than `26.12.20`; the transition line is only for the first flight (or if you ever need to explain the old→new map again). The old→new map lives in [CHANGELOG.md](../CHANGELOG.md).
- Keep `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。` scoped to uiux28-and-older while `min_seq` 18 allows those jumps; do not hint that all old versions need a restart.
