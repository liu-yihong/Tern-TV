# Tern TV — "flight numbers": date-based versions

**Implemented, 2026-12-20.** First flight **`26.12.20`** was cut, built and **PUBLISHED 2026-12-20T08:20:34Z** — release **489830051**, tag `v26.12.20` = main `7557cf2` (final build commit `e59d472`), CI green at `7557cf2` (tag run 50601227332, main run 50601058734); **7 uploaded assets** (the live API has no auto source archives); device validation Task-142 PASS (actual baseline restored; limits noted in [docs/versioning.md](../docs/versioning.md)).  Implementation, usage and first-flight record: [docs/versioning.md](../docs/versioning.md). Previous state was `2027.01.07 (uiux36)`, `seq 36`, published 2026-12-20; the first flight is newer than it (`26122001 > 36`) and looks older by design — see §5.

**Second flight — `26.12.20b` (first lettered flight):** **PUBLISHED 2026-12-20T20:19:45Z**, release **490372713**, tag/main `v26.12.20b` = `44ec880`, build commit `d472f65`; seq **26122002**, build `tern-tv-26.12.20b`; `release/cuts.txt` = `26.12.20`, `26.12.20b`; content P0 guarded heap trim + P1 SW-only thread cap ([docs/memory-efficiency.md](../docs/memory-efficiency.md)); CI green at `44ec880` (tag 50674913745, main 50674892184); 7 uploaded assets; anonymous verification PASSED. **device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; limits noted; [record](memory-efficiency/device-validation-26.12.20b.md).** Published record: [docs/versioning.md](../docs/versioning.md).

**Third flight — `26.12.20c` (AUDIT-9 W1/W3/W4):** **PUBLISHED 2026-12-20T23:46:08Z**, release **490515773**, tag/main `v26.12.20c` = `9969790`, build commit `6126b6e`, seq **26122003**, build `tern-tv-26.12.20c`; `release/cuts.txt` = `26.12.20`, `26.12.20b`, `26.12.20c`; content radio title filter (W1), 20 px retro hints (W3), START radio screen-off (W4); W2 accepted, W4 audio-only detection deferred ([docs/audit9-remediation.md](../docs/audit9-remediation.md)); CI green at `9969790` (tag 50696451646, main 50696448810); 7 uploaded assets; anonymous verification PASSED. **Device validation Task-163 is PASS with limits (2026-12-20) — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained (limitation; harness proves filter); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak.** Published record: [docs/versioning.md](../docs/versioning.md).

**Next-day flight — `26.12.21` (AUDIT-10 X1/X2/X4; X3 no guard):** cut/built **2026-12-21T01:51:57Z**, seq **26122101**, build `tern-tv-26.12.21`, build commit `eed65a7`; `release/cuts.txt` = `26.12.20`, `26.12.20b`, `26.12.20c`, `26.12.21`; **PUBLISHED 2026-12-21T02:14:18Z — release 490611535; tag/main `v26.12.21` = `7e08ac4` (config-fix; tag moved from cc86333; build commit eed65a7); CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED; **device validation Task-170 is PASS with limits (Task-170, 2026-12-21) — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; multi-address radio hints PASS; X2 normal ICY quick PASS; limits: uinput input not physical gamepad, double-tap tested 0.18 s gap, Ogg composition/FLAC not re-run, real Wi-Fi radio-off open, no 2h soak**.** Details: [docs/audit10-remediation.md](../docs/audit10-remediation.md) · [Task-167 checks](audit10-device-checks-20261221.md). Cut record: [docs/versioning.md](../docs/versioning.md).

**Short flight — `26.12.21b` (AUDIT-11 Y1/Y2/Y3; new atomic tooling):** **PUBLISHED 2026-12-21T03:25:58Z**, release **490660263**, tag/main `v26.12.21b` = `1ffae78`, build `7fb42e5`, cut `a53dd31`; CI green at `1ffae78` tag 50720921235/main 50720917455; 7 assets; anonymous verification PASSED; CI failure history: 8497ba6 stale version tests fixed 8785a8a; 8785a8a tooling dirty-tree test hardcoded 26.12.21 fixed 1ffae78; tag moved prepublication; no temp debug commits; annotations/tail e7c3e2b surfaced. cut/built **2026-12-21T03:07:23Z**, seq **26122102**, build `tern-tv-26.12.21b`, code/build commit `7fb42e5`, cut auto-commit `a53dd31`; **device validation PASS with limits (Task-177, 2026-12-21) — update PASS (actual slots app/b 26.12.21b + app/a 26.12.21); Y2 8-run card bounds PASS; Y3 radio listen-only pending/peek START previous PASS (dark wakes only; TV unchanged); normal X1 regression PASS; limits: uinput not physical gamepad, screenshot-thresholded gaps, sleep=1 synthetic, X2/X3 not re-run, real Wi-Fi radio-off open, no 2h soak**. Workflow: code commit → `--cut` auto-commit → docs commit → `--pre-tag` → tag/push. Details: [docs/audit11-remediation.md](../docs/audit11-remediation.md). Cut record: [docs/versioning.md](../docs/versioning.md).

