#pragma once

// ofxManifoldEditor — the side panel: status, the output being acted on, the keys.
//
// A VIEW: it draws, and only reads. Needs openFrameworks, so it is kept out of
// the logic headers (ofxManifoldEditor.h) and reached through
// ofxManifoldEditorViews.h. Lifted from example-editor's ofApp unchanged, and
// checked unchanged: the recorded drawing calls of a scripted session match
// before and after the move (tests/drawlog).

#include "ofxManifoldEditorKeys.h"
#include "ofxManifoldEditorScene.h"

#include <string>
#include <vector>

namespace ofxManifold {
namespace editor {

// What the panel shows beyond the model: what the app knows.
struct PanelStatus {
    bool        auditionLocked = false;
    std::string name = "untitled";        // the open pair
    bool        unsaved = false;
    std::string message;
    bool        messageShown = false;
    bool        warning = false;           // the message is a refusal
};

// In fixed zones, so nothing pushes anything else: status, the message, the
// output being acted on, then the keys -- grouped, lit or dim from `keys`,
// the same KeyContext the app asks before acting.
void drawPanel(const Scene& s, const GridLook& look, const PanelStatus& st,
               const KeyContext& keys);

// ? (3A-10, pages in 3B-6h): every key over the whole window, in columns, at
// the same text size, each with its whole action, what it is for and, if it
// would not act now, why -- laid out by layoutKeySheet(), page `page` (from
// 0, kept in range). Any key but left, right and ? or a click closes it.
void drawKeySheet(const Scene& s, const KeyContext& keys, std::size_t page);

// Sections where flowKeys put them (3B-2g): each header in its colour with a
// rule under it, then its rows -- keys, or state lines; and the note of what
// did not fit, "+ N " and `more`. The editor's panel and ? page draw with
// it, and so does a player's.
void drawKeyGroups(const Text& text, const std::vector<KeyGroup>& groups,
                   const KeyFlow& flow,
                   const std::string& more = "more -- ? shows every key");

// keyGroupHeight, panelTop, panelKeysTop and the window's layout are in
// ofxManifoldEditorKeys.h: arithmetic, checked without openFrameworks.

} // namespace editor
} // namespace ofxManifold
