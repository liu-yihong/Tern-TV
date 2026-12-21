-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV configuration constants (paths, timings, settings enums, text tables).
-- Kept out of tv.lua: the main chunk must stay well below LuaJIT's 200-local limit
-- (AUDIT-4 R2).  Pure data only: no tv.lua state, no UI side effects.
local Config = {}

-- Paths.  Environment overrides keep tests and alternative installs hermetic.
Config.HOME = os.getenv("TERN_HOME") or "/storage/roms/ports/tern-tv"
-- In-app update slots: code may live in app/a or app/b, while state stays in HOME.
Config.APP_DIR = os.getenv("TERN_APP_DIR") or Config.HOME
Config.PLAYLIST = os.getenv("TERN_PLAYLIST") or "/storage/roms/TV/guovin2.m3u"
Config.TV_DIR = os.getenv("TERN_TV_DIR") or "/storage/roms/TV"
Config.SETTINGS_PATH = Config.HOME .. "/settings.txt"
Config.GOOD_PATH = Config.HOME .. "/goodlines.txt"
Config.HIDDEN_LINES_PATH = Config.HOME .. "/hidden_lines.txt"
Config.UPDATE_PROGRESS = Config.HOME .. "/.update_progress"
Config.UPDATE_CANCEL = Config.HOME .. "/.update_cancel"
-- AUDIT-5 S2: sources added from an http(s) link are recorded as
-- "name<TAB>url" here; deploy/update_sources.sh reads the same file.
Config.LINKS_PATH = Config.HOME .. "/sources_links.txt"
-- The eight managed sources fetched by update_sources.sh.  Everything else
-- found in Config.TV_DIR is a user-added source and can be removed from the
-- sources screen (AUDIT-5 S2).
Config.BUILTIN_SOURCES = {
  "guovin_api.m3u", "guovin_full.m3u", "yuechan_gntv.m3u", "yuechan_hunan.m3u",
  "iptvorg_zho.m3u", "iptvorg_hk.m3u", "iptvorg_tw.m3u", "iptvorg_us.m3u",
}

-- Screen, timing and build identity.
Config.W, Config.H = 1024, 768
Config.SHOW = 15
Config.BUFFER_SWITCH_SECONDS = tonumber(os.getenv("TERN_BUFFER_TIMEOUT")) or 12
Config.BUFFER_LONG_SECONDS = tonumber(os.getenv("TERN_BUFFER_LONG_TIMEOUT")) or 60
Config.STABLE_RESET_SECONDS = tonumber(os.getenv("TERN_STABLE_RESET_SECONDS")) or 30
Config.APP_VERSION = "26.12.21b"
Config.APP_BUILD = "26.12.21b"
-- Numeric sequence used only for update comparisons (never compare build strings).
Config.APP_SEQ = 26122102
Config.UPDATE_URL = os.getenv("TERN_UPDATE_URL") or "https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-update.json"
Config.CACHE_VERSION = 2
Config.BITMAP_ID = 55
Config.BITMAP_RAW = os.getenv("TERN_FRAME_PATH") or "/tmp/tern_frame.raw"
Config.DEFAULT_USER_AGENT = "Mozilla/5.0"
Config.LISTEN_WARN_TEXT = "只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"
-- AUDIT-9 W4 / AUDIT-10 X4: START double-tap on the radio screen arms the same
-- warn/dark/dim-peek state machine as listen-only, with radio-specific wording
-- (listen-only keeps its text); both now say how to wake the screen.
Config.RADIO_SCREEN_OFF_TEXT = "熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止"

-- Layout sizes.
Config.SETTINGS_COUNT = 16
Config.SETTINGS_SHOW = 13
Config.LOG_ROWS = 14
Config.GROUP_SHOW = 12

