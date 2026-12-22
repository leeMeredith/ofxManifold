#pragma once

// ofxManifoldEditor — the model.
//
// A map and its outputs, and every operation an editor performs on them. The
// ONE DOOR every change goes through (DECISIONS.md D-024 D): views read
// the model and never change it, and undo -- round 2 -- snapshots here, so
// nothing can slip past it.
//
// No openFrameworks: glm and the kernel only, so it is tested with vectors like
// the kernel is. That is the point of the split. The rule that deleting a node
// takes its own output with it could previously be checked only by rewriting
// the editor's logic by hand in a separate test.
//
// Each operation returns a Result: whether anything changed, whether it was
// refused, and the message an editor would show -- as data, so a test can read
// it and any front end can display it however it likes.

#include "ofxManifoldEditorNames.h"
#include "ofxManifoldEditorSelection.h"

#include "authoring/ofxManifoldGrid.h"
#include "core/ofxManifold2D.h"
#include "mapping/ofxManifoldMap3D.h"
#include "mapping/ofxManifoldMapping.h"

#include <glm/vec3.hpp>

#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace ofxManifold {
namespace editor {

// Where an output sits in the map (round 3B-2b) -- what the shape message
// tells a receiver. Nothing musical: only what the map already says.
struct OutputPlace {
    int       level = -1;       // the lowest level whose nodes feed it; -1 none
    int       levels = 0;       // how many levels feed it
    bool      placed = false;   // has an owner node (ownerOf)
    glm::vec3 position{0.0f};   // the owner's place on the floor plan, and its
                                // height on `level` (the ground when -1)
};

struct Result {
    bool        changed = false;   // the map or its outputs changed
    bool        refused = false;   // refused; the message says why
    std::string message;           // empty: nothing to say
    float       seconds = 0.0f;    // how long an editor shows the message
};

// What pressing b would do, worked out without doing it: the key panel shows
// it before the key is pressed. bind() does not use it -- bind() builds its
// message from what it actually changed -- so the tests can check, for every
// b in every script, that the plan foretold exactly what happened.
// What l would lay out, worked out without doing it (3A-9): the preview
// draws it, and layout() does exactly it.
struct LayoutPlan {
    bool                                  ok = false;
    std::string                           message;   // what it is, or why not
    std::vector<glm::vec2>                points;    // in numbering order
    std::vector<std::vector<std::size_t>> regions;   // indices into points
};

// The triangular grid's layout sizes, 1 to kTriangleStages: an upright
// triangle of side k, and between sides k and k + 1 the next row's inner
// points -- 3, 4 (a diamond), 6, 8, 10, 13, 15 ... 36 nodes.
constexpr int kTriangleStages = 13;
int triangleStageNodes(int stage);

// The grid's cells that lie wholly on the map (round 3A-11), each its
// corners counter-clockwise: squares; or triangles, up then down; row by row
// from the bottom. On the polar grid the centre's triangles, then the
// four-sided pieces between rings, outward, up to the last whole ring. The
// map draws these and only these, and F joins them.
std::vector<std::vector<GridAddress>> gridCells(const Grid& grid,
                                                bool triangles);

// The polar grid's rings that lie wholly on the map.
int wholeRings(const Grid& grid);

struct BindPlan {
    bool        possible = false;   // false: b would do nothing
    std::string why;                // why not, when it is not possible
    bool        unbind   = false;   // true: every pair exists, b removes them
    std::size_t count    = 0;       // nodes that would change
    std::vector<std::string> silenced;   // nodes it would leave with no output
    std::string outputs;            // the selected outputs, by name

