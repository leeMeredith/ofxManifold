# 3B-7a2 build report

Files changed: ofxManifoldEditor/src/views/ofxManifoldEditorLevelView.cpp (drawRing3D helper; the sphere replaced by three rings), tests/check_drawlog.py, tests/gates.txt (one new gate), README.md (3D view wording; gates 770 -> 771), ROADMAP.md (771), PLAN-round3.md ("3B-7a2 done" at the end).

Change: per receiver, three 48-segment closed circles about the node, same radius formula: xz (flat), xy and yz (upright). Colour, alpha, width, amount and order unchanged. One deviation in form: ofSetColor(190,230,255,200) moved inside the per-receipt loop (still inside the same push/pop), so each shell is "colour, then 144 segments", as the brief words it. The result is the same colour.

make test: "all suites green" (last line), log at /tmp/3B-7a2-test.log.
make drawlog: passes; per-frame counts unchanged (3 rings and 3 shells with the point at C, none for A or the octahedron).
Checker also tests, for each shell: 144 line3 segments, no spheres, all ends equidistant from the centre (1e-3 relative), each circle flat, the three planes' normals orthogonal.
Gates: "Received:" 6/6 caught, including the new one "only one of the shell's three rings drawn" (caught). check_workflow: 771 gates, every anchor matches once. Only one gate touches LevelView.cpp (the new one); no anchors broke.
New total: 771 gates.

Surprises: none. No vector or expected result changed.

Not verified: how it looks on screen (drawlog is a stand-in for openFrameworks, not a render); the Mac CI; SuperCollider checks (out of scope). The shell centre in the checker is the mean of the segment ends, since the log has no separate node position.

git status --short:
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/views/ofxManifoldEditorLevelView.cpp
 M tests/check_drawlog.py
 M tests/gates.txt
?? docs/briefs/2026-12-24-3B-7a2-build.md
(plus this report, untracked)
