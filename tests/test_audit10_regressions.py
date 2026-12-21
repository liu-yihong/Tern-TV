# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-10 X1 / X2 / X4 regressions.

X1 (device-check double-tap) - radio START is a simple press-only q binding:
     one press = previous station after a 0.35 s timer; two quick presses (inside
     the window) = radio screen-off; TV/list/dark/pending/peek/sleep-warn act
     immediately per press; stale-timer and watchSeq guards are covered.
X2 - Ogg title + artist compose to "Artist - Title" (ICY still wins; junk or
     invalid components are filtered; artist-only waits); invalid UTF-8 logs
     once per station; media-title fallback unchanged.
X4 - wake texts mention 任意键亮屏 and fit the widened 780 px warning box;
     radio info card has the mute-chord 4th row (sleep row moves below); modern
     hint text starts at x=20 with width 984 and all TV 7 / radio 6-7 items fit.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_audit10_regressions -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SRC = PROJECT / 'src'
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit3_power import PowerTestCase  # noqa: E402
from test_radio_mode_ui import (  # noqa: E402
    ACCEPTANCE, ACCEPT_STATION, MULTI_RADIO, RADIO_SOURCE, SINGLE_RADIO, WAITING,
    boot_radio, boot_tv, compact, footer_pairs, play, set_meta, stats_box_height,
)

RADIO_WARN = '熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止'
LISTEN_WARN = '只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止'
CHIP = 'START 上一台 · 双击熄屏'
CHORD = 'L2+R2 同按 静音'


def _char_call(raw):
    return 'string.char(' + ','.join(str(b) for b in raw) + ')'


def _texts(h):
    return plain(h.screen)


class _RadioBase(PowerTestCase):
    def _radio(self, playlist=ACCEPTANCE, source=RADIO_SOURCE, theme='modern', settings=None):
        bl, env = self.backlight('204\n')
        return boot_radio(self, theme, playlist=playlist, source_name=source,
                          settings=settings or {}, env=env), bl

    def _zap2(self, h):
        h.press('DOWN'); h.advance(0.5); h.finish_load(); h.advance(0.2)

    def _state(self, h):
        return lua_to_py(h.eval('''(function()
            local s = require('testapi').get().state
            local sh = s.startHold
            return { playing = s.playing and true or false, radioMode = s.radioMode and true or false,
                radioDark = s.radioDark and true or false, listenPending = s.listenPending and true or false,
                listenDark = s.listenDark and true or false, listenPeek = s.listenPeek and true or false,
                sleepWarn = s.sleepWarn and true or false, paused = s.paused and true or false,
                menu = s.menu ~= nil, tapPending = sh ~= nil and true or false,
                tapTimer = sh ~= nil and sh.timer ~= nil and not sh.timer.cancelled and true or false,
                listenSeq = tonumber(s.listenSeq) or 0, watchSeq = tonumber(s.watchSeq) or 0,
                key = s.playRow and tostring(s.playRow.key) or nil }
        end)()'''))

    def _key(self, h):
        return str(h.eval("require('testapi').get().state.playRow and require('testapi').get().state.playRow.key or ''"))


