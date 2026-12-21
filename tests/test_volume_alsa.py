# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-11 follow-up: ALSA Master as the single volume master.

Covers startup sync (ALSA -> settings mirror, mpv fixed 100), volume keys
(VOLUME_UP/DOWN and L2/R2) writing ALSA in 5% steps with no mpv volume change,
clamp 0..100, external ES/system changes, the mute chord (restores ALSA level,
toggles mpv mute only), forced/auto backend selection and fallback, readback
tolerance/write failure, sound_volume for boot/quit clips, ALSA-mode sleep fade
(kept on mpv), quoting of env-provided amixer/card, and static wiring.

The harness defaults TERN_VOLUME_BACKEND=mpv so all legacy tests stay on the
old mpv path; these tests pass TERN_VOLUME_BACKEND=alsa (or an empty string to
exercise the unset/auto probe) and fake amixer through H.popen_handler.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_volume_alsa -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SRC = PROJECT / 'src'
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_uiux21_boot import boot_settings  # noqa: E402


def fake_amixer(state=40):
    """Stateful fake amixer: H.alsa_state / H.alsa_writes / H.alsa_fail etc."""
    return r'''
__H.alsa_state = __STATE__
__H.alsa_writes = 0
__H.alsa_fail = false
__H.alsa_read_fail = false
__H.alsa_delta = 0
__H.popen_handler = function(cmd)
  local v = tonumber(cmd:match("sset Master (%d+)%%"))
  if v then
    __H.alsa_writes = (__H.alsa_writes or 0) + 1
    if not __H.alsa_fail then
      local n = v + (tonumber(__H.alsa_delta) or 0)
      if n < 0 then n = 0 end
      if n > 100 then n = 100 end
      __H.alsa_state = n
    end
    return true, "Simple mixer control 'Master',0\n"
  end
  if cmd:match("sget Master") then
    if __H.alsa_read_fail then return true, "" end
    local s = tonumber(__H.alsa_state) or 0
    return true, "Simple mixer control 'Master',0\n  Capabilities: pvolume pswitch pswitch-joined\n  Playback channels: Front Left - Front Right\n  Limits: Playback 0 - 255\n  Mono:\n  Front Left: Playback " .. s .. " [" .. s .. "%] [-24.00dB] [on]\n  Front Right: Playback " .. s .. " [" .. s .. "%] [-24.00dB] [on]\n"
  end
  return false
end
'''.replace('__STATE__', str(int(state)))


def _logs(h):
    return h.logs


def _popens(h):
    return [str(p['cmd']) for p in lua_to_py(h.eval('__H.popens'))]


def _ssets(h):
    return [c for c in _popens(h) if 'sset Master' in c]


class _AlsaBase(AuditTestCase):
    def _boot(self, settings=None, env=None, state=40, preload_extra='', **kw):
        st = dict(FAST)
        st.update(settings or {})
        e = {'TERN_VOLUME_BACKEND': 'alsa', 'TERN_SELFUPDATE_AUTOCHECK': '0'}
        e.update(env or {})
        preload = fake_amixer(state) + preload_extra
        return self.boot(DEFAULT_PLAYLIST, settings=st, env=e, preload_script=preload, **kw)

    def _play(self, h):
        h.press('A'); h.finish_load(); h.advance(0.2)