    // "bind 2 to front"; "unbind 1 from n2 -- n2 goes silent"
    std::string preview() const;
    // The message bind() should return when it carries this plan out.
    std::string outcome() const;
};

class Model {
public:
    // The model's state is PRIVATE, readable from outside only through the
    // const accessors below. Its own operations are the only code that can
    // change it -- the one door, enforced by the compiler rather than by
    // convention. An app holding the model could otherwise write
    // model.manifold.addNode() and skip every rule an operation applies; with
    // these members public, it did compile.
    const Manifold2D& manifold() const { return manifold_; }
    // The CURRENT level's bindings, with the outputs every level shares.
    // Everything written before levels reads this and sees exactly what it
    // did: a map with one level is today's map.
    const Mapping&    mapping() const { return map_.level(level_); }
    const TargetID&   currentOutput() const { return currentOutput_; }

    // The whole 3D map, and which of its levels is being edited (round
    // 3A-6). Output operations reach every level; binding operations, fill
    // and heights reach the current one.
    const Map3D&      map3d() const { return map_; }

    // The value being edited (round 3A-7), or NoValue when the map has none.
    static constexpr std::size_t NoValue = static_cast<std::size_t>(-1);
    const std::size_t& currentValue() const { return currentValue_; }
    const LevelID&    currentLevel() const { return level_; }

    // The selected outputs: shift-click on faders selects several. The
    // current output is always one of them. b binds to all of them, t and T
    // trim all of them; removing an output needs exactly one selected.
    const std::vector<TargetID>& selectedOutputs() const { return outputSel_; }

    // Placing a node also makes an output named after it, on the next free
    // channel, and binds the node to it. On by default: speaker layout is the
    // common case. Changed only through toggleAutoOutput().
    const bool&       autoOutput() const { return autoOutput_; }

    const TopologyReport& topology() const { return topology_; }

    // ---- whole maps --------------------------------------------------------

    // A fan of four triangles and a quad, with outputs chosen so every node
    // shape appears at once.
    void loadExample();
    // A room on three levels (round 3B-1): a square of four corners, FL FR
    // RL RR, on the floor at 0, the middle at 0.25 and the top at 0.5, each
    // level's corners on outputs of their own (FL, FL-2, FL-3 ...), twelve
    // in all. Made the way an editor user would: the floor, then n twice
    // with auto-output on. The floor is current.
    void loadRoom();
    // The octahedron (round 3B-2d): a diamond rim N E S W and its centre C,
    // on two levels -- the bottom starting at -0.5, the top at 0.5, C at
    // those starts, the apexes, and the rim at 0 on both, where the levels
    // TOUCH: a closed shape, taller than a regular one. Each level's nodes on
    // outputs of their own (N ... C, N-2 ... C-2), ten in all. The bottom is
    // current.
    void loadOctahedron();
    void newEmpty();

    // Take over a map and outputs read from files: a 2D pair, as one level,
    // or a 3D map. The first level becomes current.
    void adopt(Manifold2D m, Mapping mp);
    void adopt(Manifold2D m, Map3D map);

    // ---- nodes and regions -------------------------------------------------

    // Place a node at p, snapped by `grid`. `placed` receives its id.
    Result place(glm::vec2 p, const Grid& grid, NodeID* placed = nullptr);

    // l (rounds 3A-8, 3A-9): many nodes in one step, from the grid point
    // nearest p. On the polar grid, `size` rings from the one nearest p
    // inward: one node per spoke on each, numbered clockwise from the spoke
    // nearest the front (up), outermost first; joined as four-sided pieces
    // between rings and the innermost ring whole -- or, when they reach it,
    // the centre last, joined to the innermost ring as triangles. On the
    // square grid a size x size block centred there, numbered row by row
    // from the front-left, joined as squares. With `triangles` (the
    // triangular grid) an upright triangle of stage `size`, placed so its
    // middle is nearest p, numbered row by row from its point. Each node
    // placed as a click places it, its outputs taking one run of channels
    // per level. All or nothing: refused on the free grid, at the polar
    // centre, past it, off the map, or on a node. `placed` receives the new
    // nodes, in their order.
    LayoutPlan planLayout(glm::vec2 p, const Grid& grid, int size,
                          bool triangles) const;
    // `join` false (L, round 3A-11): the nodes only, to thin out before F.
    Result layout(glm::vec2 p, const Grid& grid, int size, bool triangles,
                  std::vector<NodeID>* placed = nullptr, bool join = true);

