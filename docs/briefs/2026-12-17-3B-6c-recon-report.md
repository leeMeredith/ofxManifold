# 3B-6c recon report: what a "regions never overlap" rule would touch

Read-only. Paths: `M` = ofxManifoldEditor/src/ofxManifoldEditorModel.cpp; `R` = src/core/ofxManifoldRegion.h; `2D` = src/core/ofxManifold2D.h; `L` = src/core/ofxManifoldLevels.h. Model.cpp is `M`; it is not under src/.

## 1. Geometry helpers
- Segment intersection: `segmentsCross` R:92, eps kRingEpsilon 1e-9 (R:55). Touching is NOT crossing: it needs all four orientations nonzero, so a shared endpoint, a point on an edge, or collinear overlap all return false.
- `ringSelfIntersects` R:107 skips adjacent edges. Winding: `ringArea2` R:58 (sign = winding; 2x signed area). `ringIsConvex` R:75 (eps 1e-9). `cross2` L:837. Region validity: `invalidReason` R:262.
- Point in polygon: `ringContains` R:219. A point within kEdgeEpsilon 1e-6 (Types.h:52) of an edge counts as INSIDE, then a crossing-number test. So a shared edge or corner is "inside" both regions.
- Node on an edge: `onSegmentInterior` 2D:584, kCollinearEpsilon 1e-5 (2D:33); endpoints excluded. kAreaEpsilon 1e-6 (Types.h:49).
- No helper exists for region-vs-region, segment-vs-ring or ring-inside-ring.

## 2. The overlap comment, and what relies on it
- 2D:153: "Overlapping regions are permitted by design in an arbitrary node network (architecture doc 8.3), so containment is not unique. First hit wins..."
- Relies on it: `evaluate` 2D:162 and `evaluateMoved` 2D:209 (first hit, hint first); Evaluator hysteresis, Evaluator.h:22; Smoother.h:23 (overlap pop).
- Tests and examples that depend on overlap: manifold.vec:126-142 (fixture "overlap", hysteresis TRACKs) and :93 (identical regions); run_manifold.cpp:328; example-basic buildOverlap (ofApp.cpp:67, key 3, a lens of two triangles).
- The ringContains eps note (R:~215) expects shared boundaries. The Levels code does not rely on overlap.
- A rule that refuses overlap would invalidate the "overlap" fixture and example-basic key 3. It would need a decision on whether they stay as legacy files.

## 3. SliceFault::Crossing
- It tests one region against ITSELF: `Levels::unsound` L:430, at L:476-477, `ringSelfIntersects(ringAt(r, j))` for regions with more than 3 nodes, at each of kSliceSteps (L:267) slices.
- Nothing there compares two regions. The other kinds are Flat/TurnedOver (L:472-473) and Folded (L:504).

## 4. Paths that create a region (refusal style: lower-case text, often "refused: ...", shown via Result)
- f: `joinUnchecked` M:1147. Refusals: "select at least three nodes to join" (:1149), "those nodes already form a region" (:1169), "refused: <lastRegionError> (in click order)" (:1172). Wrapped by `join` M:935 (`soundly`).
- F: `joinCellsUnchecked` M:781. A failing `addRegion` in the `add` lambda (:806-812) is silently dropped. Refusals: "pick a square, triangular or polar grid first" (:784), "those cells are joined already" or "no whole cell among the selected..." (:~843). Wrapper `joinCells` M:938.
- l/L: `layoutUnchecked` M:680. Its `addRegion` at :701 ignores the result. Nodes are placed first (:691), so a late failure would leave nodes behind. `planLayout` refuses all or nothing: "refused: the <what> would run off the map" and "refused: a node is already in the way" (:~665-671). Wrapper `layout` M:942.
- Loaders `loadExample` M:145, `loadRoom` M:203, `loadOctahedron` M:230 call `addTriangle`/`addRegion` and ignore the result. They report nothing.
- File load: Serialize.h:208, "region rejected: <reason>" (also "region references unknown node: <name>", :201). Serialize3D.h:314-316, "unsound: ..." (a levels check). Files.cpp:152 shows "open failed: <error>" and sets refused.
- Level copy: `Levels::copyLevel` L:553, `Map3D::copyLevel` Map3D.h:82 and :148, `newLevelUnchecked` M:~1768. It creates NO regions; regions live on the one floor plan. Refusal: "no room for a new level above/below -- <nodes> would pass the level next to it".
- Also: 2D:425 and 2D:453 rebuild regions after a node or region removal. They cannot add overlap.

