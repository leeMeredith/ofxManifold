# 3B-6a-2 build report: level numbers in names

Not committed. Plan approved with your three defaults and the property test.

## Files changed
- Core: src/mapping/ofxManifoldOwners.h (ownOutputOnLevel moved here from the Model; levelNameChoice; levelRenames -> LevelRenames{renames, fault}).
- Editor: ofxManifoldEditorModel.h/.cpp (newLevel(above, NameUse), removeLevel(NameUse), renumberNames, namesMatchLevels, settleNames; ownOutputOn now calls the free function), ...Keys.cpp (renumber, after removelevel), ...KeyHelp.h (the brief's text, exactly).
- App: example-editor/src/ofApp.cpp (T -> "renumber"; newlevel, removelevel, renumber pass nameUse).
- Tests: tests/ref/reference_editor.py (Z's renames, its own level_renames, ops newlevelnamed, removelevelnamed, renumber, renamenode, renameoutput, 18 scripts), tests/vectors/editor.vec (regenerated), tests/run_editor.cpp (the five ops), tests/run_names.cpp, tests/gates.txt.
- Docs: README.md, ROADMAP.md, PLAN-round3.md ("3B-6a-2 done" last). No file format changed.

## Tests and totals
- Editor vectors: 125 -> 143 scripts (steps 1411 -> 1571 by DO lines). Existing expected results: only the 49 KEYS lines changed, each gaining renumber:N (checked: every old line equals a new one with that field removed).
- run_names: 354 -> 2206 checks, including the property test: 600 maps, seed 1000+n, 501 had renames, 120 moved a name onto another's old name, 320 had two on one node and level. No two outputs or derived outputs alike, no newly held node name, unconsidered outputs untouched, owners untouched, second run empty. The free-name search has a limit and returns a fault instead of looping (never reached).
- Totals now: 1575 vectors (README said 1557 = suites with the editor as 125 scripts), 764 gates.
- Reference vs C++: the Python works out its own renames; the C++ matched on the first run of all 18 scripts.

## make test logs (last line each)
- /tmp/3B-6a-2-baseline.log: "all suites green"
- /tmp/3B-6a-2-build-test-1.log: RED at "workflow" -- two gate anchors broken by my code (expected; fixed below)
- /tmp/3B-6a-2-build-test-2.log: "all suites green"
- /tmp/3B-6a-2-build-test-3.log (final, after the last test edit): "all suites green"
- make keys panel drawlog: /tmp/3B-6a-2-kpd.log: keys ok (60 keys), panel and drawlog ran, 92 frames (no new frame).

## Gates (764; was 754, +11 -1)
- Anchors updated: "Two own outputs on one level" (moved to Owners.h; still caught), "Rename outputs: the outside warning is missing for a fader" (now includes the line before it, since T has the same two lines; still caught).
- New, 10 caught (/tmp/3B-6a-2-gates-new.log, run with --only Renumber, 15/16 with 5 older matches): hand-named renumbered; relied-on renumbered by itself; private not renumbered; swapped names lost; swapped names doubled; level 1 given a number; outside warning missing on T; renamed with auto-output off; T with nothing to do is an undo step; T offered when names match.
- DROPPED: "an output a level change just made counts as renamed" -- NOT caught. I believe it is an equivalent mutant: in a private map the names match before the change, so any old output in the new output's way moves too, and a rename of only new outputs cannot happen. I could not build a case. The guard stays in the code (your design item 3). Removed rather than weakened a test; say if you want it kept as a known hole.
- Groups, /tmp/3B-6a-2-gates-groups.log: Rename 30/30, owners 20/20, names 20/20, new level 12/12, removing a level 5/5, removed level 2/2, Remove level 1/1, Two own 1/1. Not caught: none. (Not the whole 'levels' or 'outputs' families, 170 and 114 gates by name; I ran the ones that touch what I changed.)

## Messages, as written
- Level change, private, an old output renamed: "<level message>, names renumbered" e.g. "new level 1 of 2, at -0.25, with 4 outputs of its own, names renumbered"; "removed level 2 and 4 outputs; now on level 1 of 2, names renumbered".
- Relied, names then not matching: "names kept, T renumbers: " + the level message.
- T: "8 names now match their levels"; "1 name now matches its level"; relied: "update rigs and OSC: " in front; nothing to do: "names already match their levels" (no undo step). Fault: "could not renumber the names: no free name for X on level N"; "the faders cannot take the renumbered names".
- Key: "number the names by level"; unavailable: "names already match their levels" or "finish the drag first".
- Panel fit: the longest, "names kept, T renumbers: new level 1 of 2, at -0.25, with 4 outputs of its own" (78 characters, built by the test), does NOT fit the smallest panel's two lines (30 + 30). T's own messages do (53 at most). The existing private message of 71 characters does not either. run_names pins this and prints it. Options: shorten the relied-on prefix, or let the message area grow.

## Surprises
- A map whose level names are out of date still saves as version 3 on the example map: ownerFromNames gets every owner right from them. I searched 3125 sequences of n, N, remove and level moves; none gave version 4. Version 4 does come from 3B-6i-2's twins (a node silent on two levels): version 4 before T, 3 after T, same owners on opening (run_names and the vector renumber_stale_file). The brief's file test therefore ran on the twins.
- README said 344 checks for the names suite; it was 354 before this work. Corrected to 2206.
- The vectors have no "two outputs on one node and level" script, since the editor cannot make one: owners shift with levels. It is held by the property test and a core check, not by a reference.
- Z with a space or empty name cannot be in a vector line (words are split on spaces); those are in run_names.

## Not verified
- The real openFrameworks app (stub build only: make drawlog); T and the three pass-throughs are read from code, not pressed.
- Xcode project (no new files); CI and other machines.
- The whole 'levels' and 'outputs' gate families.

## git status --short
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M example-editor/src/ofApp.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h
 M ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorModel.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorModel.h
 M src/mapping/ofxManifoldOwners.h
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/run_editor.cpp
 M tests/run_names.cpp
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-22-3B-6a-2-build-report.md
?? docs/briefs/2026-12-22-3B-6a-2-build.md
