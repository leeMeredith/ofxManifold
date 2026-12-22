#pragma once

// ofxManifold — example-editor.
//
// A thin app over ofxManifoldEditor. It owns the window, the mouse and the
// keys, and draws; every change to the map or its outputs goes through
// editor::Model, the ONE DOOR (DECISIONS.md D-024 D).
//
// That rule is enforced, not just intended: this class holds the map and its
// outputs only as CONST references for drawing. A line here that tried to
// change them directly would not compile.
//
// What is left here is the app: the window, the mouse and the keys turned
// into Model operations, the grid tool's settings, and the file dialogs. The
// drawing is the package's views (ofxManifoldEditorViews.h), which only READ:
//
//   MapView      grid, regions, halos, links, nodes, rings, listening point
//   NodeGlyph    one node's shape, fill and halo
//   OutputChart  the faders, drawn from editor::ChartLayout
//   KeyPanel     the side panel: status, current output, keys
//   Text, Style  the font, and the output colours
//
// Moved out of this file in slice 2f, unchanged -- checked by recording every
// drawing call of a scripted session before and after (tests/drawlog).

#include "ofMain.h"
#include "ofxManifold.h"
#include "ofxManifoldEditorViews.h"

class ofApp : public ofBaseApp {
public:
    // ---- app --------------------------------------------------------------
    void setup() override;
    void update() override;
    void draw() override;

    // ---- controller -------------------------------------------------------
    void mousePressed(int x, int y, int button) override;
    void mouseDragged(int x, int y, int button) override;
    void mouseReleased(int x, int y, int button) override;
    void mouseMoved(int x, int y) override;
    void keyPressed(int key) override;
    void keyReleased(int key) override;

    // ---- where things are, as last laid out (for the recorded session) ----
    ofRectangle mapArea() const { return renderer->viewport(); }
    const ofxManifold::editor::ChartLayout& faders() const { return chart; }

private:
    // ---- controller -------------------------------------------------------
    void show(const ofxManifold::editor::Result& r);  // a Result on screen

    // Run a Model operation as one undoable step: recorded under `label` if
    // it changed anything, and its Result shown. Every edit comes through
    // here, so undo sees every edit.
    ofxManifold::editor::Result act(const std::string& label,
             const std::function<ofxManifold::editor::Result(
                 ofxManifold::editor::Model&)>& op);
    void undo();
    void redo();

    // The keys: availability from editor::keyMap, the same rule the panel
    // draws from. allowed() is asked before any key acts; a key that would
    // do nothing says why on the message line instead.
    ofxManifold::editor::KeyContext keyContext() const;
    bool allowed(const std::string& id);
    std::string keyId(int key) const;
    void adopt();                     // after the map is replaced wholesale
    void placeAt(glm::vec2 p);
    ofxManifold::NodeID nodeAt(glm::vec2 screen) const;
    bool auditioning() const { return auditionHeld || auditionLocked; }

    // ---- grid tool --------------------------------------------------------
    void rebuildGrid();

    // ---- text: the size you choose, kept between launches --------------------
    // Command-plus and command-minus. The font itself is editor::Text.
    void setTextSize(int size);
    ofxManifold::editor::Text text;
    glm::vec2 mouse{-1.0f, -1.0f};      // for hover

    // ---- EditorFiles ------------------------------------------------------
    //
    // A map and its outputs are saved and opened as a PAIR (editor::Files).
    // Only the native dialogs are here; the pairing and the reading and
    // writing are the package's, and tested.
    void save();                        // command-S: to the open pair
    void saveAs();                      // shift-command-S: choose a name
    void open();                        // command-O
    void useRig();                      // command-R: move onto a rig
    void saveRig();                     // shift-command-R: save one
    void openAt(const std::string& path);
    void remember() const;              // the pair to reopen next launch
    void markChanged(const ofxManifold::editor::Result& r);
    std::string currentPath;            // the open pair's map; empty: untitled
    // cmd-n and cmd-e start a map with no name; their undo gives it back
    // (3A-11). Each mark: the undo depth just after the step, and the name
    // before it.
    // The same marks carry whether the names could be relied on (3B-6a-1), so
    // undoing cmd-n gives that back with the path.
    struct PathMark {
        std::size_t depth;
        std::string before;
        ofxManifold::editor::NameUse useBefore;
    };
    std::vector<PathMark> pathMarks;
    // Whether anything outside may rely on this map's names: not part of the
    // undo history (ofxManifoldEditorNames.h). A new or built-in map: not.
    ofxManifold::editor::NameUse nameUse = ofxManifold::editor::NameUse::Private;
    void nameUseIs(ofxManifold::editor::NameEvent e) {
        nameUse = ofxManifold::editor::nameUseAfter(e);
    }
    bool        unsaved = false;
    std::string shownTitle;

    // ---- state: the model, and read-only views of it ----------------------
    //
    // The model and the selection own all editing state. The references below
    // are CONST: drawing and hit-testing read through them, and nothing here
    // can change the map, its outputs, or the current output except through a
    // Model operation. Declared after the model, so they bind to it.
    //
    // The current level's bindings are NOT held here: they live in the 3D
    // map's list of levels, which a new level or an undo can move, so a
    // reference would dangle (found by the drawing log, 3A-6). They are read
    // fresh from model.mapping() each time.
    ofxManifold::editor::Model     model;
    ofxManifold::editor::Selection selection;
    ofxManifold::editor::History   history;
    const ofxManifold::Manifold2D& manifold      = model.manifold();
    // The current level's own plan (3B-5e): what is drawn and picked from.
    ofxManifold::Manifold2D shown;