-- Themes.  Modern palette is defined once as RGB and converted to ASS's BGR
-- order by Util.rgb_bgr(); keeping RGB avoids the historic R/B swaps.  Retro
-- palettes are generated from Bitmap.PAL (one source of truth); the Bitmap
-- require is optional so Config still loads where the bitmap module is absent.
Config.THEME_ORDER = { "modern", "dos386", "amber", "green", "mono" }
Config.THEME_NAMES = { modern = "现代", dos386 = "DOS 386", amber = "琥珀终端", green = "绿色终端", mono = "经典黑白" }
Config.MODERN = {
  font = "Noto Sans SC",
  bg = "05090D", header = "0E1820", border = "35586A", divider = "35586A", selection = "1B2D39",
  fg = "F0F3F5", accent = "9CD7FF", highlight = "9CD7FF", warn = "FFD54A", dim = "AAB8C2", dim2 = "AAB8C2", danger = "FF9999",
  focusBg = "FFD54A", focusFg = "10181F", keyBg = "1B2D39", keyBorder = "35586A", empty = "35586A", placeholder = "AAB8C2",
}

local function hex_from_rgb(t)
  return string.format("%02X%02X%02X", t[3] or 0, t[2] or 0, t[1] or 0)
end
local function theme_from_pal(Bitmap, name, font, scale)
  local pal = Bitmap and Bitmap.PAL and Bitmap.PAL[name]
  if not pal then return nil end
  return { font = font, scale = scale, bg = hex_from_rgb(pal.bg), fg = hex_from_rgb(pal.text),
    accent = hex_from_rgb(pal.accent), highlight = hex_from_rgb(pal.focusBg), warn = hex_from_rgb(pal.warn),
    dim = hex_from_rgb(pal.dim), dim2 = hex_from_rgb(pal.dim), danger = hex_from_rgb(pal.danger) }
end

Config.THEMES = {}
do
  local ok, Bitmap = pcall(require, "bitmap")
  if ok and type(Bitmap) == "table" then
    Config.THEMES = {
      dos386 = theme_from_pal(Bitmap, "dos386", "Unifont", 0.68),
      amber = theme_from_pal(Bitmap, "amber", "Unifont", 0.68),
      green = theme_from_pal(Bitmap, "green", "Unifont", 0.68),
      mono = theme_from_pal(Bitmap, "mono", "Unifont", 0.75),
    }
  end
end

-- Settings value cycles and display names.
Config.SLEEP_TIMER_ORDER = { 0, 15, 30, 60, 90, 120 }
Config.SLEEP_TIMER_NAMES = { [0] = "关", [15] = "15 分钟", [30] = "30 分钟", [60] = "60 分钟", [90] = "90 分钟", [120] = "120 分钟" }
Config.START_MODE_ORDER = { "resume", "auto", "first" }
Config.TIMEOUT_VALUES = { 10, 15, 20, 30 }
Config.START_MODE_NAMES = { resume = "回到上次频道", auto = "直接播放上次频道", first = "从第一个频道" }
Config.VOLUME_SCOPE_ORDER = { "play", "both" }
Config.VOLUME_SCOPE_NAMES = { play = "仅播放", both = "播放和列表" }
Config.HINT_MODE_ORDER = { "on", "off" }
Config.HINT_MODE_NAMES = { on = "开", off = "关" }
Config.ASPECT_ORDER = { "keep", "panscan", "stretch" }
Config.ASPECT_NAMES = { keep = "原始（留黑边）", panscan = "填满裁切", stretch = "拉伸" }
Config.BITRATE_ORDER = { 1000000, 2500000, 5000000, 0 }
Config.BITRATE_NAMES = { [1000000] = "1 Mbps", [2500000] = "2.5 Mbps", [5000000] = "5 Mbps", [0] = "不限" }
-- Internal ids stay quality/smooth for saved settings; the UI asks 关/开 now.
Config.DECODE_ORDER = { "quality", "smooth" }
Config.DECODE_NAMES = { quality = "关", smooth = "开" }
Config.SETTINGS_TOGGLE_IDS = { auto_failover = true, show_numbers = true, goodlines = true, scanlines = true, splash = true, splash_detail = true, channel_banner = true, play_info = true, hwdec = true, play_hints = true, auto_update = true, volume_level = true, listen_only = true, app_update_check = true, quit_anim = true }
Config.SPLASH_SECONDS_ORDER = { 1, 2, 3, 5 }
Config.SPLASH_SECONDS_NAMES = { [1] = "1 秒", [2] = "2 秒", [3] = "3 秒", [5] = "5 秒" }

