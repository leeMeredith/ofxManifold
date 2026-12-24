# 3B-7a build report (2026-12-24)

A node that is heard and feeds another node's output now makes the owner of that output show it. In the 3D view it gets a pale-blue open shell. On the flat map it gets a dashed ring. Drawing only. Nothing is committed.

## Files changed
- New: src/mapping/ofxManifoldReceived.h (`receivedFrom`, no openFrameworks). It returns the receipts as (node, level, amount), summed per node and level. It also returns where the rest went: own, unowned, silence, heard.
- Added to the Makefile MAPPING list (so `make headers` compiles it alone) and to src/ofxManifold.h.
- Views: ofxManifoldEditorLevelView.cpp (shell), ofxManifoldEditorNodeGlyph.cpp and .h (`drawReceivedRing`), ofxManifoldEditorMapView.cpp (calls it right after the halos).
- Tests: tests/ref/reference_editor.py, tests/vectors/editor.vec (regenerated), tests/run_editor.cpp, tests/drawlog/session.cpp, tests/check_drawlog.py, tests/gates.txt.
- Docs: README.md, ROADMAP.md, PLAN-round3.md ("3B-7a done" at the end).
- session_osc.cpp is not changed. Its existing frames already cover the room (nothing drawn) and the flat example (rings drawn).

## Tests and totals
- Editor vectors: 152 scripts (was 143), 1618 steps. Nine new scripts, one `RECEIVED` kind.
- Total vectors 1575 -> 1584 (derived: the only suite that grew is editor, +9; I did not re-add every suite). Gates 765 -> 770.
- Drawlog: 99 frames (was 94 in the editor session; the osc session is still 72). The editor session gained 4 frames, plus one header frame for the fresh editor.
- Cases covered: the example map at C, O, B, A and two blends; own outputs only; two senders to one receiver; two levels (level 2 to level 1, and both levels heard); own output on another level; an output made with o; a hand-named output; an owner with no level; a node with no links. In every case received + own + no-owner + silence = heard. The reference asserts it and the C++ checks it too.

## make test logs (last line of each)
- Before: /tmp/3b7a-baseline.log, "all suites green" (62/62 GREEN above it).
- After: /tmp/3b7a-final.log, "all suites green" (62/62 GREEN above it).
- A `make test` in between did not run as a separate step. I ran `make test-editor` and `make drawlog` repeatedly while building.

## Gates
- The 5 new gates are all caught: sender's own output counted, silence counted, wrong level, only the first link counted, ring drawn with nothing received.
- Existing gates run: all 21 with "owner" in the name, plus the 14 other gates that break ofxManifoldOwners.h, plus "drawNode draws the output's name alone" (the only other gate in the three view files I edited). All 36 caught.
- No gate exists whose name or file is about halos or the 3D glow. Nothing was missed; there is simply nothing to run. Gate anchors broken: none.

## Existing results
- Vectors, names, panel and all other suites: unchanged and green.
- Drawlog compared with the run before my change: no line removed or replaced in any frame. 57 editor frames and 3 osc frames gained lines. They are the frames where the example map is heard, and the three osc ones are the flat-example frames. Frames of maps where every node feeds only its own output are identical (the room, the octahedron).
- check_drawlog.py's existing checks are untouched.

## Surprises
- The point cannot sit exactly on C. A click on the corner rounds to a pixel outside the region, so nothing is heard. The test uses one pixel inside. D and B are then heard faintly, so rear is ringed too: 3 rings and 3 shells, not 2. The checks say so, with a comment. At the exact vertex it is left and right only, as the brief says.
- The reference cannot weigh a point in the example map (its region A, B, C, D is a quad). The RECEIVED vectors therefore give the heard weights by name and level instead of a point. The geometry is covered by WEIGH, not by these vectors.
- A fresh editor in the drawlog session reopens the last session's map. It needs cmd-e to get the example back.
- `run_gates.py --shard` counts from 0, so 0/3 to 2/3.
- Point 1 in your instructions: on the flat map the ring is placed outside the halo as drawHalo draws it, using the flat weight. Point 2: a node with no links returns nothing and its weight counts as silence; it is in the tests. Point 3: the new header is in the umbrella header, the Makefile MAPPING list (so `make headers` checks it), as ofxManifoldOwners.h is.
- A link of weight 0 sends nothing and makes no receipt.
- No minimum amount: a very faint receipt still gets a (very thin) ring, as halos do for a tiny weight.

## Not verified
- Real openFrameworks rendering: the shell is an `ofNoFill` sphere, the dashes are 24 short line segments. The drawlog records calls and checks counts, not how it looks. I have not seen it on screen.
- example-osc built against real openFrameworks, and the Mac CI job. Nothing run in SuperCollider.
- Behaviour with two points: the code uses the chosen point's evaluation, as the halos do. I did not add a drawlog frame for it.

## git status --short
M Makefile
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/views/ofxManifoldEditorLevelView.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorMapView.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorNodeGlyph.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorNodeGlyph.h
 M src/ofxManifold.h
 M tests/check_drawlog.py
 M tests/drawlog/session.cpp
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/run_editor.cpp
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-24-3B-7a-build.md
?? src/mapping/ofxManifoldReceived.h

REPORT WRITTEN
