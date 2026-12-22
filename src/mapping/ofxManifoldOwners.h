#pragma once

// ofxManifold -- who an output belongs to, worked out from names (3B-6i-2).
//
// Every output records its owner (OutputOwner, in Map3D). Two places need to
// ask what the NAMES and BINDINGS say that owner is: a map just opened from a
// file older than version 4 of the outputs file, and the saver, which writes
// owners into the file only when they differ from this answer. So the rule
// lives here, once, and the editor's Model and the serializer both call it.
//
// Pure: it reads the floor plan, the map and an output, and changes nothing.

#include "../core/ofxManifold2D.h"
#include "ofxManifoldMap3D.h"

#include <cstdlib>
#include <optional>
#include <string>
#include <vector>

namespace ofxManifold {

// Is `out` node nm's own output: nm, or nm-<digits>, maybe with _<digits>
// added to keep it unique?
inline bool outputNamedFor(const std::string& nm, const std::string& out) {
    if (out == nm) return true;
    if (out.size() <= nm.size() + 1 || out.compare(0, nm.size(), nm) != 0
        || out[nm.size()] != '-') {
        return false;
    }
    std::size_t i = nm.size() + 1;
    auto digits = [&]() {
        const std::size_t from = i;
        while (i < out.size() && out[i] >= '0' && out[i] <= '9') ++i;
        return i > from;
    };
    if (!digits()) return false;
    if (i == out.size()) return true;
    if (out[i] != '_') return false;
    ++i;
    return digits() && i == out.size();
}

// The 1-based level an own output of node nm is named for: nm alone is
// level 1, nm-<level> (maybe with _<digits>) is that level. Only for an out
// that outputNamedFor(nm, out) says is nm's.
inline int levelNamedIn(const std::string& nm, const std::string& out) {
    if (out == nm) return 1;
    return std::atoi(out.c_str() + nm.size() + 1);
}

// The owner that names and bindings give output t (3B-6i-1, moved here
// unchanged in 3B-6i-2).
//
// Node: the node of that exact name, else the first node it is named after.
// Level: the level the name says, if there is one -- unless the node feeds
// the output on exactly one OTHER level and, on the level the name says, feeds
// a different output of its own: then the name is out of date (a level went in
// below it) and the level it is fed on wins. If the name's level is not there,
// the one level the node feeds it on, if there is exactly one; else none.
inline OutputOwner ownerFromNames(const Manifold2D& floor, const Map3D& map,
                                  TargetID t) {
    const Mapping& room = map.level(0);
    if (t >= room.targetCount()) return OutputOwner{};
    const std::string& nm = room.targetName(t);
    NodeID node = floor.findNode(nm);
    for (NodeID n = 0; node == InvalidNode && n < floor.nodeCount(); ++n) {
        if (outputNamedFor(floor.node(n).name, nm)) node = n;
    }
    if (node == InvalidNode) return OutputOwner{};

    const std::string& who = floor.node(node).name;
    std::vector<LevelID> fed;
    for (LevelID k = 0; k < map.count(); ++k) {
        const Mapping& lv = map.level(k);
        for (std::size_t i = 0; i < lv.linkCount(node); ++i) {
            const Link& l = lv.link(node, i);
            if (l.kind == DestKind::Output && l.id == t) {
                fed.push_back(k);
                break;
            }
        }
    }
    const int say = levelNamedIn(who, nm) - 1;
    std::optional<LevelID> level;
    if (say >= 0 && static_cast<LevelID>(say) < map.count()) {
        level = static_cast<LevelID>(say);
        if (fed.size() == 1 && fed[0] != *level) {
            const Mapping& here = map.level(*level);
            for (std::size_t i = 0; i < here.linkCount(node); ++i) {
                const Link& l = here.link(node, i);
                if (l.kind == DestKind::Output && l.id != t
                    && outputNamedFor(who, room.targetName(l.id))) {
                    level = fed[0];
                    break;
                }
            }
        }
    } else if (fed.size() == 1) {
        level = fed[0];
    }
    return OutputOwner{node, level};
}

// Does every output's recorded owner equal what ownerFromNames says? Then a
// file needs no owners written in it, since opening works them out the same.
inline bool ownersFollowNames(const Manifold2D& floor, const Map3D& map) {
    for (TargetID t = 0; t < map.level(0).targetCount(); ++t) {
        const OutputOwner have = map.owner(t);
        const OutputOwner want = ownerFromNames(floor, map, t);
        if (have.node != want.node || have.level != want.level) return false;
    }
    return true;
}

} // namespace ofxManifold