**Short flight — `26.12.21c` (ALSA Master single volume master):** **PUBLISHED 2026-12-21T04:28:23Z**, release **490703004**, tag/main `v26.12.21c` = `db52e2b`, build `3ba3e27`, cut `8da6f14`; CI green at `db52e2b` tag 50728075506/main 50728066818; 7 assets; anonymous verification PASSED; cut/built 2026-12-21T04:17:43Z, seq 26122103; device validation Task-187 is PASS with limits (Task-187, 2026-12-21) — update PASS (app/a 26.12.21c + app/b 26.12.21b); startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, clamp100, external20→25, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged40+mpv mute; boot/quit one --volume=60 at ALSA40/20, zero at ALSA0; sleep fade mpv100→70 with ALSA40 + extend restore; limits: uinput not physical gamepad, ES uinput volume keys did not change ALSA, audibility not ear-tested, sleep synthetic, no 2h soak; Read-only evidence: [volume-master-readonly-20261221.md](volume-master-readonly-20261221.md); feature: [docs/volume-master.md](../docs/volume-master.md). Cut record: [docs/versioning.md](../docs/versioning.md).

## 1. What's wrong today

Each release carries three names, and none of them says when it came out:

| Field | uiux36 | Problem |
|---|---|---|
| `APP_VERSION` | `2027.01.07` | Looks like a date but is a counter that adds one day per release. It is already **18 days in the future** and drifts further with every release |
| `APP_BUILD` / label / tag | `uiux36` | A development milestone name. It means nothing to a user, yet it is what the update dialogs, rollback and toasts show |
| Build id / zip | `tern-tv-beta-20270107-uiux36-full.zip` | Repeats both, plus "beta" |
| `seq` | `36` | Hidden; the only field the updater compares |

## 2. The scheme: flight numbers (航班号)

An Arctic tern makes the longest migration of any animal. Each release is a **flight**: the **date** says which day it flew, and a **letter** says which flight of that day it was.

```
26.12.20      first release of 20 Dec 2026        (flight a — the letter is silent)
26.12.20b     second release that day
26.12.20c     third
26.12.21      next day, back to a bare date
```

**Rules:**

1. **Format:** `YY.MM.DD` plus an optional lower-case letter `b`–`z`. Regex: `^\d{2}\.\d{2}\.\d{2}[b-z]?$`.
2. **The date is the UTC day the release is cut** (built for publication). It matches `published` in `tern-update.json`, which is already UTC. In the normal flow (build → device check → publish the same day) this is the publication date.
3. **The first flight of a day has no letter.** When you cut one release a day, which is the usual case, versions stay clean. A second release never forces you to rename the first.
4. **A cut version is never reused**, even if that build is never published. The device stub marks failed builds **by build id** (`app/bad`). Reusing an id for different bytes could get a good build blacklisted, and logs and diagnostics would point at two different builds. Gaps (`26.12.20` → `26.12.20c`) are fine.
5. **If publication slips to a later day,** keep the version: the device-checked bytes are what ships, and `published` records the real time. Re-cut only if you rebuild anyway.

### Why a letter and not a number

| Option | `20 Dec, 2nd release` | Verdict |
|---|---|---|
| **Letter** | `26.12.20b` | **Chosen.** Short on a 1024×768 screen, reads as "the same day, take two", and sorts correctly as plain text (`26.12.20` < `26.12.20b` < `26.12.21`) |
| Fourth number | `26.12.20.2` | Reads like a patch version (does `.2` fix `.20`?) |
| Hyphen | `26.12.20-2` | Reads like a date range or minus; semver tools treat `-2` as a *pre-release*, i.e. **older** than `26.12.20` |
| Time of day | `26.12.20-1430` | No counter needed, but long, and leaks a time zone |
| Bird names | `26.12.20-gull` | Charming, but can't be sorted or counted |

