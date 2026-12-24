#!/usr/bin/env python3
"""Checks on the recorded drawing (3B-6h2): the key page's background has no
alpha. Reads build/drawlog.txt; the page's background is the colour 18 20 26.
Exits non-zero if it is missing or has any alpha but 255."""
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "build/drawlog.txt"
alphas = set()
with open(path) as f:
    for line in f:
        p = line.split()
        if p[:4] == ["color", "18.000", "20.000", "26.000"] and len(p) == 5:
            alphas.add(p[4])
if not alphas:
    print("check_drawlog: no key page background (colour 18 20 26) recorded")
    sys.exit(1)
if alphas != {"255.000"}:
    print("check_drawlog: key page background has alpha:", sorted(alphas))
    sys.exit(1)
print("check_drawlog: key page background opaque")


# 3B-6e: the listening points. A point mark is a dot of radius 5 in the
# point's colour, the chosen one ringed (radius 11, colour 255 214 90), and the
# faders' total column says "point 1" or "point 2". With two points both are
# drawn; with one there are no point marks at all.
def frames(p):
    out, name = {}, None
    with open(p) as f:
        for line in f:
            if line.startswith("==== frame"):
                name = line.split(":", 1)[1].strip()
                out[name] = []
            elif name is not None:
                out[name].append(line.rstrip("\n"))
    return out


def marks(lines):
    dots, rings, said = set(), 0, set()
    for i, l in enumerate(lines):
        p = l.split()
        if p[:1] == ["circle"] and len(p) == 4 and i > 0:
            c = lines[i - 1].split()
            if p[3] == "5.000" and c[:1] == ["color"]:
                dots.add(tuple(c[1:4]))
            if p[3] == "11.000" and c[:4] == ["color", "255.000", "214.000", "90.000"]:
                rings += 1
        if l.startswith("text ") and '"point ' in l:
            said.add(l.split('"')[1])
    return dots, rings, said


F = frames(path)
GREEN = ("120.000", "200.000", "160.000")
ORANGE = ("255.000", "150.000", "90.000")
problems = []
for name in ("one listening point", "V again: one listening point"):
    d, r, s = marks(F.get(name, ["missing"]))
    if name not in F:
        problems.append("frame missing: " + name)
    elif (d & {GREEN, ORANGE}) or r or s:
        problems.append(f"{name}: point marks drawn with one point {d} {r} {s}")
for name in ("V: a second listening point at the mouse, chosen",
             "space-drag moves the nearest point only"):
    if name not in F:
        problems.append("frame missing: " + name)
        continue
    d, r, s = marks(F[name])
    if not {GREEN, ORANGE} <= d:
        problems.append(f"{name}: both points are not drawn ({d})")
    if r != 1:
        problems.append(f"{name}: {r} rings, expected the chosen point's one")
    if len(s) != 1:
        problems.append(f"{name}: the total column should name one point ({s})")


# 3B-6a-1: Z renames. The typing line opens holding the name, escape says the
# name is unchanged, the outside warning appears only once the map has been
# opened (and again after undoing cmd-n), and several nodes are refused.
def said(name):
    return " ".join(l.split('"')[1] for l in F.get(name, []) if l.startswith("text ")
                    and '"' in l)


TYPING = (
    ("typing a value's name", "return makes it, esc cancels"),
    ("z: the value's line, to rename or re-range", "return changes it, esc cancels"),
)
for name, hint in TYPING:
    if hint not in said(name):
        problems.append(f"{name}: the typing line should end {hint!r}")

RENAME = (
    ("Z on a new map's node: the typing line holds its name",
     ["rename n0: n0_", "return renames it, esc cancels"], ["return makes it"]),
    ("escape: name unchanged", ["name unchanged"], []),
    ("renamed in a new map: no warning", ["n0 is now kick, and 1 fader"], ["update rigs"]),
    ("Z on front in an opened map", ["rename front: front_"], []),
    ("renamed in an opened map: the message starts update rigs and OSC",
     ["update rigs and OSC: front is now x,", "and 1 fader with it"], []),
    ("renamed in a new map after an opened one: no warning",
     ["n0 is now kick, and 1 fader"], ["update rigs"]),
    ("undo of cmd-n gives back that names may be relied on",
     ["update rigs and OSC: x is now w, and", "1 fader with it"], []),
    ("Z with no node selected: the picked fader", ["rename fader w: w_"], []),
    ("Z with two nodes selected: refused",
     ["select one node to rename it,", "or none to rename the fader"], []),
)
for name, want, unwanted in RENAME:
    if name not in F:
        problems.append("frame missing: " + name)
        continue
    s = said(name)
    for w in want:
        if w not in s:
            problems.append(f"{name}: should say {w!r}")
    for w in unwanted:
        if w in s:
            problems.append(f"{name}: should not say {w!r}")

