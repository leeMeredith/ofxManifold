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
if problems:
    for p in problems:
        print("check_drawlog:", p)
    sys.exit(1)
print("check_drawlog: two points both drawn, one point none")