class TestAlsaStartupAndSteps(_AlsaBase):
    def test_startup_syncs_alsa_keeps_mpv_100_mirrors_settings_no_save(self):
        h = self._boot(settings={'volume': 100}, state=40)
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'alsa')
        self.assertEqual(h.get_prop('volume'), 100, 'mpv volume must be fixed at 100 in ALSA mode')
        self.assertEqual(int(h.H.alsa_state), 40, 'startup must not write ALSA')
        self.assertEqual(int(api.settings.volume), 40, 'settings.volume mirrors the ALSA Master level')
        self.assertEqual(int(api.Volume.read_volume()), 40)
        self.assertEqual(int(api.Volume.sound_volume()), 100)
        self.assertEqual(h.H.alsa_writes, 0)
        self.assertTrue(any('sget Master' in c for c in _popens(h)))
        self.assertFalse(_ssets(h), 'startup probe must only read ALSA')
        self.assertIn('volume master: ALSA Master=40% (mpv 100%)', _logs(h))
        # No settings save at startup: the disk still has the saved 100.
        self.assertIn('volume=100', h.read_home('settings.txt') or '')
        # VOLUME_UP: ALSA 40 -> 45, mpv stays 100, settings mirror, OSD shows 45.
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 45)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(api.settings.volume), 45)
        self.assertTrue(any('sset Master 45%' in c for c in _popens(h)))
        self.assertIn('音量 45%', plain(h.screen), 'OSD/toast must show the readback level')
        self.assertIn('volume=100', h.read_home('settings.txt') or '',
                      'the 2 s debounce has not saved yet')
        h.advance(2.1)
        self.assertIn('volume=45', h.read_home('settings.txt') or '',
                      'after the 2 s debounce the ALSA level is persisted')
        h.cleanup()

    def test_volume_keys_write_alsa_in_five_steps_with_mpv_100_osd_and_log(self):
        h = self._boot(settings={'volume': 100}, state=40)
        self._play(h)
        api = test_api(h)
        seq = [('VOLUME_UP', 45, 'b'), ('VOLUME_DOWN', 40, 'v'), ('R2', 45, 'b'), ('L2', 40, 'v')]
        for key, want, _ in seq:
            h.advance(0.3)  # stay outside the 200 ms mute-chord window
            h.press(key)
            self.assertEqual(int(h.H.alsa_state), want, '%s -> ALSA %d' % (key, want))
            self.assertEqual(h.get_prop('volume'), 100, '%s must never change mpv volume' % key)
            self.assertEqual(int(api.settings.volume), want)
            vs = plain(h.volume_screen)
            self.assertIn('音量', vs, '%s: volume OSD must be visible' % key)
            self.assertIn(str(want), vs, '%s: volume OSD must show %d' % (key, want))
            self.assertIn('play message: 音量 %d%% update=true' % want, _logs(h))
        all_ssets = _ssets(h)
        self.assertTrue(any('sset Master 45%' in c for c in all_ssets))
        self.assertTrue(any('sset Master 40%' in c for c in all_ssets))
        self.assertEqual(h.H.alsa_writes, 4)
        self.assertFalse(any(c.startswith('add volume') for c in _popens(h)))
        self.assertFalse(any(c.startswith('LC_ALL=C amixer -c 0 add volume') for c in _popens(h)))
        h.press('B'); h.advance(0.2)
        h.cleanup()

    def test_clamp_0_to_100(self):
        h = self._boot(settings={'volume': 100}, state=2)
        self.assertEqual(int(test_api(h).settings.volume), 2)
        h.press('VOLUME_DOWN')  # 2 - 5 -> 0
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(h.get_prop('volume'), 0, 'Master 0% uses mpv volume 0 as the digital-zero floor')
        self.assertIn('音量 0%', plain(h.screen))
        self.assertTrue(any('sset Master 0%' in c for c in _ssets(h)))
        # External change while running: fresh read gives 98 -> +5 clamps to 100.
        h.execute('__H.alsa_state = 98')
        self.assertEqual(int(test_api(h).Volume.read_volume()), 98, 'read_volume must read ALSA fresh')
        h.advance(0.3)
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 100)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(test_api(h).settings.volume), 100)
        self.assertIn('音量 100%', plain(h.screen))
        self.assertTrue(any('sset Master 100%' in c for c in _ssets(h)))
        # At 100 another UP stays 100 (never 105); at 0 another DOWN stays 0.
        h.advance(0.3); h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 100)
        h.advance(0.3); h.execute('__H.alsa_state = 0'); h.press('VOLUME_DOWN')
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertTrue(all(0 <= int(c.split('sset Master ')[1].split('%')[0]) <= 100 for c in _ssets(h)))
        h.cleanup()

    def test_zero_percent_uses_mpv_zero_floor_and_up_restores_mpv_100(self):
        # Startup with ALSA 0 -> mpv 0 (true silence), settings 0, audible false.
        h = self._boot(settings={'volume': 100}, state=0)
        api = test_api(h)
        self.assertEqual(h.get_prop('volume'), 0, 'Master 0% startup must set mpv 0')
        self.assertEqual(int(api.settings.volume), 0)
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertIn('volume master: ALSA Master=0% (mpv 0%)', _logs(h))
        self.assertFalse(bool(api.Volume.is_audible()))
        self.assertEqual(int(api.Volume.sound_volume()), 100)
        h.press('VOLUME_UP')  # 0 -> 5, mpv back to 100
        self.assertEqual(int(h.H.alsa_state), 5)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(api.settings.volume), 5)
        self.assertTrue(bool(api.Volume.is_audible()))
        self.assertIn('音量 5%', plain(h.screen))
        h.cleanup()
        # 40 -> 0 by -5 steps: mpv stays 100 while Master >0, becomes 0 only at 0%.
        h = self._boot(settings={'volume': 100}, state=40)
        api = test_api(h)
        h.press('VOLUME_DOWN', 7)  # 40 -> 5: still audible, mpv stays 100
        self.assertEqual(int(h.H.alsa_state), 5)
        self.assertEqual(h.get_prop('volume'), 100)
        h.press('VOLUME_DOWN')  # 5 -> 0: digital-zero floor
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(h.get_prop('volume'), 0)
        self.assertEqual(int(api.settings.volume), 0)
        self.assertFalse(bool(api.Volume.is_audible()))
        # Up from 0 -> ALSA 5 and mpv returns to 100; nonzero steps stay 100.
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 5)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(api.settings.volume), 5)
        self.assertTrue(bool(api.Volume.is_audible()))
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 10)
        self.assertEqual(h.get_prop('volume'), 100)
        h.cleanup()

    def test_external_alsa_zero_to_40_sets_is_audible_and_quit_sound_gate(self):
        # is_audible reads ALSA fresh (external 0 -> 40), not the stale mirror.
        h = self._boot(settings={'volume': 100}, state=0)
        api = test_api(h)
        self.assertFalse(bool(api.Volume.is_audible()))
        h.execute('__H.alsa_state = 40')
        self.assertTrue(bool(api.Volume.is_audible()), 'is_audible must read ALSA fresh')
        self.assertEqual(int(api.settings.volume), 0, 'external change does not rewrite the saved mirror by itself')
        h.cleanup()
        # Functional quit gate: started with ALSA 0/settings 0 (would skip),
        # external master 0 -> 40 while running, then quit: quit sound must play.
        h = self.boot(DEFAULT_PLAYLIST,
                      settings={**FAST, 'quit_anim': '1', 'boot_sound': 'both', 'volume': 100},
                      env={'TERN_MPV_BIN': '/usr/bin/mpv', 'TERN_VOLUME_BACKEND': 'alsa'},
                      preload_script=fake_amixer(0))
        api = test_api(h)
        self.assertEqual(int(api.settings.volume), 0)
        self.assertFalse(bool(api.Volume.is_audible()))
        h.execute('__H.alsa_state = 40')
        self.assertTrue(bool(api.Volume.is_audible()), 'is_audible must see the external ALSA change')
        h.press('START'); h.press('DOWN', 5); h.press('A'); h.press('RIGHT'); h.press('A')
        done = []
        for c in h.async_calls:
            argv = ((c.get('args') or {}).get('args') or [])
            if argv and str(argv[-1]).endswith('quit-modern-standard-g1.wav'):
                done.append(argv)
        self.assertEqual(len(done), 1, 'quit sound must play when ALSA is audible after an external change')
        self.assertIn('--volume=60', done[0], 'sound_volume is still 100 (ALSA mode)')
        h.cleanup()

    def test_sleep_fade_sees_mpv_zero_when_alsa_zero(self):
        h = self._boot(settings={'volume': 100, 'listen_only': '1', 'sleep_timer': '2'}, state=0)
        self._play(h)
        api = test_api(h)
        self.assertEqual(h.get_prop('volume'), 0, 'ALSA 0% -> mpv 0 floor before any fade')
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(int(api.settings.volume), 0)
        writes0 = int(h.H.alsa_writes)
        h.advance(60.2)
        self.assertTrue(bool(api.state.sleepWarn), 'fixture: sleep warning should be active')
        self.assertEqual(h.get_prop('volume'), 0, 'fade starts from mpv 0 when ALSA is 0')
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(int(api.settings.volume), 0)
        self.assertEqual(int(h.H.alsa_writes), writes0)
        h.advance(60.3)
        self.assertFalse(bool(api.state.playing))
        self.assertEqual(h.get_prop('volume'), 0, 'sleep fade restores its original mpv 0')
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(int(api.settings.volume), 0)
        self.assertEqual(int(h.H.alsa_writes), writes0)
        h.cleanup()

    def test_external_alsa_changes_between_launches_and_while_running(self):
        # Saved volume was 100, but ES/another process left ALSA at 20: startup
        # takes 20 and a +5 step is 25, not 105.
        h = self._boot(settings={'volume': 100}, state=20)
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'alsa')
        self.assertEqual(int(api.settings.volume), 20)
        self.assertEqual(h.get_prop('volume'), 100)
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 25)
        self.assertEqual(int(api.settings.volume), 25)
        self.assertTrue(any('sset Master 25%' in c for c in _ssets(h)))
        # Running external change is respected immediately by read_volume/keys.
        h.execute('__H.alsa_state = 70')
        self.assertEqual(int(api.Volume.read_volume()), 70)
        h.advance(0.3); h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 75)
        self.assertEqual(int(api.settings.volume), 75)
        h.advance(0.3); h.execute('__H.alsa_state = 3'); h.press('VOLUME_DOWN')
        self.assertEqual(int(h.H.alsa_state), 0, 'external low level + DOWN clamps to 0')
        h.cleanup()
        # A fresh launch with ALSA 20 and saved 100 starts at 20 again.
        h = self._boot(settings={'volume': 100}, state=20)
        self.assertEqual(int(test_api(h).settings.volume), 20)
        self.assertEqual(h.get_prop('volume'), 100)
        h.cleanup()


