# SPDX-License-Identifier: GPL-3.0-or-later
"""Radio-mode source convention: radio-named sources set state.radioMode / env.is_radio."""
from __future__ import annotations
import sys
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST  # noqa: E402


class TestRadioSourceMode(AuditTestCase):
    def test_util_recognises_radio_file_names(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        fn = h.eval("require('util').is_radio_source")
        for name in ('radio-acceptance.m3u', 'radio-stations.m3u', '/storage/roms/TV/radio.m3u',
                     '我的电台.m3u', '广播节目.txt', 'RADIO.M3U'):
            self.assertTrue(bool(fn(name)), name)
        for name in ('guovin_full.m3u', 'iptvorg_hk.m3u', 'channels.m3u', 'main.m3u', ''):
            self.assertFalse(bool(fn(name)), name)

    def test_radio_named_source_sets_mode_and_switch_resets_it(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, source_name='radio-acceptance.m3u')
        self.assertTrue(bool(h.eval("require('testapi').get().state.radioMode")))
        normal = h.home / 'normal.m3u'
        h.write_home('normal.m3u', DEFAULT_PLAYLIST)
        h.eval("require('testapi').get().load_source(%r)" % normal.as_posix())
        self.assertFalse(bool(h.eval("require('testapi').get().state.radioMode")), "normal source switches radio mode off")
        h.eval("require('testapi').get().load_source(%r)" % h.playlist_path.as_posix())
        self.assertTrue(bool(h.eval("require('testapi').get().state.radioMode")), "switching back enters radio mode")

    def test_normal_source_is_not_radio(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, source_name='main.m3u')
        self.assertFalse(bool(h.eval("require('testapi').get().state.radioMode")))


if __name__ == '__main__':
    unittest.main()
