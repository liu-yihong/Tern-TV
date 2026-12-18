# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-3 P2: the retro bitmap renderer must actually run in the test suite.

Before this fix tv.lua wrote the retro frame to a fixed /tmp/tern_frame.raw.
Windows has no /tmp, so the write failed, tv.lua logged `retro bitmap render
unavailable` and fell back to the modern ASS overlay.  Retro tests then passed
while asserting on modern overlay text.  These tests pin the redirect
(TERN_FRAME_PATH), the fallback guard, and prove that a retro boot really
paints through Bitmap.Canvas:present (frame file + overlay-add + bitmap text).
"""
import sys
import types
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import (  # noqa: E402
    DEFAULT_PLAYLIST,
    RETRO_FALLBACK_LOG,
    retro_fallback_logged,
)
from test_audit import AuditTestCase, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402

FRAME_BYTES = 1024 * 768 * 4  # 1024x768 BGRA raw frame written by Canvas:present
AMBER = {"theme": "amber", "splash": "0", "timeout": 10}


class TestRetroFramePath(AuditTestCase):
    def test_harness_redirects_frame_path_into_the_test_root(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=AMBER)
        expected = (h.root / "tern_frame.raw").as_posix()
        self.assertEqual(h.env["TERN_FRAME_PATH"], expected)
        self.assertEqual(h.frame_path.as_posix(), expected)
        self.assertTrue(h.frame_path.is_relative_to(h.root))
        self.assertNotIn("/tmp/tern_frame.raw", h.env["TERN_FRAME_PATH"])

    def test_retro_theme_writes_the_bitmap_frame_and_not_the_modern_overlay(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=AMBER, preload_script=BITMAP_RECORDER)
        # No silent fallback: the bitmap renderer really produced the screen.
        self.assertFalse(retro_fallback_logged(h),
                         "retro renderer fell back to modern: %r" % h.log_lines()[-8:])
        self.assertNotIn(RETRO_FALLBACK_LOG, h.logs)
        # TERN_FRAME_PATH is honoured: the full 1024x768 BGRA frame lands there.
        self.assertTrue(h.frame_path.exists(), "retro frame was not written to TERN_FRAME_PATH")
        self.assertEqual(h.frame_path.stat().st_size, FRAME_BYTES)
        # The pixel renderer drew the list text through Bitmap.Canvas:text ...
        texts = bitmap_texts(h)
        self.assertIn("CCTV-1", texts)
        self.assertIn("全部分组", "\n".join(texts))
        # ... and the frame became an overlay-add of the redirected path, not ASS.
        adds = [c for c in h.commands if c.get("name") == "overlay-add"]
        self.assertTrue(adds, "overlay-add was never called for the retro frame")
        self.assertEqual(str(adds[-1]["args"][4]), h.env["TERN_FRAME_PATH"])
        self.assertEqual(h.screen, "", "retro screen must not also be drawn in the modern ASS overlay")

    def test_unusable_frame_path_logs_the_fallback_and_draws_modern(self):
        # Simulates the old Windows behaviour: the frame path sits in a folder
        # that does not exist (no reliance on /tmp existing or not).
        missing = HERE / ".tmp" / ("no-such-dir-" + uuid.uuid4().hex[:8]) / "tern_frame.raw"
        self.assertFalse(missing.parent.exists())
        h = self.boot(DEFAULT_PLAYLIST, settings=AMBER,
                      env={"TERN_FRAME_PATH": missing.as_posix()},
                      expect_retro_fallback=True)
        self.assertTrue(retro_fallback_logged(h),
                        "an unusable TERN_FRAME_PATH must be reported in tern.log")
        self.assertIn(RETRO_FALLBACK_LOG, h.logs)
        self.assertFalse(missing.exists())
        # The fallback is why the old tests passed: the modern overlay gets text.
        self.assertIn("CCTV-1", plain(h.screen))

    def test_fallback_guard_detects_the_fallback_log(self):
        # The reusable guard reads only h.logs, so a tiny stub is enough here.
        bad = types.SimpleNamespace(logs="12-18 04:00:00 " + RETRO_FALLBACK_LOG + "; falling back to modern renderer")
        good = types.SimpleNamespace(logs="12-18 04:00:00 Tern TV 2026.12.18 (uiux13) start - theme=amber")
        self.assertTrue(retro_fallback_logged(bad))
        self.assertFalse(retro_fallback_logged(good))


if __name__ == "__main__":
    unittest.main()
