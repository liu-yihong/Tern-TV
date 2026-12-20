# Pre-audit baseline snapshots

These four files are the Tern TV Lua modules **as shipped in
`tern-tv-beta-20261217.zip` (the Gate 4 release)** — before the fixes from the
first audit ([AUDIT.md](../../reports/AUDIT.md), Phase 16) and before the UI/UX
revision. `tests/run_baseline.py` swaps them in for
`src/{tv,data,library,bitmap}.lua` in a throwaway tree
(`tests/.tmp/baseline_src`) and runs `tests/test_audit.py` against it, showing
which audited regressions the suite actually catches.

They were originally saved outside the repository as
`<workspace>/.tools/{tv,data,library,bitmap}.orig.lua`. Because `.tools/` is not
tracked, the baseline comparison could not run from a clean clone (AUDIT-2
N14). The files are copied here unchanged; only their location is new.

| Snapshot | Bytes | SHA-256 |
|---|---:|---|
| `tv.orig.lua` | 101739 | `f1add165b363ef665e5be6fa6cbec9cde65a6c1642a443d9f18f6e9d0480221a` |
| `data.orig.lua` | 13762 | `37bc3fd8feabae6d34500ce48e95bad85758d9e1eb4706226df66c9cba615ec6` |
| `library.orig.lua` | 7348 | `2c03770fa8a2bf21c6d35b04ecdb8163ef933d5a07f3bf056ad8c9e6f939c4dd` |
| `bitmap.orig.lua` | 8041 | `5cf9fb0d7601099d0b95c522e3d0af2cc27099c436ae8ae502ccf04e9a3e862a` |

`tv.orig.lua` is the Gate 4 release `src/tv.lua` (`f1add165…`, 101,739 bytes, the
hash recorded in [hardware-decode-gate4.md](../../docs/hardware-decode-gate4.md)).

Do not edit these snapshots. They are immutable inputs for the comparison;
`tests/baseline_results.txt` records the outcome of the last run against the
current `tests/test_audit.py`.

## Run it

From the repository root (or any clean clone):

```sh
python -m pip install -r requirements-dev.txt
python tests/run_baseline.py
```

Against the current 64-test audit suite the expected result is
**4 passed / 55 failed / 5 errors**. Failures are the point: the suite is
supposed to catch the audited regressions on the old code. The script exits 1
in that case (the same convention as a normal test runner). For CI, use
`--expect-regressions`, which exits 0 only when the snapshots still produce at
least one failure or error. The GitHub Actions workflow
`.github/workflows/tests.yml` runs both.
