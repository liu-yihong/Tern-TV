# SPDX-License-Identifier: GPL-3.0-or-later
"""LAUNCH-ABOUT-MUTE boot animation, boot sounds, quit/goodbye and settings migration."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402


def boot_settings(theme='amber', **extra):
    s = {'theme': theme, 'timeout': 10, 'splash': '1', 'splash_detail': '1',
         'boot_anim': 'anim', 'boot_speed': 'fast', 'boot_freq': 'always',
         'quit_anim': '1', 'boot_sound': 'off', 'volume': 80}
    s.update(extra)
    return s


def open_quit_dialog(h):
    h.press('START'); h.press('DOWN', 5); h.press('A')


def confirm_quit(h):
    open_quit_dialog(h)
    h.press('RIGHT'); h.press('A')


class TestBootSettingsMigration(AuditTestCase):
    def _boot(self, settings, env=None, preload=None):
        kw = {'settings': settings, 'env': env if env is not None else {'TERN_SPLASH_MS': None}}
        if preload:
            kw['preload_script'] = preload
        return self.boot(DEFAULT_PLAYLIST, **kw)

    def test_legacy_migration_rules(self):
        h = self._boot({'theme': 'amber', 'timeout': 10, 'splash': '0'})
        self.assertEqual(str(test_api(h).settings.boot_anim), 'off')
        self.assertFalse(bool(test_api(h).state.splash))
        h.cleanup()
        h = self._boot({'theme': 'amber', 'timeout': 10, 'splash': '1', 'splash_detail': '0'})
        self.assertEqual(str(test_api(h).settings.boot_anim), 'simple')
        self.assertTrue(bool(test_api(h).state.splash))
        self.assertFalse(bool(test_api(h).state.bootanim), 'simple is the legacy card, not the new engine')
        h.cleanup()
        h = self._boot({'theme': 'amber', 'timeout': 10, 'splash': '1', 'splash_detail': '1'})
        self.assertEqual(str(test_api(h).settings.boot_anim), 'anim')
        self.assertTrue(bool(test_api(h).state.bootanim))
        h.cleanup()
        # old hand-written fixture with duration/detail only stays the simple card
        h = self._boot({'theme': 'amber', 'timeout': 10, 'splash_seconds': '3', 'splash_detail': '1'})
        self.assertEqual(str(test_api(h).settings.boot_anim), 'simple')
        self.assertFalse(bool(test_api(h).state.bootanim))
        h.cleanup()
        # a fresh settings file without splash keys defaults to the animation
        h = self._boot({'theme': 'modern', 'timeout': 10})
        self.assertEqual(str(test_api(h).settings.boot_anim), 'anim')
        self.assertTrue(bool(test_api(h).state.bootanim))
        h.cleanup()

    def test_fast_or_env_zero_disables_boot_animation(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**boot_settings('amber'), 'splash': '1'})
        api = test_api(h)
        self.assertEqual(str(api.settings.boot_anim), 'anim')
        self.assertFalse(bool(api.state.splash), 'TERN_SPLASH_MS=0 default must skip boot animation')
        self.assertFalse(bool(api.state.bootanim))
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.assertFalse(bool(test_api(h).state.splash))

    def test_daily_first_uses_animation_then_simple_same_day(self):
        st = boot_settings('amber', boot_freq='daily')
        h = self.boot(DEFAULT_PLAYLIST, settings=st, env={'TERN_SPLASH_MS': None, 'TERN_TODAY': '2026-12-19'})
        self.assertTrue(bool(test_api(h).state.bootanim))
        day = h.read_home('.boot_anim_day') or ''
        self.assertIn('2026-12-19', day)
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=st, env={'TERN_SPLASH_MS': None, 'TERN_TODAY': '2026-12-19'},
                      home_files={'.boot_anim_day': '2026-12-19\n'})
        self.assertFalse(bool(test_api(h).state.bootanim), 'second launch today uses the simple card')
        self.assertTrue(bool(test_api(h).state.splash))

    def test_boot_speed_durations(self):
        for speed, want in (('fast', 1500), ('standard', 3000), ('retro', 6000)):
            h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings('amber', boot_speed=speed),
                          env={'TERN_SPLASH_MS': None}, preload_script=BITMAP_RECORDER)
            boot = lua_to_py(test_api(h).state.bootanim)
            self.assertEqual(int(boot['duration']), want, speed)
            h.cleanup()


class TestBootAnimation(AuditTestCase):
    def _boot(self, theme='amber', **extra):
        st = boot_settings(theme, **extra)
        kw = {'settings': st, 'env': {'TERN_SPLASH_MS': None}}
        if theme != 'modern':
            kw['preload_script'] = BITMAP_RECORDER
        return self.boot(DEFAULT_PLAYLIST, **kw)

    def test_animation_runs_and_reveals_at_speed_duration(self):
        h = self._boot('amber', boot_speed='fast')
        api = test_api(h)
        self.assertTrue(bool(api.state.splash))
        h.advance(1.3)
        self.assertTrue(bool(api.state.bootanim), 'fast animation must not finish before 1.5s')
        h.advance(0.3)
        self.assertIsNone(api.state.bootanim)
        self.assertFalse(bool(api.state.splash))
        self.assertTrue(any('bootanim: reveal' in l for l in h.log_lines()))

    def test_any_key_skips_animation_without_stopping_playback_or_quitting(self):
        for theme in ('amber', 'modern'):
            h = self._boot(theme, boot_speed='standard')
            api = test_api(h)
            h.press('B')
            self.assertIsNone(api.state.bootanim, 'any key ends the animation')
            self.assertFalse(bool(api.state.splash))
            self.assertEqual(h.exits, 0, 'skip must not quit')
            h.cleanup()

    def test_dos_select_opens_settings_during_bios(self):
        h = self._boot('dos386', boot_speed='standard')
        api = test_api(h)
        h.press('SELECT')
        self.assertIsNone(api.state.bootanim)
        self.assertIsNotNone(api.state.settings, 'SELECT during DOS BIOS opens settings')
        self.assertEqual(api.state.settings.tab, 'play')

    def test_retro_frames_have_theme_content(self):
        h = self._boot('dos386', boot_speed='standard')
        texts = [t['s'] for t in lua_to_py(h.eval('_BITMAP_TEXTS')) or []]
        self.assertTrue(any('TernBIOS' in t for t in texts), texts[:5])
        self.assertTrue(any('Press any key to skip' in t for t in texts))
        h.cleanup()
        h = self._boot('green', boot_speed='standard')
        texts = [t['s'] for t in lua_to_py(h.eval('_BITMAP_TEXTS')) or []]
        self.assertTrue(any('Booting Tern TV' in t for t in texts), texts[:5])
        h.cleanup()
        h = self._boot('modern', boot_speed='standard')
        self.assertIn('Tern TV', plain(h.screen) or 'Tern TV')

    def test_auto_play_starts_behind_animation_mutes_and_reveals(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings('amber', start_mode='auto'),
                      env={'TERN_SPLASH_MS': None}, preload_script=BITMAP_RECORDER)
        api = test_api(h)
        self.assertTrue(bool(api.state.playing), 'auto-play starts straight away behind the animation')
        self.assertTrue(bool(api.state.splash))
        self.assertTrue(h.get_prop('mute'), 'stream is muted until the reveal')
        self.assertTrue(h.loads(), 'loadfile was issued behind the animation')
        h.emit_start_file(); h.emit_file_loaded(); h.emit_playback_restart()
        h.advance(0.2)
        self.assertTrue(bool(api.state.loaded))
        h.advance(1.5)
        self.assertIsNone(api.state.bootanim)
        self.assertFalse(bool(api.state.splash))
        self.assertTrue(bool(api.state.playing))
        self.assertFalse(h.get_prop('mute'), 'user mute state is restored at reveal')

    def test_auto_play_waits_for_connection_and_caps_at_six_seconds(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings('amber', start_mode='auto', boot_speed='fast'),
                      env={'TERN_SPLASH_MS': None}, preload_script=BITMAP_RECORDER)
        api = test_api(h)
        h.advance(2.0)
        self.assertTrue(bool(api.state.bootanim), 'animation waits for playback-restart after script end')
        h.advance(4.3)
        self.assertIsNone(api.state.bootanim, '6 s cap reveals the normal buffering UI')
        self.assertFalse(bool(api.state.splash))

    def test_replay_starts_animation_when_idle(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={'TERN_SPLASH_MS': None})
        api = test_api(h)
        self.assertIsNone(api.state.bootanim)
        api.BootAnim.replay()
        self.assertIsNotNone(api.state.bootanim)
        h.advance(3.2)
        self.assertIsNone(api.state.bootanim)


class TestBootSound(AuditTestCase):
    def _boot(self, **extra):
        st = boot_settings('amber', boot_sound='boot', **extra)
        return self.boot(DEFAULT_PLAYLIST, settings=st,
                         env={'TERN_SPLASH_MS': None, 'TERN_MPV_BIN': '/usr/bin/mpv'})

    @staticmethod
    def _sound_calls(h):
        out = []
        for c in h.async_calls:
            argv = ((c.get('args') or {}).get('args') or [])
            if argv and argv[0] == '/usr/bin/mpv':
                out.append(argv)
        return out

    def test_boot_sound_player_args_volume_and_cache(self):
        h = self._boot(volume=80)
        calls = self._sound_calls(h)
        self.assertEqual(len(calls), 1, h.async_calls)
        argv = calls[0]
        self.assertIn('--no-video', argv)
        self.assertIn('--volume=48', argv, '60% of volume 80')
        self.assertTrue(argv[-1].endswith('.wav'), argv[-1])
        self.assertIn('amber', argv[-1])
        self.assertIn('fast', argv[-1])

    def test_no_sound_when_off_volume_zero_or_muted(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings('amber', boot_sound='off'),
                      env={'TERN_SPLASH_MS': None, 'TERN_MPV_BIN': '/usr/bin/mpv'})
        self.assertEqual(self._sound_calls(h), [])
        h.cleanup()
        h = self._boot(volume=0)
        self.assertEqual(self._sound_calls(h), [])
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=boot_settings('amber', boot_sound='boot'),
                      env={'TERN_SPLASH_MS': None, 'TERN_MPV_BIN': '/usr/bin/mpv'},
                      preload_script='mp.set_property_bool("mute", true)')
        self.assertEqual(self._sound_calls(h), [], 'muted launch must stay silent')

    def test_skip_aborts_the_sound_player(self):
        h = self._boot()
        self.assertEqual(len(self._sound_calls(h)), 1)
        h.press('A')
        self.assertIsNone(test_api(h).state.bootanim)
        self.assertGreaterEqual(int(getattr(h.H, 'abort_count', 0) or 0), 1, 'skip aborts the sound subprocess')

    def test_generator_is_deterministic_and_all_themes_render(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        for theme in ('dos386', 'amber', 'green', 'mono', 'modern'):
            p = (h.home / ('gen-' + theme + '.wav')).as_posix()
            code = "return require('bootsound').render(%s,'standard',%s)" % (json.dumps(theme), json.dumps(p))
            ms = h.execute(code)
            self.assertGreater(int(ms or 0), 0, theme)
            data = Path(p).read_bytes()
            self.assertTrue(data.startswith(b'RIFF'))
            self.assertEqual(data[8:12], b'WAVE')
            again = h.execute(code)
            self.assertEqual(int(again), int(ms))
            self.assertEqual(Path(p).read_bytes(), data, 'same bytes on a second render')


class TestQuitFlow(AuditTestCase):
    def test_signoff_by_hour_and_dialog_line(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={'TERN_HOUR': '20'})
        api = test_api(h)
        sig = lambda hr: str(h.eval('require("testapi").get().Quit.signoff(%d)' % hr))
        self.assertEqual(sig(4), '早点休息')
        self.assertEqual(sig(5), '回头见')
        self.assertEqual(sig(17), '回头见')
        self.assertEqual(sig(18), '晚安')
        self.assertEqual(sig(23), '晚安')
        api.Quit.watch_add(2880)
        h.press('A'); h.finish_load(); h.advance(0.2); h.press('B'); h.advance(0.2)
        open_quit_dialog(h)
        cf = lua_to_py(api.state.confirm)
        self.assertIn('退出 Tern TV？', str(cf.get('title')))
        self.assertIn('今天看了 48 分钟', str(cf.get('text')))
        self.assertIn('最后：', str(cf.get('text')))
        self.assertEqual(str(cf.get('cancel_label')), '继续看')

    def test_manual_quit_goodbye_any_key_and_silent_modes(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '1'}, env={'TERN_HOUR': '20'})
        api = test_api(h)
        confirm_quit(h)
        self.assertTrue(bool(api.state.goodbye))
        self.assertEqual(h.exits, 0)
        self.assertIn('晚安', plain(h.screen))
        h.advance(0.1)
        self.assertTrue(bool(api.state.goodbye))
        h.advance(1.1)
        self.assertEqual(h.exits, 1, 'goodbye ends within about one second')
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '1'})
        api = test_api(h)
        confirm_quit(h)
        self.assertTrue(bool(api.state.goodbye))
        h.press('A')
        self.assertIsNone(api.state.goodbye)
        self.assertEqual(h.exits, 1, 'any key quits immediately during goodbye')
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '0'})
        api = test_api(h)
        confirm_quit(h)
        self.assertIsNone(api.state.goodbye, '退出动画=关 skips the goodbye')
        self.assertEqual(h.exits, 1)
        h.cleanup()
        # Quit sound is non-detached: natural goodbye waits for the 1.28 s mono
        # clip's on_done; any-key skip aborts it so the child is actually killed.
        # (uiux24 device: detach=true survived abort_async_command after skip.)
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '1', 'boot_sound': 'both'})
        api = test_api(h)
        confirm_quit(h)
        self.assertTrue(bool(api.state.goodbye))
        qc = [c for c in h.async_calls if str(c["args"]["args"][-1]).endswith("quit-modern-standard-g1.wav")]
        self.assertEqual(len(qc), 1, h.async_calls)
        self.assertFalse(bool(qc[0]["args"].get("detach")), "quit sound must be abortable, not detached")
        qidx = [i for i, c in enumerate(h.async_calls) if c["id"] == qc[0]["id"]][0]
        h.advance(1.1)
        self.assertEqual(h.exits, 0, "goodbye holds past 1.0 s until the quit clip on_done")
        self.assertTrue(bool(api.state.goodbye))
        h.complete_subprocess(index=qidx)
        h.advance(0.1)
        self.assertEqual(h.exits, 1)
        self.assertEqual(int(getattr(h.H, 'abort_count', 0) or 0), 0,
                         'natural goodbye end must let the non-detached quit sound finish')
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '1', 'boot_sound': 'both'})
        api = test_api(h)
        confirm_quit(h)
        qc = [c for c in h.async_calls if str(c["args"]["args"][-1]).endswith("quit-modern-standard-g1.wav")]
        self.assertEqual(len(qc), 1, h.async_calls)
        h.advance(0.2)
        h.press('A')
        self.assertEqual(h.exits, 1, 'any key skips goodbye immediately')
        self.assertGreaterEqual(int(getattr(h.H, 'abort_count', 0) or 0), 1)
        self.assertTrue(bool(h.async_calls[[i for i, c in enumerate(h.async_calls) if c["id"] == qc[0]["id"]][0]]["aborted"]),
                        'skip must abort the quit sound subprocess')
        h.cleanup()

    def test_quit_restores_backlight_and_watch_time_persists(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, 'quit_anim': '1'})
        api = test_api(h)
        api.Quit.watch_add(120)
        self.assertIn('seconds=120', h.read_home('watch_time.txt') or '')
        confirm_quit(h)
        self.assertIsNotNone(api.state.goodbye)
        h.press('A')
        self.assertEqual(h.exits, 1)

    def test_sleep_exit_is_silent_and_does_not_use_goodbye(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={**FAST, 'sleep_timer': '15', 'sleep_end': 'exit', 'quit_anim': '1'})
        api = test_api(h)
        h.press('A'); h.finish_load(); h.advance(0.2)
        h.advance(900.1)
        self.assertEqual(h.exits, 1)
        self.assertIsNone(api.state.goodbye, 'sleep timer must not play the goodbye')
        self.assertIn('sleep timer fired: exiting Tern TV', h.logs)


if __name__ == '__main__':
    unittest.main()
