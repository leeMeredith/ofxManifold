# 3B-6e build report

Built from the brief plus the two additions you pasted (the other point keeps its height during a glide; the missing test for the _2 gate). Not committed.

## Files changed
- State (pure): ofxManifoldEditor/src/ofxManifoldEditorListening.h/.cpp. New: Listening, ListenPoint, chosenPoint, secondPlace, addSecond, removeSecond, pressListening, moveListening, glideListening, followLevel, endAudition.
- App: example-editor/src/ofApp.h/.cpp. A Listening member replaces auditionPoint, auditionZ and zFree. update() evaluates each point at its own height. Press and drag use the nearest point. V is wired as key id "second". The two point colours are copied from example-osc pointColour 1 and 2.
- Views: ofxManifoldEditorScene.h (otherEvaluation, otherColour, pointNumber), ...NodeGlyph.h/.cpp (drawHaloOutline), ...MapView.cpp (the other point's outline halos, drawn behind the nodes), ...OutputChart.cpp ("point N" under the total).
- Keys: ofxManifoldEditorKeys.h/.cpp (KeyContext::secondPoint; entry "second", V, after lock), ofxManifoldEditorKeyHelp.h (the two explanations, word for word).
- Tests: tests/ref/reference_editor.py, tests/run_editor.cpp, tests/vectors/editor.vec (regenerated), tests/drawlog/session.cpp, tests/check_drawlog.py, tests/gates.txt.
- Docs: README.md, ROADMAP.md, PLAN-round3.md ("3B-6e done" is last).
- No change to ofxManifoldEditorModel.cpp, to that gate, or to any editor code for item 2.

## Tests and totals
- Editor suite: 104 -> 110 scripts, 1293 checked steps (was 1288). Vectors 1495 -> 1501 (the sum of the suite totals). Gates 691 -> 697.
- Added for 3B-6e (new scripts, Python restates the state independently): second_add_remove, second_press, second_glide, second_other_level, second_glide_first.
  - second_add_remove: add at the mouse, off the map (centre), too near point 1 (nudged right), at the right edge (nudged left), kept on the map, remove.
  - second_press: the nearest point is picked, a tie goes to the chosen one, a drag past the other point keeps hold, both stay on the map.
  - second_glide: only the chosen point glides; the other's height is kept; both are back on the current level when audition ends.
  - second_other_level (your addition 1): two points on level 1, one glides up to level 2, the other is still at its level 1 height; choosing a point on another level.
  - second_glide_first (your addition 1): the same with point 1 gliding.
- Added for the _2 gap (your addition 2): script levels_own_outputs_links. Example map, a level, back down, another above, so names are front-2_2 etc.
  (a) O selected there: lines O>front, left, right, rear. Also C and front.
  (b) A further level copied from it: the same lines (O's copy feeds the compass nodes' copies, no line to an output of its own).
- Drawlog: 4 new frames at the end of the editor session; check_drawlog.py checks that with two points both marks are drawn, exactly one ring, and the total column names one point, and that with one point no point mark is drawn.
- Key-map expectation changed: the editor KEYS vectors now include "second" after "lock", because the key map gained an entry (reference_editor.py rules updated).

## make test logs (last line of each)
- /tmp/3B-6e-test-before.log: "all suites green" (62/62 in the last suite)
- /tmp/3B-6e-test-after1.log: "all suites green"
- /tmp/3B-6e-test-after2.log: "all suites green" (run after make drawlog and the gates)

## Gates
New gates, each run alone, each caught: A press picks the far listening point; A glide moves both listening points; A glide leaves the other point following the level (your addition 1); The second listening point may land on the first; Removing the second listening point leaves it chosen; The faders always follow listening point 1.
"An own output kept unique with _2 is not the node's": caught (15 s) after the new script.
Also run, one by one: 78 gates on ofxManifoldEditorModel.cpp, picked by name for levels, outputs, rigs, rooms, octahedron, curves, speakers, own outputs. All 78 caught, none missed. (Not all 164 Model.cpp gates were run: the picks are by name, so layout, grid-join, values, shape and region gates were left out.)
check_workflow.py: 697 gates, every anchor matches once.

## Surprises
- Lowercase v is already the audition lock. The new key is capital V only; the two are separate entries.
- One-point drawing: I compared the old editor's drawlog (git HEAD, built in the scratchpad) with the new one. The example-osc log is byte-identical. The editor log differs from line 1241 on, which is the key panel: the new V row moves the rows below it down. I looked at the sampled text lines (the file section); I did not check every one of the 8618 differing lines to prove nothing else moved.
- The first background gate loop died when its script ended; I reran all 78 inside awaited scripts.

## Not verified
- Nothing was run in the real openFrameworks app (no window, no mouse, no V key press): the app path (ofApp update, press, drag and key handling) is covered only by compile plus the drawlog session, and the pure state by vectors. Whether the two coloured marks look right on screen is unchecked.
- Which point ends up chosen after V over the map edge in the live app (toManifold at the window edge) is not exercised.
- The 3D view's other-point sphere uses the existing points loop; not looked at on screen.
- No pre-existing warning was changed (example-osc unused variable 'lv', 3 of them, same as before).

## git status --short
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M example-editor/src/ofApp.cpp
 M example-editor/src/ofApp.h
 M ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h
 M ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorKeys.h
 M ofxManifoldEditor/src/ofxManifoldEditorListening.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorListening.h
 M ofxManifoldEditor/src/views/ofxManifoldEditorMapView.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorNodeGlyph.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorNodeGlyph.h
 M ofxManifoldEditor/src/views/ofxManifoldEditorOutputChart.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorScene.h
 M tests/check_drawlog.py
 M tests/drawlog/session.cpp
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/run_editor.cpp
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-21-3B-6e-build.md
?? docs/briefs/2026-12-21-3B-6e-build-report.md

REPORT WRITTEN