class TestAlsaMuteChord(_AlsaBase):
    def test_chord_restores_alsa_and_toggles_mpv_mute_only(self):
        h = self._boot(settings={'volume': 100}, state=40)
        self._play(h)
        api = test_api(h)
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertFalse(bool(h.get_prop('mute')))
        h.press('L2')  # first half: ALSA 40 -> 35
        self.assertEqual(int(h.H.alsa_state), 35)
        self.assertEqual(int(api.settings.volume), 35)
        self.assertEqual(h.get_prop('volume'), 100)
        h.advance(0.08)  # inside 200 ms
        h.press('R2')  # chord: restore ALSA 40, toggle mpv mute
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(h.get_prop('volume'), 100, 'mute chord must never change mpv volume')
        self.assertTrue(bool(h.get_prop('mute')))
        self.assertTrue(bool(api.Volume.is_muted()))
        self.assertIsNone(api.Volume.last_chord(), 'chord consumes the first half')
        self.assertIn('mute: on', _logs(h))
        self.assertEqual(h.H.alsa_writes, 2, 'only undo + restore ALSA writes; mute never writes ALSA')
        self.assertEqual([c.split('sset Master ')[1].split('%')[0] for c in _ssets(h)], ['35', '40'])
        self.assertIn('静音', plain(h.volume_screen), 'muted chord shows the mute OSD')
        self.assertEqual(int(api.Volume.read_volume()), 40, 'muted chord restores the ALSA level to 40')
        # Second chord unmutes without changing the restored ALSA level; mute
        # itself adds no ALSA write beyond undo/restore.
        h.advance(0.3)
        h.press('L2'); h.advance(0.08); h.press('R2')
        self.assertFalse(bool(h.get_prop('mute')))
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(h.H.alsa_writes, 4)
        self.assertEqual([c.split('sset Master ')[1].split('%')[0] for c in _ssets(h)], ['35', '40', '35', '40'])
        self.assertIn('mute: off', _logs(h))
        # Single key while muted unmutes first and then steps ALSA (+5).
        h.advance(0.3)
        h.press('L2'); h.advance(0.08); h.press('R2')  # mute on again, ALSA 40
        self.assertTrue(bool(h.get_prop('mute')))
        h.advance(0.3)
        h.press('R2')  # unmute + ALSA 45
        self.assertFalse(bool(h.get_prop('mute')))
        self.assertEqual(int(h.H.alsa_state), 45)
        self.assertEqual(int(api.settings.volume), 45)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(h.H.alsa_writes, 7)
        h.press('B'); h.advance(0.2)
        h.cleanup()

    def test_chord_restore_to_zero_sets_mpv_zero(self):
        h = self._boot(settings={'volume': 100}, state=10)
        h.press('VOLUME_DOWN'); h.press('VOLUME_DOWN')  # same key: 10 -> 5 -> 0
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(h.get_prop('volume'), 0, '10 -> 0 steps reach the mpv-zero floor')
        h.advance(0.3)
        h.press('R2')  # 0 -> 5, mpv 100; first half
        self.assertEqual(int(h.H.alsa_state), 5)
        self.assertEqual(h.get_prop('volume'), 100)
        h.advance(0.08); h.press('L2')  # chord restore to 0: mpv floor 0 again
        self.assertEqual(int(h.H.alsa_state), 0)
        self.assertEqual(h.get_prop('volume'), 0, 'chord restore to ALSA 0 must restore the mpv 0 floor')
        self.assertEqual(int(test_api(h).settings.volume), 0)
        self.assertTrue(bool(h.get_prop('mute')))
        self.assertIn('静音', plain(h.volume_screen))
        h.cleanup()

    def test_chord_restore_write_failure_logs_clears_and_does_not_toggle_mute(self):
        h = self._boot(settings={'volume': 100}, state=40)
        self._play(h)
        api = test_api(h)
        h.press('R2')  # 40 -> 45 (first half)
        self.assertEqual(int(h.H.alsa_state), 45)
        self.assertEqual(h.get_prop('volume'), 100)
        h.execute('__H.alsa_fail = true')
        h.advance(0.08)
        h.execute("__chord_ret = { require('testapi').get().Volume.volume_key('v') }")
        ret = lua_to_py(h.eval('__chord_ret'))
        self.assertEqual(str(ret[0]), 'error')
        self.assertEqual(int(ret[1]), 45)
        self.assertEqual(int(h.H.alsa_state), 45, 'failed restore keeps the first-half level')
        self.assertEqual(int(api.settings.volume), 45)
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertFalse(bool(h.get_prop('mute')), 'failed restore must not toggle mute')
        self.assertIsNone(api.Volume.last_chord(), 'chord is consumed on failure')
        self.assertIn('volume master: ALSA sset Master 40% failed', _logs(h))
        self.assertNotIn('mute: on', _logs(h))
        self.assertNotIn('mute: off', _logs(h))
        self.assertNotIn('静音', plain(h.volume_screen), 'no mute OSD on failed restore')
        # Next normal single key works from the kept level (45 -> 50).
        h.execute('__H.alsa_fail = false')
        h.advance(0.3); h.press('R2')
        self.assertEqual(int(h.H.alsa_state), 50)
        self.assertEqual(h.get_prop('volume'), 100)
        h.cleanup()

    def test_set_muted_only_touches_mpv_mute(self):
        h = self._boot(settings={'volume': 100}, state=40)
        api = test_api(h)
        before = int(h.H.alsa_writes)
        api.Volume.set_muted(True)
        self.assertTrue(bool(h.get_prop('mute')))
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(h.H.alsa_writes), before)
        self.assertFalse(_ssets(h))
        api.Volume.set_muted(False)
        self.assertFalse(bool(h.get_prop('mute')))
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(h.H.alsa_writes), before)
        h.cleanup()


