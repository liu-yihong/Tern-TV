# SPDX-License-Identifier: GPL-3.0-or-later
"""About System: custom hbiyik/mpv build shows (custom build), raw UNKNOWN only in diagnostics."""
from __future__ import annotations
import shutil
import sys
import uuid
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402

TMP = HERE / '.tmp'
RAW = 'mpv v0.42.0-UNKNOWN'
SHOWN = 'mpv v0.42.0 (custom build)'


class TestMpvCustomBuildLabel(AuditTestCase):
    def test_system_player_shows_custom_build_not_unknown(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.addCleanup(h.cleanup)
        h.set_prop('mpv-version', RAW)
        h.press('START'); h.press('DOWN', 4); h.press('A'); h.press('R1')
        text = plain(h.screen)
        self.assertIn('播放器', text)
        self.assertIn(SHOWN, text)
        self.assertNotIn('UNKNOWN', text, 'the user-facing About row must not show the build suffix')

    def test_non_unknown_mpv_version_unchanged(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.addCleanup(h.cleanup)
        h.set_prop('mpv-version', 'mpv 0.42.0')
        h.press('START'); h.press('DOWN', 4); h.press('A'); h.press('R1')
        text = plain(h.screen)
        self.assertIn('mpv 0.42.0', text)
        self.assertNotIn('custom build', text)

    def test_diagnostics_keeps_raw_unknown_beside_custom_build(self):
        diag = TMP / ('diag-label-' + uuid.uuid4().hex[:8])
        diag.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, diag, True)
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, env={'TERN_DIAG_DIR': str(diag)})
        self.addCleanup(h.cleanup)
        h.set_prop('mpv-version', RAW)
        h.press('START'); h.press('DOWN', 4); h.press('A'); h.press('R1'); h.press('Y')
        files = list(diag.glob('tern-diagnostics-*.txt'))
        self.assertEqual(len(files), 1)
        text = files[0].read_text(encoding='utf-8')
        self.assertIn('播放器: ' + SHOWN, text)
        self.assertIn('播放器原始版本: ' + RAW, text, 'raw provenance stays in the diagnostics file')


if __name__ == '__main__':
    unittest.main()
