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
