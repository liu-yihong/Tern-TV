# Tern TV — Phase 15: optional live streaming-info card (2026-12-17)

**Status: done.** Playback can now show a live **实时信息** card (network speed, buffer, resolution, fps, codec, video/audio bitrate, drops, A/V sync, current line). It is **off by default**, can be enabled in **设置 → 播放设置 → 播放信息**, and toggled during playback with **↑**. The choice is saved like `操作提示`.

## How to use
- During playback: **↑ (D-pad up) toggles** the card. When `操作提示` is on, the bottom strip shows `↑ 信息` when hidden and `↑ 隐藏` when shown; the card header also shows `↑ 隐藏`.
- Setting: **START → 设置 → 播放设置 → 播放信息 开/关** (5th row of the subpage; the root settings count stays 16). Default **关**. Setting it on makes the card auto-show on the next playback; `↑` toggles it and saves the preference immediately.
- `settings.txt` gains `play_info=on|off` (missing → off). Reset defaults sets it off and clears `state.stats`.
- Only **↑** during playback changed meaning; list navigation/other keys unchanged.

## Layout (proper card)
- Top-right card: x=642 y=24 w=356 h=306; themed bg, 2px border, title `实时信息` with a rule, right-top hint `↑ 隐藏`; label column left (fg), values right-aligned via `\an9` (accent). Values use `·` separators.
- 10 rows: 网速 / 缓冲 / 画面 / 帧率 / 编码 / 视频码率 / 音频 / 丢帧 / 音画同步 / 线路. Font 20 in all themes (Unifont for retro themes; Liberation Sans for modern).
- **Banner collision avoided:** while stats are shown, the top-left channel banner's max width is 590 and name is truncated to 12 units (instead of 800/20); the two cards can sit side by side. Screenshot `p15_stats_banner_early.png`.
- Stats are hidden while the connecting card is up; no overlap with the centred pause card (x≤622), play message (y700) or bottom strip (y714). Bottom hint was tightened from triple to single spaces so adding `↑ 信息`/`↑ 隐藏` still fits 972px (checked amber + modern).
- Panels should be normally in the dark theme chrome (bg/border); on amber the card uses amber border/cyan-ish text matching the OSD style.

## Metrics and units
Sampled every 1.0 s while playing with stats on (also sampled on show/file-loaded):
- **网速**: mpv `cache-speed` (bytes/s) → B/s, KB/s, or MB/s (1024 base). This is mpv's current I/O rate; it can read low when the cache is already full or a VOD file finished downloading, while 缓冲 shows remaining buffer.
- **缓冲**: `demuxer-cache-duration` seconds (`%.1f s`).
- **画面**: `width×height` (fallback dwidth/dheight).
- **帧率**: `estimated-vf-fps`, fallback `container-fps` (`%.1f fps`).
- **编码**: `video-codec` short name (h264→H.264, hevc→H.265, …) + `软解`/`硬解` from `hwdec-current` (currently always 软解 with `--hwdec=no`).
- **视频码率**: `video-bitrate` bits/s; fallback `packet-video-bitrate` kbps ×1000; `-` until mpv reports one (often several seconds after start, and unavailable on some streams).
- **音频**: `audio-codec` short name (aac→AAC, …) + `audio-bitrate` (fallback packet ×1000); `-` if missing.
- **丢帧**: `drop-frame-count`; fallback frame-drop-count + decoder-frame-drop-count.
- **音画同步**: `avsync` (`%+.3f s`).
- **线路**: `uth(channel name, 10) · lineIdx/lineCount`.

## Implementation notes
- `state.stats`/`state.statsData`; `play_line` sets `state.stats = (settings.play_info == "on")` and clears data; `file-loaded` samples; `draw_play_stats()` draws the card inside `draw_play_overlay()`; `mp.add_periodic_timer(1.0, …)` samples while playing+stats and redraws when not connecting.
- `on_play_key`: `UP` → `toggle_play_info()` (saves `play_info`, logs `play info: on/off`, samples and redraws).
- `play_help_text`: now single-space separators and a final dynamic `↑ 信息`/`↑ 隐藏` group.
- **Bug caught during testing:** `tonumber(mp.get_property(...))` received an extra return value from the Lua binding and raised `bad argument #2 to 'tonumber'`; wrapped reads in `pnum()`/`pstr()` single-assignment helpers. Retested: no Lua errors; stats and `play info` logs work.
- No changes to gptokeyb/launcher/update_sources/IPTV sources; no hardware-decode work.

## Verification
- amber: default `play_info=off` → stats absent, bottom hint `↑ 信息` (`p15_hidden_amber.png`); ↑ → `play info: on`, settings on, card shown (`p15_stats_amber.png`); ↑ again → off, settings off.
- modern: `play_info=on` → card auto-shown (`p15_stats_modern.png`).
- 播放设置: 5 rows, 5th 播放信息; RIGHT toggles 开; `play_info=on` saved (`p15_play_settings_on.png`).
- banner+stats side-by-side without overlap (`p15_stats_banner_early.png`), late card (`p15_stats_banner_late.png`).
- stats values observed: 网速 991 KB/s / 1.85 MB/s; 缓冲 21.5 s; 画面 1280×720; 帧率 25.0 fps; 编码 H.264 · 软解; 音频 AAC · 131 kbps; 丢帧 0; 音画 +0.000 s; 线路 CCTV-1 · 1/5. mpv property probe confirms units (video-bitrate ~3.20 Mbps when present, audio ~90–155 kbps, cache-speed bytes/s).
- Feature regression 23/23; baseline 16/16 (p15_feature_regression_run.txt / p15_full_regression_run.txt).
- About now Phase 15; release built as phase15-release record.

## Known limits
- 视频码率 can be `-` for the first seconds (or permanently for streams where mpv does not expose it); `音频` may show codec only early.
- 网速 is mpv's current cache I/O rate, not a speed test; it can be near zero when the buffer is full/finished—check 缓冲.
- No history graph or per-second log; no hardware decode (this build is software decode).