    // F (round 3A-11): join the grid's whole cells among the selected nodes
    // -- every cell (gridCells) whose corners are all selected nodes on the
    // grid. On the polar grid, a ring whose every spoke is selected, with
    // nothing selected wholly inside it, is joined whole. Cells already a
    // region are skipped.
    Result joinCells(const Selection& sel, const Grid& grid, bool triangles);

    // The nodes on the grid lines through the grid point nearest p, by name
    // (round 3A-11): on a lattice its row and column, and on the triangular
    // grid the third direction; on the polar grid its ring and its spoke.
    // The map highlights them while a node is being placed or moved.
    std::vector<NodeID> linedUp(glm::vec2 p, const Grid& grid,
                                bool triangles) const;

    // Move nodes as ONE operation, all or nothing (setNodePositions).
    // No node's place may leave the map (round 3B-5h): a move that would
    // carry one off it, on any level, is refused whole.
    // Each pair is a node and where it should be ON THE CURRENT LEVEL. With
    // "this level only" off, its column moves -- every level's copy with it,
    // each as far off its column as it was. On (round 3B-5d), only its place
    // on the current level moves. Refused, nothing changed, if the floor plan
    // or any slice between two levels would be left broken.
    Result move(const std::vector<std::pair<NodeID, glm::vec2>>& moves);

    // ---- a node's own place on a level (round 3B-5d) --------------------
    //
    // "This level only": while on, moving nodes moves them on the current
    // level alone, off their columns. Not saved: it is how the editor is
    // being used, like auto-output.
    bool   thisLevelOnly() const { return thisLevelOnly_; }
    Result toggleThisLevel();
    // Where a node is on the current level: its column plus its offset.
    glm::vec2 placeOf(NodeID n) const {
        return map_.levels().place(manifold_, level_, n);
    }
    // The selected nodes on the current level brought in toward (-1) or out
    // from (+1) their own centre there. Two or more nodes.
    //   The grid free: 5% a step (1% fine); out and in undo each other
    //   exactly.
    //   A grid on (round 3B-5h): by the grid -- far enough that the node
    //   farthest from the centre moves one grid step, the rest in
    //   proportion, and every node then on the grid point nearest where
    //   that puts it. Refused if two would land on one point, or on a point
    //   another node of this level has.
    // Refused, nothing moved, if any node would leave the map -- 0 to 1 each
    // way, the edge a node is placed within -- or a slice would break.
    // Refused as well if a region would come to share area with another on
    // any level that it did not share with before (3B-6c-2b).
    Result shapeLevel(const Selection& sel, int direction, bool fine,
                      const Grid& grid);
    // The selected nodes on the current level back over their columns.
    Result unshape(const Selection& sel);
    // Regions that share area, on any level, worded for a note on opening a
    // file: the first pair and how many more. Empty when none do.
    std::string overlapNote() const;
    // The current level's own plan (round 3B-5e): the floor plan with every
    // node where it is on this level. What the map draws and the mouse
    // picks from; on a map with no node off its column, the floor plan.
    Manifold2D levelPlan() const;
    // The floor plan's evaluation of (x, y) in the slice at height z: what
    // the views' halos and the listening functions take. Fed to
    // levels().evaluate() with the same z it gives weigh()'s weights.
    Evaluation floorAt(glm::vec3 p, RegionID hint = InvalidRegion) const;
    // The weights at a point, through the floor plan at its own height.
    Evaluation3D weigh(glm::vec3 p) const { return map_.evaluate(manifold_, p); }

    Result join(const Selection& sel);
    Result unjoin(const Selection& sel);

    // Remove the selected nodes. NodeIDs are renumbered afterwards, so the
    // caller must clear any selection it holds.
    Result remove(const Selection& sel);

    // ---- outputs -----------------------------------------------------------

