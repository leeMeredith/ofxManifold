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

// ---------------------------------------------------------------------------
// What a name may be (3B-6a-1)
// ---------------------------------------------------------------------------

// The characters a name may not hold: a space and the ones an OSC address
// cannot carry. The player's oscName replaces exactly these (a test holds the
// two together; src/mapping does not include the player).
inline const char* const kNameForbiddenChars = " #*,/?[]{}";

// A name's ending of the form -<digits> or -<digits>_<digits>, which says a
// level, else none.
inline std::optional<std::string> levelEnding(const std::string& name) {
    auto isDigit = [](char c) { return c >= '0' && c <= '9'; };
    std::size_t i = name.size();
    std::size_t d2 = 0;
    while (i > 0 && isDigit(name[i - 1])) { --i; ++d2; }
    if (d2 == 0) return std::nullopt;
    std::size_t at = i;            // start of the last digits
    if (at >= 2 && name[at - 1] == '_') {
        std::size_t j = at - 1, d1 = 0;
        while (j > 0 && isDigit(name[j - 1])) { --j; ++d1; }
        if (d1 > 0 && j >= 1 && name[j - 1] == '-') return name.substr(j - 1);
    }
    if (at >= 1 && name[at - 1] == '-') return name.substr(at - 1);
    return std::nullopt;
}

// Why a name cannot be used, or nothing when it can: empty; a forbidden
// character; an ending that says a level. `automatic` is the one name with
// such an ending that is allowed, because it is the output's own automatic
// name (its owner's name with its level on it).
inline std::optional<std::string> nameFault(
        const std::string& name,
        const std::optional<std::string>& automatic = std::nullopt) {
    if (name.empty()) return std::string("a name cannot be empty");
    if (name.find_first_of(kNameForbiddenChars) != std::string::npos) {
        return std::string("a name cannot hold a space or any of # * , / ? [ ] { }");
    }
    if (automatic && name == *automatic) return std::nullopt;
    if (const auto e = levelEnding(name)) {
        return "a name ending in " + *e + " means a level";
    }
    return std::nullopt;
}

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

// An output's automatic name: its owner's name on level 1, else the owner's
// name with the level it is recorded on, counted from 1 (front, front-2).
// None when it has no owner or no recorded level.
inline std::optional<std::string> automaticName(const std::string& ownerName,
                                                const OutputOwner& owner) {
    if (!owner.node || !owner.level) return std::nullopt;
    return *owner.level == 0 ? ownerName
                             : ownerName + "-" + std::to_string(*owner.level + 1);
}

// The name an output takes when its owner (named `from`) is renamed `to`, or
// nothing when it was named by hand: the part that is the owner's name is
// replaced and the ending kept (n3-2 becomes drum-2).
inline std::optional<std::string> followerName(const std::string& from,
                                               const std::string& to,
                                               const std::string& out) {
    if (!outputNamedFor(from, out)) return std::nullopt;
    return to + out.substr(from.size());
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
