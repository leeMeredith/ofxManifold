# 3B-6g build report (2026-12-20)

Nothing committed. Start state: git status showed only the brief itself (untracked).

## Files changed
- ofxManifoldEditor/src/ofxManifoldEditorModel.cpp: loadExample names N/E/S/W "front"/"right"/"rear"/"left"; comments updated. "sub" still sums front and O (same node variables).
- tests/ref/reference_editor.py: example() renamed the same; 33 literal-name uses in the 24 example-map scripts renamed (N->front, E->right, S->rear, W->left) plus their comments; new script example_links. Octahedron/C-hub scripts untouched (one line I renamed by mistake in the octahedron section was put back).
- tests/vectors/editor.vec: regenerated, not hand-edited. run_editor.cpp needed no change: it already prints LINKS lines.
- tests/gates.txt: one gate. README.md, ROADMAP.md: counts. PLAN-round3.md: "3B-6g done" at the end.
- README/ROADMAP never named the example map's nodes, so no names changed there.

## Expectations that changed beyond the rename (vs old vec with names mapped; 17 of the 25 example-map scripts differ)
Cause in all cases: the compass nodes now own their outputs.
1. output_places_unplaced: PLACES front/left/right/rear were unplaced (0 0), now placed at their node (0.3,0.8 / 0.1,0.5 / 0.5,0.5 / 0.3,0.2). OWN: each compass node now owns its output (was "-").
2. A new level's copy follows the owners (levels_new_and_switch, levels_bind_one_level, levels_raise, levels_new_level_blocked, levels_remove, levels_files, levels_listening, levels_go_and_move, levels_step, levels_drag, levels_match, levels_own_outputs, values_levels_and_files, levels_touch): level-2 links were O>O-2 (share 4), B>B-2, C>C-2 (2), D>D-2; now O>front-2,left-2,right-2,rear-2, B>right-2, C>left-2,right-2, D>rear-2. The front-2/right-2/rear-2/left-2 names still exist; they are now what O, B, C and D feed.
3. Leftover outputs (look at this): O-2, B-2, C-2, D-2 are still created on a new level, but nothing feeds them now. levels_remove: "removed level 2 and 5 outputs" (was 9), and those four stay behind. Same message change in levels_own_outputs. Not fixed: out of scope.
4. levels_bind_one_level: LINKS were NONE after DO bind and after DO levelup; now lines are drawn (e.g. front>rear, O>front).
5. values_levels_and_files, DO remove on front: "removed 1 node, and 2 regions that used them" (was "..., and 1 output"). front-2 is now also fed by O, so it survives (likely cause; not traced).
6. Audition (HEAR, ROUTED columns change): levels_listening (7 places), levels_touch (2). Not traced; likely because outputs now have places.
Not exercised by any example-map script: c or C on a compass node. Deleting one is covered only by item 5. No script exercised those before either.

## Added
- Script example_links (editor suite 97 -> 98): LINKS with nothing selected = NONE; O = 4 lines (front, left, right, rear); C = left, right; B = right; D = rear; A = none; front = the line in from O (light).
- Totals: 1489 vectors (+1), 680 gates (+1). ROADMAP editor row "81 scripts, 1099 steps" was already stale before this change (suite had 97); left as is.

## Gate
"Example map keeps an old compass name, so O shows three lines": python3 tests/run_gates.py --only ... -> caught (14 s), 1/1.

## make test logs (last 5 lines each; all end "52/52 GREEN / 0 failed, 138/138 GREEN / 62/62 GREEN / (blank) / all suites green")
- /tmp/3B-6g-test-1.log (before any edit): all suites green
- /tmp/3B-6g-test-2.log (after code and tests; before the gate, docs): all suites green
- /tmp/3B-6g-test-3.log (final, after the gate and docs): all suites green

## Surprises
Items 3 and 6 above; the stale ROADMAP row.

Verified: three make test runs green; gate caught; LINKS output read in editor.vec.
Not verified: nothing drawn on screen (no oF run); items 5 and 6 causes.

## Changed and new files (git status)
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/ofxManifoldEditorModel.cpp
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-18-3B-6g-build-report.md
?? docs/briefs/2026-12-18-3B-6g-build.md
