# Tern TV — audit V11

**Build:** git `b6af5ca`, version **`26.12.21`** (`seq 26122101`), published 2026-12-21T02:14Z, device validation Task-170 PASS with limits. Audited 2026-12-20 (local).
**Scope:** 12 commits since AUDIT-10 (`b42835e`). Code changes cover X1, X2 and X4: `overlays.lua`, `power.lua`, `tv.lua`, `config.lua`, `ui.lua`, plus two glyphs (+142 / −45). The rest is release records, and six `temp:` CI-debugging commits.
**Method:**
- Full suite on Linux from a clean `git archive` copy: **890 tests, OK (30 skipped)**.
- Code review of the diff.
- A harness test of START during the 只听模式 peek, in TV and in radio.
- Harness screenshots of radio playback, the info card, double-tap screen-off and TV playback in modern, DOS 386 and mono.
- A read-through of the 26.12.21 release record and the device checks.

No project files were changed.
**Evidence:** `audit11-ui-evidence.png` (labelled), plus raw images in `audit11-evidence/`.

## Summary

All of AUDIT-10 is resolved:
- X1 by a well-reasoned double-tap: the device showed the hardware mpv only reports presses, so a hold can't be measured.
- X2 and X4 as suggested.
- X3 closed by a device check: FLAC stations send *no* titles, not stale ones, so no guard is needed.

What's left is small: one release-process gap, which caused a red CI run and a moved tag, and two radio details.

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| Y1 | Low (release) | The release cut left `src/config.lua` uncommitted, so CI failed. It was debugged with six `temp:` commits on `main`, and tag `v26.12.21` was moved to a fix commit before publishing | tooling |
| Y2 | Low (UI) | Retro themes: the new 4th info-card row `L2+R2 同按 静音` ends 5 px below the card (+181 px in a 176 px card) and sits on the bottom border | 2 numbers |
| Y3 | Low (UX) | Radio with 只听模式 on: START does nothing, while TV with 只听模式 still jumps back to the previous channel | 1 line |

---

## 1. Status of AUDIT-10

| Item | Status | How verified |
|---|---|---|
| **X1** radio lost `上一台` | **Fixed (double-tap):** one START = `上一台` after a 0.35 s wait; two presses within 0.35 s = 熄屏. A permanent radio chip `START 上一台 · 双击熄屏` makes both gestures visible. The pending tap is tied to the playback session, so stop/B/sleep/EOF discard it. All other states act at once | Code (`power.lua start_key_event`); screenshots (row 1); device: single tap about 0.43 s, double tap at a 0.18 s gap → warning, no channel change |
| **X2** Ogg without artist | **Fixed:** a valid ICY title still wins, and junk ICY falls through; otherwise `title` + `artist` compose to `Artist - Title`. An artist alone never shows | Harness (`{title=Clocks, artist=Coldplay}` → `Coldplay - Clocks`, row 1). On the device, Dance Wave! and LISTEN.moe sent no title tags, so there's no real-station positive yet |
| **X3** FLAC titles | **Closed by device check:** absent, not stale (Radio Paradise Mellow 333 s, one track change, screen unchanged). No guard needed | Device record |
| **X4** wake text / mute chord / padding | **Fixed:** `… · 任意键亮屏 · B 停止` for both radio screen-off and 只听模式 (warning box widened to 780 px); `L2+R2 同按 静音` as the 4th info-card row; hint rows start at x = 20 (8 px padding), with TV's gap tightened to 18 px so its 7 items still fit | Screenshots; but see Y2 |
| Earlier carry-overs | Audio-only detection and the naming-rule hint are **still open**; real Wi-Fi radio-off is **still not tested** | — |

---

## 2. Findings

### Y1 · Low (release) — The cut left the config uncommitted

From the 26.12.21 release record:
1. The first CI run at `cc86333` failed because the cut's `src/config.lua` (`26.12.21`, `seq 26122101`) wasn't committed.
2. Six commits followed on `main` (`1b2b7d7` … `bfaecf5`, all `temp: … CI …`) to get the failing test names out of the CI log.
3. Then `7e08ac4` included the config and restored the workflow.
4. Tag `v26.12.21` was **moved** from `cc86333` to `7e08ac4`.

The workflow file is back to its original content, and the move happened before publication (02:12Z vs 02:14Z), so **no user was affected**. But the history now carries six throwaway commits, and a tag moved. Both are fragile habits: a moved tag after anyone has fetched it silently diverges.

**Fixes:**
- **Make the cut atomic.** `build_release.py --cut` should end with every file it wrote either committed, or checked clean: `git status --porcelain -- src/config.lua release/` must be empty. Otherwise it refuses to build, with "commit the cut first".
- **Check before tagging.** `--verify` (or a small `pre-tag` check) should confirm that the commit to be tagged has `Config.APP_VERSION/APP_SEQ` equal to the last line of `release/cuts.txt` and to `release/tern-update.json`.
- **Keep a failure summary in CI permanently.** For example: `python tests/run_tests.py 2>&1 | tee test.log`, then on failure `grep -E '^(FAIL|ERROR):' test.log >> "$GITHUB_STEP_SUMMARY"`. Then the next failure needs no debugging commits.
- **Debug CI on a branch,** or with `workflow_dispatch`, never on `main`. Optionally squash the six `temp:` commits if `main` hasn't been fetched by others; otherwise leave them.

