#pragma once

// ofxManifoldEditor -- when names may be relied on outside (3B-6a-1).
//
// A rig, or a receiver listening for an output's name, can only have learned
// that name from a file or a rig. So a map nobody has saved, opened, or used a
// rig on is private: renaming in it cannot surprise anything outside. Once
// the map has been saved or opened, or a rig has been used on it or saved
// from it, its names may be relied on, and a rename says so.
//
// The rule is here, small and pure, so it is tested; the app holds the answer
// as its own state (not in the undo history) and carries it with the map's
// path, so undoing cmd-n gives back both. Round 3B-6a-2 (T, renumbering the
// levels' names) asks the same question.

namespace ofxManifold {
namespace editor {

enum class NameUse {
    Private,    // no file or rig has seen this map's names
    Relied      // a file or rig may have: a rename can leave something behind
};

// What happened to the map that decides it. Nothing else does: not editing,
// not renaming, not undo.
enum class NameEvent {
    MapSaved,     // saved to a file (save, save as)
    MapOpened,    // opened from a file
    RigUsed,      // a rig was used on it
    RigSaved,     // a rig was saved from it
    MapStarted    // new, or a built-in map loaded
};

inline NameUse nameUseAfter(NameEvent event) {
    switch (event) {
    case NameEvent::MapStarted: return NameUse::Private;
    case NameEvent::MapSaved:
    case NameEvent::MapOpened:
    case NameEvent::RigUsed:
    case NameEvent::RigSaved:   return NameUse::Relied;
    }
    return NameUse::Relied;   // unreachable; a name that cannot be placed is not private
}

} // namespace editor
} // namespace ofxManifold
