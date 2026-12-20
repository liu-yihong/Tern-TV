# SPDX-License-Identifier: GPL-3.0-or-later
"""§5.1 What's New: About overview row + Y key wiring."""
from __future__ import annotations
import sys
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_section5_features import VERSION, _update_info  # noqa: E402


class TestAboutWhatsNewRow(AuditTestCase):
    def _open(self, notes=True):
        files = {"VERSION": VERSION}
        if notes:
            files[".selfupdate/update.json"] = _update_info()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        h.press("START"); h.press("DOWN", 4); h.press("A")
        return h

    def test_overview_row_and_y_reopen_notes_dialog(self):
        h = self._open()
        self.addCleanup(h.cleanup)
        text = plain(h.screen)
        self.assertIn("查看更新内容：Y", text)
        self.assertIn("Y\n查看更新内容", text)
        h.press("Y")
        dialog = plain(h.screen)
        self.assertIn("更新内容 ·", dialog)
        self.assertIn("修复旧更新残留", dialog)
        self.assertTrue(bool(h.eval("require('testapi').get().state.selfUpdate.dialog")))
        h.press("A")
        self.assertFalse(bool(h.eval("require('testapi').get().state.selfUpdate.dialog")))
        self.assertTrue(bool(h.eval("require('testapi').get().state.about")), "closing notes returns to About")
        self.assertIn("查看更新内容：Y", plain(h.screen))
        h.press("Y")
        self.assertIn("修复旧更新残留", plain(h.screen), "re-show works repeatedly")
        h.press("B")
        self.assertIn("查看更新内容：Y", plain(h.screen))

    def test_no_update_json_means_no_row_or_dialog(self):
        h = self._open(notes=False)
        self.addCleanup(h.cleanup)
        text = plain(h.screen)
        self.assertNotIn("查看更新内容", text)
        self.assertNotIn("Y 查看更新内容", text)
        h.press("Y")
        self.assertFalse(bool(h.eval("require('testapi').get().state.selfUpdate.dialog")))
        self.assertTrue(bool(h.eval("require('testapi').get().state.about")))


if __name__ == '__main__':
    unittest.main()
