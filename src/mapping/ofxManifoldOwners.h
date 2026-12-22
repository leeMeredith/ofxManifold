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
#include <algorithm>
#include <map>
#include <optional>
#include <string>
#include <unordered_set>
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

// ---------------------------------------------------------------------------
// Level numbers in names (3B-6a-2)
// ---------------------------------------------------------------------------

// The one choice of a node's own output on a level (3B-6i-1): the outputs
// recorded as that node's on that level; if several, the one the node feeds
// on that level; if that is still not one, the lowest output number.
inline TargetID ownOutputOnLevel(const Map3D& map, NodeID node, LevelID level) {
    if (level >= map.count()) return InvalidTarget;
    const Mapping& lv = map.level(level);
    std::vector<TargetID> mine;
    for (TargetID t = 0; t < lv.targetCount(); ++t) {
        const OutputOwner o = map.owner(t);
        if (o.node && *o.node == node && o.level && *o.level == level) {
            mine.push_back(t);
        }
    }
    if (mine.empty()) return InvalidTarget;
    for (TargetID t : mine) {
        for (std::size_t i = 0; i < lv.linkCount(node); ++i) {
            const Link& l = lv.link(node, i);
            if (l.kind == DestKind::Output && l.id == t) return t;
        }
    }
    return mine.front();
}

// What renumbering the names would change: the (output, new name) pairs, only
// for names that change, or why it could not be worked out.
struct LevelRenames {
    std::vector<std::pair<TargetID, std::string>> renames;
    std::optional<std::string>                    fault;
};

// The i-th name an output of node `who` on level `level` (0-based) may take,
// best first: its automatic name, then that with _2, _3 ...; on level 1, whose
// automatic name has no number, the node's name, then -1, -1_2, -1_3 ...
inline std::string levelNameChoice(const std::string& who, LevelID level, int i) {
    if (level == 0) {
        if (i == 0) return who;
        return who + "-1" + (i >= 2 ? "_" + std::to_string(i) : std::string());
    }
    const std::string a = who + "-" + std::to_string(level + 1);
    return i == 0 ? a : a + "_" + std::to_string(i + 1);
}

// Which names make the numbers match the levels. Considered: an output with a
// recorded node AND level whose name is that node's name, alone or with -N or
// -N_M. Each should have its automatic name. When two share a node and level,
// the one ownOutputOnLevel chooses (else the first in output order) gets it and
// the rest, in output order, the next choices. A name held by something that
// is not being renamed -- a hand-named output, a derived output, another node,
// an output with no level -- is skipped for the next choice. Names being
// renamed hold nothing, so they may swap. Pure; the same map twice gives the
// same answer, and after applying it nothing is left to change.
inline LevelRenames levelRenames(const Manifold2D& floor, const Map3D& map) {
    LevelRenames out;
    const Mapping& room = map.level(0);
    const TargetID T = static_cast<TargetID>(room.targetCount());

    struct Group {
        NodeID                node;
        LevelID               level;
        std::vector<TargetID> members;   // output order
    };
    std::vector<Group> groups;
    std::vector<char>  considered(T, 0);
    for (TargetID t = 0; t < T; ++t) {
        const OutputOwner o = map.owner(t);
        if (!o.node || !o.level || *o.node >= floor.nodeCount()
            || *o.level >= map.count()) {
            continue;
        }
        if (!outputNamedFor(floor.node(*o.node).name, room.targetName(t))) continue;
        considered[t] = 1;
        Group* g = nullptr;
        for (Group& have : groups) {
            if (have.node == *o.node && have.level == *o.level) { g = &have; break; }
        }
        if (!g) {
            groups.push_back(Group{*o.node, *o.level, {}});
            g = &groups.back();
        }
        g->members.push_back(t);
    }

    std::unordered_set<std::string> taken;      // held, or already given out
    for (TargetID t = 0; t < T; ++t) {
        if (!considered[t]) taken.insert(room.targetName(t));
    }
    for (const Aggregator& a : room.aggregators()) taken.insert(a.name);

    // Every name tried is one more than the names that could be in the way,
    // so the search always ends; the limit is only there to say so, not to loop.
    const std::size_t limit = taken.size() + T + floor.nodeCount() + 8;
    for (Group& g : groups) {
        const std::string& who = floor.node(g.node).name;
        const TargetID pick = ownOutputOnLevel(map, g.node, g.level);
        for (std::size_t i = 0; i < g.members.size(); ++i) {
            if (g.members[i] == pick) {
                std::rotate(g.members.begin(), g.members.begin() + i,
                            g.members.begin() + i + 1);
                break;
            }
        }
        for (std::size_t j = 0; j < g.members.size(); ++j) {
            std::string name;
            std::size_t tries = 0;
            for (int i = static_cast<int>(j);; ++i) {
                name = levelNameChoice(who, g.level, i);
                const NodeID other = floor.findNode(name);
                if (!taken.count(name) && (other == InvalidNode || other == g.node)) {
                    break;
                }
                if (++tries > limit) {
                    out.fault = "no free name for " + who + " on level "
                              + std::to_string(g.level + 1);
                    out.renames.clear();
                    return out;
                }
            }
            taken.insert(name);
            if (name != room.targetName(g.members[j])) {
                out.renames.emplace_back(g.members[j], name);
            }
        }
    }
    std::sort(out.renames.begin(), out.renames.end());
    return out;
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