-- LAUNCH-ABOUT-MUTE boot/quit animations and sounds.  boot_anim replaces the
-- old splash on/off choice; legacy splash/splash_seconds/splash_detail remain
-- readable for migration and for the 简洁 (today's card) mode.
Config.BOOT_ANIM_ORDER = { "anim", "simple", "off" }
Config.BOOT_ANIM_NAMES = { anim = "开机动画", simple = "简洁", off = "关" }
Config.BOOT_SPEED_ORDER = { "fast", "standard", "retro" }
Config.BOOT_SPEED_NAMES = { fast = "快", standard = "标准", retro = "怀旧" }
Config.BOOT_FREQ_ORDER = { "always", "daily" }
Config.BOOT_FREQ_NAMES = { always = "每次", daily = "每天第一次" }
Config.BOOT_SOUND_ORDER = { "off", "boot", "quit", "both" }
Config.BOOT_SOUND_NAMES = { off = "关", boot = "仅开机", quit = "仅退出", both = "开机和退出" }

-- On-screen keyboard rows (search / add-source), shared by modern and retro.
Config.SOURCE_KB_ROWS = {
  { "a", "b", "c", "d", "e", "f", "g", "h", "i", "j" },
  { "k", "l", "m", "n", "o", "p", "q", "r", "s", "t" },
  { "u", "v", "w", "x", "y", "z", "0", "1", "2", "3" },
  { "4", "5", "6", "7", "8", "9", ".", "/", ":", "_" },
  { "-", "?", "=", "&", "%", "+", "@", "#", "~", "," },
}
Config.SOURCE_SHORTCUTS = { "https://", "www.", ".m3u", ".m3u8", "/storage/roms/TV/" }

-- START menu: search is the first item (START, A).  This one table drives both
-- the modern list and the retro bitmap menu; menu_key dispatches by label so
-- reordering cannot silently change what A activates.
Config.MENU_ITEMS = { "搜索频道", "节目源", "重新读取当前源", "设置", "关于", "退出" }

-- Play-info codec names.  Aliases are ordered by family priority: a long mpv
-- description such as `H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10` contains both
-- h.264 and mpeg-4, so the first matching family must be the specific one.
Config.CODEC_SHORT = { h264 = "H.264", hevc = "H.265", vp9 = "VP9", av1 = "AV1", mpeg2video = "MPEG-2", mpeg4 = "MPEG-4", vc1 = "VC-1" }
Config.AUDIO_SHORT = { aac = "AAC", mp3 = "MP3", ac3 = "AC3", eac3 = "EAC3", opus = "Opus", flac = "FLAC", vorbis = "Vorbis" }
Config.CODEC_ALIASES = {
  { "h.264", "H.264" }, { "h264", "H.264" }, { "avc", "H.264" },
  { "h.265", "H.265" }, { "h265", "H.265" }, { "hevc", "H.265" },
  { "vp9", "VP9" }, { "av1", "AV1" },
  { "mpeg-2", "MPEG-2" }, { "mpeg2video", "MPEG-2" }, { "mpeg2", "MPEG-2" },
  { "mpeg-4", "MPEG-4" }, { "mpeg4", "MPEG-4" },
  { "vc-1", "VC-1" }, { "vc1", "VC-1" },
  { "aac", "AAC" }, { "mp3", "MP3" }, { "eac3", "EAC3" }, { "ac-3", "AC3" }, { "ac3", "AC3" },
  { "opus", "Opus" }, { "flac", "FLAC" }, { "vorbis", "Vorbis" },
}

-- Launcher log month abbreviations and the global key bindings registered at boot.
Config.LOG_MONTHS = { Jan = 1, Feb = 2, Mar = 3, Apr = 4, May = 5, Jun = 6, Jul = 7, Aug = 8, Sep = 9, Oct = 10, Nov = 11, Dec = 12 }
-- VOLUME_UP/VOLUME_DOWN are the firmware hardware volume keys.  They are bound
-- like the other keys and handled in tv.lua before screen dispatch, as R2/L2.
Config.ALL_KEYS = { "UP", "DOWN", "LEFT", "RIGHT", "ENTER", "c", "x", "f", "p", "q", "l", "r", "v", "b", "z", "i", "j", "k", "m", "VOLUME_UP", "VOLUME_DOWN" }

return Config
