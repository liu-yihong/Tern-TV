# Tern TV — audit V10

**Build:** git `b42835e`, version **`26.12.20c`** (`seq 26122003`), published 2026-12-20T23:46Z, device validation Task-163 PASS with limits. Audited 2026-12-21.
**Scope:** 8 commits since AUDIT-9 (`2e92993`). Code changes are small: `src/overlays.lua`, `src/power.lua`, `src/tv.lua`, `src/config.lua` (+100 / −35) for W1, W3 and W4; the rest is release records, docs and tests.
**Method:**
- Full suite on Linux from a clean `git archive` copy: **854 tests, OK (30 skipped)**.
- Code review of the diff.
- A title-filter probe: 17 real titles, 9 junk ICY values and 5 `media-title` values.
- An mpv experiment with chained Ogg Vorbis, Opus and FLAC streams (mpv 0.37, x86) to see how non-ICY stations report songs.
- Harness screenshots of radio playback, START screen-off and TV playback in modern, DOS 386 and mono.

No project files were changed.
**Evidence:** `audit10-ui-evidence.png` (labelled), plus raw images in `audit10-evidence/`.

## Summary

W1, W3 and the screen-off half of W4 are fixed cleanly, with tests for each. The title filter now does exactly what it should: every real title shows and every junk value is hidden. **No Medium findings.** What's left is about radio details:
- a shortcut that radio lost (X1);
- songs on Ogg stations shown without the artist (X2);
- one thing to check on the device (X3);
- small hint polish (X4).

| ID | Severity | Finding | Fix size |
|---|---|---|---|
| X1 | Low (UX) | START on the radio screen now means 熄屏, so radio lost `START 上一台`, the one-press jump back to the previous station that TV still has | small |
| X2 | Low (radio) | Ogg Vorbis/Opus stations send `title` and `artist` separately, and the screen shows only the title (`Clocks`, not `Coldplay - Clocks`) | a few lines |
| X3 | Device check | On chained Ogg **FLAC** streams, mpv 0.37 kept the first song's title after the track changed. Both stations the device run couldn't verify (Rondo Classic, Radio Paradise Mellow) are FLAC | check first |
| X4 | Polish | The screen-off warning doesn't say how to wake the screen, and radio no longer shows the mute chord anywhere | text |

---

## 1. Status of AUDIT-9

| Item | Status | How verified |
|---|---|---|
| **W1** real titles hidden | **Fixed:** for real metadata, the filter now rejects only URLs, space-free file names with a media extension (`play.mp3`, `index.m3u8`, `;listen.mp3`), space-free query strings, `Unknown`-style values, the station name and invalid UTF-8. The stricter `Artist - Title` rule stays on the `media-title` fallback only | Harness probe: **17/17 real titles shown**: all 14 from AUDIT-9, plus `Beethoven`, `AC/DC`, `Hello`. Junk hidden: `play.mp3`, `index.m3u8`, `;listen.mp3`, `stream.opus?sid=1`, `http://…`, `Unknown`, the station name with and without ` · MP3`. As `media-title`: `index.m3u8`, `aac-320`, `Service01`, `Just A Title` hidden; `Some Artist - Some Song` shown. On the device, the two classical stations sent no titles at all (see X3) |
| **W2** growth during long playback | **Accepted / deferred**, as offered: not a leak, trim timing unchanged | Release notes |
| **W3** 18 px retro radio hints | **Fixed:** 20 px; radio's volume hint shortened to `L2/R2 音量`; all 8 hints fit (936 of 945 units) | Screenshots (evidence row 2) |
| **W4** radio screen-off | **Done** via START, reusing 只听模式's warning → dark → 5 s dim-peek cycle (`熄屏 · 屏幕将在 3 秒后关闭 · B 停止`). A second START is consumed; START during the peek turns it dark again at once; zapping or B leaves screen-off | Code (`power.lua radio_screen_off`); screenshots (row 1); device: brightness 204 → 0, peek, re-dark |
| W4 audio-only detection | **Deferred** (file-name rule unchanged); the app still doesn't tell users about the rule | Code |

---

## 2. Findings

### X1 · Low (UX) — Radio lost "previous station"

In TV playback, START is `上一台`: a one-press jump back to the previous channel, shown as a `START 上一台` chip next to the banner. In radio, `tv.lua` now sends START to `Power.radio_screen_off()`, and the `上一台` chip is hidden (`… and not radio`). So a radio listener can't flip between two stations any more, except via B → list → `最近`.

Flipping between two stations is at least as common on radio as on TV, so this is a real capability loss, even though screen-off is the better use of the button *while listening*.

**Options:**

| Option | START (short) | 熄屏 | Notes |
|---|---|---|---|
| **A (recommended)** | `上一台`, same as TV | **hold START about 0.8 s** | Keeps one meaning per button across modes. mpv delivers separate down and up events for a binding registered with `{complex = true}`, so hold length can be measured. Hint: `START 上一台 · 长按熄屏`, or keep `START 熄屏` and show the `上一台` chip as TV does |
| B | `熄屏` (today) | START | Accept the loss; mention `最近` in the radio list's empty or first-run hint |
| C | `上一台` when a previous station exists, else `熄屏` | — | **Not recommended:** the same press does different things |

Check on the device that gptokeyb passes the key-up for START (KEY_Q) promptly. The 23-repeat D-pad test suggests it does.

### X2 · Low (radio) — Ogg stations show the title without the artist

