# SPDX-License-Identifier: GPL-3.0-or-later
"""Extra audit coverage for findings not exercised by test_audit.py.

Covers F9/F12/F14/F15/F18/F20/F21/F22, U1/U2/U4/U5/U6/U8/U10/U11/U12/U13 plus
the UI-UX.md additions (settings tabs, A toggles rows, add-source draft and
shortcuts, wording for empty tabs, flag labels, confirmations).

These tests use the same deterministic LuaJIT/mpv-stub harness as test_audit.py.
They assert the UI-UX.md revision, not the pre-revision wording.
"""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import LuaHarness, plain_overlay
from test_audit import (
    AuditTestCase,
    ass_lines,
    plain,
    m3u,
    FAST,
    DEFAULT_PLAYLIST,
    MULTILINE_PLAYLIST,
    ALPHA,
)

SETTINGS_TABS = ("play", "list", "appearance", "maint")


def focus_lines(h):
    return ("1c&H4AD5FF&" in h.screen, "c&H1F1810&" in h.screen)


def focused(h):
    """Texts drawn in the focus-foreground colour (RGB 10181F -> ASS 1F1810)."""
    return [l["text"] for l in ass_lines(h.screen) if "1c&H1F1810&" in l["raw"]]


def lines(h):
    return [l["text"] for l in ass_lines(h.screen)]


def open_settings(h, tab="play"):
    """START -> menu -> 设置 (play tab); then L1/R1 to the requested tab."""
    h.press("START")
    h.press("DOWN", 3)  # UX-A: 搜索频道 is first; 设置 is now item 4
    h.press("A")
    for _ in range(SETTINGS_TABS.index(tab)):
        h.press("R1")


class TestF15GroupPipe(AuditTestCase):
    def test_group_containing_pipe_round_trips_and_hides(self):
        playlist = m3u([
            ("Pipe-1", "A|B", "http://example.test/pipe.m3u8"),
            ("Other-1", "Z", "http://example.test/other.m3u8"),
        ])
        h = self.boot(playlist)
        self.assertIn("Pipe-1", h.screen)
        open_settings(h, "list")
        h.press("DOWN", 2)  # 隐藏分组
        h.press("A")
        self.assertIn("隐藏分组", plain(h.screen))
        self.assertIn("A|B", h.screen)
        h.press("A")  # hide A|B
        self.assertIn("已隐藏 1 组", plain(h.screen))
        self.assertIn("已隐藏", lines(h))
        h.press("B"); h.press("B"); h.press("B")  # groups -> settings -> menu -> list
        self.assertIn("hide_groups=A\\|B", h.read_home("settings.txt") or "")
        self.assertIn("Other-1", h.screen)
        self.assertNotIn("Pipe-1", h.screen)
        # legacy unescaped values still parse; unhide restores the channel
        open_settings(h, "list")
        h.press("DOWN", 2); h.press("A")
        # UX10: hidden rows move to the end of the list, so the hidden A|B row
        # is now the second row (visible Z comes first); move down to it.
        h.press("DOWN"); h.press("A")
        h.press("B"); h.press("B"); h.press("B")
        self.assertEqual((h.read_home("settings.txt") or "").split("hide_groups=", 1)[1].splitlines()[0], "")
        h.press("LEFT")  # back from the still-current Z tab to the restored A|B tab
        self.assertIn("Pipe-1", h.screen)


class TestF18HardwareLabels(AuditTestCase):
    def test_about_and_hardware_setting_follow_actual_hwdec(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "hwdec": "1"})
        h.set_prop("hwdec", "rkmpp-copy")
        h.set_prop("hwdec-current", "rkmpp-copy")
        h.press("START"); h.press("DOWN", 4); h.press("A")  # About (搜索频道 is first)
        text = plain(h.screen)
        # AUDIT-2 UX7: About is for viewers: Tern TV's own version/build, then
        # the player version, decoder, data folder, sources and licence pointer.
        self.assertRegex(text, r"Tern TV 2027\.\d\d\.\d\d \(uiux\d+\)",
                         "About should lead with the Tern TV app version/build")
        self.assertNotIn("Phase 16", text, "old developer phase label should be gone from About")
        self.assertNotIn("v0.42.0-UNKNOWN", text, "the mpv version must not pose as the app version")
        self.assertIn("播放器 mpv", text, "About should label the player separately")
        self.assertIn("当前解码: 硬件解码 (rkmpp-copy)", text)
        self.assertNotIn("软件解码", text)
        self.assertIn("许可：GPL-3.0-or-later · 见“许可”", text)
        h.press("B"); h.press("UP"); h.press("A")  # menu -> settings (play tab)
        h.press("DOWN", 5)  # 硬件解码（实验）
        text = plain(h.screen)
        self.assertIn("硬件解码（实验）", text)
        self.assertIn("重启后生效；当前解码：硬件解码 (rkmpp-copy)。", text)
        self.assertIn("← 开 →", lines(h), "hardware decode is requested on")

    def test_requested_but_not_active_shows_restart_needed(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "hwdec": "1"})
        h.set_prop("hwdec", "no")
        open_settings(h, "play")
        h.press("DOWN", 5)
        text = plain(h.screen)
        self.assertIn("重启后生效；当前解码：软件解码。", text)
        self.assertIn("← 开 →", lines(h), "requested setting is still 开 while the active decoder is software")


