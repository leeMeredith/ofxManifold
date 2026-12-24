// A scripted editing session, recorded frame by frame through the recording
// stand-in (tests/drawlog/ofMain.h). Built against example-editor as it is,
// it writes every drawing call of every frame to stdout. Two versions of the
// editor that should look identical must produce identical output.
//
// The window starts 1024 x 640. Where the map and the faders are is read
// from the app as it lays itself out (3A-10: the views give way to the key
// panel when it needs the room), so the script clicks the same things at
// any window or text size.

#include "ofApp.h"
#include "ofxManifoldEditorFiles.h"

#include <cstdio>

namespace {

ofApp* app = nullptr;
int frameNo = 0;

void frame(const char* what) {
    app->update();
    drawlog() += "==== frame " + std::to_string(frameNo++) + ": " + what + "\n";
    app->draw();
}

// Screen position of a map point, from the map's place now.
int sx(float x) {
    app->update();
    const ofRectangle v = app->mapArea();
    return int(std::lround(v.x + v.width * x));
}
int sy(float y) {
    app->update();
    const ofRectangle v = app->mapArea();
    return int(std::lround(v.y + v.height * (1.0f - y)));
}
// A point in the faders, given as it was on the 1024 x 640 window -- the
// band from x 24, 976 wide, y 502 down -- and placed in the band as it is.
int fx(int x) {
    app->update();
    return int(std::lround(app->faders().x0 + (x - 24) * app->faders().width / 976.0f));
}
int fy(int y) {
    app->update();
    return int(std::lround(app->faders().top + (y - 502)));
}

void click(int x, int y) { app->mousePressed(x, y, 0); app->mouseReleased(x, y, 0); }
void key(int k) { app->keyPressed(k); app->keyReleased(k); }
void hold(int k) { drawlogHeld().insert(k); }
void release(int k) { drawlogHeld().erase(k); }
// A key with command held.
void cmdKey(int k) {
    hold(OF_KEY_COMMAND);
    key(k);
    release(OF_KEY_COMMAND);
}
// cmd-+ or cmd-- until the text is this size, from `from`.
void textSize(int from, int to) {
    hold(OF_KEY_COMMAND);
    for (; from < to; ++from) key('=');
    for (; from > to; --from) key('-');
    release(OF_KEY_COMMAND);
}

} // namespace

