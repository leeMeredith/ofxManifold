// example-osc through the recording stand-in (tests/drawlog/ofMain.h), as
// session.cpp does the editor: every drawing call of every frame to stdout.
// Not checked against anything -- it shows the player's drawing runs on the
// editor's views (map, faders, level dots, 3D view) with nothing selected,
// and gives a record to compare when that drawing changes. The window is the
// stand-in's 1024 x 640; ofxOsc is tests/stub's, which sends nowhere.

#include "ofApp.h"
#include "ofxManifoldEditorFiles.h"

using namespace ofxManifold::editor;

#include <cstdio>

namespace {

ofApp* app = nullptr;
int frameNo = 0;

void frame(const char* what) {
    app->update();
    drawlog() += "==== frame " + std::to_string(frameNo++) + ": " + what + "\n";
    app->draw();
}

void key(int k) { app->keyPressed(k); app->keyReleased(k); }
void run(int frames) { for (int i = 0; i < frames; ++i) app->update(); }   // unrecorded
void shiftClick(int x, int y) {
    drawlogHeld().insert(OF_KEY_SHIFT);
    app->mousePressed(x, y, 0);
    app->mouseReleased(x, y, 0);
    drawlogHeld().erase(OF_KEY_SHIFT);
}

} // namespace

int main() {
    ofApp a;
    app = &a;
    a.setup();
    frame("the room, the floor's middle");
    key(OF_KEY_TAB);           frame("tab: the next output ringed");
    key('l');                  frame("links of every node");
    key('l');                  frame("links off");
    key('l');                  frame("links of the nodes heard");
    a.mousePressed(100, 100, 0);
    for (int k = 0; k < 6; ++k) frame("a click across the room, settling");
    a.mousePressed(90, 560, 0); frame("a click on a fader picks its output");
    a.mouseMoved(90, 560);     frame("hovering it: its numbers");
    key('+'); key('+'); key('_'); frame("shift - =: a hundredth at a time");
    key('3');                  frame("3D view off");
    key('3');                  frame("3D view on again");
    shiftClick(80, 80);        frame("shift-click FL: followed, pinned");
    a.mousePressed(225, 225, 0);
    frame("the point by RR: FL still followed");
    shiftClick(150, 150);      frame("shift-click on no node: the loudest again");
    key('E');                  frame("the editor's flat example");
    a.mousePressed(118, 176, 0);
    frame("the flat example, by O: the loudest followed");
    key('l');                  frame("links of the nodes heard");
    key('l');                  frame("links of every node");
    // Movement (3B-2). Each update is 1/60 s of the app's own seconds.
    key('e');                  frame("the room again, moved by hand");
    key('m');  run(40);        frame("m: jump -- stepped, on the map");
    key('m');  run(40);        frame("m: glide");
    key('c');                  frame("c: steps on your clicks");
    key(OF_KEY_RETURN); run(30); frame("return: one step");
    key('h');  key('c'); key('c'); run(70);
    frame("h: the height jumps on its own; steps on a timer again");
    key('n');  key('<'); key('{'); run(70);
    frame("n, <, {: a new seed, shorter travel, shorter steps");
    key('m');                  frame("m: your hand again");
    key('r');
    for (int i = 0; i < 10; ++i) { a.mouseDragged(100 + 6 * i, 150, 0); app->update(); }
    frame("recording: REC, the path drawn as it grows");
    for (int i = 10; i < 20; ++i) { a.mouseDragged(100 + 6 * i, 150, 0); app->update(); }
    key('r');  run(10);        frame("r, drag, r: the recording plays, its loop drawn");
    run(60);                   frame("the recording looping");
    key('r');                  frame("r again: the playing stops, your hand records anew");
    for (int i = 0; i < 15; ++i) { a.mouseDragged(150, 100 + 6 * i, 0); app->update(); }
    key('r');  run(20);        frame("r: the new recording plays");
    key('M');  run(20);        frame("M: your hand, the point where it was");
    // The height on its own: gliding while your hand drags the floor; then
    // by hand with the arrows while the floor glides.
    key('h');                  // jumps -> glides
    for (int i = 0; i < 40; ++i) { a.mouseDragged(120 + 3 * i, 130, 0); app->update(); }
    frame("h: the height glides while the point is dragged");
    key('h');                  // glides -> by hand
    key('m'); key('m'); key('m');   // hand -> recording -> jump -> glide
    a.keyPressed(OF_KEY_UP); run(40); a.keyReleased(OF_KEY_UP);
    frame("the floor glides; up held: the height rises by hand");
    key('M');
    // Height on the levels (3B-2c), over a bend: the room with its middle
    // level's FR raised, saved as a pair and opened with o.
    {
        Model bent;
        bent.loadRoom();
        bent.goToLevel(1);
        Selection fr;
        fr.toggle(bent.manifold().findNode("FR"));
        for (int i = 0; i < 3; ++i) bent.raise(fr, +1, false);
        savePair(bent, "/tmp/drawlog-bent-room.json");
        drawlogLoadPath() = "/tmp/drawlog-bent-room.json";
        key('o');
        drawlogLoadPath().clear();
    }
    a.mousePressed(110, 230, 0);   // by RL, away from the bend
    frame("the bent room opened: on level 1, away from the bend");
    a.keyPressed(OF_KEY_UP); run(60); a.keyReleased(OF_KEY_UP);
    frame("up for a second: one level, onto the middle");
    a.mousePressed(224, 90, 0);    // by FR, inside, where the middle is raised
    run(2);                        frame("over FR: the same level position, the height risen with the bend");
    key('k');                      frame("k: past the levels -- no jump");
    a.keyPressed(OF_KEY_UP); run(90); a.keyReleased(OF_KEY_UP);
    frame("up past the top: silent, the bend's gap carried on");
    key('k');                      frame("k: in plain units -- no jump");
    key('k');                      frame("k: on the levels again -- held to the top");
    // The octahedron (3B-2d): two levels meeting at the rim. Riding u up by
    // the rim, the faces are one height there, but u still says how far up
    // the point is: heard half on each level, not taken for either.
    key('x');                      frame("x: the octahedron -- two levels meeting at the rim");
    a.mousePressed(222, 149, 0);   // by E, just inside the rim
    run(2);                        frame("by the rim at E: on the bottom face");
    a.keyPressed(OF_KEY_UP); run(30); a.keyReleased(OF_KEY_UP);
    frame("up half a level by the rim: the height barely moves, both levels heard");
    a.mousePressed(149, 149, 0);   // over the centre
    run(2);                        frame("over the centre: the same u, half way between the apexes");
    // Round 3B-2f: point 1 moved from outside, on the answer port (57121,
    // the first free here): taken, moved, refused off the plan, taken back
    // by the hand. What the app sends back is printed as "# osc out".
    {
        auto send = [&](const std::string& address, std::vector<float> fs,
                        std::vector<int> is, int fromPort = 57120) {
            ofxOscMessage m;
            m.setAddress(address);
            for (int v : is) m.addIntArg(v);
            for (float v : fs) m.addFloatArg(v);
            m.setRemoteEndpoint("127.0.0.1", fromPort);
            ofxOscStubInbox()[57121].push_back(m);
        };
        auto sent = [&]() {
            for (const auto& o : ofxOscStubOutbox()) {
                const std::string& a = o.second.getAddress();
                if (a.find("/point/") == std::string::npos) continue;
                std::printf("# osc out %s %s", o.first.c_str(), a.c_str());
                for (std::size_t k = 0; k < o.second.getNumArgs(); ++k) {
                    if (o.second.getArgType(k) == OFXOSC_TYPE_INT32)
                        std::printf(" %d", o.second.getArgAsInt32(k));
                    else if (o.second.getArgType(k) == OFXOSC_TYPE_FLOAT)
                        std::printf(" %g", o.second.getArgAsFloat(k));
                    else std::printf(" \"%s\"", o.second.getArgAsString(k).c_str());
                }
                std::printf("\n");
            }
            ofxOscStubOutbox().clear();
        };
        key('e');                  // the room again
        ofxOscStubOutbox().clear();
        send("/manifold/room/point/1/take", {}, {1, 9002});
        run(2); sent();            frame("point 1 taken from outside: its own movement stops");
        send("/manifold/room/point/1/xy", {0.3f, 0.7f}, {});
        send("/manifold/room/point/1/u", {1.5f}, {});
        run(2); sent();            frame("moved from outside: near FL, half way up the middle level");
        send("/manifold/room/point/1/xy", {0.95f, 0.5f}, {});
        send("/manifold/room/point/1/take", {}, {1, 0}, 57300);
        run(2); sent();            frame("off the plan, refused; a second sender refused, answered");
        a.mousePressed(150, 150, 0);
        run(2); sent();            frame("the hand takes it back: the sender told it is lost");

        // Round 3B-2g: more than one point. Two added at the mouse, the
        // third set gliding while point 1 is chosen again and dragged; the
        // third taken from outside, then removed: its sender told.
        a.mouseMoved(90, 90);   key('a'); run(2);
        frame("a: point 2 at the mouse, chosen -- every point drawn, numbered");
        a.mouseMoved(220, 220); key('a'); run(2);
        key('m'); key('m'); key('m'); run(40);   // follow -> hand -> jump -> glide
        frame("a again: point 3, gliding on its own");
        key(OF_KEY_LEFT); key(OF_KEY_LEFT);
        a.mousePressed(150, 150, 0);
        for (int i = 0; i < 10; ++i) { a.mouseDragged(150 + 4 * i, 150, 0); app->update(); }
        a.mouseReleased(190, 150, 0);
        frame("left twice: point 1 chosen and dragged; point 3 still gliding");
        sent();
        send("/manifold/room/point/3/take", {}, {7, 0});
        run(2); sent();            frame("point 3 taken from outside");
        key('A'); run(2); sent();  frame("A: point 3 removed -- its sender told; its levels sent at 0 once");
        key(OF_KEY_RIGHT);         frame("right: point 2 chosen");

        // Round 3B-2i: following. Steps on clicks; point 3 added behind
        // point 2, which follows point 1: point 1 dragged a step at a time,
        // the line a step behind; then point 1 still, the others closing up
        // to the gap and waiting there.
        key('c');                  // steps on your clicks
        key(OF_KEY_LEFT);          // point 1
        a.mouseMoved(60, 200); key('a'); run(2);
        frame("a: point 3, following point 2 -- it waits a step");
        key(OF_KEY_LEFT); key(OF_KEY_LEFT);
        const int path[][2] = {{80, 80}, {140, 90}, {200, 120}, {240, 180}};
        for (const auto& at : path) {
            a.mousePressed(at[0], at[1], 0);
            a.mouseDragged(at[0], at[1], 0);
            a.mouseReleased(at[0], at[1], 0);
            key(OF_KEY_RETURN); run(40);
        }
        frame("point 1 dragged, a step each time: points 2 and 3 a step behind, in a line");
        key(OF_KEY_RETURN); run(40); key(OF_KEY_RETURN); run(40); key(OF_KEY_RETURN); run(40);
        frame("point 1 still: the others close up and wait at the gap");
        key('g'); key(OF_KEY_RETURN); run(40);
        frame("g: a wider gap -- they keep further back");
    }
    key('?');                      frame("?: every key");
    key('?');                      frame("? again: no keys, the map and the 3D view larger");
    key('?');                      frame("? a third time: the panel back");
    a.mousePressed(300, 300, 0); frame("a click: back to the map");
    key('b');                  frame("b: SuperCollider's bars -- no phase heard");
    // A shaped map (3B-5f): the room as a stadium, each level wider than the
    // one below, saved as a pair and opened with o.
    {
        Model stadium;
        stadium.loadRoom();
        Selection all;
        all.selectAll(stadium.manifold().nodeCount());
        stadium.goToLevel(1);
        for (int i = 0; i < 3; ++i) stadium.shapeLevel(all, +1, false, ofxManifold::Grid());
        stadium.goToLevel(2);
        for (int i = 0; i < 6; ++i) stadium.shapeLevel(all, +1, false, ofxManifold::Grid());
        savePair(stadium, "/tmp/drawlog-stadium.json");
        drawlogLoadPath() = "/tmp/drawlog-stadium.json";
        key('o');
        drawlogLoadPath().clear();
    }
    a.mousePressed(150, 150, 0);
    run(2);                    frame("the stadium opened: level 1 drawn in its own shape, the wider levels faint");
    a.mousePressed(72, 150, 0);    // past the floor plan's edge
    run(2);                    frame("past the edge of level 1: off the map, down here");
    a.keyPressed(OF_KEY_UP); run(130); a.keyReleased(OF_KEY_UP);
    frame("up two levels at the same spot: inside the wider top level, and heard");
    std::fwrite(drawlog().data(), 1, drawlog().size(), stdout);
    return 0;
}
