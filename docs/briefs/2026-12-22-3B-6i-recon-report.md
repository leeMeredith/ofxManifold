# 3B-6i recon report: what permanent ids would touch (read-only, 2026-12-22)
Read only: the last 60 lines of PLAN-round3.md, the second D-013 (blend), the listed folders, tests/fixtures,
tests/vectors. Not read: ofxManifold.md, tests/gates.txt, other DECISIONS. Nothing built or run.
Paths are relative to the addon root. "Model.cpp" = ofxManifoldEditor/src/ofxManifoldEditorModel.cpp.

## 1. IDs in memory
All four are positions in a list. None is stored on the thing it names.
- NodeID: index in Manifold2D::nodes_ (src/core/ofxManifold2D.h:85-86). removeNodes (:397-432) rebuilds the list; every node after a removed one moves down, and the old-to-new table comes back as `remap`. A level insert changes no NodeID. Held across a removal by:
  - Regions: rings rebuilt from `remap` (:415-426); a region that loses a vertex is dropped whole.
  - Bindings and derived-output node sources: Mapping::remapNodes (src/mapping/ofxManifoldMapping.h:618-643).
  - Heights and places per level: Levels::remapNodes (src/core/ofxManifoldLevels.h:773).
  - Node values: Map3D::remapNodes (src/mapping/ofxManifoldMap3D.h:217-231).
  - The call site that does all of it: Model.cpp:1365-1367.
  - Selection: Selection.h:53 and the app's `anchor`. Nothing remaps them. The app clears the selection after delete and after undo (example-editor/src/ofApp.cpp:321-337).
  - Evaluators hold only a RegionID hint (src/core/ofxManifoldEvaluator.h:50,58). An Evaluation's weights hold NodeIDs only while in use.
- RegionID: index in regions_ (ofxManifold2D.h:117-118). nodeRegions_ (:123) holds them. removeNodes and unjoin renumber (:437). The hint above is the only other holder.
- TargetID: index in Mapping::targetNames_ (ofxManifoldMapping.h:152,172). removeOutput (:193-232) shifts later ids down in names, channels, trims, links and derived-output `outputs`. Map3D keeps one Mapping per level with the same target order (Map3D.h:267-275). Held by:
  - Model::currentOutput_ and outputSel_, fixed by afterOutputRemoved (Model.cpp:1830-1844). Also carried by name across a rig (Model.cpp:1449-1470).
  - LinkLine.output (Model.cpp:2419), and Link.id / Aggregator.outputs in every level's Mapping.
  - A level insert changes no TargetID. Outputs are shared by all levels.
- LevelID: std::size_t index in Levels::levels_ (ofxManifoldLevels.h:65,849-854), kept sorted by base. copyLevel inserts at its rank by height (:579-602), so higher levels move up; removeLevel erases (:608). Map3D keeps two parallel vectors by hand, routing_ and values_ (Map3D.h:89-91,97-98,161-162,173-174,507-510). Held by:
  - Model::level_ (set at Model.cpp:1917,1951,2201,2228,2335). Listening::current (ofxManifoldEditorListening.h:76).
  - The app's `levelPress` (example-editor/src/ofApp.cpp:403,494,549).
  - Output NAMES: node-<level+1> is built from the position (Model.cpp:52-54,1993-1994). After an insert below, the names are stale.
- Values (not in your list): index in defs_ (Map3D.h:43,60-63,404-420); values_[level][value][node]. Held by Model::currentValue_ (Model.cpp:203,298,316,2104).
- Undo is a full Model copy (ofxManifoldEditorHistory.h:22-27, .cpp:20-47). Nothing inside needs remapping; only the app's selection is stale.