    Result newOutput();
    // A derived output summing the selected NODES -- before every fader,
    // following the map (D).
    Result newDerived(const Selection& sel);
    // A derived output summing what the selected OUTPUTS send -- after their
    // faders, following the mix (d; PLAN-round3.md decision A). Refused with
    // no output picked.
    Result newDerivedAfter();

    // Move the map onto a rig (cmd-r): the rig's outputs, channels, trims and
    // after-fed derived outputs; bindings following by name. Refused, naming
    // what the rig lacks or holds as a different kind, changing nothing. The
    // current output stays current if the rig has it; the picked outputs
    // keep those it has.
    Result useRig(const Mapping& rig, const std::string& name);
    // Toggle the selected nodes' binding to the CURRENT output.
    //
    //   if every selected node already feeds it  -> unbind them all from it
    //   otherwise                                -> bind the ones that don't
    //
    // Nodes already bound are left alone, so pressing it twice never feeds an
    // output double -- binding ADDS weight, and the old key did exactly that.
    // Each node keeps its fill through the change. A node whose last output
    // is unbound becomes cleanly null, with no stray silence binding left.
    Result bind(const Selection& sel);
    BindPlan planBind(const Selection& sel) const;
    // Step each selected node's fill: how much of its share reaches its
    // outputs. `direction` +1 up, -1 down; 5% a step, or 1% when `fine`.
    // A step lands on the next multiple of its size in its direction, so a
    // node fine-tuned to 73% goes to 70% on a coarse step down, not 68%. The
    // floor is 1%: fully silent is clear(). The same step for every shape --
    // a node feeding four outputs moves exactly as far as one feeding one.
    Result stepFill(const Selection& sel, int direction, bool fine);

    // Bind each selected node to EVERY output, equally, keeping its fill.
    Result bindAll(const Selection& sel);

    // c (round 3A-10): the selected nodes back to their own output on this
    // level -- every other binding gone, fill 100%, as when placed. Its own
    // output is the one named for this level (P, P-2 ...), else one named
    // after it that it feeds on no other level. With none, one is made if
    // auto-output is on; if it is off the node is left as it was, and named.
    Result clear(const Selection& sel);

    // C (round 3A-10): the selected nodes silent on this level, on purpose.
    Result silence(const Selection& sel);
    // tab: the next output; shift-tab (3A-11): `step` -1, the one before.
    Result cycleOutput(int step = 1);

    // Make `t` the current output, as clicking its fader does. Through the
    // model like every other change, so nothing edits its state from outside.
    Result pickOutput(TargetID t);

    // Shift-click on a fader: add it to the selected outputs, or take it
    // out. The last output selected can't be taken out, so there is always
    // a current output once any exist.
    Result toggleOutput(TargetID t);
    Result trimCurrent(float dB);
    // The one picked output to the speaker before (-1) or after (+1) its own
    // (3B-4b): its channel down or up one. Whatever was on that channel -- an
    // output or a derived output -- takes the one it left, so speakers placed
    // out of order are put right a step at a time, and no channel is lost.
    Result stepChannel(int dir);
    Result removeCurrentOutput();
    Result toggleAutoOutput();

    // ---- levels (round 3A-6) -------------------------------------------------

    // Up (+1) or down (-1) a level. Not an undo step, like picking a fader:
    // nothing about the map changes. Says where it landed, or that there is
    // nowhere to go.
    Result switchLevel(int direction);

    // n and N: a new level above or below the current one, a COPY of it --
    // heights, bindings, values. Halfway to the next level, or a quarter of
    // the map beyond the end one. It becomes current. Refused, naming the
    // nodes, if any copy would pass a level next to it.
    Result newLevel(bool above);

    // The same, and the names follow the levels (3B-6a-2). While names are
    // private (NameUse::Private) and auto-output is on, the automatic names
    // are renumbered in the same step (front-2 moves up to front-3 when a
    // level goes in below it), and the message says so if an output that was
    // already there was renamed. With auto-output off nothing is renamed.
    // Relied on, nothing is renamed; if the names then do not match their
    // levels the message starts "names kept, T renumbers: ".
    Result newLevel(bool above, NameUse use);