class TestAlsaBackendSelectionAndFallback(_AlsaBase):
    def test_forced_mpv_skips_probe_and_keeps_legacy_mpv_volume(self):
        h = self._boot(settings={'volume': 80}, env={'TERN_VOLUME_BACKEND': 'mpv'}, state=40)
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'mpv')
        self.assertEqual(h.get_prop('volume'), 80)
        self.assertEqual(int(api.settings.volume), 80)
        self.assertEqual(int(api.Volume.sound_volume()), 80)
        self.assertEqual(_popens(h), [], 'forced mpv must not probe ALSA/amixer')
        self.assertEqual(h.H.alsa_writes, 0)
        h.press('VOLUME_UP')
        self.assertEqual(h.get_prop('volume'), 85, 'forced mpv uses the old mpv software step')
        self.assertEqual(int(api.settings.volume), 85)
        self.assertEqual(int(h.H.alsa_state), 40, 'ALSA untouched in mpv fallback')
        self.assertEqual(_popens(h), [])
        self.assertEqual(h.H.alsa_writes, 0)
        self.assertNotIn('ALSA Master=', _logs(h))
        h.cleanup()

    def test_forced_alsa_probe_failure_falls_back_to_mpv(self):
        h = self._boot(settings={'volume': 80}, env={'TERN_VOLUME_BACKEND': 'alsa'},
                       state=40, preload_extra='__H.alsa_read_fail = true')
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'mpv')
        self.assertEqual(h.get_prop('volume'), 80)
        self.assertEqual(int(api.settings.volume), 80)
        self.assertEqual(int(api.Volume.sound_volume()), 80)
        self.assertIn('volume master: ALSA probe failed', _logs(h))
        self.assertTrue(any('sget Master' in c for c in _popens(h)))
        self.assertFalse(_ssets(h))
        h.press('VOLUME_UP')
        self.assertEqual(h.get_prop('volume'), 85)
        self.assertFalse(_ssets(h), 'fallback keys must never write ALSA')
        self.assertEqual(int(h.H.alsa_state), 40)
        h.cleanup()

    def test_auto_probe_success_and_failure(self):
        # Empty TERN_VOLUME_BACKEND means unset/auto in the harness (base default
        # is mpv); a successful probe switches to ALSA.
        h = self._boot(settings={'volume': 100}, env={'TERN_VOLUME_BACKEND': ''}, state=40)
        self.assertEqual(str(test_api(h).Volume.backend()), 'alsa')
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(test_api(h).settings.volume), 40)
        self.assertIn('volume master: ALSA Master=40% (mpv 100%)', _logs(h))
        h.cleanup()
        h = self._boot(settings={'volume': 100}, env={'TERN_VOLUME_BACKEND': ''}, state=40,
                       preload_extra='__H.alsa_read_fail = true')
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'mpv')
        self.assertEqual(h.get_prop('volume'), 100, 'auto fallback keeps saved mpv volume')
        self.assertEqual(int(api.settings.volume), 100)
        self.assertIn('volume master: ALSA probe failed', _logs(h))
        self.assertFalse(_ssets(h))
        h.cleanup()