## 2. Every place a NAME links things
| file:line | what is linked | node / output / value / level | scope |
|---|---|---|---|
| ofxManifold2D.h:84,143 | byName_: name to NodeID; duplicates refused | node | one map |
| Serialize.h:157,201 | map file: regions list node names | node | map file |
| Serialize.h:607-615,654-662 | outputs file binding: "node" and "target" are names | node, output | between the two files |
| Serialize.h:505-533 | derived sources: output names or node names | output, node | pair |
| Serialize.h:648,662 | v1 file: addTarget(name) makes the output on first mention | output | outputs file |
| Serialize3D.h:254,266,279 | map file heights, places, values: "node" | node | map file |
| Serialize3D.h:286,350 | per-level value "value" to the declared set by name | value | map file |
| Serialize.h:617-635 | binding "level": k is a POSITION in the map file's levels array | level | between the two files |
| ofxManifoldEditorFiles.cpp:43-52,157-165 | pair linked by file base name + "-outputs.json" (fallback "-mapping.json") | file | between files |
| Model.cpp:52,58,80 | levelOutput / owns / ownLevel: owner and level read from the spelling "name", "name-N", "name-N_M" | output to node, level | one map |
| Model.cpp:106-113 | ownerOf: exact node name first, else the first node whose owns() fits | output to node | one map |
| Model.cpp:134,149,1688,1693,1982,2327,2412 | callers: outputPlaces, ownOutput, clear, copy level, remove level, links | output to node | one map |
| Model.cpp:1363-1388 | delete a node: its outputs found by owns(name) and removed if unused | output | one map |
| Model.cpp:370-378,1410,1714,1996 | name free as node AND output (freshName); "_k" suffixes | node, output | one map |
| Model.cpp:475-476 | giveOutputs: own output made only if the name is free, else skipped | output | one map |
| Model.cpp:1687,1696-1701 | clear: own output by name; "feeds it elsewhere" compared by name | output | one map |
| Model.cpp:2340-2349 | remove level: doomed outputs kept as a list of names | output | one map |
| Map3D.h:61-63,402-404 | findValue(name) | value | one map |
| Rig.h:354-368 | useRig: map entry matches rig entry on name AND kind | output, derived | between maps and rigs |
| Rig.h:381,398-401 | bindings re-pointed by output name; node-fed derived matched by name | output, derived | between maps and rigs |
| Map3D.h:323-343 | useRig for every level, all or none | output | rig |
| Rig.h:259-330 | checkAgreement: channel, kind, trim, missing, by name | output | between maps |
| Mapping.h:732-790, Rig.h:95-165 | blendMaps / NamedWeight: shares summed by output name (D-013) | output | between maps |
| OutputChart.cpp:105 | derived block matched to its aggregator by name | derived | drawing |
| NodeGlyph.cpp:116 | label is the own output's name, else the node's | output / node | drawing |
| Osc.cpp:183-187,217,261,276 | /outputs, /shape, /out/<name>, /value/<name> | output, value | between programs |
| manifold-receive.scd:553 | shape used only if its output names equal the /outputs names | output | program to program |
| tests: run_editor.cpp:50-100; reference_editor.py:614-636,2124 | state dump and Python mirror of owner | node, output | tests |
Derived-output names are not checked against output names or each other (Mapping.h:417-422 checks only the channel).
Player: no name link. The control file names points (ofxManifoldControlFile.h:119-130), not map things.

## 3. By name or by number after the change (reading, not fact)
- Stay by name: output names in blendMaps, checkAgreement, useRig, rigs, OSC (/outputs, /shape, /out/), value names in OSC, and the pair's link by file base name. These are the plan's "output names keep their meaning".
- Move to numbers: node references in regions, bindings, derived sources, heights, places, values (map and outputs files); output to owning node and level (replaces owns/ownerOf/ownLevel); value to declared value. Level references are already numbers, as positions (Serialize.h:617-635), so they only become stable ones.
- Open: derived outputs and values (names or numbers?); whether level-owned outputs ("FL-2") keep that spelling in rigs, since a rig matches only by name.

