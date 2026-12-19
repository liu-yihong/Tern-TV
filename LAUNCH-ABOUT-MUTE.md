# Tern TV — boot animation, About page and mute: design guide

**For:** git `3033a7b` (`uiux18`), 2026-12-19. A guide only; no project files were changed.
**Revised:** 2026-12-19, adding boot sounds (§1.8) and MP4 previews with sound. Revised again the same day: the sounds are now **synthesised on the handheld**, so no audio files ship at all (§1.8, "Size"). Then added a calmer quit page with a short themed goodbye (§4).
**Mockups:** in `launch-about-mute/`. The four retro sequences are drawn with the app's real 512×384 canvas (`bitmap.lua`), glyph atlases and mascot sprites. The modern one is a Pillow stand-in (Noto Sans CJK; on the device it would be ASS). **All device values in the mockups are samples**: RAM, firmware, battery and so on.

## Summary

- **Boot animation.** Each theme gets its own "computer starting up" sequence: DOS → BIOS self-test and a DOS start, amber → terminal login, green → Unix boot log, mono → 1-bit classic desktop start, modern → the tern gliding in. It's theatre with **real props**: every line shows something the app actually read (RAM, storage, sources, channel count, the channel being resumed). The last line waits for the real stream connection, which starts **behind** the animation, so the animation costs no time when auto-play is on.
- **Boot sounds.** Yes, it's possible, and each theme gets its own: PC-speaker beep and drive seeks for DOS, CRT hum, terminal bell and key clicks for amber, disk ticks and a double beep for green, a stylised tern call and icon "pops" for mono, a glide whoosh and a soft chime for modern.
  - **How:** the handheld's default audio device mixes several players (dmix), so a short clip plays in a **second, throwaway mpv** while the main one connects the stream.
  - **Assets: none.** A 135-line Lua module synthesises the chosen clip at launch, in 1–12 ms on a PC (estimated 10–120 ms on the handheld; measure it). That's 0 KB of audio instead of ≈305 KB of Ogg files, with every speed exact. Nothing is recorded, so there are no third-party sounds.
  - **Default:** off; turn it on under 设置 → 外观 → 开关机音效 (关 / 仅开机 / 仅退出 / 开机和退出).
- **About.** Four tabs (L1/R1): **概览 · 系统 · 许可 · 致谢**.
  - The 许可 tab shows the GPL notice that GPL-3.0 calls "Appropriate Legal Notices", opens the full `LICENSE` with X, and has a **QR code to the repository** (the rendered QR decodes correctly).
  - The tabs also add device info, credits generated from `THIRD_PARTY.md`, a diagnostics export and a "replay boot animation" option.
- **Quit.** A calm quit dialog with one real line ("今天看了 48 分钟 · 最后：CCTV-1 综合") and the mascot perched on its TV. After 退出 comes a goodbye of **under one second** that mirrors the theme's start-up:
  - DOS: `C:\>EXIT`;
  - amber and green: an old-TV power-off squeeze to a dot;
  - mono: a 1-bit dither fade;
  - modern: the tern flies off.

  Any key quits at once, and nothing plays when the sleep timer ends the app. 退出动画 turns the goodbye off, independently of the launch animation.
- **Mute.** There is none today, and every button is already used in playback. **Press L2 + R2 together** (the two volume buttons, like the "both volume keys" gesture on phones). Any single volume press while muted unmutes, as on a TV. A small speaker badge stays on screen while muted, so silence isn't mistaken for a broken stream. The chord logic is tested (7/7).

---

## 1. Boot animation

### 1.1 Today

| Fact (code) | Note |
|---|---|
| `retroview.lua:635` `draw_bitmap_splash()`: brand block, four **real** checks (设置 / 节目源 / 频道 / 恢复频道), countdown footer | Values are real; the duration is "branding time" |
| `tv.lua:2339` shows it only for DOS 386 / amber / green; **modern and mono are excluded** (old TVLive parity) | Your idea gives mono and modern a splash too |
| 1/2/3/5 s (`splash_seconds`), any key skips, repainted every 0.08 s for the mascot idle | The 12.5 fps repaint is already proven on the device, so text animation at that rate costs nothing new |
| `maybe_auto_start()` runs **after** the splash ends | With "自动播放上次频道" the splash adds its full duration to the time until video |
| Update restarts skip the splash | Keep that |
| The code comment at UX-E says "do not simulate a staged progress on a timer" (from an earlier audit of mine) | 1.2 explains how a boot animation can be fun without breaking that rule |

### 1.2 Ground rules: fun, but honest

