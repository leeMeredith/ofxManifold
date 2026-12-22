# 3B-6i-1 build report: each output records its owner (in memory)

Not committed. Lee's corrections 1-3 applied. No file format changed.

## Files changed
- src/mapping/ofxManifoldMap3D.h: OutputOwner {optional node, optional level}; owner(), setOwner(); kept in
  step by addOutput, removeOutput, remapNodes, both copyLevel and removeLevel, useRig (by name), adopt.
- ofxManifoldEditor/src/ofxManifoldEditorModel.h/.cpp: ownerOf(TargetID), ownerLevel() read the record;
  deriveOwners is the ONE place names are read; ownOutputOn is the one choice of own output (correction 3).
  Owners are set where the editor makes an own output (placing, layout, copy level, clear). Delete node,
  remove level, link lines, places, labels read the record.
- tests: run_editor.cpp (OWNERS), run_levels.cpp (OWNER op, OWNERS3), reference_editor.py (own record,
  build_owners), reference_levels.py (Map3 keeps owners), editor.vec and levels.vec regenerated (additions
  only, 0 lines removed), new fixture tests/fixtures/map3_owner_names.json (a node called out1), gates.txt.
- README.md, ROADMAP.md counts; PLAN-round3.md entry at the end.

## Changed expectations
None. Every existing vector passed unchanged; none had a stale level number giving a different answer.

## Rules as built
- Opened map and built-in maps: every output derived. After a rig: only outputs the rig added; carried ones
  keep their record, a recorded none too (vector: o-made out1 beside a node called out1 stays unowned).
- Level: the name's level wins if it exists, unless the node feeds the output on exactly one OTHER level and,
  on the named one, feeds a different own output. Named level missing: the one level fed on, else none.
- Same node and level twice: the one it feeds there, else lowest number (labels, glyph colour, c).
- Node deleted: its outputs get node and level none. Level removed: node kept, level none.
- moveLevel cannot re-order levels (Levels refuses to pass a neighbour): nothing to permute. A Map3D vector
  (SMOVE) shows owners unchanged.

## Tests and new totals
- Suite tallies 1363 to 1385 (+22): editor 110 to 124 scripts, 1293 to 1409 steps; levels 342 to 350.
  README/ROADMAP total 1501 to 1523; gates 697 to 712.
- New editor scripts (14, owners_*) and Map3D records (8, own_*): see the vec files.

## make test logs (last line each)
- /tmp/3B-6i-1-baseline-test.log: all suites green
- /tmp/3B-6i-1-test-after-build.log: all suites green
- /tmp/3B-6i-1-test-final.log: all suites green

## Gates
- 15 new, each caught: the six asked for, plus removed owner keeps node, removed level keeps level, not moved
  down, rig re-derives all, twins pick lowest not fed, owner not set by placing / c / new level, delete by name.
- 2 not caught at first ("Remove level reads the names again", "Deleting a node finds its outputs by name").
  Added vectors (level removed with silent nodes and stale names; delete the node called out1). Now caught.
- 7 old gates had broken anchors; updated, re-run, all caught: A rig moves the first level only; Placing a
  node binds its output on the current level only; A curve looks for a node named after the output; An output
  is owned only by a node of its exact name (now aimed at deriveOwners); A node's own output is any it feeds;
  A node's own output read on the floor, whatever the level; Removing a level leaves the outputs its copies own.
- Every gate on Model.cpp or Map3D.h whose name mentions level, output, rig, link, place or owner (104), plus
  the example-map gate: none not caught. A gate whose rule no longer exists: none.
- make workflow: every anchor matches exactly once (712 gates).

## Surprises
- No existing vector exercised a stale level number.
- clear's "fed elsewhere" test compared names; now compares output ids (the same on every level).
- reference_editor.py has no type hints; new code follows its untyped style (python rule not applied).

## Not verified
- The app (example-editor) was not run, only the drawlog stub inside make test.
- Gates outside the name selection (values, layout, heights, 5d/5h, listening) were not run singly.
- CI shards; a real saved file from before this change opened in the app (only pair vectors).
- 4 compiler warnings in the logs are the baseline's own (example-osc, unused 'lv'); untouched.

## git status --short
 M PLAN-round3.md, README.md, ROADMAP.md, ofxManifoldEditor/src/ofxManifoldEditorModel.{cpp,h},
 M src/mapping/ofxManifoldMap3D.h, tests/gates.txt, tests/ref/reference_{editor,levels}.py,
 M tests/run_{editor,levels}.cpp, tests/vectors/{editor,levels}.vec
?? docs/briefs/2026-12-22-3B-6i-1-build.md, docs/briefs/2026-12-22-3B-6i-1-build-report.md,
?? tests/fixtures/map3_owner_names.json

REPORT WRITTEN.
