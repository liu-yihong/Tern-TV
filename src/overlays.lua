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
    local function plain(gs)
      local p = {}
      for _, kv in ipairs(gs) do p[#p + 1] = kv[1] .. kv[2] end
      return table.concat(p, "  ")
    end
    while #groups > 4 and ass_text_units(plain(groups), 20) > 930 do table.remove(groups) end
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
    local x, y, w, h = 598, 24, 402, sleep_txt and 332 or 296
    add_overlay_box(lines, x, y, w, h, st)
    lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}播放信息]], x + 18, y + 24, st.font, st.fg)
    Util.chrome_rect(lines, x + 16, y + 54, w - 32, 1, st.border)
    local rows = {
      { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
      { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" },
      { "音画同步", d.syncline or "-" },
    }
    local ry = y + 62
    for _, r in ipairs(rows) do
      lines[#lines + 1] = string.format([[{\an7\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + 18, ry, st.font, st.fg, esc(r[1]))
      lines[#lines + 1] = string.format([[{\an9\pos(%d,%d)\fs26\b1\bord0\shad0\fn%s\c&H%s&}%s]], x + w - 18, ry, st.font, st.accent, esc(r[2]))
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
      local x, y, w, h = 598, 24, 402, sleep_txt and 332 or 296
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, x + 18, y + 24, "播放信息", 30, T.text, 4, true)
      local rows = {
        { "画面", d.resline or "-" }, { "视频", d.videoline or "-" }, { "音频", d.audioline or "-" },
        { "网速", d.net or "-" }, { "缓冲", d.bufline or "-" }, { "丢帧", d.drops or "-" }, { "音画同步", d.syncline or "-" },
      }
      local ry = y + 62
      for _, r in ipairs(rows) do
        U.text(out, x + 18, ry, r[1], 26, T.text, 4, false)
        U.text(out, x + w - 18, ry, r[2], 26, T.accent, 6, false)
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
    if pv and settings.channel_banner then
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
    -- START is the previous-channel button.  It has its own top-centre chip (the
    -- 7-item hint bar is already full); it obeys the hint visibility toggle.
    if state.prevPlay and state.help and not connecting_shown and not zap_wait then
      U.box(out, 432, 30, 160, 46, T.panel, T.line)
      U.text(out, 512, 53, "START 上一台", 24, T.accent, 5, false)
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
      U.text(out, 512, y + 134, string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20), 26, T.dim, 5, false)
      local hints = { { "B", "返回列表" } }
      if count > 1 then hints[#hints + 1] = { "→", "换下一条线路" } end
      U.hints(out, x + 60, y + 176, w - 120, hints, true)
    end
    local buffering_shown = state.buffering and state.bufferingVisible and not connecting_shown
    if buffering_shown then
      local r = state.playRow
      local count = r and #(r.lines or {}) or 0
      local nextli = ((tonumber(state.lineIdx) or 1) % math.max(1, count)) + 1
      local can = settings.auto_failover and count > 1
      local w, h = 620, 148
      local x, y = math.floor((1024 - w) / 2), 286
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 34, "网络较慢，正在缓冲", 30, T.text, 5, true)
      local detail
      if can then
        local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
        local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
        detail = string.format("%d 秒后自动换到线路 %d", remain, nextli)
      else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
      U.text(out, 512, y + 78, detail, 26, T.dim, 5, false)
      local hints = { { "B", "返回列表" } }
      if can then hints[#hints + 1] = { "→", "现在换线" } end
      U.hints(out, x + 80, y + 118, w - 160, hints, true)
    end
    if state.paused and not connecting_shown and not buffering_shown then
      local w, h = 460, 112
      local x, y = math.floor((1024 - w) / 2), 286
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 36, "已暂停", 30, T.text, 5, true)
      U.hints(out, x + 100, y + 78, w - 200, { { "A", "继续" }, { "B", "返回" } }, true)
    end
    if state.listenPending and state.playing then
      local w, h = 620, 58
      local x, y = math.floor((W - w) / 2), 124
      U.box(out, x, y, w, h, T.panel, T.line)
      U.text(out, 512, y + 29, Config.LISTEN_WARN_TEXT, 28, T.text, 5, true)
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
      U.hints(out, 12, 732, 1000, play_hint_items(), false)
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
    if pv and settings.channel_banner then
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
    if state.prevPlay and state.help and not cshow and not zap_wait then
      add_overlay_box(lines, 432, 30, 160, 46, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,53)\fs24\b1\bord0\shad0\fn%s\c&H%s&}START 上一台]], st.font, st.accent)
    end
    if cshow then
      local count = tonumber(c.count) or 1
      local elapsed = math.max(0, math.floor((uptime_ms() - (c.started or uptime_ms())) / 1000))
      local title = "正在连接 " .. uth(env.ModernUI.display_name(c.name or ""), 18)
      local detail = string.format("线路 %d/%d，已等待 %d 秒（最多 %d 秒）", tonumber(c.li) or 1, count, elapsed, tonumber(settings.timeout) or 20)
      local kc = st.key or st.accent
      local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
      if count > 1 then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} 换下一条线路", kc, st.fg) end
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
      local detail
      if can then
        local elapsed = math.max(0, (uptime_ms() - (state.bufferStarted or uptime_ms())) / 1000)
        local remain = math.max(0, math.ceil(BUFFER_SWITCH_SECONDS - elapsed))
        detail = string.format("%d 秒后自动换到线路 %d", remain, nextli)
      else detail = string.format("正在等待信号恢复，%d 秒后停止", BUFFER_LONG_SECONDS) end
      local kc = st.key or st.accent
      local hint = string.format("{\\c&H%s&}B{\\c&H%s&} 返回列表", kc, st.fg)
      if can then hint = hint .. string.format("    {\\c&H%s&}→{\\c&H%s&} 现在换线", kc, st.fg) end
      local w, h = 620, 148; local x = math.floor((W - w) / 2); local y = 286
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}网络较慢，正在缓冲]], y + 34, st.font, st.fg)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 78, st.font, st.accent, esc(detail))
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs22\b1\bord0\shad0\fn%s}%s]], y + 118, st.font, hint)
    end
    if state.paused and not cshow and not bshow then
      local w, h = 460, 112; local x = math.floor((W - w) / 2); local y = 286
      local kc = st.key or st.accent
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs30\b1\bord0\shad0\fn%s\c&H%s&}已暂停]], y + 36, st.font, st.fg)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs24\b1\bord0\shad0\fn%s}{\c&H%s&}A{\c&H%s&} 继续    {\c&H%s&}B{\c&H%s&} 返回列表]], y + 78, st.font, kc, st.fg, kc, st.fg)
    end
    if state.listenPending and state.playing then
      local w, h = 620, 58
      local x, y = math.floor((W - w) / 2), 124
      add_overlay_box(lines, x, y, w, h, st)
      lines[#lines + 1] = string.format([[{\an5\pos(512,%d)\fs28\b1\bord0\shad0\fn%s\c&H%s&}%s]], y + 29, st.font, st.fg, esc(Config.LISTEN_WARN_TEXT))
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
      lines[#lines + 1] = string.format([[{\an5\pos(512,733)\fs20\b1\bord0\shad0\fn%s}%s]], st.font, play_help_text(st))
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