1. **Every value is real.** Facts are read once before the first frame (§1.4). A fact that can't be read is **left out**; no value is ever made up.
2. **The pacing is theatre, the ending isn't.** Lines appear on a script, but the last "connected / ready" line is tied to a real event (playback start). If the stream connects faster, the line waits for the script; if it's slower, the line keeps counting real seconds (green: `A start job is running for CCTV-1 (1.4s)`). After 6 s the normal buffering UI takes over.
3. **It never slows the app down.** When start mode is 自动播放 or 回到上次频道 with auto-play, `loadfile` runs at t = 0 *behind* the animation, with audio muted until the reveal (§1.6).
4. **Any key skips straight in**, as today. DOS bonus: **SELECT during the BIOS screen opens 设置** ("SELECT = SETUP"), a real shortcut.
5. **Homage, not copies.** No real product names, logos or sounds: no MS-DOS, Microsoft, Award/AMI/Phoenix, Energy Star logo, Apple, Macintosh, "Welcome to Macintosh", the smiling-computer icon or a startup chime. Invented names instead (TernBIOS, TERN-DOS, VT-512) and **our own mascot-on-TV icon** for the mono theme.
6. **Sound is optional and off by default** (people use handhelds at night). When on, it plays in a separate player and never delays the stream (§1.8).

### 1.3 Sequences per theme (standard speed ≈ 3 s)

| Theme | Story | Preview |
|---|---|---|
| **DOS 386** | BIOS self-test on black → "Starting TERN-DOS…" → `CONFIG.SYS` lines → `C:\>TERNTV` → the blue UI draws in row by row | `boot-dos386.gif`, `boot-dos386-frames.png` |
| **琥珀终端** | CRT power-on line → phosphor brightens → terminal self-test → `login: tern` typed → last login → command typed → output → screen rolls into the list | `boot-amber.gif` |
| **绿色终端** | Unix-style log with timestamps → `[ OK ]` service lines → a "start job" that counts real connect time → `[ OK ] Started 恢复频道` → login prompt "准备就绪" | `boot-green.gif` |
| **经典黑白** | 1-bit dithered grey desktop → the **tern-on-TV** icon in a box → a rounded welcome box with a progress bar → icons appear one by one along the bottom, **crossed out when off** (e.g. hardware decode) → a menu bar slides in | `boot-mono.gif` |
| **现代** | The tern **glides in** (existing glide frames), lands as the logo → "Tern TV" fades in → a thin line that jumps at real milestones → one status line (读取设置 → 已载入 312 个频道 → 正在连接 CCTV-1…) → fade to the list | `boot-modern.gif` |

**DOS 386** (64×24 text cells at 8×16 on the 512×384 canvas; black background, then the blue theme):

```
TernBIOS v2026.12.19  (C) 2026 Tern TV Project                 [tern]
Rockchip RK3562 Quad-Core Cortex-A53 @ 2.0GHz
Memory Test :  2048000K OK          ← counts up to the real MemTotal
Detecting Storage .. SD /storage/roms exFAT  41.2G free
Detecting Display .. 1024x768 KMSDRM
Detecting Gamepad .. gptokeyb (PortMaster)
Detecting Network .. wlan0 up
Press any key to skip  ·  SELECT = SETUP
                         ── then ──
Starting TERN-DOS...
C:\>TYPE CONFIG.SYS
DEVICE=MPV.SYS /HWDEC=RKMPP          ← OFF / RKMPP from settings and edition
DEVICE=FONTS.SYS UNIFONT FUSION
SOURCES=8
C:\>TERNTV /SOURCE=GUOVIN_FULL
Loading 312 channels in 24 groups ...... OK
Resuming CCTV-1 综合
```

**绿色终端:**
- The timestamps are **real**: `Util.uptime_ms()` since the script loaded, so the boot log shows how fast Tern TV really is (`[    0.274113] Booting Tern TV …`).
- The `[ OK ]` lines are real steps: settings, sources, channels, decoder.
- The spinner line counts the real time until `playback-restart`.

**经典黑白 icons** (16×16, 1-bit, own designs, in the prototype). Each icon is a real item:

| Icon | Item |
|---|---|
| gear | settings |
| antenna | sources |
| list | channels |
| star | favourites |
| A | fonts |
| gamepad | gptokeyb |
| chip | hardware decode |

The bar fills as icons appear. Disabled features are drawn crossed out, so the parade tells the user something true about their setup.

### 1.4 Real facts: where each comes from

All are cheap file reads done once before the first frame (well under 5 ms in total). Anything missing is omitted.

| Fact | Source | Fallback |
|---|---|---|
| App version / build / edition | `Config.APP_VERSION`, `APP_BUILD`, `TERN_HWDEC_BUNDLE` | — |
| SoC / model | `/proc/device-tree/model`; `/proc/cpuinfo` (`Hardware`, CPU part); core count | omit the line |
| RAM | `/proc/meminfo` `MemTotal` (and `MemAvailable` for About) | omit |
| Storage | `statvfs` via LuaJIT FFI on `/storage/roms` (or `df -kP` once, async) | omit free space |
| File system | `/proc/mounts` line for `/storage/roms` | omit |
| Display | `Config.W/H` + `--vo=sdl`/KMSDRM | — |
| Network | `/sys/class/net/wlan0/operstate` | "no network" is also true, so show it |
| Battery | `/sys/class/power_supply/*/capacity`, `status` | omit |
| Gamepad helper | new `export TERN_GPTOKEYB="$GPK_BIN"` in the launcher | omit |
| mpv / FFmpeg / LuaJIT | `mp.get_property("mpv-version")`, `"ffmpeg-version"`, `jit.version` | omit |
| Sources, channels, groups, favourites, hidden lines | the app's own state (already loaded) | — |
| Resume channel | same logic as today's `resumeText` | — |
| Last run | the first line of the previous `launcher.log` before it is truncated (pass it via env), or the mtime of `resume.txt` | omit |
| Boot timing | `Util.BOOT_UPTIME_MS` / `uptime_ms()` | — |

