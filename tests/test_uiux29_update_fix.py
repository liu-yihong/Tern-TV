# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux29: updater tolerates benign stderr warnings from stage-app / stage-bundle."""
from __future__ import annotations
import sys
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST  # noqa: E402
from test_selfupdate_lua import (  # noqa: E402
    NEW_BUILD, async_argv, complete_check, make_info, start_check, su,
)

PROJECT = HERE.parent


class TestUpdateStderrTolerance(AuditTestCase):
    def _start_download(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.addCleanup(h.cleanup)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT")
        h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch 3"))
        return h

    def test_stage_app_ok_on_stdout_with_stderr_warning_reaches_ready(self):
        h = self._start_download()
        stage = async_argv(h)
        self.assertEqual(stage[2], "stage-app")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app a " + NEW_BUILD,
                                                stderr="cmp: invalid --ignore-initial value ']'\ncmp: Try 'cmp --help' for more information.\n"))
        self.assertEqual(su(h)["phase"], "ready", "benign shell warning must not hide a committed stage")
        self.assertIn("selfupdate: ready build=" + NEW_BUILD, h.logs)

    def test_stage_app_real_failure_still_shows_error(self):
        h = self._start_download()
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL file check",
                                                stderr="some diagnostic\n"))
        self.assertEqual(su(h)["phase"], "error")
        self.assertIn("some diagnostic", h.logs)

    def test_stub_compare_uses_hash_not_fragile_cmp_chain(self):
        sh = (PROJECT / "deploy" / "selfupdate.sh").read_text(encoding="utf-8")
        code = "\n".join(l for l in sh.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotIn("&& ! cmp -s", code)
        self.assertNotIn("cmp -s", code)
        self.assertIn("_newsha=$(sha256sum", code)
        self.assertIn('if [ "$_newsha" != "$_oldsha" ]; then', code)


if __name__ == '__main__':
    unittest.main()
