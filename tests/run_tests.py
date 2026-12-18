# SPDX-License-Identifier: GPL-3.0-or-later
"""Run every unittest in tern-tv/tests (audit suite + module tests).

    python tern-tv/tests/run_tests.py

The audit harness adds <repo>/.tools/lupa to sys.path itself if needed, but you
can also set PYTHONPATH="$PWD/.tools/lupa" explicitly.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / ".tools" / "lupa"))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
