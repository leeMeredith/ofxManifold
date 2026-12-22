// The editor window's layout (round 3A-10), checked at many window and text
// sizes without openFrameworks: layoutEditor() and flowKeys() are what the
// app draws from, so what holds here holds on screen.
//
// Every key line inside the panel and above the faders; no two lines on top
// of each other; every key placed once, in order, or counted as left out;
// the views never below six tenths of their size; the levels keys under the
// 3D view above the faders. And at the sizes an editor is used at, every key
// shown -- the panel's job.
//
//   make panel        (part of make test)

#include "ofxManifoldEditor.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace ofxManifold;
using namespace ofxManifold::editor;

namespace {

int failures = 0;

void fail(const std::string& where, const std::string& what) {
    if (++failures <= 20) std::printf("  FAIL  %s: %s\n", where.c_str(), what.c_str());
}

std::size_t entryCount(const std::vector<KeyGroup>& g) {
    std::size_t n = 0;
    for (const KeyGroup& k : g) n += k.entries.size();
    return n;
}

// The flow's promises, for any room.
void checkFlow(const std::string& where, const std::vector<KeyGroup>& groups,
               const KeyFlow& f, float x, float right, float top,
               float keysTop, float bottom, float cw, float lh) {
    const float row = lh + 1.0f;
    for (const KeyLine& l : f.lines) {
        if (l.x < x - 0.5f || l.x + float(f.chars) * cw > right + 0.5f) {
            fail(where, "a line runs past the panel's sides");
            return;
        }
        if (l.y > bottom + 0.5f) { fail(where, "a line below the panel's bottom"); return; }
        const bool firstColumn = l.x < x + 0.5f;
        if (l.y < (firstColumn ? keysTop : top) - 0.5f) {
            fail(where, "a line above its column's top");
            return;
        }
    }
    // The first column starts under the status; every other one at the top.
    for (std::size_t c = 0; c < f.columns; ++c) {
        const float cx = x + float(c) * f.columnWidth;
        float first = 1e9f;
        for (const KeyLine& l : f.lines) {
            if (std::fabs(l.x - cx) < 0.5f) first = std::min(first, l.y);
        }
        if (first > 1e8f) continue;
        if (std::fabs(first - (c == 0 ? keysTop : top)) > 0.5f) {
            fail(where, "column " + std::to_string(c) + " starts at "
                 + std::to_string(first) + ", not its top");
            return;
        }
    }
    for (std::size_t i = 0; i < f.lines.size(); ++i) {
        for (std::size_t j = i + 1; j < f.lines.size(); ++j) {
            const KeyLine& a = f.lines[i];
            const KeyLine& b = f.lines[j];
            if (std::fabs(a.x - b.x) < 0.5f && std::fabs(a.y - b.y) < row - 0.01f) {
                fail(where, "two lines on top of each other");
                return;
            }
        }
    }
    // Once each, in order.
    std::size_t placed = 0;
    long last = -1;
    for (const KeyLine& l : f.lines) {
        if (l.entry < 0) continue;
        long at = 0;
        for (std::size_t g = 0; g < l.group; ++g) at += long(groups[g].entries.size());
        at += l.entry;
        if (at <= last) { fail(where, "keys out of order or twice"); return; }
        last = at;
        ++placed;
    }
    if (placed + f.hidden + f.dimLeftOut != entryCount(groups)) {
        fail(where, "keys placed + left out != keys: "
             + std::to_string(placed) + " + " + std::to_string(f.hidden) + " + "
             + std::to_string(f.dimLeftOut) + " != "
             + std::to_string(entryCount(groups)));
    }
    if (f.hidden > 0 && (f.moreY < 0.0f || f.moreY > bottom + 0.5f)) {
        fail(where, "keys left out, and no note of it in the panel");
    }
    // A header is never alone at a column's foot (3B-2g): the next line in
    // its column is one of its own rows, and so is the line below it.
    for (std::size_t i = 0; i < f.lines.size(); ++i) {
        const KeyLine& h = f.lines[i];
        if (h.entry >= 0) continue;
        if (groups[h.group].entries.empty()) continue;   // nothing to put under it
        const bool next = i + 1 < f.lines.size() && f.lines[i + 1].entry >= 0
            && f.lines[i + 1].group == h.group && std::fabs(f.lines[i + 1].x - h.x) < 0.5f;
        if (!next) { fail(where, "a header alone at a column's foot"); return; }
    }
    // The room above every header but a column's first (3B-2g): a section is
    // told apart by the space before it.
    for (std::size_t i = 1; i < f.lines.size(); ++i) {
        const KeyLine& h = f.lines[i];
        const KeyLine& before = f.lines[i - 1];
        if (h.entry >= 0 || std::fabs(before.x - h.x) > 0.5f) continue;
        if (h.y - before.y < row + keyGroupGap(lh) - 0.01f) {
            fail(where, "a header without room above it");
            return;
        }
    }
}

// A player's sections (3B-2g), made up as example-osc makes them: each with
// state lines (what is true now, with the key that changes it) and keys.
std::vector<KeyGroup> playerSections() {
    const int state[] = {4, 3, 4, 5, 1, 3, 1, 2};
    const int keys[]  = {4, 5, 6, 11, 3, 6, 3, 5};
    const char* titles[] = {"sending", "points", "the point", "movement",
                            "smoothing", "from outside", "showing", "maps"};
    std::vector<KeyGroup> g;
    for (int s = 0; s < 8; ++s) {
        KeyGroup k{titles[s], {}, KeyColour{static_cast<unsigned char>(100 + 10 * s), 200, 150}};
        for (int i = 0; i < state[s] + keys[s]; ++i) {
            KeyEntry e;
            e.keys = i % 3 ? "k" : "";
            e.action = std::string(titles[s]) + " " + std::to_string(i);
            e.available = true;
            e.state = i < state[s];
            k.entries.push_back(e);
        }
        g.push_back(k);
    }
    return g;
}

// keyRows: only the rows asked for, in order, each section's title and
// colour kept, a section left with none dropped.
void checkRows() {
    std::vector<KeyGroup> g = playerSections();
    g.push_back(KeyGroup{"keys only", {}, KeyColour{}});
    KeyEntry e;
    e.keys = "q";
    e.action = "a key";
    e.available = true;
    g.back().entries.push_back(e);
    for (bool state : {true, false}) {
        const std::vector<KeyGroup> r = keyRows(g, state);
        if (r.size() != (state ? 8u : 9u)) { fail("keyRows", "the wrong sections kept"); return; }
        for (std::size_t s = 0; s < r.size(); ++s) {
            const KeyGroup& from = g[s];
            if (r[s].title != from.title || r[s].colour.r != from.colour.r) {
                fail("keyRows", "a section's title or colour lost");
                return;
            }
            std::size_t k = 0;
            for (const KeyEntry& x : from.entries) {
                if (x.state != state) continue;
                if (k >= r[s].entries.size() || r[s].entries[k].action != x.action) {
                    fail("keyRows", "rows lost, added or out of order");
                    return;
                }
                ++k;
            }
            if (k != r[s].entries.size()) { fail("keyRows", "rows of the other kind kept"); return; }
        }
    }
}


// ---------------------------------------------------------------------------
// The full key page (3B-6h)
// ---------------------------------------------------------------------------

struct Box { float x0, x1, y0, y1; };

std::string joined(const std::vector<std::string>& parts) {
    std::string s;
    for (const std::string& p : parts) s += (s.empty() ? "" : " ") + p;
    return s;
}

// The key page's promises, for any window. A window too small for a key or a
// word is not a failure -- it is counted (tooTall, tooWide) and nothing is
// dropped -- so what only holds when everything fits is checked then.
void checkSheet(const std::string& where, const std::vector<KeyGroup>& groups,
                const KeySheet& S, float w, float h, float cw, float lh) {
    const float row = lh + 1.0f;
    if (S.pages.empty()) { fail(where, "no pages"); return; }
    // Which key a line belongs to, and what each key's lines say.
    struct Seen {
        int firsts = 0;
        std::size_t page = 0;
        float x = 0.0f;
        std::vector<std::string> action, help, reason;
    };
    std::vector<std::vector<Seen>> seen(groups.size());
    for (std::size_t g = 0; g < groups.size(); ++g) seen[g].resize(groups[g].entries.size());
    std::vector<int> titles(groups.size(), 0);
    long lastKey = -1;
    for (std::size_t p = 0; p < S.pages.size(); ++p) {
        const std::vector<SheetLine>& ls = S.pages[p].lines;
        for (std::size_t i = 0; i < ls.size(); ++i) {
            const SheetLine& l = ls[i];
            if (l.part == SheetPart::Heading) continue;
            if (l.group >= groups.size()) { fail(where, "a line of no group"); return; }
            if (l.part == SheetPart::Title) {
                if (!l.more) ++titles[l.group];
                // A header is never alone at a column's foot.
                const bool next = i + 1 < ls.size() && ls[i + 1].part == SheetPart::Action
                    && ls[i + 1].group == l.group && std::fabs(ls[i + 1].x - l.x) < 0.5f;
                if (!next) { fail(where, "a title with no key under it"); return; }
                continue;
            }
            if (l.entry < 0 || std::size_t(l.entry) >= groups[l.group].entries.size()) {
                fail(where, "a key line of no key");
                return;
            }
            Seen& s = seen[l.group][std::size_t(l.entry)];
            if (l.part == SheetPart::Action) {
                if (!l.keys.empty()) {
                    ++s.firsts;
                    s.page = p;
                    s.x = l.x;
                    long at = 0;
                    for (std::size_t g = 0; g < l.group; ++g) at += long(groups[g].entries.size());
                    at += l.entry;
                    if (at <= lastKey) { fail(where, "keys out of order or twice"); return; }
                    lastKey = at;
                }
                s.action.push_back(l.text);
            } else if (l.part == SheetPart::Explanation) {
                s.help.push_back(l.text);
            } else {
                s.reason.push_back(l.text);
            }
            if (s.firsts == 1 && (s.page != p || std::fabs(s.x - l.x) > 0.5f)) {
                fail(where, "a key's lines split across columns or pages");
                return;
            }
        }
    }
    std::size_t placed = 0;
    for (std::size_t g = 0; g < groups.size(); ++g) {
        if (!groups[g].entries.empty() && titles[g] != 1) {
            fail(where, groups[g].title + " has " + std::to_string(titles[g])
                 + " opening titles, not one");
            return;
        }
        for (std::size_t e = 0; e < groups[g].entries.size(); ++e) {
            const KeyEntry& k = groups[g].entries[e];
            const Seen& s = seen[g][e];
            if (s.firsts != 1) {
                fail(where, k.id + " is on " + std::to_string(s.firsts) + " pages, not one");
                return;
            }
            ++placed;
            if (joined(s.action) != k.action) {
                fail(where, k.id + ": the action's lines joined are \"" + joined(s.action)
                     + "\", not \"" + k.action + "\"");
                return;
            }
            if (joined(s.help) != keyHelp(k.id)) {
                fail(where, k.id + ": the explanation's lines joined are not its text");
                return;
            }
            const std::string want = !k.available ? k.why : std::string();
            if (joined(s.reason) != want) {
                fail(where, k.id + ": " + (k.available ? "a reason on a key that acts"
                                                         : "the reason is not shown"));
                return;
            }
        }
    }
    if (placed != entryCount(groups)) fail(where, "keys placed != keys");

    // Columns: as many as fit at 56 or more characters each.
    const float avail = w - 48.0f;
    if (S.columns > 1 && S.chars < kSheetColumnChars) fail(where, "a column under 56 characters");
    if (std::size_t(avail / float(S.columns + 1) / cw) >= kSheetColumnChars + 3) {
        fail(where, "another column would have fitted");
    }
    // The heading: on every page, above everything else (the overlap check
    // below catches a collision); the page part only when there is more than
    // one page. A page's heading may take a line more than another's -- "page
    // 10 of 12" is longer than "page 9 of 12" -- and the room is the most.
    for (std::size_t p = 0; p < S.pages.size(); ++p) {
        std::vector<std::string> head;
        float lowest = 0.0f, firstBelow = 1e9f;
        for (const SheetLine& l : S.pages[p].lines) {
            if (l.part == SheetPart::Heading) { head.push_back(l.text); lowest = std::max(lowest, l.y); }
            else firstBelow = std::min(firstBelow, l.y);
        }
        if (head.empty()) { fail(where, "a page with no heading"); return; }
        if (firstBelow < 1e8f && firstBelow - lowest < row - 0.01f) { fail(where, "the heading runs into the keys"); return; }
        const std::string text = joined(head);
        const std::string part = "page " + std::to_string(p + 1) + " of "
                               + std::to_string(S.pages.size());
        const bool has = text.find(part) != std::string::npos;
        if (S.pages.size() > 1 && !has) fail(where, "the heading lacks \"" + part + "\"");
        if (S.pages.size() == 1 && text.find("page") != std::string::npos
            && text.find("turn the page") == std::string::npos) fail(where, "a page part on a single page");
    }

    // No two lines on top of each other, whatever the window.
    for (std::size_t p = 0; p < S.pages.size(); ++p) {
        std::vector<Box> boxes;
        for (const SheetLine& l : S.pages[p].lines) {
            if (!l.keys.empty()) boxes.push_back({l.x, l.x + float(l.keys.size()) * cw, l.y - lh, l.y});
            if (!l.text.empty()) boxes.push_back({l.textX, l.textX + float(l.text.size()) * cw, l.y - lh, l.y});
        }
        for (std::size_t i = 0; i < boxes.size(); ++i) {
            for (std::size_t j = i + 1; j < boxes.size(); ++j) {
                const Box& a = boxes[i];
                const Box& b = boxes[j];
                if (a.x0 < b.x1 - 0.01f && b.x0 < a.x1 - 0.01f
                    && a.y0 < b.y1 - 0.01f && b.y0 < a.y1 - 0.01f) {
                    fail(where, "two lines on top of each other");
                    return;
                }
            }
        }
    }

    // A section stays whole where a column can hold it: one that was split
    // could not have fitted an empty column.
    if (S.tooTall == 0) {
        float firstY = 1e9f;
        for (const KeySheetPage& pg : S.pages) {
            for (const SheetLine& l : pg.lines) {
                if (l.part == SheetPart::Title) firstY = std::min(firstY, l.y);
            }
        }
        const float bottom = h - 16.0f;
        for (std::size_t g = 0; g < groups.size(); ++g) {
            int parts = 0;
            std::size_t rows = 0;
            for (const KeySheetPage& pg : S.pages) {
                for (const SheetLine& l : pg.lines) {
                    if (l.group != g) continue;
                    if (l.part == SheetPart::Title) ++parts;
                    else ++rows;
                }
            }
            if (parts < 2) continue;
            // Title baseline to the last baseline, in one column.
            const float stack = row + float(rows - 1) * row
                              + float(groups[g].entries.size() - 1) * keySheetEntryGap(lh);
            if (firstY + stack <= bottom + 0.01f) {
                fail(where, groups[g].title + " was split but a column holds it whole");
                return;
            }
        }
    }

    // Inside the window, when everything fits it; a key too tall for the
    // window has a page of its own.
    for (std::size_t p = 0; p < S.pages.size(); ++p) {
        std::size_t keyHere = 0;
        long keyLast = -1;
        bool pastBottom = false;
        for (const SheetLine& l : S.pages[p].lines) {
            if (l.x < 24.0f - 0.5f || l.y < 24.0f) { fail(where, "a line above or left of the window's margin"); return; }
            const float right = std::max(l.x + float(l.keys.size()) * cw,
                                         l.textX + float(l.text.size()) * cw);
            if (S.tooWide == 0 && right > w - 24.0f + 0.5f) { fail(where, "a line past the window's right"); return; }
            if (S.tooTall == 0 && l.y > h - 16.0f + 0.5f) { fail(where, "a line below the window's bottom"); return; }
            if (l.y > h - 16.0f + 0.5f) pastBottom = true;
            if (l.entry >= 0) {
                const long id = long(l.group) * 1000 + l.entry;
                if (id != keyLast) { ++keyHere; keyLast = id; }
            }
        }
        if (pastBottom && keyHere != 1) fail(where, "a key too tall for the window shares its page");
    }
}

void checkTurning() {
    for (std::size_t count = 0; count <= 6; ++count) {
        for (std::size_t page = 0; page <= count + 2; ++page) {
            for (int d : {-1, 0, 1}) {
                const std::size_t got = turnPage(page, d, count);
                const std::string where = "turn page " + std::to_string(page) + " by "
                    + std::to_string(d) + " of " + std::to_string(count);
                if (count == 0) { if (got != 0) fail(where, "not 0 with no pages"); continue; }
                if (got >= count) { fail(where, "out of range: " + std::to_string(got)); continue; }
                if (page < count && d == 1 && page + 1 < count && got != page + 1) fail(where, "right did not turn on");
                if (page < count && d == -1 && page > 0 && got != page - 1) fail(where, "left did not turn back");
                if (page == count - 1 && d == 1 && got != page) fail(where, "right ran past the last page");
                if (page == 0 && d == -1 && got != 0) fail(where, "left ran before the first page");
                if (page >= count && got != count - 1) fail(where, "a page beyond the end is not brought back");
            }
        }
    }
    // Right to the end and no further, left to the start and no further.
    std::size_t p = 0;
    for (int i = 0; i < 10; ++i) p = turnPage(p, +1, 4);
    if (p != 3) fail("turn page", "right from 1 of 4, ten times, ends at " + std::to_string(p + 1));
    for (int i = 0; i < 10; ++i) p = turnPage(p, -1, 4);
    if (p != 0) fail("turn page", "left, ten times, ends at " + std::to_string(p + 1));
    if (turnPage(5, 0, 3) != 2) fail("turn page", "page 6 of a shrunk 3 is not brought to 3");
}

// Every id in the key map has an explanation, and every explanation an id.
void checkHelp(const std::vector<KeyGroup>& groups) {
    std::vector<std::string> ids;
    for (const KeyGroup& g : groups) for (const KeyEntry& e : g.entries) ids.push_back(e.id);
    for (const std::string& id : ids) {
        const std::string t = keyHelp(id);
        if (t.empty()) { fail("help", id + " has no explanation"); continue; }
        if (t.size() < 60 || t.size() > 200) {
            fail("help", id + ": " + std::to_string(t.size()) + " characters, not 60 to 200");
        }
        if (wrapText(t, 1000).size() != 1 || wrapText(t, 1000)[0] != t) {
            fail("help", id + ": stray spaces in its text");
        }
    }
    const std::vector<std::string> have = keyHelpIds();
    for (std::size_t i = 0; i < have.size(); ++i) {
        if (std::find(ids.begin(), ids.end(), have[i]) == ids.end()) {
            fail("help", "an explanation for \"" + have[i] + "\", which is no key");
        }
        for (std::size_t j = 0; j < i; ++j) {
            if (have[j] == have[i]) fail("help", "two explanations for " + have[i]);
        }
    }
}

// wrapText on its own: nothing lost, nothing past the width but a word.
void checkWrap() {
    const std::string text = "turn the page and the page after it, a very-long-unbroken-word-here too";
    for (std::size_t chars = 1; chars <= 80; ++chars) {
        const std::vector<std::string> ls = wrapText(text, chars);
        if (joined(ls) != text) fail("wrap " + std::to_string(chars), "the lines joined are not the text");
        for (const std::string& l : ls) {
            if (l.size() > chars && l.find(' ') != std::string::npos) {
                fail("wrap " + std::to_string(chars), "a line with several words is too long");
            }
        }
    }
    if (!wrapText("", 10).empty()) fail("wrap", "no text gives lines");
}

}  // namespace

