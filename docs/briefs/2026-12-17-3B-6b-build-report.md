# BUILD 3B-6b report: shift-drag toggles the selection

Done 2026-12-17. Nothing committed. `git status` at start showed only the brief (untracked).

## Files changed
- ofxManifoldEditor/src/ofxManifoldEditorSelection.h, .cpp: `toggleFromBox(NodeID)`; leaves the selection unordered (a box has no order).
- example-editor/src/ofApp.h, ofApp.cpp: `boxToggles` set from shift at the press on empty space; the release calls `toggleFromBox` if set, else `addFromBox`.
- tests/run_editor.cpp: `SEL boxtoggle` op. tests/ref/reference_editor.py: `box_toggle`, 3 scripts. tests/vectors/editor.vec: regenerated (+74 lines).
- tests/gates.txt: 2 gates. README.md:411, ROADMAP.md:28: counts. PLAN-round3.md: entry appended at the end.
- LevelView: no drag box, so no change.

## Tests added (editor.vec, 81 -> 84 scripts)
- shift_box_toggles: select n0,n1; shift box over n1,n2,n3 -> join gives "joined 3 nodes in angle order" with R n0,n2,n3 (so n1 left, n2,n3 entered, order dropped); a second shift box over exactly the selection.
- shift_box_over_nothing: select n2,n0,n1; empty shift box; join still reports click order.
- plain_box_replaces: select n0,n1; plain box n1,n2,n3; join gives n1,n2,n3 only.
- Totals: vectors 1416 -> 1419; mutation gates 660 -> 662 (README.md and ROADMAP.md updated).

## make test logs
- Before: /tmp/3B-6b-test-before.log, after: /tmp/3B-6b-test-after.log. Both end "all suites green". Last lines of each:
  ```
  52/52  GREEN
  0 failed, 138/138  GREEN
  62/62  GREEN

  all suites green
  ```

## New gates (python3 tests/run_gates.py --only "Shift box")
- Shift box only adds, as the plain box does: caught.
- Shift box replaces the selection: caught.

## Surprises
- The STATE line's S field is not the selection (it stayed n0), so selection is only observable through a following join. The scripts therefore end in `join`.
- Make wrapper prints 3 pre-existing "unused variable lv" warnings in example-osc, which I did not touch.

## Open questions
- Whether a shift box that empties the selection should restore ordered=true. Currently it stays unordered until clear().

## Verified / Not verified
- Verified: both make test runs, both new gates caught, make wrapper (syntax against the stub).
- Not verified: the ofApp mouse wiring in a real window (needs a human: shift-drag over a mix of nodes). No gate covers ofApp.cpp.