## 4. Files
Map file (version field "version"):
- Versions 1, 2, 3, 4, 5. v1 triangles only; v2 regions; v3 levels and values; v4 levels may touch; v5 nodes off their column. Written by lowest-version-that-reloads (Serialize.h:100,297,403; Serialize3D.h:22-37,70-72,95,170). The 2D map reader accepts <= 2 (loadFloor, Serialize.h:117-139), the 3D reader <= 5 (Serialize3D.h:217).
- Newer version: "unsupported version N" (Serialize.h:133-139; fixture bad_future_version.json, serialize.vec:101). A 3D file in the flat reader is refused with "opened with loadMap3D".
Outputs file:
- Versions 1, 2, 3; 3 also carries levels, derived-from-outputs and "kind": "rig". Header check: readMappingHeader (Serialize.h:674-692). Newer: "missing or unsupported version N" (fixture bad_out_future_version.json, outputs.vec:241). Unknown "kind": refused (:689-691).
Rig: always version 3, exactly 3 accepted (Serialize.h:730,756-760; fixture bad_rig_version.json).
Unknown fields: no reader walks an object's keys (the only asObject is inside the JSON class), so they are skipped silently.
No fixture tests an extra key in a map or outputs file (control/extra_key.json is the control file, which rejects them, ControlFile.h:119).
Duplicate keys are refused (ofxManifoldJSON.h:154).
Pair: the outputs file names nodes (and a level number) and the map file never names outputs. Derived sources name outputs or nodes.
A binding on a level the map lacks is refused (Serialize.h:629-634, fixture bad3_level_too_high-outputs.json).
Samples (tests/fixtures/map3_forest.json and map3_forest-outputs.json):
  node:    { "id": "n0", "position": [0.1, 0.1], "weight": 1.0 }
  level:   { "base": 0.5, "heights": [ { "node": "n2", "height": 0.8 } ], "values": [ { "value": "bright", "node": "n2", "x": 0.7 }, ... ] }
  output:  { "name": "R", "channel": 2, "trim": 0.5 }
  binding: { "node": "n0", "level": 1, "target": "L", "weight": 1.0 }   (level omitted = first; silence: "kind": "silence", no target)