    // The node whose own output this is, as RECORDED (3B-6i-1), else
    // InvalidNode: an output made with o, or one whose node was deleted, has
    // none. Link lines land on it, and a new level redirects links to it
    // (3A-9). Names are not read here; see deriveOwners.
    NodeID ownerOf(TargetID output) const;

    // The level it is that node's own output on, as recorded, else none.
    std::optional<LevelID> ownerLevel(TargetID output) const;

    // Round 3B-2b. Each output's place, by TargetID: which levels feed it,
    // and where its owner node is. The shape message carries it.
    std::vector<OutputPlace> outputPlaces() const;

    // The node's own output on the current level -- FL-2 for FL on level 2:
    // the one recorded for that node and level (ownOutputOn), if it feeds it
    // here; else InvalidTarget. Its name on the map is drawn in that colour.
    TargetID ownOutput(NodeID node) const;

    // How the node is named on the map and in the point's readout: by its own
    // output on the current level -- FL-2 on level 2 -- or, with none there,
    // its own name.
    std::string levelLabel(NodeID node) const;

    // ---- names (3B-6a-1) ------------------------------------------------------

    // Z on a node: the node renamed, and with it the outputs it owns whose
    // names are still its own (its name, or its name with -N or -N_M: that
    // part is replaced and the ending kept). An output it owns under another
    // name was named by hand and stays. Everything is checked first; if
    // anything cannot be done, nothing is changed. Refused: an empty name, a
    // space or # * , / ? [ ] { }, an ending that says a level, another node's
    // name, an output's that is not its own, and any new name an output would
    // take that is taken. The same name again changes nothing and is not an
    // undo step. Ids, bindings, heights, values and owners stay as they were.
    // `use` says whether names may be relied on outside; if so, and faders
    // follow, the message starts "update rigs and OSC: ".
    Result renameNode(NodeID node, const std::string& name, NameUse use);

    // Z with no node selected: one output renamed, its owner staying. Refused
    // as above, for an output: another output's name, a derived output's, a
    // node's that is not its owner. Its own automatic name (its owner's name
    // on level 1, else with -N for its level) is always allowed, and makes it
    // follow its node again.
    Result renameOutput(TargetID output, const std::string& name, NameUse use);

    // Is this output's name not one its owner's name says (named by hand)?
    // False for an output with no owner.
    bool namedByHand(TargetID output) const;

    // y and h: each selected node's height on the current level steps by
    // 0.05, or 0.01 when `fine`, landing on the next multiple of the step
    // above the level's start, as fill does. All or nothing: refused, naming
    // the nodes, if any would pass the level above or below. Reaching it is a
    // touch, and allowed (3B-2d).
    Result raise(const Selection& sel, int direction, bool fine);

    // A click on a level's dot (round 3A-6b): that level becomes current.
    // Not an undo step, like up and down.
    Result goToLevel(LevelID k);

    // Move a whole level -- its start and every node on it, bends kept -- so
    // that it starts at `base`; it becomes current. Dragging its dot ends in
    // this. All or nothing: refused, naming the nodes, if any would pass the
    // level above or below, or if its start would pass a neighbour's.
    // Reaching either is a touch, and allowed (3B-2d).
    Result moveLevel(LevelID k, float base);

    // i and k: the current level's start steps by 0.05, or 0.01 when
    // `fine`, landing on the next multiple as heights do; every node with it.
    Result stepLevel(int direction, bool fine);

    // m (round 3A-6c): the selected nodes take the height, on the current
    // level, of the node selected FIRST -- so click the one to match, then
    // the others. A box has no first node and is refused. All or nothing:
    // refused, naming them, if any would pass a level next to it.
    Result matchHeights(const Selection& sel);

    // M: the selected nodes back to the current level's start, unbent. All
    // or nothing, as m.
    Result flattenHeights(const Selection& sel);

    // ---- node values (round 3A-7) --------------------------------------------
    //
    // A value is a named number each node carries on each level; what it
    // means is up to what reads it. No names are built in.