## 5. Paths that move nodes in x/y
- `Model::move` M:1078. The leave-the-map check is at :1082-1094 ("move refused: <node> would leave the map on level N"). Then three branches:
  - this-level-only: `map_.setOffsets` M:1104 -> `Levels::setOffsets` L:531 -> `attempt` L:518. `attempt` copies the levels, checks `unsound`, and restores on failure.
  - shaped map: `Map3D::moveColumns` Map3D.h:182. It calls `setNodePositions`, then `unsound`, then puts the nodes back.
  - plain: `setNodePositions` 2D:330-375. A ring check on the FINAL shapes (:364-366); the nodes are restored in reverse (:368). All or nothing.
- `shapeLevel` M:981 -> setOffsets :1050; `unshape` M:~1060 -> :1070. Faults are worded by `faultText` M:~890-900.
- Where a new check goes (proposal): one overlap test over final ring positions, called (a) in `setNodePositions` beside :364, and (b) in `Levels::unsound` L:430, at each slice. Then setOffsets, attempt, moveColumns and `soundly` (M:906) all inherit their rollback. `soundly` only runs on a shaped map (:907), so the plain-map check has to be in `setNodePositions`.

## 6. Placing
- `Model::place` M:414 -> `placeAt` M:433 -> `manifold_.addNode`: one node on the floor plan for every level. There is no per-level record: height defaults to the level base (L:95-98), and the offset to (0,0) (L:~270). It lands at the same x,y on every level, a shaped one too.
- `giveOutputs` M:~445 adds an output per level. A placement check therefore needs each level's ring positions (`Levels::place` L:302), not just the floor plan's. Off-map placement is silent; an occupied spot refuses with "a node is already there" (:~420).

## 7. Load warnings
- `validate()` 2D:467 -> `refreshTopology` Model.h:425, called from `Model::adopt` M:295. File load goes Files.cpp:132-190 -> `model.adopt`.
- The UI reads `topology()` ONLY at KeyPanel.cpp:212, for orphans (grey line). T-junctions, duplicates and non-convex regions are not shown anywhere I found.
- The one path a warning could take: the `note` appended to the "opened ..." message (Files.cpp:170-184, `r.refused = true` colours it red, KeyPanel.h:27 and .cpp:238). The existing outputs-refused note already does this on a successful load (:172-175).

## 8. Tests for a refused 2D region change
- run_manifold.cpp (MOVE, :290-320): manifold.vec:39 `MOVE move_across ANALYTIC A 0.65 0.8 0`. The trailing 0 means "expect refused"; it also checks the node did not move (:316-320).
- reference_editor.py: `move` :710, refusal :732. Vector: editor.vec:2490-2491, `DO move n0 0.9 0.9` then `EXPECT 0 1 "move refused: a region would invert, flatten or cross itself"`. Join: editor.vec:64 (click order that crosses itself).
- reference_levels.py: the oracle `crosses` :521, "CROSSING" :469. Vector: levels.vec:56 `STACK moved_refused ... MOVE 1 -0.25 =REFUSED:0`. These are height refusals (level crossing), not region overlap.
- No reference model computes region-vs-region overlap. All three reference suites would need a new oracle.

Not found: any existing region-vs-region test or helper; any UI that shows T-junctions, duplicates or non-convex regions; whether the example-regions fixtures and the saved maps under tests/fixtures overlap (not checked; example-regions/ofApp.cpp:58 says its own four do not).

Verified: read the code and tests named above, with grep and sed; line numbers are from this tree. A "~" marks a line I took from a range rather than reading it exactly.
Not verified: nothing was built or run. The "where a check would go" parts are a proposal, not tested.