class TestAlsaFailuresAndReadback(_AlsaBase):
    def test_write_failure_logs_keeps_level_no_false_osd_or_save(self):
        h = self._boot(settings={'volume': 100}, state=40)
        api = test_api(h)
        h.execute('__H.alsa_fail = true')
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 40, 'failed sset leaves the ALSA level at 40')
        self.assertEqual(h.get_prop('volume'), 100, 'mpv stays fixed 100 even on failure')
        self.assertEqual(int(api.settings.volume), 40, 'settings.volume keeps the existing level')
        self.assertEqual(h.H.alsa_writes, 1, 'the sset was attempted')
        self.assertIn('volume master: ALSA sset Master 45% failed', _logs(h))
        self.assertIn('keeping 40%', _logs(h))
        self.assertNotIn('音量 45%', plain(h.screen), 'no false OSD claim on a failed write')
        self.assertNotIn('音量 45%', plain(h.volume_screen))
        h.advance(2.1)
        self.assertIn('volume=100', h.read_home('settings.txt') or '',
                      'a failed write must not schedule/persist a false level')
        # Once the write works again the level advances from the real 40.
        h.execute('__H.alsa_fail = false')
        h.press('VOLUME_UP')
        self.assertEqual(int(h.H.alsa_state), 45)
        self.assertEqual(int(api.settings.volume), 45)
        self.assertIn('音量 45%', plain(h.screen))
        h.cleanup()

    def test_readback_within_one_is_success_and_off_by_two_is_failure(self):
        # ALSA percent rounding may land one away from target: accept, mirror
        # the actual readback, show that readback in the OSD.
        h = self._boot(settings={'volume': 100}, state=40)
        h.execute('__H.alsa_delta = 1')
        h.press('VOLUME_UP')  # target 45 -> actual/readback 46
        self.assertEqual(int(h.H.alsa_state), 46)
        self.assertEqual(int(test_api(h).settings.volume), 46, 'success mirrors the readback')
        self.assertIn('音量 46%', plain(h.screen))
        self.assertNotIn('failed', _logs(h))
        h.cleanup()
        # Off by two fails the readback check and keeps the existing level.
        h = self._boot(settings={'volume': 100}, state=40)
        h.execute('__H.alsa_delta = 2')
        h.press('VOLUME_UP')  # target 45 -> actual 47 (delta 2): failure
        self.assertEqual(int(h.H.alsa_state), 47)
        self.assertEqual(int(test_api(h).settings.volume), 40, 'failed readback keeps existing mirror')
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertIn('volume master: ALSA sset Master 45% failed', _logs(h))
        self.assertIn('readback 47%', _logs(h))
        self.assertNotIn('音量 45%', plain(h.screen))
        h.cleanup()

    def test_amixer_and_card_env_are_shell_quoted(self):
        h = self._boot(settings={'volume': 100}, state=40,
                       env={'TERN_AMIXER': '/opt/my amixer', 'TERN_ALSA_CARD': '1'})
        cmds = _popens(h)
        self.assertTrue(cmds, 'probe should run the env-configured amixer')
        self.assertEqual(cmds[0], "LC_ALL=C '/opt/my amixer' -c 1 sget Master")
        h.press('VOLUME_UP')
        sset = [c for c in _ssets(h)][-1]
        self.assertTrue(sset.startswith("LC_ALL=C '/opt/my amixer' -c 1 sset Master "))
        h.cleanup()
        # Unsafe card text must be quoted as a single argument (no shell split).
        h = self._boot(settings={'volume': 100}, state=40,
                       env={'TERN_ALSA_CARD': '0; touch /tmp/pwned'})
        self.assertEqual(_popens(h)[0], "LC_ALL=C amixer -c '0; touch /tmp/pwned' sget Master")
        h.cleanup()