### Y2 · Low (UI) — Retro info card: 4th row on the border

The radio info card is still 176 px tall (214 px with the sleep line). Retro rows are anchored top-left (`\an7`) at `y + 62`, then every 31 px, so the 4th row starts at +155 and its 26 px text ends at **+181**, 5 px past the card. In my renders it sits on, or under, the bottom border in DOS 386 and mono (evidence row 2). Modern rows are vertically centred (`U.text … 4`), so modern fits.

The device record says DOS 386 had "no overlap". The device's pixel font may render a little shorter, but the geometry has no margin either way.

**Fix:** grow the radio card by 10 px and move it up by 10 px. Its bottom then stays 10 px above the hint panel (704):

```lua
local x, y, w = radio and 24 or 598, radio and (sleep_txt and 470 or 508) or 24, 402
local h = radio and (sleep_txt and 224 or 186) or (sleep_txt and 332 or 296)
```

Optionally, draw the `L2+R2 同按 静音` row in the dim colour, so it reads as a tip rather than a fourth statistic.

### Y3 · Low (UX) — Radio + 只听模式: START does nothing

`tv.lua key_handler` now has `if state.radioMode and settings.listen_only then return true end` for START. Harness, with 只听模式 on, two channels played, then the screen dark → wake → START:

| Mode | Before START | After START |
|---|---|---|
| TV | CCTV-2 | **CCTV-1** (previous) |
| Radio | 音乐之声 | **音乐之声** (nothing) |

In 只听模式 the screen-off is already on, so radio's double-tap has nothing left to do. START should simply be `上一台`, as in TV. The chip is hidden during the peek, so nothing promises otherwise, but a listener who flips between two stations in bed is exactly the 只听模式 + radio user.

**Fix:** in radio with 只听模式, call `play_previous()` straight away (no tap timer is needed, since there's no double-tap meaning). Keep the existing behaviour while `radioDark` is pending or dark.

---

## 3. UI and UX

### Works well

- **Both START gestures are visible on screen:** `START 上一台 · 双击熄屏` sits in the top-centre chip, clear of the `Tern TV · 电台` mark and `● ON AIR`. The design follows from a measured device constraint, not a guess, and the 0.35 s cost applies only to radio's single tap.
- **Screen-off says how to come back:** `任意键亮屏`, and the 780 px box fits the longer text in modern and retro.
- **Ogg stations read like the rest:** `Coldplay - Clocks`, not a bare `Clocks`.
- **The mute chord is findable again,** in the info card where there's room, rather than crowding the hint row.
- **The hint rows have breathing room** (8 px). TV's tighter gap keeps all 7 items without shrinking the text.

### To improve

1. **Y2:** give the retro info card 10 px more height.
2. **Y3:** `上一台` for radio with 只听模式.
3. **Double-tap timing (watch, don't change yet):** flipping A → B → A with two quick taps now gives 熄屏 instead. The 0.35 s window makes accidental doubles unlikely, and the chip explains the gesture. If users report surprises, show `上一台` feedback within the first tap's 0.35 s (e.g. dim the chip), so a second tap reads as intentional.
4. **Carried over:** a one-line naming-rule hint next to 添加节目源; audio-only detection later.

---

## 4. Hygiene

| Item | Note |
|---|---|
| Tests | 890 OK, up 36 for X1, X2 and X4. Add Y3 (radio + 只听模式 START → previous) and a retro info-card bounds test (each row's top + font size ≤ card bottom) |
| `power.lua` | `start_key_event` is careful: a session-bound timer, a sequence guard, and every non-normal state acting immediately. Its comment block documents the device constraint, which is exactly the right place for it |
| History | Six `temp:` commits on `main` (Y1); prefer a branch next time |
| Notes | The 26.12.21 `notes_zh` are clear and user-facing. Line 2 bundles two unrelated changes (Ogg titles, mute tip); acceptable at the three-line cap |

---

## 5. Suggested order

1. **Y1:** a release-tooling guard before the next cut, so the next CI failure can't happen this way.
2. **Y2 + Y3:** one small app flight.
3. **Carried over:** the naming-rule hint; audio-only detection.

## 6. Device checks

1. **Y2:** SELECT on the radio screen in DOS 386, mono and amber, with and without a sleep timer: is there a gap between the last row and the border?
2. **Y3:** 只听模式 + radio, two stations played, dark → any key → START: should switch back.
3. **X2 positive (carried over):** an Ogg station that sends `title`/`artist` tags, e.g. an Icecast Ogg Vorbis station with track metadata, to see `Artist - Title` on the device.
4. **Still open:** a real Wi-Fi radio-off during radio and TV playback.