# 3B-6a-3: the map draws the label the model gives. A node whose own fader was
# named by hand is drawn as "left: kick"; an ordinary one as its name alone.
def items(name):
    return [l.split('"')[1] for l in F.get(name, []) if l.startswith("text ") and '"' in l]


LABELS = (
    ("a fader named by hand: the map draws left: kick", "left: kick"),
    ("an ordinary fader: the map draws the node's name alone", "drum"),
)
for name, want in LABELS:
    if name not in F:
        problems.append("frame missing: " + name)
    elif want not in items(name):
        problems.append(f"{name}: the map should draw {want!r} ({items(name)})")


# 3B-7a: what a node receives from others. A dashed ring is the colour
# 190 230 255 set and then 24 line segments; a shell (3B-7a2) is that colour
# set and then exactly 144 3D segments (three circles of 48), no spheres, up
# to the next colour or the style being popped. Counted per frame.
PALE = ["color", "190.000", "230.000", "255.000", "200.000"]


def received_marks(lines):
    rings, shells = 0, 0
    for i, l in enumerate(lines):
        if l.split() != PALE:
            continue
        segs = segs3 = spheres = 0
        ends = []
        for m in lines[i + 1:]:
            w = m.split()
            if w[:1] in (["pop"], ["color"]):
                break
            segs += w[:1] == ["line"]
            spheres += w[:1] == ["sphere"]
            if w[:1] == ["line3"]:
                segs3 += 1
                ends.append([float(x) for x in w[1:7]])
        if segs:
            if segs != 24:
                problems.append(f"a received ring has {segs} dashes, not 24")
            rings += 1
        if spheres:
            problems.append(f"a received shell is {spheres} spheres, not rings")
        if segs3:
            if segs3 != 144:
                problems.append(f"a received shell has {segs3} segments, not 144")
            else:
                check_shell(ends)
            shells += 1
    return rings, shells


def check_shell(ends):
    """One shell: every end the same distance from the node, the three circles
    in three planes at right angles."""
    pts = [e[0:3] for e in ends] + [e[3:6] for e in ends]
    c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]

    def sub(a, b):
        return [a[k] - b[k] for k in range(3)]

    def dot(a, b):
        return sum(a[k] * b[k] for k in range(3))

    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0]]

    dist = [dot(sub(p, c), sub(p, c)) ** 0.5 for p in pts]
    if max(dist) - min(dist) > 1e-3 * max(dist):
        problems.append(f"a received shell is not round: {min(dist)} to {max(dist)}")
    normals = []
    for k in range(3):
        ring = ends[48 * k:48 * (k + 1)]
        a, b = sub(ring[0][0:3], c), sub(ring[12][0:3], c)
        n = cross(a, b)
        norm = dot(n, n) ** 0.5
        normals.append([x / norm for x in n])
        for e in ring:
            if abs(dot(sub(e[0:3], c), normals[k])) > 1e-3 * max(dist):
                problems.append("a received shell's circle is not flat")
                break
    for i, j in ((0, 1), (0, 2), (1, 2)):
        if abs(dot(normals[i], normals[j])) > 1e-4:
            problems.append("a received shell's circles are not at right angles")


def expect_received(name, rings, shells):
    if name not in F:
        problems.append("frame missing: " + name)
        return
    got = received_marks(F[name])
    if got != (rings, shells):
        problems.append(f"{name}: {got[0]} rings and {got[1]} shells, "
                        f"expected {rings} and {shells}")


# The point is a pixel inside C's corner, so D and B are heard a little and
# rear is ringed faintly beside left and right (C: left and right in full).
expect_received("received: the point at C -- left and right ringed, dashed", 3, 0)
expect_received("received: the point at C in the 3D view -- left and right in a shell", 3, 3)
expect_received("received: the point at A, bound to nothing -- nothing ringed", 0, 0)
expect_received("received: the octahedron, every node feeding its own output -- nothing ringed", 0, 0)

if problems:
    for p in problems:
        print("check_drawlog:", p)
    sys.exit(1)
print("check_drawlog: two points both drawn, one point none")
print("check_drawlog: Z renames; the outside warning only once names may be relied on")
print("check_drawlog: what a node receives: dashed rings and shells where others feed it, none where nodes feed only themselves")