ICY (MP3/AAC) stations send one `StreamTitle` such as `Artist - Title`. **Ogg Vorbis and Opus stations** (5 of the 23 acceptance stations) send separate tags. In my mpv test with chained Ogg streams, the `metadata` property held `title` and `artist` separately, and both updated when the track changed:

```
chain_vorbis.ogg  t≈2 s   {'title': 'Nocturne Op.9 No.1', 'artist': 'Chopin'}
chain_vorbis.ogg  t≈8.5 s {'title': 'Nocturne Op.9 No.2', 'artist': 'Chopin'}
chain_opus.opus   (same pattern; updates at the boundary)
```

`radio_now_playing()` reads `icy-title`, `streamtitle` and `title`, so it shows `Nocturne Op.9 No.2` or `Clocks` with no artist (harness: `{title=Clocks, ARTIST=Coldplay}` → `Clocks`).

**Fix:** when there's no ICY title, the `title` tag has no ` - `, and an `artist` tag exists, show `artist .. " - " .. title`, and run the result through the same filter.

**Tests:** `{title, artist}` → `Artist - Title`; mixed-case keys; artist-only → waiting; an ICY title still wins.

### X3 · Device check — Ogg FLAC titles may freeze or be missing

In the same experiment, chained **Ogg FLAC** behaved differently: the `title` tag **stayed on the first song** after the stream moved to the second (`Nocturne Op.9 No.1` at both 2 s and 8.5 s). The device record says the two classical stations it tried for W1, Rondo Classic and Radio Paradise Mellow, showed no title for 150 s each. **Both are FLAC.**

So FLAC stations may show either no title or a stale one. That depends on how the station sends tags and on the device's mpv (0.42 hardware build or 0.34 stock), which may differ from my desktop mpv 0.37.

**Check on the device:** play both FLAC stations for several tracks; compare the screen with the station's own now-playing page.

- **If titles are stale:** hide titles for Ogg FLAC streams (`audio-codec-name == "flac"` together with an Ogg container), and show `电台直播` instead. A wrong song is worse than none.
- **If they're simply absent:** nothing to do; the waiting state is honest.

### X4 · Polish — Screen-off wording and the mute chord

- **Wake instruction:** `熄屏 · 屏幕将在 3 秒后关闭 · B 停止` says how to stop but not how to get the screen back, and in the dark people press keys at random. Suggested: `熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止`. Keep it in sync with the 只听模式 text, which has the same gap.
- **Mute chord:** to fit 20 px, radio dropped `同按 静音`, so the L2+R2 mute chord is now mentioned nowhere on the radio screen, though radio is where muting matters most. Put `L2+R2 同按 静音` as a line in the `电台信息` card (SELECT), where there is room.
- **Hint padding (pre-existing, TV too):** in modern, the hint row's first glyph (`↑↓`) sits on the panel's left border (panel and text both start at x = 12). Give the text 8 px inner padding; there's room, since the radio row needs about 980 of 1000 px.

---

## 3. UI and UX

### Works well

- **Titles:** the radio screen now shows what real stations send, including classical catalogue numbers, `&` names and questions (evidence row 1: `Chopin - Nocturne Op.9 No.2`).
- **Screen-off** reuses the 只听模式 behaviour people already know: a short warning, black, any key for a 5 s peek, B to stop. The edge cases are handled deliberately: a second START is consumed, START during the peek re-darkens, zapping wakes.
- **The radio hint row** now matches TV's 20 px in retro themes and stays readable in DOS 386 and mono (row 2).
- **Release discipline:** a user-facing note line for the new gesture (`电台播放时按 START 熄屏，任意键唤醒，B 继续停止。`), a device record that states its limits plainly, and a date-robust cut test.

### To improve

1. **X1:** restore `上一台` on radio, ideally with long-press START for 熄屏.
2. **X2:** show `Artist - Title` on Ogg stations.
3. **X4:** the wake hint and the mute chord on radio.
4. **Carried over from W4:** tell users the naming rule (`文件名含“电台/广播/radio”即进入电台模式`) next to 添加节目源. Audio-only detection stays the long-term fix.

---

## 4. Hygiene

| Item | Note |
|---|---|
| Tests | 854 OK. W1 now has positive real-title cases; add the X2 tag-composition cases when you fix it |
| `power.lua` | The screen-off state machine now serves two entry points (`listen_only`, `radioDark`). The comments document the precedence well; keep any future third entry point (e.g. a sleep-timer dim) on the same `screen_off_enabled()` gate |
| Release notes | Note line 2 says `B 继续停止` ("B still stops"). It's accurate, but reads oddly in Chinese; `B 停止` alone is enough |

---

## 5. Suggested order

1. **X3:** a 5-minute device check first, because it decides whether FLAC stations need a guard.
2. **X1 + X4:** one small UX release: long-press START, the wake hint, the mute chord in the info card, hint padding.
3. **X2:** `Artist - Title` for Ogg, in the same release.
4. Later: tell users the naming rule; audio-only detection.

## 6. Device checks

1. **X3:** Rondo Classic and Radio Paradise Mellow (FLAC) across 2–3 track changes: no title, or a stale one?
2. **X2:** one Ogg Vorbis station (e.g. Dance Wave!) and one Opus station (e.g. LISTEN.moe): confirm `title`/`artist` arrive separately on the device's mpv.
3. **X1 (if A is chosen):** hold START 0.8 s in radio → 熄屏; tap → 上一台; nothing fires twice.
4. **Still open from earlier records:** a real Wi-Fi radio-off during radio and TV playback.