class TestF21LogRedaction(AuditTestCase):
    def test_stream_query_tokens_and_http_headers_are_not_logged(self):
        playlist = (
            "#EXTM3U\n"
            '#EXTINF:-1 tvg-name="Tok" group-title="T",Tok\n'
            "#EXTVLCOPT:http-user-agent=SecretUA/1.0\n"
            "#EXTVLCOPT:http-referrer=https://ref.test/r?token=REFSECRET\n"
            "https://stream.test/live/tok.m3u8?auth=AUTHSECRET&token=TOKSECRET&x=1\n"
        )
        h = self.boot(playlist)
        h.press("A"); h.finish_load()
        logs = h.logs
        for secret in ("SecretUA", "REFSECRET", "AUTHSECRET", "TOKSECRET"):
            self.assertNotIn(secret, logs, "sensitive value leaked to logs")
        self.assertIn("?[redacted]", logs)
        self.assertIn("custom_ua=true", logs)
        self.assertIn("custom_ref=true", logs)


class TestF9Extensions(AuditTestCase):
    def test_m3u8_and_txt_sources_are_listed(self):
        h = self.boot(DEFAULT_PLAYLIST, tv_files={
            "alt.m3u8": DEFAULT_PLAYLIST,
            "notes.txt": m3u([("Txt-1", "测试", "http://example.test/txt/1.m3u8")]),
        })
        h.press("START"); h.press("DOWN"); h.press("A")
        text = plain(h.screen)
        self.assertIn("节目源", text)
        self.assertIn("共 3 个", text)
        for name in ("alt", "notes", "main"):
            self.assertIn(name, lines(h))
        self.assertIn("6 个频道", lines(h))