Put the reader in `src/bootinfo.lua`. About → 系统 (§2.4) uses the same module.

### 1.5 Engine

- **Pure frame function.** `draw(canvas, ctx, t_ms)` per theme. A frame depends only on `t`, so the harness can snapshot any moment. `src/bootseq.lua` holds the retro scripts; modern goes in `modernview.lua`.
- **Scripts are data.** A list of `{ at = ms, text = … , cps = typing speed, style = … }` plus a few effects (count-up, warm-up, wipe, parade). The prototype `launch-about-mute/prototype/bootproto.lua` (~250 lines) has all four retro scripts and the helpers `typed()`, `blink()`, `dither()`, `icon()`, `rounded_box()`.
- **Speed.** One factor multiplies all `at` times: 快 0.5× (≈1.5 s), 标准 1× (≈3 s), 怀旧 2× (≈6 s; the memory test counts slowly). This replaces 1/2/3/5 s for this style.
- **Frame rate.** Keep the existing 0.08 s tick. For modern, redraw the ASS from the same timer. Don't rely on ASS `\t` / `\move` timing inside `osd-overlay` until it's tested on the device.
- **Custom colours.** The DOS self-test needs black and grey outside the theme palette. Use `fill_hex` and a small `Canvas:set_colour(key, hex)` helper (the prototype writes `c.cols` directly).
- **Hand-over.** The last ~300 ms draws the theme's real first screen (DOS rows, amber roll, mono menu bar, modern fade) and then calls `render()`, so the jump into the list isn't abrupt.

### 1.6 Starting playback behind the animation

| Step | Change |
|---|---|
| Start | If auto-play applies, call `play_selected()` right after the first splash frame instead of in `maybe_auto_start()` after it, and set `mute=yes` first |
| Render | `render()` (tv.lua:668) checks `state.playing` **first** and removes the bitmap. While `state.splash` is set, the splash must win: draw the splash overlay, and suppress the play overlays and the buffering banner |
| End | At the script end **and** `playback-restart` (or a 6 s cap): remove the overlay and restore `mute` to the user's own state (§3). A stream failure during the animation follows the normal failure path, after the reveal |
| Skip | Any key ends the animation at once; playback continues |

Result: a stream that takes 1–3 s to connect is hidden by the animation instead of being added to it.

### 1.7 Settings

Launch animation, quit animation and their sounds can each be turned off on their own. They are four rows in 设置 → 外观, plus two that only appear when they apply:

| Row (设置 → 外观) | Values (**default**) | Notes |
|---|---|---|
| 启动画面 | **开机动画** / 简洁 / 关 | Replaces `splash` on/off. 简洁 = today's card; 关 = straight to the list |
| ↳ 开机动画速度 | 快 / **标准** / 怀旧 | Only shown with 开机动画. Replaces `splash_seconds` for this style (简洁 keeps 1/2/3/5 s) |
| ↳ 开机动画频率 | **每次** / 每天第一次 | Only shown with 开机动画. Other launches that day use 简洁; the fun can wear off |
| 退出动画 | **开** / 关 | The quit goodbye (§4). 关 = quit at once after the dialog, as today |
| 开关机音效 | **关** / 仅开机 / 仅退出 / 开机和退出 | Sound is separate from the pictures: any animation can be silent. A sound plays only with its animation, so a choice whose animation is off is shown dimmed with the note `需先开启动画` |

The quit dialog (§4.2, with its watch-time line) stays either way, because it guards against an accidental quit.

**Migration:**
- `splash=0` → 关.
- `splash=1` → 开机动画, unless `splash_detail=0` was chosen, which suggests the user prefers less: then 简洁.

**Elsewhere:** About → 概览 gets **X 重播开机动画**, a good way to show off the themes (§2.6).

### 1.8 Boot sounds

**Can the app play them?** Yes. The constraint is that Tern TV runs **one mpv**, and during a boot animation with auto-play that mpv is busy connecting the stream. The handheld's ALSA default is `softvol → dmix → hw:0,0` (recorded in `docs/hardware-decode-gate2-preflight.md`). **dmix lets several players play at the same time**, so the clip can come from a second, short-lived player.

