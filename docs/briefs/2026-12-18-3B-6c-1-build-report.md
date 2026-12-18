# 3B-6c-1 build report: do two regions share area? (geometry only)
Date 2026-12-18. Nothing committed. No behaviour change: nothing outside tests calls the new functions.

## Files changed
- Region.h: `ringsOverlap` (steps 1-4 in order) and helpers; no ofMain.h. Manifold2D.h, Levels.h: `overlappingPairs` (Levels from `place(plan, k, id)`, that level only).
- tests/ref/overlap_oracle.py (new, 240x240 sampling, 17 hand-checked cases); both reference_*.py emit the vectors; run_manifold.cpp and run_levels.cpp read them.
- vectors (additions only), tests/gates.txt (+5), README, ROADMAP (counts), PLAN-round3.md (entry).

## Tests
- manifold 48 -> 84 (+36); levels 326 -> 338 (+12). Totals 1422 -> 1470 vectors, 667 -> 672 gates.
- Cases: the brief's list plus plus, long cross, clockwise ring, 0.01 sliver. C++ and oracle agree on every case.

## make test logs
Before: /tmp/3b6c1-make-test-before.log
```
52/52  GREEN
0 failed, 138/138  GREEN
62/62  GREEN

all suites green
```
After: /tmp/3b6c1-make-test-after.log
```
...(build line)
0 failed, 138/138  GREEN
62/62  GREEN

all suites green
```

## New gates (python3 tests/run_gates.py --only "3B-6c-1": 5/5 caught; make workflow: 672 anchors match once)
- All caught: step 1 skipped; touching counted as overlap; step 3 skipped; step 4 skipped; Levels uses the floor plan.

## Surprises
- After the gate run, `make test` went red (levels 335/338): `build/run_levels` was a stale binary built with the floor-plan mutation (the restored source kept its mtime, so make did not rebuild). I deleted build/run_levels and build/run_manifold and reran; green. Anyone running gates then make test could hit this.
- `ringInteriorPoint` returns nothing when no ear is found (degenerate ring); step 4 is then skipped. A simple ring always has an ear, but the closed-triangle vertex test could reject one in a collinear case. Not exercised.

## Open questions
- Fold the two wrappers' pair-id conversion into one helper if 6c-2 adds a third use? The oracle can miss overlaps thinner than ~0.0033.

## Files, as git status shows them
```
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M src/core/ofxManifold2D.h
 M src/core/ofxManifoldLevels.h
 M src/core/ofxManifoldRegion.h
 M tests/gates.txt
 M tests/ref/reference_levels.py
 M tests/ref/reference_manifold.py
 M tests/run_levels.cpp
 M tests/run_manifold.cpp
 M tests/vectors/levels.vec
 M tests/vectors/manifold.vec
?? docs/briefs/2026-12-18-3B-6c-1-build-report.md
?? docs/briefs/2026-12-18-3B-6c-1-build.md
?? tests/ref/overlap_oracle.py
```