class TestU4U5U6ModernPresentation(AuditTestCase):
    def test_modern_fonts_and_palette_tokens(self):
        self.assertFalse((PROJECT / "assets" / "fonts" / "NotoSansSC-Regular.ttf").exists(),
                         "the Noto font should no longer be bundled: UI-UX.md says no new font is needed")
        h = self.boot(DEFAULT_PLAYLIST)
        screen = h.screen
        self.assertNotIn("\\fnNoto", screen, "modern UI should not use Noto")
        self.assertIn("\\fnDroid Sans Fallback", screen, "Chinese runs use Droid Sans Fallback")
        self.assertIn("\\fnLiberation Sans", screen, "Latin runs use Liberation Sans")
        self.assertIn("1c&H4AD5FF&", screen, "focus bar should be RGB FFD54A (ASS BGR 4AD5FF)")
        self.assertIn("c&H1F1810&", screen, "text on the focus bar should be RGB 10181F (ASS BGR 1F1810)")
        self.assertIn("FFD79C", screen, "accent should be ASS BGR of RGB 9CD7FF")
        self.assertIn("F5F3F0", screen, "text should be ASS BGR of RGB F0F3F5")
        self.assertNotIn("9CD7FF", screen, "raw RGB accent literal must not be emitted directly")
        self.assertNotIn("FFFF66", screen, "old reversed yellow literal must be gone")
        h.press("Y")  # favourite message
        self.assertIn("4AD5FF", h.screen, "yellow focus token should still be present on the toast screen")
        self.assertNotIn("FFFF66", h.screen)

    def test_error_and_keyboard_colours_use_the_rgb_palette(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.set_env("TERN_SOURCE_ADD_PREFILL", "/no/such/file.m3u")
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("X"); h.press("START")
        text = plain(h.screen)
        self.assertIn("文件不存在或不可读", text)
        self.assertIn("9999FF", h.screen, "error text should be the soft-red ASS BGR")
        self.assertIn("392D1B", h.screen, "key background should be the raised-slate ASS BGR")
        self.assertNotIn("1B2A31", h.screen)

    def test_long_channel_name_is_wrapped_in_detail_panel_without_url(self):
        name = "Spirit TV (720p) [Not 24/7] 非常非常长的中文频道名称用来测试完整显示效果"
        url = "http://example.test/long/stream.m3u8"
        h = self.boot(m3u([(name, "Long", url)]))
        text = plain(h.screen)
        # display_name turns [Not 24/7] into the 非全天 badge; the rest must show in full
        expected = "Spirit TV (720p) 非常非常长的中文频道名称用来测试完整显示效果"
        detail = [l["text"] for l in ass_lines(h.screen)
                  if l["pos"] and l["pos"][0] == 700 and l["pos"][1] < 330]
        self.assertEqual(len(detail), 4, "the long name should wrap over four lines in the side panel")
        self.assertEqual(re.sub(r"\s+", "", "".join(detail)), re.sub(r"\s+", "", expected),
                         "wrapped name lost characters: %r" % detail)
        self.assertNotIn(url, text, "detail panel should not show the URL")
        self.assertNotIn("http://example.test", h.screen)
        self.assertIn("1 条线路", text)

    def test_focus_bar_is_present_in_every_modern_dialog(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self.assertEqual(focus_lines(h), (True, True), "main list")
        h.press("START")
        self.assertEqual(focus_lines(h), (True, True), "menu")
        h.press("DOWN", 3); h.press("A")  # 搜索频道 first -> 设置 is item 4
        self.assertEqual(focus_lines(h), (True, True), "settings")
        h.press("B"); h.press("B")
        self.assertOnList(h)
        h.press("START"); h.press("DOWN"); h.press("A")
        self.assertEqual(focus_lines(h), (True, True), "source picker")
        h.press("X")
        self.assertEqual(focus_lines(h), (True, True), "source add / keyboard")
        h.press("B"); h.press("B"); h.press("B")
        self.assertOnList(h)
        open_settings(h, "list"); h.press("DOWN", 2); h.press("A")
        self.assertEqual(focus_lines(h), (True, True), "hidden groups")
        h.press("B"); h.press("B"); h.press("B")
        self.assertOnList(h)
        open_settings(h, "maint"); h.press("DOWN", 2); h.press("A")
        self.assertIn("恢复默认设置？", plain(h.screen))
        self.assertEqual(focus_lines(h), (True, True), "confirm buttons")
        h.press("B"); h.press("B"); h.press("B")
        self.assertOnList(h)

        h2 = self.boot(MULTILINE_PLAYLIST)
        h2.press("X")  # line picker
        self.assertEqual(focus_lines(h2), (True, True), "line picker")
        h2.press("B"); h2.press("SELECT")  # all-groups picker
        self.assertIn("全部分组", plain(h2.screen))
        self.assertEqual(focus_lines(h2), (True, True), "group picker")


class TestU17FlagLabels(AuditTestCase):
    def test_geo_and_not24_flags_are_shown_in_chinese(self):
        h = self.boot(m3u([("News [Geo-blocked] [Not 24/7]", "G", "http://example.test/news.m3u8")]))
        text = plain(h.screen)
        self.assertNotIn("[Geo-blocked]", text, "raw English flag should be translated")
        self.assertNotIn("[Not 24/7]", text, "raw English flag should be translated")
        self.assertIn("限地区", text)
        self.assertIn("非全天", text)
        self.assertIn("限地区 · 非全天", text, "row value should carry both flags")


class TestU8WaitingAndFailure(AuditTestCase):
    def test_connecting_card_delays_and_shows_elapsed_and_back_hint(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        self.assertNotIn("正在连接", plain(h.screen), "connecting card must be delayed by 0.3 s")
        h.advance(0.3)
        text = plain(h.screen)
        lines_ = lines(h)
        self.assertIn("正在连接 Alpha", text)
        self.assertRegex(text, r"线路 1/3，已等待 0 秒（最多 10 秒）")
        self.assertIn("B", lines_)
        # AUDIT-2 UX12: B on the connecting card is 返回列表 (same action as buffering).
        self.assertIn("返回列表", lines_)
        self.assertNotIn("B 返回列表", text, "hints are separate key/action text runs, not one string")
        self.assertIn("换下一条线路", text, "multi-line channels should offer the next-line hint")
        self.assertNotIn("最长 10 秒", text)
        self.assertNotIn("按 B 取消", text)
        h.advance(1.0)
        self.assertRegex(plain(h.screen), r"线路 1/3，已等待 1 秒（最多 10 秒）")

    def test_failure_dialog_reason_three_buttons_and_safe_focus(self):
        settings = dict(FAST)
        settings["auto_failover"] = "0"
        h = self.boot(MULTILINE_PLAYLIST, settings=settings)
        h.press("A"); h.finish_load(); h.emit_end_file("error")
        text = plain(h.screen)
        lines_ = lines(h)
        self.assertIn("Alpha 暂时无法播放", text)
        self.assertIn("线路 1 无法打开。", text, "the dialog should say why it failed")
        self.assertIn("自动换线已关闭。", text)
        for label in ("重新连接", "播放下一个频道", "返回列表"):
            self.assertIn(label, lines_)
        retry = next(l for l in ass_lines(h.screen) if l["text"] == "重新连接")
        self.assertIn("\\b1", retry["raw"], "重新连接 should be focused by default")

    def test_all_lines_failed_dialog_and_retry_from_first_line(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        h.advance(10.2); h.advance(10.2); h.advance(10.2)  # line 1 -> 2 -> 3 -> all failed
        text = plain(h.screen)
        self.assertIn("Alpha 暂时无法播放", text)
        self.assertIn("3 条线路都没有响应。", text)
        self.assertIn("可能是网络不稳定，或这个节目源已失效。", text)
        for label in ("重新连接", "播放下一个频道", "返回列表"):
            self.assertIn(label, text)
        retry = next(l for l in ass_lines(h.screen) if l["text"] == "重新连接")
        self.assertIn("\\b1", retry["raw"], "重新连接 should be focused by default")
        self.assertEqual(h.last_load, ALPHA[2])
        h.press("A")  # 重新连接 retries from the first line
        self.assertEqual(h.last_load, ALPHA[0], "重新连接 must retry from line 1, not the failed line")

    def test_failover_wording_depends_on_reason(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.emit_end_file("error")
        text = plain(h.screen)
        self.assertIn("线路 1 无法打开，正在换到线路 2", text)
        self.assertNotIn("无响应", text)

        h2 = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h2.press("A"); h2.advance(10.2)  # initial-connection watchdog timeout
        text = plain(h2.screen)
        self.assertIn("线路 1 没有响应，正在换到线路 2", text)
        self.assertNotIn("无法打开", text)


class TestU10VolumePlacement(AuditTestCase):
    def test_volume_osd_is_lower_centre_box(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "volume": 80, "volume_scope": "both"})
        h.press("R2")
        vs = h.volume_screen
        self.assertTrue(vs, "volume OSD should be visible in list mode with volume_scope=both")
        self.assertIn("m 302 628 l 722 628 722 688 302 688", vs,
                      "volume box should be x302..722, y628..688 (UI-UX lower-centre zone)")
        title = next(l for l in ass_lines(vs) if "音量" in l["text"])
        self.assertEqual(title["pos"], (324, 658), "音量 title should sit inside the lower-centre box")
        self.assertNotIn("实时信息", vs)

    def test_play_message_and_volume_share_lower_centre_zone_newest_wins(self):
        h = self.boot(MULTILINE_PLAYLIST)
        h.press("A"); h.finish_load(); h.advance(3.2)
        h.press("R2")  # volume OSD visible while playing
        self.assertTrue(h.volume_screen, "volume OSD should be visible during playback")
        h.press("Y")  # a short message takes the same zone; newest wins
        self.assertEqual(h.volume_screen, "", "newest message should replace the volume OSD in the lower zone")
        text = plain(h.screen)
        self.assertIn("已收藏 Alpha", text)
        m = re.search(r"m (\d+) 628 l (\d+) 628 \2 688 \1 688", h.screen)
        self.assertTrue(m, "playback message should use the lower-centre zone y628..688")
        self.assertGreaterEqual(int(m.group(1)), 24)


class TestU9AnalogDriftSafety(AuditTestCase):
    def test_analog_keys_navigate_the_list_but_are_ignored_in_playback(self):
        h = self.boot(MULTILINE_PLAYLIST)
        h.press("k")  # analog down = raw 'k' on the list
        self.assertIn("Beta", plain(h.screen))
        h.press("A"); h.finish_load()
        loads = list(h.loads())
        h.press("i"); h.press("k"); h.press("j"); h.press("m")
        self.assertEqual(h.loads(), loads, "analog drift must not zap or change line in playback")
        self.assertNotIn("播放信息", plain(h.screen), "analog drift must not open the info card")
        self.assertNotIn("已暂停", plain(h.screen), "analog drift must not pause playback")


class TestU11ThemeOnlySettings(AuditTestCase):
    def test_modern_appearance_omits_scanlines_but_has_boot_rows(self):
        h = self.boot(DEFAULT_PLAYLIST)
        open_settings(h, "appearance")
        text = plain(h.screen)
        lines_ = lines(h)
        for label in ("主题", "频道名牌", "操作提示", "播放信息", "音量显示"):
            self.assertIn(label, lines_)
        for present in ("启动画面", "退出动画", "开关机音效"):
            self.assertIn(present, lines_, "modern appearance now shares the boot rows")
        for missing in ("扫描线", "仅复古主题"):
            self.assertNotIn(missing, text, "modern appearance should simply omit retro-only rows")
        self.assertIn("← 现代 →", lines_, "the focused theme row shows its value between arrows")

    def test_theme_changes_from_appearance_item_one(self):
        h = self.boot(DEFAULT_PLAYLIST)
        open_settings(h, "appearance")
        h.press("RIGHT")  # 现代 -> DOS 386
        self.assertIn("theme=dos386", h.read_home("settings.txt") or "")
        h.press("LEFT")   # back to 现代
        self.assertIn("theme=modern", h.read_home("settings.txt") or "")


class TestU12GroupPicker(AuditTestCase):
    def test_select_opens_content_group_picker_and_jumps_to_a_group(self):
        entries = []
        for g in range(1, 16):
            entries.append(("Group-%d" % g, "G%02d" % g, "http://example.test/g%d/1.m3u8" % g))
        h = self.boot(m3u(entries))
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("全部分组", text)
        self.assertIn("15 组", text)
        self.assertIn("1 个", lines(h), "group rows should show their channel count")
        self.assertIn("G01", lines(h))
        self.assertIn("►", lines(h), "the current group should be marked")
        self.assertNotIn("G13", lines(h), "group picker should draw a 12-row window")
        for virtual in ("♦收藏", "最近"):
            self.assertNotIn(virtual, lines(h), "group picker lists content groups only")
        h.press("DOWN", 12)  # -> G13; window scrolls to G02..G13
        lines_ = lines(h)
        self.assertIn("G13", lines_)
        self.assertNotIn("G01", lines_)
        h.press("UP", 7)  # -> G06
        h.press("A")
        text = plain(h.screen)
        self.assertIn("Group-6", text)
        self.assertNotIn("Group-1", text)
        self.assertIn("第 6 / 15 组", text)


class TestSettingsTabsAndToggle(AuditTestCase):
    def test_four_settings_tabs_have_the_spec_rows_and_descriptions(self):
        h = self.boot(DEFAULT_PLAYLIST)
        open_settings(h, "play")
        play = lines(h)
        for label in ("自动换线", "连接超时", "画面比例", "码率上限", "卡顿时降低画质", "硬件解码（实验）"):
            self.assertIn(label, play)
        self.assertIn("不限", play, "bitrate cap value should read 不限, not 最高")
        self.assertNotIn("清晰度上限", play, "the cap is a bitrate cap, not a resolution selector")
        for absent in ("列表模式", "显示序号", "主题", "查看运行日志", "恢复默认设置"):
            self.assertNotIn(absent, play)
        self.assertIn("线路打不开或缓冲超时后，自动尝试下一条线路。", plain(h.screen))
        h.press("DOWN")
        self.assertIn("连接等待超过这个时间会换到下一条线路。", plain(h.screen),
                      "description should change with the focused row")
        h.press("DOWN"); h.press("DOWN")  # 画面比例 -> 码率上限
        self.assertIn("码率上限", lines(h))
        self.assertIn("限制多码率 HLS 的最大带宽；单码率源不受影响。", plain(h.screen))
        h.press("RIGHT")
        self.assertIn("bitrate=1000000", h.read_home("settings.txt") or "")
        self.assertIn("← 1 Mbps →", lines(h), "bitrate values are labelled in Mbps")
        h.press("R1"); lst = lines(h)
        for label in ("列表模式", "显示序号", "隐藏分组", "启动时", "记忆可用线路"):
            self.assertIn(label, lst)
        h.press("R1"); app = lines(h)
        for label in ("主题", "频道名牌", "操作提示", "播放信息", "音量显示"):
            self.assertIn(label, app)
        h.press("R1"); maint = lines(h)
        for label in ("清除记忆线路", "查看运行日志", "恢复默认设置"):
            self.assertIn(label, maint)

    def test_menu_uses_new_labels(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.press("START")
        ls = lines(h)
        for label in ("搜索频道", "节目源", "重新读取当前源", "设置", "关于", "退出"):
            self.assertIn(label, ls)
        self.assertNotIn("刷新当前源", ls, "menu item was renamed in UI-UX.md section 6")
        self.assertLess(ls.index("搜索频道"), ls.index("节目源"),
                        "UX-A: 搜索频道 must be the first START-menu item")

    def test_a_toggles_on_off_rows_and_left_right_changes_values(self):
        h = self.boot(DEFAULT_PLAYLIST)
        open_settings(h, "play")
        h.press("A")  # 自动换线 开 -> 关 (U15: A switches on/off rows)
        self.assertIn("auto_failover=0", h.read_home("settings.txt") or "")
        self.assertIn("← 关 →", lines(h))
        h.press("A")
        self.assertIn("auto_failover=1", h.read_home("settings.txt") or "")
        h.press("DOWN")  # 连接超时
        h.press("RIGHT")  # 20 -> 30
        self.assertIn("timeout=30", h.read_home("settings.txt") or "")
        self.assertIn("← 30 秒 →", lines(h))


class TestAddSourceDraftAndShortcuts(AuditTestCase):
    def _open_add(self, h):
        h.press("START"); h.press("DOWN"); h.press("A")  # source picker (搜索频道 first)
        h.press("X")

    def test_add_starts_with_https_filled_in(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        self.assertIn("https://", plain(h.screen), "add dialog should start with https:// filled in")
        self.assertIn("快捷词", plain(h.screen))
        for sc in ("www.", ".m3u", ".m3u8", "/storage/roms/TV/"):
            self.assertIn(sc, plain(h.screen))

    def test_b_keeps_draft_for_the_next_open(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.set_env("TERN_SOURCE_ADD_PREFILL", "http://example.test/keep.m3u")
        self._open_add(h)
        self.assertIn("http://example.test/keep.m3u", plain(h.screen))
        h.press("B")  # should keep the draft (U16)
        h.set_env("TERN_SOURCE_ADD_PREFILL", "https://other.test/x.m3u")
        h.press("X")
        text = plain(h.screen)
        self.assertIn("http://example.test/keep.m3u", text, "B should keep the typed link as a draft")
        self.assertNotIn("other.test", text)

    def test_l1_r1_shortcut_row_appends_shortcuts(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        h.press("R1")  # next shortcut: www.
        self.assertVisible(h)
        self.assertIn("https://www.", plain(h.screen))
        h.press("R1")  # next shortcut: .m3u
        self.assertIn("https://www..m3u", plain(h.screen))


class TestEmptyTabWording(AuditTestCase):
    def test_recent_and_favourite_empty_messages(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.press("LEFT")  # 央视 -> 最近
        self.assertIn("还没有播放记录。看过的频道会出现在这里。", plain(h.screen))
        h.press("LEFT")  # -> 收藏
        self.assertIn("还没有收藏。在频道上按 Y 即可收藏。", plain(h.screen))

    def test_all_groups_hidden_message(self):
        playlist = m3u([
            ("One", "G1", "http://example.test/1.m3u8"),
            ("Two", "G2", "http://example.test/2.m3u8"),
        ])
        h = self.boot(playlist, settings={"theme": "modern", "splash": "0", "hide_groups": "G1|G2"})
        text = plain(h.screen)
        compact = re.sub(r"\s+", "", text)  # the message wraps across two lines at 30 px
        self.assertIn("所有分组都已隐藏。按START，在设置中重新显示。", compact,
                      "when every group is hidden the empty state should say so (UI-UX.md section 6)")
        self.assertIn("START", lines(h), "the message should point at START to re-enable groups")


class TestConfirmDialogs(AuditTestCase):
    def test_clear_goodlines_confirm_wording_and_safe_focus(self):
        h = self.boot(DEFAULT_PLAYLIST, goodlines={"CCTV-1": "http://example.test/live/cctv1.m3u8"})
        open_settings(h, "maint")
        h.press("A")  # 清除记忆线路
        text = plain(h.screen)
        self.assertIn("清除所有记忆线路？", text)
        self.assertIn("下次播放会从第 1 条线路开始。", text)
        self.assertIn("保留", lines(h))
        self.assertIn("清除", lines(h))
        self.assertEqual(focused(h), ["保留"], "the safe choice should be focused first")
        h.press("RIGHT")
        self.assertEqual(focused(h), ["清除"])
        h.press("A")
        self.assertIn("已清除记忆线路", plain(h.screen))
        self.assertEqual((h.read_home("goodlines.txt") or "").strip(), "")

    def test_reset_confirm_wording_and_safe_focus(self):
        h = self.boot(DEFAULT_PLAYLIST)
        open_settings(h, "maint")
        h.press("DOWN", 2); h.press("A")  # 恢复默认设置
        text = plain(h.screen)
        self.assertIn("恢复默认设置？", text)
        self.assertIn("收藏和播放记录会保留。", text)
        self.assertEqual(focused(h), ["取消"], "the safe choice should be focused first")
        h.press("RIGHT")
        self.assertEqual(focused(h), ["恢复默认"])
        h.press("A")
        self.assertIn("已恢复默认设置", plain(h.screen))


class TestF4ProgressAppendAndSummary(AuditTestCase):
    def test_last_appended_progress_line_and_ok_status_are_shown(self):
        other = m3u([("Other-1", "其他", "http://example.test/other/1.m3u8")])
        h = self.boot(DEFAULT_PLAYLIST, tv_files={"other.m3u": other})
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("Y")
        prog = h.home / ".update_progress"
        prog.write_text("PROGRESS 0 8 starting\nPROGRESS 1 8 one.m3u\nPROGRESS 2 8 two.m3u ok\n", encoding="utf-8")
        h.advance(0.3)
        text = plain(h.screen)
        self.assertIn("正在更新 2/8：two.m3u", text)
        self.assertNotIn("0/8", text, "must read the newest appended line, not the first")
        self.assertNotIn("1/8", text)

    def test_partial_update_summary_wording(self):
        other = m3u([("Other-1", "其他", "http://example.test/other/1.m3u8")])
        h = self.boot(DEFAULT_PLAYLIST, tv_files={"other.m3u": other})
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("Y")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK other.m3u\nFAIL bad.m3u\nSUMMARY ok=1 fail=1\n"))
        self.assertIn("已更新 1 个节目源，1 个节目源更新失败，可能没有联网。", plain(h.screen))


class TestRetroPlaybackOverlay(AuditTestCase):
    """UI-UX.md section 7: retro themes keep the ASS/Unifont pixel look but show
    the modern playback overlay content, cards, hints and lower-centre zones."""
    THEMES = ("amber", "mono")

    def _boot(self, theme, **extra):
        settings = {"theme": theme, "splash": "0", "timeout": 10}
        settings.update(extra)
        return self.boot(MULTILINE_PLAYLIST, settings=settings)

    def test_connecting_and_playback_info_match_modern_content(self):
        for theme in self.THEMES:
            with self.subTest(theme=theme):
                h = self._boot(theme)
                h.press("A")
                self.assertNotIn("正在连接", plain(h.screen), "connecting card must still be delayed 0.3 s in retro")
                h.advance(0.3)
                text = plain(h.screen)
                self.assertIn("正在连接 Alpha", text)
                self.assertRegex(text, r"线路 1/3，已等待 0 秒（最多 10 秒）")
                self.assertIn("B 返回列表", text)
                self.assertIn("换下一条线路", text)
                self.assertNotIn("B/START", h.screen)
                self.assertNotIn("最长 10 秒", text, "old connecting wording should be gone")
                self.assertNotIn("按 B 取消", text)
                # realistic mpv events after start-file (no ids on these two)
                h.emit_start_file()
                h.emit_file_loaded(include_id=False)
                h.emit_playback_restart(include_id=False)
                h.advance(3.2)
                self.assertNotIn("正在连接", plain(h.screen))
                h.press("SELECT")  # hints -> hints + info
                text = plain(h.screen)
                ls = lines(h)
                self.assertIn("播放信息", ls)
                for label in ("画面", "视频", "音频", "网速", "缓冲", "丢帧", "音画同步"):
                    self.assertIn(label, ls, "retro info card should have the seven modern rows")
                for old in ("实时信息", "帧率", "编码", "视频码率"):
                    self.assertNotIn(old, text, "old 10-row info card wording should be gone")
                for hint in ("换台", "换线", "暂停", "收藏", "返回"):
                    self.assertIn(hint, text, "retro hint strip should use the modern hints")
                self.assertIn("SELECT隐藏", text, "with info shown SELECT should say 隐藏")
                self.assertNotIn("B/START", h.screen, "old B/START hint should be gone in retro too")
                self.assertIn("\\fnUnifont", h.screen, "retro overlay keeps the pixel font")
                self.assertNotIn("\\fnDroid", h.screen, "retro overlay should not switch to the modern font runs")
                h.press("SELECT")  # hints + info -> hidden
                self.assertFalse(h.screen_visible, "second SELECT hides hints + info in retro too")
                h.press("SELECT")  # hidden -> hints only
                text = plain(h.screen)
                self.assertIn("SELECT信息", text)
                self.assertIn("换台", text)
                self.assertNotIn("播放信息", text)

    def test_buffering_paused_volume_and_message_zones(self):
        for theme in self.THEMES:
            with self.subTest(theme=theme):
                h = self._boot(theme)
                h.press("A")
                h.finish_load()
                h.advance(3.2)
                self.assertIn("换台", plain(h.screen), "retro playback should start with the hint strip")
                h.set_prop("paused-for-cache", True)
                h.advance(0.95)
                self.assertNotIn("网络较慢，正在缓冲", plain(h.screen), "buffering card should wait ~1 s in retro")
                h.advance(0.15)
                text = plain(h.screen)
                self.assertIn("网络较慢，正在缓冲", text)
                self.assertRegex(text, r"\d+ 秒后自动换到线路 2")
                self.assertIn("B 返回列表", text)
                self.assertIn("现在换线", text)
                self.assertNotIn("缓冲中", text, "old 缓冲中… wording should be gone")
                h.set_prop("paused-for-cache", False)
                h.advance(0.2)
                self.assertNotIn("网络较慢，正在缓冲", plain(h.screen))
                h.press("A")  # pause
                ls = lines(h)
                self.assertIn("已暂停", ls, "paused card title should be its own line (new card layout)")
                self.assertIn("A 继续", plain(h.screen))
                self.assertIn("B 返回列表", plain(h.screen))
                h.press("A")  # resume
                self.assertNotIn("已暂停", plain(h.screen))
                h.press("R2")  # volume 80 -> 85
                vs = h.volume_screen
                self.assertTrue(vs, "volume OSD should be visible in retro playback")
                self.assertIn("m 302 628 l 722 628 722 688 302 688", vs,
                              "retro volume box should use the modern lower-centre 420x60 zone")
                title = next(l for l in ass_lines(vs) if "音量" in l["text"])
                self.assertEqual(title["pos"], (324, 658), "volume title should sit in the lower-centre box")
                self.assertIn("85", plain(vs))
                h.press("Y")  # short message takes the same lower-centre zone, newest wins
                self.assertEqual(h.volume_screen, "", "newest message should replace the volume OSD in retro too")
                self.assertIn("已收藏 Alpha", plain(h.screen))
                m = re.search(r"m (\d+) 628 l (\d+) 628 \2 688 \1 688", h.screen)
                self.assertTrue(m, "retro short message should use the lower-centre zone y628..688")


class TestStaticPlatformFiles(AuditTestCase):
    def test_launcher_and_gptk_flags(self):
        sh = (PROJECT / "deploy" / "tern-tv.sh").read_text(encoding="utf-8")
        self.assertIn("--network-timeout=15", sh)
        self.assertIn('--input-conf="$APP_DIR/fallback.conf"', sh)
        self.assertIn("--demuxer-max-bytes=32MiB", sh)
        self.assertIn("--demuxer-max-back-bytes=0", sh)
        self.assertIn("GPK_BACKOFF_MAX_MS=30000", sh)
        self.assertIn("GPK_STABLE_SECS=10", sh)
        fb = (PROJECT / "deploy" / "fallback.conf").read_text(encoding="utf-8")
        self.assertRegex(fb, r"(?m)^q\s+quit\s*$")
        gptk = (PROJECT / "deploy" / "tern.gptk").read_text(encoding="utf-8")
        mapping = [l.split("=", 1) for l in gptk.splitlines() if "=" in l and not l.lstrip().startswith("#")]
        mapd = {k.strip(): v.strip() for k, v in mapping}
        for key in ("up", "down", "left", "right"):
            self.assertEqual(mapd.get(key), "repeat", "D-pad %s should repeat" % key)
        for key in ("left_analog_up", "left_analog_down", "left_analog_left", "left_analog_right"):
            self.assertNotEqual(mapd.get(key), "repeat", "analog %s should stay one-shot" % key)
        self.assertEqual(mapd.get("left_analog_up"), "i")
        self.assertEqual(mapd.get("left_analog_down"), "k")
        self.assertEqual(mapd.get("left_analog_left"), "j")
        self.assertEqual(mapd.get("left_analog_right"), "m")

    def test_third_party_notice_covers_bundled_components(self):
        tp = PROJECT / "THIRD_PARTY.md"
        self.assertTrue(tp.is_file(), "THIRD_PARTY.md missing")
        text = tp.read_text(encoding="utf-8")
        for needle in ("gptokeyb", "GPL", "mpv", "FFmpeg", "OFL"):
            self.assertIn(needle, text)
        self.assertNotIn("Noto", text, "Noto font is no longer bundled")


if __name__ == "__main__":
    unittest.main()