| Option | How | Verdict |
|---|---|---|
| **A. Second player (recommended)** | `Util.run_subprocess_async({ TERN_MPV_BIN, "--no-config", "--no-video", "--audio-display=no", "--really-quiet", "--volume=" .. v, clip })`. It's the same mpv binary, so no new dependency; it inherits `LD_LIBRARY_PATH` | The stream keeps connecting behind the animation. Sync is open-loop: start the animation clock when the player is launched, plus a latency constant measured on the device |
| B. Main mpv plays the clip first | `loadfile clip`, then the stream when the clip ends. The animation follows the clip's `time-pos`, so sync is exact | The stream waits for the clip (+3 s), unless `prefetch-playlist=yes` turns out to open the stream early (mpv calls it experimental; test it). Use B only as the fallback on firmware without dmix |
| C. `aplay` | WAV only; not known to exist on this firmware | Not needed |

**Implementation (option A):**
- **Launcher:** export the player path: `export TERN_MPV_BIN="$MPV_BIN"` just before mpv starts. That's the stock `/usr/bin/mpv`, or the bundle's mpv in hardware-decode mode.
- **Helper:** `Util.run_subprocess_async` must **return the handle** from `mp.command_native_async` (today it drops it): `local ok, h = pcall(…); return ok and h or nil`. Then a key press can stop the sound at once with `mp.abort_async_command(h)`, which kills the player.
- **Clip:** `bootsound.render(theme, speed, path)` writes the WAV (§"Size" below) and the player plays that file.
- **Clock:** sounds start after a 150 ms silent lead-in that covers the player's start. Begin the animation clock `SOUND_LATENCY_MS` after launching the player. Measure that constant on the device (start with 150; check below).
- **Volume:**
  - The clip plays at `settings.volume × 0.6`, and the device's `softvol` applies on top.
  - If the user's mute (§3) is on, or volume is 0, no sound plays at all.
  - The stream stays muted until the reveal, as in §1.6.
- **Failure:** if the player exits non-zero within 300 ms (no audio device, or busy without dmix), log it once and carry on silently. Never retry during the boot.
- **Speed:** each speed gets its own render, because stretching audio with mpv's `speed` would bend the beeps. The sounds keep their length; only the gaps between them change. With on-device synthesis this costs nothing extra.

**What each theme sounds like** (standard speed; the cues match the boot scripts):

| Theme | Sounds, in order |
|---|---|
| DOS 386 | power thump → soft ticks while the memory counts → **one POST beep** (988 Hz square, 160 ms) as "OK" appears → a drive seek per "Detecting…" line → drive stepping on "Starting TERN-DOS…" → key clicks for each typed `C:\>` character → drive chatter on "Loading … OK" → a short blip at the hand-over |
| 琥珀终端 | power thump + CRT degauss hum → terminal bell after the self-test → relay click on "CONNECTING … OK" → slow key clicks for `tern`, Return → fast clicks for the command, Return → a faint whoosh as the screen rolls up |
| 绿色终端 | quiet ticks for the kernel lines → a disk click pair per `[ OK ]` line → random disk activity during the start job → **double beep** (660/990 Hz) on `[ OK ] Started` |
| 经典黑白 | soft thump → a **stylised tern call** (two short triangle-wave sweeps) when the welcome box appears → one rising "pop" per icon (a pentatonic scale, 7 notes) → a click when the menu bar drops in. Deliberately not a big major chord, so it doesn't evoke a well-known computer's start-up sound |
| 现代 | an airy whoosh that pans from left to centre as the tern glides in → a soft two-note chime (a fifth) on landing → a faint high tick on "准备就绪" |

![Sound timeline](launch-about-mute/boot-sounds-timeline.png)

**Size: generate the sound on the handheld instead of shipping files**

The first version shipped 15 Ogg Vorbis clips, ≈305 KB. Measured alternatives:

| Approach | 15 clips (3 speeds) | 5 clips (standard speed only) | Notes |
|---|---|---|---|
| Ogg Vorbis q3, stereo 48 kHz | 305 KB | 105 KB | The first version |
| Vorbis q0, mono 22 kHz, silent tail cut | 147 KB | 49 KB | Mono loses only the modern whoosh's pan |
| Opus 24 kbps, mono, tail cut | 151 KB | 49 KB | |
| Opus 16 kbps, mono, tail cut | 97 KB | 31 KB | The smallest file option |
| **Synthesise on the device** | **0 KB** | **0 KB** | `src/bootsound.lua`, 135 lines (≈6 KB of source, like any other module) |

**Recommended: synthesise on the device.** Every sound here is maths (square waves, sines, filtered noise, decaying envelopes), so the generator itself can be the asset:

- **Module:** `launch-about-mute/prototype/bootsound.lua` is a direct LuaJIT port of the generator.
  - It uses FFI buffers and a fixed-seed random generator, so the same sound plays on every launch.
  - It outputs **24 kHz mono 16-bit WAV**; 24 kHz is plenty for beeps and clicks.
  - It cuts the silent tail.
  - `M.render(theme, speed, path)` returns the clip length in ms.
