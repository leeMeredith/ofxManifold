# 3B-6c-2a report: the gate runner leaves no stale build behind

**Diff:** tests/run_gates.py, `run_gate()` finally block: after restoring the
bytes, `os.utime(path, (stamp, stamp))` with `stamp = int(time.time()) + 1`, plus a
comment saying why. +8 lines. Restore stays in the existing `finally`, so it
holds on normal end, failure and Control-C.

**Deviation from the brief:** it said "set the mtime to now". That failed. The
first try (`os.utime(path)`) left `make test` RED (335/338 in test-levels): the
header and the mutant's `run_levels` shared one whole second (0.11 s apart),
and macOS GNU Make 3.81 compares whole seconds, so it saw nothing to rebuild.
Stamping the next whole second is always newer than a binary built before it.

**Gate:** the brief's name "Levels uses the floor plan" matches no gate (0 of
672). I used gate 671, `--only "overlapping pairs use the floor plan"`
(3B-6c-1, mutates ofxManifoldLevels.h): `1/1 caught in 18 s`.

**make test straight after** (no rm, no clean; /tmp/3B-6c-2a-proof3.log):
```
52/52  GREEN
0 failed, 138/138  GREEN
62/62  GREEN

all suites green
```
Rebuild line (log line 954):
`c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Ilibs -o build/run_levels tests/run_levels.cpp`

Baseline before the change: all suites green (/tmp/3B-6c-2a-baseline.log).

**Changed and new files (git status --short):**
```
 M PLAN-round3.md
 M tests/run_gates.py
?? docs/briefs/2026-12-18-3B-6c-2a-build-report.md
?? docs/briefs/2026-12-18-3B-6c-2a-build.md
```

**Not verified:** Control-C path (relies on the existing `finally`); the
stale-build failure was seen once and not re-run on the old code to reproduce
it a second time; CI (Linux, other make versions) not run. Nothing committed.
