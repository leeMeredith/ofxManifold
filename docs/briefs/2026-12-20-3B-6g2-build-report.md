# 3B-6g2 build report

A new level's copies mirror their level; no unfed outputs. Nothing committed.

## Changes
- ofxManifoldEditor/src/ofxManifoldEditorModel.cpp: newLevelUnchecked plans each copy's sends first and makes X-k only for a node some copy feeds (own or another's: clarification 1). A silent node stays silent, and weights and silence shares are as on the source level. removeLevelUnchecked also removes the outputs the level's copies own (named nm for level 1, nm-<level> otherwise), fed or not, unless a node on another level or an after-fed derived output still uses them (clarification 3). New helpers ownLevel and feedsDerived. Auto-output off is untouched.
- tests/ref/reference_editor.py: same two rules; 6 new scripts. tests/vectors/editor.vec regenerated.
- tests/gates.txt: 6 anchors updated, 4 gates added. README.md, ROADMAP.md, PLAN-round3.md: counts and a "3B-6g2 done" entry.

## Clarification 2 (an output no node owns, made with o)
Unchanged: the link goes to the copy's own output (X-k, made because the copy feeds it), so the copy is never silent. The foreign output itself is not fed on the new level. Pinned by levels_mirror_foreign, which passed before and after the fix, and a gate.

## Expectations that changed (all consequences of fewer outputs, none of behaviour)
- "with 9 outputs of its own" is now 4 on the example map (front-2, right-2, rear-2, left-2). The compass copies are fed by O's copy, and no O-2, B-2, C-2 or D-2 is made. Scripts: levels_new_and_switch, levels_bind_one_level, levels_raise, levels_new_level_blocked, levels_remove, levels_files, levels_listening, levels_go_and_move, levels_step, levels_drag, levels_match, levels_own_outputs, values_levels_and_files, levels_touch.
- "removed level 2 and 5 outputs" is now 4. A removal after two new levels says 4 outputs (was 9 created). The two edit lines in levels_remove changed to match.
- "bound 1 node to every output (22)" is now (12): the count of outputs on that map after two new levels.
- "opened forest ... 22 outputs" is now 12, and "opened lit ... 13 outputs" is now 8.
- "removed 1 node, and 4 regions that used them, and 2 outputs" is now without the outputs part: that script's map has fewer outputs now, so the removal takes none (I did not trace which two it took before).
- STATE, HEAR and ROUTED lines in those scripts follow the shorter output list. No routing sums changed.
- layout_ring (empty map) still says "with 0 outputs of its own": kept, to leave unrelated expectations alone.

## Part B (not changed; no fault)
- levels_listening (7 places) and levels_touch (2): ROUTED is one number per output, in output order. Before 3B-6g the compass outputs had no owner, so O's copy sent all four links to its own O-2, which showed 4 x 0.125 = 0.5 in the O-2 column. Since 3B-6g the owners are the compass nodes, so the same four links go to front-2, right-2, rear-2, left-2 at 0.125 each. The same energy is routed (0.5 = 4 x 0.125), only to different columns.
- levels_touch's O=1 at Z 0.25 case shows the same: 0.5 in one column became 0.125 in four. Cause in both: ownership by the compass nodes, as 3B-6g decided.

## Tests
- Added: levels_mirror_example, levels_mirror_hand (n0 feeds n1's output, n2 silent: clarification 1 and the brief's hand map), levels_mirror_target (n1 silent, still made), levels_mirror_foreign (clarification 2), levels_remove_keeps (clarification 3: n1-2 kept by level 1, n0-2 kept by a derived output, n2-2 unfed and removed), levels_mirror_room (room map unchanged).
- Editor suite 98 to 104 scripts; vectors 1489 to 1495; gates 680 to 684.
- ROADMAP editor row "81 scripts, 1099 steps" is now "104 scripts, 1288 steps" (generator's count).

## Gates (each run alone with run_gates.py --only)
- New, all caught: every copy gets its own output again; output made for a copy that does not feed it; removing a level leaves owned outputs; removing a level takes an output a derived output uses.
- Re-anchored, all caught: shares outputs with auto-output on; lose their silence; keeps the outputs only it used; takes outputs other levels still use; folds links between nodes.
- Rewritten, caught: "leaves a node with nothing to send to" had expected a silent node to get an output, which the decided rule reverses. It now guards clarification 2 ("leaves a copy silent when it fed an output no node owns"). Please confirm.

## make test logs (last 5 lines)
- /tmp/3B-6g2-test-before.log: 52/52, 138/138, 62/62 GREEN, all suites green.
- /tmp/3B-6g2-failing.log: editor suite 86/104 RED, the new tests failing on the old code.
- /tmp/3B-6g2-test-after-fix.log: RED at the workflow check, six old gate anchors no longer matched. Fixed above.
- /tmp/3B-6g2-test-after-gates.log and /tmp/3B-6g2-test-final.log: 52/52, 138/138, 62/62 GREEN, all suites green.

## Surprises
- Ownership by level uses the output's name number. A level inserted below renumbers levels but not names, so after that an unfed, unused output can be judged by a stale number. Outputs another level feeds are never removed, so only unfed leftovers are at risk.
- Removal now also keeps an output an after-fed derived output uses, for any output (before, it was removed and the derived output lost the source).

Verified: build with warnings (one sign-compare warning of mine fixed), editor suite 104/104, every make test above, each gate run alone.
Not verified: the editor in the running oF app; the example's on-screen result.

## Files
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/ofxManifoldEditorModel.cpp
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-20-3B-6g2-build-report.md
?? docs/briefs/2026-12-20-3B-6g2-build.md
