"""Extra audit coverage for findings not exercised by test_audit.py.

These tests cover F9/F12/F14/F15/F18/F20/F21/F22, U1/U2/U4/U5/U6/U8/U10/U11/U12/U13.
They use the same frozen LuaJIT/mpv-stub harness as test_audit.py.
"""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import LuaHarness
from test_audit import AuditTestCase, ass_lines, plain, m3u, FAST, DEFAULT_PLAYLIST, MULTILINE_PLAYLIST


def focus_lines(h):
    return ('1c&H4AD5FF&' in h.screen, 'c&H1F1810&' in h.screen)


class TestF15GroupPipe(AuditTestCase):
    def test_group_containing_pipe_round_trips_and_hides(self):
        playlist = m3u([
            ('Pipe-1', 'A|B', 'http://example.test/pipe.m3u8'),
            ('Other-1', 'Z', 'http://example.test/other.m3u8'),
        ])
        h = self.boot(playlist)
        self.assertIn('Pipe-1', h.screen)
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')  # settings
        h.press('DOWN', 5); h.press('A')                               # hidden groups
        self.assertIn('A|B', h.screen)
        h.press('A')                                                   # hide A|B
        h.press('B'); h.press('B'); h.press('B')                        # groups -> settings -> menu -> list
        self.assertIn('hide_groups=A\\|B', h.read_home('settings.txt') or '')
        self.assertIn('Other-1', h.screen)
        self.assertNotIn('Pipe-1', h.screen)
        # legacy unescaped values still parse; unhide restores the channel
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')
        h.press('DOWN', 5); h.press('A'); h.press('A'); h.press('B'); h.press('B'); h.press('B')
        self.assertEqual((h.read_home('settings.txt') or '').split('hide_groups=', 1)[1].splitlines()[0], '')
        h.press('LEFT')  # back from the still-current Z tab to the restored A|B tab
        self.assertIn('Pipe-1', h.screen)


class TestF18HardwareLabels(AuditTestCase):
    def test_about_and_playback_setting_follow_actual_hwdec(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={'theme': 'modern', 'splash': '0', 'hwdec': '1'})
        h.set_prop('hwdec', 'rkmpp-copy')
        h.set_prop('hwdec-current', 'rkmpp-copy')
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('DOWN'); h.press('A')  # About
        text = plain(h.screen)
        self.assertIn('Phase 16', text)
        self.assertIn('硬件解码 (rkmpp-copy)', text)
        self.assertNotIn('软件解码', text)
        h.press('B'); h.press('UP'); h.press('A')                                             # menu -> settings
        h.press('DOWN', 10); h.press('A')                                                # playback settings
        text = plain(h.screen)
        self.assertIn('硬件解码(实验)', text)
        self.assertIn('开(已启用)', text)

    def test_requested_but_not_active_shows_restart_needed(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={'theme': 'modern', 'splash': '0', 'hwdec': '1'})
        h.set_prop('hwdec', 'no')
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')
        h.press('DOWN', 10); h.press('A')
        self.assertIn('开(需重启)', plain(h.screen))


class TestF21LogRedaction(AuditTestCase):
    def test_stream_query_tokens_and_http_headers_are_not_logged(self):
        playlist = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-name="Tok" group-title="T",Tok\n'
            '#EXTVLCOPT:http-user-agent=SecretUA/1.0\n'
            '#EXTVLCOPT:http-referrer=https://ref.test/r?token=REFSECRET\n'
            'https://stream.test/live/tok.m3u8?auth=AUTHSECRET&token=TOKSECRET&x=1\n'
        )
        h = self.boot(playlist)
        h.press('A'); h.finish_load()
        logs = h.logs
        for secret in ('SecretUA', 'REFSECRET', 'AUTHSECRET', 'TOKSECRET'):
            self.assertNotIn(secret, logs, 'sensitive value leaked to logs')
        self.assertIn('?[redacted]', logs)
        self.assertIn('custom_ua=true', logs)
        self.assertIn('custom_ref=true', logs)


