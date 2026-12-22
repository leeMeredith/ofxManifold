#include "ofxManifoldEditorKeys.h"

#include "ofxManifoldEditorKeyHelp.h"

#include <algorithm>
#include <cmath>

namespace ofxManifold {
namespace editor {

namespace {

// What l would lay out, in the panel's words.
std::string layoutAction(const KeyContext& ctx) {
    const int n = ctx.layoutSize;
    if (ctx.grid == GridShape::Polar) {
        return n == 1 ? "lay out a ring of " + std::to_string(ctx.spokes)
                      : "lay out " + std::to_string(n) + " rings of "
                            + std::to_string(ctx.spokes);
    }
    if (ctx.triangles) {
        return n == 2 ? std::string("lay out a diamond of 4")
                      : "lay out " + std::to_string(triangleStageNodes(n))
                            + " in triangles";
    }
    return "lay out a " + std::to_string(n) + " x " + std::to_string(n)
         + " block";
}

} // namespace

std::vector<KeyGroup> keyMap(const KeyContext& ctx) {
    const Model& m = *ctx.model;
    const Selection& sel = *ctx.selection;
    const std::size_t nodes = m.manifold().nodeCount();
    const std::size_t outputs = m.mapping().targetCount();
    const std::size_t picked = m.selectedOutputs().size();
    const std::size_t levels = m.map3d().count();
    const bool drag = ctx.dragging;
    const bool mouse = !ctx.auditioning && !drag;   // mouse editing allowed

    // Facts about the selection the rules below need.
    bool anyWithOutput = false, anyBound = false;
    for (NodeID id : sel.nodes()) {
        if (m.outputCount(id) > 0) anyWithOutput = true;
        if (m.mapping().linkCount(id) > 0) anyBound = true;
    }
    bool regionAllSelected = false;
    for (std::size_t r = 0; r < m.manifold().regionCount(); ++r) {
        bool all = true;
        for (NodeID id : m.manifold().region(RegionID(r)).ids()) {
            if (!sel.contains(id)) { all = false; break; }
        }
        if (all) { regionAllSelected = true; break; }
    }
    const BindPlan plan = m.planBind(sel);

    // A rule: available when `ok`; otherwise the first reason that applies.
    const std::string dragging = "finish the drag first";
    auto entry = [&](const std::string& id, const std::string& keys,
                     const std::string& action, bool ok,
                     const std::string& why) {
        KeyEntry e;
        e.id = id;
        e.keys = keys;
        e.action = action;
        e.available = ok;
        if (!ok) e.why = why;
        return e;
    };
    auto unlessDrag = [&](const std::string& why) {
        return drag ? dragging : why;
    };
    const std::string listening = "release space to edit with the mouse";
    auto mouseWhy = [&](const std::string& why) {
        return drag ? dragging : ctx.auditioning ? listening : why;
    };
    const bool gridOn = ctx.grid != GridShape::Free;

    std::vector<KeyGroup> g;

    g.push_back({"place and select", {
        entry("place", "click empty",
              sel.empty() ? "place a node" : "clear the selection",
              mouse, mouseWhy("")),
        entry("box", "drag empty", "box select", mouse && nodes > 0,
              mouseWhy("no nodes yet")),
        entry("toggle", "shift-click", "add or remove a node",
              mouse && nodes > 0, mouseWhy("no nodes yet")),
        entry("all", "a", "select every node", !drag && nodes > 0,
              unlessDrag("no nodes yet")),
        entry("none", "esc", "clear the selection", !drag && !sel.empty(),
              unlessDrag("nothing is selected")),
        // Z (3B-6a-1): the one selected node, or with none selected the one
        // picked fader.
        entry("rename", "Z",
              sel.size() == 1
                  ? "rename " + m.manifold().node(sel.nodes()[0]).name
              : sel.empty() && m.currentOutput() != InvalidTarget
                  ? "rename fader " + m.mapping().targetName(m.currentOutput())
                  : std::string("rename the node or the fader"),
              !drag && (sel.size() == 1
                        || (sel.empty() && m.currentOutput() != InvalidTarget)),
              unlessDrag(sel.size() > 1
                  ? "select one node to rename it, or none to rename the fader"
                  : "no output yet -- press o to make one")),
    }, {}});

    g.push_back({"shape the map", {
        entry("move", "drag a node", "move the selection",
              mouse && nodes > 0, mouseWhy("no nodes yet")),
        entry("freehand", "alt + drag", "free-hand, off the grid",
              drag && gridOn,
              !drag ? "while dragging a node" : "the grid is off (1)"),
        entry("join", "f", "join into a region", !drag && sel.size() >= 3,
              unlessDrag("select at least three nodes to join")),
        // F (3A-11): the grid's whole cells among the selected nodes.
        entry("joincells", "F", "join the grid's cells",
              !drag && gridOn && sel.size() >= 3,
              unlessDrag(!gridOn ? "the grid is off (1)"
                                 : "select the nodes to join")),
        entry("unjoin", "u", "unjoin regions", !drag && regionAllSelected,
              unlessDrag("no region is made only of selected nodes")),
        entry("remove", "delete", "remove nodes", !drag && !sel.empty(),
              unlessDrag("select the nodes to remove")),
    }, {}});

    g.push_back({"grid", {
        entry("gridkind", "1 2 3 4", "free square triangle polar (again: straight)",
              !drag, dragging),
        entry("rotate", "e r", "rotate -/+ 5 deg (shift 1)", !drag && gridOn,
              unlessDrag("the grid is off (1)")),
        entry("spacing", "- =", "grid spacing", !drag && gridOn,
              unlessDrag("the grid is off (1)")),
        entry("spokes", "{ }", "polar spokes",
              !drag && ctx.grid == GridShape::Polar,
              unlessDrag("polar grid only (4)")),
        entry("deadzone", ", .", "snap dead zone", !drag && gridOn,
              unlessDrag("the grid is off (1)")),
        // [ ] set the size of what l lays out, on every grid (3A-9).
        entry("layoutsize", "[ ]", "layout size", !drag && gridOn,
              unlessDrag("the grid is off (1)")),
        entry("layout", "l", layoutAction(ctx), !drag && gridOn,
              unlessDrag("the grid is off (1)")),
        entry("layoutnodes", "L", "the nodes only (then F)", !drag && gridOn,
              unlessDrag("the grid is off (1)")),
    }, {}});

    g.push_back({"outputs", {
        entry("newoutput", "o", "new output", !drag, dragging),
        entry("pickoutput", "click a fader", "pick an output",
              !drag && outputs > 0, unlessDrag("no outputs yet")),
        entry("addoutput", "shift-click", "pick several faders",
              !drag && outputs >= 2, unlessDrag("only one output")),
        entry("nextoutput", "tab shift-tab", "next / previous output",
              !drag && outputs >= 2,
              unlessDrag(outputs == 0 ? "no outputs yet" : "only one output")),
        entry("bind", "b", plan.preview(), !drag && plan.possible,
              unlessDrag(plan.why)),
        entry("bindall", "B", "bind to every output",
              !drag && outputs > 0 && !sel.empty(),
              unlessDrag(outputs == 0 ? "no outputs yet"
                                      : "select the nodes to bind")),
        entry("fill", "q w", "fill -/+ 5% (shift 1%)",
              !drag && anyWithOutput,
              unlessDrag("select a node that has an output")),
        // c and C (round 3A-10): a node's two plain states.
        entry("clear", "c", "back to its own output", !drag && !sel.empty(),
              unlessDrag("select the nodes to put back")),
        entry("silence", "C", "silent", !drag && anyBound,
              unlessDrag("the selection is already silent")),
        entry("derivedafter", "d", "derived output after the picked faders",
              !drag && picked > 0, unlessDrag("no outputs yet")),
        entry("derived", "D", "derived output from the selected nodes",
              !drag && !sel.empty(),
              unlessDrag("select the nodes a derived output should sum")),
        entry("trim", "9 0", "trim -/+ 1 dB (shift 0.1)", !drag && picked > 0,
              unlessDrag("no outputs yet")),
        entry("channel", "s S", "to the speaker before / after",
              picked == 1 && !drag,
              unlessDrag(picked == 0 ? "no outputs yet"
                         : "select one output to move -- "
                           + std::to_string(picked) + " are selected")),
        entry("removeoutput", "O", "remove the output",
              !drag && picked == 1,
              unlessDrag(picked == 0 ? "no outputs yet"
                         : "select one output to remove -- "
                           + std::to_string(picked) + " are selected")),
        entry("autooutput", "p",
              std::string("auto-output ") + (m.autoOutput() ? "on" : "off"),
              !drag, dragging),
    }, {}});

    // Round 3A-6. While auditioning, up and down move the listening point
    // through the levels and past them -- so they work with one level too.
    bool offColumn = false;
    for (NodeID id : sel.nodes()) {
        if (m.map3d().levels().shaped(m.currentLevel(), id)) offColumn = true;
    }
    g.push_back({"levels", {
        entry("levelswitch", "up down",
              ctx.auditioning ? "listen higher / lower" : "level up / down",
              !drag && (ctx.auditioning || levels > 1),
              unlessDrag("one level -- n makes another")),
        entry("newlevel", "n N", "new level above / below", !drag, dragging),
        entry("raise", "y h", "raise / lower 0.05 (shift 0.01)",
              !drag && !sel.empty(),
              unlessDrag("select the nodes to raise or lower")),
        entry("movelevel", "i k", "move the level 0.05 (shift 0.01)",
              !drag && levels > 1,
              unlessDrag("one level -- nothing to move it toward")),
        entry("match", "m M", "match the first's height / flatten",
              !drag && !sel.empty(),
              unlessDrag("select the node to match, then the others")),
        // Round 3B-5d: a node's own place on the current level.
        entry("thislevel", "t",
              std::string("this level only ") + (m.thisLevelOnly() ? "on" : "off"),
              !drag, dragging),
        entry("shape", "5 6",
              gridOn ? "bring in / out here a grid step"
                     : "bring in / out here 5% (shift 1%)",
              !drag && sel.size() >= 2,
              unlessDrag("select two or more nodes to bring in or out")),
        entry("unshape", "x", "back over their columns",
              !drag && offColumn,
              unlessDrag(sel.empty() ? "select nodes that are off their columns"
                                     : "the selected nodes are over their columns")),
        entry("removelevel", "cmd-delete", "remove the level",
              !drag && levels > 1, unlessDrag("the only level")),
        // T (3B-6a-2): the automatic names renumbered to match the levels.
        entry("renumber", "T", "number the names by level",
              !drag && !m.namesMatchLevels(),
              unlessDrag("names already match their levels")),
        entry("view3d", "cmd-3", "3D view on or off", true, ""),
    }, {}});

    // Round 3A-7: node values, named numbers each node carries per level.
    const std::size_t values = m.map3d().valueSet().size();
    const char* noValues = "no values yet -- g makes one";
    g.push_back({"values", {
        entry("newvalue", "g", "new value -- type its name", !drag, dragging),
        entry("pickvalue", "j J", "next / previous value",
              !drag && values > 0, unlessDrag(noValues)),
        entry("stepvalue", "; '", "value down / up 5% (shift 1%)",
              !drag && values > 0 && !sel.empty(),
              unlessDrag(values == 0 ? noValues
                                     : "select the nodes to change")),
        entry("editvalue", "z", "rename or re-range the value",
              !drag && values > 0, unlessDrag(noValues)),
        entry("removevalue", "G", "remove the value",
              !drag && values > 0, unlessDrag(noValues)),
    }, {}});

    g.push_back({"listen", {
        entry("audition", "space", "hold to audition", !drag, dragging),
        entry("lock", "v", "lock audition on or off", !drag, dragging),
        entry("second", "V", ctx.secondPoint ? "second listening point off"
                                             : "second listening point on",
              !drag, dragging),
    }, {}});

    g.push_back({"file", {
        entry("undo", "cmd-z", "undo", !drag && ctx.canUndo,
              unlessDrag("nothing to undo")),
        entry("redo", "shift-cmd-z", "redo", !drag && ctx.canRedo,
              unlessDrag("nothing to redo")),
        entry("save", "cmd-s", "save", !drag, dragging),
        entry("saveas", "shift-cmd-s", "save as", !drag, dragging),
        entry("open", "cmd-o", "open a pair", !drag, dragging),
        entry("userig", "cmd-r", "use a rig", !drag, dragging),
        entry("saverig", "shift-cmd-r", "save the outputs as a rig",
              !drag && outputs > 0, unlessDrag("no outputs yet")),
        entry("empty", "cmd-n", "new empty map", !drag, dragging),
        entry("example", "cmd-e", "the example map", !drag, dragging),
        entry("octahedron", "shift-cmd-e", "the octahedron: two levels touching",
              !drag, dragging),
        entry("fullscreen", "ctrl-cmd-f", "full screen", true, ""),
        entry("textsize", "cmd-+ cmd--", "text size", true, ""),
        entry("keysheet", "?", "every key; again: hide keys; again: back", true, ""),
    }, {}});
    for (KeyGroup& k : g) k.colour = editorGroupColour(k.title);
    return g;
}

const KeyEntry* findKey(const std::vector<KeyGroup>& map,
                        const std::string& id) {
    for (const KeyGroup& g : map) {
        for (const KeyEntry& e : g.entries) {
            if (e.id == id) return &e;
        }
    }
    return nullptr;
}

bool keyAvailable(const KeyContext& ctx, const std::string& id,
                  std::string* why) {
    const std::vector<KeyGroup> map = keyMap(ctx);
    const KeyEntry* e = findKey(map, id);
    if (!e) {
        if (why) *why = "no such key: " + id;
        return false;
    }
    if (!e->available && why) *why = e->why;
    return e->available;
}

bool wrapTwoLines(const std::string& message, std::size_t width,
                  std::string& a, std::string& b) {
    a = message;
    b.clear();
    if (a.size() <= width) return true;
    std::size_t cut = a.rfind(' ', width);
    if (cut == std::string::npos || cut < width / 2) cut = width;
    b = a.substr(cut + (a[cut] == ' ' ? 1 : 0));
    a = a.substr(0, cut);
    if (b.size() <= width) return true;
    b = b.substr(0, width - 3) + "...";
    return false;
}

Typed typeKey(std::string& line, int key) {
    if (key == 13 || key == 10) return Typed::Enter;
    if (key == 27) return Typed::Escape;
    if (key == 8 || key == 127) {
        if (!line.empty()) line.pop_back();
    } else if (key >= 32 && key <= 126 && line.size() < 40) {
        line += char(key);
    }
    return Typed::Open;
}

namespace {

// One pass of the flow; with `litOnly`, the keys that would not act now are
// left out.
KeyFlow flowPass(const std::vector<KeyGroup>& groups, float x, float right,
                 float top, float keysTop, float bottom, float cw, float lh,
                 bool litOnly, bool outputsOnTop) {
    KeyFlow f;
    const float room = std::max(cw * 12.0f, right - x);
    f.columns = std::max<std::size_t>(
        1, std::size_t(room / (kKeyColumnChars * cw)));
    f.columnWidth = room / float(f.columns);
    f.chars = std::size_t(std::max(12.0f, f.columnWidth / cw - 2.0f));
    const float row = lh + 1.0f;

    std::size_t col = 0;
    float y = keysTop;
    auto columnX = [&](std::size_t c) { return x + float(c) * f.columnWidth; };
    auto nextColumn = [&]() {
        if (col + 1 >= f.columns) return false;
        ++col;
        y = top;
        return true;
    };
    bool full = false;
    for (std::size_t g = 0; g < groups.size(); ++g) {
        const KeyGroup& grp = groups[g];
        std::vector<int> shown;
        for (std::size_t e = 0; e < grp.entries.size(); ++e) {
            if (litOnly && !grp.entries[e].available) { ++f.dimLeftOut; continue; }
            shown.push_back(int(e));
        }
        if (full) { f.hidden += shown.size(); continue; }
        if (litOnly && shown.empty()) continue;
        // outputs starts a column of its own, at the top, when the first
        // column has held everything before it.
        if (outputsOnTop && grp.title == "outputs" && col == 0
            && f.columns > 1) {
            nextColumn();
        }
        std::size_t e = 0;
        bool more = false;
        while (e < shown.size() || (shown.empty() && !more)) {
            // Room for the title and at least one row, or move on.
            const std::size_t fit = y + row > bottom + 0.5f ? 0
                : std::size_t((bottom + 0.5f - y) / row);
            const std::size_t want = 1 + (shown.size() - e);
            if (fit < std::min<std::size_t>(2, want)) {
                if (!nextColumn()) { full = true; break; }
                continue;
            }
            f.lines.push_back({g, -1, more, columnX(col), y});
            y += row;
            const std::size_t n = std::min(fit - 1, shown.size() - e);
            for (std::size_t k = 0; k < n; ++k, ++e) {
                f.lines.push_back({g, shown[e], false, columnX(col), y});
                y += row;
            }
            if (shown.empty()) break;
            if (e < shown.size()) {
                more = true;
                if (!nextColumn()) { full = true; break; }
            }
        }
        if (full) f.hidden += shown.size() - e;
        y += keyGroupGap(lh);
    }
    if (f.hidden > 0) {
        // The last line becomes the note of what did not fit: the entry it
        // held is counted.
        while (!f.lines.empty()) {
            const KeyLine last = f.lines.back();
            f.lines.pop_back();
            if (last.entry >= 0) ++f.hidden;
            f.moreX = last.x;
            f.moreY = last.y;
            if (last.entry >= 0) break;
        }
        // A header the note would leave alone at the foot goes too: the
        // note takes its place (3B-2g).
        if (!f.lines.empty() && f.lines.back().entry < 0
            && std::fabs(f.lines.back().x - f.moreX) < 0.5f) {
            f.moreX = f.lines.back().x;
            f.moreY = f.lines.back().y;
            f.lines.pop_back();
        }
    }
    return f;
}

} // namespace

KeyFlow flowKeys(const std::vector<KeyGroup>& groups, float x, float right,
                 float top, float keysTop, float bottom, float cw, float lh,
                 bool tight, bool litOnly) {
    // Outputs at the top of a column if that fits; then packed tight.
    KeyFlow f = flowPass(groups, x, right, top, keysTop, bottom, cw, lh,
                         litOnly, true);
    if (f.hidden == 0 || !tight) return f;
    return flowPass(groups, x, right, top, keysTop, bottom, cw, lh, litOnly,
                    false);
}

KeyFlow panelKeys(const std::vector<KeyGroup>& groups, float x, float right,
                  bool values, float bottom, float cw, float lh) {
    return flowKeys(groups, x, right, panelTop(lh),
                    panelKeysTop(lh, values), bottom, cw, lh, true, true);
}

float keyGroupHeight(const KeyGroup& g, float lh) {
    return (1.0f + float(g.entries.size())) * (lh + 1.0f) + keyGroupGap(lh);
}

std::vector<KeyGroup> keyRows(const std::vector<KeyGroup>& groups, bool state) {
    std::vector<KeyGroup> out;
    for (const KeyGroup& g : groups) {
        KeyGroup k{g.title, {}, g.colour};
        for (const KeyEntry& e : g.entries) {
            if (e.state == state) k.entries.push_back(e);
        }
        if (!k.entries.empty()) out.push_back(std::move(k));
    }
    return out;
}

KeyColour editorGroupColour(const std::string& title) {
    if (title == "place and select") return {120, 190, 255};
    if (title == "shape the map")    return {120, 215, 170};
    if (title == "grid")             return {190, 170, 255};
    if (title == "outputs")          return {255, 190, 110};
    if (title == "levels")           return {110, 215, 225};
    if (title == "values")           return {235, 150, 210};
    if (title == "listen")           return {240, 220, 120};
    return {185, 190, 205};          // file
}

float panelTop(float lh) { return 24.0f + lh; }

float panelKeysTop(float lh, bool values) {
    const float step = lh + 2.0f;
    float y = panelTop(lh);
    y += 7.0f * step + lh * 0.5f;           // status
    y += 2.0f * step + lh * 0.5f;           // message
    y += 3.0f * step + lh * 0.5f;           // the output acted on
    if (values) y += step + lh * 0.5f;      // node values
    return y;
}

std::vector<KeyGroup> panelGroups(const std::vector<KeyGroup>& groups,
                                  bool show3D) {
    std::vector<KeyGroup> out;
    for (const KeyGroup& g : groups) {
        if (show3D && g.title == "levels") continue;
        out.push_back(g);
    }
    return out;
}

EditorLayout layoutEditor(float width, float height, float cw, float lh,
                          bool levels, bool show3D, bool values,
                          const std::vector<KeyGroup>& groups) {
    EditorLayout L;
    // The map keeps a square; the band under it holds the faders, taller on
    // a taller window, and never too short for its two label rows.
    const float chartH = std::max(130.0f, height * 0.2f);
    const float side = std::max(160.0f, height - 48.0f - chartH);
    L.column = levels ? 64.0f : 0.0f;
    L.view3D = show3D;
    L.plan = side;
    float levelsH = 0.0f;
    if (show3D) {
        for (const KeyGroup& g : groups) {
            if (g.title == "levels") levelsH = keyGroupHeight(g, lh);
        }
        const float across = (width - 48.0f - L.column - 16.0f - 30.0f
                              - kPanelChars * cw) * 0.5f;
        L.plan = std::max(160.0f, std::min(side - levelsH - 16.0f, across));
    }
    L.chartTop = 24.0f + side + 16.0f;

    const std::vector<KeyGroup> shown = panelGroups(groups, show3D);
    const float views = show3D ? 2.0f : 1.0f;
    const float smallest = std::max(160.0f, L.plan * 0.5f);
    auto right = [&]() {
        return 24.0f + views * L.plan + (show3D ? 16.0f : 0.0f) + L.column;
    };
    // The faders across the window, the panel above them; or the faders
    // under the views only, the panel down to the bottom.
    // The room is sized for every key, lit or not, so the views keep their
    // size as keys light and darken; the panel then shows the lit ones
    // (3A-12).
    auto flow = [&](bool narrow, bool tight) {
        L.panelLeft = right() + 30.0f;
        L.panelBottom = narrow ? height - 16.0f : L.chartTop - 10.0f;
        L.chartRight = narrow ? right() : width - 24.0f;
        return flowKeys(shown, L.panelLeft, width - 16.0f, panelTop(lh),
                        panelKeysTop(lh, values), L.panelBottom, cw, lh,
                        tight).hidden == 0;
    };
    if (!flow(false, false) && !flow(true, false) && !flow(true, true)) {
        while (L.plan > smallest) {
            L.plan = std::max(smallest, L.plan - 8.0f);
            if (flow(true, false) || flow(true, true)) break;
        }
    }
    L.keys = panelKeys(shown, L.panelLeft, width - 16.0f, values,
                       L.panelBottom, cw, lh);
    if (show3D) {
        L.view3DX = 24.0f + L.plan + L.column + 16.0f;
        L.levelsKeysX = L.view3DX;
        L.levelsKeysY = 24.0f + L.plan + 16.0f + lh;
        L.levelsKeysWidth = L.plan;
    }
    return L;
}

EditorLayout layoutEditorBare(float width, float height, bool levels,
                              bool show3D) {
    EditorLayout L;
    // The faders' band as with the panel; above it, everything for the views.
    const float chartH = std::max(130.0f, height * 0.2f);
    const float side = std::max(160.0f, height - 48.0f - chartH);
    L.column = levels ? 64.0f : 0.0f;
    L.view3D = show3D;
    const float across = width - 48.0f - L.column - (show3D ? 16.0f : 0.0f);
    L.plan = std::max(160.0f, std::min(side, show3D ? across * 0.5f : across));
    L.chartTop = 24.0f + side + 16.0f;
    L.chartRight = width - 24.0f;
    L.panelLeft = width;                 // no panel
    L.panelBottom = 0.0f;
    if (show3D) L.view3DX = 24.0f + L.plan + L.column + 16.0f;
    return L;
}


// ---------------------------------------------------------------------------
// The full key page (round 3B-6h)
// ---------------------------------------------------------------------------

std::string keyHelp(const std::string& id) {
    for (const KeyHelpText& h : kKeyHelp) {
        if (id == h.id) return h.text;
    }
    return std::string();
}

std::vector<std::string> keyHelpIds() {
    std::vector<std::string> ids;
    for (const KeyHelpText& h : kKeyHelp) ids.push_back(h.id);
    return ids;
}

std::vector<std::string> wrapText(const std::string& text, std::size_t chars) {
    std::vector<std::string> lines;
    std::string cur;
    std::size_t i = 0;
    while (i < text.size()) {
        while (i < text.size() && text[i] == ' ') ++i;
        std::size_t j = i;
        while (j < text.size() && text[j] != ' ') ++j;
        if (j == i) break;
        const std::string word = text.substr(i, j - i);
        if (cur.empty()) {
            cur = word;
        } else if (cur.size() + 1 + word.size() <= chars) {
            cur += ' ';
            cur += word;
        } else {
            lines.push_back(cur);
            cur = word;
        }
        i = j;
    }
    if (!cur.empty()) lines.push_back(cur);
    return lines;
}

std::size_t turnPage(std::size_t page, int direction, std::size_t count) {
    if (count == 0) return 0;
    const long last = long(count) - 1;
    long next = long(page) + long(direction);
    next = std::min(next, last);
    next = std::max(next, 0L);
    return std::size_t(next);
}

namespace {

// The top line of page `page` of `count` (from 0). With one page there is
// nothing to turn, so it is the plain line.
std::string sheetHeading(std::size_t page, std::size_t count) {
    if (count <= 1) {
        return "every key -- ? again hides them all; any other key or a click closes";
    }
    return "every key -- page " + std::to_string(page + 1) + " of "
         + std::to_string(count)
         + " -- left right turn the page; ? again hides them all; any other key"
           " or a click closes";
}

// One key's lines, before they are placed.
struct SheetRow {
    SheetPart   part;
    std::string keys;
    std::string text;
};

std::vector<SheetRow> keyRowsOf(const KeyEntry& e, std::size_t textChars) {
    std::vector<SheetRow> rows;
    const std::vector<std::string> act = wrapText(e.action, textChars);
    if (act.empty()) rows.push_back({SheetPart::Action, e.keys, std::string()});
    for (std::size_t i = 0; i < act.size(); ++i) {
        rows.push_back({SheetPart::Action, i == 0 ? e.keys : std::string(), act[i]});
    }
    for (const std::string& l : wrapText(keyHelp(e.id), textChars)) {
        rows.push_back({SheetPart::Explanation, std::string(), l});
    }
    if (!e.available && !e.why.empty()) {
        for (const std::string& l : wrapText(e.why, textChars)) {
            rows.push_back({SheetPart::Reason, std::string(), l});
        }
    }
    return rows;
}

// The page's lines placed, once, for a given heading height.
KeySheet placeSheet(const std::vector<KeyGroup>& groups, float width,
                    float height, float cw, float lh, std::size_t headLines) {
    KeySheet S;
    const float left = 24.0f;
    const float row = lh + 1.0f;
    const float entryGap = keySheetEntryGap(lh);
    const float avail = std::max(cw, width - 2.0f * left);
    constexpr std::size_t gutter = 3;
    S.columns = std::max<std::size_t>(
        1, std::size_t(avail / (float(kSheetColumnChars + gutter) * cw)));
    S.columnWidth = avail / float(S.columns);
    const std::size_t room = std::size_t(S.columnWidth / cw);
    S.chars = S.columns > 1 && room > gutter ? room - gutter : std::max<std::size_t>(room, 1);
    for (const KeyGroup& g : groups) {
        for (const KeyEntry& e : g.entries) {
            S.keysChars = std::max(S.keysChars, e.keys.size());
        }
    }
    const std::size_t textChars = S.chars > S.keysChars + 1 ? S.chars - S.keysChars - 1 : 1;
    const float top = 24.0f + lh;
    const float first = top + float(headLines + 1) * row;
    const float bottom = height - 16.0f;

    KeySheetPage cur;
    std::size_t col = 0;
    float y = first;
    bool colEmpty = true;
    bool pending = false;       // the next thing starts a page of its own
    auto closePage = [&]() {
        S.pages.push_back(cur);
        cur = KeySheetPage();
    };
    auto startPage = [&]() {
        closePage();
        col = 0;
        y = first;
        colEmpty = true;
    };
    auto nextColumn = [&]() {
        if (col + 1 < S.columns) {
            ++col;
            y = first;
            colEmpty = true;
        } else {
            startPage();
        }
    };

    for (std::size_t gi = 0; gi < groups.size(); ++gi) {
        const KeyGroup& grp = groups[gi];
        if (grp.entries.empty()) continue;
        std::vector<std::vector<SheetRow>> blocks;
        for (const KeyEntry& e : grp.entries) blocks.push_back(keyRowsOf(e, textChars));

        // Whole in a column, if a column can hold it.
        auto fitsFrom = [&](float y0, bool emptyCol) {
            float at = y0 + (emptyCol ? 0.0f : keyGroupGap(lh)) + row;
            for (const std::vector<SheetRow>& b : blocks) {
                const float last = at + float(b.size() - 1) * row;
                if (last > bottom) return false;
                at = last + row + entryGap;
            }
            return true;
        };
        if (pending) { startPage(); pending = false; }
        if (!colEmpty && !fitsFrom(y, false) && fitsFrom(first, true)) nextColumn();

        std::size_t i = 0;
        bool titled = false;
        while (i < blocks.size()) {
            if (pending) { startPage(); pending = false; titled = false; }
            const std::vector<SheetRow>& b = blocks[i];
            const float n = float(b.size());
            const float ty = titled ? y : y + (colEmpty ? 0.0f : keyGroupGap(lh));
            const float ey = titled ? y : ty + row;
            bool oversize = false;
            if (ey + (n - 1.0f) * row > bottom) {
                if (first + row + (n - 1.0f) * row <= bottom) {
                    nextColumn();
                    titled = false;
                    continue;
                }
                if (!(colEmpty && col == 0 && cur.lines.empty())) {
                    startPage();
                    titled = false;
                    continue;
                }
                oversize = true;
                ++S.tooTall;
            }
            const float colX = left + float(col) * S.columnWidth;
            if (!titled) {
                SheetLine t;
                t.part = SheetPart::Title;
                t.group = gi;
                t.more = i > 0;
                t.text = grp.title;
                t.x = t.textX = colX;
                t.y = ty;
                cur.lines.push_back(t);
                titled = true;
            }
            for (std::size_t k = 0; k < b.size(); ++k) {
                SheetLine l;
                l.part = b[k].part;
                l.group = gi;
                l.entry = int(i);
                l.keys = b[k].keys;
                l.text = b[k].text;
                l.x = colX;
                l.textX = colX + float(S.keysChars + 1) * cw;
                l.y = ey + float(k) * row;
                if (l.text.size() > textChars) ++S.tooWide;
                cur.lines.push_back(l);
            }
            y = ey + n * row + entryGap;
            colEmpty = false;
            ++i;
            if (oversize) pending = true;
        }
    }
    if (!cur.lines.empty() || S.pages.empty()) closePage();
    return S;
}

} // namespace

KeySheet layoutKeySheet(const std::vector<KeyGroup>& groups, float width,
                        float height, float cw, float lh) {
    const std::size_t headChars =
        std::max<std::size_t>(1, std::size_t(std::max(cw, width - 48.0f) / cw));
    // The heading's height depends on the page count, and the page count on
    // the heading's height. It only ever grows, so this ends.
    std::size_t headLines = wrapText(sheetHeading(0, 1), headChars).size();
    KeySheet S;
    for (int pass = 0; pass < 8; ++pass) {
        S = placeSheet(groups, width, height, cw, lh, headLines);
        std::size_t need = headLines;
        for (std::size_t p = 0; p < S.pages.size(); ++p) {
            need = std::max(need,
                wrapText(sheetHeading(p, S.pages.size()), headChars).size());
        }
        if (need <= headLines) break;
        headLines = need;
    }
    for (std::size_t p = 0; p < S.pages.size(); ++p) {
        std::vector<SheetLine> lines;
        const std::vector<std::string> head =
            wrapText(sheetHeading(p, S.pages.size()), headChars);
        for (std::size_t k = 0; k < head.size(); ++k) {
            SheetLine h;
            h.part = SheetPart::Heading;
            h.text = head[k];
            h.x = h.textX = 24.0f;
            h.y = 24.0f + lh + float(k) * (lh + 1.0f);
            if (h.text.size() > headChars) ++S.tooWide;
            lines.push_back(h);
        }
        for (const SheetLine& l : S.pages[p].lines) lines.push_back(l);
        S.pages[p].lines = lines;
    }
    return S;
}

} // namespace editor
} // namespace ofxManifold