    // ---- state: drawing and listening --------------------------------------
    std::unique_ptr<ofxManifoldRenderer>    renderer;
    std::unique_ptr<ofxManifold::Evaluator> evaluator;
    ofxManifold::Evaluation                 evaluation;
    ofxManifold::editor::ChartLayout        chart;
    float chartTop = 0.0f;
    float panelBottom = 0.0f;           // the panel's bottom
    float chartRight = 0.0f;            // the faders' right edge

    // ---- state: the 3D view and the column of dots (round 3A-6) -----------
    // The view is for looking only; its camera is dragged within its own
    // area, and a press there never reaches the map.
    ofEasyCam   cam;
    bool        show3D   = false;
    bool        aimed    = false;     // the camera pointed, the first time
    ofRectangle view3D;
    bool        pressIn3D = false;
    float       panelLeft = 0.0f;     // pushed right by the dots and the view
    glm::vec2   levelsKeysAt{-1.0f, -1.0f};  // the view open: its keys beneath
    float       levelsKeysWidth = 0.0f;

    // ---- state: a level's dot pressed, and maybe dragged (3A-6b) ----------
    // A click goes to the level; a drag moves the whole level, landing where
    // the dot is let go -- one undo step.
    // ---- state: the typing line (3A-7) ---------------------------------------
    // g and z open it to name a value; while it is open every key goes to it.
    // Z opens it on a name (3B-6a-1), holding what is there now.
    enum class Typing {
        NewValue,     // g: a new value
        EditValue,    // z: the current value
        Rename        // Z: a node, or the picked fader
    };
    // What a Rename renames, fixed when the line opens: a click while typing
    // may change the selection, and the line was opened on one thing.
    enum class RenameOf { Node, Fader };
    bool        typing = false;
    Typing      typingKind = Typing::NewValue;
    RenameOf    renameOf = RenameOf::Node;
    ofxManifold::NodeID   renameNode = ofxManifold::InvalidNode;
    ofxManifold::TargetID renameFader = ofxManifold::InvalidTarget;
    std::string typingPrompt;
    std::string typingHint;       // what return does, said on the line
    std::string typingLine;

    int         levelPress = -1;
    float       levelPressY = 0.0f;
    float       levelDragBase = 0.0f;
    bool        levelMoved = false;
    ofxManifold::editor::DotColumn columnNow() const;
    float       columnX() const;

    // Audition: dragging moves the listening point and can NEVER move a node.
    // One listening point, or two (3B-6e: V). Each has its place and its
    // height (round 3A-6): the current level's under the point, until up or
    // down, held while auditioning, glides it (free); back on the current
    // level when audition ends. The chosen one -- moved last -- is what the
    // faders, the values line and the level shown follow. Never saved.
    ofxManifold::editor::Listening listening;
    int       heldPoint = 0;            // the point this press moves
    bool      followReached = false;    // a free point was just chosen: show its level
    ofxManifold::Evaluation evaluationOther;   // the point not chosen, when there are two
    int       glideDir  = 0;            // +1 up, -1 down, 0 not held
    bool      auditionHeld   = false;
    bool      auditionLocked = false;
    bool      pressAudition  = false;   // this press began in audition
    bool      pressInChart   = false;   // this press began on the chart

    // ---- state: the grid tool -----------------------------------------------
    //
    // A preference of the editing session, never written into a map file.
    ofxManifold::Grid grid;
    ofxManifold::editor::GridKind kind = ofxManifold::editor::GridKind::Square;
    // Rounds 3A-11, 3A-12: the spacing is 1 / across, so a straight square
    // grid's tiles fit the map exactly, and the triangular grid's rows and
    // half-steps fit it too. - and = step it.
    int      across   = 20;
    float    spacing  = 0.05f;              // 1 / across
    float    rotation = 0.0f;           // radians
    int      spokes   = 8;
    // What l lays out on each grid (3A-9), set with [ ]: rings deep on the
    // polar grid, the block's size on the square one, the triangle's stage
    // on the triangular one (1 to editor::kTriangleStages; 3 is 6 nodes).
    int      ringDepth = 1;
    int      blockSize = 3;
    int      triStage  = 3;
    int  layoutSize() const;
    bool previewLayout = false;
    // What ? shows, in turn (3B-2e): the panel; every key over the window
    // (3A-10); nothing -- the views as large as the window allows, for
    // recording, a "?" left to come back by.
    enum class Keys { Panel, Sheet, Hidden };
    Keys keys = Keys::Panel;
    bool keySheet() const { return keys == Keys::Sheet; }
    // The page of the full key page being shown, from 0 (3B-6h); turned by
    // left and right through turnPage(), which keeps it in range.
    std::size_t sheetPage = 0;
    std::size_t sheetPages() const;
    bool sheetClick = false;            // the press that closed it         // after [ or ], until l or another key
    float    deadZone = 0.25f;          // fraction of grid spacing

    // ---- state: an in-progress drag or press -------------------------------
    bool                     dragging = false;
    ofxManifold::NodeID      anchor   = ofxManifold::InvalidNode;
    glm::vec2                grabOffset{0.0f, 0.0f};
    std::vector<glm::vec2>   dragFrom;         // per selected node
    ofxManifold::GridAddress anchorAddr;
    bool      pressingEmpty = false;           // a click places, a drag boxes
    bool      pressHadSelection = false;       // ...unless it only deselects
    bool      boxToggles = false;              // shift was held: the box toggles
    ofxManifold::editor::Model dragBefore;     // the state a drag began from
    bool      dragMoved = false;               // did any part of it land
    glm::vec2 pressScreen{0.0f, 0.0f};
    glm::vec2 boxScreen{0.0f, 0.0f};

    // ---- state: the message line -------------------------------------------
    float       refusedFlash = 0.0f;
    std::string message;
    float       messageTime = 0.0f;
};
