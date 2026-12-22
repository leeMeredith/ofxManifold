#include "ofxManifoldEditorText.h"

#include <algorithm>

namespace ofxManifold {
namespace editor {

// Loaded at 72 dots per inch, so a size in points is a size in pixels, as
// on the rest of the Mac; openFrameworks' default of 96 made every size a
// third larger than asked. Reloaded only when the size changes. Character
// width is measured over ten characters, since a single one can round.
//
// Whole letters: openFrameworks samples a font's atlas with GL_NEAREST at
// sizes of 20 and under (GL_LINEAR above), and glyphs land on fractional
// positions, so nearest drops a row or column of pixels and an e looks like
// a c. So the font is loaded at size x k, over 20, and drawn scaled by 1/k;
// the measures are divided by k, so callers see the sizes they chose.
void Text::fit() {
    if (size_ == loaded_) return;
    loaded_ = size_;
    scale_ = std::max(2, 20 / std::max(1, size_) + 1);   // size x scale_ > 20
    if (font_.load(OF_TTF_MONO, loaded_ * scale_, true, true, false, 0.3f, 72)) {
        cw_ = font_.stringWidth("0000000000") / 10.0f / float(scale_);
        lh_ = font_.getLineHeight() / float(scale_);
    } else {
        scale_ = 1;
        cw_ = 8.0f;
        lh_ = 13.0f;
    }
}

void Text::draw(const std::string& s, float x, float y) const {
    if (font_.isLoaded()) {
        ofPushMatrix();
        ofTranslate(x, y);
        ofScale(1.0f / float(scale_), 1.0f / float(scale_));
        font_.drawString(s, 0.0f, 0.0f);
        ofPopMatrix();
    } else ofDrawBitmapString(s, x, y);
}

} // namespace editor
} // namespace ofxManifold