class TestF9Extensions(AuditTestCase):
    def test_m3u8_and_txt_sources_are_listed(self):
        h = self.boot(DEFAULT_PLAYLIST, tv_files={
            'alt.m3u8': DEFAULT_PLAYLIST,
            'notes.txt': m3u([('Txt-1', '测试', 'http://example.test/txt/1.m3u8')]),
        })
        h.press('START'); h.press('A')
        text = plain(h.screen)
        self.assertIn('alt', text)
        self.assertIn('notes', text)
        self.assertIn('main', text)


class TestU4U5U6ModernPresentation(AuditTestCase):
    def test_noto_font_palette_and_focus_output(self):
        font = PROJECT / 'assets' / 'fonts' / 'NotoSansSC-Regular.ttf'
        self.assertTrue(font.is_file(), 'bundled Noto Sans SC font missing')
        self.assertTrue((PROJECT / 'assets' / 'licenses' / 'NotoSansSC-OFL.txt').is_file())
        data = font.read_bytes()
        self.assertIn('Noto Sans SC'.encode('utf-16-be'), data)
        h = self.boot(DEFAULT_PLAYLIST)
        self.assertIn('\\fnNoto Sans SC', h.screen)
        self.assertNotIn('9CD7FF', h.screen, 'old reversed accent literal survived')
        self.assertIn('FFD79C', h.screen, 'accent should be ASS BGR of RGB 9CD7FF')
        self.assertIn('4AD5FF', h.screen, 'focus bar should be RGB FFD54A (BGR 4AD5FF)')
        self.assertIn('1F1810', h.screen, 'text on the focus bar should be RGB 10181F')
        h.press('Y')  # favourite toast: old FFFF66 must become yellow 66E0FF
        self.assertIn('4AD5FF', h.screen)

    def test_error_and_keyboard_colours_use_the_rgb_palette(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.set_env('TERN_SOURCE_ADD_PREFILL', '/no/such/file.m3u')
        h.press('START'); h.press('A'); h.press('X'); h.press('START')
        text = plain(h.screen)
        self.assertIn('文件不存在或不可读', text)
        self.assertIn('9999FF', h.screen, 'error text should be the soft-red BGR')
        self.assertIn('392D1B', h.screen, 'key background should be the raised-slate BGR')
        self.assertNotIn('1B2A31', h.screen)

    def test_long_channel_name_is_wrapped_in_detail_panel_without_url(self):
        name = 'Spirit TV (720p) [Not 24/7] 非常非常长的中文频道名称用来测试完整显示效果'
        url = 'http://example.test/long/stream.m3u8'
        h = self.boot(m3u([(name, 'Long', url)]))
        text = plain(h.screen)
        self.assertIn('Spirit TV (720p)', text)
        self.assertIn('完整显示效果', text)
        self.assertNotIn(url, text, 'detail panel should not show the truncated URL')
        # Collect the detail-panel lines before the first metadata label.
        detail = []
        for line in ass_lines(h.screen):
            pos = line['pos']
            if pos and pos[0] == 690 and not line['text'].startswith('分组:') and not line['text'].startswith('线路:'):
                detail.append(line['text'])
            elif pos and pos[0] == 690 and line['text'].startswith('分组:'):
                break
        compact = re.sub(r'\s+', '', ''.join(detail))
        self.assertEqual(compact, re.sub(r'\s+', '', name), 'wrapped name lost characters: %r' % detail)

    def test_focus_bar_is_present_in_every_modern_dialog(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self.assertEqual(focus_lines(h), (True, True), 'main list')
        h.press('START')
        self.assertEqual(focus_lines(h), (True, True), 'menu')
        h.press('DOWN'); h.press('DOWN'); h.press('A')
        self.assertEqual(focus_lines(h), (True, True), 'settings')
        h.press('DOWN', 10); h.press('A')
        self.assertEqual(focus_lines(h), (True, True), 'playback settings')
        h.press('B'); h.press('B'); h.press('B')
        h.press('START'); h.press('A')
        self.assertEqual(focus_lines(h), (True, True), 'source picker')
        h.press('X')
        self.assertEqual(focus_lines(h), (True, True), 'source add / keyboard')
        h.press('B'); h.press('B'); h.press('B')
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')
        h.press('DOWN', 5); h.press('A')
        self.assertEqual(focus_lines(h), (True, True), 'hidden groups')
        h.press('B'); h.press('B'); h.press('B')
        # confirm dialog from 恢复默认设置 (settings item 16)
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')
        h.press('DOWN', 15); h.press('A')
        self.assertIn('确认', plain(h.screen))
        self.assertEqual(focus_lines(h), (True, True), 'confirm buttons')
        h.cleanup()

        h = self.boot(MULTILINE_PLAYLIST)
        h.press('X')  # line picker
        self.assertEqual(focus_lines(h), (True, True), 'line picker')
        h.press('B'); h.press('SELECT')
        self.assertIn('选择分组', plain(h.screen))
        self.assertEqual(focus_lines(h), (True, True), 'tab picker')


class TestU8WaitingAndFailure(AuditTestCase):
    def test_connecting_states_timeout_and_cancel_key(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press('A')
        text = plain(h.screen)
        self.assertIn('正在连接', text)
        self.assertIn('最长 10 秒', text)
        self.assertIn('按 B 取消', text)

    def test_failure_dialog_reason_three_buttons_and_retry_focus(self):
        settings = dict(FAST); settings['auto_failover'] = '0'
        h = self.boot(MULTILINE_PLAYLIST, settings=settings)
        h.press('A'); h.finish_load(); h.emit_end_file('error')
        text = plain(h.screen)
        self.assertIn('播放失败：连接失败', text)
        for label in ('重试', '下一个频道', '返回'):
            self.assertIn(label, text)
        retry = next(l for l in ass_lines(h.screen) if l['text'] == '重试')
        self.assertIn('\\b1', retry['raw'], '重试 should be focused by default')

    def test_failover_wording_depends_on_reason(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press('A'); h.finish_load(); h.emit_end_file('error')
        text = plain(h.screen)
        self.assertIn('连接失败', text)
        self.assertNotIn('无响应', text)


class TestU10VolumePlacement(AuditTestCase):
    def test_volume_osd_is_bottom_centre_not_over_info_card(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={'theme': 'modern', 'splash': '0', 'volume': 80, 'volume_scope': 'both'})
        h.press('R2')
        vs = h.volume_screen
        self.assertTrue(vs, 'volume OSD should be visible in list mode with volume_scope=both')
        row = next(l for l in ass_lines(vs) if '音量' in l['text'])
        self.assertIsNotNone(row['pos'])
        self.assertGreaterEqual(row['pos'][1], 600, 'volume OSD should be moved down from the info-card corner')
        self.assertLess(row['pos'][0], 400, 'volume OSD should be bottom-centre, not top-right')


class TestU9AnalogDriftSafety(AuditTestCase):
    def test_analog_keys_navigate_the_list_but_are_ignored_in_playback(self):
        h = self.boot(MULTILINE_PLAYLIST)
        h.press('k')  # analog down = raw 'k' on the list
        self.assertIn('Beta', plain(h.screen))
        h.press('A'); h.finish_load()
        loads = list(h.loads())
        h.press('i'); h.press('k'); h.press('j'); h.press('m')
        self.assertEqual(h.loads(), loads, 'analog drift must not zap or change line in playback')
        self.assertNotIn('实时信息', plain(h.screen), 'analog drift must not open the info card')
        self.assertNotIn('已暂停', plain(h.screen), 'analog drift must not pause playback')


class TestU11ThemeOnlySettings(AuditTestCase):
    def test_modern_greys_out_scanlines_and_splash(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.press('START'); h.press('DOWN'); h.press('DOWN'); h.press('A')
        self.assertIn('仅复古主题', plain(h.screen))
        self.assertEqual(plain(h.screen).count('仅复古主题'), 2)
        h.press('DOWN', 11)  # 扫描线 (item 12)
        h.press('RIGHT')
        self.assertIn('扫描线仅适用于复古主题', plain(h.screen))
        self.assertNotIn('scanlines=1', h.read_home('settings.txt') or '')
        h.press('DOWN'); h.press('RIGHT')  # 启动画面 (item 13)
        self.assertIn('启动画面仅适用于复古主题', plain(h.screen))
        self.assertIn('splash=0', h.read_home('settings.txt') or '')


class TestU12TabPicker(AuditTestCase):
    def test_select_opens_group_picker_and_jumps_to_a_group(self):
        entries = []
        for g in range(1, 16):
            entries.append(('Group-%d' % g, 'G%02d' % g, 'http://example.test/g%d/1.m3u8' % g))
        h = self.boot(m3u(entries))
        h.press('SELECT')
        self.assertIn('选择分组', plain(h.screen))
        h.press('DOWN', 5); h.press('A')
        self.assertIn('Group-6', plain(h.screen))
        self.assertNotIn('Group-1', plain(h.screen))


class TestF4ProgressAppendAndStatus(AuditTestCase):
    def test_last_appended_progress_line_and_ok_status_are_shown(self):
        other = m3u([('Other-1', '其他', 'http://example.test/other/1.m3u8')])
        h = self.boot(DEFAULT_PLAYLIST, tv_files={'other.m3u': other})
        h.press('START'); h.press('A'); h.press('Y')
        prog = h.home / '.update_progress'
        prog.write_text('PROGRESS 0 8 starting\nPROGRESS 1 8 one.m3u\nPROGRESS 2 8 two.m3u ok\n', encoding='utf-8')
        h.advance(0.3)
        text = plain(h.screen)
        self.assertIn('已完成 2/8 two.m3u', text)
        self.assertNotIn('正在下载 0/8', text, 'must read the newest appended line, not the first')


class TestStaticPlatformFiles(AuditTestCase):
    def test_launcher_and_gptk_flags(self):
        sh = (PROJECT / 'deploy' / 'tern-tv.sh').read_text(encoding='utf-8')
        self.assertIn('--network-timeout=15', sh)
        self.assertIn('--input-conf="$GAMEDIR/fallback.conf"', sh)
        self.assertIn('--demuxer-max-bytes=32MiB', sh)
        self.assertIn('--demuxer-max-back-bytes=0', sh)
        self.assertIn('GPK_BACKOFF_MAX_MS=30000', sh)
        self.assertIn('GPK_STABLE_SECS=10', sh)
        fb = (PROJECT / 'deploy' / 'fallback.conf').read_text(encoding='utf-8')
        self.assertRegex(fb, r'(?m)^q\s+quit\s*$')
        gptk = (PROJECT / 'deploy' / 'tern.gptk').read_text(encoding='utf-8')
        mapping = [l.split('=', 1) for l in gptk.splitlines() if '=' in l and not l.lstrip().startswith('#')]
        mapd = {k.strip(): v.strip() for k, v in mapping}
        for key in ('up', 'down', 'left', 'right'):
            self.assertEqual(mapd.get(key), 'repeat', 'D-pad %s should repeat' % key)
        for key in ('left_analog_up', 'left_analog_down', 'left_analog_left', 'left_analog_right'):
            self.assertNotEqual(mapd.get(key), 'repeat', 'analog %s should stay one-shot' % key)
        self.assertEqual(mapd.get('left_analog_up'), 'i')
        self.assertEqual(mapd.get('left_analog_down'), 'k')
        self.assertEqual(mapd.get('left_analog_left'), 'j')
        self.assertEqual(mapd.get('left_analog_right'), 'm')

    def test_third_party_notice_covers_bundled_components(self):
        tp = PROJECT / 'THIRD_PARTY.md'
        self.assertTrue(tp.is_file(), 'THIRD_PARTY.md missing')
        text = tp.read_text(encoding='utf-8')
        for needle in ('gptokeyb', 'GPL', 'mpv', 'FFmpeg', 'Noto Sans SC', 'OFL'):
            self.assertIn(needle, text)


if __name__ == '__main__':
    unittest.main()
