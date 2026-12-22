# 3B-6i-2 build report: the outputs file records owners, when it must

Not committed. Lee's two corrections applied.

## Files changed
- NEW src/mapping/ofxManifoldOwners.h: ownerFromNames, outputNamedFor, levelNamedIn (the rule, moved
  unchanged from Model), ownersFollowNames. In Makefile MAPPING and src/ofxManifold.h.
- src/io/ofxManifoldSerialize.h: version 4 written/read, owners checked (readOwner), header accepts 4 and
  refuses a rig at 4; loadMapping reads, checks, drops; loadRig refuses an owner.
- src/io/ofxManifoldSerialize3D.h: saveMapping3D writes 4 only if an owner differs from the rule; loadMap3D
  sets owners (v4 from the file, older by the rule).
- ofxManifoldEditor Model.cpp/.h: deriveOwners calls the rule; adopt(Map3D) keeps owners; adopt(Mapping)
  derives. Callers checked: Files.cpp:182, built-in maps, adopt(Mapping): none loses or repeats them.
- Tests: run_levels.cpp (SAVE4, OWNFILE, LOAD2D), run_editor.cpp (fixturepair), reference_levels/editor/
  outputs.py, levels.vec, editor.vec, gates.txt, 32 new fixtures. DECISIONS.md D-025; README, ROADMAP;
  PLAN-round3.md ("3B-6i-2 done" and the exact 3B-6a section).

## Existing expectations changed (both approved)
1. editor script owners_same_node_and_level saved and reopened to MAKE twin outputs; a saved map now keeps
   its owners. Now owners_twins_survive_save_and_reopen (new line n0>n0@2 n0-2>n0@3 n0-1>n0@1) plus the
   original, on a version 3 pair (map3_owner_twins*.json) with the original steps and results. Other
   save-and-reopen scripts (stale, middle, quiet, forest, lit, order, shaped, octahedron, stage-left) still
   save version 3, so still derive: only twins was affected.
2. fixture bad_out_future_version.json: version 4 to 5; vector unchanged.

## A real version 4 file (tests/fixtures/map3_own4_several-outputs.json, written by the reference)
    {
      "version": 4,
      "outputs": [
        { "name": "n0", "channel": 0, "trim": 1, "owner": { "node": "n0", "level": 0 } },
        { "name": "n0-2", "channel": 1, "trim": 1, "owner": { "node": "n0", "level": 1 } },
        { "name": "n1", "channel": 2, "trim": 1, "owner": { "node": "n3", "level": 1 } },
        { "name": "x", "channel": 3, "trim": 1, "owner": { "node": "n2", "level": 0 } }
      ],
      "bindings": [
        { "node": "n0", "target": "n0", "weight": 1 },
    ...

## Tests and new totals
- levels suite 350 to 383 (+33); editor 124 to 125 scripts, 1409 to 1411 steps; total vectors 1523 to 1557;
  gates 712 to 728. Covered: all cases in the brief, a level-only difference, the rule on version 3 pairs
  (_2 names, stale level names), every refusal (own fixture each), the 2D reader.
- The Python reference decides the version and writes the bytes; the C++ must match byte for byte.

## make test logs (last line each)
- /tmp/3B-6i-2-baseline.log: all suites green
- /tmp/3B-6i-2-test-after-build.log: all suites green
- /tmp/3B-6i-2-test-final.log: all suites green

## Gates
- 16 new, each caught alone (v4 always / never, level lost, owners from names in v4, unknown node, rig at v4,
  fractional / negative / too-high level, not an object, owner before v4, version 5, rig file at 4, saver
  ignores level-only / node-only, editor re-derives on adopt).
- "A rig written with owners" cannot be built literally: saveRig takes a Mapping, which has no owners. The gate
  is the nearest, a rig written at version 4. Reported, not dropped.
- 6 anchors updated (moved code), re-run. Then 169 gates on src/io, src/mapping and editor open/save/owner/
  rig/version: 166 caught, 3 NOT caught at first: A one-level map not saved as a 2D outputs file (mutant gave
  the same bytes; now `if (false)` on the branch), An own output kept unique with _2, The level taken from the
  name when the bindings say otherwise (a saved map keeps owners now, so the mutated rule is on both sides).
  Fixed with vectors own4_unique_names, own4_stale_names (the rule through version 3 pairs); all three caught.

## Surprises
- Those three: moving the rule and keeping owners in files stopped the old editor scripts testing the rule.
- reference_*.py are untyped; new code follows that (hints on two helpers).
- ROADMAP's levels row said 326 (suite had 350); I added this build's +33.

## Not verified
- The app was not run; no real older saved file opened in it. Gates outside the selection, and CI shards,
  not run. 3 compiler warnings in the logs are the baseline's (example-osc 'lv').

## git status --short
 M DECISIONS.md Makefile PLAN-round3.md README.md ROADMAP.md src/ofxManifold.h
 M ofxManifoldEditor/src/ofxManifoldEditorModel.{cpp,h}
 M src/io/ofxManifoldSerialize.h src/io/ofxManifoldSerialize3D.h
 M tests/{gates.txt,run_editor.cpp,run_levels.cpp} tests/ref/reference_{editor,levels,outputs}.py
 M tests/fixtures/bad_out_future_version.json tests/vectors/{editor,levels}.vec
?? docs/briefs/2026-12-22-3B-6i-2-build.md src/mapping/ofxManifoldOwners.h, 32 files in tests/fixtures

REPORT WRITTEN.
