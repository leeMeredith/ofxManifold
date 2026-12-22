# 3B-6h build report: the key page shows everything a key does

Nothing committed. Date 2026-12-21.

## Results
- Every make test run ended "all suites green" (62/62 GREEN). Last 3 lines of each:
  - /tmp/3b6h-baseline.log (before any change): "62/62  GREEN", "", "all suites green"
  - /tmp/3b6h-after-1.log (after the build): "62/62  GREEN", "", "all suites green"
  - /tmp/3b6h-after-2.log (after the gates): "62/62  GREEN", "", "all suites green"
- make drawlog: 79 editor frames, 72 example-osc frames. The editor log now holds the new page ("page 1 of ..." and the explanation text).
- Gates: 5 new, 689 in all (was 684). Each caught, run twice (before and after the build's make test):
  - [684] a wrapped text loses its last line: caught (wrapText, Keys.cpp)
  - [685] the last page is dropped: caught (layoutKeySheet, Keys.cpp)
  - [686] the reason is left out: caught (Keys.cpp)
  - [687] an explanation is missing: caught (ofxManifoldEditorKeyHelp.h, the "audition" entry renamed)
  - [688] turning the page runs past the last page: caught (turnPage, Keys.cpp; your fifth gate)
- tests/check_panel.cpp: 3096 window and text sizes, ok. check_workflow: 689 gates, every anchor matches once.
- Pages (a busy editor, Menlo-like metrics 0.602 x 1.17 of the size; the editor's default is 12 pt):
  - 1440 x 900: 12 pt 3 pages, 14 pt 4, 16 pt 5.
  - 1024 x 768: 12 pt 5 pages, 14 pt 8, 16 pt 9.
- Smallest window where nothing runs past an edge (from check_panel; below it nothing is dropped, a key too tall goes on a page of its own and runs past the bottom, a word too wide runs past the right):
  - 12 pt: 236 wide (448 high there); at 1024 wide, 176 high.
  - 16 pt: 300 wide (572 high there); at 1024 wide, 200 high.
  - 20 pt: 364 wide (700 high there); at 1024 wide, 260 high.
  - Windows from 320 x 240 up to 3840 x 2160 are checked for no loss, no loop and no overlap.

## Files
- New: ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h (64 texts, 60 to 200 characters; included by Keys.cpp only).
- Keys.h/.cpp: keyHelp, keyHelpIds, wrapText, turnPage, layoutKeySheet (pure, no openFrameworks), keySheetEntryGap.
- KeyPanel.h/.cpp: drawKeySheet(scene, keys, page) draws from the pages. drawKeyLine's "..." cut stays, for the panel only.
- example-editor ofApp.h/.cpp: sheetPage; left and right turn through turnPage; ? still hides all; any other key or a click closes; opening starts at page 1; update() clamps the page after a resize.
- tests/check_panel.cpp, tests/gates.txt; Makefile (the new header added to EDITOR_H, so a change to it rebuilds the tests).
- README.md (words on ?, gate count 684 to 689), ROADMAP.md (689), PLAN-round3.md ("3B-6h done" at the very end). Vector count unchanged (1495).
- Unchanged: flowKeys, panelKeys, drawKeyGroups (example-osc uses them), the side panel, the player's page, the tutorial.

## Checks moved (your item 3)
- Moved from flowKeys to layoutKeySheet: the editor's "sheet" checkFlow call and "the key sheet leaves keys out" in the main loop. The table's second number is now the page count.
- Kept on flowKeys: the side panel, and the player's ? page (its own checks).
- No other expected result changed.

## README disagrees with the code (code followed)
- README says "`s` and `l` to save and load". In the code, cmd-s saves, shift-cmd-s saves as, cmd-o opens; `l` lays out a block or ring; `s`/`S` move the picked output to the speaker before/after.
- README says "`d` makes a derived output". In the code, `d` sums the picked outputs after their faders; `D` sums the selected nodes before them.
- README's editor section never mentions: 1-4, e r, - =, { }, , ., [ ], l, L, F, 9 0, s S, i k, v, cmd-r, shift-cmd-r. (Not a disagreement; the texts come from the code.)

## Surprises and choices to review
- With one page the top line is the old line, "every key -- ? again hides them all; any other key or a click closes". I dropped "left right turn the page" too, since there is nothing to turn. Your text read "no page part"; say if you want the left-right words kept.
- A page's heading can take one line more than another's ("page 10 of 12" is longer), so the room under the heading is the most of them.
- A section is kept whole where an empty column could hold it, so a column can end with blank space (page 1 at 1440 x 900 ends its first column about halfway down).
- Left and right are only read while the page is open. Nothing else uses them in the editor.
- The page only shows "(more)" when a section is split across columns or pages.

## Not verified
- Nothing was run in real openFrameworks: the page is only checked as lines and through the drawlog stub. No screenshot, no look at the colours of the explanation or reason lines.
- Real font widths are assumed (Menlo 0.602 / 1.17); the bitmap fallback is tested at 8 x 13.
- ofApp's left/right handling, reset to page 1 and resize clamp are not exercised by any test (the drawlog session opens the page but does not turn it); the pure turnPage is.
- The Xcode project was not opened; the header needs no new file.
- Explanations were written from the code and header comments, not by trying each key in the app.

## Every key: keys | action | explanation (the action as a busy editor shows it)
click empty | clear the selection | Puts a new node where you click, on the grid when one is on. If nodes are selected, the click only clears the selection. Refused inside a region: unjoin it first.
drag empty | box select | Drag across empty space to select every node inside the rectangle. Start it with shift held to toggle instead: selected nodes come out, the others go in.
shift-click | add or remove a node | Shift-click a node to add it to the selection, or to take it out if it is already in. Use it to build a selection one node at a time.
a | select every node | Selects every node in the map. Use it before a change that should reach the whole map, such as raising or binding everything at once.
esc | clear the selection | Clears the selection so that no node is selected. Use it to start a new selection, or so that the next key touches nothing.
drag a node | move the selection | Drag a selected node to move the whole selection together as one step, which undo takes back. A move that would break a region or leave the map is refused.
alt + drag | free-hand, off the grid | Hold alt while dragging a node to move it freely instead of snapping to the grid. Use it to put a node between grid points. Needs a grid on.
f | join into a region | Joins three or more selected nodes into one region, the area where the point blends between them. Refused if it would overlap another region; shared edges are fine.
F | join the grid's cells | Joins every whole grid cell whose corners are all selected nodes, skipping cells already joined. Use it after laying out nodes with L and thinning them out.
u | unjoin regions | Breaks up each region made only of selected nodes. The nodes stay where they are. Use it to reshape a region or to join its nodes another way.
delete | remove nodes | Deletes the selected nodes, with the regions that used them and any output of their own that nothing else feeds. Undo brings them back.
1 2 3 4 | free square triangle polar (again: straight) | Switches the grid nodes snap to: 1 free (no grid), 2 square, 3 triangular, 4 polar. Pressing the number of the grid already on turns it straight again.
e r | rotate -/+ 5 deg (shift 1) | Turns the grid by 5 degrees, or 1 degree with shift: e one way, r the other. Use it to line the grid up with a room or stage that is not square to the window.
- = | grid spacing | Changes how many grid tiles fit across the map: - gives more, smaller tiles and = fewer, larger ones. Use it to make the grid finer or coarser.
{ } | polar spokes | Sets how many spokes the polar grid has, from 3 to 24: { gives fewer and } more. Use it to match the number of speakers around a ring.
, . | snap dead zone | Sets how far the mouse must be clearly nearer another grid point before a dragged node moves to it. Period widens it, comma narrows it. Stops flicker.
[ ] | layout size | Sets the size of what l lays out: the rings of a polar grid, the stages of a triangle, or the width of a square block. [ makes it smaller, ] larger.
l | lay out a 1 x 1 block | Places a whole ring, block or triangle of nodes at the grid point nearest the mouse, already joined into regions, and selects them. Quicker than clicking each one.
L | the nodes only (then F) | Does what l does but leaves the nodes unjoined, and selects them. Use it to thin out nodes you do not want, then press F to join the cells that remain.
o | new output | Makes a new output on the next free speaker channel and picks it. Use it when you need a speaker or parameter that no node feeds yet.
click a fader | pick an output | Click a fader along the bottom to make that output the one that b, trim and the other output keys act on. The side panel says how many nodes feed it.
shift-click | pick several faders | Shift-click a fader to add that output to the picked ones, or to take it out. The last picked output cannot be taken out. Use it to act on several.
tab shift-tab | next / previous output | Picks the next output, or the one before with shift. Use it to step through the outputs from the keyboard instead of clicking faders.
b | bind 7 to front | Connects the selected nodes to the picked output. If every one already feeds it, it disconnects them instead. Use it to decide what each node drives.
B | bind to every output | Connects each selected node to every output at once, equally, keeping the node's fill. Use it for a spot where every output should respond.
q w | fill -/+ 5% (shift 1%) | Steps how much of the selected nodes' share reaches their outputs: q down, w up, 5% a press, or 1% with shift. Use it to turn a node down without silencing it.
c | back to its own output | Puts the selected nodes back to feeding only their own output on this level, at full fill, as when first placed. Use it to undo a tangle of bindings.
C | silent | Sends the selected nodes' share to silence on this level, on purpose, so they feed no output. Use it where everything should fade out as the point comes near.
d | derived output after the picked faders | Makes a derived output that adds up what the picked outputs send, after their faders. Use it for a sub fed by a mix of speakers.
D | derived output from the selected nodes | Makes a derived output that adds up the selected nodes before the faders, and follows the map. Use it for something like a sub under a pair of nodes.
9 0 | trim -/+ 1 dB (shift 0.1) | Turns the picked outputs down (9) or up (0) by 1 dB, or by a tenth of a dB with shift. Use it to balance one speaker against the others.
s S | to the speaker before / after | Moves the one picked output to the speaker before (s) or after (S). Whatever was on that channel takes its old place. Use it to put speakers in order.
O | remove the output | Deletes the one picked output, and says how many nodes no longer reach it. Needs exactly one output picked, so several cannot go by accident.
p | auto-output on | Turns on or off giving every new node an output of its own. On, a placed node works at once. Off, new nodes feed nothing until you bind them.
up down | level up / down | Goes up or down one level, so you edit the map at another height. While auditioning, it moves the listening point through the levels and past them.
n N | new level above / below | Makes a new level, a copy of this one, above (n) or below (N), and goes to it. Use it to give the map another height. Refused if it would cross a neighbour.
y h | raise / lower 0.05 (shift 0.01) | Raises (y) or lowers (h) the selected nodes on this level by 0.05, or 0.01 with shift. Use it to lift nodes off the floor. Refused past the next level.
i k | move the level 0.05 (shift 0.01) | Moves the whole current level, with every node on it, up (i) or down (k) by 0.05, or 0.01 with shift. Use it to space the levels apart or closer.
m M | match the first's height / flatten | m gives the selected nodes the height of the node selected first. M puts them back at the level's start, flat. Use m to line up nodes at one height.
t | this level only off | While on, dragging a node moves it on this level only, away from its column. While off, the node's whole column moves. Use it to give one level its own shape.
5 6 | bring in / out here a grid step | Brings the selected nodes in (5) or out (6) from their own centre on this level. Needs two or more. Use it to make a tier wider or narrower than the others.
x | back over their columns | Puts the selected nodes on this level back straight over their columns. Use it to undo a level's own shape, or an off-column drag.
cmd-delete | remove the level | Deletes the current level and the outputs only it used. You land on the level below, or the new lowest one. The only level cannot be removed.
cmd-3 | 3D view on or off | Opens or closes a 3D view beside the map, for looking only. Drag in it to turn the view. Use it to see how the levels sit above one another.
g | new value -- type its name | Starts a value: type its name, then a range if not 0 to 1, such as distance 0 10, and press return. Every node starts at the bottom of the range.
j J | next / previous value | Picks the next value (j) or the one before (J) as the one to edit. Use it when the map carries more than one value, such as distance and brightness.
; ' | value down / up 5% (shift 1%) | Steps the picked value of the selected nodes on this level, down (;) or up ('), by a twentieth of its range, or a hundredth with shift.
z | rename or re-range the value | Opens the picked value's name and range for editing. Numbers that fall outside a new range are brought inside it. Use it to rename or re-range a value.
G | remove the value | Deletes the picked value from every node on every level. Use it when a value is no longer needed. Undo brings it back.
space | hold to audition | Hold space to listen: dragging moves the listening point and never a node, and the faders show every output at that point. Release to go back to editing.
v | lock audition on or off | Keeps auditioning on without holding space, so the mouse moves the listening point until you press v again. Use it to explore the map with a free hand.
cmd-z | undo | Takes back the last change to the map. Press it again to go back further. Use it whenever an edit was not what you meant.
shift-cmd-z | redo | Puts back a change that undo took away. Use it after stepping back too far.
cmd-s | save | Saves the map and its outputs as a pair of files, asking for a name the first time. Use it often.
shift-cmd-s | save as | Saves the map and its outputs as a pair of files under a new name, leaving the old files alone. Use it to keep a version.
cmd-o | open a pair | Opens a saved map. Choose either file of the pair and both are loaded. Use it to carry on with earlier work.
cmd-r | use a rig | Moves the map onto a rig, a saved set of outputs with their channels and trims. Bindings follow by output name. Refused if the rig lacks one of them.
shift-cmd-r | save the outputs as a rig | Saves the map's outputs, with channels and trims, as a rig file that another map can use. Use it to reuse one speaker setup.
cmd-n | new empty map | Starts a new empty map to build from nothing. Undo takes you back to the map you had.
cmd-e | the example map | Loads the example map in place of this one, as a place to learn from or try things out. Undo takes you back to the map you had.
shift-cmd-e | the octahedron: two levels touching | Loads an example with two levels that meet at their rim, forming a closed shape. Use it to try levels that touch. Undo takes you back.
ctrl-cmd-f | full screen | Switches the window between full screen and its usual size. Use it for more room for the map and the keys.
cmd-+ cmd-- | text size | Makes the text one size larger or smaller. A bigger window gives more room, not bigger letters. Use it to read the panel comfortably.
? | every key; again: hide keys; again: back | Shows this page of every key. Press it again to hide all the keys and the status so the map fills the window, and a third time to bring them back.

## git status
    M Makefile
     M PLAN-round3.md
     M README.md
     M ROADMAP.md
     M example-editor/src/ofApp.cpp
     M example-editor/src/ofApp.h
     M ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp
     M ofxManifoldEditor/src/ofxManifoldEditorKeys.h
     M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.cpp
     M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.h
     M tests/check_panel.cpp
     M tests/gates.txt
    ?? docs/briefs/2026-12-21-3B-6h-build.md
    ?? ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h
    ?? docs/briefs/2026-12-21-3B-6h-build-report.md

## Text fixes

- Explanations for the 11 keys in ofxManifoldEditorKeyHelp.h (place, box, join, rotate, bindall, silence, autooutput, movelevel, removelevel, audition, lock) replaced with the brief's exact text. No other explanation changed.
- README.md: the example-editor passage no longer says "`s` and `l` to save and load"; "`d`" is now "`D` ... selected nodes, `d` ... picked outputs"; the levels paragraph describes the mirroring auto-output (`front-2`). Both paragraphs rewrapped to 80 columns.
- tests/gates.txt: no anchor changed. The "A key has no explanation" anchor is `{"audition",`, the id line, which is unchanged.
- make test: last line "all suites green", log at /tmp/3b6h-text-fixes.log (exit 0; 62/62 GREEN, 138/138 GREEN, 52/52 GREEN).
- Gate: the brief names "an explanation is missing", but no gate has that name. `--only "an explanation is missing"` selects 0 of 689 and exits 0. The gate is named "A key has no explanation"; `--only "A key has no explanation"` ran it: "[687] A key has no explanation: caught", 1/1 caught in 25 s.
- git status --short:
     M Makefile
     M PLAN-round3.md
     M README.md
     M ROADMAP.md
     M example-editor/src/ofApp.cpp
     M example-editor/src/ofApp.h
     M ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp
     M ofxManifoldEditor/src/ofxManifoldEditorKeys.h
     M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.cpp
     M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.h
     M tests/check_panel.cpp
     M tests/gates.txt
    ?? docs/briefs/2026-12-21-3B-6h-build-report.md
    ?? docs/briefs/2026-12-21-3B-6h-build.md
    ?? docs/briefs/2026-12-21-3B-6h-text-fixes.md
    ?? ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h