### Why `YY.MM.DD` and not `YYYY.MM.DD`

- **Shorter on screen**, the same as Ubuntu's `24.04`.
- **It signals the change.** The first flight, `26.12.20`, is dated *earlier* than `2027.01.07` (§5). `26.12.20` has a visibly different shape, so it reads as "new scheme" rather than "older version". The About page spells out the full date (§4).

If you prefer the four-digit year, every rule here works the same with `^\d{4}\.\d{2}\.\d{2}[b-z]?$`; adjust `seq` as in §3.

## 3. `seq`: derived from the version, never maintained by hand

`seq` stays the only thing the updater compares, so the protocol doesn't change. It is computed from the version:

```
seq = YYMMDD × 100 + flight      flight: bare = 1, b = 2, c = 3 … z = 26
```

| Version | seq |
|---|---|
| `26.12.20` | `26122001` |
| `26.12.20b` | `26122002` |
| `26.12.20z` | `26122026` |
| `26.12.21` | `26122101` |

- **Always increasing:** a later date always wins, and so does a later flight on the same day.
- **Old devices update fine:**
  - uiux18–36 compare `info.seq` with their own `36`; `26122001 > 36`.
  - `min_seq` stays `18`.
  - The stub's `seq_of` accepts any digit string, and `[ -gt ]` handles it: it is below 2³¹, so even a 32-bit shell is fine until 2100.
- **Nothing to keep in sync:** set the version and `seq` follows. `--verify` rejects a `seq` that doesn't match its version.

## 4. What users see

| Place | Now | With flight numbers |
|---|---|---|
| About → 概览 | `Tern TV 2027.01.07 (uiux36) · 完整版` | `Tern TV 26.12.20b · 完整版` and below it `发布于 2026-12-20 · 当天第 2 版` (the second part only for b, c…) |
| Update available | `发现新版本 uiux37` | `发现新版本 26.12.21` |
| Up to date | `已是最新 · uiux36` | `已是最新 · 26.12.20b` |
| What's New | `更新内容 · uiux36` | `更新内容 · 26.12.20b` |
| After update | `已更新到 Tern TV 2027.01.07 (uiux36)` | `已更新到 Tern TV 26.12.20b` |
| Rollback | `回退到 uiux35？` | `回退到 26.12.20？` |
| Boot info lines | `… 2027.01.07 (uiux36)` | `… 26.12.20b` |
| Diagnostics | version + label | version, `seq`, commit (keep the full detail here) |

The friendly date line needs one helper:

```lua
-- util.lua: "26.12.20b" -> { date = "2026-12-20", flight = 2 }; nil for old-style versions
function M.flight_info(v)
  local yy, mm, dd, s = tostring(v or ""):match("^(%d%d)%.(%d%d)%.(%d%d)(%l?)$")
  if not yy then return nil end
  return { date = string.format("20%s-%s-%s", yy, mm, dd), flight = (s == "") and 1 or (s:byte() - 96) }
end
```

About: `"发布于 " .. f.date .. (f.flight > 1 and (" · 当天第 " .. f.flight .. " 版") or "")`.

**Builds that are not releases:** a run from the working tree (harness, a hand-copied `src/`) should report `26.12.20b+dev` and show `开发版` in About, so a test build can never be mistaken for a published one. Its `seq` stays that of the last cut.

## 5. Moving over from `2027.01.07 (uiux36)`

The first flight-numbered release, **`26.12.20`**, was cut on 2026-12-20, so it looks **older** than `2027.01.07` even though it is newer. Updates are unaffected, because `26122001 > 36`. Only the label could confuse someone. Three small things cover it:

1. **Its update note says so.** The first-flight note is `版本号改为发布日期（年.月.日），26.12.20 比 2027.01.07 更新。` Old uiux18–36 devices show `label` from the manifest in their "new version" dialog, so `label` = `version` = `26.12.20` and they already show the new name.
2. **Map old versions in one place.** The table is in [CHANGELOG.md](../CHANGELOG.md) (`uiux36 = 2027.01.07 = published 2026-12-20`, …). A rollback target or slot from the old scheme still shows its old label, which is fine and matches the CHANGELOG.
3. **Leave old tags alone.** `uiux18`…`uiux36` stay as they are. The first new tag is `v26.12.20`; later tags are `v26.12.20b`, … `v26.12.21`…

