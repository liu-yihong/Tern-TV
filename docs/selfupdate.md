# In-app updates (uiux19; first shipped in uiux18)

Status: **implemented for `uiux19`** (`Tern TV 2026.12.21`, `Config.APP_SEQ = 19`, `min_seq = 18`) — the uiux18 in-app update service plus the uiux19 **About check-in-place UX fix**. uiux19 is **built and release prepared — awaiting publication** (final build commit `8dca68c`; final hashes/release notes now exist; **not yet published**, no uiux19 CI run or device run claimed). The **planned uiux18→uiux19 in-app update rehearsal is pending**. `uiux18` was the first self-updating release (`Tern TV 2026.12.20`, `Config.APP_SEQ = 18`) and remains the latest published release until uiux19 ships; its published record is kept in [uiux18-release.md](uiux18-release.md). This is the user + architecture reference; [APP-UPDATE-GUIDE.md](../APP-UPDATE-GUIDE.md) is kept as the original design record (see "Differences from the design guide" below).

Tern TV can check GitHub Releases for a newer build, download and verify it, stage it in a spare app slot, and switch to it on the next start or a soft restart. It is separate from `自动更新节目源` (`autoupdate.lua` / `update_sources.sh`), which only refreshes channel sources. Channel sources, settings, favourites, hidden lines, recents, resume and logs stay in `ports/tern-tv/` (`Config.HOME`) and are never replaced by an app update.

## What the user sees

- **设置 → 维护** gains three rows, appended after the original rows (so existing indices stay stable):
  - **检查新版本** — value `检查` / `检查中…` / `有新版本 uiux19` / `已是最新 · uiux19` etc.; description `从 GitHub 发布页检查 Tern TV 新版本。`; A checks now.
  - **自动检查新版本** — on/off (default **on**, `app_update_check=1`); description `每天最多检查一次，只下载你确认的更新。`
  - **回退到上一版本** — shown only when an older usable copy exists; value is that copy's label; A asks `回退到 uiux18？` / `当前版本 uiux19 将不再自动启动。` and then marks the current build bad and soft-restarts.
- **关于 (About):** shows `程序: base · uiux19` or `程序: app/a · uiux19` / `app/b · uiux19` (the running slot). The hint row starts as `检查新版本：A` and **A now checks in place without leaving About** (uiux19): `正在检查新版本…`, then `已是最新版本 · uiux19` when current (no toast), or `有新版本 uiux19 · 按 A 查看` when an update is available. Closing an available/ready/downloading/error dialog opened from About returns to About; A reopens an available/ready dialog (no second check); an error shows its dialog and then leaves the error message on the About status line. B still leaves About; the footer still offers `A 检查新版本   B 返回`. Only the About path changed — 设置 → 维护 keeps the uiux18 behaviour and messages.
- **Main menu:** `设置 ●` appears only while an update is available or ready; nothing pops up during playback. An automatic check never interrupts playback.
- **Dialogs:** available (`新版本 uiux19`, up to three `notes_zh` lines, `下载 N.N MB`, optional `包含硬件解码组件更新`, buttons `稍后` / `下载并安装`); downloading (`正在下载 42% · B 取消`, then `正在校验和安装…`; B cancels); ready (`新版本已准备好。重启 Tern TV 即可使用（约 1 秒，会回到当前频道）。`, buttons `下次启动时` / `立即重启`); error (`更新未完成` + cause). Opened from About they close back to About (`有新版本 uiux19 · 按 A 查看` / `新版本已就绪 · 按 A 查看` / `正在下载新版本…` / error message); from 设置 → 维护 they keep the uiux18 return behaviour.
- **After restart:** the new copy skips the splash, reopens the channel/line that was playing (or the list), and shows `已更新到 Tern TV 2026.12.21 (uiux19)`. A failed trial shows `新版本启动失败，已恢复到 uiux19。`.

## How the service works

### Releases and `tern-update.json`

Each release publishes one extra fixed-name asset, **`tern-update.json`** (≤64 KB). The app fetches `https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-update.json` by default (`Config.UPDATE_URL` / `TERN_UPDATE_URL` can point elsewhere, e.g. a prerelease for testing). Schema 1:

