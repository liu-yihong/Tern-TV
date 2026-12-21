# SPDX-License-Identifier: GPL-3.0-or-later
r"""AUDIT-11 Y2 / Y3 regressions.

Y2 - radio info card geometry: the retro 4th row (L2+R2 同按 静音) used to end
     5 px below the 176 px card.  Both draw_play_stats and draw_modern_overlay
     now use y=(sleep_txt and 470 or 508), h=(sleep_txt and 224 or 186); the
     card bottom stays 694, 10 px above the hint panel at 704.  Every rendered
     text row fits inside the card in modern, DOS386, mono and amber, with and
     without a sleep timer, and the 4th/sleep rows leave a gap above the border.
Y3 - radio + 只听模式 (listen-only): START is immediate play_previous (TV-like)
     instead of a consumed no-op.  Pending warning and peek both switch; the
     dark first press is still any-key wake only; radioDark pending/peek/dark
     semantics for the non-listen-only radio screen-off are unchanged; TV +
     listen-only START still goes previous.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_audit11_regressions -v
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

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, plain, ass_lines  # noqa: E402
from test_audit2 import ass_items  # noqa: E402
from test_audit3_power import PowerTestCase  # noqa: E402
from test_radio_mode_ui import (  # noqa: E402
    ACCEPTANCE, MULTI_RADIO, RADIO_SOURCE, boot_radio, play, stats_box_height,
)

RADIO_WARN = '熄屏 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止'
LISTEN_WARN = '只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止'
CHORD = 'L2+R2 同按 静音'
RADIO_Y_NOSLEEP, RADIO_H_NOSLEEP = 508, 186
RADIO_Y_SLEEP, RADIO_H_SLEEP = 470, 224
CARD_BOTTOM = 694
HINT_PANEL_Y = 704


def _fs(line):
    """Largest font size in one parsed ASS line (CJK runs use fs31 in modern)."""
    raw = line.get('raw', '')
    sizes, i = [], raw.find('fs')
    while i >= 0:
        j = i + 2
        n = ''
        while j < len(raw) and raw[j].isdigit():
            n += raw[j]; j += 1
        if n:
            sizes.append(int(n))
        i = raw.find('fs', i + 2)
    return max(sizes or [0])


def _card(h):
    cards = [s for s in ass_items(h.screen)
             if s.get('shape') and int(s['x0']) == 24 and int(s['w']) >= 400
             and int(s['y1']) - int(s['y0']) > 100]
    return cards


def _hint_panels(h):
    # Modern outer panel is (12,704,1000,52); retro uses an inset (26,710,972,46).
    return [s for s in ass_items(h.screen)
            if s.get('shape') and int(s['x0']) in (12, 26) and int(s['y0']) in (704, 710)
            and int(s['w']) >= 900 and int(s['y1']) - int(s['y0']) in (46, 52)]


class _RadioBase(PowerTestCase):
    def _radio(self, theme='modern', settings=None, playlist=MULTI_RADIO,
               source='radio-multi.m3u'):
        bl, env = self.backlight('204\n')
        h = boot_radio(self, theme, playlist=playlist, source_name=source,
                       settings=settings or {}, env=env)
        return h, bl

    def _zap2(self, h):
        h.press('DOWN'); h.advance(0.5); h.finish_load(); h.advance(0.2)

    def _key(self, h):
        return str(h.eval("require('testapi').get().state.playRow and require('testapi').get().state.playRow.key or ''"))

    def _st(self, h):
        return lua_to_py(h.eval('''(function()
            local s = require('testapi').get().state
            return { playing = s.playing and true or false, radioMode = s.radioMode and true or false,
                radioDark = s.radioDark and true or false, listenPending = s.listenPending and true or false,
                listenDark = s.listenDark and true or false, listenPeek = s.listenPeek and true or false,
                tapPending = s.startHold ~= nil, help = s.help and true or false,
                key = s.playRow and tostring(s.playRow.key) or nil }
        end)()'''))


class TestAudit11Y2RadioInfoCardGeometry(_RadioBase):
    def test_radio_info_card_rows_fit_all_themes_with_and_without_sleep(self):
        for theme in ('modern', 'dos386', 'mono', 'amber'):
            for sleep in (False, True):
                with self.subTest(theme=theme, sleep=sleep):
                    settings = {'sleep_timer': '2'} if sleep else {}
                    h, bl = self._radio(theme=theme, settings=settings)
                    play(h)
                    h.press('SELECT')  # hints + info card
                    h.advance(0.05)
                    text = plain(h.screen)
                    for label in ('电台信息', '音频', '网速', '缓冲', CHORD):
                        self.assertIn(label, text, '%s/sleep=%s: missing %r' % (theme, sleep, label))
                    cards = _card(h)
                    self.assertTrue(cards, '%s/sleep=%s: radio info card shape not found' % (theme, sleep))
                    card = max(cards, key=lambda s: int(s['y1']) - int(s['y0']))
                    x0, y0 = int(card['x0']), int(card['y0'])
                    w, hh = int(card['w']), int(card['y1']) - int(card['y0'])
                    y1 = int(card['y1'])
                    self.assertEqual(x0, 24, 'radio card stays lower-left x=24')
                    self.assertEqual(w, 402)
                    self.assertEqual(y0, RADIO_Y_SLEEP if sleep else RADIO_Y_NOSLEEP,
                                     'Y2: radio card must move up 10 px (sleep=%s)' % sleep)
                    self.assertEqual(hh, RADIO_H_SLEEP if sleep else RADIO_H_NOSLEEP,
                                     'Y2: radio card must grow by 10 px (sleep=%s)' % sleep)
                    self.assertEqual(y1, CARD_BOTTOM, 'Y2: card bottom must stay 694')
                    self.assertEqual(stats_box_height(h, x=24), RADIO_H_SLEEP if sleep else RADIO_H_NOSLEEP)
                    # Hint panel geometry is untouched (modern 704/52, retro inset 710/46);
                    # the card keeps at least its 10 px gap above the panel.
                    panels = _hint_panels(h)
                    self.assertTrue(panels, '%s/sleep=%s: hint panel missing' % (theme, sleep))
                    want_panel = (12, 704, 1000, 52) if theme == 'modern' else (26, 710, 972, 46)
                    got_panels = [(int(s['x0']), int(s['y0']), int(s['w']), int(s['h'])) for s in panels]
                    self.assertIn(want_panel, got_panels, 'hint panel geometry changed: %r' % (got_panels,))
                    py0 = want_panel[1]
                    self.assertGreaterEqual(py0, HINT_PANEL_Y)
                    self.assertLessEqual(y1, py0 - 10, 'card bottom must keep >=10 px above the hint panel')
                    self.assertEqual(y1, CARD_BOTTOM)
                    # Every rendered text row inside the card must end at or above its bottom.
                    lines = [l for l in ass_lines(h.screen) if l.get('pos')]
                    in_card = []
                    for l in lines:
                        lx, ly = l['pos'][0], l['pos'][1]
                        if x0 <= lx < x0 + w and y0 <= ly <= y1 and ly < HINT_PANEL_Y:
                            fs = _fs(l)
                            self.assertGreater(fs, 0, 'font size missing for %r: %r' % (l.get('text'), l.get('raw')))
                            if theme == 'modern':
                                top, bottom = ly - fs / 2.0, ly + fs / 2.0   # U.text anchors rows at their middle
                            else:
                                top, bottom = float(ly), float(ly + fs)      # retro an7 rows are top-left
                            self.assertGreaterEqual(top + 0.001, y0, '%s/sleep=%s: %r starts above the card' % (theme, sleep, l.get('text')))
                            self.assertLessEqual(bottom, y1 + 0.001,
                                                 '%s/sleep=%s: row %r (top %.1f + fs %d = %.1f) ends below card bottom %d'
                                                 % (theme, sleep, l.get('text'), top, fs, bottom, y1))
                            in_card.append((top, bottom, l.get('text'), fs))
                    self.assertTrue(in_card, '%s/sleep=%s: no card text rows parsed' % (theme, sleep))
                    texts = [t for _, _, t, _ in in_card]
                    for label in ('电台信息', '音频', '网速', '缓冲', CHORD):
                        self.assertIn(label, texts)
                    # 4th row and the sleep row leave a real gap above the border.
                    chord_rows = [r for r in in_card if r[2] == CHORD]
                    self.assertEqual(len(chord_rows), 1, 'one mute chord row')
                    chord = chord_rows[0]
                    self.assertLess(chord[1], y1, '%s/sleep=%s: 4th row must have a gap above the border' % (theme, sleep))
                    self.assertGreaterEqual(y1 - chord[1], 4.0,
                                            '%s/sleep=%s: 4th row gap is too small: %.1f' % (theme, sleep, y1 - chord[1]))
                    sleep_rows = [r for r in in_card if r[2].startswith('睡眠 ')]
                    if sleep:
                        self.assertEqual(len(sleep_rows), 1, 'sleep row present once with sleep timer')
                        self.assertEqual(sleep_rows[0][2], '睡眠 2 分钟')
                        self.assertGreater(sleep_rows[0][0], chord[0], 'sleep row is below the mute chord')
                        self.assertLess(sleep_rows[0][1], y1, 'sleep row must have a gap above the border')
                        self.assertGreaterEqual(y1 - sleep_rows[0][1], 4.0)
                    else:
                        self.assertFalse(sleep_rows, 'no sleep row without a sleep timer')
                    # Label rows (left column, including the title) must not overlap each other.
                    labels = sorted([(top, bottom, txt) for top, bottom, txt, fs in in_card
                                     if txt in ('电台信息', '音频', '网速', '缓冲', CHORD)
                                     or txt.startswith('睡眠 ')],
                                    key=lambda r: r[0])
                    for prev, nxt in zip(labels, labels[1:]):
                        self.assertGreaterEqual(nxt[0] + 0.01, prev[1],
                                                '%s/sleep=%s: rows overlap: %r then %r' % (theme, sleep, prev, nxt))
                    # The hint panel occupies 704..756 and is not covered by the card.
                    self.assertLessEqual(y1, HINT_PANEL_Y)
                    self.assertEqual(self.bright(bl), '204')
                    h.press('B'); h.advance(0.2)
                    self.assertEqual(self.bright(bl), '204')
                    h.cleanup()

    def test_tv_info_card_geometry_is_unchanged(self):
        bl, env = self.backlight('204\n')
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme='modern'), env=env)
        h.press('A'); h.finish_load(); h.advance(0.2)
        h.press('SELECT'); h.advance(0.05)
        cards = [s for s in ass_items(h.screen) if s.get('shape') and int(s['x0']) == 598
                 and int(s['w']) >= 400 and int(s['y1']) - int(s['y0']) > 100]
        self.assertTrue(cards, 'TV info card at x=598 missing')
        card = max(cards, key=lambda s: int(s['y1']) - int(s['y0']))
        self.assertEqual(int(card['y0']), 24)
        self.assertEqual(int(card['h']), 296, 'TV 7-row card stays 296 px')
        self.assertNotIn(CHORD, plain(h.screen))
        h.press('B'); h.advance(0.2); h.cleanup()


class TestAudit11Y3ListenOnlyStart(_RadioBase):
    def test_radio_listen_only_pending_start_is_immediate_previous_two_stations(self):
        h, bl = self._radio(settings={'listen_only': '1'})
        play(h)  # 电台一, listen-only warning pending
        self._zap2(h)  # 电台二; prevPlay=电台一
        self.assertEqual(self._key(h), '电台二')
        s = self._st(h)
        self.assertTrue(s['listenPending']); self.assertFalse(s['radioDark'])
        self.assertIn(LISTEN_WARN, plain(h.screen))
        h.press('START')
        self.assertEqual(self._key(h), '电台一',
                         'Y3: radio+listen-only START must switch to previous immediately (no 0.35 s wait)')
        self.assertFalse(self._st(h)['tapPending'], 'listen-only START must not arm a double-tap timer')
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(self._key(h), '电台一')
        self.assertTrue(s['listenPending'], 'the listen-only warning continues on the new station')
        self.assertFalse(s['radioDark']); self.assertEqual(self.bright(bl), '204')
        self.assertIn(LISTEN_WARN, plain(h.screen)); self.assertNotIn(RADIO_WARN, plain(h.screen))
        # The next START (still pending) toggles back immediately too.
        h.press('START')
        self.assertEqual(self._key(h), '电台二', 'Y3: repeated listen-only START is immediate previous')
        self.assertFalse(self._st(h)['tapPending'])
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        self.assertEqual(self._key(h), '电台二'); self.assertFalse(self._st(h)['radioDark'])
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_listen_only_dark_wake_then_peek_start_previous(self):
        h, bl = self._radio(settings={'listen_only': '1'})
        play(h); self._zap2(h)  # 电台二, prev=电台一
        self.assertEqual(self._key(h), '电台二')
        h.advance(3.1)
        s = self._st(h)
        self.assertTrue(s['listenDark']); self.assertFalse(s['radioDark'])
        self.assertEqual(self.bright(bl), '0')
        # Any non-START key only wakes the peek.
        h.press('RIGHT')
        s = self._st(h)
        self.assertTrue(s['listenPeek'] and not s['listenDark'])
        self.assertEqual(self.bright(bl), '61'); self.assertEqual(self._key(h), '电台二')
        # START in the peek: immediate previous; the listen-only peek persists.
        h.press('START')
        self.assertEqual(self._key(h), '电台一', 'Y3: START in listen-only peek must switch immediately')
        self.assertFalse(self._st(h)['tapPending'])
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(self._key(h), '电台一')
        self.assertTrue(s['listenPeek'] and not s['listenDark'], 'listen-only peek persists after START')
        self.assertFalse(s['radioDark']); self.assertEqual(self.bright(bl), '61')
        self.assertNotIn(RADIO_WARN, plain(h.screen))
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_listen_only_dark_start_first_press_wakes_only_then_peek_previous(self):
        h, bl = self._radio(settings={'listen_only': '1'})
        play(h); self._zap2(h)
        h.advance(3.1)
        self.assertTrue(self._st(h)['listenDark'])
        h.press('START')  # dark first press = any-key wake only
        s = self._st(h)
        self.assertTrue(s['listenPeek'] and not s['listenDark'])
        self.assertFalse(s['tapPending'])
        self.assertEqual(self.bright(bl), '61')
        self.assertEqual(self._key(h), '电台二', 'dark first START must not also switch station')
        h.advance(0.4)
        self.assertTrue(self._st(h)['listenPeek']); self.assertEqual(self._key(h), '电台二')
        h.press('START')  # now in peek: previous immediate
        self.assertEqual(self._key(h), '电台一')
        self.assertFalse(self._st(h)['tapPending'])
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        s = self._st(h)
        self.assertEqual(self._key(h), '电台一')
        self.assertTrue(s['listenPeek'] and not s['listenDark']); self.assertFalse(s['radioDark'])
        self.assertEqual(self.bright(bl), '61')
        h.press('B'); h.advance(0.2)
        h.cleanup()

    def test_tv_listen_only_start_still_previous_immediate(self):
        bl, env = self.backlight('204\n')
        h = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, theme='modern', listen_only='1'), env=env)
        play(h)  # CCTV-1, listen-only warning pending
        first = self._key(h)
        self._zap2(h)  # CCTV-2
        second = self._key(h)
        self.assertNotEqual(first, second)
        s = self._st(h)
        self.assertTrue(s['listenPending']); self.assertFalse(s['radioMode'])
        h.press('START')
        self.assertEqual(self._key(h), first, 'TV + listen-only START still switches to previous immediately')
        self.assertFalse(self._st(h)['tapPending'])
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        self.assertEqual(self._key(h), first)
        self.assertTrue(self._st(h)['listenPending'])
        self.assertEqual(self.bright(bl), '204')
        # Dark wake, then peek START -> previous as in TV before.
        h.advance(3.1)
        self.assertTrue(self._st(h)['listenDark']); self.assertEqual(self.bright(bl), '0')
        h.press('RIGHT')
        self.assertTrue(self._st(h)['listenPeek']); self.assertEqual(self.bright(bl), '61')
        h.press('START')
        self.assertEqual(self._key(h), second, 'TV listen-only peek START goes previous immediately')
        self.assertFalse(self._st(h)['tapPending'])
        h.advance(0.2); h.finish_load(); h.advance(0.2)
        self.assertEqual(self._key(h), second)
        self.assertTrue(self._st(h)['listenPeek']); self.assertEqual(self.bright(bl), '61')
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()

    def test_radio_dark_pending_and_peek_unchanged_without_listen_only(self):
        # Non-listen-only radioDark (blue START double-tap screen-off) must keep
        # pending no-op / peek re-dark / dark wake; Y3 only changes listen-only.
        h, bl = self._radio()
        play(h); self._zap2(h)  # 电台二, prev=电台一
        h.press('START'); h.press('START')
        s = self._st(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertEqual(self._key(h), '电台二')
        seq = lua_to_py(h.eval("require('testapi').get().state.listenSeq"))
        h.press('START')  # pending: consumed no-op, no previous, no tap timer
        s = self._st(h)
        self.assertTrue(s['radioDark'] and s['listenPending'], s)
        self.assertEqual(self._key(h), '电台二')
        self.assertFalse(s['tapPending'])
        self.assertEqual(lua_to_py(h.eval("require('testapi').get().state.listenSeq")), seq)
        self.assertEqual(self.bright(bl), '204')
        h.advance(3.1)  # warning started at the double-tap -> dark
        self.assertTrue(self._st(h)['listenDark']); self.assertEqual(self.bright(bl), '0')
        h.press('RIGHT'); self.assertEqual(self.bright(bl), '61')
        self.assertTrue(self._st(h)['listenPeek'])
        h.press('START')  # peek: re-dark via radio_screen_off, never previous
        s = self._st(h)
        self.assertTrue(s['listenDark'] and not s['listenPeek'] and s['radioDark'], s)
        self.assertEqual(self._key(h), '电台二')
        self.assertFalse(s['tapPending'])
        self.assertEqual(self.bright(bl), '0')
        h.press('B'); h.advance(0.2)
        self.assertEqual(self.bright(bl), '204')
        h.cleanup()


class TestAudit11Static(unittest.TestCase):
    def test_y2_geometry_in_both_draw_paths_and_y3_guard_removed(self):
        ov = (SRC / 'overlays.lua').read_text(encoding='utf-8')
        self.assertEqual(ov.count('radio and (sleep_txt and 470 or 508) or 24, 402'), 2,
                         'Y2 geometry must be in both draw_play_stats and draw_modern_overlay')
        self.assertEqual(ov.count('radio and (sleep_txt and 224 or 186) or (sleep_txt and 332 or 296)'), 2,
                         'Y2 height must be in both draw_play_stats and draw_modern_overlay')
        self.assertNotIn('sleep_txt and 480 or 518', ov)
        self.assertNotIn('sleep_txt and 214 or 176', ov)
        tv = (SRC / 'tv.lua').read_text(encoding='utf-8')
        self.assertEqual(len(tv.splitlines()), 2400, 'tv.lua must stay <= 2400 lines')
        self.assertNotIn('state.radioMode and settings.listen_only', tv,
                         'AUDIT-11 Y3: radio listen-only START no-op guard is gone')
        self.assertIn('if k == "q" then if state.radioMode and state.radioDark then Power.radio_screen_off(); return true end; play_previous(); return true end', tv)
        pw = (SRC / 'power.lua').read_text(encoding='utf-8')
        self.assertIn('and not state.radioDark\n      and not settings.listen_only', pw,
                      'Y3: listen-only stays out of the double-tap normal path (so START is immediate)')
        self.assertIn('function api.start_key_event(e, handle)', pw)
        self.assertIn('not settings.listen_only', pw)

    def test_old_radio_card_heights_not_left_in_our_geometry_tests(self):
        for fn in ('test_radio_mode_ui.py', 'test_radio_wording.py', 'test_audit10_regressions.py'):
            src = (HERE / fn).read_text(encoding='utf-8')
            self.assertNotIn('stats_box_height(h, x=24), 176', src)
            self.assertNotIn('stats_box_height(h, x=24), 214', src)
            self.assertNotIn('card height stays 176', src)


if __name__ == '__main__':
    unittest.main(verbosity=2)