class TestAlsaSoundAndSleep(_AlsaBase):
    def test_sound_volume_is_100_alsa_and_settings_volume_mpv(self):
        h = self._boot(settings={'volume': 100}, state=40)
        api = test_api(h)
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(int(api.Volume.sound_volume()), 100,
                         'ALSA mode passes 100 so BootSound scale applies once')
        h.cleanup()
        h = self._boot(settings={'volume': 40}, env={'TERN_VOLUME_BACKEND': 'mpv'}, state=80)
        self.assertEqual(int(test_api(h).Volume.sound_volume()), 40,
                         'mpv fallback keeps passing settings.volume')
        h.cleanup()

    def test_boot_sound_uses_60_in_alsa_mode_with_master_40(self):
        st = boot_settings('amber', boot_sound='boot', volume=100)
        h = self.boot(DEFAULT_PLAYLIST, settings=st,
                      env={'TERN_SPLASH_MS': None, 'TERN_MPV_BIN': '/usr/bin/mpv',
                           'TERN_VOLUME_BACKEND': 'alsa'},
                      preload_script=fake_amixer(40))
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'alsa')
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(h.get_prop('volume'), 100)
        calls = []
        for c in h.async_calls:
            argv = ((c.get('args') or {}).get('args') or [])
            if argv and argv[0] == '/usr/bin/mpv':
                calls.append(argv)
        self.assertEqual(len(calls), 1, h.async_calls)
        argv = calls[0]
        self.assertIn('--volume=60', argv,
                      'ALSA mode: sound_volume=100, BootSound 60% once -> 60 (not 24/48)')
        self.assertNotIn('--volume=24', argv)
        self.assertNotIn('--volume=48', argv)
        h.cleanup()

    def test_quit_sound_uses_60_in_alsa_mode_with_master_40(self):
        h = self.boot(DEFAULT_PLAYLIST,
                      settings={**FAST, 'quit_anim': '1', 'boot_sound': 'both', 'volume': 100},
                      env={'TERN_MPV_BIN': '/usr/bin/mpv', 'TERN_VOLUME_BACKEND': 'alsa'},
                      preload_script=fake_amixer(40))
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'alsa')
        self.assertEqual(int(api.settings.volume), 40)
        # Same quit-dialog navigation as test_uiux21_boot.confirm_quit.
        h.press('START'); h.press('DOWN', 5); h.press('A'); h.press('RIGHT'); h.press('A')
        calls = []
        for c in h.async_calls:
            argv = ((c.get('args') or {}).get('args') or [])
            if argv and str(argv[-1]).endswith('quit-modern-standard-g1.wav'):
                calls.append(argv)
        self.assertEqual(len(calls), 1, h.async_calls)
        self.assertIn('--volume=60', calls[0],
                      'ALSA mode quit sound: sound_volume=100 -> BootSound 60 once')
        self.assertNotIn('--volume=24', calls[0])
        self.assertNotIn('--volume=48', calls[0])
        h.cleanup()

    def test_sleep_fade_stays_on_mpv_and_leaves_alsa_settings_unchanged(self):
        # Listen-only sleep fade is an mpv-only fade; in ALSA mode mpv starts at
        # 100 and is restored to 100, while ALSA Master and settings.volume stay
        # at 40 and no ALSA sset happens.
        h = self._boot(settings={'volume': 100, 'listen_only': '1', 'sleep_timer': '2'},
                       state=40)
        self._play(h)  # A -> playback; sleep timer armed for 2 min
        api = test_api(h)
        self.assertEqual(str(api.Volume.backend()), 'alsa')
        self.assertEqual(h.get_prop('volume'), 100)
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        writes0 = int(h.H.alsa_writes)
        # One minute in: sleep warning triggers the listen-only fade from mpv 100.
        h.advance(60.2)
        self.assertTrue(bool(api.state.sleepWarn), 'fixture: sleep warning should be active')
        self.assertEqual(h.get_prop('volume'), 90, 'fade step 1 moves mpv volume 100 -> 90')
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(int(h.H.alsa_writes), writes0, 'sleep fade must not write ALSA')
        h.advance(6.1)
        self.assertEqual(h.get_prop('volume'), 80, 'fade step 2 moves mpv 90 -> 80')
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        h.advance(54.2)  # to ~120.5 s: sleep timer fires, fade restored
        self.assertFalse(bool(api.state.playing), 'sleep timer should have stopped playback')
        self.assertEqual(h.get_prop('volume'), 100, 'sleep fade restores mpv to 100')
        self.assertEqual(int(h.H.alsa_state), 40)
        self.assertEqual(int(api.settings.volume), 40)
        self.assertEqual(int(h.H.alsa_writes), writes0, 'sleep fade never touches ALSA')
        self.assertEqual(int(api.Volume.sound_volume()), 100)
        h.cleanup()