```json
{
  "schema": 1,
  "build": "tern-tv-beta-20261221-uiux19",
  "seq": 19,
  "version": "2026.12.21",
  "label": "uiux19",
  "published": "2026-12-20T09:00:00Z",
  "min_seq": 18,
  "bundle_id": "e02791f8e6bf",
  "notes_zh": ["…"],
  "assets": {
    "lean": { "url": "https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-lean.zip", "size": 0, "sha256": "…" },
    "full": { "url": "https://github.com/liu-yihong/Tern-TV/releases/download/uiux19/tern-tv-beta-20261221-uiux19-full.zip", "size": 0, "sha256": "…" }
  }
}
```

The example has placeholder `size`/`sha256` values — the real ones are written by `--update-json` from the final zips (see [Building and releasing](#building-and-releasing)).

- Only the integer **`seq`** is compared (`Config.APP_SEQ`; never compare labels). `min_seq` is the oldest build that can self-update directly; for the first self-updating release (uiux18) **`min_seq = 18`** — uiux17 and older are told to install manually once. `min_seq` stays 18 for later releases; it is not the same as the current `seq` (uiux19 is `seq = 19`, `min_seq = 18`).
- **Asset URLs are tag-pinned** (`releases/download/<label>/…`), not `latest/download/…`, so a release published mid-download cannot mix a JSON from one release with a zip from another.
- **`bundle_id`** is the first 12 hex characters of `sha256(shipped gate3a-mpv/SHA256SUMS)`. That file is the **filtered** copy in the zip (the build removes excluded probe/sample entries), which is exactly what `run.sh` hashes on the device; for the unchanged uiux16→uiux19 hardware bundle it is **`e02791f8e6bf`**. (The `cf9950a4…` prefix of `gate3a-mpv.tar.gz` is not the bundle id.)
- **Assets plan:** the **lean zip is the app update for everyone** (it carries all Lua code/assets, no `gate3a-mpv`). A **full** edition downloads the 27 MB full zip **only when `bundle_id` differs from the running `TERN_BUNDLE_ID`**; when the bundle is unchanged, a full install also downloads only the lean zip. `assets.full` must still be present in the JSON.
- The **source archive is the unchanged uiux16 archive bytes, reused under the original filename** `tern-tv-beta-20261218-uiux16-source.tar`: it was attached to the uiux18 release too and is the archive to reuse for uiux19 (still no new-named source tar or source sidecar), so the `latest/download/tern-tv-beta-20261218-uiux16-source.tar` URL in the zips' `SOURCE.txt` keeps resolving. The hardware bundle and third-party source inputs are unchanged.

### Slots, the stub and `VERSION`

```text
/storage/roms/ports_scripts/tern-tv.sh      stub launcher (ES entry; stable)
/storage/roms/ports/tern-tv/                GAMEDIR = TERN_HOME (state, logs, settings)
  VERSION run.sh selfupdate.sh src/ assets/ fonts/ …   base copy (manual zip install)
  gate3a-mpv/                              one shared bundle (full edition)
  app/a/  app/b/                           update slots (same shape as base, no gate3a-mpv)
  app/trial  app/bad  app/rolled_back  app/stub.log
  .selfupdate/  update.json app.zip full.zip progress cancel last_check resume_once
```

- **Stub (`deploy/stub.sh` → `ports_scripts/tern-tv.sh`)** runs the newest usable copy: highest `seq` among `app/a`, `app/b` and the base, skipping builds listed in `app/bad`. A manual zip install with a newer `VERSION` therefore wins on its own; to downgrade manually, remove `app/`.
- **`run.sh` (`deploy/tern-tv.sh` → `ports/tern-tv/run.sh`)** is the real mpv launcher, now slot-aware: `GAMEDIR=${TERN_GAMEDIR:-…}`, `APP_DIR=${TERN_APP_DIR:-$GAMEDIR}`, uses `$APP_DIR` for `--script`, `--input-conf`, `-c tern.gptk` and the per-run fontconfig file; exports `TERN_APP_DIR` and `TERN_BUNDLE_ID`. State stays in `$GAMEDIR` / `TERN_HOME`. On `mpv exit rc=75` it exits 75 *before* the crash/fallback handling so the stub can start the new copy; the EXIT trap still cleans gptokeyb/backlight first.
- **`VERSION`** is generated into both zips: `build=<requested build id>`, `seq=<Config.APP_SEQ>`, `version=<Config.APP_VERSION>`, `label=<Config.APP_BUILD>`, `commit=<TERN_COMMIT or git short HEAD>`. The stub and `selfupdate.lua` use the full `build` id for `trial`/`bad`/`resume_once` and the label for display.
- **Bundle swap:** `stage-bundle` puts a complete new tree at `gate3a-mpv.new/` and touches `.ready`; the stub swaps it in only while no mpv runs, keeping the old tree as `gate3a-mpv.old` until the next update.
- **Trial/rollback:** `stage-app` writes `app/trial` (`<build>`, attempts 0) after the one-directory-rename commit. Each stub run increments attempts; if the build has not removed `trial` via `on_started()` before the third attempt, the stub appends the build to `app/bad`, writes `app/rolled_back`, and picks the next-newest copy. `on_started()` consumes `rolled_back` and toasts the rollback. The manual `回退到上一版本` row adds the current build to `app/bad` and asks the stub to restart (rc 75). `app/bad` is respected until the user removes/edits it (manual downgrade = remove `app/`).
- **The running copy is never modified.** `stage-app` chooses the other slot (`app/b` when running from `app/a`, etc.) or the lower-seq/empty slot when running from base, unpacks to `.selfupdate/x`, verifies, then commits by rename. The commit point is one directory rename; a power cut leaves only an ignored `*.new` tree.

### `selfupdate.sh` (in each copy, next to `update_sources.sh`)

CLI: `check <out.json>` · `fetch <url> <size> <sha256> <out>` · `stage-app <zip> <build> <seq>` · `stage-bundle <zip> <bundle_id>`. It writes `$SU_DIR/progress` (`BYTES <done> <total>` or `STEP <name>`), honours a `cancel` file, and prints a final `OK …` or `FAIL <reason>` line. `progress`/`cancel`/`last_check` are in `$HOME/.selfupdate`.

- `fetch` accepts only `https://github.com/liu-yihong/Tern-TV/releases/download/…` (curl `--proto =https`, HTTPS redirects; curl first, wget fallback, resumable `.part`), checks free space (~3× size), size and sha256; `TERN_SELFUPDATE_ALLOW_HTTP=1` exists **for tests only**.
- `stage-app` refuses absolute/`..` zip paths (`unzip -l | awk 'NR>3 {print $4}'`), unpacks, verifies every `ports/tern-tv/` file except `gate3a-mpv/` with `sha256sum -c -` against the zip's `manifest.sha256`, requires `run.sh`, `src/tv.lua`, `selfupdate.sh`, `VERSION`, checks `build=`/`seq=` against the JSON, then commits the slot, writes `trial`, and replaces the stub only if it changed (rename).
- `stage-bundle` verifies `manifest.sha256` for `ports/tern-tv/gate3a-mpv/`, checks `sha256(gate3a-mpv/SHA256SUMS)[:12] == bundle_id`, and stages `gate3a-mpv.new/.ready`. This path is used only when a full edition sees a different bundle id; a lean install never fetches the bundle.

### Lua side (`src/selfupdate.lua`)

`require('selfupdate').new(Ctx)` owns `state.selfUpdate` (`phase`: `idle|checking|available|downloading|ready|error|latest`, `msg`, `dialog`, `title`, `lines`, `buttons`, `index`, `slot`). It exposes `check`, `manual_check` (takes `from_about`), `download`, `cancel`, `restart_now`, `rollback`, `on_started`, `maybe_auto_check`, `has_update_badge`, `check_value`, `about_hint`, `older_copy`, `slot_label`, `pending_restart`.

- **Check:** validates JSON/schema/int seq/assets, compares `seq` then `min_seq`, builds the plan (`edition()` = full only when `TERN_HWDEC_BUNDLE=1`), logs `selfupdate: available build=… bytes=…`. Manual checks show dialogs; automatic checks only set the badge/status; bad JSON, network errors and invalid assets are readable errors that leave the current version untouched. `manual_check(true)` (About) keeps `state.about` set and reports in place via `about_hint`; the maintenance path (`manual_check()` from the settings row) is unchanged.
- **Download:** `fetch` app fetch → `stage-app` → (full plan only) `fetch` full → `stage-bundle`; polls `.selfupdate/progress` every 0.5 s; B/`x` during downloading writes `cancel`; errors map to `已取消下载。`, `存储空间不足…`, or `下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。`.
- **Restart:** `restart_now` writes `.selfupdate/resume_once` (`build`, `key`/`group`/`line` or `list`), saves settings/playback state, then `mp.command('quit 75')`; `on_started()` skips the splash when `pending_restart()`, removes the matching `trial`, consumes `rolled_back` (toast, skip resume), and for a matching `resume_once` reopens the channel/line and toasts the update.
- **Auto-check:** `maybe_auto_check()` runs 15 s after boot when `app_update_check` is on (`TERN_SELFUPDATE_AUTOCHECK=0` disables for tests), only when not playing and not source-update busy, at most once per 24 h (`last_check`; negative age counts as due) and not while a check/download/available/ready state is active. It never pops a dialog or interrupts playback.

### Settings / keys / About

- Maintenance rows are appended after `hidden_lines` in both renderers, preserving the original row indices: `检查新版本`, `自动检查新版本`, optional `回退到上一版本`. `app_update_check` defaults to on and is saved as `app_update_check=1|0`; reset-to-defaults restores it to on.
- Update dialog keys: LEFT/RIGHT/UP/DOWN toggle the two buttons; A (`c`/ENTER) confirms (`下载并安装`, or `立即重启` when ready); B (`x`/`q`) on available/ready closes with `稍后`/`下次启动时`; while downloading B cancels; on error A/B closes. A dialog opened from About closes back to About; the available/ready dialog can be reopened from About with A without repeating the check. The maintenance path keeps the existing settings-message/toast return.
- About (modern + retro), **uiux19 change:** `程序: <base|app/a|app/b> · uiux19` and a dynamic hint row (`about_hint()`), starting at `检查新版本：A`; the footer still offers `A 检查新版本   B 返回`. A (`c`/ENTER) checks **in place** (`SelfUpdate.manual_check(true)`; `state.about` stays set, no toast, no return to the menu): `正在检查新版本…` → `已是最新版本 · uiux19` when current, or `有新版本 uiux19 · 按 A 查看` when available; ready shows `新版本已就绪 · 按 A 查看`, downloading `正在下载新版本…`, and an error leaves its message on the status line after its dialog closes. B (`x`/`q`) still leaves About. See `src/selfupdate.lua::about_hint`; only the About path changed.
- The main-menu `设置 ●` badge appears only for `available`/`ready`.

## Building and releasing

**Final uiux19 artifacts (build commit `8dca68c`; release prepared — awaiting publication; not yet published; no uiux19 CI/device run claimed):** full zip **275 payload files, 27,645,858 B, sha256 `133aab975042da7e594aa9bdbd289e3058e3bd8f4c75951167a8db9c98644125`**; lean zip **105 payload files, 3,795,478 B, sha256 `d30f6e787ca61d822b3de3be6913c2fae4232ea9c2468dbd96231c9c83210d54`**; `tern-update.json` **914 B, sha256 `33b75f5cec28f5e180bc7d9eb38a0f081c2d6a7fd120c045f3eb3a4a4f0e6c09`** (`published=2026-12-19T06:43:43Z` build time; `seq=19`, `min_seq=18`, `bundle_id=e02791f8e6bf`; the two `notes_zh` are in the JSON); `SHA256SUMS` **1,288 B** (appends uiux19 full/lean/`tern-update.json`; old lines and old source line kept — `tern-update.json` appears twice: `1b16e638…` uiux18, `33b75f5c…` uiux19); reused old-name source archive 281,842,225 B / sha256 `0fee7eee…30a3d2`. Final zips are `--verify` OK and the JSON is `--verify-update-json` OK. The command below is the published uiux18 example; the uiux19 build used the same flags with `--build-id tern-tv-beta-20261221-uiux19`, `--published "2026-12-19T06:43:43Z"`, `--min-seq 18` and the two uiux19 notes. uiux19 has no device run yet — the planned uiux18→uiux19 in-app update rehearsal is pending. See [uiux19-release.md](uiux19-release.md) and [the uiux19 release notes](../release/tern-tv-beta-20261221-uiux19.release-notes.md).

`tools/build_release.py` writes `ports/tern-tv/VERSION` into both variants from `src/config.lua` (`APP_VERSION`, `APP_BUILD`, `APP_SEQ`) and maps `deploy/stub.sh` → `ports_scripts/tern-tv.sh`, `deploy/tern-tv.sh` → `ports/tern-tv/run.sh`, `deploy/selfupdate.sh` → `ports/tern-tv/selfupdate.sh`. `--verify` checks VERSION content/build, the new required arcs, exec bits and the existing manifest/variant/bundle checks; pre-uiux18 zips (no VERSION/run.sh/selfupdate.sh) still verify via the legacy layout, and `--verify` accepts `--no-config-check` and `--previous-update-json PATH` for parameterised config/seq checks.

```sh
# from the repo root; set the source-archive URL/sha/contact for the build
export TERN_COMMIT="$(git rev-parse --short HEAD)"   # optional: overrides VERSION commit
export TERN_SOURCE_URL="https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar"
export TERN_SOURCE_SHA256="0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2"
export TERN_CONTACT="https://github.com/liu-yihong/Tern-TV/issues"
python tools/build_release.py --variant both --build-id tern-tv-beta-20261220-uiux18 \
  --update-json --published "2026-12-19T06:01:48Z" \
  --note-zh "新增应用内更新：设置 → 维护 → 检查新版本（关于页按 A 也可检查）。" \
  --note-zh "下载完成后可立即重启或下次启动生效；启动失败自动回退上一版本。"
python tools/build_release.py --verify release/tern-tv-beta-20261220-uiux18-full.zip
python tools/build_release.py --verify release/tern-tv-beta-20261220-uiux18-lean.zip
python tools/build_release.py --verify-update-json release/tern-update.json
# later releases: add --previous-update-json /path/to/previous/tern-update.json
```

`--update-json` is **opt-in** and needs both zips + sidecars in `--out-dir` (default `release/`). It writes `release/tern-update.json` from the actual files: `build` = requested id, `seq/version/label` from config (uiux19: 19 / 2026.12.21 / uiux19; uiux18 was 18 / 2026.12.20 / uiux18), UTC `published` (default now or `--published`), `min_seq` (18 or `--min-seq` / `TERN_MIN_SEQ`), `bundle_id` from the **filtered** shipped `gate3a-mpv/SHA256SUMS` (`e02791f8e6bf` for the unchanged bundle), `notes_zh` (`--note-zh`, repeatable; up to the first three shown), and tag-pinned `assets.lean/full` URLs with real `size`/`sha256`. The default build (no flag) writes no JSON. `--verify-update-json` checks schema/types, UTC `published`, tag-pinned URLs, zip sizes/sha256, `bundle_id`, optional `--check-config` and `--previous-update-json` (`seq` strictly greater).

**Published uiux18 record (history; commit `cb4ec27`):** full zip **274 payload files, 27,632,145 B, sha256 `80b058a29a458766410ffaf4bfe39c944927ad3d6fad9d3e7b3dec990df4b12a`**; lean zip **104 payload files, 3,781,777 B, sha256 `efa978ad017aa18b813d6c9385863c6bfb2cc3f466bff64c12133a88216430bf`**; `tern-update.json` **942 B, sha256 `1b16e6386196cbf0aa313193a3932695410421c0d31850b9ea91172f48b52607`**; `SHA256SUMS` 997 B; reused old-name source archive 281,842,225 B / sha256 `0fee7eee…30a3d2`. Final zips are `--verify` OK and the JSON is `--verify-update-json` OK; all `release/SHA256SUMS` entries match. The candidate full zip `1ceacd98…` (273 manifest files) was device-smoke-tested; the **final full zip `80b058a2…` (274 payload files, `VERSION commit=cb4ec27`) was then installed over it on the NGP45HT and passed**: manifest 274 OK / 0 other, mode=hw, startup 420 ms / render 40 ms, `lua_errors=0`; the real 15 s auto-check logged `selfupdate: latest build=tern-tv-beta-20261220-uiux18` with `.selfupdate/update.json` byte-identical to the published latest, and Settings → 维护 → 检查新版本 showed `已是最新版本 · uiux18`; state preserved and final full left installed. **Published 2026-12-19T06:05:56Z** as the latest release (not draft/prerelease; 9 assets = 7 uploaded + 2 auto source archives): anonymous `releases/latest/download/…` URLs for full, lean and `tern-update.json` returned HTTP 200 with matching SHA-256, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B); GitHub asset digests and update JSON build/seq/label/bundle match (`build=tern-tv-beta-20261220-uiux18`, `seq=18`, `label=uiux18`, `bundle_id=e02791f8e6bf`). GitHub Actions `Tests` is green at `2dabf4e`: `uiux18` branch run [50452368192](https://github.com/liu-yihong/Tern-TV/actions/runs/50452368192) and `main` run [50452366967](https://github.com/liu-yihong/Tern-TV/actions/runs/50452366967) (both success, 2026-12-19T06:05Z); the publication/docs commit `90116ba` is green on `main` (run [50452923994](https://github.com/liu-yihong/Tern-TV/actions/runs/50452923994), Tests, Python 3.11 and 3.13, 2026-12-19T06:12Z; no separate `uiux18`-branch run at 90116ba is claimed). These task-22 docs edits are a further follow-up commit; no CI run for it is claimed. See [uiux18-release.md](uiux18-release.md).

### Publish order

1. Build final zips and `tern-update.json`; run `--verify` and `--verify-update-json`; update release docs/`release/SHA256SUMS` with the final sizes/hashes; commit and wait for CI. (Do not publish candidate hashes.)
2. Create the tag `uiux19` and a **draft** GitHub release. Upload the assets — the expected set is **9 assets: 7 uploaded** (full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, the reused old-name source archive `tern-tv-beta-20261218-uiux16-source.tar`, and `tern-update.json`) **+ 2 auto-generated source archives**. Upload **`tern-update.json` last** so it never points at missing zips while the release is still draft (drafts and prereleases are skipped by `latest`).
3. Publish with `gh release edit uiux19 --draft=false --latest` (atomic switch for `latest/download`).
4. Verify anonymously: `releases/latest/download/tern-update.json` is the new JSON; full/lean/source/`SHA256SUMS` return HTTP 200 and match their SHA-256/digests; `latest` is uiux19. Then update docs/CI records in a post-release commit. (uiux18 was published this way on 2026-12-19T06:05:56Z.)

For test devices, point `TERN_UPDATE_URL` at a prerelease's `tern-update.json` (e.g. `…/releases/download/<tag>/tern-update.json`); prereleases never become `latest`.

## Failure handling and limits

- Network failure, wrong size/hash, tampered zip, manifest mismatch, bad `build`/`seq` in `VERSION`, bad JSON or invalid assets → `FAIL …`, nothing staged, current version keeps running. No space → refused before download with the exact need/have copy.
- A crash/power cut before the slot commit leaves only an ignored `.new` tree; after the commit the new slot is complete and runs on trial. Two failed trial starts mark it `bad` and the previous copy runs with a rollback toast.
- **First release with self-update is uiux18** (`min_seq = 18`): uiux17 and older need one manual install from the zip; later releases can update in place. A manual newer zip wins by higher `seq`; manual downgrade is removing `app/`. State formats must stay readable by the previous release (otherwise raise `min_seq` and say so in release notes).
- **Phase 3 deferred:** update JSON is **not signed** — trust is HTTPS to GitHub plus a sha256 fetched over the same channel, which protects against corruption but not a compromised GitHub account. There are **no mirrors**, **no lean→full hardware-bundle download** (`硬件解码（实验）` stays `不可用` on lean), and **no restart-free hot reload**. Bundle updates only run when a full edition sees a different `bundle_id`.
- Updating is GitHub-Releases-only; there is no git on the device and `main` is not used. `published` is informational; `notes_zh` shows at most the first three lines.

## Tests and verification

- `tests/test_selfupdate_lua.py` (**30**; uiux18 had 28): manual/auto check copy and dialog, latest/min_seq/bad JSON/network errors, lean/full/same-bundle/new-bundle plans, progress/cancel/space/error copy, ready dialog/next-launch/restart/resume, trial/rollback/on_started, 15 s auto-check gating and 24 h stamp, maintenance rows/order/auto-toggle/rollback row, About slot+check hint and menu badge in modern+retro. **uiux19 adds 2 About tests:** A on About checks in place — stays on About, shows `正在检查新版本…` → `已是最新版本 · uiux19`, no toast, B still leaves; an available result uses the same update dialog, closing it returns to About's `有新版本 uiux19 · 按 A 查看`, and A reopens it without a second check; an error shows the dialog, then A closes it back to About's error status and footer check. Existing About check test now covers in-place latest in modern and amber.
- `tests/test_selfupdate_release.py` (23; 7 shell-gated on Windows): synthetic VERSION and payload mapping, launcher payload/exec, strict vs legacy `--verify`, `--update-json` schema/assets/bundle id, tag-pinned URL/size/bundle tampering, previous-seq, stub pick/rc75/trial-bad, `stage-app`/version mismatch/fetch allowlist/stage-bundle.
- `tests/run_tests.py`: **460 tests, OK (13 skipped on Windows)** — uiux18's 458 + 2 new uiux19 About tests. `tests/run_baseline.py`: 4 pass / 56 fail / 4 errors (unchanged). `python tools/add_spdx_headers.py --check`: OK, 81 covered files (59 in a public checkout). Glyphs unchanged 938/938/6624; `src/tv.lua` **2,378 lines** (cap 2,400; uiux18: 2,379), 10 source modules, **74** extra local headroom (unchanged).
- **Device checks (APP-UPDATE-GUIDE §12) — PASS on NGP45HT, candidate evidence retained:** with the candidate uiux18 full build (`1ceacd98…`) BusyBox `unzip -l` format matches the awk field; curl 7.86 supports `--proto`/`--proto-redir`; stdin `sha256sum -c -` and `df -kP` work; exFAT file-replace-by-rename and directory swap work; sandbox `check`/`fetch`/`stage-app`/stub pick/rc75 (no hw fallback) PASS; candidate install is 273 OK / 0 other and boots `Tern TV 2026.12.20 (uiux18)` in mode=hw (startup 440 ms / render 50 ms), zero Lua errors; state restored. Evidence: `verification/in-app-update-20261219/device-report.md` and `section12-readiness.md`. **Final full install + real checks — PASS on NGP45HT:** final uiux18 full (`80b058a2…`, 274 payload files, `VERSION commit=cb4ec27`) installed over the candidate; manifest **274 OK / 0 other**; stub boot `mode=hw`, `Tern TV 2026.12.20 (uiux18)`, startup **420 ms / render 40 ms**, `lua_errors=0`; real 15 s auto-check at 00:10:17 logged `selfupdate: latest build=tern-tv-beta-20261220-uiux18`, `.selfupdate/update.json` **942 B**, sha256 `1b16e638…` byte-identical to the published latest; manual check (设置 → 维护 → 检查新版本) logged a second latest and showed `已是最新版本 · uiux18`; five state hashes preserved, ES active, final full left installed. Evidence: `verification/in-app-update-20261219/device-final-report.md`. **Still not run on-device:** a newer-seq (`seq > 18`) download → `stage-app` → restart/rollback UI rehearsal (shell-level `stage-app`/stub/rc75 passed in the candidate sandbox), `stage-bundle` (the bundle id is unchanged), trial rollback. The candidate (`1ceacd98…`, 273 manifest files) differs from the final full zip by docs only; its §12/sandbox evidence is retained above. **uiux19 is built and release prepared but not yet device-tested:** its zips/hashes/release notes exist and are verified, but no uiux19 build has run on the NGP45HT. The **planned uiux18→uiux19 in-app update rehearsal is pending** — once the uiux19 release is published, on a uiux18 install check in About (A in place, available dialog, B returns to About status) and/or 设置 → 维护, then download → stage-app → restart/rollback against the uiux19 `tern-update.json` (`seq=19`, `min_seq=18`); the newer-seq (`seq > 18`) UI rehearsal is still unexercised.

## Differences from the design guide

- `Config.APP_SEQ = 19` for uiux19 (uiux18 was 18; not 17); `min_seq = 18` is a separate build parameter; `bundle_id` is computed from the **shipped filtered** `gate3a-mpv/SHA256SUMS` (`e02791f8e6bf`), not from the tarball prefix.
- `update-json` is generated by `--update-json` after both zips exist; `published` defaults to build time (override with `--published`); `notes_zh` is supplied with repeated `--note-zh`.
- The uiux16/17 source archive is reused under its old filename rather than creating a new-named tar (also for uiux18 and uiux19); `SOURCE.txt` lists the new `run.sh`/`selfupdate.sh` own-source files (still exactly six placeholders).
- The guide's optional §2.5 licence-file move (bundle-only licence texts into `gate3a-mpv/licenses/`) is **not** done; they remain in `ports/tern-tv/licenses/` as before.
- No signature, mirrors or lean bundle download yet (phase 3); no hot reload. See [APP-UPDATE-GUIDE.md](../APP-UPDATE-GUIDE.md) for the full design record; [uiux19-release.md](uiux19-release.md), [the uiux19 release notes](../release/tern-tv-beta-20261221-uiux19.release-notes.md) and `release/SHA256SUMS` carry the final uiux19 hashes (prepared, not yet published); [uiux18-release.md](uiux18-release.md), [the uiux18 release notes](../release/tern-tv-beta-20261220-uiux18.release-notes.md) and the old lines in `release/SHA256SUMS` carry the uiux18 published history.
