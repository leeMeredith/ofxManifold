#pragma once

// ofxManifoldEditor — listening in three dimensions, and the column of dots
// (PLAN-round3.md, round 3A-6).
//
// Audition moves through the 3D map. It starts on the level being edited, at
// that level's height under the point; holding up or down glides the point
// through the space between levels and on past them, where it is outside and
// silent, as off the edge of the map. These are the pure parts: where the
// point starts, how far a held key moves it, what the fader chart is handed
// there, and where the column of dots puts each level and the listening mark.
// The app holds the point and draws; everything it draws from is here, so it
// is tested by script like the model.
//
// No openFrameworks.

#include "ofxManifoldEditorChartLayout.h"
#include "ofxManifoldEditorModel.h"
#include "ofxManifoldEditorSelection.h"

#include <string>
#include <utility>
#include <vector>

namespace ofxManifold {
namespace editor {

// How fast a held key moves the listening point, in map units a second.
constexpr float kGlidePerSecond     = 0.25f;
constexpr float kGlidePerSecondFine = 0.05f;   // with shift

// Where audition starts: the CURRENT level's height under the point, so what
// is heard first is the level being edited. Off the floor plan, that level's
// starting height.
float listenStart(const Model& model, const Evaluation& floor);

// The level the listening point has reached at height z (3B-2e): the one it
// is on or above, read from the surfaces under it, bends and all -- held to
// the bottom below the levels and the top above them. Gliding the point in
// audition, that level becomes the one shown, as example-osc follows its
// point.
LevelID levelReached(const Model& model, const Evaluation& floor, float z);

// The listening point kept on the map (3B-6d): x and y each held to 0..1, the
// square nodes are kept in (3B-5h). Inside is unchanged; past an edge it stops
// at the edge. Inside the square but outside every region is allowed -- that
// is silence. Height is NOT limited: see glide().
glm::vec2 keepOnMap(glm::vec2 p);

// The listening point's height after holding up (+1) or down (-1) for
// `seconds`. Nothing special happens at a level: the point glides through.
float glide(float z, int direction, bool fine, float seconds);

// What the fader chart is handed with the listening point at the floor
// plan's evaluation and height z: the 3D map's channels, levels and silence
// there, and the selected nodes' part, from every level they are heard on.
// With one level, exactly chartLevels(): z changes nothing.
ChartLevels chartLevels3D(const Model& model, const Selection& sel,
                          const Evaluation& floor, float z);
// The same from 3D weights worked out already (3B-2d) -- by level position,
// as a player riding the levels has them (Levels::evaluateAtPosition).
ChartLevels chartLevels3D(const Model& model, const Selection& sel,
                          const Evaluation& floor, const Evaluation3D& e);

// The column of dots at the side of the plan view: one dot per level, the
// top level at the top, EVENLY spaced -- not by height, so two levels close
// together stay two readable dots. Shown only with two or more levels.
//
// The listening mark sits between the two dots whose levels the point lies
// between, as far along as it is between those levels (the t of the 3D
// weights). Outside -- above the top level or below the bottom one -- it
// sits half a space past the end dot, and `outside` says to grey it.
struct DotColumn {
    bool               shown   = false;   // two or more levels
    std::vector<float> dots;              // y of each level, bottom first
    LevelID            current = 0;       // the filled dot
    bool               marked  = false;   // listening, on the floor plan
    float              mark    = 0.0f;
    bool               outside = false;
};

DotColumn dotColumn(const Model& model, float top, float bottom,
                    bool listening, const Evaluation& floor, float z);
// The same from 3D weights worked out already (3B-2d); `above` says which
// end the mark goes past when they are outside.
DotColumn dotColumn(const Model& model, float top, float bottom,
                    bool listening, const Evaluation& floor,
                    const Evaluation3D& e, bool above);

// ---- the listening points (3B-6e) -----------------------------------------
//
// One listening point, or two. Each has its own place, its own height and a
// "height is free" flag: a point whose height is not free sits on the
// current level, wherever it is; a free one keeps the height it was glided
// to. One of them is CHOSEN -- the one moved last -- and the faders, the
// values line and the level shown follow it. This is the editor's own
// state: never saved, never in undo, never sent.
//
// The app turns presses and keys into these calls and, each frame, sets the
// height of every point that is not free to its level's height under it
// (followLevel). Everything else is decided here, so it is tested by script.
struct ListenPoint {
    glm::vec2 at{0.5f, 0.5f};
    float     z    = 0.0f;
    bool      free = false;     // height was glided to, not the level's
};

struct Listening {
    ListenPoint point[2];
    int         count  = 1;     // 1 or 2
    int         chosen = 0;     // 0 or 1, below count
};

// The chosen point: the one the faders, the values and the level follow.
const ListenPoint& chosenPoint(const Listening& l);

// Where V puts point 2: at `mouse` if it is over the map, else the map's
// centre, kept on the map; within kSecondTooNear of point 1 it is moved
// kSecondNudge to the right, or to the left if that would leave the map.
constexpr float kSecondTooNear = 0.05f;
constexpr float kSecondNudge   = 0.15f;
glm::vec2 secondPlace(glm::vec2 first, bool mouseOnMap, glm::vec2 mouse);

// Point 2 is added at `at`, on the current level (z, not free), and chosen.
// Nothing happens if it is there already.
void addSecond(Listening& l, glm::vec2 at, float z);
// Point 2 is taken away and point 1 is chosen. Nothing if there is one point.
void removeSecond(Listening& l);

// An audition press at `press` (screen) with the points at screens[0..1]:
// the nearest point becomes chosen, a tie going to the chosen one. Returns
// it; the app moves THAT point (moveListening) until release.
int pressListening(Listening& l, glm::vec2 press, const glm::vec2 screens[2]);
// Point i goes to `at`, kept on the map.
void moveListening(Listening& l, int i, glm::vec2 at);

// Up or down held for `seconds`: the chosen point glides and its height is
// free. The other keeps the height it has -- it is made free too, so a
// current level that changes with the glide cannot take it along.
void glideListening(Listening& l, int direction, bool fine, float seconds);
// Each point that is not free takes its level's height: z[i] under it.
void followLevel(Listening& l, const float z[2]);
// Audition ended: every point is back on the current level.
void endAudition(Listening& l);

// Every node value at the listening point (round 3A-7), in the order the
// values were made: read through the 3D weights, so it blends as the point
// glides between levels; off the map or outside the levels, each value's
// fallback.
std::vector<std::pair<std::string, float>>
valuesAt(const Model& model, const Evaluation& floor, float z);
// The same from 3D weights worked out already (3B-2d).
std::vector<std::pair<std::string, float>>
valuesAt(const Model& model, const Evaluation3D& e);

// Where the column sits in a map viewport: this far in from its top and its
// bottom, as a fraction of its height; 15 pixels right of it. The view draws
// it and the app hit-tests it from these, so they cannot drift apart.
constexpr float kColumnInset = 0.15f;
constexpr float kColumnOffset = 15.0f;

// Which level's dot a click at (x, y) is on -- within 8 pixels of it, in the
// column at `columnX` -- or -1.
int dotAt(const DotColumn& c, float columnX, float x, float y);

// Where dragging level k's dot by `pixels` (down positive) would put the
// level's start, with `gap` pixels between neighbouring dots: a gap is a
// quarter of the map, in steps of 0.01, stopping where a node or its start
// reaches a neighbour, touching (3B-2d) -- or a step short of it where that
// touch would not land in float -- so letting go always lands.
float levelDragTo(const Model& model, LevelID k, float pixels, float gap);

} // namespace editor
} // namespace ofxManifold
