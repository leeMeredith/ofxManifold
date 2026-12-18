# RECON 3B-6r report: what the editor does today
Read-only. Nothing built or run. Paths: E = ofxManifoldEditor/src, OA = example-editor/src/ofApp.cpp.

## 1. Binding curves
- Drawn each frame by drawLinks, MapView.cpp:154 (called :409), from linkLines(), Model.cpp:2219. Arcs: arcControl :2187, linkPoint :2276.
- A line is made only for a link of kind Output where the output's OWNER NODE exists and is not the sender: `to = ownerOf(targetName)`, skipped if InvalidNode or self (:2233-2234).
- ...and only if the sender or the owner is SELECTED (:2235-2236; the editor passes the selection, or s.linked, MapView.cpp:168).
- ownerOf (Model.cpp:85) = a node whose name equals the output name, or "name-<digits>[_<digits>]" (owns(), :57-74).
- loadExample's outputs are front/left/right/rear (Model.cpp:180-183). No node has those names, so ownerOf finds nobody and O's four bindings draw nothing. (O needs to be selected too.)
- A node placed by click gets an output named after itself (giveOutputs, :444-455, comment :437). Binding another node to it with b gives a link to an owner node, so a curve. loadRoom does the same: outputs named FL/FR/RL/RR (:213).
- The derived "sub" is not DestKind::Output, so it never draws.

## 2. Region checks today
- Build (addRegion, src/core/ofxManifold2D.h:97 -> Region::invalidReason, src/core/ofxManifoldRegion.h:262-275): unknown node (:100); fewer than 3 nodes; repeated node; self-intersecting ring; area below kAreaEpsilon. Non-convex is accepted (2D.h:95).
- f: Model::joinUnchecked, Model.cpp:1147. Needs 3+ nodes (:1148); refuses the same node set as an existing region (:1159-1169); then addRegion's checks (:1171). F (joincells, :800-812) skips cells already joined; a failing addRegion is silently dropped (:811).
- Move (Model::move, :1078): refuses a node leaving the map (:1082-1094). Plain map: setNodePositions, 2D.h:330-375. For each touched region it refuses a flipped winding, an area below epsilon, or (4+ nodes) a self-crossing ring; all-or-nothing. Shaped map or this-level-only: Levels slice checks (faultText "a region would cross itself", Model.cpp:897; calls :1070, :1104, :1120).
- validate() (2D.h:467), run by refreshTopology (Model.h:425), REPORTS only: nodes on a region edge (T-junction), orphan nodes, duplicate regions, non-convex regions. It refuses nothing.
- DO NOT EXIST: any check that a new or moved region crosses or overlaps ANOTHER region (overlap is allowed by design, 2D.h:152); any check that a node lies inside a region it does not belong to, on creating a region, moving a node, or placing; l's layout checks only map bounds and "a node already in the way" (:665-671).

## 3. Placing
- Model::place, Model.cpp:414. Checks off-map (:416-418, silently nothing) and occupied (:420; occupied() :395-408: same grid cell, or within 0.01 on a free grid). Nothing about regions. The click calls it on release, OA:504-509, only if nothing was selected when the press began (:393, :509).

## 4. Listening point
- Mouse: press OA:376-378 and drag OA:440-441 set `auditionPoint = renderer->toManifold(screen)` (renderer.h:101-110). Not clamped: no limit at either site or in toManifold, so a point outside the square 0..1 is possible. (Evaluation then reports inside == false.)
- Up/down: OA:898-900 sets glideDir; each frame OA:112 calls glide() (E/ofxManifoldEditorListening.cpp:25-28) = z + dir*rate*dt. No clamp. levelReached (:22) clamps only the level index. (example-osc does clamp u to 0..topLevel, osc ofApp.cpp:185, 842, 855.)
- A limit would go: x/y at OA:378 and :441 (one clamp helper); z in glide() or OA:112.

## 5. Selection
- Drag box: press on empty space starts it (OA:385-395); release, OA:512-523, selects every node whose screen position lies in the rectangle, via selection.addFromBox (Selection.cpp:28).
- Shift-click toggles one node: OA:399-401, selection.toggle(hit) (Selection.cpp:22). It starts no move.
- Shift does not change the box. On empty space a press without shift clears first (OA:394); with shift it keeps the selection, and the box then adds to it. The box code never reads shift.

## 6. Player points (example-osc)
- Stored: `std::vector<PlayerPoint> points`, example-osc/src/ofApp.h:216 (struct :176-215); `chosen` index :217. The a key calls addPoint(), osc ofApp.cpp:206: max 16 (:208), at the mouse (:212-214), starts as Moving::Follow of the point before (:215).
- Evaluated: each point has its own Evaluator (ofApp.h:201). smooth() (osc ofApp.cpp:580) calls heardAt(p) (:697) then chartLevels3D(...) (:582-583) and stores p.heard (:592).
- NOT combined. frameNow() (:756): the main /manifold outputs, /position and values come from points.front() only (:759, :786-791). Points 2+ go into f.more, each its own levels list (:795-803) -> sent under /point/<n>/ (ofApp.h:43-45). SuperCollider decides what each sounds like.

## 7. Names
- Node name: Node::name, src/core/ofxManifoldTypes.h:60-61, plus the lookup byName_ in Manifold2D (2D.h:601, set in addNode :84-88; findNode :143). Output name: Mapping::targetNames_ (ofxManifoldMapping.h:677) plus targetsByName_; read by targetName() (:266).
- Renaming: NONE for a node or an output. Model, Mapping and Map3D have no rename or setName for either; Manifold2D has no setter, so no way to update byName_. Only existing renames: Map3D::renameValue (Map3D.h:400, for values) and aggregator names set at creation (Mapping.h:405, 424, 452).
- Files: nodes are written as "id" (src/io/ofxManifoldSerialize.h:56), read at :152-157. Bindings refer to nodes BY NAME (Serialize.h:15-17; written :306, :414; 3D :182). Outputs by "name" (write :340; read :443-448). Derived by "name" (:318, :358; read :476-480). Values by name (Serialize3D.h:102, read :350). Editor pair "<name>.json" + "<name>-outputs.json", ofxManifoldEditorFiles.cpp:57-78, 140-160 ("outputs refer to nodes by NAME", :157).
- Implication: a node name is the pairing key for its output (ownerOf, Q1) and for bindings in files. A rename must change both together, or the curve and the file links break.

## 8. Keys
- Table: OA:541-613 keyId() (mapping), :541-566 command combos; panel entries in E/ofxManifoldEditorKeys.cpp.
- Letters used (either case counts as used where listed): a b B c C d D e E f F g G h H i I j J k K l L m M n N o O p q Q r R s S t u v w W x y Y z. Lowercase: all 26 are used.
- Unused shifted letters: A, P, T, U, V, X, Z. (Z/S/R/E/O/N only with command.)
- V is free: lowercase v is "lock" (OA:596), and 'V' is in no case and no key== test (grep).

Not found: (a) any caller of a Model-level node or output rename; none exists. (b) The release drag-box in the Level view (LevelView.cpp) was not read, only the map. (c) Whether the Levels slice check also catches a region-vs-region crossing: not read (Levels code is outside the files listed). (d) Whether anything downstream clamps auditionPoint or auditionZ (floorAt, listenStart): not read.

Verified: read the code above with rg and sed; the line numbers are from those reads. Nothing built, run or committed.
Not verified: any runtime behaviour, e.g. that O really shows no curve when selected, or what an off-map listening point sends.
