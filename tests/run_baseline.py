"""Run test_audit.py against the pre-fix snapshots in .tools/*.orig.lua.

data-lib saved the shipped modules as .tools/{tv,data,library,bitmap}.orig.lua.
This script assembles a throwaway src tree from them (tests/.tmp/baseline_src)
and runs the same audit suite, to show which regressions the suite catches.
It never touches tern-tv/src.

    python tern-tv/tests/run_baseline.py

Writes tests/baseline_results.txt (which tests fail / pass against the shipped
code) for the record.
"""
import os
import shutil
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PROJECT = HERE.parent
REPO = PROJECT.parent
SRC = PROJECT / "src"
TOOLS = REPO / ".tools"
BASELINE_SRC = HERE / ".tmp" / "baseline_src"
RESULTS = HERE / "baseline_results.txt"


def build_baseline_src():
    if BASELINE_SRC.exists():
        shutil.rmtree(BASELINE_SRC)
    BASELINE_SRC.mkdir(parents=True)
    for p in SRC.iterdir():
        if p.is_file() and p.suffix == ".lua":
            shutil.copy2(p, BASELINE_SRC / p.name)
    for stem in ("tv", "data", "library", "bitmap"):
        orig = TOOLS / (stem + ".orig.lua")
        if not orig.exists():
            raise SystemExit("missing baseline snapshot: %s" % orig)
        shutil.copy2(orig, BASELINE_SRC / (stem + ".lua"))
    return BASELINE_SRC


def test_id(test):
    return test.id().split(".", 1)[-1]


def main():
    baseline_src = build_baseline_src()
    os.environ["TERN_TEST_SRC"] = str(baseline_src)
    import lua_harness
    assert lua_harness.SRC_DIR == baseline_src.resolve(), lua_harness.SRC_DIR
    import test_audit
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_audit)
    all_ids = []

    def walk(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                walk(t)
            elif t is not None:
                all_ids.append(test_id(t))
    walk(suite)  # collect before running: unittest clears executed suites
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    failed = {test_id(t): tb for t, tb in result.failures}
    errored = {test_id(t): tb for t, tb in result.errors}
    passed = [t for t in all_ids if t not in failed and t not in errored]

    lines = []
    lines.append("Baseline: test_audit.py run against .tools/{tv,data,library,bitmap}.orig.lua")
    lines.append("(the code as shipped in tern-tv-beta-20261217.zip, before audit fixes)")
    lines.append("ran=%d  passed=%d  failed=%d  errors=%d" % (
        result.testsRun, len(passed), len(failed), len(errored)))
    lines.append("")
    lines.append("PASS on baseline (guard / legacy-compatibility tests):")
    for t in passed:
        lines.append("  PASS  " + t)
    lines.append("")
    lines.append("FAIL on baseline (regression caught by the audit suite):")
    for t in all_ids:
        if t in failed:
            lines.append("  FAIL  " + t)
    lines.append("")
    lines.append("ERROR on baseline (app crashed / API missing, so the regression is caught):")
    for t in all_ids:
        if t in errored:
            lines.append("  ERROR " + t)
    RESULTS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines[:4]))
    print("wrote", RESULTS)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
