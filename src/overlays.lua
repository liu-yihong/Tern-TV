-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV playback overlays and status cards: channel banner, play messages,
-- hints bar, play info card, buffering/connecting/paused cards, volume OSD,
-- and the SELECT overlay cycle (hints -> hints + info -> hidden).  Also owns
-- the idle/clock repaint timers and the decoder-label helper used by About and
-- the settings screen.  Extracted from tv.lua (AUDIT-4 R2).  Loadable on its
-- own: require("overlays"); the caller hands in the shared context via .new(env).
local M = {}

function M.new(env)
  local state, settings = env.state, env.settings
  local Config, Util, log = env.Config, env.Util, env.log
  local U, Mascot = env.U, env.Mascot
  -- env.ModernUI is read late (env lookup at call time): tv.lua sets it after .new().
  local api = {}

  -- Shared constants/helpers used throughout the drawing code (local aliases keep
  -- the hot paths short; all values come from config.lua / util.lua).
  local W, H = Config.W, Config.H
  local THEMES, MODERN = Config.THEMES, Config.MODERN
  local BUFFER_SWITCH_SECONDS, BUFFER_LONG_SECONDS = Config.BUFFER_SWITCH_SECONDS, Config.BUFFER_LONG_SECONDS
  local CODEC_SHORT, AUDIO_SHORT = Config.CODEC_SHORT, Config.AUDIO_SHORT
  local esc, utf8chars, uth = Util.esc, Util.utf8chars, Util.uth
  local ass_text_units = Util.ass_text_units
  local fmt_bytes_rate, fmt_bits, short_codec = Util.fmt_bytes_rate, Util.fmt_bits, Util.short_codec
  local uptime_ms = Util.uptime_ms
  local ov, vol_ov = env.ov, env.vol_ov

  local function hw_active()
    local cur = nil
    pcall(function() cur = mp.get_property("hwdec-current") end)
    if state and state.playing and state.loaded and cur and cur ~= "" then
      return cur ~= "no" and cur ~= "nil", tostring(cur)
    end
    local opt = nil
    pcall(function() opt = mp.get_property("hwdec") end)
    if opt and opt ~= "" and opt ~= "no" and opt ~= "nil" then return true, tostring(opt) end
    if cur and cur ~= "" and cur ~= "no" and cur ~= "nil" then return true, tostring(cur) end
    return false, "no"
  end
  local function decoder_label()
    local on, mode = hw_active()
    if on then return "硬件解码 (" .. mode .. ")" end
    return "软件解码"
  end

  function api.set_toast(msg)
    state.toast = msg
    state.toastSeq = state.toastSeq + 1
    local seq = state.toastSeq
    mp.add_timeout(2.5, function()
      if state.toastSeq == seq then state.toast = nil; if env.render then env.render() end end
    end)
  end

  local show_play_message
  local function toast(msg)
    if state.playing then show_play_message(msg); return end
    api.set_toast(msg)
    env.render()
  end


  local function overlay_style()
    local th = THEMES[settings.theme]
    if th then
      return { bg = th.bg, border = th.accent or th.fg, fg = th.fg,
        accent = th.highlight or th.accent or th.fg, dim = th.dim or th.fg,
        key = th.accent or th.highlight or th.fg, empty = th.dim or th.fg, font = th.font or "Unifont" }
    end
    return { bg = Util.rgb_bgr(MODERN.bg), border = Util.rgb_bgr(MODERN.border), fg = Util.rgb_bgr(MODERN.fg),
      accent = Util.rgb_bgr(MODERN.highlight), key = Util.rgb_bgr(MODERN.focusBg), dim = Util.rgb_bgr(MODERN.dim),
      empty = Util.rgb_bgr(MODERN.empty), font = MODERN.font }
  end

  local function add_overlay_box(lines, x, y, w, h, st)
    local sh = {}
    Util.chrome_rect(sh, x, y, w, h, st.bg)
    Util.chrome_frame(sh, x, y, w, h, st.border, 2)
    for _, l in ipairs(sh) do lines[#lines + 1] = l end
  end

  local function is_radio() return state.radioMode == true end

  -- Radio mode (source filename contains radio/电台/广播): the playing screen
  -- is a full-screen listening view.  Now-playing metadata comes from mpv
  -- (ICY StreamTitle / title, case-insensitive); media-title is only a clean
  -- fallback and never a URL or the station name.  No artwork: a text mark and
  -- an ON AIR accent are used instead.
  local function radio_station_name()
    local r = state.playRow
    local raw = r and (r.name or r.key) or ""
    local mui = env.ModernUI
    if mui and type(mui.display_name) == "function" then
      local ok, n = pcall(mui.display_name, raw); if ok and n then raw = n end
    end
    return tostring(raw or "")
  end
  local function clean_radio_title(v)
    local s = tostring(v or "")
    local q = s:match("StreamTitle%s*=%s*'(.-)'") or s:match('StreamTitle%s*=%s*"(.-)"')
    if q then s = q end
    s = s:gsub("^%s+", ""):gsub("%s+$", "")
    s = s:gsub("^'(.*)'$", "%1"):gsub('^"(.*)"$', "%1")
    return (s:gsub("^%s+", ""):gsub("%s+$", ""))
  end
  local radio_bad_utf8 = {}
  local function radio_log_bad_utf8(station)
    local key = tostring(station or "")
    if radio_bad_utf8[key] then return end
    radio_bad_utf8[key] = true
    log("radio metadata: invalid UTF-8 ignored for station " .. key)
  end
  -- AUDIT-9 W1: reject only what cannot be a song.  Real ICY titles may contain
  -- & ? # = and often end in a dot-number ("Op.9 No.2", "K.331", "Vol.3"); only
  -- no-space filename/URL/query shapes are junk here.  The stricter "Artist -
  -- Title" requirement stays specific to the media-title fallback below.
  local MEDIA_EXT = { mp3 = true, aac = true, aacp = true, m3u8 = true, m3u = true, pls = true,
                      ogg = true, opus = true, flac = true, ts = true }
  local function looks_like_file_or_url(t)
    if t:match("^[%a][%w+.-]*://") or t:match("^//") then return true end
    if t:find("%s") then return false end                 -- real titles have spaces
    local ext = (t:match("%.([%w]+)$") or ""):lower()
    if MEDIA_EXT[ext] then return true end                -- play.mp3, index.m3u8, ;listen.mp3
    return t:find("[?&=#]") ~= nil                        -- stream?sid=1 (no spaces)
  end
  local function radio_meta_candidate(raw, station, media_title)
    local t = clean_radio_title(raw)
    if t == "" then return nil end
    -- AUDIT-8 V7: ICY titles are raw bytes.  Reject non-UTF-8 (GBK etc.) so
    -- libass never shows mojibake; the caller logs once per station.
    if Util and Util.is_valid_utf8 and not Util.is_valid_utf8(t) then return nil, "utf8" end
    local low = t:lower()
    local st = tostring(station or ""):lower()
    local base = st:gsub("%s+·.*$", "")
    -- Metadata can also carry junk: mpv title= often mirrors the station name
    -- or "Unknown", and some URLs surface as file-name titles.  Apply the same
    -- guard to metadata values, not just media-title.
    if low == st or low == base then return nil end
    if low == "unknown" or low == "n/a" or low == "none" or low == "undefined" then return nil end
    if looks_like_file_or_url(t) then return nil end
    -- AUDIT-8 V2 / AUDIT-9 W1: only the media-title fallback needs the clean
    -- "Artist - Title" shape; genuine metadata keeps symbols/dot endings.
    if media_title and t:find(" - ", 1, true) == nil then return nil end
    return t
  end
  local function radio_now_playing()
    local station = radio_station_name()
    local found = {}
    local ok, m = pcall(mp.get_property_native, "metadata")
    if ok and type(m) == "table" then
      for k, v in pairs(m) do
        if type(v) == "string" then
          local lk = tostring(k):lower()
          if (lk == "icy-title" or lk == "streamtitle" or lk == "title" or lk == "artist")
            and (found[lk] == nil or found[lk] == "") then found[lk] = v end
        end
      end
    end
    -- AUDIT-10 X2: valid ICY candidates win (icy-title then streamtitle).  If
    -- an ICY value is junk/invalid UTF-8, try the next candidate instead of
    -- stopping.  Without ICY, Ogg Vorbis/Opus often send title + artist in
    -- separate tags: compose "Artist - Title" only when the title has no
    -- existing " - " and the artist is valid; if the artist is junk/invalid,
    -- fall back to the valid title alone.  An artist alone never shows.
    local bad = false
    local function try_meta(raw)
      local c, b = radio_meta_candidate(raw, station)
      if b then bad = true end
      return c
    end
    local chosen
    for _, key in ipairs({ "icy-title", "streamtitle" }) do
      if not chosen and found[key] ~= nil and found[key] ~= "" then chosen = try_meta(found[key]) end
    end
    if not chosen then
      local tc
      if found["title"] ~= nil and found["title"] ~= "" then tc = try_meta(found["title"]) end
      if tc then
        local tclean = clean_radio_title(found["title"])
        local aclean = clean_radio_title(found["artist"] or "")
        if aclean ~= "" and tclean:find(" - ", 1, true) == nil then
          local ac = try_meta(found["artist"])
          if ac then chosen = try_meta(ac .. " - " .. tc) or tc else chosen = tc end
        else
          chosen = tc
        end
      elseif found["artist"] ~= nil and found["artist"] ~= "" then
        -- artist-only: validate for the once-per-station invalid-UTF-8 log;
        -- never render the artist without a title.
        try_meta(found["artist"])
      end
    end
    if bad then radio_log_bad_utf8(station) end
    if chosen then return chosen, true end
    local okm, mt = pcall(mp.get_property, "media-title")
    if okm and type(mt) == "string" then
      local t, bad2 = radio_meta_candidate(mt, station, true)
      if bad2 then radio_log_bad_utf8(station) end
      -- mpv often fills media-title with the URL's file name (play.mp3,
      -- index.m3u8, stream.opus?...), the host label or "Unknown" when a
      -- stream has no ICY title.  Only a clean "Artist - Title" may stand in
      -- for missing metadata.
      if t then return t, true end
    end
    return "等待曲目信息…", false
  end
  local function fit_ass_text(s, fs, maxw)
    s = tostring(s or "")
    if ass_text_units(s, fs) <= maxw then return s end
    local n = #utf8chars(s)
    while n > 1 and ass_text_units(uth(s, n), fs) > maxw do n = n - 1 end
    return uth(s, n)
  end
  -- AUDIT-8 V4: level bars step once per second while audio is on air and go
  -- flat/dim for paused or buffering; the top-right status swaps in place.
  local RADIO_BARS = {
    { 16, 30, 22, 42, 28, 36, 18 },
    { 24, 18, 38, 26, 44, 22, 30 },
    { 34, 26, 16, 38, 20, 42, 28 },
    { 20, 40, 30, 18, 36, 26, 44 },
  }
  local RADIO_FLAT_BARS = { 8, 8, 8, 8, 8, 8, 8 }
  local function radio_status()
    if state.buffering and state.bufferingVisible then return "● 缓冲中", false end
    if state.paused then return "Ⅱ 已暂停", false end
    return "● ON AIR", true
  end
  local function radio_bars(active)
    if not active then return RADIO_FLAT_BARS end
    return RADIO_BARS[(math.floor(uptime_ms() / 1000) % #RADIO_BARS) + 1]
  end
  local function draw_radio_modern(out)
    local T = U.T
    local status, active = radio_status()
    U.rect(out, 0, 0, W, H, T.canvas)
    U.rect(out, 64, 56, 6, 40, T.accent)
    U.text(out, 84, 76, "Tern TV · 电台", 30, T.accent, 4, true)
    U.text(out, 960, 76, status, 28, active and T.accent or T.dim, 6, true)
    U.text(out, 512, 214, "正在收听", 28, T.dim, 5, false)
    U.text(out, 512, 286, U.fit(radio_station_name(), 64, 880), 64, T.text, 5, true)
    U.rect(out, 372, 344, 280, 3, T.accent)
    local now, live = radio_now_playing()
    U.text(out, 512, 392, "正在播放", 26, T.dim, 5, false)
    U.text(out, 512, 444, U.fit(now, 40, 880), 40, live and T.text or T.dim, 5, true)
    if not live then U.text(out, 512, 494, "电台直播", 26, T.dim, 5, false) end
    for i, hh in ipairs(radio_bars(active)) do U.rect(out, 460 + (i - 1) * 16, 620 - hh, 8, hh, active and T.accent or T.dim) end
  end
  local function draw_radio_retro(lines, st)
    local status, active = radio_status()
    local status_col = active and st.accent or st.dim
    Util.chrome_rect(lines, 0, 0, W, H, st.bg)
    Util.chrome_rect(lines, 64, 56, 6, 40, st.accent)
    lines[#lines + 1] = string.format([[{\an4\pos(84,76)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, st.accent, esc("Tern TV · 电台"))
    lines[#lines + 1] = string.format([[{\an6\pos(960,76)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, status_col, esc(status))
    lines[#lines + 1] = string.format([[{\an5\pos(512,214)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, st.dim, esc("正在收听"))
    lines[#lines + 1] = string.format([[{\an5\pos(512,286)\fs60\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, st.fg, esc(fit_ass_text(radio_station_name(), 60, 880)))
    Util.chrome_rect(lines, 372, 344, 280, 3, st.accent)
    local now, live = radio_now_playing()
    lines[#lines + 1] = string.format([[{\an5\pos(512,392)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, st.dim, esc("正在播放"))
    lines[#lines + 1] = string.format([[{\an5\pos(512,444)\fs40\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, live and st.fg or st.dim, esc(fit_ass_text(now, 40, 880)))
    if not live then
      lines[#lines + 1] = string.format([[{\an5\pos(512,494)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], st.font, st.dim, esc("电台直播"))
    end
    for i, hh in ipairs(radio_bars(active)) do Util.chrome_rect(lines, 460 + (i - 1) * 16, 620 - hh, 8, hh, status_col) end
  end
  -- Radio hint bar: the 6/7 radio items (AUDIT-10 X1 moved START to the chip)
  -- use a compact 24 px / 16 px modern row inside the same 12..1012 panel,
  -- with 8 px inner padding (text starts x=20; available width 984).  TV modern
  -- also starts at x=20/984 with a slightly tighter gap (optional U.hints arg).
  -- U.last_hints reports shown/requested/needed/width for fit tests.
  local function radio_modern_hints(out, hints)
    local S, GAP, T = 24, 16, U.T
    local X, LIMIT = 20, 984
    local function total(n)
      local t = 0
      for i = 1, n do t = t + U.width(hints[i][1] .. " " .. hints[i][2], S) + (i > 1 and GAP or 0) end
      return t
    end
    local n = #hints
    while n > 1 and total(n) > LIMIT do n = n - 1 end
    U.last_hints = { shown = n, requested = #hints, needed = total(#hints), width = LIMIT }
    local cx = X
    for i = 1, n do
      local k, v = hints[i][1], hints[i][2]
      U.text(out, cx, 732, k, S, T.focusBg, 4, true); cx = cx + U.width(k .. " ", S)
      U.text(out, cx, 732, v, S, T.text, 4); cx = cx + U.width(v, S) + GAP
    end
  end

  -- LAUNCH-ABOUT-MUTE section 3: mute lives in mpv's mute property.  A small
  -- crossed-speaker badge is drawn on the volume overlay while muted, so the
  -- state stays visible in every theme and on the list as well as in playback.
  local function muted_now()
    local ok, m = pcall(mp.get_property_bool, "mute")
    return ok and m == true
  end

  -- Crossed-speaker glyph as ASS vector shapes (works with every font atlas).
  local function mute_icon(out, x, y, colour, scale)
    local s = scale or 1
    local function q(a, b)
      return math.floor(x + a * s + 0.5) .. " " .. math.floor(y + b * s + 0.5)
    end
    local shape = "m " .. q(1, 7) .. " l " .. q(6, 7) .. " " .. q(6, 14) .. " " .. q(1, 14)
      .. " m " .. q(6, 10) .. " l " .. q(12, 3) .. " " .. q(12, 18) .. " " .. q(6, 14)
      .. " m " .. q(2, 1) .. " l " .. q(4, 0) .. " " .. q(20, 18) .. " " .. q(18, 19)
    out[#out + 1] = string.format([[{\an7\pos(0,0)\p1\bord0\shad0\1c&H%s&}%s]], colour, shape)
  end

  local function set_vol_overlay(lines)
    vol_ov.data = table.concat(lines, "\n")
    pcall(function() vol_ov:update() end)
  end

  local function draw_mute_badge()
    local st = overlay_style()
    local lines = {}
    local w, h = 74, 24
    local x, y = W - w - 8, 4
    add_overlay_box(lines, x, y, w, h, st)
    mute_icon(lines, x + 7, y + 5, st.fg, 0.7)
    -- AUDIT-6 UX-W: \an5 centred 静音 on x+w-8, so it spilled past the box's
    -- right edge and clipped at the screen edge in every theme.  Right-align
    -- (\an6) at x+w-8 and use 20 px text for the 4-inch screen: the glyphs
    -- occupy x+26..x+66 inside the 74 px box (icon ends at x+21), y 6..26 in
    -- the 24 px box.  Works with every theme's font/colours from overlay_style.
    lines[#lines + 1] = string.format([[{\an6\pos(%d,%d)\fs20\b1\bord0\shad0\fn%s\c&H%s&}静音]],
      x + w - 8, y + h / 2, st.font, st.fg)
    set_vol_overlay(lines)
  end

  local function draw_mute_osd()
    local st = overlay_style()
    local lines = {}
    local w, h = 420, 60
    local x, y = math.floor((W - w) / 2), 628
    add_overlay_box(lines, x, y, w, h, st)
    mute_icon(lines, x + 24, y + 17, st.fg, 1.2)
    lines[#lines + 1] = string.format([[{\an4\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}静音]],
      x + 64, y + 30, st.font, st.fg)
    set_vol_overlay(lines)
  end

  -- UX1: one entry per action, shared by both playback renderers.  The old list
  -- duplicated 换台/换线, which pushed L2/R2 音量 off every screen.
  local function play_hint_items()
    if is_radio() then
      local items = { { "↑↓ L1/R1", "换台" } }
      local r = state.playRow
      local count = r and #(r.lines or {}) or 0
      if count > 1 then items[#items + 1] = { "←→ X", "换地址" } end
      items[#items + 1] = { "A", state.paused and "继续" or "暂停" }
      items[#items + 1] = { "Y", "收藏" }
      items[#items + 1] = { "B", "返回列表" }
      items[#items + 1] = { "SELECT", state.stats and "隐藏" or "信息" }
      items[#items + 1] = { "L2/R2", "音量" }
      return items
    end
    return {
      { "↑↓ L1/R1", "换台" }, { "←→ X", "换线" }, { "A", state.paused and "继续" or "暂停" },
      { "Y", "收藏" }, { "B", "返回" }, { "SELECT", state.stats and "隐藏" or "信息" },
      { "L2/R2", "音量 · 同按 静音" },
    }
  end
  local function play_help_fits(items)
    local function plain(gs)
      local p = {}
      for _, kv in ipairs(gs) do p[#p + 1] = kv[1] .. kv[2] end
      return table.concat(p, "  ")
    end
    return ass_text_units(plain(items), 24) <= 930
  end
  local function play_help_text(st)
    -- UI-UX.md §5.3/§7: same hint set as modern.
    local groups = play_hint_items()
    -- AUDIT-9 W3: retro radio hints are 20 px like TV (radio drops the mute
    -- chord label; the mute badge shows mute state); all 8 multi-address hints
    -- fit 936 units <= 945.
    local fs = 20
    local limit = is_radio() and 945 or 930
    local function plain(gs)
      local p = {}
      for _, kv in ipairs(gs) do p[#p + 1] = kv[1] .. kv[2] end
      return table.concat(p, "  ")
    end
    local requested = #groups
    local needed = ass_text_units(plain(groups), fs)
    while #groups > 4 and ass_text_units(plain(groups), fs) > limit do table.remove(groups) end
    if is_radio() then U.last_hints = { shown = #groups, requested = requested, needed = needed, width = limit } end
    local parts = {}
    for _, kv in ipairs(groups) do
      parts[#parts + 1] = string.format("{\\c&H%s&}%s{\\c&H%s&}%s", st.key or st.accent, kv[1], st.fg, kv[2])
    end
    return table.concat(parts, "  ")
  end
  local function pnum(name)
    local v = mp.get_property(name)
    return tonumber(v)
  end
  local function pstr(name)
    local v = mp.get_property(name)
    return v
  end
  local function sample_play_stats()
    local d = {}
    d.net = fmt_bytes_rate(pnum("cache-speed"))
    local buf = pnum("demuxer-cache-duration")
    d.buf = (buf and buf >= 0) and string.format("%.1f s", buf) or "-"
    local w = pnum("width") or pnum("dwidth")
    local h = pnum("height") or pnum("dheight")
    d.res = (w and h and w > 0 and h > 0) and string.format("%d×%d", w, h) or "-"
    local fps = pnum("estimated-vf-fps") or 0
    if fps <= 0 then fps = pnum("container-fps") or 0 end
    d.fps = (fps > 0) and string.format("%.1f fps", fps) or "-"
    -- UX2: video-format/audio-codec-name hold the short names (h264, aac).
    -- Older mpv/stubs only expose the long descriptions; fall back safely.
    local vc = short_codec(pstr("video-format"), CODEC_SHORT)
    if vc == "" then vc = short_codec(pstr("video-codec"), CODEC_SHORT) end
    local hw = tostring(pstr("hwdec-current") or "no")
    local dec = (hw == "no" or hw == "" or hw == "nil") and "软解" or "硬解"
    d.codec = (vc ~= "") and (vc .. " · " .. dec) or "-"
    local vb = pnum("video-bitrate") or 0
    if vb <= 0 then vb = (pnum("packet-video-bitrate") or 0) * 1000 end
    d.vbr = fmt_bits(vb)
    local ac = short_codec(pstr("audio-codec-name"), AUDIO_SHORT)
    if ac == "" then ac = short_codec(pstr("audio-codec"), AUDIO_SHORT) end
    local ab = pnum("audio-bitrate") or 0
    if ab <= 0 then ab = (pnum("packet-audio-bitrate") or 0) * 1000 end
    local abtxt = fmt_bits(ab)
    if abtxt == "-" then abtxt = "" end
    if ac ~= "" and abtxt ~= "" then d.audio = ac .. " · " .. abtxt
    elseif ac ~= "" then d.audio = ac
    elseif abtxt ~= "" then d.audio = abtxt
    else d.audio = "-" end
    local vbcompact = "-"
    if vb >= 1000000 then vbcompact = string.format("%.1fM", vb / 1000000)
    elseif vb >= 1000 then vbcompact = string.format("%.0fk", vb / 1000)
    elseif vb > 0 then vbcompact = string.format("%db", vb) end
    local abcompact = "-"
    if ab >= 1000000 then abcompact = string.format("%.1fM", ab / 1000000)
    elseif ab >= 1000 then abcompact = string.format("%.0fk", ab / 1000)
    elseif ab > 0 then abcompact = string.format("%db", ab) end
    local fpsi = fps
    d.resline = (d.res ~= "-") and ((fpsi > 0) and string.format("%s %d 帧", d.res, math.floor(fpsi + 0.5)) or d.res) or "-"
    -- N12: before the codec is known show just '-', never the misleading '- 软解'.
    d.videoline = (vc ~= "") and (vc .. " " .. dec .. ((vbcompact ~= "-") and (" " .. vbcompact) or "")) or "-"
    d.audioline = ((ac ~= "") and ac or "-") .. ((abcompact ~= "-") and (" " .. abcompact) or "")
    d.bufline = (buf and buf >= 0) and string.format("%.1f 秒", buf) or "-"
    local drops = pnum("drop-frame-count")
    if not drops then drops = (pnum("frame-drop-count") or 0) + (pnum("decoder-frame-drop-count") or 0) end
    d.drops = string.format("%d", math.floor(drops + 0.5))
    local av = pnum("avsync")
    d.sync = av and string.format("%+.3f s", av) or "-"
    d.syncline = av and string.format("%+.3f 秒", av) or "-"
    local r = state.playRow
    if r then
      d.line = uth(r.name or r.key or "", 10) .. " · " .. tostring(state.lineIdx or 1) .. "/" .. tostring(tonumber(r.count) or 1)
    else
      d.line = "-"
    end
    state.statsData = d
  end
  local function draw_play_stats(lines, st)
    -- Retro info card: same seven rows and wording as the modern card (UI-UX §5.3/§7),
    -- painted through the legacy ASS/Unifont overlay path to keep the pixel look.
    local d = state.statsData or {}
    local sleep_txt = env.power.sleep_remaining_text()
    local radio = is_radio()
    -- AUDIT-8: the radio info card moves to the lower-left so it never covers
    -- ● ON AIR (top-right); TV's 7-row card keeps its top-right position.
    -- AUDIT-11 Y2: grow radio's card by 10 px and move it up 10 px so the
    -- retro 4th row (top y+155 + fs26) ends inside the border; bottom stays 694.
    local x, y, w = radio and 24 or 598, radio and (sleep_txt and 470 or 508) or 24, 402
    local h = radio and (sleep_txt and 224 or 186) or (sleep_txt and 332 or 296)
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, y + 24, st.font, st.fg, radio and "电台信息" or "播放信息")
    Util.chrome_rect(lines, x + 16, y + 54, w - 32, 1, st.border)
    local rows
    if radio then
      -- Radio has no picture: audio/network/buffer rows + the mute chord (X4);
      -- the 4th row sits at y+155 and sleep moves to y+186 inside the same card.
      rows = { { "音频", d.audioline or "-" }, { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" },
               { "L2+R2 同按 静音", "" } }
    else
      rows = {
        { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
        { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" },
        { "音画同步", d.syncline or "-" },
      }
    end
    local ry = y + 62
    for _, r in ipairs(rows) do
      lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, ry, st.font, st.fg, esc(r[1]))
      if r[2] ~= "" then
        lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + w - 18, ry, st.font, st.accent, esc(r[2]))
      end
      ry = ry + 31
    end
    if sleep_txt then
      lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, ry, st.font, st.accent, esc(sleep_txt))
    end
  end
  local function draw_modern_overlay()
    -- LAUNCH-ABOUT-MUTE boot/quit compatibility: playback starts behind the boot
    -- animation and the goodbye covers the screen; do not let play overlays
    -- overwrite that ASS overlay while it is active.
    if state.goodbye or (state.bootanim and state.bootanim.active) then return end
    local T = U.T
    local out = {}
    local radio = is_radio()
    -- Radio: full-screen listening view behind everything else (replaces the
    -- video layer).  Cards/messages/hints are then drawn on top as usual.
    if radio and state.playing then draw_radio_modern(out) end
    local connecting_shown = state.connecting and state.connecting.visible
    -- UX-H: state.zapPending is set from the zap press until the connecting card
    -- appears (or playback starts).  Cover the old picture and keep a pending
    -- banner up for that whole window, not just after the card becomes visible.
    local zap_wait = state.zapPending ~= nil
    -- UX3: do not leave the previous channel's picture under the new name while
    -- connecting; cover the video with the canvas colour first.  The banner and
    -- the connecting card are drawn afterwards and stay on top.
    if connecting_shown or zap_wait then U.rect(out, 0, 0, W, H, T.canvas) end
    if state.stats and state.loaded and not connecting_shown and not zap_wait then
      local d = state.statsData or {}
      local sleep_txt = env.power.sleep_remaining_text()
      -- AUDIT-8: radio card at lower-left, clear of ● ON AIR and the station.
      -- AUDIT-11 Y2: same 10 px growth/up-shift as draw_play_stats; bottom 694.
      local x, y, w = radio and 24 or 598, radio and (sleep_txt and 470 or 508) or 24, 402
      local h = radio and (sleep_txt and 224 or 186) or (sleep_txt and 332 or 296)
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, x + 18, y + 24, radio and "电台信息" or "播放信息", 30, T.text, 4, true)
      local rows
      if radio then
        -- X4: the mute chord lives in the info card (the bottom hint stays L2/R2 音量).
        rows = { { "音频", d.audioline or "-" }, { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" },
                 { "L2+R2 同按 静音", "" } }
      else
        rows = {
          { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
          { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" }, { "音画同步", d.syncline or "-" },
        }
      end
      local ry = y + 62
      for _, r in ipairs(rows) do
        U.text(out, x + 18, ry, r[1], 26, T.text, 4, false)
        if r[2] ~= "" then U.text(out, x + w - 18, ry, r[2], 26, T.accent, 6, false) end
        ry = ry + 31
      end
      if sleep_txt then U.text(out, x + 18, ry, sleep_txt, 26, T.accent, 4, false) end
    end
    -- UX-H: during the zap wait/load-start window draw a pending banner (→ name)
    -- even though play_line has already cleared the normal channel banner.
    local pv = state.banner
    if not pv and zap_wait and settings.channel_banner and state.connecting and not state.connecting.visible then
      pv = { name = state.connecting.name or "", line = state.connecting.li or 1, count = state.connecting.count or 1 }
    end
    if pv and settings.channel_banner and not radio then
      local bx, by, bw = 24, 24, 400
      local sleep_txt = env.power.sleep_remaining_text()
      local bh = sleep_txt and 84 or 58
      U.box(out, bx, by, bw, bh, T.panel, T.line)
      local bname = env.ModernUI.display_name(pv.name or "")
      if zap_wait then bname = "→ " .. bname end
      U.text(out, bx + 18, by + 29, U.fit(bname, 28, 236), 28, T.text, 4, true)
      local line_txt = string.format("线路 %d/%d", tonumber(pv.line) or 1, tonumber(pv.count) or 1)
      if muted_now() then line_txt = line_txt .. " · 静音" end
      U.text(out, bx + bw - 18, by + 29, line_txt, 24, T.accent, 6, false)
      if sleep_txt then U.text(out, bx + 18, by + 60, sleep_txt, 24, T.accent, 4, false) end
    end
    -- X1 (device-check double-tap): TV's START chip appears when a previous
    -- channel exists (exact old 160 px/24 px chip).  Radio always shows its chip
    -- so both gestures are discoverable: one press = 上一台, two quick presses =
    -- 熄屏.  Its top-centre box is widened (radio banner is suppressed; 340 px
    -- leaves 11 px clear of the Tern TV · 电台 mark) and 22 px keeps the text in.
    if (radio or state.prevPlay) and state.help and not connecting_shown and not zap_wait then
      local cw, cf = radio and 340 or 160, radio and 22 or 24
      local ct = radio and "START 上一台 · 双击熄屏" or "START 上一台"
      U.box(out, math.floor((W - cw) / 2), 30, cw, 46, T.panel, T.line)
      U.text(out, 512, 53, ct, cf, T.accent, 5, false)
    end
    if connecting_shown then
      local c = state.connecting
      local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
      local count = tonumber(c.count) or 1
      -- Mascot rule: the connecting card is the only playback place for the art;
      -- use the animated glide loader above the title (card grows to make room).
      local w, h = 620, 212
      local x, y = math.floor((1024 - w) / 2), 246
      U.box(out, x, y, w, h, T.panel, T.line)
      if Mascot then
        local f = Mascot.frame("loader", uptime_ms())
        local lw = Mascot.size(settings.theme, f, 3)
        Mascot.ass(out, settings.theme, f, 512 - math.floor(lw / 2), y + 8, 3)
      end
      U.text(out, 512, y + 92, "正在连接 " .. U.fit(c.name or "", 30, 520), 30, T.text, 5, true)
      local detail
      if radio then
        if count > 1 then detail = string.format("地址 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20)
        else detail = string.format("已等待 %d 秒（最多 %d 秒）", elapsed, tonumber(settings.timeout) or 20) end
      else detail = string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20) end
      U.text(out, 512, y + 134, detail, 26, T.dim, 5, false)
      local hints = { { "B", "返回列表" } }
      if count > 1 then hints[#hints + 1] = { "→", radio and "换下一个地址" or "换下一条线路" } end
      U.hints(out, x + 60, y + 176, w - 120, hints, true)
    end
    local buffering_shown = state.buffering and state.bufferingVisible and not connecting_shown
    if buffering_shown then
      local r = state.playRow
      local count = r and #(r.lines or {}) or 0
      local nextli = ((tonumber(state.lineIdx) or 1) % math.max(1, count)) + 1
      local can = settings.auto_failover and count > 1
      -- AUDIT-8 V4: radio keeps the station in place for single-address
      -- buffering (● 缓冲中 + flat bars); the card only appears when it can
      -- offer a swap to another address.
      if (not radio) or can then
      local w, h = 620, 148
      local x, y = math.floor((1024 - w) / 2), 286
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 34, "网络较慢，正在缓冲", 30, T.text, 5, true)
      local detail
      if can then
        local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
        local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
        detail = string.format(radio and "%d 秒后自动换到地址 %d" or "%d 秒后自动换到线路 %d", remain, nextli)
      else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
      U.text(out, 512, y + 78, detail, 26, T.dim, 5, false)
      local hints = { { "B", "返回列表" } }
      if can then hints[#hints + 1] = { "→", radio and "现在换地址" or "现在换线" } end
      U.hints(out, x + 80, y + 118, w - 160, hints, true)
      end
    end
    if state.paused and not connecting_shown and not buffering_shown and not radio then
      local w, h = 460, 112
      local x, y = math.floor((1024 - w) / 2), 286
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 36, "已暂停", 30, T.text, 5, true)
      U.hints(out, x + 100, y + 78, w - 200, { { "A", "继续" }, { "B", "返回" } }, true)
    end
    if state.listenPending and state.playing then
      -- AUDIT-10 X4: both wake texts are up to 722 ASS units at fs28; 780 px
      -- keeps margins in retro and modern (was 620).
      local w, h = 780, 58
      local x, y = math.floor((W - w) / 2), 124
      U.box(out, x, y, w, h, T.panel, T.line)
      -- Precedence: radio screen-off uses RADIO_SCREEN_OFF_TEXT; listen-only
      -- (including any leftover manual listenPending state) keeps its old text.
      local warn = (state.radioDark and not settings.listen_only and Config.RADIO_SCREEN_OFF_TEXT) or Config.LISTEN_WARN_TEXT
      U.text(out, 512, y + 29, warn, 28, T.text, 5, true)
    end
    if state.sleepWarn and state.playing then
      local w, h = 520, 58
      local x, y = math.floor((W - w) / 2), 124
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 29, "即将停止 · 按任意键继续", 28, T.text, 5, true)
    end
    if state.playMsg then env.ModernUI.message_box(out, state.playMsg) end
    -- UX-G/UX-Q: the connecting card carries its own B/→ hints; hide the bottom
    -- hint bar from the first zap press (zap_wait) and while the card is up so
    -- the two rows cannot disagree.
    if state.help and not connecting_shown and not zap_wait then
      -- N3: the hint bar needs a panel behind it; bare text disappeared on bright
      -- video (yellow key names on yellow picture).  The info/volume boxes are above.
      -- LAUNCH-ABOUT-MUTE: the added "同按 静音" makes the 7-item row 999.2 px at
      -- 26 px, so the panel/row spans x=12..1012 instead of 24..1000 (all items
      -- still shown; no silent drop of L2/R2).
      U.box(out, 12, 704, 1000, 52, T.panel, T.line)
      if radio then radio_modern_hints(out, play_hint_items())
      else U.hints(out, 20, 732, 984, play_hint_items(), false, 18) end
    end
    if #out == 0 then pcall(function() ov:remove() end)
    else
      ov.data = table.concat(out, "\n")
      pcall(function() ov:update() end)
    end
  end

  local function draw_play_overlay()
    if state.goodbye or (state.bootanim and state.bootanim.active) then return end
    if not state.playing then return end
    if not THEMES[settings.theme] then return draw_modern_overlay() end
    -- UI-UX.md §5.3-§5.5/§7: retro keeps the ASS/Unifont pixel overlay but uses
    -- the same zones, content, hints and wording as the modern cards.
    local lines = {}
    local st = overlay_style()
    local radio = is_radio()
    -- Radio: full-screen listening view behind everything else.  The cover,
    -- cards, warnings, hints and playMsg are appended on top as usual.
    if radio then draw_radio_retro(lines, st) end
    local c = state.connecting
    local cshow = c and c.visible
    local bshow = state.buffering and state.bufferingVisible and not cshow
    -- UX-H: cover and pending banner stay up from the zap press until the
    -- connecting card appears (state.zapPending covers both windows).
    local zap_wait = state.zapPending ~= nil
    -- UX3: cover the previous channel's picture with the canvas first; banner/card follow.
    if cshow or zap_wait then Util.chrome_rect(lines, 0, 0, W, H, st.bg) end
    if state.stats and state.loaded and not cshow and not zap_wait then draw_play_stats(lines, st) end
    local pv = state.banner
    if not pv and zap_wait and settings.channel_banner and c and not c.visible then
      pv = { name = c.name or "", line = c.li or 1, count = c.count or 1 }
    end
    if pv and settings.channel_banner and not radio then
      local suffix = string.format("   线路 %d/%d", tonumber(pv.line) or 1, tonumber(pv.count) or 1)
      if muted_now() then suffix = suffix .. " · 静音" end
      local full = env.ModernUI.display_name(pv.name or "")
      if zap_wait then full = "→ " .. full end
      local n = 18
      while n > 1 and ass_text_units(uth(full, n), 28) + ass_text_units(suffix, 28) > 350 do n = n - 1 end
      local name = uth(full, n)
      local fs = 28
      local sleep_txt = env.power.sleep_remaining_text()
      local x, y, w, h = 24, 24, 400, sleep_txt and 84 or 58
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs%d\b1\bord0\shad0\fn%s\c&H%s&}%s{\c&H%s&}%s]], x + 18, y + 14, fs, st.font, st.fg, esc(name), st.accent, esc(suffix))
      if sleep_txt then
        lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, y + 56, st.font, st.accent, esc(sleep_txt))
      end
    end
    if (radio or state.prevPlay) and state.help and not cshow and not zap_wait then
      local cw, cf = radio and 340 or 160, radio and 22 or 24
      local ct = radio and "START 上一台 · 双击熄屏" or "START 上一台"
      add_overlay_box(lines, math.floor((W - cw) / 2), 30, cw, 46, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,53)\fs%d\b1\bord0\shad0\fn%s\c&H%s&}%s]], cf, st.font, st.accent, esc(ct))
    end
    if cshow then
      local count = tonumber(c.count) or 1
      local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
      local title = "正在连接 " .. uth(env.ModernUI.display_name(c.name or ""), 18)
      local detail
      if radio then
        if count > 1 then detail = string.format("地址 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20)
        else detail = string.format("已等待 %d 秒（最多 %d 秒）", elapsed, tonumber(settings.timeout) or 20) end
      else detail = string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20) end
      local kc = st.key or st.accent
      local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
      if count > 1 then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} ", kc, st.fg) .. (radio and "换下一个地址" or "换下一条线路") end
      local w, h = 620, 212; local x = math.floor((W - w) / 2); local y = 246
      add_overlay_box(lines, x, y, w, h, st)
      if Mascot then
        local f = Mascot.frame("loader", uptime_ms())
        local lw = Mascot.size(settings.theme, f, 3)
        Mascot.ass(lines, settings.theme, f, 512 - math.floor(lw / 2), y + 8, 3)
      end
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 92, st.font, st.fg, esc(title))
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 134, st.font, st.accent, esc(detail))
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 176, st.font, hint)
    end
    if bshow then
      local r = state.playRow
      local count = r and #(r.lines or {}) or 0
      local nextli = ((tonumber(state.lineIdx) or 1) % math.max(1, count)) + 1
      local can = settings.auto_failover and count > 1
      -- AUDIT-8 V4: same in-place single-address buffering in retro.
      if (not radio) or can then
      local detail
      if can then
        local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
        local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
        detail = string.format(radio and "%d 秒后自动换到地址 %d" or "%d 秒后自动换到线路 %d", remain, nextli)
      else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
      local kc = st.key or st.accent
      local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
      if can then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} ", kc, st.fg) .. (radio and "现在换地址" or "现在换线") end
      local w, h = 620, 148; local x = math.floor((W - w) / 2); local y = 286
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}网络较慢，正在缓冲]], y + 34, st.font, st.fg)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 78, st.font, st.accent, esc(detail))
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 118, st.font, hint)
      end
    end
    if state.paused and not cshow and not bshow and not radio then
      local w, h = 460, 112; local x = math.floor((W - w) / 2); local y = 286
      local kc = st.key or st.accent
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}已暂停]], y + 36, st.font, st.fg)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s}{\c&H%s&}A{\c&H%s&} 继续    {\c&H%s&}B{\c&H%s&} 返回列表]], y + 78, st.font, kc, st.fg, kc, st.fg)
    end
    if state.listenPending and state.playing then
      local w, h = 780, 58
      local x, y = math.floor((W - w) / 2), 124
      add_overlay_box(lines, x, y, w, h, st)
      local warn = (state.radioDark and not settings.listen_only and Config.RADIO_SCREEN_OFF_TEXT) or Config.LISTEN_WARN_TEXT
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 29, st.font, st.fg, esc(warn))
    end
    if state.sleepWarn and state.playing then
      local w, h = 520, 58
      local x, y = math.floor((W - w) / 2), 124
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}即将停止 · 按任意键继续]], y + 29, st.font, st.fg)
    end
    -- UX-G/UX-Q: hide the bottom hint bar from the first zap press (zap_wait)
    -- and while the connecting card (with its own B/→ hints) is up, same as
    -- the modern overlay.
    if state.help and not cshow and not zap_wait then
      add_overlay_box(lines, 26, 710, 972, 46, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,733)\fs%d\b1\bord0\shad0\fn%s}%s]], 20, st.font, play_help_text(st))
    end
    if state.playMsg then
      local msg = state.playMsg
      local w = math.min(920, math.max(240, ass_text_units(msg, 30) + 64))
      local x = math.floor((1024 - w) / 2); local y = 628
      add_overlay_box(lines, x, y, w, 60, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 30, st.font, st.fg, esc(msg))
    end
    if #lines == 0 then
      pcall(function() ov:remove() end)
    else
      ov.data = table.concat(lines, "\n")
      pcall(function() ov:update() end)
    end
  end
  mp.add_periodic_timer(1.0, function()
    if state.playing then
      if state.stats then sample_play_stats() end
      draw_play_overlay()
    end
  end)
  -- Idle mascot animation: About, the first-run card and empty 收藏/最近 repaint
  -- their idle frame (~6 fps) while they are the visible screen.  Nothing is
  -- animated over playing video (mascot rule); the splash/loader have their own
  -- faster tickers.
  mp.add_periodic_timer(0.16, function()
    if state.playing or state.splash then return end
    if state.about then env.render(); return end
    if (state.selfUpdate and state.selfUpdate.dialog) or state.confirm or state.fail or state.settings or state.sourcePicker or state.menu or state.picker or state.groups or state.logView or state.sourceAdd or state.search or state.tabPicker then return end
    if #env.get_channels() == 0 then return end -- first-run card uses a static perch_cute
    local rows = env.current_rows()
    if #rows == 0 and (state.tab == "fav" or state.tab == "recent") then env.render() end
  end)
  -- Clock/battery tick: the list header clock only needs a repaint when the
  -- minute (or battery) changes.  Skip playback, splash and every modal state; the
  -- same conditions as the idle mascot timer, but also covers the normal list.
  mp.add_periodic_timer(30.0, function()
    if state.playing or state.splash or state.about then return end
    if (state.selfUpdate and state.selfUpdate.dialog) or state.confirm or state.fail or state.settings or state.sourcePicker or state.menu or state.picker or state.groups or state.logView or state.sourceAdd or state.search or state.tabPicker then return end
    if #env.get_channels() == 0 then return end
    env.render()
  end)

  local function toggle_play_info()
    local on = not state.stats
    state.stats = on
    settings.play_info = on and "on" or "off"
    env.save_settings()
    if on then sample_play_stats() else state.statsData = nil end
    log("play info: " .. settings.play_info)
    draw_play_overlay()
  end
  local function show_channel_banner()
    if not settings.channel_banner then state.banner = nil; draw_play_overlay(); return end
    local r = state.playRow
    if not r then return end
    state.banner = { name = r.name or r.key or "", line = state.lineIdx or 1, count = tonumber(r.count) or 1 }
    state.bannerSeq = state.bannerSeq + 1
    local seq = state.bannerSeq
    draw_play_overlay()
    mp.add_timeout(3.0, function()
      if state.bannerSeq == seq then
        state.banner = nil
        if state.playing then draw_play_overlay() end
      end
    end)
  end

  show_play_message = function(msg)
    if not state.playing then toast(msg); return end
    -- Lower-centre zone is shared by volume and short messages: newest wins.
    state.volumeOsd = nil; state.muteOsd = nil; state.volumeSeq = state.volumeSeq + 1
    if muted_now() then draw_mute_badge() else pcall(function() vol_ov:remove() end) end
    state.playMsg = msg
    state.playMsgSeq = state.playMsgSeq + 1
    local seq = state.playMsgSeq
    draw_play_overlay()
    log("play message: " .. tostring(msg) .. " update=true")
    mp.add_timeout(2.5, function()
      if state.playing and state.playMsgSeq == seq then
        state.playMsg = nil
        draw_play_overlay()
      end
    end)
  end


  local function show_play_help()
    if not state.playing then return end
    state.help = true
    state.help_pending = false
    log("play hints shown")
    draw_play_overlay()
  end

  local function toggle_play_help()
    state.help_pending = false
    local on = not state.help
    state.help = on
    settings.play_hints = on and "on" or "off"
    env.save_settings()
    log("play hints: " .. settings.play_hints)
    if state.playing then draw_play_overlay() end
  end

  local function arm_play_help()
    if settings.play_hints == "on" then state.help_pending = true end
  end

  -- SELECT in playback cycles hints -> hints + info -> hidden (UI-UX.md §4/§5.3).
  local function cycle_play_overlay()
    if not state.playing then return end
    state.help_pending = false
    if state.stats then
      if state.help then
        -- both -> hidden
        state.help = false; state.stats = false; state.statsData = nil
        settings.play_info = "off"; settings.play_hints = "off"
      else
        -- N10: info-only -> both (adding hints), not straight to hidden.
        state.help = true; state.stats = true
        settings.play_hints = "on"; settings.play_info = "on"
        sample_play_stats()
      end
    elseif state.help then
      -- hints-only -> both
      state.help = true; state.stats = true
      settings.play_hints = "on"; settings.play_info = "on"
      sample_play_stats()
    else
      -- hidden -> hints
      state.help = true; state.stats = false; state.statsData = nil
      settings.play_hints = "on"; settings.play_info = "off"
    end
    env.save_settings()
    local mode = (state.help and state.stats) and "both" or (state.help and "hints" or (state.stats and "info" or "off"))
    log("play overlay: " .. mode)
    draw_play_overlay()
  end

  local function draw_modern_volume_osd()
    if state.muteOsd then draw_mute_osd(); return end
    if not state.volumeOsd then
      if muted_now() then draw_mute_badge() else pcall(function() vol_ov:remove() end) end
      return
    end
    local T = U.T
    local out = {}
    local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
    local w, h = 420, 60
    local x, y = math.floor((1024 - w) / 2), 628
    U.box(out, x, y, w, h, T.panel, T.line)
    U.text(out, x + 22, y + 30, "音量", 26, T.text, 4, false)
    local blocks, bw, gap, bx, by, bh = 20, 10, 2, x + 90, y + 21, 18
    local fill = math.min(blocks, math.floor((v + 2.5) / 5))
    for i = 1, blocks do
      U.rect(out, bx + (i - 1) * (bw + gap), by, bw, bh, (i <= fill) and T.accent or T.line)
    end
    U.text(out, x + w - 22, y + 30, tostring(v), 30, T.text, 6, true)
    vol_ov.data = table.concat(out, "\n")
    pcall(function() vol_ov:update() end)
  end

  local function draw_volume_osd()
    if not THEMES[settings.theme] then return draw_modern_volume_osd() end
    if state.muteOsd then draw_mute_osd(); return end
    if not state.volumeOsd then
      if muted_now() then draw_mute_badge() else pcall(function() vol_ov:remove() end) end
      return
    end
    -- UI-UX.md §5.3/§7: lower-centre 420×60 zone, same content as modern volume.
    local st = overlay_style()
    local v = math.max(0, math.min(100, math.floor(state.volumeOsd + 0.5)))
    local w, h = 420, 60
    local x, y = math.floor((W - w) / 2), 628
    local lines = {}
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an4\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}音量]], x + 22, y + 30, st.font, st.fg)
    local blocks, bw, gap, bx, by, bh = 20, 10, 2, x + 90, y + 21, 18
    local fill = math.min(blocks, math.floor((v + 2.5) / 5))
    for i = 1, blocks do
      local col = (i <= fill) and st.accent or (st.empty or st.dim)
      Util.chrome_rect(lines, bx + (i - 1) * (bw + gap), by, bw, bh, col)
    end
    lines[#lines + 1] = string.format([[{\an6\pos(%d,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}%d]], x + w - 22, y + 30, st.font, st.fg, v)
    vol_ov.data = table.concat(lines, "\n")
    pcall(function() vol_ov:update() end)
  end

  local function show_volume_osd(v)
    state.playMsg = nil; state.playMsgSeq = state.playMsgSeq + 1
    state.toast = nil
    state.muteOsd = nil
    state.volumeOsd = v
    log(string.format("play message: 音量 %d%%", math.max(0, math.min(100, math.floor(v + 0.5)))))
    state.volumeSeq = state.volumeSeq + 1
    local seq = state.volumeSeq
    draw_volume_osd()
    if not state.playing and settings.theme ~= "modern" then env.render() end
    mp.add_timeout(2.5, function()
      if state.volumeSeq == seq then
        state.volumeOsd = nil
        draw_volume_osd()
        if not state.playing and settings.theme ~= "modern" then env.render() end
      end
    end)
  end

  local function show_mute_osd()
    state.playMsg = nil; state.playMsgSeq = state.playMsgSeq + 1
    state.toast = nil
    state.volumeOsd = nil
    state.muteOsd = true
    state.volumeSeq = state.volumeSeq + 1
    local seq = state.volumeSeq
    log("play message: 静音 update=true")
    draw_volume_osd()
    if not state.playing and settings.theme ~= "modern" then env.render() end
    mp.add_timeout(2.5, function()
      if state.volumeSeq == seq then
        state.muteOsd = nil
        draw_volume_osd()   -- leaves the persistent badge when still muted
        if not state.playing and settings.theme ~= "modern" then env.render() end
      end
    end)
  end

  -- Public API (tv.lua's local wrappers and the src/testapi.lua test interface
  -- expose these; tv.lua calls the module directly through Overlays).
  api.decoder_label = decoder_label
  api.toast = toast
  api.sample_play_stats = sample_play_stats
  api.overlay_style = overlay_style
  api.add_overlay_box = add_overlay_box
  api.play_help_text = play_help_text
  api.draw_play_stats = draw_play_stats
  api.draw_modern_overlay = draw_modern_overlay
  api.draw_play_overlay = draw_play_overlay
  api.toggle_play_info = toggle_play_info
  api.show_channel_banner = show_channel_banner
  api.show_play_message = show_play_message
  api.show_play_help = show_play_help
  api.toggle_play_help = toggle_play_help
  api.arm_play_help = arm_play_help
  api.cycle_play_overlay = cycle_play_overlay
  api.draw_modern_volume_osd = draw_modern_volume_osd
  api.draw_volume_osd = draw_volume_osd
  api.show_volume_osd = show_volume_osd
  api.show_mute_osd = show_mute_osd
  api.is_muted = muted_now

  return api
end

return M
