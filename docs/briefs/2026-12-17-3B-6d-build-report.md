# REPORT 3B-6d: the listening point stays on the map

## Files changed
- ofxManifoldEditor/src/ofxManifoldEditorListening.h/.cpp: `glm::vec2 keepOnMap(glm::vec2)`, each coordinate clamped to 0..1.
- example-editor/src/ofApp.cpp: audition press and drag both use `keepOnMap(...)`. Height/glide untouched.
- ofxManifoldEditor/src/ofxManifoldEditorSelection.cpp/.h: `toggleFromBox` and `toggle` set ordered again when they leave the selection empty (the existing `ordered_ = false;` lines kept, so the older gate anchors still match).
- tests/ref/reference_editor.py (clamp(), box_toggle/toggle fix, 3 scripts), tests/run_editor.cpp (CLAMP line), tests/vectors/editor.vec (regenerated), tests/gates.txt (5 gates).
- README.md, ROADMAP.md (counts), PLAN-round3.md (3B-6d entry).

## Tests added
3 editor vectors: listening_point_kept_on_map (inside, four edges, exactly on edges, two corners), box_toggle_emptied_is_ordered, click_toggle_emptied_is_ordered (both join in click order n0 n2 n1, not angle order).
Totals: 1419 -> 1422 vectors; 662 -> 667 gates.

## make test
- Before: /tmp/3B-6d-test-before.log
- After: /tmp/3B-6d-test-after.log
Last 5 lines of each (identical):
```
52/52  GREEN
0 failed, 138/138  GREEN
62/62  GREEN

all suites green
```

## New gates (python3 tests/run_gates.py --only 6d: 5/5 caught)
- clamp removed: caught
- only x clamped: caught
- clamped to wrong range (x 0..2): caught
- shift-box emptied selection left unordered: caught
- shift-click emptied selection left unordered (extra, not in brief): caught

## Surprises
- First make test after my edit failed the workflow check: I had rewritten `ordered_ = false;` in toggleFromBox, which broke the anchor of the existing gate "Shift box only adds". I changed the code, not the gate: the line is kept and an `if (nodes_.empty())` added after it.
- The 3 "unused variable 'lv'" warnings in example-osc/src/ofApp.cpp are in the baseline log too; not touched.

## Open questions
- `toggle()` (shift-click) was fixed too and got a fifth gate, beyond the brief's list (you approved this). 

## Not verified
- The two mouse sites in example-editor are covered by the stub syntax check only, not run with real openFrameworks or clicked.
- Gates were run only with --only 6d, not the full 667.

## Changed and new files (git status)
```
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M example-editor/src/ofApp.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorListening.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorListening.h
 M ofxManifoldEditor/src/ofxManifoldEditorSelection.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorSelection.h
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/run_editor.cpp
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-17-3B-6d-build-report.md
?? docs/briefs/2026-12-17-3B-6d-build.md
```