## 6. Names everywhere else

| Thing | New form |
|---|---|
| `src/config.lua` | `Config.APP_VERSION = "26.12.21"` and `Config.APP_SEQ = 26122101`, both written by the release tool. Keep `APP_BUILD` only as an alias of `APP_VERSION` until no code reads it |
| `VERSION` in the zip | `build=tern-tv-26.12.21`, `seq=26122101`, `version=26.12.21`, `label=26.12.21`, `commit=…` |
| Build id | `tern-tv-26.12.21` (allowed by the current build-id regex) |
| Zips | `tern-tv-26.12.21-full.zip`, `tern-tv-26.12.21-lean.zip` |
| Git tag / GitHub release | `v26.12.21`, titled `Tern TV 26.12.21`. Asset URLs stay tag-pinned; `releases/latest/download/tern-update.json` doesn't change |
| "beta" | If you still want it, put it in the release title (`Tern TV 26.12.21 (beta)`), not in the version |
| `uiuxNN` | Retire it from anything users see. If a milestone name helps you, keep it in commit messages or the CHANGELOG |

## 7. Tooling: one command picks the version

The version should never be typed by hand. In `tools/build_release.py`:

```python
import re
from datetime import datetime, timezone, date

VERSION_RE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{2})([b-z]?)$")

def flight_seq(version: str) -> int:
    m = VERSION_RE.match(version)
    if not m:
        raise SystemExit("not a flight number: %r" % version)
    yy, mm, dd, s = m.groups()
    date(2000 + int(yy), int(mm), int(dd))            # rejects 26.02.30
    return int(yy + mm + dd) * 100 + (1 if not s else ord(s) - ord("a") + 1)

def next_flight(taken: set[str], now: datetime | None = None) -> str:
    day = (now or datetime.now(timezone.utc)).strftime("%y.%m.%d")
    for s in [""] + [chr(c) for c in range(ord("b"), ord("z") + 1)]:
        if day + s not in taken:
            return day + s
    raise SystemExit("26 flights today — the tern needs a rest")
```

- `taken` = the git tags (`v…` without the `v`) **plus** a committed `release/cuts.txt` listing every version ever cut, published or not (rule 4).
- **`--cut`:** computes `next_flight()`, appends it to `cuts.txt`, writes `APP_VERSION`/`APP_SEQ` into `config.lua`, then builds the zips and `tern-update.json` as today.
- **`--verify` adds four checks:**
  1. The version matches the regex and is a real date.
  2. `seq == flight_seq(version)`.
  3. The version is not already a published tag.
  4. `seq` is higher than the latest published release.

  Also warn when the version date differs from the `published` date by more than one day.

## 8. Test vectors

| Case | Expected |
|---|---|
| `flight_seq("26.12.20")` | `26122001` |
| `flight_seq("26.12.20b")` | `26122002` |
| `flight_seq("26.12.31z") < flight_seq("27.01.01")` | true |
| `flight_seq("26.02.30")` | rejected (not a date) |
| `flight_seq("26.12.20a")` | rejected (the first flight has no letter) |
| `next_flight({"26.12.20"})` on 20 Dec | `26.12.20b` |
| `next_flight({"26.12.20", "26.12.20b"})` on 21 Dec | `26.12.21` |
| uiux36 device sees manifest `seq 26122101` | offers the update; dialog shows `26.12.21` |
| Stub with slot a = `36`, slot b = `26122101` | runs slot b |
| `flight_info("2027.01.07")` | `nil` (old version: About shows it without the date line) |

## 9. Change list — implemented 2026-12-20 (see [docs/versioning.md](../docs/versioning.md))

1. `tools/build_release.py`: `flight_seq`, `next_flight`, `--cut`, `release/cuts.txt`, new build-id and zip names, `--verify` checks.
2. `src/config.lua`: the two fields above, written by the tool.
3. `src/util.lua`: `flight_info()`.
4. Display strings that print `APP_BUILD` or the label, switched to the version: `src/about.lua` (overview, diagnostics), `src/selfupdate.lua` (latest, toast, after-update title), `src/tv.lua` (rollback confirm, start log), `src/bootinfo.lua` and `src/bootanim.lua`.
5. `docs/release-notes-style.md`: name versions as `26.12.21`, not `uiuxNN`, and add the one-time transition note (§5).
6. Tests: the vectors in §8, plus updating the existing ones that assert `uiuxNN` strings.
