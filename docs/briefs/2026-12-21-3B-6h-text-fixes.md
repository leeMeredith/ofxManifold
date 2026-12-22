# TEXT FIXES 3B-6h: exact replacements from the chat's review

The uncommitted changes in git status are the 3B-6h build, described in
docs/briefs/2026-12-21-3B-6h-build-report.md. Keep them all. No plan step is
needed: the wording below is exact, so use it as written. Do not commit.

1. In ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h, replace the
explanation of these keys (find each id from its keys in keyMap,
ofxManifoldEditorKeys.cpp). Change no other explanation.

click empty (place):
Puts a new node where you click, on the grid when one is on. If nodes are selected, the click only clears the selection. Refused inside a region: unjoin it first.

drag empty (box):
Drag across empty space to select every node inside the rectangle. Start it with shift held to toggle instead: selected nodes come out, the others go in.

f (join):
Joins three or more selected nodes into one region, the area where the point blends between them. Refused if it would overlap another region; shared edges are fine.

e r (rotate):
Turns the grid by 5 degrees, or 1 degree with shift: e one way, r the other. Use it to line the grid up with a room or stage that is not square to the window.

B (bindall):
Connects each selected node to every output at once, equally, keeping the node's fill. Use it for a spot where every output should respond.

C (silence):
Sends the selected nodes' share to silence on this level, on purpose, so they feed no output. Use it where everything should fade out as the point comes near.

p (autooutput):
Turns on or off giving every new node an output of its own. On, a placed node works at once. Off, new nodes feed nothing until you bind them.

i k (movelevel):
Moves the whole current level, with every node on it, up (i) or down (k) by 0.05, or 0.01 with shift. Use it to space the levels apart or closer.

cmd-delete (removelevel):
Deletes the current level and the outputs only it used. You land on the level below, or the new lowest one. The only level cannot be removed.

space (audition):
Hold space to listen: dragging moves the listening point and never a node, and the faders show every output at that point. Release to go back to editing.

v (lock):
Keeps auditioning on without holding space, so the mouse moves the listening point until you press v again. Use it to explore the map with a free hand.

2. In README.md, the example-editor section and the levels paragraph after
it. Find each by its words; it may be wrapped over lines. Rewrap to the
file's width.
- Replace: ⌘N for an empty map, `s` and `l` to save and load.
  With: ⌘N for an empty map.
- Replace: `d` makes a derived output.
  With: `D` makes a derived output that sums the selected nodes, `d` one that
  follows the picked outputs after their faders.
- Replace: with auto-output on, each node of the new level gets an output of
  its own (`N-2`, `E-2`), so every level puts out its own numbers
  With: with auto-output on, the new level mirrors the one it is copied from:
  a node that feeds its own output gets one of its own there (`front-2`), a
  node that feeds others feeds their copies, and a silent node stays silent,
  so every level puts out its own numbers

3. If a mutation gate's anchor in tests/gates.txt quoted a text you
changed, update the anchor to the new text.

4. Run make test, logged to a new /tmp file: it must end "all suites
green". Then run only the gate "an explanation is missing" with
python3 tests/run_gates.py --only; it must be caught.

5. In the report file, update the 11 changed lines in the "Every key" list,
and add at the very end a section headed "## Text fixes" (under 20 lines):
what changed, the last line of the make test log and its path, the gate's
result, and git status --short. Then say: REPORT WRITTEN.

If git status shows a changed file the build report does not list, other
than this brief, stop and say so before editing anything.
