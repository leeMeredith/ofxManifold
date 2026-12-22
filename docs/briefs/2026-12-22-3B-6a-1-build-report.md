# 3B-6a-1 build report: Z renames a node or a fader

Not committed. Plan approved, with four additions (own automatic name back; same name checked first; character list in one constant, tested against oscName; node and followers checked first, then changed). All four are built and tested.

## Files changed
- Core: src/core/ofxManifold2D.h (renameNode), src/mapping/ofxManifoldMapping.h (renameOutputs, canRenameOutputs, renameOutput), ofxManifoldMap3D.h (renameOutputs, every level, all or none).
- Name rules: src/mapping/ofxManifoldOwners.h (kNameForbiddenChars, levelEnding, nameFault, automaticName, followerName).
- New: ofxManifoldEditor/src/ofxManifoldEditorNames.h (NameUse, NameEvent, nameUseAfter).
- Editor: ...Model.h/.cpp (renameNode, renameOutput, namedByHand, levelLabel, nameClash, renameClash), ...Keys.cpp, ...KeyHelp.h, ofxManifoldEditor.h.
- App: example-editor/src/ofApp.h/.cpp (Typing enum replaces typingNew; nameUse; PathMark carries it; act now returns its Result).
- Tests: new tests/run_names.cpp, tests/drawlog/session.cpp, tests/check_drawlog.py, tests/gates.txt, tests/gate.py, Makefile, tests/ref/reference_editor.py, tests/vectors/editor.vec.
- Panel: wrapTwoLines and kLeastStatusChars moved into ofxManifoldEditorKeys (same wrap, now testable), typingHint in the scene and app.
- Docs: README.md, ROADMAP.md, PLAN-round3.md.

## Tests and totals
- New suite `make test-names`: 353 hand-written checks (core, rules, Model, labels, undo/redo, files, rigs, key, example map, the warning fitting the panel). I chose a hand-written suite like check_panel, not Python-reference vectors. Say so if you want vectors.
- `make drawlog` gained 9 named frames (Z, escape, warning only once opened, undo of cmd-n, no node, two nodes). 92 frames now.
- Vectors: 1557, unchanged. editor.vec changed only on its key lines (49 lines, the new `rename` entry). No other expected result moved.
- Gates: 728 -> 754 (26 new). One existing anchor updated: "A node on a level is named by its floor output". Still caught.

## make test logs (last line of each)
- Baseline, /tmp/3b6a1-baseline-test.log: "all suites green"
- After build, /tmp/3b6a1-build-test-1.log: "all suites green"
- After the first review, /tmp/3b6a1-build-test-3.log: "all suites green"
- Final, after the two text fixes, /tmp/3b6a1-build-test-4.log: "all suites green"
- /tmp/3b6a1-build-test-2.log is RED: osc-live "timed out after 0 of 94 packets". Rerunning osc-live alone passed, no stray process, and the next full run was green. I take it as a one-off UDP timeout. I did not find a cause.
- make keys panel drawlog: keys ok (59 keys), panel ok, drawlog ok (/tmp/3b6a1-kpd.log).

## Gates
- New gates alone (--only Rename): 28/28 caught (the 26 new plus 2 older "value renamed" gates). /tmp/3b6a1-gates-new.log
- Groups, /tmp/3b6a1-gates-groups.log: names 17/17, outputs 44/44, levels 24/24, rigs 1/1, labels 4/4, typing 5/5, files 4/4. Not caught: none.
- Text fixes: the two "outside warning" gates alone, 2/2 caught (/tmp/3b6a1-gates-warning.log); their anchors updated, 754 gates, every anchor once.
- The seven you named are covered: followers do not follow; a hand-named one follows; only the first level; the name lookup keeps the old name (node and output); a taken name accepted (node, output, derived); half-done rename; outside warning missing (node and fader).

## Messages, as written
- "FL is now drum, and 3 faders with it" / ", and 1 fader with it" / "A is now alpha" (no followers)
- Relied on, the message starts "update rigs and OSC: " (old ending removed): "update rigs and OSC: n3 is now drum, and 2 faders with it", "update rigs and OSC: fader n3 is now kick". Otherwise as above.
- Typing line ends "return renames it, esc cancels" (rename), "return changes it, esc cancels" (edit a value), "return makes it, esc cancels" (new value, as before).
- Same name: "FL keeps its name", "fader kick keeps its name" (no change, no undo step)
- Escape: "name unchanged". Several nodes: "select one node to rename it, or none to rename the fader". No fader: "no output yet -- press o to make one". Drag: "finish the drag first".
- Refusals: "a name cannot be empty"; "a name cannot hold a space or any of # * , / ? [ ] { }"; "a name ending in -2 means a level"; "a node named X already exists"; "a fader named X is not this node's"; "a fader named X already exists"; "a derived output named X already exists"; "X is another node's name -- a fader can only share its own node's"; "the faders cannot take those names".
- Key action text: "rename n3", "rename fader FL", "rename the node or the fader". Typing prompt: "rename n3". Key help is exactly the brief's text. Label: "n3: kick".

## Surprises
- NOT MET: the fit check for 8-character names. The panel line is at least 30 characters (kLeastStatusChars), two lines 60. The fader message fits at 8 (tested). The node message "update rigs and OSC: aaaaaaaa is now bbbbbbbb, and 3 faders with it" is 67 characters; it fits only up to 4-character names. run_names pins that (it would not pass for 8 without changing your wording) and prints it. Options: shorter wording, e.g. "update rigs and OSC: n3 is now drum, 3 faders too", or a wider message area.
- A node rename is refused when a follower's new name would equal the node's own hand-named fader's name (e.g. FL to kick while FL-2 is named kick). It would make two faders one name.
- ROADMAP said the editor had 1411 steps. The vector has 1416 (HEAD too). Rows now: core 31 + 88, levels 383, interpretation 69 + 24, player 52 + 16 + 138 + 62, plus a names row.

## Not verified
- The real openFrameworks app: only the stub build (make drawlog, wrapper). Save, save-as and rig dialogs are stubbed, so the relied-on events for save and rig save are wired but only open, new and undo run through the app; save/rig-use are covered by nameUseAfter's test and code reading.
- Xcode project: new header ofxManifoldEditorNames.h and no new .cpp. Not opened in Xcode.
- macOS arm64 and CI: only this machine.
- Level renumbering (T) is not built. Player, tutorial untouched.

## git status --short
 M Makefile
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M example-editor/src/ofApp.cpp
 M example-editor/src/ofApp.h
 M ofxManifoldEditor/src/ofxManifoldEditor.h
 M ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h
 M ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorKeys.h
 M ofxManifoldEditor/src/ofxManifoldEditorModel.cpp
 M ofxManifoldEditor/src/ofxManifoldEditorModel.h
 M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorScene.h
 M src/core/ofxManifold2D.h
 M src/mapping/ofxManifoldMap3D.h
 M src/mapping/ofxManifoldMapping.h
 M src/mapping/ofxManifoldOwners.h
 M tests/check_drawlog.py
 M tests/drawlog/session.cpp
 M tests/gate.py
 M tests/gates.txt
 M tests/ref/reference_editor.py
 M tests/vectors/editor.vec
?? docs/briefs/2026-12-22-3B-6a-1-build-report.md
?? docs/briefs/2026-12-22-3B-6a-1-build.md
?? ofxManifoldEditor/src/ofxManifoldEditorNames.h
?? tests/run_names.cpp