class TestVolumeAlsaStatic(unittest.TestCase):
    def test_static_wiring_and_spdx(self):
        vol = (SRC / 'volume.lua').read_text(encoding='utf-8')
        tv = (SRC / 'tv.lua').read_text(encoding='utf-8')
        boot = (SRC / 'bootanim.lua').read_text(encoding='utf-8')
        quit_ = (SRC / 'quit.lua').read_text(encoding='utf-8')
        harness = (HERE / 'lua_harness.py').read_text(encoding='utf-8')
        test_src = Path(__file__).read_text(encoding='utf-8')
        self.assertTrue(vol.startswith('-- SPDX-License-Identifier: GPL-3.0-or-later'))
        self.assertTrue(test_src.startswith('# SPDX-License-Identifier: GPL-3.0-or-later'))
        self.assertEqual(len(tv.splitlines()), 2400, 'tv.lua must stay <= 2400 lines')
        self.assertIn('Volume.apply_startup()', tv)
        self.assertNotIn('mp.set_property_number("volume", settings.volume)', tv)
        self.assertIn('TERN_VOLUME_BACKEND', vol)
        self.assertIn('TERN_ALSA_CARD', vol)
        self.assertIn('TERN_AMIXER', vol)
        self.assertIn('function api.apply_startup()', vol)
        self.assertIn('function api.sound_volume()', vol)
        self.assertIn('function api.is_audible()', vol)
        self.assertIn('sync_mpv_floor', vol)
        self.assertIn('LC_ALL=C ', vol)
        self.assertIn('sget Master', vol)
        self.assertIn('sset Master', vol)
        self.assertIn('math.abs(got - target) <= 1', vol)
        self.assertIn('volume master: ALSA Master=', vol)
        self.assertIn('ALSA probe failed', vol)
        # Boot/quit sounds must call the helper, not settings.volume directly.
        self.assertIn('volume = sound_volume()', boot)
        self.assertIn('volume = sound_volume()', quit_)
        self.assertNotIn('volume = tonumber(settings.volume) or 0, log = log, detach = false', boot)
        self.assertNotIn('volume = tonumber(settings.volume) or 0, log = log, detach = false', quit_)
        self.assertIn('local function sound_volume()', boot)
        self.assertIn('local function sound_volume()', quit_)
        self.assertIn('local function sound_audible()', boot)
        self.assertIn('local function sound_audible()', quit_)
        self.assertIn('sound_audible()', boot)
        self.assertIn('sound_audible()', quit_)
        self.assertIn("type(v.is_audible) == 'function'", boot)
        self.assertIn("type(v.is_audible) == 'function'", quit_)
        # BootSound itself stays at its 60% clip scale; volume is passed as 100.
        self.assertIn('math.floor(volume * 0.6 + 0.5)', (SRC / 'bootsound.lua').read_text(encoding='utf-8'))
        # Harness default forces mpv before per-test env overrides.
        self.assertIn('"TERN_VOLUME_BACKEND": "mpv"', harness)
        idx = harness.index('"TERN_VOLUME_BACKEND": "mpv"')
        self.assertLess(idx, harness.index('if env:', idx), 'default must precede env override loop')
        self.assertNotIn('TERN_VOLUME_BACKEND', (SRC / 'tv.lua').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