int main() {
    // A busy editor: the example map, three levels, a value, everything
    // selected -- the most keys lit at once.
    Model m;
    m.loadExample();
    m.newLevel(true);
    m.newLevel(true);
    m.newValue("brightness 0.5 0 1");
    Selection sel;
    for (NodeID n = 0; n < m.manifold().nodeCount(); ++n) sel.toggle(n);

    struct Win { float w, h; };
    const Win wins[] = {{1024, 640}, {1280, 800}, {1323, 860}, {1360, 884},
                        {1555, 1005}, {1728, 1117}, {1920, 1080}, {2304, 1296}};
    // Menlo at 72 dpi: 0.602 of the size across, 1.17 of it down. And the
    // bitmap font openFrameworks falls back on.
    struct Font { float size, cw, lh; };
    std::vector<Font> fonts;
    for (int s = 8; s <= 24; ++s) fonts.push_back({float(s), 0.602f * s, 1.17f * s});
    fonts.push_back({0.0f, 8.0f, 13.0f});

    std::size_t configs = 0;
    checkRows();
    // Every editor section in its own colour, carried by the data (3B-2g):
    // the same wherever it is drawn, no two alike.
    {
        KeyContext ctx;
        ctx.model = &m;
        ctx.selection = &sel;
        const std::vector<KeyGroup> all = keyMap(ctx);
        for (std::size_t a = 0; a < all.size(); ++a) {
            const KeyColour c = editorGroupColour(all[a].title);
            if (all[a].colour.r != c.r || all[a].colour.g != c.g || all[a].colour.b != c.b)
                fail("colours", all[a].title + " not in its own colour");
            for (std::size_t b = 0; b < a; ++b) {
                if (all[a].colour.r == all[b].colour.r && all[a].colour.g == all[b].colour.g
                    && all[a].colour.b == all[b].colour.b)
                    fail("colours", all[a].title + " and " + all[b].title + " alike");
            }
        }
    }
    // A player's panel and ? page (3B-2g): its sections' state lines in a
    // strip beside the views, its keys over the window -- the flow's
    // promises, headers never alone, at every size.
    {
        const std::vector<KeyGroup> all = playerSections();
        const std::vector<KeyGroup> state = keyRows(all, true), keysOnly = keyRows(all, false);
        for (const Win& w : wins) {
            for (const Font& f : fonts) {
                for (float strip : {44.0f, 72.0f, 120.0f}) {
                    const std::string where = "player " + std::to_string(int(w.w)) + "x"
                        + std::to_string(int(w.h)) + " text "
                        + (f.size > 0 ? std::to_string(int(f.size)) : "bitmap")
                        + " strip " + std::to_string(int(strip));
                    const float x = std::max(24.0f, w.w - 16.0f - strip * f.cw);
                    const float top = 40.0f + f.lh + keyGroupGap(f.lh);
                    const float bottom = w.h - std::max(130.0f, std::min(220.0f, w.h * 0.24f))
                                       - 12.0f - f.lh - 8.0f;
                    const KeyFlow p = flowKeys(state, x, w.w - 16.0f, top, top, bottom,
                                               f.cw, f.lh, true, false);
                    checkFlow(where, state, p, x, w.w - 16.0f, top, top, bottom, f.cw, f.lh);
                    const float first = 50.0f + 2.0f * (f.lh + 1.0f);
                    const KeyFlow s = flowKeys(keysOnly, 40.0f, w.w - 40.0f, first, first,
                                               w.h - 30.0f, f.cw, f.lh, true, false);
                    checkFlow(where + " sheet", keysOnly, s, 40.0f, w.w - 40.0f, first,
                              first, w.h - 30.0f, f.cw, f.lh);
                    if (s.hidden > 0 && w.w >= 1280 && w.h >= 800 && f.size > 0 && f.size <= 16)
                        fail(where + " sheet", "the player's ? page leaves keys out");
                    configs += 2;
                }
            }
        }
    }
    std::printf("  lit keys the panel leaves out / pages the ? page has,\n"
                "  a busy editor, views at least half their size:\n");
    std::printf("  %-11s", "window");
    for (int s : {12, 14, 16, 18, 20, 22, 24}) std::printf("  %4dpt", s);
    std::printf("\n");
    for (const Win& w : wins) {
        std::string row;
        for (const Font& f : fonts) {
            for (int view = 0; view < 2; ++view) {
                for (GridShape gs : {GridShape::Lattice, GridShape::Polar}) {
                    KeyContext ctx;
                    ctx.model = &m;
                    ctx.selection = &sel;
                    ctx.canUndo = true;
                    ctx.grid = gs;
                    const std::vector<KeyGroup> all = keyMap(ctx);
                    const EditorLayout L = layoutEditor(w.w, w.h, f.cw, f.lh, true,
                                                        view == 1, true, all);
                    const std::string where = std::to_string(int(w.w)) + "x"
                        + std::to_string(int(w.h)) + " text "
                        + (f.size > 0 ? std::to_string(int(f.size)) : "bitmap")
                        + (view ? " 3D" : "");
                    const std::vector<KeyGroup> shown = panelGroups(all, view == 1);
                    checkFlow(where, shown, L.keys, L.panelLeft, w.w - 16.0f,
                              panelTop(f.lh), panelKeysTop(f.lh, true),
                              L.panelBottom, f.cw, f.lh);
                    ++configs;
                    // The views keep their size whatever is lit (3A-12): the
                    // same window with nothing selected lays out the same.
                    {
                        Selection none;
                        KeyContext quiet = ctx;
                        quiet.selection = &none;
                        quiet.canUndo = false;
                        const EditorLayout Q = layoutEditor(w.w, w.h, f.cw, f.lh,
                            true, view == 1, true, keyMap(quiet));
                        if (std::fabs(Q.plan - L.plan) > 0.01f
                            || std::fabs(Q.panelLeft - L.panelLeft) > 0.01f
                            || std::fabs(Q.chartRight - L.chartRight) > 0.01f) {
                            fail(where, "the views change size as keys light");
                        }
                    }
                    // The panel shows only what can be done now (3A-12).
                    for (const KeyLine& l : L.keys.lines) {
                        if (l.entry >= 0
                            && !shown[l.group].entries[std::size_t(l.entry)].available) {
                            fail(where, "the panel shows a key that cannot act");
                            break;
                        }
                    }
                    // The status column above the faders.
                    if (panelKeysTop(f.lh, true) - f.lh > L.panelBottom + 0.5f
                        && w.h >= 800 && f.size <= 18) {
                        fail(where, "the status runs into the faders");
                    }
                    if (L.panelBottom >= L.chartTop
                        && L.panelLeft < L.chartRight + 0.5f) {
                        fail(where, "the panel runs into the faders");
                    }
                    if (L.chartRight - 24.0f < L.plan - 0.5f) {
                        fail(where, "the faders narrower than the map");
                    }
                    if (view) {
                        float levelsRows = 0.0f;
                        for (const KeyGroup& g : all) {
                            if (g.title == "levels") levelsRows = 1.0f + g.entries.size();
                        }
                        if (L.levelsKeysY + (levelsRows - 1.0f) * (f.lh + 1.0f)
                            > L.chartTop + 0.5f && L.panelBottom < L.chartTop) {
                            fail(where, "the levels keys run into the faders");
                        }
                    }
                    // The views give way, but not past six tenths.
                    const float chartH = std::max(130.0f, w.h * 0.2f);
                    const float side = std::max(160.0f, w.h - 48.0f - chartH);
                    if (!view && L.plan < std::max(160.0f, side * 0.5f) - 0.5f) {
                        fail(where, "the map shrank past half");
                    }
                    // At the sizes an editor is used at, every key shows.
                    // The panel shows the lit keys (3A-12): all of them.
                    const bool everything = L.keys.hidden == 0;
                    if (!everything && w.w >= 1280 && w.h >= 800 && f.size > 0
                        && f.size <= 14) {
                        fail(where, "lit keys left out: " + std::to_string(L.keys.hidden));
                    }
                    // Lee's ask: the outputs keys in the right-hand columns,
                    // which start at the top, when everything fits that way.
                    const KeyFlow onTop = flowKeys(shown, L.panelLeft,
                        w.w - 16.0f, panelTop(f.lh), panelKeysTop(f.lh, true),
                        L.panelBottom, f.cw, f.lh, false, true);
                    if (onTop.hidden == 0 && onTop.columns > 1) {
                        bool top = false;
                        for (const KeyLine& l : L.keys.lines) {
                            if (l.entry < 0 && shown[l.group].title == "outputs"
                                && !l.more) {
                                // In a column of its own from the top, or,
                                // when the groups before it run over into
                                // the second column, after them there.
                                top = l.x > L.panelLeft + 0.5f;
                            }
                        }
                        if (!top) fail(where, "outputs not at the top right: hidden "
                            + std::to_string(L.keys.hidden) + "+" + std::to_string(L.keys.dimLeftOut)
                            + " cols " + std::to_string(L.keys.columns) + "/" + std::to_string(onTop.columns)
                            + " plan " + std::to_string(L.plan));
                    }
                    // The keys hidden (3B-2e): the views no smaller than with
                    // the panel, inside the window, side by side, above the
                    // faders, which run across it.
                    {
                        const EditorLayout B = layoutEditorBare(w.w, w.h, true, view == 1);
                        const float right = view ? B.view3DX + B.plan : 24.0f + B.plan + B.column;
                        if (B.plan < L.plan - 0.5f) fail(where, "the views shrink with the keys hidden");
                        if (right > w.w - 24.0f + 0.5f) fail(where, "a view past the window, keys hidden");
                        if (24.0f + B.plan > B.chartTop + 0.5f) fail(where, "a view over the faders, keys hidden");
                        if (view && B.view3DX < 24.0f + B.plan + B.column - 0.5f)
                            fail(where, "the views overlap, keys hidden");
                        if (std::fabs(B.chartRight - (w.w - 24.0f)) > 0.5f)
                            fail(where, "the faders not across the window, keys hidden");
                        ++configs;
                    }
                    // The key page over the whole window (3B-6h): its pages, from
                    // layoutKeySheet. (Until 3B-6h these two checks were made on
                    // flowKeys; the side panel's checkFlow above still is.)
                    const KeySheet sheet = layoutKeySheet(all, w.w, w.h, f.cw, f.lh);
                    checkSheet(where + " sheet", all, sheet, w.w, w.h, f.cw, f.lh);
                    if ((sheet.tooTall > 0 || sheet.tooWide > 0) && w.w >= 1280
                        && w.h >= 800 && f.size > 0 && f.size <= 20) {
                        fail(where + " sheet", "a key does not fit one page at an ordinary size");
                    }
                    if (view == 0 && gs == GridShape::Lattice && f.size > 0
                        && int(f.size) % 2 == 0 && f.size >= 12) {
                        char cell[16];
                        std::snprintf(cell, sizeof cell, "  %3zu/%-3zu",
                                      L.keys.hidden, sheet.pages.size());
                        row += cell;
                    }
                }
            }
        }
        std::printf("  %4dx%-6d%s\n", int(w.w), int(w.h), row.c_str());
    }
    // The full key page (3B-6h) in the states that show the most reasons --
    // nothing selected, nothing placed, a drag in progress, auditioning -- at
    // many window and text sizes, tiny ones too (where nothing may be dropped
    // or looped over, only run past the edge).
    {
        Model empty;
        Selection none;
        struct Case { const char* name; const Model* model; const Selection* sel; bool drag, audition; GridShape grid; };
        const Case cases[] = {
            {"busy", &m, &sel, false, false, GridShape::Lattice},
            {"busy polar", &m, &sel, false, false, GridShape::Polar},
            {"empty", &empty, &none, false, false, GridShape::Free},
            {"drag", &m, &sel, true, false, GridShape::Lattice},
            {"audition", &m, &sel, false, true, GridShape::Lattice},
        };
        const Win sheetWins[] = {{320, 240}, {480, 300}, {640, 480}, {800, 600},
                                 {1024, 640}, {1024, 768}, {1280, 800}, {1440, 900},
                                 {1728, 1117}, {1920, 1080}, {2560, 1440}, {3840, 2160}};
        checkTurning();
        checkWrap();
        for (const Case& c : cases) {
            KeyContext ctx;
            ctx.model = c.model;
            ctx.selection = c.sel;
            ctx.canUndo = true;
            ctx.dragging = c.drag;
            ctx.auditioning = c.audition;
            ctx.grid = c.grid;
            const std::vector<KeyGroup> groups = keyMap(ctx);
            checkHelp(groups);
            for (const Win& w : sheetWins) {
                for (const Font& f : fonts) {
                    const KeySheet S = layoutKeySheet(groups, w.w, w.h, f.cw, f.lh);
                    checkSheet(std::string("sheet ") + c.name + " " + std::to_string(int(w.w))
                               + "x" + std::to_string(int(w.h)) + " text "
                               + (f.size > 0 ? std::to_string(int(f.size)) : "bitmap"),
                               groups, S, w.w, w.h, f.cw, f.lh);
                    ++configs;
                }
            }
        }
        // How many pages, and the smallest window at which everything fits.
        KeyContext ctx;
        ctx.model = &m;
        ctx.selection = &sel;
        ctx.canUndo = true;
        const std::vector<KeyGroup> groups = keyMap(ctx);
        std::printf("  the ? page, a busy editor, pages at 1440x900 / 1024x768 by text size:\n");
        for (int s : {12, 14, 16, 18, 20}) {
            const float cw = 0.602f * float(s), lh = 1.17f * float(s);
            std::printf("    %2dpt  %zu / %zu\n", s,
                        layoutKeySheet(groups, 1440, 900, cw, lh).pages.size(),
                        layoutKeySheet(groups, 1024, 768, cw, lh).pages.size());
        }
        std::printf("  smallest window where every key and word fits (width, then the height at that width):\n");
        for (int s : {12, 16, 20}) {
            const float cw = 0.602f * float(s), lh = 1.17f * float(s);
            int minW = 0;
            for (int ww = 24; ww <= 4000; ww += 4) {
                if (layoutKeySheet(groups, float(ww), 20000, cw, lh).tooWide == 0) { minW = ww; break; }
            }
            int minH = 0;
            for (int hh = 40; hh <= 20000; hh += 4) {
                if (layoutKeySheet(groups, float(minW), float(hh), cw, lh).tooTall == 0) { minH = hh; break; }
            }
            int minH1024 = 0;
            for (int hh = 40; hh <= 20000; hh += 4) {
                if (layoutKeySheet(groups, 1024, float(hh), cw, lh).tooTall == 0) { minH1024 = hh; break; }
            }
            std::printf("    %2dpt  width %d, height %d there; at width 1024 height %d\n",
                        s, minW, minH, minH1024);
        }
    }
    if (failures) {
        std::printf("  %d failures over %zu layouts\n", failures, configs);
        return 1;
    }
    std::printf("  ok  the editor's layout holds at %zu window and text sizes\n", configs);
    return 0;
}
