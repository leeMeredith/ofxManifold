# 3B-6c-2b build report: the editor never makes regions overlap
Date 2026-12-18. Nothing committed.

## Files changed
- Model.h/.cpp: `guarded` (pairs before/after by node names, restore on a new pair or on any refusal), `overlaps`, `overlapNote`, `insideRegion`; move, shapeLevel, unshape split into public guarded wrappers over `*Unchecked`; join, joinCells, layout wrapped (guarded outside soundly); place refuses inside a region; F and l/L all or nothing.
- Files.cpp: open appends the note and sets refused (red, 6 s), as the outputs-refused note does.
- **CORE (fixes 3B-6c-1): src/core/ofxManifoldRegion.h `anyEdgeCrosses` skips edge pairs that share an endpoint exactly.** segmentsCross and kRingEpsilon untouched.
- Tests: overlap_oracle.py (+shares_area, strictly_inside, 2 cases), reference_editor.py (rule, 10 new scripts, fixture op, OVERLAPS line), reference_levels.py (+1 stack), run_editor.cpp (fixture op, OVERLAPS), tests/fixtures/map3_overlap_old.json (new), vectors (generated), gates.txt, README, ROADMAP, PLAN-round3.md.

## Core bug (surprise)
segmentsCross at a shared endpoint gives a cross product of rounding noise (2.4e-8) above kRingEpsilon (1e-9), so touching neighbours on inexact coordinates read as crossing. Seen in shape_level step 20 (shared diagonal). Vectors: manifold +4 (2 oracle cases), levels +4 (1 stack, moved by 0.017). Gate: skip removed, caught.

## Tests: manifold 84->88, levels 338->342, editor 87->97 (10 scripts). Total 1470 -> 1488; gates 672 -> 679.
New scripts: overlap_place, _join, _cells_refused_whole, _cell_will_not_join, _layout_refused_whole, _move_plain, _move_levels, _shape, _old_map, _builtin_maps.

## make test logs (last 5 lines)
- /tmp/3B-6c-2b-make-test-1.log (before): 52/52 GREEN | 0 failed, 138/138 GREEN | 62/62 GREEN | (blank) | all suites green
- /tmp/3B-6c-2b-make-test-2.log (after): c++ ... run_control | 0 failed, 138/138 GREEN | 62/62 GREEN | (blank) | all suites green
- /tmp/3B-6c-2b-make-test-3.log (after gates): same five lines, all suites green
Only warnings: 3 unused `lv` in example-osc/src/ofApp.cpp, already in log 1.

## New gates (7/7 caught; 5d anchor updated, still caught)
- core: edge pairs sharing an endpoint tested again: caught
- move skips the guard; join skips the guard; place check skipped; old pairs counted as new; open note missing; F drops a failed cell quietly: all caught
- Updated anchor: "5d: a region joined without the soundness check" now finds `guarded([&] { return soundly(...joinUnchecked...) })` and drops soundly only.

## Exact texts
- refused: n0 n1 n2 would overlap n3 n4 n5 on level K (the later region first)
- refused: inside n0 n1 n2 on level K -- unjoin it first
- refused: cell n0 n1 n2 cannot be joined: <reason>  (F);  refused: region ... cannot be joined: <reason>  (l/L)
- open: " -- regions overlap: n0 n1 n2 with n3 n4 n5 on level K and N more; unjoin one to fix" ("and N more" only if more)

## Old scripts changed (geometry; each step still succeeds)
- join_orders, last join: old box n0 n1 n2 (a triangle inside the square); new: place (0.95,0.5) as n4, box n1 n2 n4 (shares the square's right edge). Still a box join in angle order.
- unjoin, step 6: old n3 (0.9,0.9); new (0.5,0.05), so triangle n0 n1 n3 shares edge n0-n1 instead of overlapping. Still unjoin of partial selections vs the whole region.
- layout_ring, steps 5-6: old rings at radius 0.3, 0.45, 0.5 all kept (nested); new: undo before each, so each ring goes on an empty map (two undo steps added). Still the outermost ring and the refusals tested.
- room_three_levels, step 5: old place (0.5,0.5) inside the floor; new (0.5,0.9) beside the room. Still a node placed with auto-output off starts unbound.
- shape_level, shape_sound, shape_on_the_grid: no change; they failed only from the core bug above.

## Not what the brief said / decisions
- insideRegion also guards layout points (l/L), not only place: a laid-out node is placed as a click places it.
- Red note = refused:true with changed:true, as the outputs-refused note; the open is not undone.
- Node selection lives with the caller, not Model; restore covers manifold, map, current output and level. Not tested: caller selection after a refused l.
- F failure test uses a 2-spoke polar grid (collinear cell); no mixed good/bad F case exists on a real grid.
- Python reference uses shares_area (bbox clip + 240^2 samples); overlaps thinner than ~0.001 would be missed.

## Open questions
- Should unjoin/remove/undo stay unguarded? (They cannot create overlap.)
- Fold segmentsCross's shared-endpoint rule in for ringSelfIntersects too? Not done: out of scope.

## Verified: make test x3 all suites green; 7 new gates caught; check_workflow: 679 anchors once.
## Not verified: running the editor app by hand; the red colour on screen; undo of an open after an overlap note.

## Files, as git status shows them
```
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/ofxManifoldEditorFiles.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorModel.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorModel.h
 M src/core/ofxManifoldRegion.h
 M tests/gates.txt
 M tests/ref/overlap_oracle.py
 M tests/ref/reference_editor.py
 M tests/ref/reference_levels.py
 M tests/run_editor.cpp
 M tests/vectors/editor.vec
 M tests/vectors/levels.vec
 M tests/vectors/manifold.vec
?? docs/briefs/2026-12-18-3B-6c-2b-build.md
?? docs/briefs/2026-12-18-3B-6c-2b-build-report.md
?? tests/fixtures/map3_overlap_old.json
```