- **Speed:** rendering takes **1–12 ms per clip** on the workspace PC (modern, with its long noise sweep, is the slowest). The handheld's Cortex-A53 cores are much slower, so expect roughly **10–120 ms**: measure it (device check 4 below).
- **Faithful:** compared with the Python version, the loudness envelopes correlate at 0.96–1.00, and 60 of 67 sound onsets fall in the same 50 ms slot. The rest are random disk clicks that land elsewhere because the random sequence differs.
- **Exact speeds:** any speed factor renders exactly, so 快 / 标准 / 怀旧 cost nothing extra. Even a future speed or theme just needs a few lines of script.
- **Caching:** render the chosen clip once to `$HOME/.cache/boot-<theme>-<speed>-g<N>.wav`, where `N` is a generator version constant. That's 70–140 KB on the SD card, only for the theme in use. Re-render only when the theme, speed or generator version changes, so normal launches pay nothing. Without a cache, rendering at every launch would block the first frame for the render time; acceptable if the device measurement stays under ~50 ms.
- **Licence:** the sound is produced by your own GPL-3.0-or-later code; nothing else is involved.

**Fallback if on-device synthesis is ever unwanted:** ship **Opus 16 kbps mono, standard speed only: 31 KB** for all five themes, and use the same clip at every speed (the beeps then drift from the picture at 快 and 怀旧).

**Reference material** (`launch-about-mute/`):

| | |
|---|---|
| `boot-<theme>.mp4` | Previews with sound, using the **on-device generator's output** (`bootsound.lua`, standard speed) |
| `audio/boot-<theme>-<speed>.ogg` | The first version's clips from the Python generator, kept for listening comparisons. **Not meant to ship** |
| `prototype/bootsound.lua`, `prototype/bench_sound.lua` | The on-device generator and the timing benchmark |
| `prototype/make_boot_sounds.py` | The original Python generator (makes the `.ogg` references) |

**Tests:**
- **Harness:**
  - the player arguments (path per theme and speed, volume = 60 % of the setting);
  - no player when muted, at volume 0 or when 开关机音效 excludes the moment (开机 or 退出);
  - a key press aborts the player;
  - a quick failure is logged once and the animation continues;
  - the stream still starts behind the animation.
- **Generator (`bootsound.lua`, runs in the existing LuaJIT harness):**
  - the same bytes twice in a row;
  - every theme and speed renders, within its length and peak limits;
  - the cache is reused when theme, speed and version match, and re-rendered when any of them changes.
- **Device:**
  1. **dmix check.** While a channel plays, run `mpv --no-config --no-video assets/sounds/boot-dos386-standard.ogg` over SSH. Both must be heard, and the stream must not stutter.
  2. **Latency.** Film the screen with a phone, measure the gap between "Memory Test … OK" and the beep, and set `SOUND_LATENCY_MS` from it.
  3. **Loudness.** Check through the speaker and headphones at volume 80.
  4. **Render time.** Run `bench_sound.lua` with the device's LuaJIT, or log the time of `bootsound.render` on the first launch. Under ~50 ms, rendering at every launch is fine; above that, keep the cache.

### 1.9 Tests

- **Snapshots:** a few `t` values per theme, compared with checked-in PNGs through the harness's frame path.
- **Real values only:** run with an empty `ctx`; every optional line must disappear, and no "nil" or "?" may appear.
- **Skip:** any key ends the animation; SELECT on DOS opens 设置.
- **Speed:** each factor gives the expected length.
- **Settings:** "每天第一次" chooses 简洁 on the second launch of the day.
- **Playback behind:** splash wins over the play overlay; mute is restored; on failure, the failure UI appears after the reveal.
- **Device:** frame time stays within the existing `[bench]` budget, and the cold start to video with auto-play is no slower than today.

---

## 2. About page

### 2.1 Today

One screen with:
- version and edition;
- program slot;
- mpv version;
- decoder;
- data directory;
- source and channel counts;
- "开源许可见 THIRD_PARTY.md";
- "检查新版本：A";
- the mascot.

It is in both `modernview.lua:392` and `retroview.lua:525`.

### 2.2 Proposed: four tabs (L1/R1, as in Settings)

![About tabs, DOS 386](launch-about-mute/about-tabs-dos386.png)

| Tab | Keys | Content |
|---|---|---|
| **概览** | A 检查新版本 · X 重播开机动画 · B 返回 | Version, edition, slot; update status (`上次检查 今天 09:12 · 已是最新`); this launch's start-up time from `[bench]` (`本次启动 274 ms`); counts (sources, channels, favourites, hidden lines, link sources); mascot |
| **系统** | Y 导出诊断信息 | Device facts (§2.4) |
| **许可** | X 许可证全文 | Licence notice, source link + QR, content disclaimer (§2.3) |
| **致谢** | ↑↓ 滚动 | Components, fonts and playlist providers with their licences (§2.5) |

### 2.3 许可 tab

