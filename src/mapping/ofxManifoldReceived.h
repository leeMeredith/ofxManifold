#pragma once

// What each node RECEIVES from other nodes (round 3B-7a).
//
// A node that is heard feeds the outputs it is bound to. When one of those
// outputs belongs to ANOTHER node (Map3D::owner), that node is receiving
// sound it does not make itself, and the views let it glow for it. This is
// that sum, with no drawing and no openFrameworks: given the map and the
// nodes heard, each with its level and weight, what does each node receive?
//
// For every heard node and every output it feeds:
//
//     amount = its weight x (that link's weight / all its links' weights)
//
// the share outputFraction() counts, BEFORE any trim, silence links included
// in the divisor. The amount goes to the output's recorded owner, on the
// owner's recorded level, or on the sender's level when the owner has none.
//
// Not received, so not listed (the totals say where each went):
//   silence                         a silence link, or a node bound to nothing
//   an output with no owner         one made with o, or whose node was removed
//   the sender's own output         the owner is the sender, on the sender's
//                                   level; the same output heard on ANOTHER
//                                   level is received there
// One step only: an owner receiving does not pass it on. Derived outputs
// (aggregators) are not links and never count.
//
// A weight that is not above 0 is not heard (a negative one is possible inside
// a non-convex region); it adds to no total either.

#include "ofxManifoldMap3D.h"

#include <cstddef>
#include <map>
#include <utility>
#include <vector>

namespace ofxManifold {

struct Receipt {
    NodeID  node   = InvalidNode;
    LevelID level  = 0;
    float   amount = 0.0f;
};

struct Received {
    // One entry per (node, level), by level and then node, amounts summed
    // over every sender.
    std::vector<Receipt> receipts;
    // Where the rest of the weight heard went. heard == the amounts in
    // receipts + own + unowned + silence.
    float own     = 0.0f;   // to the sender's own output on its own level
    float unowned = 0.0f;   // to outputs no node owns
    float silence = 0.0f;   // to silence, and a node bound to nothing
    float heard   = 0.0f;   // the whole weight heard
};

inline Received receivedFrom(const Map3D& map,
                             const std::vector<LevelWeight>& heard) {
    Received out;
    std::map<std::pair<LevelID, NodeID>, float> by;
    for (const LevelWeight& w : heard) {
        if (!(w.weight > 0.0f) || w.level >= map.count()) continue;
        out.heard += w.weight;
        const Mapping& lv = map.level(w.level);
        float sum = 0.0f;
        for (std::size_t k = 0; k < lv.linkCount(w.node); ++k) {
            sum += lv.link(w.node, k).weight;
        }
        if (!(sum > 0.0f)) {                 // no links: never divide by 0
            out.silence += w.weight;
            continue;
        }
        for (std::size_t k = 0; k < lv.linkCount(w.node); ++k) {
            const Link& l = lv.link(w.node, k);
            const float amount = w.weight * (l.weight / sum);
            if (l.kind == DestKind::Silence) {
                out.silence += amount;
                continue;
            }
            const OutputOwner o = map.owner(l.id);
            if (!o.node) {
                out.unowned += amount;
                continue;
            }
            const LevelID at = (o.level && *o.level < map.count())
                                   ? *o.level : w.level;
            if (*o.node == w.node && at == w.level) {
                out.own += amount;
                continue;
            }
            if (!(amount > 0.0f)) continue;      // a link of no weight: nothing sent
            by[{at, *o.node}] += amount;
        }
    }
    for (const auto& kv : by) {
        out.receipts.push_back(Receipt{kv.first.second, kv.first.first,
                                       kv.second});
    }
    return out;
}

} // namespace ofxManifold