    // g, then a typed line: "name", or "name lo hi" with lo below hi (0 to 1
    // if no range is given). Every node starts at the bottom of the range.
    // It becomes the current value. Refused for no name, a name taken, or a
    // range that is not two numbers low then high.
    Result newValue(const std::string& line);

    // z, then the line: the current value renamed and re-ranged, every number
    // it holds -- and its fallback -- brought inside the new range. Refused
    // as newValue is. What z opens the line with: "name lo hi".
    Result editValue(const std::string& line);
    std::string valueLine() const;

    // j and J: the next or previous value becomes current. Not an undo step.
    Result pickValue(int direction);

    // ; and ': the selected nodes' current value on the current level, by a
    // twentieth of its range (a hundredth when `fine`), landing on the next
    // multiple as fill does, and held inside the range.
    Result stepValue(const Selection& sel, int direction, bool fine);

    // G: the current value goes, from every node on every level.
    Result removeValue();

    // cmd-delete: the current level goes, and the one below becomes current.
    // Refused for the only level.
    Result removeLevel();

    // The same, with the names following the levels as newLevel(above, use).
    Result removeLevel(NameUse use);

    // T: the automatic names renumbered so they match the levels, whatever
    // auto-output is. Names given by hand never change. Says how many
    // changed ("update rigs and OSC: " in front when relied on); with none to
    // change it says so and is not an undo step.
    Result renumberNames(NameUse use);

    // Do the automatic names already match the levels? (T has nothing to do.)
    bool namesMatchLevels() const;

    // ---- queries -----------------------------------------------------------

    std::string freshName() const;
    int         nextFreeChannel() const;
    std::size_t outputCount(NodeID id) const;
    bool        feeds(NodeID node, TargetID output) const;
    bool        outputInUse(TargetID t) const;
    bool        occupied(glm::vec2 p, GridAddress addr,
                         const Grid& grid) const;

    void refreshTopology() { topology_ = manifold_.validate(); }

private:
    // Work out, from names (ownerFromNames, mapping/ofxManifoldOwners.h), who
    // owns each of these outputs and on what level: used for the built-in
    // maps and for outputs a rig adds. A map opened from a file comes with its
    // owners (loadMap3D); never used for one already recorded.
    void deriveOwners(const std::vector<TargetID>& which);

    // A node's own output on a level: the one recorded; if several, the one
    // it feeds there; if still not one, the lowest output number.
    TargetID ownOutputOn(NodeID node, LevelID level) const;

    // Why `name` cannot go to an output, or nothing: another output not in
    // `except` has it, a derived output has it, or a node that is not
    // `owner` has it.
    std::optional<std::string> nameClash(const std::string& name,
                                         std::optional<NodeID> owner,
                                         const std::vector<TargetID>& except) const;

    // Why a node's followers cannot take their new names, or nothing: asked
    // of every one before anything is changed.
    std::optional<std::string> renameClash(
        NodeID node, const std::vector<std::pair<TargetID, std::string>>& renames,
        const std::vector<TargetID>& following) const;

    void afterOutputRemoved(TargetID t);
    void settleCurrentOutput();
    void selectOnlyOutput(TargetID t);
    bool outputSelected(TargetID t) const;
    std::string selectedOutputNames() const;

    Manifold2D     manifold_;
    // A node at q exactly, and -- with auto-output -- each node its own
    // outputs, level by level.
    NodeID placeAt(glm::vec2 q);
    void   giveOutputs(const std::vector<NodeID>& ids);

    Map3D          map_;
    LevelID        level_ = 0;
    std::size_t    currentValue_ = NoValue;
    TargetID       currentOutput_ = InvalidTarget;
    std::vector<TargetID> outputSel_;
    bool           autoOutput_ = true;
    bool           thisLevelOnly_ = false;
    TopologyReport topology_;

    // On a shaped map, a change to heights, levels or regions can break a
    // slice (Levels, "sound slices"). Each such operation goes through here:
    // if it leaves the map unsound it is undone whole, and refused.
    template <typename Op> Result soundly(Op op);

