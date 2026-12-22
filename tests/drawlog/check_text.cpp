// Text (3B-6h2): for every size the editor can ask for, the font is loaded
// over 20 -- so openFrameworks samples it with GL_LINEAR, not GL_NEAREST --
// the size and measures callers see are the ones they chose, and drawing
// is scaled back down. Exits non-zero on the first failure.

#include "ofxManifoldEditorText.h"

#include <cmath>
#include <cstdio>

int main() {
    drawlogFonts() = true;
    int bad = 0;
    for (int size = 8; size <= 24; ++size) {
        ofxManifold::editor::Text t;
        t.setSize(size);
        t.fit();
        const int loaded = drawlogLastLoad();
        if (loaded <= 20) { std::printf("size %d loaded at %d, not over 20\n", size, loaded); ++bad; }
        if (t.size() != size) { std::printf("size %d reports %d\n", size, t.size()); ++bad; }
        if (std::fabs(t.charWidth() - 0.602f * size) > 0.01f ||
            std::fabs(t.lineHeight() - 1.17f * size) > 0.01f) {
            std::printf("size %d: measures %.3f x %.3f are not the chosen size's\n",
                        size, t.charWidth(), t.lineHeight());
            ++bad;
        }
        drawlog().clear();
        t.draw("e", 10.0f, 20.0f);
        if (drawlog().find("scale") == std::string::npos) {
            std::printf("size %d: drawn without scaling back down\n", size);
            ++bad;
        }
    }
    if (bad) return 1;
    std::printf("check_text: sizes 8 to 24 load over 20, measure as chosen\n");
    return 0;
}
