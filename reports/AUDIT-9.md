# Tern TV — audit V9

**Build:** git `2e92993`, version **`26.12.20b`** (`seq 26122002`), published 2026-12-20, device validation Task-156 PASS with limits. Audited 2026-12-20.
**Scope:** 22 commits since AUDIT-8 (`a6940f4`):
- the AUDIT-8 fixes (uiux34–36);
- flight-number versioning (`26.12.20`, `26.12.20b`);
- the reports move;
- the memory work: an on-device study, plus the guarded `malloc_trim` and the software-decode thread cap.

**Method:**
- Full suite on Linux from a clean `git archive` copy: **811 tests, OK (30 skipped)**.
- Code review of the diff since AUDIT-8 (20 source and tool files, +880 / −137).
- A metadata-filter probe with 14 real song titles.
- Harness screenshots of the radio, wording, goodbye and About screens in four themes, with a release-style `VERSION` file.
- A read-through of the memory study and the 26.12.20b device record.

No project files were changed.
**Evidence:** `audit9-ui-evidence.png` (labelled), plus raw sheets in `audit9-evidence/`.

## Summary

Every AUDIT-8 finding is fixed, the versioning scheme works end to end, and the memory work is the most careful piece of engineering in the project so far. The study measured `RssAnon`, PSS and `MemAvailable` on the device. It kept the two levers that worked there (trim: −39.5 to −50.6 MiB `RssAnon` after a stop; thread cap: about −21 MiB), and rejected the one that didn't (buffer cap).

There is **one new real issue**: the radio title filter added for V2 also runs on genuine ICY titles and hides most real song names (W1).

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| W1 | **Medium (radio)** | The title filter hides real songs: anything with `&`, `?`, `#` or `=`, or ending in `.word` (`Op.9 No.2`, `K.331`, `No.1`, `Vol.3`, `ft.X`). **10 of 14 real titles hidden**, including every classical-style title | small |
| W2 | Low (memory) | During one long playback, memory grows with each reconnect and is only returned at stop: `RssAnon` 106 → 184 MiB over the 2 h soak | experiment first |
| W3 | Polish | The retro radio hint row is still 18 px (TV: 20 px); carried over from AUDIT-8 V8 | text |
| W4 | Improvement | Radio still has no screen dimming and is detected only by file name; carried over from AUDIT-8 V8 | design |

---

## 1. Status of AUDIT-8 and the memory report

| Item | Status | How verified |
|---|---|---|
| **V1** CI fixture hashes | **Fixed** (`feac252`, `e0bb093`) | Clean-clone suite passes |
| **V2** file names as song titles | **Fixed**: `media-title` is used only when it looks like `Artist - Title`; file names, URLs, `Unknown` and the station name are rejected. **But** the same filter now also runs on ICY titles (W1) | Code; harness |
| **V3** leftover `.staged` bundle | **Fixed**: `.staged` now holds the bundle id; `stage-app` promotes it only when the id matches, otherwise it deletes it; a leftover is removed asynchronously at start | Code (`selfupdate.sh`, `cleanup_leftover_staged_async`) |
| **V4** pause card over the station | **Fixed**: `Ⅱ 已暂停` / `● 缓冲中` swap in place for `● ON AIR`, the bars go flat and dim, no card for pause or single-address buffering; the info card moved to the lower left; the bars now step once a second | Screenshots (evidence row 1) |
| **V5** mixed wording | **Fixed** everywhere I looked: `X 地址`, `播放地址 — …`, `地址 1`, `Y 测速`, `SELECT 隐藏地址`, `A 收听此地址`, `今天听了 … · 继续听`, About `收听：…`, settings and toasts | Screenshots (row 3); `tv.lua` |
| **V6** DOS goodbye fake list | **Fixed**: the retro list frame is copied into a buffer on each list draw, and the wipe starts from the real list | Screenshot (row 4) |
| **V7** non-UTF-8 ICY titles | **Fixed**: `Util.is_valid_utf8` rejects them; logged once per station | Code |
| **V8** radio improvements | **Partly**: `vid=no` for radio sources (reapplied before every `loadfile`, so switching back to TV is safe). Not done: auto-dim, audio-only detection, 20 px hints (W3, W4) | Code |
| Memory: trim on stop | **Adopted:** `src/memtrim.lua`, guarded against replays inside the 1 s window, `TERN_MEM_TRIM=0` to disable. Device: −39.5 to −50.6 MiB `RssAnon`, stable across cycles, stop→list 50–80 ms | Code; device record |
| Memory: software thread cap | **Adopted** on the stock/lean path only (`--vd-lavc-threads=3`); hardware path untouched. Device: −21 MiB, 0 drops at 1080p25 | `tern-tv.sh`; device record |
| Memory: buffer cap | **Rejected on device evidence:** no measurable gain, because live buffers sit at about 27 s anyway. Correct call; my PC test overstated it | Study §5.3 |
| Memory: hardware vs software | **Answered:** hardware decode uses *less* private memory and about 2.4× less CPU; keep it | Study §5.4 |
| Versioning | **Implemented and released:** `26.12.20` then `26.12.20b`; `release/cuts.txt` ledger; tags `v26.12.20`, `v26.12.20b`; About shows `发布于 2026-12-20 · 当天第 2 版`; old-scheme rollback labels kept | Code; screenshot; device record |
| Reports move | **Done** (`06c5a2a`; one link fixed afterwards in `fa8a454`) | — |