int main() {
    ofApp a;
    app = &a;
    a.setup();
    frame("the example map");

    a.mouseMoved(fx(60), fy(560));
    frame("hover over the first fader");

    click(sx(0.30f), sy(0.50f));                   // O
    frame("O selected: links, fill lines, contributions");

    key('q');
    frame("fill step down");
    key('Q');
    frame("fine fill step down");

    hold(OF_KEY_SHIFT);
    click(sx(0.50f), sy(0.50f));                   // E as well
    release(OF_KEY_SHIFT);
    frame("O and E selected");

    key('b');
    frame("b on O and E");

    a.mousePressed(sx(0.90f), sy(0.65f), 0);       // C
    a.mouseDragged(sx(0.90f) - 10, sy(0.65f) + 14, 0);
    frame("dragging C: keys dimmed");
    a.mouseReleased(sx(0.90f) - 10, sy(0.65f) + 14, 0);
    frame("after the drag");

    // From empty space, a box around A and B (both at y 0.35).
    a.mousePressed(sx(0.97f), sy(0.25f), 0);
    a.mouseDragged(sx(0.60f), sy(0.42f), 0);
    frame("box select in progress");
    a.mouseReleased(sx(0.60f), sy(0.42f), 0);
    frame("box select done");

    a.keyPressed(' ');
    a.mousePressed(sx(0.40f), sy(0.55f), 0);
    a.mouseDragged(sx(0.42f), sy(0.52f), 0);
    frame("auditioning");
    a.mouseReleased(sx(0.42f), sy(0.52f), 0);
    a.keyReleased(' ');
    frame("audition released");

    key('v');
    frame("audition locked");
    key('v');

    click(fx(60), fy(560));
    frame("fader clicked");
    hold(OF_KEY_SHIFT);
    click(fx(120), fy(560));
    release(OF_KEY_SHIFT);
    frame("second fader shift-clicked");

    key('B');
    frame("B: every output");
    key('c');
    frame("c: back to its own output");

    key('4');
    frame("polar grid");
    key('}');
    key('r');
    frame("more spokes, rotated");
    key('3');
    frame("triangular grid");
    key('1');
    frame("free grid");

    key('d');
    frame("derived output");

    key('p');
    for (int i = 0; i < 30; ++i) key('o');
    frame("thirty more outputs");
    a.mouseMoved(fx(400), fy(560));
    frame("hover among narrow faders");

    key(OF_KEY_ESC);
    cmdKey('n');
    frame("empty map");
    key('p');
    click(sx(0.2f), sy(0.2f));
    click(sx(0.8f), sy(0.2f));
    click(sx(0.5f), sy(0.8f));
    frame("three nodes placed");
    key('a');
    key('f');
    frame("joined");

    hold(OF_KEY_COMMAND);
    key('z');
    release(OF_KEY_COMMAND);
    frame("undone");

    key('a');                                      // undo cleared it
    key(OF_KEY_DEL);
    frame("delete");

    // Round 3A-6: levels. Appended, so every frame above is as it was.
    cmdKey('e');
    key('n');
    key('n');
    key(OF_KEY_DOWN);
    frame("three levels, on the middle one: the column of dots");
    click(sx(0.30f), sy(0.50f));                   // O
    key('y');
    key('Y');
    frame("O raised on the middle level: its offset shown");
    a.keyPressed(' ');
    a.keyPressed(OF_KEY_UP);
    for (int i = 0; i < 30; ++i) a.update();       // half a second held
    frame("auditioning, glided up between the middle and top levels");
    a.keyReleased(OF_KEY_UP);
    for (int i = 0; i < 60; ++i) a.update();
    a.keyPressed(OF_KEY_UP);
    for (int i = 0; i < 60; ++i) a.update();
    frame("glided past the top level: outside, the mark greyed");
    a.keyReleased(OF_KEY_UP);
    a.keyReleased(' ');
    frame("audition released: back on the middle level");
    // 3A-6b: the dots answer the mouse; i and k move a whole level.
    {
        // the column as the map view places it: the map is 462 square at
        // (24, 24) in this window, the column 15 to its right, inset 15%
        const float x = 24.0f + 462.0f + 15.0f;
        const float top = 24.0f + 462.0f * 0.15f;
        const float bottom = 24.0f + 462.0f * 0.85f;
        click(int(x), int(top));                     // the top level's dot
        frame("clicked the top dot: level 3 current");
        a.mousePressed(int(x), int((top + bottom) / 2), 0);
        a.mouseDragged(int(x), int((top + bottom) / 2 + 20), 0);
        frame("dragging the middle dot down: its landing shown");
        a.mouseReleased(int(x), int((top + bottom) / 2 + 20), 0);
        frame("let go: the middle level moved");
    }
    key('i');
    key('K');
    frame("i then shift-k on the middle level");
    // 3A-7: a value named on the typing line, and set.
    key('g');
    for (char c : std::string("bright")) a.keyPressed(c);
    frame("typing a value's name");
    a.keyPressed(13);
    click(sx(0.30f), sy(0.50f));                   // O
    key('\'');
    key('\'');
    key('"');
    frame("O's bright raised: its number beside it, the readout");
    key('z');
    a.keyPressed(127);
    frame("z: the value's line, to rename or re-range");
    a.keyPressed(27);
    hold(OF_KEY_COMMAND);
    key('3');
    release(OF_KEY_COMMAND);
    frame("the 3D view, its levels keys beneath it, the rest beside");
    a.keyPressed(' ');
    a.keyPressed(OF_KEY_UP);
    for (int i = 0; i < 30; ++i) a.update();
    a.keyReleased(OF_KEY_UP);
    frame("auditioning between levels in the 3D view: the nodes heard glow");
    a.keyReleased(' ');
    hold(OF_KEY_COMMAND);
    key(OF_KEY_DEL);
    release(OF_KEY_COMMAND);
    frame("the middle level removed");

    // rounds 3A-8 and 3A-9: [ ] set what l lays out, shown at the mouse;
    // l lays it out where the mouse points.
    hold(OF_KEY_COMMAND);
    key('3');
    release(OF_KEY_COMMAND);
    cmdKey('n');
    key('4');
    a.mouseMoved(sx(0.52f), sy(0.79f));
    key(']');
    frame("] on the polar grid: 2 rings shown at the mouse, numbered");
    key('l');
    frame("l: 2 rings laid out, selected, on both levels");
    key('2');
    key(']');
    a.mouseMoved(sx(0.2f), sy(0.2f));
    key('l');
    frame("] then l on the square grid: a 4 x 4 block");
    key('3');
    a.mouseMoved(sx(0.75f), sy(0.3f));
    key(']');
    frame("] on the triangular grid: 8 nodes in triangles, previewed");
    key('l');
    frame("l: the 8 laid out");
    key('1');
    key('l');
    frame("l with the grid off: the key panel says why");

    // round 3A-10: c gives a silent node back its own output, C silences.
    cmdKey('e');
    click(sx(0.3f), sy(0.8f));
    hold(OF_KEY_SHIFT); key('C'); release(OF_KEY_SHIFT);
    frame("C: the selected node silent, the panel says c brings it back");
    key('c');
    frame("c: back to its own output");

    // round 3A-10: the panel at other window and text sizes -- the status
    // top left, the keys flowing into columns from the top right; when they
    // do not fit, the faders keep under the views and the panel runs to the
    // bottom, then the views give way.
    drawlogFonts() = true;
    drawlogWidth() = 1360; drawlogHeight() = 884;
    textSize(12, 13);
    textSize(13, 12);
    frame("1360 x 884, text 12: every key, in columns from the top right");
    textSize(12, 16);
    frame("text 16: the panel runs to the bottom beside the faders");
    textSize(16, 20);
    frame("text 20: the views give way; what still does not fit is counted");
    key('?');
    frame("?: every key over the whole window");
    key('x');
    frame("any key closes it, and does nothing else");
    hold(OF_KEY_COMMAND); key('3'); release(OF_KEY_COMMAND);
    textSize(20, 14);
    frame("text 14 with the 3D view open");
    drawlogWidth() = 1024; drawlogHeight() = 640;
    drawlogFonts() = false;
    textSize(14, 12);

    // round 3A-11: the grid fits the map; the lines a node is going to are
    // brighter, the nodes on them ringed; L lays out nodes only, F joins
    // the whole cells left.
    cmdKey('n');
    key('2');
    a.mouseMoved(sx(0.5f), sy(0.5f));
    key('L');
    frame("L: a block of nodes, not joined, the lines through the mouse");
    key(OF_KEY_ESC);
    click(sx(0.6f), sy(0.6f));
    key(OF_KEY_DEL);
    key('a');
    hold(OF_KEY_SHIFT); key('F'); release(OF_KEY_SHIFT);
    frame("a corner removed, F: the three whole squares joined");
    key(OF_KEY_ESC);
    a.mouseMoved(sx(0.4f), sy(0.81f));
    frame("hovering: the row and column through the grid point, nodes on them ringed");
    key('-'); key('-'); key('-');
    frame("- three times: 23 across, the tiles still fit");
    key('3');
    frame("the triangular grid, centred, whole triangles only");
    key('r'); key('r');
    frame("r r: turned 10 degrees about the middle");
    key('3');
    frame("3 again: straight");
    key('4');
    frame("the polar grid: whole rings only");

    // round 3B-2d: the octahedron, two levels meeting at the rim
    hold(OF_KEY_COMMAND); hold(OF_KEY_SHIFT);
    key('E');
    release(OF_KEY_SHIFT); release(OF_KEY_COMMAND);
    frame("shift-cmd-e: the octahedron -- two levels meeting at the rim");

    // round 3B-2e: ? three ways -- every key, none (the views larger), back
    key('?');
    frame("?: every key");
    key('?');
    frame("? again: no keys, the views as large as the window allows");
    key('?');
    frame("? a third time: the panel back");

    // round 3B-4b: S moves the picked output to the next speaker
    hold(OF_KEY_COMMAND); key('e'); release(OF_KEY_COMMAND);
    key(OF_KEY_TAB);
    hold(OF_KEY_SHIFT); key('S'); release(OF_KEY_SHIFT);
    frame("S: the picked output on the next speaker, its neighbour on the one it left");
    key('s');
    frame("s: back");

    // round 3B-5d: this level only; the whole level out a step; back
    key('t');
    frame("t: this level only, said in the panel");
    key('a'); key('6');
    frame("6: the selected nodes out on this level");
    key('x'); key('t');
    frame("x: back over their columns; t: every level again");

    // round 3B-5e: the shape drawn -- the current level's own plan, the
    // other level faint beneath it, and in the 3D view
    key('n'); key('a'); key('6'); key('6');
    frame("level 2 wider: drawn where its nodes are, level 1 faint under it");
    hold(OF_KEY_COMMAND); key('3'); release(OF_KEY_COMMAND);
    frame("the 3D view: the upper level wider than the lower");
    key(OF_KEY_DOWN);
    frame("level 1: its own shape, level 2 faint and wider");

    // round 3B-6e: a second listening point. Appended, so every frame above
    // is as it was. (tests/check_drawlog.py reads these frames by name.)
    hold(OF_KEY_COMMAND); key('3'); release(OF_KEY_COMMAND);   // 3D view off
    a.mouseMoved(sx(0.30f), sy(0.60f));
    frame("one listening point");
    key('V');
    frame("V: a second listening point at the mouse, chosen");
    hold(' ');
    a.mousePressed(sx(0.30f) + 3, sy(0.60f), 0);               // the near one: 2
    a.mouseDragged(sx(0.70f), sy(0.30f), 0);
    frame("space-drag moves the nearest point only");
    a.mouseReleased(sx(0.70f), sy(0.30f), 0);
    release(' ');
    a.mousePressed(sx(0.5f), sy(0.5f), 0);                     // not audition
    a.mouseReleased(sx(0.5f), sy(0.5f), 0);
    key('V');
    frame("V again: one listening point");

    // round 3B-6a-1: Z renames. Appended, so every frame above is as it was.
    // (tests/check_drawlog.py reads these frames by name.) A new map's names
    // are private; once a file has been opened they may be relied on, and a
    // rename that leaves faders behind says so; undoing cmd-n gives that back.
    {
        ofxManifold::editor::Model fileMap;
        fileMap.loadExample();
        ofxManifold::editor::savePair(fileMap, "build/drawlog_names");
        auto typeName = [&](const std::string& s, int erase) {
            for (int i = 0; i < erase; ++i) a.keyPressed(127);
            for (char c : s) a.keyPressed(c);
        };
        cmdKey('n');
        key('1');                                              // free grid
        click(sx(0.30f), sy(0.30f));                           // place a node
        click(sx(0.30f), sy(0.30f));                           // and select it
        key('Z');
        frame("Z on a new map's node: the typing line holds its name");
        a.keyPressed(27);
        frame("escape: name unchanged");
        key('Z');
        typeName("kick", 2);
        a.keyPressed(13);
        frame("renamed in a new map: no warning");

        drawlogLoadPath() = "build/drawlog_names.json";
        cmdKey('o');
        drawlogLoadPath().clear();
        click(sx(0.30f), sy(0.80f));                           // front
        key('Z');
        frame("Z on front in an opened map");
        typeName("x", 5);
        a.keyPressed(13);
        frame("renamed in an opened map: the message starts update rigs and OSC");

        cmdKey('n');
        click(sx(0.30f), sy(0.30f));
        click(sx(0.30f), sy(0.30f));
        key('Z');
        typeName("kick", 2);
        a.keyPressed(13);
        frame("renamed in a new map after an opened one: no warning");
        cmdKey('z'); cmdKey('z'); cmdKey('z');                 // rename, place, new
        click(sx(0.30f), sy(0.80f));
        key('Z');
        typeName("w", 1);
        a.keyPressed(13);
        frame("undo of cmd-n gives back that names may be relied on");

        key(27);                                               // nothing selected
        key('Z');
        frame("Z with no node selected: the picked fader");
        a.keyPressed(27);
        click(sx(0.30f), sy(0.50f));                           // O
        hold(OF_KEY_SHIFT);
        click(sx(0.50f), sy(0.50f));                           // and E
        release(OF_KEY_SHIFT);
        key('Z');
        frame("Z with two nodes selected: refused");
    }

    // round 3B-6a-3: the map draws the label the model gives. A node whose own
    // fader was named by hand is labelled with both, left: kick; an ordinary
    // one with its name alone. Appended, so every frame above is as it was.
    {
        auto typeName = [&](const std::string& s, int erase) {
            for (int i = 0; i < erase; ++i) a.keyPressed(127);
            for (char c : s) a.keyPressed(c);
        };
        cmdKey('n');
        key('1');                                              // free grid
        click(sx(0.30f), sy(0.30f));                           // place a node
        click(sx(0.30f), sy(0.30f));                           // and select it
        key('Z');
        typeName("left", 2);                                   // node and its fader: left
        a.keyPressed(13);
        a.keyPressed(27);                                      // nothing selected
        key('Z');                                              // the picked fader
        typeName("kick", 4);                                   // named by hand
        a.keyPressed(13);
        frame("a fader named by hand: the map draws left: kick");

        cmdKey('n');
        key('1');
        click(sx(0.30f), sy(0.30f));
        click(sx(0.30f), sy(0.30f));
        key('Z');
        typeName("drum", 2);                                   // node and its fader alike
        a.keyPressed(13);
        frame("an ordinary fader: the map draws the node's name alone");
    }

    // 3B-7a: what a node receives from others. Appended, so every frame
    // above is as it was. A fresh editor on the example map: the point at C,
    // which feeds the outputs of left and right; then the 3D view; then a
    // map of nodes feeding only their own outputs (the octahedron), where
    // nothing is received.
    {
        drawlog() += "==== frame " + std::to_string(frameNo++) + ": received: a fresh editor starts\n";
        ofApp fresh;
        app = &fresh;
        fresh.setup();
        cmdKey('e');                    // setup may reopen the last session's map
        fresh.keyPressed(' ');
        // a pixel inside the corner: the vertex itself rounds to outside the region
        fresh.mousePressed(sx(0.90f) - 1, sy(0.65f) + 1, 0);
        fresh.mouseDragged(sx(0.90f) - 1, sy(0.65f) + 1, 0);
        frame("received: the point at C -- left and right ringed, dashed");
        fresh.mouseReleased(sx(0.90f) - 1, sy(0.65f) + 1, 0);
        fresh.keyReleased(' ');
        cmdKey('3');
        frame("received: the point at C in the 3D view -- left and right in a shell");
        fresh.keyPressed(' ');
        fresh.mousePressed(sx(0.65f), sy(0.35f), 0);
        fresh.mouseDragged(sx(0.65f), sy(0.35f), 0);
        frame("received: the point at A, bound to nothing -- nothing ringed");
        fresh.mouseReleased(sx(0.65f), sy(0.35f), 0);
        fresh.keyReleased(' ');
        hold(OF_KEY_SHIFT);
        cmdKey('e');
        release(OF_KEY_SHIFT);
        fresh.keyPressed(' ');
        fresh.mousePressed(sx(0.50f), sy(0.50f), 0);
        fresh.mouseDragged(sx(0.50f), sy(0.50f), 0);
        frame("received: the octahedron, every node feeding its own output -- nothing ringed");
        fresh.mouseReleased(sx(0.50f), sy(0.50f), 0);
        fresh.keyReleased(' ');
    }

    std::fwrite(drawlog().data(), 1, drawlog().size(), stdout);
    return 0;
}