GPL-3.0 defines **"Appropriate Legal Notices"** (§0). An interactive program shows them when it has a convenient, visible place that:
- gives a copyright notice;
- says there is no warranty;
- says users may share the program under the licence;
- says how to view the licence.

§5(d) requires modified versions that others distribute to keep showing them. Putting them in your own build sets the example for forks. The tab covers all four:

```
Tern TV 2026.12.19 (uiux18) · 完整版
Copyright (C) 2026 liu-yihong 及贡献者
本程序是自由软件：你可以依据 GNU 通用公共许可证第 3 版或（按你的选择）
任何更高版本重新发布和修改它。本程序不提供任何担保。
源代码  github.com/liu-yihong/Tern-TV                       [QR]
字形 SIL OFL 1.1 · 拼音数据 MIT
节目源来自第三方公开列表。Tern TV 不提供、不托管任何直播内容。
```

- **X 许可证全文** opens `LICENSE` in the existing log viewer (paging with L1/R1). The English text is the official one; the on-screen summary is your own notice, not a translation of the licence.
- **Full edition:** add a line `源码与书面提供：见 SOURCE.txt` and let Y open `SOURCE.txt`.
- **The content disclaimer** matters for an IPTV app: it says plainly that Tern TV plays third-party lists and hosts nothing.
- **QR code:**
  - Generate it at build time, not on the device. A script (like `spike/make_glyphs_atlases.py`) uses the `segno` library (BSD-3) to write `src/qr_repo.lua`: 29 strings of 29 modules for this URL (version 3, level M).
  - **Draw size:** 4 virtual px per module (8 physical px) with a 4-module white border, about 264 px on the screen. That is easily scanned.
  - The mockup's QR decodes to `https://github.com/liu-yihong/Tern-TV` (checked with OpenCV).
  - **Modern theme:** draw it with ASS `\p` rectangles, merging runs of dark modules per row to keep the command short.
  - **Mono theme:** use it as is, black on white.

### 2.4 系统 tab

Same reader as the boot animation (`bootinfo.lua`, §1.4), plus:

| Row | Source |
|---|---|
| 设备 | `/proc/device-tree/model` |
| 固件 | `/etc/os-release` (`NAME`, `VERSION`) and `/proc/version` (kernel) |
| 内存 | `MemAvailable` / `MemTotal` |
| 存储 | `statvfs` on `/storage/roms`, plus the file system from `/proc/mounts` |
| 电量 | `capacity` + `status` |
| 网络 | `operstate` (no SSID or IP needed) |
| 播放器 | mpv version + which binary (`TERN_HWDEC_BUNDLE`, current decoder) |
| 组件 | FFmpeg, LuaJIT |
| 手柄 | `TERN_GPTOKEYB` |
| 程序 | `TERN_APP_DIR` slot · build · `TERN_BUNDLE_ID` |
| 数据 | `Config.HOME` |
| 运行 | session uptime; today's watch time (sum of play durations, local only) |

**Y 导出诊断信息** writes `/storage/roms/TV/tern-diagnostics-<date>.txt` and confirms with a toast showing the path. The file contains this tab, the settings, and the last 200 lines of `tern.log` and `launcher.log`. That's one file to attach to a GitHub issue. Strip URL query strings first, because tokens sometimes sit there.

### 2.5 致谢 tab

Generate this list from `THIRD_PARTY.md` (and `LIBRARIES.tsv` for the full edition) **at build time**, into `src/credits.lua`, so it can never drift from the licence files. It holds one line per component: name · version · licence. Examples of what it should cover:
- mpv;
- the FFmpeg build;
- the hardware-decode libraries (full edition);
- LuaJIT;
- the four fonts;
- pypinyin;
- PortMaster's gptokeyb (used, not shipped);
- the playlist providers (Guovin iptv-api, YueChan Live, iptv-org): credited as sources of the lists, without implying endorsement.

### 2.6 Small extras for 概览

- **X 重播开机动画:** runs the current theme's sequence (§1).
- **Easter egg:** pressing Y five times on 概览 makes the tern take off and glide across the screen (the glide frames already exist), then land back.

---

## 3. Mute in playback

### 3.1 Today

There is no mute (`grep mute src/*.lua` only finds a colour variable). Volume is L2/R2 ±5 % via `change_volume()` (tv.lua:1224). Every button already has a job in playback (`on_play_key`, tv.lua:~1385):

| Button | Playback action |
|---|---|
| A | pause |
| B | stop |
| X | next line (same as →) |
| Y | favourite |
| START | previous channel |
| SELECT | cycle info overlay |
| L1 / R1 | channel −/+ (same as ↑/↓) |
| L2 / R2 | volume −/+ |
| D-pad | ↑↓ channel, ←→ line |

### 3.2 Options