---

## 2. Findings

### W1 · Medium (radio) — Real song titles are hidden

`radio_meta_candidate()` in `src/overlays.lua` was written to stop junk such as `play.mp3`, `index.m3u8` and `Unknown` from appearing as the song. It is applied to **every** title source, including real ICY `StreamTitle` values, and two of its rules are far too broad:

- `t:match("%.[%w]+$")` rejects any title that **ends** in a dot followed by letters or digits.
- `t:find("?")`, `"#"`, `"="` or `"&"` rejects any title **containing** those characters.

I fed these titles to the radio screen as `icy-title`:

| Title | Shown? |
|---|---|
| `周杰伦 - 晴天` | yes |
| `Daft Punk - Harder, Better, Faster, Stronger` | yes |
| `Prince - 1999` | yes |
| `Queen - Bohemian Rhapsody (Live)` | yes |
| `Simon & Garfunkel - The Boxer` | **hidden** |
| `Earth, Wind & Fire - September` | **hidden** |
| `R&B Mix - Usher` | **hidden** |
| `Pixies - Where Is My Mind?` | **hidden** |
| `U2 - #1 Hits` | **hidden** |
| `Chopin - Nocturne Op.9 No.2` | **hidden** |
| `Mozart - Piano Sonata K.331` | **hidden** |
| `Bach - Cello Suite No.1` | **hidden** |
| `Rondo Veneziano - Vol.3` | **hidden** |
| `Artist feat. Someone - Song ft.X` | **hidden** |

The screen then stays on `等待曲目信息…` for the whole song (evidence row 2). Classical stations are hit hardest, since opus and catalogue numbers (`Op.`, `No.`, `K.`, `BWV`) are the norm there. The acceptance corpus has two of them (Rondo Classic, Radio Paradise Mellow). The device acceptance passed because the titles seen during the run happened not to contain these characters.

**Fix:** keep the strict rules for the `media-title` fallback only. For real metadata, reject only what can't be a song:

```lua
local MEDIA_EXT = { mp3=true, aac=true, aacp=true, m3u8=true, m3u=true, pls=true,
                    ogg=true, opus=true, flac=true, ts=true }
local function looks_like_file_or_url(t)
  if t:match("^[%a][%w+.-]*://") or t:match("^//") then return true end
  if t:find("%s") then return false end                 -- real titles have spaces
  local ext = (t:match("%.([%w]+)$") or ""):lower()
  if MEDIA_EXT[ext] then return true end                -- play.mp3, index.m3u8, ;listen.mp3
  return t:find("[?&=#]") ~= nil                        -- stream?sid=1 (no spaces)
end
-- metadata (icy-title / StreamTitle / title):
--   reject: empty, invalid UTF-8, == station (or its base name), unknown/n/a/none, looks_like_file_or_url
-- media-title fallback: all of the above AND must contain " - " (as today)
```

**Tests to add:**
- All 14 titles above are **shown**.
- `play.mp3`, `index.m3u8`, `;listen.mp3`, `stream.opus?sid=1`, `http://x/y`, `Unknown`, the station name and invalid UTF-8 are **hidden**.
- As `media-title`, `aac-320` and `opus` are hidden. They already are, since they contain no ` - `.

### W2 · Low (memory) — Growth during one long playback

The 2 h 10 min soak in the 26.12.20b device record: hardware decode, CCTV-4, 7 network blackholes, one mpv process the whole time.

| Point | `RssAnon` | `VmRSS` | `MemAvailable` |
|---|---:|---:|---:|
| Start | 106.3 MiB | 203.0 MiB | 1363.6 MiB |
| Plateau (from +5400 s) | 184.4–184.5 MiB | peak 276.8 MiB | min 1282.4 MiB |
| After stop + trim | **93.8 MiB** | 150.7 MiB | 1432.2 MiB |

**What this shows:**
- Each EOF reconnect reloads the stream, like a channel change. It leaves freed-but-kept heap behind, just as in the 20-zap test (105 → 134 MiB).
- Trim reclaims all of it at stop.
- By design, trim never runs while playing, so someone who watches one channel all evening keeps about 80 MiB extra until they press B.
- The growth levels off, and 1.28 GB is still available. **This is not a leak and not urgent.**

