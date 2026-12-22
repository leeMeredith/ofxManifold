#pragma once

// ofxManifoldEditor — the keys: what each one does, grouped by intention, and
// whether it would do anything right now.
//
// ONE function decides both what the panel shows lit and what a key press is
// allowed to do: an editor asks keyAvailable() before acting, and a dimmed key
// says why instead of acting. So "lit" cannot drift from "works" -- the
// D-018 pattern of two parts of a system holding different rules for the
// same state. It also closes a real hole: delete pressed in the middle of a
// drag used to remove nodes the drag still pointed at.
//
// While a node is being dragged, only alt -- free-hand -- and the window keys
// are available. While auditioning, only the MOUSE editing actions are dimmed:
// keys still act, so a fill step or a binding can be heard as it is made.
//
// No openFrameworks. Tested with vectors.

#include "ofxManifoldEditorModel.h"
#include "ofxManifoldEditorSelection.h"

#include <string>
#include <vector>

namespace ofxManifold {
namespace editor {

enum class GridShape { Free, Lattice, Polar };

// Everything availability depends on beyond the model and the selection.
struct KeyContext {
    const Model*     model     = nullptr;
    const Selection* selection = nullptr;
    bool      canUndo     = false;
    bool      canRedo     = false;
    bool      dragging    = false;   // a node drag in progress
    bool      auditioning = false;
    bool      secondPoint = false;   // a second listening point is on (3B-6e)
    GridShape grid        = GridShape::Lattice;
    bool      triangles   = false;   // the lattice is the triangular one
    int       spokes      = 8;       // the polar grid's spokes
    int       layoutSize  = 1;       // what l lays out on this grid (3A-9):
                                     // rings deep, block across, or the
                                     // triangle's stage
};

struct KeyEntry {
    std::string id;          // stable name, used by an editor to ask
    std::string keys;        // as shown: "f", "cmd-z", "click empty"
    std::string action;      // what it does -- for b, what it WOULD do now
    bool        available = false;
    std::string why;         // why not, when unavailable
    // A state line (round 3B-2g): `action` says what is true now, and
    // `keys` the key that changes it, or nothing. A player's panel shows
    // its sections' state lines; its ? page their keys.
    bool        state = false;
};

// A section's colour (3A-12, moved into the data in 3B-2g): its header, its
// rule and its keys, the same wherever the section is drawn.
struct KeyColour {
    unsigned char r = 185, g = 190, b = 205;
};

// A section (round 3B-2g): a header, and under it its rows -- keys, state
// lines, or both. New capability gets a section of its own.
struct KeyGroup {
    std::string           title;
    std::vector<KeyEntry> entries;
    KeyColour             colour;
};

// The room above each section's header: a section is told apart by the
// space before it, its title in its colour, and the rule under the title.
inline float keyGroupGap(float lh) { return lh * 0.75f; }

// The sections with only their state lines (state true) or only their keys;
// a section left with nothing is dropped.
std::vector<KeyGroup> keyRows(const std::vector<KeyGroup>& groups, bool state);

// The editor's sections' colours, by title.
KeyColour editorGroupColour(const std::string& title);

std::vector<KeyGroup> keyMap(const KeyContext& ctx);

// The entry with this id, or nullptr.
const KeyEntry* findKey(const std::vector<KeyGroup>& map, const std::string& id);

// Whether the key with this id would act now; `why` receives the reason when
// it would not.
bool keyAvailable(const KeyContext& ctx, const std::string& id,
                  std::string* why = nullptr);

// ---------------------------------------------------------------------------
// The keys laid out in the panel (round 3A-10)
// ---------------------------------------------------------------------------
// The panel's room is split into as many columns as fit, each at least
// kKeyColumnChars wide, sharing the room evenly. The status sits at the top
// of the first column; every other column starts at the top of the panel,
// so the top right is used. The groups go in order, down a column and on to
// the next; outputs starts a new column when the first holds everything
// before it. A group that does not fit is split, the rest under its title
// with "(more)". The panel shows only the keys that would act now (3A-12);
// what still does not fit is counted on the last line, and ? shows every
// key over the whole window. No openFrameworks: checked by tests/check_panel.cpp at many
// window and text sizes.
constexpr float kKeyColumnChars = 32.0f;

struct KeyLine {
    std::size_t group = 0;
    int         entry = -1;    // -1: the group's title
    bool        more  = false; // a title continued from the column before
    float       x = 0.0f, y = 0.0f;
};

struct KeyFlow {
    std::size_t          columns = 1;
    std::size_t          chars = 12;       // per column
    float                columnWidth = 0.0f;
    std::vector<KeyLine> lines;
    std::size_t          hidden = 0;       // lit entries no column holds
    std::size_t          dimLeftOut = 0;   // dim entries left out for room
    float                moreY = -1.0f;    // where the note goes, if any
    float                moreX = 0.0f;
};

// x and right: the panel's sides. top: the first line's baseline in columns
// after the first; keysTop: in the first, under the status. bottom: no
// line's baseline below it. cw, lh: the text's character width and line
// height.
// `tight` false: only the first way -- outputs at the top of a column --
// whatever it leaves out. `litOnly` (the panel, 3A-12): only the keys that
// would act now; the others are counted in dimLeftOut, not shown.
KeyFlow flowKeys(const std::vector<KeyGroup>& groups, float x, float right,
                 float top, float keysTop, float bottom, float cw, float lh,
                 bool tight = true, bool litOnly = false);

// The panel's keys (3A-12): the lit ones, flowed from x to right, the first
// column under the status, down to bottom. layoutEditor and the drawn panel
// both take them from here.
KeyFlow panelKeys(const std::vector<KeyGroup>& groups, float x, float right,
                  bool values, float bottom, float cw, float lh);

// How tall a group of keys is drawn, title and rows: for an app placing one.
float keyGroupHeight(const KeyGroup& g, float lh);

// The panel's first line, at the top of every column.
float panelTop(float lh);

// Where the keys start under the status, which is always the same height:
// seven status lines, two for the message, three for the output being acted
// on, and one for node values when there are any (3A-10).
float panelKeysTop(float lh, bool values);

// The panel's message, laid on its two lines (3B-6a-1): wrapped at a space
// where there is one, the second line ended with "..." if it still does not
// fit. True if the whole message is there.
bool wrapTwoLines(const std::string& message, std::size_t width,
                  std::string& first, std::string& second);

// The fewest characters a panel line holds: a column is at least
// kKeyColumnChars wide, less the two the flow keeps back.
constexpr std::size_t kLeastStatusChars = std::size_t(kKeyColumnChars) - 2;

// The room the panel asks for beside the views: two key columns.
constexpr float kPanelChars = 2.0f * kKeyColumnChars;

// The editor window laid out (3A-10), from its size and the text's. The map
// keeps a square at the top left; with levels a column of dots beside it;
// with the 3D view on, the view the same size beside that, and the levels
// keys beneath it. The faders take the band along the bottom; the panel
// takes the rest of the right side, above the faders. If the keys do not
// fit with outputs at the top of a column, first the faders keep to the
// width under the views and the panel runs down to the window's bottom;
// then the keys are packed tight; then the views give up width a step at a
// time, down to half their size. The app draws from this;
// tests/check_panel.cpp checks it.
struct EditorLayout {
    float plan = 0.0f;              // the map's side, and the 3D view's
    float column = 0.0f;            // the level dots' column, or 0
    bool  view3D = false;
    float view3DX = 0.0f;           // the 3D view's left, when shown
    float panelLeft = 0.0f;
    float panelBottom = 0.0f;       // no panel line below this
    float chartTop = 0.0f;          // the faders' band
    float chartRight = 0.0f;        // its right edge
    float levelsKeysX = -1.0f;      // the levels keys under the 3D view
    float levelsKeysY = -1.0f;
    float levelsKeysWidth = 0.0f;
    KeyFlow keys;                   // the panel's keys (levels apart, with 3D)
};
EditorLayout layoutEditor(float width, float height, float cw, float lh,
                          bool levels, bool show3D, bool values,
                          const std::vector<KeyGroup>& groups);

// The window with the keys hidden (3B-2e, ? twice): no panel, no levels keys
// -- the map and the 3D view as large as the window allows above the
// faders, side by side; the faders across the window.
EditorLayout layoutEditorBare(float width, float height, bool levels,
                              bool show3D);

// The groups the panel shows: all of them, or with the 3D view open all but
// levels, which go beneath it.
std::vector<KeyGroup> panelGroups(const std::vector<KeyGroup>& groups,
                                  bool show3D);

// ---------------------------------------------------------------------------
// The full key page (round 3B-6h)
// ---------------------------------------------------------------------------
// The room between one key and the next on the page, so keys read as keys.
inline float keySheetEntryGap(float lh) { return lh * 0.4f; }

// ? shows every key with its whole action, a longer plain explanation of
// what it is for, and -- when it would not act now -- why. Nothing is cut
// with "..."; what does not fit one window goes on further pages. Pure, no
// openFrameworks: layoutKeySheet() places every line, the app only draws
// them. The side panel (flowKeys) is not changed by any of this.

// The plain-words explanation of the key with this id, or "" if it has none.
// Every id in keyMap() has one; tests/check_panel.cpp checks that.
std::string keyHelp(const std::string& id);

// Every id that has an explanation, in the table's order.
std::vector<std::string> keyHelpIds();

// The text broken into lines of at most `chars` characters, at spaces. A word
// longer than a line takes a line to itself, unbroken. Joined with single
// spaces the lines give the text back; no text gives no lines.
std::vector<std::string> wrapText(const std::string& text, std::size_t chars);

// The page after turning: `direction` -1 (left) or +1 (right) from `page`
// (counted from 0) among `count` pages. Stops at both ends -- it does not
// wrap round -- and a `page` beyond the end (the window got bigger and there
// are fewer pages) comes back in range. 0 when there are no pages.
std::size_t turnPage(std::size_t page, int direction, std::size_t count);

// The columns of the key page are at least this many characters wide.
constexpr std::size_t kSheetColumnChars = 56;

enum class SheetPart {
    Heading,        // the top line, wrapped
    Title,          // a section's title, with its rule
    Action,         // the key, then what it does (more lines: indented)
    Explanation,    // what it is for
    Reason          // why it would not act now
};

struct SheetLine {
    SheetPart   part  = SheetPart::Heading;
    std::size_t group = 0;
    int         entry = -1;    // -1 for a heading or a section's title
    bool        more  = false; // a title: its section continues from before
    std::string keys;          // the first Action line of a key only
    std::string text;
    float       x = 0.0f;      // the column's left: keys and titles start here
    float       textX = 0.0f;  // where `text` starts
    float       y = 0.0f;      // the baseline
};

struct KeySheetPage {
    std::vector<SheetLine> lines;
};

struct KeySheet {
    std::vector<KeySheetPage> pages;   // never empty
    std::size_t columns = 1;
    std::size_t chars = 1;             // per column, text and keys together
    std::size_t keysChars = 0;         // the keys' width, the longest of all
    float       columnWidth = 0.0f;
    // A window too small for something is not an error and drops nothing:
    //   tooTall: keys whose lines do not fit one window's height; each has a
    //            page of its own and runs past the bottom.
    //   tooWide: lines with a word wider than the column, which runs past
    //            the column's right.
    std::size_t tooTall = 0;
    std::size_t tooWide = 0;
};

// The groups laid out in pages for a window of this size and text of this
// character width and line height. The heading is at the top of every page;
// the columns start under it. A key's lines are never split across columns or
// pages. A section stays whole in a column where one can hold it; otherwise
// it goes on under its title marked "(more)". Left margin 24, no baseline
// below height - 16.
KeySheet layoutKeySheet(const std::vector<KeyGroup>& groups, float width,
                        float height, float cw, float lh);

// The typing line (round 3A-7), opened by g and z to name a value. What one
// key does to it: printable keys add, up to 40 characters; backspace and
// delete take the last away; return ends it to be made, escape unmade;
// anything else is ignored.
enum class Typed { Open, Enter, Escape };
Typed typeKey(std::string& line, int key);

} // namespace editor
} // namespace ofxManifold