## 5. Everything else that reads these files
- Only the editor's file layer reads them: ofxManifoldEditor/src/ofxManifoldEditorFiles.cpp:121 (rig),:149,:165 (pair), via openPair (example-editor/src/ofApp.cpp:1219; example-osc/src/ofApp.cpp:1535). Writers: Files.cpp:65-72,101.
- Player (ofxManifoldPlayer/src): no loader of map or outputs files. It reads <map>-control.json (ControlFile.h:92-141; path built at example-osc/src/ofApp.cpp:1544).
- SuperCollider (example-osc/supercollider/*.scd, tests/sc): no file reading of these; it receives OSC only.
- Python: tests/ref/*.py only WRITE fixtures (reference_outputs.py:317-320, reference_serialize.py:83, reference_levels.py:2020, reference_control.py:366); reference_editor.py:2489 write_as writes a pair.
- C++ tests that load: run_levels.cpp:1233,1239 (FILE3, SAVE3), run_serialize.cpp:196-233, run_outputs.cpp:614-629,739,939, run_editor.cpp:370,420-446.

## 6. OSC and the player
- Sent by NAME: output names (/outputs pairs Osc.cpp:183-187; /shape :217; /out/<oscName> :261), value names (/value/ :276), map name (from the file name).
- Sent by NUMBER: channel, point number, level count, firstLevel (index of the lowest feeding level), level heights (lowest first).
- By POSITION: /levels and /point/n/levels are in channel order (example-osc/src/ofApp.cpp:782-785); /shape lists levels in order.
- Never sent: node names, node numbers, ids of any kind.
- Effect of permanent ids: none, if firstLevel stays the level's position and output names stay. The editor's outputPlaces (via ownerOf, Model.cpp:115-141) would read the recorded owner instead of the spelling; the values sent come out the same. If level-owned names stop being renamed on insert, "FL-2" stays "FL-2" while its level moves; a receiver sees the name stay and firstLevel change.

## 7. Rigs
useRig(map, rig) (Rig.h:354-426; Model.cpp:1446-1472; Map3D.h:323-343):
- Match: every output and derived output the map has must exist in the rig with the same name AND kind, else the call is refused, naming them (sorted), and nothing changes. All levels together or none.
- Replaced: the output list, its order, channels, trims; the rig's output-fed derived outputs.
- Kept: bindings (re-pointed by name into the rig's order, silence shares included), node-fed derived outputs matched by name, derived with no channel.
- Not touched: levels, node values. The editor carries current and picked outputs across by name.
A rig is rigOf(mapping) (Mapping.h:704-723), written with no bindings (Serialize.h:722-770).

## 8. Names today
- Node: addNode refuses an existing name (ofxManifold2D.h:84). The loader refuses duplicates too (fixture bad_duplicate_node.json). So two nodes cannot share a name. New nodes get n<k> from k = nodeCount upward, skipping names taken as node OR output (Model.cpp:370-378).
- Output: addOutput refuses an existing name and a used channel (Mapping.h:170-171). addTarget instead returns the existing id (:150-151). A node and an output may share a name; that is how an own output works.
- Derived: name unchecked (Mapping.h:417-422, Model.cpp:1425,1438: "sum<ch>").
- "_2" comes from three loops: new output out<ch>_<k> from 2 (Model.cpp:1410-1412); clear() named_<j> from 2 (:1712-1716); copy level stem_<j> from 2 (:1993-1998). giveOutputs adds no suffix: a taken name means that node gets no own output (:475-476). owns() accepts a "_<digits>" tail (:58-75).
- From the code: a node named "L-2" would be found first by ownerOf (exact node match, :107-108), although owns("L", "L-2") is also true. No test for it was found.

## 9. Tests
- STATE (run_editor.cpp:50-135 dump; reference_editor.py:2124-2164) prints NAMES only: nodes, regions, outputs, links, derived, current and selected outputs, values, per-level lines. No ids, and no owner of an output.
- Counts: editor.vec has 1293 STATE lines in 110 EDIT blocks (ROADMAP says 104 and 1288; unreconciled). No other .vec file has STATE.
- (a) Only the file gains ids: 0 STATE lines change. What changes: the byte-stable tests (run_levels FILE3/SAVE3 incl. "PLAIN byte-identical to the 2D savers" :1252; serialize.vec 7 ROUNDTRIP + 2 SAVEDVERSION; run_outputs MAPROUNDTRIP/RIGROUNDTRIP) and the editor.vec file ops (12 openpair, 6 savepair, 5 saverig, 6 userig). Fixtures: 48 map, outputs, rig and bad files. If old files must open, they stay as they are; each new version needs its own new fixtures.
- (b) STATE prints ids too: all 1293 STATE lines and dump() in both languages change. The reference tracks by NAME and renumbers nothing (editor.vec header), so it would need its own ids.
- Owner by name in the reference: yes, the same rule. reference_editor.py:614-636 (regex) is the mirror of Model.cpp:58-113: exact node name first, then the first node, in node order, whose owns() fits. It is the only reference file with an owner function.

## 10. Smallest order (proposal, opinion)
1. In memory only. Give map, nodes, outputs and levels their ids and record an output's owner node and level. Keep them in step at every add, remove and level insert (Model.cpp:1355,1407,1940-2010,2290-2357). Switch owns/ownerOf/ownLevel and the "_2" loops to the record. Files unchanged; at load the owner is worked out from names (the "one last time"). STATE unchanged. Medium risk (parallel vectors).
2. New file version that writes the ids and owners; the readers fall back to names for older versions. Stop for review first: a persisted format and the D-022 rule (plain maps byte-identical) are both touched. New fixtures; round trip; bump both counters (map 5, outputs 3, rig exactly 3).
3. Bindings, heights, places, values and regions read by number in files that have ids; node names become labels (rename-ready); level insert stops renaming outputs. Names stay for output, value and OSC.
4. Optional: STATE prints ids (case b above). Not needed to go on.
Riskiest: 2. It is a format change with a one-way migration, and every older reader refuses the file.
Not found: a fixture with a level-owned output name (name-N); any Python, SuperCollider or player code that reads a map or outputs file;
any use of node names or numbers in OSC; a test of a node named like another node's level output.
Not verified: no build, no tests run; editor.vec counts by grep; the 110 vs 104 scripts gap; whether removeValue resets
Model::currentValue_; that unknown keys are skipped (read from code, not exercised); the first D-013 (duration) and other DECISIONS not read;
folders outside the list not searched; examples' drawing code only grepped for name use.