class TestAudit10X1BindingAndImmediatePaths(_RadioBase):
    def test_simple_q_binding_all_keys_intact_and_no_complex_machinery(self):
        src = (SRC / 'tv.lua').read_text(encoding='utf-8')
        self.assertEqual(len(src.splitlines()), 2400, 'tv.lua must stay exactly 2400 lines')
        self.assertEqual(src.count('"tern_q"'), 1, 'exactly one q binding name')
        self.assertEqual(src.count('mp.add_forced_key_binding("q"'), 1, 'one q registration')
        self.assertNotIn('{ complex = true }', src, 'X1 redesign: q is a simple press-only binding')
        self.assertIn('function() Power.start_key_event({ event = "press" }, key_handler) end', src)
        self.assertEqual(src.count('mp.add_forced_key_binding(k, "tern_" .. k'), 1, 'simple loop binds non-q keys')
        power = (SRC / 'power.lua').read_text(encoding='utf-8')
        self.assertIn('mp.add_timeout(0.35, function()', power)
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        keys = [str(k) for k in lua_to_py(h.eval("require('config').ALL_KEYS"))]
        self.assertIn('q', keys)
        for k in keys:
            self.assertTrue(bool(h.eval('__H.bindings[%r] ~= nil' % k)), 'key %r has no binding' % k)
        self.assertFalse(bool(h.eval('__H.bindings["q"].complex == true')), 'q must be a simple binding')
        self.assertFalse(bool(h.eval('__H.bindings["x"].complex == true')))
        self.assertTrue(bool(h.eval('type(__H.bindings["q"].fn) == "function"')))
        self.assertEqual(str(h.eval('__H.binding_by_name["tern_q"]')), 'q')
        names = [str(n) for n in lua_to_py(h.eval('(function() local n={} for k in pairs(__H.binding_by_name) do n[#n+1]=k end table.sort(n); return n end)()'))]
        self.assertEqual(len(names), len(keys), 'one binding per Config.ALL_KEYS entry: %r' % (names,))
        self.assertEqual(names.count('tern_q'), 1)
        h.cleanup()

    def test_tv_and_list_start_are_immediate_single_presses(self):
        h = boot_tv(self, 'modern')
        play(h)
        first = self._key(h)
        self._zap2(h)
        second = self._key(h)
        self.assertNotEqual(first, second)
        self.assertIn('START 上一台', _texts(h))
        self.assertNotIn('双击熄屏', _texts(h), 'TV chip must remain the exact old START 上一台')
        h.press('START')
        self.assertEqual(self._key(h), first, 'TV START acts immediately on the press (no 0.35 s timer)')
        s = self._state(h)
        self.assertFalse(s['tapPending'] or s['radioDark'] or s['listenPending'], s)
        h.advance(0.5)
        self.assertEqual(self._key(h), first, 'TV press must not fire a second/radio action later')
        h.finish_load(); h.advance(0.2)
        # Second TV press is also immediate (a previous toggle, never screen-off).
        h.press('START')
        self.assertEqual(self._key(h), second, 'second TV press toggles previous immediately')
        self.assertFalse(self._state(h)['tapPending'] or self._state(h)['radioDark'])
        self.assertNotIn(RADIO_WARN, _texts(h))
        h.cleanup()
        # List: q opens the menu on the press, not after a timer.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press('START')
        self.assertTrue(bool(h.eval("require('testapi').get().state.menu ~= nil")), 'list q menu must open on press')
        self.assertFalse(self._state(h)['tapPending'])
        h.advance(0.5)
        self.assertTrue(bool(h.eval("require('testapi').get().state.menu ~= nil")))
        h.cleanup()

    def test_radio_no_previous_chip_single_tap_toast_and_double_tap_screen_off(self):
        h, bl = self._radio(playlist=SINGLE_RADIO, source='radio-single.m3u')
        play(h)
        self.assertTrue(bool(h.eval("require('testapi').get().state.prevPlay == nil")), 'fixture: no previous station')
        self.assertIn(CHIP, _texts(h), 'radio chip must be visible even with no previous station')
        cur = self._key(h)
        h.press('START')
        s = self._state(h)
        self.assertTrue(s['tapPending'], 'first radio press arms the 0.35 s single-tap timer')
        self.assertEqual(self._key(h), cur, 'single tap must not act before the timer')
        self.assertFalse(s['radioDark'] or s['listenPending'] or s['listenDark'], s)
        h.advance(0.2)
        self.assertEqual(self._key(h), cur); self.assertTrue(self._state(h)['tapPending'])
        h.advance(0.2)  # total 0.4 s > 0.35 s: the single tap fires and there is no previous station
        self.assertEqual(self._key(h), cur)
        self.assertIn('没有上一台', _texts(h))
        s = self._state(h)
        self.assertFalse(s['tapPending'] or s['radioDark'] or s['listenPending'], s)
        self.assertEqual(self.bright(bl), '204')
        self.assertNotIn(RADIO_WARN, _texts(h))
        h.advance(0.4)
        self.assertFalse(self._state(h)['radioDark'], 'a single tap must not arm screen-off later')
        # Two presses inside 0.35 s: screen-off warning, no previous/toast action.
        h.press('START'); h.advance(0.1); h.press('START')
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertFalse(s['tapPending'], 'second press cancels the single-tap timer')
        self.assertEqual(self._key(h), cur)
        self.assertIn(RADIO_WARN, _texts(h))
        self.assertIn(CHIP, _texts(h))
        self.assertEqual(self.bright(bl), '204')
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_single_tap_timer_and_double_tap_window(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        h.press('START')
        self.assertTrue(self._state(h)['tapPending'])
        h.advance(0.2)
        self.assertEqual(self._key(h), cur, 'single tap must not switch before the 0.35 s timer')
        self.assertTrue(self._state(h)['tapPending']); self.assertFalse(self._state(h)['radioDark'])
        h.press('START')  # second press inside the window -> screen-off directly
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertFalse(s['tapPending'])
        self.assertEqual(self._key(h), cur, 'double-tap must not switch to previous')
        self.assertEqual(self.bright(bl), '204')
        self.assertIn(RADIO_WARN, _texts(h))
        h.press('B'); h.advance(0.2); h.cleanup()
        # 0.34 s + second press is still inside the window -> screen-off.
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u'); play(h); self._zap2(h)
        cur = self._key(h)
        h.press('START'); h.advance(0.34); h.press('START')
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertEqual(self._key(h), cur)
        h.press('B'); h.advance(0.2); h.cleanup()
        # 0.4 s without a second press: the timer fired -> previous station.
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u'); play(h); self._zap2(h)
        cur = self._key(h)
        h.press('START'); h.advance(0.2)
        self.assertEqual(self._key(h), cur)
        h.advance(0.2)  # total 0.4 > 0.35 -> single tap fires
        self.assertNotEqual(self._key(h), cur, 'single tap must switch to previous after 0.35 s')
        h.finish_load(); h.advance(0.2)
        s = self._state(h)
        self.assertFalse(s['radioDark'] or s['listenPending'] or s['tapPending'], s)
        self.assertEqual(self.bright(bl), '204')
        prev = self._key(h)
        h.press('START'); h.advance(0.4); h.finish_load(); h.advance(0.2)
        self.assertEqual(self._key(h), cur, 'a press after the timer is a new single-tap cycle')
        self.assertFalse(self._state(h)['radioDark'])
        h.cleanup()

    def test_press_after_timer_is_new_cycle_not_a_double_tap(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        h.press('START'); h.advance(0.4); h.finish_load(); h.advance(0.2)
        prev = self._key(h)
        self.assertNotEqual(prev, cur, 'fixture: single tap moved to previous')
        h.press('START'); h.press('START')  # fresh cycle after the timer fired
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertEqual(self._key(h), prev, 'the new cycle double-tap must not switch again')
        h.press('B'); h.advance(0.2); h.cleanup()

    def test_radio_paused_single_tap_previous_and_double_tap_screen_off(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        h.press('A'); self.assertTrue(self._state(h)['paused'])
        h.press('START'); h.advance(0.4); h.finish_load(); h.advance(0.2)
        self.assertNotEqual(self._key(h), cur, 'paused radio single tap still goes to previous')
        self.assertFalse(self._state(h)['radioDark'] or self._state(h)['paused'])
        h.press('A'); self.assertTrue(self._state(h)['paused'])
        cur = self._key(h)
        h.press('START'); h.press('START')
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertTrue(s['paused'], 'double-tap screen-off must preserve pause')
        self.assertEqual(self._key(h), cur)
        self.assertIn(RADIO_WARN, _texts(h))
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_listen_only_start_is_immediate_previous_and_dark_wake_unchanged(self):
        # AUDIT-11 Y3: START in radio+listen-only is immediate 上一台 (TV-like);
        # the dark first press is still any-key wake only; peek START switches,
        # stays in the listen-only peek (no radioDark/screen-off, no 0.35 s timer).
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u', settings={'listen_only': '1'})
        play(h)  # 电台一, listen-only warning pending
        h.press('DOWN'); h.advance(0.5); h.finish_load(); h.advance(0.2)  # 电台二, prevPlay=电台一
        second = self._key(h)
        self.assertEqual(second, '电台二')
        s = self._state(h)
        self.assertTrue(s['listenPending']); self.assertFalse(s['radioDark'])
        h.press('START'); h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._state(h)
        self.assertEqual(self._key(h), '电台一', 'Y3: listen-only pending START = previous immediately')
        self.assertFalse(s['tapPending'], 'listen-only START must be immediate, not a deferred double-tap press')
        self.assertTrue(s['listenPending']); self.assertFalse(s['radioDark'])
        self.assertEqual(self.bright(bl), '204')
        self.assertIn(LISTEN_WARN, _texts(h)); self.assertNotIn(RADIO_WARN, _texts(h))
        h.advance(3.1)  # warning started at play -> dark
        s = self._state(h)
        self.assertTrue(s['listenDark']); self.assertFalse(s['radioDark'])
        self.assertEqual(self.bright(bl), '0')
        # Dark: first START only wakes the look; up is not a deferred previous tap.
        h.press('START')
        s = self._state(h)
        self.assertTrue(s['listenPeek'] and not s['listenDark']); self.assertFalse(s['tapPending'])
        self.assertEqual(self.bright(bl), '61')
        self.assertEqual(self._key(h), '电台一', 'dark first press must not also switch station')
        h.advance(0.4)
        self.assertTrue(self._state(h)['listenPeek'])
        self.assertEqual(self._key(h), '电台一')
        # Peek: START = immediate previous; listen-only peek stays, no warning/radioDark.
        h.press('START'); h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._state(h)
        self.assertEqual(self._key(h), second, 'Y3: START during listen-only peek = previous immediately')
        self.assertTrue(s['listenPeek'] and not s['listenDark'], 'listen-only peek persists after START')
        self.assertFalse(s['tapPending']); self.assertFalse(s['radioDark'])
        self.assertEqual(self.bright(bl), '61')
        self.assertNotIn(RADIO_WARN, _texts(h))
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_start_during_sleep_warning_extends_immediately_without_timer(self):
        h, bl = self._radio(settings={'sleep_timer': '2'})
        play(h)
        h.advance(60.1)
        s = self._state(h)
        self.assertTrue(s['sleepWarn'], 'fixture: sleep warning should be active at one minute left')
        cur = self._key(h)
        deadline = h.eval("require('testapi').get().state.sleepDeadline")
        h.press('START')
        s = self._state(h)
        self.assertFalse(s['tapPending'], 'sleepWarn START must extend immediately, not arm a 0.35 s timer')
        self.assertTrue(s['playing'], s)
        self.assertFalse(s['radioDark'] or s['listenPending'], 'sleepWarn START is not radio screen-off')
        self.assertEqual(self._key(h), cur)
        self.assertGreater(float(h.eval("require('testapi').get().state.sleepDeadline")), float(deadline),
                           'sleepWarn START press must extend the deadline immediately')
        self.assertFalse(s['sleepWarn'], 'extension re-arms the timer and clears the warning immediately')
        h.advance(0.5)
        self.assertFalse(self._state(h)['tapPending'] or self._state(h)['radioDark'] or self._state(h)['listenPending'])
        self.assertNotIn(RADIO_WARN, _texts(h))
        self.assertEqual(self._key(h), cur)
        self.assertTrue(self._state(h)['playing'])
        self.assertEqual(self.bright(bl), '204')
        h.press('B'); h.advance(0.2)
        h.cleanup()

    def test_single_press_via_key_event_and_nil_fallback_uses_same_timer(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        h.key_event('START', 'press')  # simple binding: one callback invocation = one press
        self.assertTrue(self._state(h)['tapPending'])
        h.advance(0.4); h.finish_load(); h.advance(0.2)
        self.assertNotEqual(self._key(h), cur, 'press event -> delayed single tap = previous')
        self.assertFalse(self._state(h)['radioDark'])
        h.eval("require('testapi').get().Power.start_key_event(nil)")
        self.assertTrue(self._state(h)['tapPending'])
        h.advance(0.4); h.finish_load(); h.advance(0.2)
        self.assertEqual(self._key(h), cur, 'nil fallback -> same double-tap state machine')
        self.assertFalse(self._state(h)['radioDark'])
        # TV nil fallback stays immediate.
        t = boot_tv(self, 'modern'); play(t); first = self._key(t); self._zap2(t); second = self._key(t)
        t.eval("require('testapi').get().Power.start_key_event(nil)")
        self.assertEqual(self._key(t), first, 'TV nil fallback must still switch immediately')
        self.assertFalse(self._state(t)['radioDark'] or self._state(t)['tapPending'])
        t.cleanup(); h.cleanup()


class TestAudit10X1RadioStates(_RadioBase):
    def _start_dark(self, h):
        h.press('START'); h.press('START'); h.advance(3.1)
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenDark'] and not s['listenPending'], s)
        return s

    def test_dark_press_wakes_immediately_and_starts_no_tap_timer(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        self._start_dark(h)
        self.assertEqual(self.bright(bl), '0')
        h.press('START')
        s = self._state(h)
        self.assertTrue(s['listenPeek'] and not s['listenDark'] and s['radioDark'], s)
        self.assertFalse(s['tapPending'], 'dark wake must not arm a delayed tap')
        self.assertEqual(self.bright(bl), '61')
        h.advance(0.4)
        s = self._state(h)
        self.assertTrue(s['listenPeek'] and not s['listenDark'], s)
        self.assertEqual(self._key(h), cur, 'dark wake must not switch to previous later')
        self.assertEqual(self.bright(bl), '61')
        self.assertNotIn(RADIO_WARN, _texts(h))
        h.advance(4.8)
        self.assertTrue(self._state(h)['listenDark'])
        self.assertEqual(self.bright(bl), '0')
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_pending_and_peek_presses_are_immediate_consumed_without_previous(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        cur = self._key(h)
        h.press('START'); h.press('START')
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertFalse(s['tapPending'])
        seq = s['listenSeq']
        # Pending: each press is immediate; radio_screen_off is a no-op, no timer/seq restart.
        h.press('START'); h.press('START'); h.advance(0.1)
        s = self._state(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertEqual(s['listenSeq'], seq, 'pending presses must not restart the warning')
        self.assertFalse(s['tapPending'])
        self.assertEqual(self._key(h), cur)
        self.assertEqual(self.bright(bl), '204')
        h.advance(3.0)  # warning started at the double-tap -> dark now
        s = self._state(h)
        self.assertTrue(s['listenDark'] and s['radioDark'] and not s['listenPending'], s)
        self.assertEqual(self.bright(bl), '0')
        # Peek: one press re-darks immediately via radio_screen_off (not a previous tap/timer).
        h.press('RIGHT'); self.assertEqual(self.bright(bl), '61')
        self.assertTrue(self._state(h)['listenPeek'])
        h.press('START')
        s = self._state(h)
        self.assertTrue(s['listenDark'] and not s['listenPeek'] and s['radioDark'], s)
        self.assertFalse(s['tapPending'])
        self.assertEqual(self.bright(bl), '0')
        self.assertEqual(self._key(h), cur, 'peek press must not switch to previous')
        self.assertNotIn(RADIO_WARN, _texts(h))
        h.press('RIGHT'); self.assertEqual(self.bright(bl), '61')
        h.press('START')
        self.assertTrue(self._state(h)['listenDark'])
        self.assertEqual(self._key(h), cur)
        self.assertEqual(self.bright(bl), '0')
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_stale_tap_timer_discarded_after_B_and_terminal_failure(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h); self._zap2(h)
        h.press('START'); h.advance(0.1)
        self.assertTrue(self._state(h)['tapPending'])
        h.press('B'); h.advance(0.5)  # stop before the 0.35 s timer would fire
        s = self._state(h)
        self.assertFalse(s['playing'])
        self.assertFalse(s['radioDark'] or s['listenPending'] or s['tapPending'], s)
        self.assertFalse(s['menu'], 'a stale tap timer must not open the START menu on the list')
        self.assertNotIn(RADIO_WARN, _texts(h))
        self.assertEqual(self.bright(bl), '204')
        # A fresh session can still use double-tap normally.
        h.press('A'); h.finish_load(); h.advance(0.2)
        h.press('START'); h.advance(0.1); h.press('START')
        self.assertTrue(self._state(h)['radioDark'] and self._state(h)['listenPending'])
        h.press('B'); h.advance(0.2); h.cleanup()
        # Terminal error between press and timer: the stale timer is discarded.
        h, bl = self._radio(playlist=SINGLE_RADIO, source='radio-single.m3u')
        play(h)
        h.press('START'); h.advance(0.1)
        h.emit_end_file('error'); h.advance(0.1)
        self.assertFalse(self._state(h)['playing'], 'fixture: terminal error must fail to the list')
        h.advance(0.4)  # past the original 0.35 s due time
        s = self._state(h)
        self.assertFalse(s['radioDark'] or s['listenPending'] or s['tapPending'], s)
        self.assertFalse(s['menu'], 'stale tap timer must not open the START menu after failure')
        self.assertNotIn(RADIO_WARN, _texts(h))
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_chip_obeys_help_toggle_and_tv_chip_is_unchanged(self):
        h, bl = self._radio(playlist=MULTI_RADIO, source='radio-multi.m3u')
        play(h)
        self.assertIn(CHIP, _texts(h))
        h.press('SELECT')  # hints+info
        self.assertIn(CHIP, _texts(h))
        self.assertIn(CHORD, _texts(h))
        h.press('SELECT')  # hide hints+info
        self.assertNotIn(CHIP, _texts(h), 'radio chip is gated by the hint visibility toggle')
        self.assertNotIn(CHORD, _texts(h))
        h.press('SELECT')  # cycle again: hints only
        self.assertIn(CHIP, _texts(h))
        h.cleanup()
        t = boot_tv(self, 'modern'); play(t); self._zap2(t)
        self.assertIn('START 上一台', _texts(t))
        self.assertNotIn('双击熄屏', _texts(t), 'TV chip stays the exact old START 上一台')
        self.assertNotIn('长按熄屏', _texts(t), 'no long-press wording remains after the device-check redesign')
        t.cleanup()


class TestAudit10X2OggMetadata(AuditTestCase):
    def _radio(self, theme='modern'):
        h = boot_radio(self, theme)
        play(h)
        return h

    def _show(self, h, meta):
        set_meta(h, meta)
        return _texts(h)

    def test_title_and_artist_compose_in_modern_and_retro(self):
        for theme in ('modern', 'amber'):
            with self.subTest(theme=theme):
                h = self._radio(theme)
                text = self._show(h, {'title': 'Clocks', 'ARTIST': 'Coldplay'})
                self.assertIn('Coldplay - Clocks', text, '%s: Ogg artist+title must compose' % theme)
                self.assertNotIn(WAITING, text)
                h.cleanup()

    def test_mixed_case_keys_and_existing_dash_not_double_prefixed(self):
        h = self._radio()
        text = self._show(h, {'Title': 'Clocks', 'Artist': 'Coldplay'})
        self.assertIn('Coldplay - Clocks', text, 'mixed-case metadata keys must be read')
        text = self._show(h, {'title': 'Coldplay - Clocks', 'artist': 'Coldplay'})
        self.assertIn('Coldplay - Clocks', text)
        self.assertNotIn('Coldplay - Coldplay', text, 'title already has Artist - Title: do not double-prefix')
        self.assertEqual(text.count('Coldplay - Clocks'), 1, 'one composed title line only')
        text = self._show(h, {'title': 'Daft Punk - One More Time', 'artist': 'Daft Punk'})
        self.assertIn('Daft Punk - One More Time', text)
        self.assertNotIn('Daft Punk - Daft Punk', text)
        h.cleanup()

    def test_valid_icy_wins_and_invalid_or_junk_icy_falls_through(self):
        h = self._radio()
        text = self._show(h, {'icy-title': 'Icy Song', 'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Icy Song', text, 'valid ICY without " - " still wins')
        self.assertNotIn('Coldplay - Clocks', text)
        text = self._show(h, {'streamtitle': 'Stream Song', 'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Stream Song', text, 'valid streamtitle wins over title+artist')
        text = self._show(h, {'icy-title': 'Unknown', 'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Coldplay - Clocks', text, 'junk icy-title must fall through to title+artist')
        self.assertNotIn('Unknown', text)
        text = self._show(h, {'icy-title': 'http://example.test/x', 'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Coldplay - Clocks', text, 'URL icy-title must fall through')
        self.assertNotIn('http://example.test/x', text)
        text = self._show(h, {'icy-title': 'Unknown', 'streamtitle': 'Stream - Song', 'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Stream - Song', text, 'junk icy-title tries streamtitle next')
        self.assertNotIn('Coldplay - Clocks', text)
        h.cleanup()

    def test_artist_only_waits_and_invalid_artist_falls_back_to_title(self):
        h = self._radio()
        text = self._show(h, {'artist': 'Coldplay'})
        self.assertIn(WAITING, text, 'artist-only is not a now-playing title')
        self.assertNotIn('Coldplay', text)
        text = self._show(h, {'title': '', 'artist': 'Coldplay'})
        self.assertIn(WAITING, text)
        # Junk/invalid artists must never be prepended; the valid title alone is shown.
        for junk in ('Unknown', 'play.mp3', 'http://x/y', ACCEPT_STATION):
            with self.subTest(artist=junk):
                text = self._show(h, {'title': 'Clocks', 'artist': junk})
                self.assertIn('Clocks', text, 'valid title should fall back when artist is junk %r' % junk)
                self.assertNotIn(junk + ' - Clocks', text, 'junk artist %r leaked into the title' % junk)
                self.assertNotIn(' - Clocks', text)
                if junk != ACCEPT_STATION:
                    self.assertNotIn(junk, text, 'junk artist %r leaked into the title' % junk)
        # Junk title: even a valid artist cannot make a title; no composition at all.
        for junk in ('play.mp3', 'Unknown', 'http://x/y', ACCEPT_STATION):
            with self.subTest(title=junk):
                text = self._show(h, {'title': junk, 'artist': 'Coldplay'})
                self.assertIn(WAITING, text, 'junk title %r must wait' % junk)
                self.assertNotIn('Coldplay - ' + junk, text)
        h.cleanup()

    def test_media_title_fallback_unchanged_when_metadata_has_no_usable_title(self):
        h = self._radio()
        h.set_prop('media-title', 'Fallback Artist - Fallback Song')
        self.assertIn('Fallback Artist - Fallback Song', self._show(h, {}))
        self.assertIn('Fallback Artist - Fallback Song', self._show(h, {'artist': 'Coldplay'}))
        # A usable metadata title still beats the media-title fallback.
        text = self._show(h, {'title': 'Clocks', 'artist': 'Coldplay'})
        self.assertIn('Coldplay - Clocks', text)
        self.assertNotIn('Fallback Artist', text)
        h.cleanup()

    def test_invalid_utf8_title_and_artist_guarded_and_logged_once_per_station(self):
        bad = _char_call(b'\xd6\xd0\xce\xc4')
        # invalid title + valid artist -> waiting, one log line.
        h = self._radio()
        h.execute("mp.set_property('metadata', {['title']='T'..%s, ['artist']='Coldplay'})" % bad)
        h.advance(1.05)
        text = _texts(h)
        self.assertIn(WAITING, text, 'invalid-title metadata must wait')
        self.assertNotIn('Coldplay - ', text)
        self.assertEqual(h.logs.count('radio metadata: invalid UTF-8 ignored for station'), 1,
                         'invalid UTF-8 must log once per station')
        # A later invalid artist in the same station must not add a second log line.
        h.execute("mp.set_property('metadata', {['title']='Clocks', ['artist']='C'..%s})" % bad)
        h.advance(1.05)
        self.assertIn('Clocks', _texts(h), 'invalid artist falls back to the valid title alone')
        self.assertEqual(h.logs.count('radio metadata: invalid UTF-8 ignored for station'), 1,
                         'invalid UTF-8 log stays once per station')
        h.cleanup()
        # invalid artist + valid title in a fresh station -> title alone + one log.
        h = self._radio()
        h.execute("mp.set_property('metadata', {['title']='Clocks', ['artist']=%s})" % bad)
        h.advance(1.05)
        text = _texts(h)
        self.assertIn('Clocks', text)
        self.assertNotIn(' - Clocks', text)
        self.assertEqual(h.logs.count('radio metadata: invalid UTF-8 ignored for station'), 1)
        h.cleanup()

    def test_invalid_icy_falls_through_to_valid_title_artist_and_logs_once(self):
        bad = _char_call(b'\xd6\xd0\xce\xc4')
        h = self._radio()
        h.execute("mp.set_property('metadata', {['icy-title']='I'..%s, ['title']='Clocks', ['artist']='Coldplay'})" % bad)
        h.advance(1.05)
        text = _texts(h)
        self.assertIn('Coldplay - Clocks', text, 'invalid UTF-8 ICY must fall through to title+artist')
        self.assertEqual(h.logs.count('radio metadata: invalid UTF-8 ignored for station'), 1)
        h.cleanup()

    def test_artists_with_symbols_and_dotted_titles_compose_correctly(self):
        h = self._radio()
        for artist, title, expected in (
            ('Simon & Garfunkel', 'The Boxer', 'Simon & Garfunkel - The Boxer'),
            ('AC/DC', 'Back in Black', 'AC/DC - Back in Black'),
            ('Earth, Wind & Fire', 'September', 'Earth, Wind & Fire - September'),
            ('Chopin', 'Nocturne Op.9 No.2', 'Chopin - Nocturne Op.9 No.2'),
            ('Pixies', 'Where Is My Mind?', 'Pixies - Where Is My Mind?'),
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, self._show(h, {'title': title, 'artist': artist}))
        h.cleanup()


class TestAudit10X4Polish(_RadioBase):
    def test_wake_texts_fit_widened_warning_box_modern_and_retro(self):
        for theme in ('modern', 'amber'):
            for mode in ('radio', 'listen'):
                with self.subTest(theme=theme, mode=mode):
                    settings = {'listen_only': '1'} if mode == 'listen' else None
                    h, bl = self._radio(theme=theme, settings=settings)
                    play(h)
                    if mode == 'radio':
                        h.press('START'); h.press('START')
                    expected = LISTEN_WARN if mode == 'listen' else RADIO_WARN
                    other = RADIO_WARN if mode == 'listen' else LISTEN_WARN
                    text = _texts(h)
                    self.assertIn(expected, text)
                    self.assertNotIn(other, text)
                    shapes = [s for s in ass_items(h.screen) if s.get('shape')]
                    boxes = [s for s in shapes if int(s['x0']) == 122 and int(s['y0']) == 124 and int(s['w']) == 780]
                    self.assertTrue(boxes, '%s/%s: widened 780 px warning box at x=122 not found' % (theme, mode))
                    widths = lua_to_py(h.eval('(function() local U=require("ui"); local V=require("util"); local t=%r; return {u=U.width(t,28), a=V.ass_text_units(t,28)} end)()' % expected))
                    self.assertLessEqual(float(widths['u']), 780.0)
                    self.assertLessEqual(float(widths['a']), 780.0, 'ASS units must fit the 780 px box: %r' % widths)
                    self.assertEqual(self.bright(bl), '204', 'warning keeps the screen on')
                    h.press('B'); h.advance(0.2)
                    self.assertEqual(self.bright(bl), '204')
                    h.cleanup()

    def test_modern_hint_padding_and_all_items_fit_tv_and_radio(self):
        for playlist, src, n in ((SINGLE_RADIO, 'radio-single.m3u', 6), (MULTI_RADIO, 'radio-multi.m3u', 7)):
            with self.subTest(radio=src):
                h = boot_radio(self, 'modern', playlist=playlist, source_name=src)
                play(h)
                last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                self.assertEqual(int(last.get('shown', 0)), n)
                self.assertEqual(int(last.get('requested', 0)), n)
                self.assertEqual(float(last.get('width', 0)), 984.0, 'modern radio hint width is 984')
                self.assertLessEqual(float(last.get('needed', 0)), 984.0)
                items = [l for l in ass_lines(h.screen) if l.get('pos') and l['pos'][1] >= 700]
                self.assertTrue(items and items[0]['pos'][0] == 20, 'radio hint text starts at x=20: %r' % (items[:1],))
                pairs = footer_pairs(h)
                self.assertNotIn(('START', '熄屏'), pairs)
                self.assertEqual(len(pairs), n)
                self.assertIn(CHIP, _texts(h))
                h.cleanup()
        h = boot_tv(self, 'modern'); play(h)
        last = lua_to_py(h.eval("require('ui').last_hints")) or {}
        self.assertEqual(int(last.get('shown', 0)), 7, 'all 7 TV hints must fit after 8 px padding: %r' % (last,))
        self.assertEqual(int(last.get('requested', 0)), 7)
        self.assertEqual(float(last.get('width', 0)), 984.0)
        self.assertLessEqual(float(last.get('needed', 0)), 984.0, 'TV 7-hint row must fit 984: %r' % (last,))
        pairs = footer_pairs(h)
        self.assertEqual(pairs, [('↑↓ L1/R1', '换台'), ('←→ X', '换线'), ('A', '暂停'), ('Y', '收藏'),
                                 ('B', '返回'), ('SELECT', '信息'), ('L2/R2', '音量 · 同按 静音')])
        items = [l for l in ass_lines(h.screen) if l.get('pos') and l['pos'][1] >= 700]
        self.assertTrue(items and items[0]['pos'][0] == 20, 'TV hint text starts at x=20: %r' % (items[:1],))
        self.assertNotIn(CHIP, _texts(h)); self.assertNotIn('双击熄屏', _texts(h))
        h.cleanup()
        # Retro radio/TV rows still use fs20 and fit with no truncation.
        for theme in ('amber', 'dos386'):
            with self.subTest(retro=theme):
                h = boot_radio(self, theme, playlist=MULTI_RADIO, source_name='radio-multi.m3u'); play(h)
                c = compact(_texts(h))
                for hint in ('↑↓L1/R1换台', '←→X换地址', 'A暂停', 'Y收藏', 'B返回列表', 'SELECT信息', 'L2/R2音量'):
                    self.assertIn(hint, c)
                self.assertIn('\\fs20', h.screen)
                self.assertIn(CHIP, _texts(h))
                last = lua_to_py(h.eval("require('ui').last_hints")) or {}
                self.assertEqual(int(last.get('shown', 0)), 7)
                self.assertEqual(int(last.get('requested', 0)), 7)
                self.assertLessEqual(float(last.get('needed', 0)), float(last.get('width', 0)))
                h.cleanup()

    def test_radio_info_card_mute_chord_fourth_row_and_sleep_below_both_themes(self):
        for theme in ('modern', 'amber'):
            with self.subTest(theme=theme):
                h, bl = self._radio(theme=theme)
                play(h)
                self.assertNotIn(CHORD, _texts(h), 'mute chord belongs to the info card, not the normal radio screen')
                h.press('SELECT')
                text = _texts(h)
                self.assertIn('电台信息', text)
                self.assertIn(CHORD, text)
                chord = [l for l in ass_lines(h.screen) if l.get('text') == CHORD]
                self.assertEqual(len(chord), 1, '%s: one radio info-card mute chord line' % theme)
                cy = chord[0]['pos'][1]
                self.assertGreater(cy, 660, '%s: chord is the 4th row below the 3 audio rows (y>660)' % theme)
                self.assertLessEqual(cy, 694, '%s: chord stays inside the card/hint gap (y<=694)' % theme)
                for label in ('音频', '网速', '缓冲'):
                    row = [l for l in ass_lines(h.screen) if l.get('text') == label]
                    self.assertTrue(row, '%s: missing row %r' % (theme, label))
                    self.assertLess(row[0]['pos'][1], cy, '%s: chord must be below %r' % (theme, label))
                self.assertEqual(stats_box_height(h, x=24), 186, 'AUDIT-11 Y2: card height is 186 without sleep')
                self.assertIn('L2/R2音量', compact(text), 'radio bottom hint stays L2/R2 音量')
                h.cleanup()
                # With a sleep timer the card is h=224 and places sleep below the chord.
                h, bl = self._radio(theme=theme, settings={'sleep_timer': '2'})
                play(h); h.press('SELECT')
                text = _texts(h)
                self.assertIn(CHORD, text); self.assertIn('睡眠 2 分钟', text)
                chord = [l for l in ass_lines(h.screen) if l.get('text') == CHORD]
                sleep = [l for l in ass_lines(h.screen) if l.get('text', '').startswith('睡眠 ')]
                self.assertTrue(chord and sleep, '%s: sleep + chord lines missing' % theme)
                self.assertEqual(len(sleep), 1, 'only the info-card sleep line: %r' % (sleep,))
                self.assertGreater(sleep[0]['pos'][1], chord[0]['pos'][1], '%s: sleep row must be below mute chord' % theme)
                self.assertLessEqual(sleep[0]['pos'][1], 694, '%s: sleep row must fit inside the 224 px card' % theme)
                self.assertEqual(stats_box_height(h, x=24), 224)
                covering = [s for s in ass_items(h.screen) if s.get('shape') and int(s['x0']) == 24 and int(s['y1']) > 704]
                self.assertFalse(covering, 'info card must not overlap the hint panel')
                h.cleanup()

    def test_tv_info_card_unchanged_without_mute_chord_row(self):
        h = boot_tv(self, 'modern'); play(h); h.press('SELECT')
        text = _texts(h)
        self.assertNotIn('电台信息', text)
        self.assertIn('播放信息', text)
        self.assertNotIn(CHORD, text, 'TV info card must not gain the radio chord row')
        self.assertEqual(stats_box_height(h), 296, 'TV 7-row info box stays 296 px')
        # TV bottom hint keeps the mute chord label in its combined L2/R2 item.
        self.assertIn(('L2/R2', '音量 · 同按 静音'), footer_pairs(h))
        h.cleanup()



class TestAudit10Static(unittest.TestCase):
    def test_source_wiring_and_tv_budget(self):
        tv = (SRC / 'tv.lua').read_text(encoding='utf-8')
        self.assertEqual(len(tv.splitlines()), 2400, 'tv.lua must stay exactly 2400 lines')
        self.assertEqual(tv.count('"tern_q"'), 1)
        self.assertNotIn('{ complex = true }', tv, 'X1 redesign: q is a simple press-only binding')
        self.assertIn('function() Power.start_key_event({ event = "press" }, key_handler) end', tv)
        self.assertIn('if k == "q" then mp.add_forced_key_binding("q", "tern_q"', tv)
        self.assertIn('if state.radioMode and state.radioDark then Power.radio_screen_off(); return true end', tv)
        self.assertNotIn('state.radioMode and settings.listen_only', tv, 'AUDIT-11 Y3 removed the radio listen-only START no-op guard')
        self.assertIn('if k == "q" then if state.radioMode and state.radioDark then Power.radio_screen_off(); return true end; play_previous(); return true end', tv)
        self.assertIn('radioDark = false, startHold = nil,', tv)
        ov = (SRC / 'overlays.lua').read_text(encoding='utf-8')
        self.assertNotIn('items[#items + 1] = { "START", "熄屏" }', ov)
        self.assertIn(CHIP, ov)
        self.assertNotIn('长按熄屏', ov)
        self.assertIn('local X, LIMIT = 20, 984', ov)
        self.assertIn('local w, h = 780, 58', ov)
        self.assertIn('{ "L2+R2 同按 静音", "" }', ov)
        self.assertIn('lk == "artist"', ov)
        self.assertIn('try_meta', ov)
        pw = (SRC / 'power.lua').read_text(encoding='utf-8')
        self.assertIn('function api.start_key_event(e, handle)', pw)
        self.assertIn('mp.add_timeout(0.35, function()', pw)
        self.assertIn('s.watchSeq == state.watchSeq', pw)
        self.assertIn('state.watchSeq == tap.watchSeq', pw)
        self.assertIn('api.radio_screen_off()', pw)
        self.assertIn('not settings.listen_only', pw)
        self.assertIn('not state.radioDark', pw)
        self.assertIn('not state.sleepWarn', pw)
        self.assertIn('not state.listenDark', pw)
        self.assertIn('not state.stopping', pw)
        self.assertIn('not state.stopping) then return false end', pw)
        self.assertNotIn('mp.add_timeout(0.8', pw)
        ui = (SRC / 'ui.lua').read_text(encoding='utf-8')
        self.assertIn('function U.hints(out, x, y, w, hints, centre, gap)', ui)
        self.assertIn('local GAP = tonumber(gap) or 22', ui)
        harness = (HERE / 'lua_harness.py').read_text(encoding='utf-8')
        for name in ('def press(', 'def hold(', 'def key_down(', 'def key_up(', 'def cancel('):
            self.assertIn(name, harness)
        stub = (HERE / 'mp_stub.lua').read_text(encoding='utf-8')
        self.assertIn('H.key_event', stub); self.assertIn('cancel_key', stub)
        self.assertIn('complex = complex', stub)

    def test_new_test_file_has_no_stale_warning_texts(self):
        self.assertIn('任意键亮屏', RADIO_WARN); self.assertIn('任意键亮屏', LISTEN_WARN)
        self.assertNotIn('屏幕将在 3 秒后关闭', RADIO_WARN + LISTEN_WARN)
        self.assertEqual(CHIP, 'START 上一台 · 双击熄屏')


if __name__ == '__main__':
    unittest.main(verbosity=2)