**Options:**
- **Accept it,** which is reasonable today.
- **Or run one experiment:** trim once after a reconnect or channel change has been stable for 30 s. The app already logs `stable playback 30s; line-try memory reset`, so the hook exists. `malloc_trim` takes the allocator locks, so first measure how long the call takes (log it in ms) and watch dropped frames on 1080p hardware decode across 20 such trims. Adopt it only with 0 extra drops and sub-10 ms calls.

### W3 · Polish — Retro radio hints are smaller than TV's

`overlays.lua` still draws the retro radio hint row at `\fs18` (TV: 20) so that seven items fit. It's the smallest text on any screen.

**Fix (as in AUDIT-8 V8):** shorten `L2/R2 音量 · 同按 静音` to `L2/R2 音量`, since the mute badge already shows mute, and use 20 px. Modern's 24 px radio row is fine.

### W4 · Improvement — Radio screen-off and detection (carried over)

- **Screen:** radio keeps a full, bright screen for as long as someone listens. 只听模式 already turns the backlight off: the device record shows 204 → 0 and back. Offer it from the radio screen: either `START 熄屏` in the hints, or dim to black after about 60 s without input (any key wakes it; B still stops).
- **Detection:** radio mode still depends on `radio`, `电台` or `广播` in the file name. Lists that mix TV and radio (`radio="true"`, `广播` groups) and lists named like `rai-radiotelevisione.m3u` get the wrong mode. A per-playback check is more robust: no video track a few seconds after `file-loaded` → show the listening screen. Nothing in the app tells users about the file-name rule; one line next to 添加节目源 would.

---

## 3. UI and UX

### Works well

- **The radio screen is complete:**
  - Pause and buffering now read as states of the same screen (`Ⅱ 已暂停`, `● 缓冲中`, flat dim bars), not as cards covering it.
  - The bars step once a second while playing, so the screen no longer looks frozen.
  - The info card sits in the free lower-left space and leaves `● ON AIR` visible.
- **Consistent language:** one term per mode, everywhere (`地址` in radio, `线路` in TV), down to toasts, confirmations and the hidden-address list. `今天听了 … · 继续听` turns the quit dialog into a radio dialog with three words.
- **Versions people can read:** `Tern TV 26.12.20b · 完整版` with `发布于 2026-12-20 · 当天第 2 版` answers "how new is this?" at a glance. Update dialogs, What's New and rollback (`回退到 26.12.20？`) all use the same short form.
- **The DOS goodbye** now closes the list the user actually saw.
- **The update notes** follow the style guide: user-facing, about 30 characters per line, with the old-updater line clearly scoped.

### To improve

1. **W1:** real song titles hidden on radio. This is the only issue a user would actually notice.
2. **W3:** 18 px retro radio hints.
3. **W4:** a one-press screen-off for radio listening.
4. **Note slots:** the `从 uiux28 或更早版本更新时…` line now takes one of the three note slots in every release. Keep it while uiux18–28 devices may still update directly. Once you're confident they're gone, move it to the release page and use the slot for a user-visible change.

---

## 4. Hygiene

| Item | Note |
|---|---|
| Memory study | Excellent: hypotheses, negative results and their limits are all recorded (`reports/memory-efficiency/`). Keep this format for future performance work |
| `memtrim.lua` | Clean: a generation counter supersedes stale timers, live-state checks, lazy FFI with `pcall`, and a kill switch. One nit: `setmetatable(stats, { __call = … })` exists only for test convenience; fine, but document it as test-only |
| Retro list snapshot | A 768 KB buffer is allocated for every retro theme, but only DOS 386 uses it. Negligible; capture only when `settings.theme == "dos386"` if you want it exact |
| Tests | 811 OK. W1 shows the gap: radio-title tests cover junk well but have few *real* titles. Add the table in W1 as positive cases |

---

## 5. Suggested order

1. **W1:** narrow the title filter, with positive-title tests. This is a small fix for the next flight.
2. **W3:** 20 px retro hints, in the same release.
3. **W4:** `START 熄屏` in radio (reusing 只听模式); audio-only detection later.
4. **W2:** only if you want it, the trim-after-stable experiment on the device.

## 6. Device checks

1. **After W1:** play Rondo Classic and Radio Paradise Mellow from `radio-acceptance.m3u` for a few tracks. Classical titles (`Op.`, `No.`, `K.`) and `&` titles must appear.
2. **After W3:** retro radio hints readable at arm's length in DOS 386 and mono.
3. **W2 experiment (optional):** 20 channel changes with trim-after-stable. Log the trim duration and drops; compare `RssAnon` before and after each.
4. **Carried over from the device record's limits:** a real Wi-Fi radio-off (not a route blackhole), and a terminal `fail_list` on the device.