    // Regions may share edges and corners, never area (3B-6c-2b). Every
    // change that moves a node or makes a region goes through here: the
    // pairs that share area, level by level, are listed before and after,
    // and a pair that was not there before undoes the change whole and
    // refuses it. A refusal from the operation itself undoes it whole too.
    // Pairs already there are tolerated, so an old map can still be edited.
    struct OverlapPair {
        LevelID                  level = 0;
        std::vector<std::string> later;    // the higher region id's nodes
        std::vector<std::string> earlier;  // the lower one's, in ring order
    };
    std::vector<OverlapPair> overlaps() const;
    template <typename Op> Result guarded(Op op);
    // The name of what a point at q is strictly inside, on which level:
    // empty when nothing.
    std::string insideRegion(glm::vec2 q) const;
    Result moveUnchecked(const std::vector<std::pair<NodeID, glm::vec2>>& moves);
    Result shapeLevelUnchecked(const Selection& sel, int direction, bool fine,
                               const Grid& grid);
    Result unshapeUnchecked(const Selection& sel);
    Result newLevelUnchecked(bool above);
    Result settleNames(Result done, NameUse use, std::size_t existing);
    Result raiseUnchecked(const Selection& sel, int direction, bool fine);
    Result moveLevelUnchecked(LevelID k, float base);
    Result matchHeightsUnchecked(const Selection& sel);
    Result flattenHeightsUnchecked(const Selection& sel);
    Result removeLevelUnchecked();
    Result joinUnchecked(const Selection& sel);
    Result joinCellsUnchecked(const Selection& sel, const Grid& grid,
                              bool triangles);
    Result layoutUnchecked(glm::vec2 p, const Grid& grid, int size,
                           bool triangles, std::vector<NodeID>* placed,
                           bool join);
};

// A line on the map from one node to another: `from` feeds the output named
// after `to`. Only links between two NODES are drawn -- an output with no node
// of its own is shown by its fader, not by a line.
//
//   heavy   the sender is selected; light when only the receiver is
//   share   this link's part of the sender's whole share, silence included.
//           A node's lines, plus its own output (which draws no line, since
//           it would join the node to itself), plus its silence, add up to
//           100%.
//   lane    0 alone; +1 or -1 when the two nodes also feed each other the
//           other way
//   bend    which side the line arcs to, +1 or -1, in the frame running from
//           the lower node id to the higher. Two nodes feeding each other
//           arc to opposite sides. Otherwise the side with more CLEARANCE:
//           the one whose nearest other node is farther away, so a line never
//           looks as if it connects to a node it merely passes. What makes a
//           line look connected is how close it comes to the nearest node,
//           not how many it passes -- counting nodes would send an arc to
//           within a hair of one node to avoid two at a comfortable distance.
//           +1 when the two sides are equal.
struct LinkLine {
    NodeID   from   = InvalidNode;
    NodeID   to     = InvalidNode;
    TargetID output = InvalidTarget;
    float    share  = 0.0f;
    bool     heavy  = false;
    int      lane   = 0;
    int      bend   = +1;
};

// The lines to draw for a selection: every link out of a selected node, and
// every link into one, each ONCE -- a link between two selected nodes is both
// and is drawn once, heavy.
std::vector<LinkLine> linkLines(const Model& model, const Selection& sel);

// A point on a link's arc, in MAP coordinates, `t` measured from the SENDING
// node (0) to the receiving one (1). The arc is a quadratic curve whose
// control point sits a quarter of the line's length out from its middle. An
// editor draws the line by sampling this, and puts the percentage near the
// sender, where lines leaving one node fan apart, instead of at the middle.
glm::vec2 linkPoint(const Model& model, const LinkLine& line, float t);
// The same on a level's own plan (3B-5e): the nodes where that plan has them.
glm::vec2 linkPoint(const Manifold2D& plan, const LinkLine& line, float t);

} // namespace editor
} // namespace ofxManifold
