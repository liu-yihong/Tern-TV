# SPDX-License-Identifier: GPL-3.0-or-later
"""Run test_audit.py against the pre-audit snapshots in tests/baseline/.

The four `*.orig.lua` snapshots are the Tern TV modules as shipped in
tern-tv-beta-20261217.zip, before the AUDIT.md fixes. They originally lived
outside the repo as .tools/*.orig.lua and are now tracked in tests/baseline/,
so this comparison runs from a clean clone:

    python -m pip install -r requirements-dev.txt
    python tests/run_baseline.py

This script assembles a throwaway src tree (tests/.tmp/baseline_src) from the
snapshots plus the remaining live src/*.lua files and runs the same audit
suite against it, to show which regressions the suite catches. It never
touches tern-tv/src. The outcome is written to tests/baseline_results.txt.

Exit status is 0 when the suite passes and 1 when it fails. Against the
pre-audit snapshots failures are expected: --expect-regressions (used by the
GitHub Actions workflow) exits 0 only when the run finishes with at least one
failure or error, and 1 if the snapshots unexpectedly pass.
"""
import argparse
import os
import shutil
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
PROJECT = HERE.parent
SRC = PROJECT / "src"
DEFAULT_BASELINE = HERE / "baseline"
DEFAULT_RESULTS = HERE / "baseline_results.txt"
BASELINE_SRC = HERE / ".tmp" / "baseline_src"
SNAPSHOT_STEMS = ("tv", "data", "library", "bitmap")


def build_baseline_src(baseline_dir=DEFAULT_BASELINE):
    if BASELINE_SRC.exists():
        shutil.rmtree(BASELINE_SRC)
    BASELINE_SRC.mkdir(parents=True)
    for p in SRC.iterdir():
        if p.is_file() and p.suffix == ".lua":
            shutil.copy2(p, BASELINE_SRC / p.name)
    for stem in SNAPSHOT_STEMS:
        orig = baseline_dir / (stem + ".orig.lua")
        if not orig.exists():
            raise SystemExit(
                "missing baseline snapshot: %s\n"
                "Expected the four *.orig.lua files in %s (tracked in git); "
                "see tests/baseline/README.md." % (orig, baseline_dir)
            )
        shutil.copy2(orig, BASELINE_SRC / (stem + ".lua"))
    return BASELINE_SRC


def load_harness():
    try:
        import lua_harness
    except ImportError as exc:
        raise SystemExit(
            "cannot import the LuaJIT harness: %s\n"
            "Install the test dependency first: python -m pip install -r "
            "requirements-dev.txt" % exc
        )
    return lua_harness


def test_id(test):
    return test.id().split(".", 1)[-1]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--baseline-dir", type=Path, default=DEFAULT_BASELINE,
        help="directory holding {tv,data,library,bitmap}.orig.lua "
             "(default: tests/baseline)",
    )
    parser.add_argument(
        "--results", type=Path, default=DEFAULT_RESULTS,
        help="where to write the recorded result "
             "(default: tests/baseline_results.txt)",
    )
    parser.add_argument(
        "--expect-regressions", action="store_true",
        help="exit 0 only when at least one test fails or errors against the "
             "snapshots (used by CI)",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    baseline_dir = args.baseline_dir.resolve()
    baseline_src = build_baseline_src(baseline_dir)
    os.environ["TERN_TEST_SRC"] = str(baseline_src)
    lua_harness = load_harness()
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
    lines.append("Baseline: test_audit.py run against tests/baseline/{tv,data,library,bitmap}.orig.lua")
    lines.append("(the code as shipped in tern-tv-beta-20261217.zip, before the AUDIT.md fixes)")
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
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines[:3]))
    print("wrote", args.results)
    regressions_caught = bool(failed or errored)
    if args.expect_regressions:
        if regressions_caught:
            print("OK: the audit suite still catches %d failure(s) and %d error(s) on the pre-audit snapshots." % (
                len(failed), len(errored)))
            return 0
        print("UNEXPECTED: every audit test passed against the pre-audit snapshots; "
              "check tests/baseline/ and test_audit.py.")
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
