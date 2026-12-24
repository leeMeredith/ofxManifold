#include "ofxManifoldEditorLevelView.h"

#include "ofxManifoldEditorListening.h"

#include <algorithm>
#include <cmath>

namespace ofxManifold {
namespace editor {

namespace {

// The map is drawn this many world units across: the floor plan's 0..1 in x
// and y, and the same scale in height, so a level a quarter of the map above
// another is drawn a quarter of the map's width above it.
float worldSize(const ofRectangle& area) {
    return std::min(area.getWidth(), area.getHeight()) * 0.9f;
}

// One closed circle of 48 short straight segments about c, in the plane
// spanned by the unit vectors u and v.
void drawRing3D(const glm::vec3& c, float radius,
                const glm::vec3& u, const glm::vec3& v) {
    const int kSegments = 48;
    const float step = 6.2831853f / float(kSegments);
    glm::vec3 prev = c + u * radius;
    for (int i = 1; i <= kSegments; ++i) {
        const float a = step * float(i);
        const glm::vec3 next = c + (u * std::cos(a) + v * std::sin(a)) * radius;
        ofDrawLine(prev, next);
        prev = next;
    }
}

} // namespace

void aimLevelView(ofEasyCam& cam, const ofRectangle& area) {
    const float S = worldSize(area);
    cam.setControlArea(area);
    cam.setPosition(0.0f, S * 0.7f, S * 1.2f);
    cam.lookAt(glm::vec3(0.0f));
    cam.setTarget(glm::vec3(0.0f));
    cam.setDistance(S * 1.4f);
}

void drawLevelView(const Scene& s, ofEasyCam& cam, const ofRectangle& area) {
    const Model& model = *s.model;
    const Manifold2D& m = model.manifold();
    const Levels& lv = model.map3d().levels();
    const std::size_t n = lv.count();
    const LevelID cur = model.currentLevel();
    const float S = worldSize(area);
    // Centred on the middle of the levels' starting heights.
    const float zMid = (lv.base(0) + lv.base(n - 1)) * 0.5f;

    // Floor plan x across, height up, floor plan y away from the viewer.
    auto at = [&](glm::vec2 p, float z) {
        return glm::vec3((p.x - 0.5f) * S, (z - zMid) * S, -(p.y - 0.5f) * S);
    };
    auto nodeAt = [&](LevelID k, NodeID i) {
        // where the node is on that level: off its column, if it is (3B-5e)
        return at(lv.place(m, k, i), lv.height(k, i));
    };

    ofPushStyle();
    ofNoFill();
    ofSetLineWidth(1.0f);
    ofSetColor(60, 64, 76);
    ofDrawRectangle(area);

    cam.begin(area);
    ofSetSphereResolution(8);

    // Each node straight up to itself on the level above.
    ofSetColor(90, 96, 112, 140);
    for (LevelID k = 0; k + 1 < n; ++k) {
        for (NodeID i = 0; i < m.nodeCount(); ++i) {
            ofDrawLine(nodeAt(k, i), nodeAt(k + 1, i));
        }
    }

    // Each level's regions, the current one brighter and drawn last.
    for (std::size_t pass = 0; pass < 2; ++pass) {
        for (LevelID k = 0; k < n; ++k) {
            if ((k == cur) != (pass == 1)) continue;
            ofSetLineWidth(k == cur ? 2.0f : 1.0f);
            if (k == cur) ofSetColor(190, 200, 220, 235);
            else          ofSetColor(120, 126, 140, 120);
            for (RegionID r = 0; r < m.regionCount(); ++r) {
                const auto& ids = m.region(r).ids();
                for (std::size_t j = 0; j < ids.size(); ++j) {
                    ofDrawLine(nodeAt(k, ids[j]),
                               nodeAt(k, ids[(j + 1) % ids.size()]));
                }
            }
        }
    }

    // The glow (3A-6c): each node's live share on each level it is heard on,
    // as the 2D map's halos -- area in proportion to the share, a grey rim
    // for what goes to silence and a green core for what reaches outputs --
    // so the nodes being heard light up as the listening point moves between
    // and through the levels. Behind the nodes.
    ofFill();
    const Evaluation& heard = *s.evaluation;
    if (heard.inside) {
        const Evaluation3D e3 = lv.evaluate(heard, s.listeningZ);
        const float r = S * 0.008f;
        const float K = (S * 0.06f) * (S * 0.06f) - r * r;   // full share
        for (const LevelWeight& w : e3.weights) {
            if (w.weight <= 0.0f || w.node >= m.nodeCount()) continue;
            const float frac = model.map3d().level(w.level)
                                    .outputFraction(w.node);
            const glm::vec3 p = nodeAt(w.level, w.node);
            ofSetColor(120, 126, 140, 70);
            ofDrawSphere(p, std::sqrt(r * r + K * w.weight));
            if (frac > 0.0f) {
                ofSetColor(120, 200, 160, 95);
                ofDrawSphere(p, std::sqrt(r * r + K * w.weight * frac));
            }
        }
    }

    // What nodes receive from other nodes (3B-7a): an open pale-blue shell
    // outside the node's own glow, its area grown by the amount received as
    // the glow's is by the weight. Behind the nodes. Three rings at right
    // angles -- one flat in the level's plane, two upright -- not a wire
    // sphere, so the glow inside stays in view (3B-7a2).
    if (heard.inside) {
        const Evaluation3D e3 = lv.evaluate(heard, s.listeningZ);
        const Received got = receivedFrom(model.map3d(), e3.weights);
        const float r = S * 0.008f;
        const float K = (S * 0.06f) * (S * 0.06f) - r * r;
        if (!got.receipts.empty()) {
            ofPushStyle();
            ofNoFill();
            ofSetLineWidth(1.0f);
            for (const Receipt& rc : got.receipts) {
                if (!(rc.amount > 0.0f) || rc.node >= m.nodeCount()) continue;
                float own = 0.0f;           // the glow just drawn there
                for (const LevelWeight& w : e3.weights) {
                    if (w.node == rc.node && w.level == rc.level
                        && w.weight > 0.0f) own += w.weight;
                }
                const glm::vec3 c = nodeAt(rc.level, rc.node);
                const float radius = std::sqrt(r * r + K * own + K * rc.amount);
                const glm::vec3 ex(1.0f, 0.0f, 0.0f), ey(0.0f, 1.0f, 0.0f),
                                ez(0.0f, 0.0f, 1.0f);
                ofSetColor(190, 230, 255, 200);
                drawRing3D(c, radius, ex, ez);      // flat, in the level's plane
                drawRing3D(c, radius, ex, ey);      // upright
                drawRing3D(c, radius, ey, ez);      // upright, across the other
            }
            ofPopStyle();
        }
    }

    // The nodes of EVERY level: each level is a copy of the floor plan, so
    // each has its own nodes. The current level's brighter and larger, its
    // selected ones in the selection's yellow.
    for (LevelID k = 0; k < n; ++k) {
        for (NodeID i = 0; i < m.nodeCount(); ++i) {
            if (k == cur && s.selection->contains(i)) ofSetColor(255, 214, 90);
            else if (k == cur) ofSetColor(190, 200, 220);
            else               ofSetColor(130, 136, 152, 200);
            ofDrawSphere(nodeAt(k, i), S * (k == cur ? 0.008f : 0.006f));
        }
    }

    // The listening point, and a line dropped to the level below it: green
    // among the levels, grey outside them.
    const Evaluation& ev = heard;
    if (ev.inside) {
        const Evaluation3D e = lv.evaluate(ev, s.listeningZ);
        const glm::vec3 p = at(s.listeningPoint, s.listeningZ);
        if (e.inside) ofSetColor(120, 200, 160);
        else          ofSetColor(110, 115, 125);
        ofDrawSphere(p, S * 0.012f);
        float below = 0.0f;
        bool drop = false;
        if (e.inside) {
            below = lv.heightAt(e.below, ev.weights);
            drop = true;
        } else if (s.listeningZ > lv.heightAt(n - 1, ev.weights)) {
            below = lv.heightAt(n - 1, ev.weights);      // above the top
            drop = true;
        }
        if (drop) {
            ofSetLineWidth(1.0f);
            ofDrawLine(p, at(s.listeningPoint, below));
        }
    }

    // A player's other points (3B-2g), each in its colour; the chosen one
    // is the listening point above.
    for (const PointMark& p : s.points) {
        if (p.chosen) continue;
        ofSetColor(p.colour);
        ofDrawSphere(at(p.position, p.z), S * 0.010f);
    }

    cam.end();
    ofPopStyle();
}

} // namespace editor
} // namespace ofxManifold