| Option | For | Against |
|---|---|---|
| **L2 + R2 together** | Uses the two volume buttons, so it's easy to discover and remember (like the "both volume keys" gesture on phones). Instant, works in every theme. No new key, nothing remapped | Needs a 200 ms chord window and must undo the first half (solved, §3.4) |
| Hold L2 | Familiar from remotes | Needs key-up events (complex bindings), and either delays every tap or changes volume before muting |
| L2 down to 0 % = mute | Nothing to learn | Loses the previous level, and 0 % looks like a broken stream |
| Remap X (it duplicates →) to mute | One button | Breaks the "X = 线路" habit from the list screen |
| Menu item | Simple | Several presses; the menu isn't available during playback |

**Recommendation: L2 + R2.**

### 3.3 Behaviour

- **L2 + R2 (within 200 ms)** toggles mpv's `mute` property; the volume level stays as it was.
- **A single L2 or R2 while muted** unmutes and changes the level, as on a TV.
- **Visible state:**
  - The volume OSD shows `静音` with a crossed-speaker icon, or `音量 80%` after unmuting.
  - A **small speaker badge** stays in the corner while muted.
  - The channel banner on zap adds `· 静音`, so silence isn't taken for a stream with no audio.
- **Scope:**
  - Mute survives channel and line changes (it's a player property).
  - It is **not** saved, so each launch starts with sound. A user who forgot they muted never thinks the app is broken.
  - It also works in the channel list (volume keys work there when `volume_scope` allows).
- **Other features:**
  - Listen-only mode with mute: wake the screen for 5 s with the badge visible, so the user sees why it's silent.
  - The sleep-timer volume fade is unaffected (it uses `volume`).
  - The boot animation (§1.6) mutes during the reveal and then restores the **user's** mute state, not "unmuted".
- **Hints:** the playback help changes `L2/R2 音量` → `L2/R2 音量 · 同按 静音` (`overlays.lua:89`).

### 3.4 Chord logic (tested)

The first half of a chord has already changed the volume by the time the second key arrives, so the second key undoes it. It records whether the player was muted *before* the chord; otherwise a chord made while muted would unmute and then mute again.

```lua
local CHORD_MS = 200
local last = nil   -- first half of a possible chord
local function volume_key(k)                      -- k = "v" (L2) or "b" (R2)
  local now = Util.uptime_ms()
  if last and last.key ~= k and now - last.at <= CHORD_MS then
    mp.set_property_number("volume", last.volume)  -- undo the first step
    mp.set_property_bool("mute", not last.muted)   -- toggle from the state before the chord
    settings.volume = last.volume; last = nil
    return show_mute_osd()
  end
  last = { key = k, at = now, volume = mp.get_property_number("volume") or settings.volume,
           muted = mp.get_property_bool("mute") or false }
  mp.set_property_bool("mute", false)              -- any single volume key unmutes
  change_volume(k == "v" and -5 or 5)
end
```

`launch-about-mute/prototype/mute_chord.lua` runs this logic with a stand-in for mpv. Results, 7/7 pass:

| Case | Result |
|---|---|
| R2 alone | +5 |
| L2 then R2 within 200 ms | mutes, level unchanged |
| The chord again | unmutes, level unchanged |
| Both keys at the same instant | mutes |
| Single R2 while muted | unmutes and raises |
| L2 twice | not a chord |
| L2 then R2 300 ms apart | two normal steps |

Call `volume_key` from both places that handle `v`/`b` (`on_play_key` and the list key handler). Then add harness tests for these cases plus the OSD text, the badge, the banner suffix and the boot-animation restore.

---

## 4. Quit page

### 4.1 Today

- **Dialog:** the generic confirm in every theme: title `退出 Tern TV？`, empty text, `继续看` / `退出`. It is raised in `tv.lua:1604` (menu) and `tv.lua:2069` (first-run screen). The second path skips `Power.set_backlight_off(false)`.
- **On 退出:** `save_settings()`, then `mp.command("quit")` at once, so the screen just cuts to EmulationStation.
- **Elsewhere:** the sleep timer's "退出 Tern TV" ending also quits.

### 4.2 Proposal: calm, short, real

![Quit dialog and goodbye, all themes](launch-about-mute/quit-frames.png)

**Dialog:**
- **Real line:** keep it to one, `今天看了 48 分钟 · 最后：CCTV-1 综合` (today's watch time and the last channel; drop either part when unknown).
- **Mascot:** small, perched on its TV (the existing `perch_sleek` sprite).
- **Theme touches:** DOS gets the black text-UI drop shadow and mono a 1-bit drop shadow; modern dims the list behind a rounded card.
- **Focus:** stays on `继续看`, as today.

**Goodbye** (after 退出; ≤ 1 s; any key quits immediately):

| Theme | Picture | Sound (if 开关机音效 includes 退出) |
|---|---|---|
| DOS 386 | The blue UI wipes to black → `Saving settings …… OK` → `C:\>EXIT` typed → `晚安。下次见。` with a blinking cursor | key click, typing, two falling beeps |
| 琥珀终端 | `$ logout` typed → `settings saved.` → `Connection closed. 晚安。` → **CRT power-off**: the picture squeezes to a bright line, then a dot that fades | typing, Return, a falling whine with a soft thump and static |
| 绿色终端 | `[ OK ] Saved settings.` → `[ OK ] Stopped 频道列表.` → `[ OK ] Reached target 关机 · 晚安.` → CRT power-off | three ticks, then the same power-off, quieter |
| 经典黑白 | dither desktop + box `正在保存设置…` → `晚安，回头见。` → the screen fades through 1-bit dither steps to black | soft click, the boot's tern call falling, a low thump at black |
| 现代 | the dialog fades → the tern takes off and glides out to the upper right → `晚安` fades in and out → black | the boot's two-note chime, descending, and a whoosh |

**Rules:**
- **Real:** `Saving settings … OK` reports the actual `save_settings()` result; on failure the line says `保存失败` and the app still quits.
- **Sign-off by the clock:** 05:00–17:59 `回头见`, 18:00–23:59 `晚安`, 00:00–04:59 `早点休息`.
- **Silent cases:** when the **sleep timer** ends the app, or listen-only has the screen dark, skip the goodbye and the sound entirely: someone may be asleep.
- **Settings:** the goodbye has its own row, **退出动画 开/关**, and its sound is the 退出 part of **开关机音效** (§1.7). Launch and quit can be switched off independently, and so can their sounds.

### 4.3 Implementation

- **One function:** `quit_app(reason)` replaces both `on_ok` bodies and the sleep-timer exit:
  1. `save_settings()`.
  2. `Power.set_backlight_off(false)`.
  3. If allowed, set `state.goodbye = { started = now, saved = ok }`, start the sound and tick at 0.08 s.
  4. Call `mp.command("quit")` when the script ends, or on any key.
- **Engine:** the same `bootseq.lua` as the boot animation, with one `quit` script per theme. The canvas prototype is `prototype/quitproto.lua`; it includes the CRT power-off (`crt_off`) and 1-bit fade (`dither_level`) effects. The modern mockup is `prototype/modern_quit.py`.
- **Sound:** `bootsound.lua` now also renders `quit_<theme>`. The clips are 0.9–1.3 s and take 1.4–9.3 ms to render on the workspace PC; cache them with the boot clip. Start the player with the subprocess `detach = true` option, so the last echo isn't cut when the app quits. Check that both mpv builds on the device accept it; if one doesn't, quit 150 ms after the sound ends instead.
- **Tests:**
  - `quit_app` from all three paths;
  - any key quits during the goodbye;
  - no goodbye or sound for the sleep timer or a dark screen;
  - every combination of 启动画面, 退出动画 and 开关机音效, including dimmed sound choices and migration of old `settings.txt` files;
  - the save-failure line;
  - sign-off by hour;
  - snapshot frames per theme.

## 5. Suggested order

1. **Mute:** small, self-contained, immediately useful.
2. **About tabs:**
   - 许可 with the QR and the full licence viewer first (it closes the GPL notice gap);
   - then 系统 with diagnostics export;
   - then 致谢 generated at build time.
3. **Boot animation:**
   - `bootinfo.lua` first (About → 系统 uses it too);
   - then the engine with one theme (DOS 386);
   - then the other three retro scripts;
   - then modern;
   - then playback behind the animation;
   - last, boot sounds (they need the measured latency from the device check).
4. **Quit goodbye:** reuses the boot engine and sound module, so it comes last and is small.

## Files in `launch-about-mute/`

| File | What |
|---|---|
| `boot-dos386.gif`, `boot-amber.gif`, `boot-green.gif`, `boot-mono.gif`, `boot-modern.gif` | Full sequences at standard speed (1024×768) |
| `boot-dos386.mp4`, `boot-amber.mp4`, `boot-green.mp4`, `boot-mono.mp4`, `boot-modern.mp4` | The same sequences **with sound**, generated by `bootsound.lua` |
| `audio/boot-<theme>-<speed>.ogg` | First-version reference clips from the Python generator; **not meant to ship** (§1.8) |
| `boot-sounds-timeline.png` | Waveform of each standard clip with the script's visual cues overlaid |
| `boot-*-frames.png` | Four key frames per theme |
| `about-tabs-dos386.png` | About → 许可 (with QR) and About → 系统 |
| `quit-<theme>.mp4`, `quit-frames.png` | The quit dialog and goodbye for each theme, with sound |
| `prototype/bootproto.lua` | The four retro scripts on the real canvas (LuaJIT; it points at a copy of `src/`, so adjust `package.path`) |
| `prototype/about_proto.lua`, `prototype/modern.py`, `prototype/mute_chord.lua` | The About mockup, the modern mockup, and the chord test |
| `prototype/bootsound.lua`, `prototype/bench_sound.lua` | **The on-device sound generator** (boot and quit) and its timing benchmark |
| `prototype/quitproto.lua`, `prototype/modern_quit.py` | The quit mockups |
| `prototype/make_boot_sounds.py` | The original Python generator (reference clips) |
