#!/usr/bin/env python3
"""
ofxManifoldEditor — independent reference for the editor model.

SCRIPTS, NOT SINGLE CALLS. Each scenario is a sequence of operations with the
complete state checked after every one. An editing mistake often only shows on
the NEXT operation -- a delete that renumbers badly is visible when the
following bind lands on the wrong node.

FORMULATION DIFFERS WHERE IT MATTERS. This tracks nodes, outputs, bindings and
regions BY NAME, so a removal renumbers nothing. The C++ holds numeric ids and
must renumber on every delete. Agreement is the evidence the renumbering is
right.

CHARACTERIZATION. Round 1 of the editor work (DECISIONS.md D-023) changed no behaviour, so these pin
what the editor does TODAY -- including things round 2 will change on purpose,
such as a quarter-share of silence per press. When round 2 changes one, its
vector changes in the same commit, visibly.
"""

import math
import re
import sys
from dataclasses import dataclass, field

sys.path.insert(0, "tests/ref")
import reference_grids as G       # noqa: E402  snapping, independently
import reference_regions as R     # noqa: E402  region validity, independently
import reference_levels as LV     # noqa: E402  3B-5d: shaped maps, checked there
import overlap_oracle as OO       # noqa: E402  3B-6c-2b: who shares area
from reference_outputs import write_fixture  # noqa: E402  fixtures, in its own words


def fmt(x):
    return f"{x:.6g}"


# ---------------------------------------------------------------------------
# the model, by name
# ---------------------------------------------------------------------------

class Editor:
    def __init__(self):
        self.new_empty()
        self.auto = True
        self.this_only = False      # 3B-5d: "this level only"

    # ---- round 3B-5d: a node's own place on a level -----------------------
    # Each level may hold "places": {node name: (dx, dy)}, a node's offset
    # from its column there, only where it is not (0, 0). The geometry -- is
    # every slice sound, what does a point weigh -- is reference_levels'
    # Shaped, checked against the kernel by the levels suite.
    def off(self, k, name):
        return self.levels[k].get("places", {}).get(name, (0.0, 0.0))

    def place_of(self, k, name):
        x, y = self.pos(name)
        d = self.off(k, name)
        return (x + d[0], y + d[1])

    def is_shaped(self):
        return any(d != (0.0, 0.0) for lv in self.levels
                   for d in lv.get("places", {}).values())

    def shaped(self):
        names = self.names()
        idx = {n: i for i, n in enumerate(names)}

        class St:
            pass
        st = St()
        st.H = [[self.height(k, n) for n in names]
                for k in range(len(self.levels))]
        st.bases = [lv["base"] for lv in self.levels]
        return LV.Shaped(
            st, {i: self.pos(n) for n, i in idx.items()},
            [tuple(idx[n] for n in r) for r in self.regions],
            {(k, idx[n]): d for k, lv in enumerate(self.levels)
             for n, d in lv.get("places", {}).items()})

    def fault_text(self):
        """None if the map is sound, else what is broken, as the editor
        says it."""
        if not self.is_shaped():
            return None
        f = self.shaped().fault()
        if f is None:
            return None
        where = ("on level 1" if len(self.levels) == 1
                 else f"between levels {f[1] + 1} and {f[1] + 2}")
        return where + {"FLAT": " a region would flatten",
                        "TURNED": " a region would turn over",
                        "CROSSING": " a region would cross itself",
                        "FOLDED": " the map would fold over itself"}[f[0]]

    def set_offs(self, k, offs):
        """All or none: None if taken, else what would break."""
        import copy
        before = copy.deepcopy(self.levels)
        pl = self.levels[k].setdefault("places", {})
        for name, d in offs.items():
            if d == (0.0, 0.0):
                pl.pop(name, None)
            else:
                pl[name] = d
        bad = self.fault_text()
        if bad is not None:
            self.levels = before
        return bad

    def floor_sound_with(self, moved):
        """Would the floor plan take these column moves? Every region's
        area keeps its sign and its size, and no ring crosses itself."""
        def area2(q):
            return sum(q[i][0] * q[(i + 1) % len(q)][1]
                       - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
        now = dict(self.nodes)
        new = dict(now)
        new.update(moved)
        for r in self.regions:
            a0, a1 = area2([now[n] for n in r]), area2([new[n] for n in r])
            if abs(a1) < 1e-6 or (a0 > 0) != (a1 > 0):
                return False
            if len(r) > 3 and LV.crosses([new[n] for n in r]):
                return False
        return True

    def toggle_this_level(self):
        self.this_only = not self.this_only
        return (0, 0, f"this level only: moving a node moves it on level "
                f"{self.cur + 1} alone" if self.this_only
                else "every level: moving a node moves its whole column")

    @staticmethod
    def on_the_map(q):
        e = 1e-6
        return -e <= q[0] <= 1.0 + e and -e <= q[1] <= 1.0 + e

    def shape_level(self, sel, direction, fine, grid):
        """3B-5h: by 5% (1% fine) with the grid free; with a grid on, far
        enough that the farthest node moves one grid step, each node then on
        its nearest grid point. On the map, or refused."""
        if len(sel) < 2:
            return (0, 1, "select two or more nodes to bring in or out")
        k = self.cur
        ids = [n for n in self.names() if n in sel]       # in node order
        at = {n: self.place_of(k, n) for n in ids}
        cx = sum(q[0] for q in at.values()) / len(ids)
        cy = sum(q[1] for q in at.values()) / len(ids)
        gridded = grid.kind != "FREE"
        if gridded:
            far = max(math.dist(q, (cx, cy)) for q in at.values())
            step = grid.spacing()
            if direction < 0 and far <= step * 1.0001:
                return (0, 1, "refused: no room to come in a grid step")
            by = (far + (step if direction > 0 else -step)) / far
        else:
            step = 1.01 if fine else 1.05
            by = step if direction > 0 else 1.0 / step
        to, where = {}, {}
        for n, q in at.items():
            t = (cx + (q[0] - cx) * by, cy + (q[1] - cy) * by)
            if gridded:
                t, where[n] = grid.snap(t)
            to[n] = t
        if gridded:
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    if where[a] == where[b]:
                        return (0, 1, f"refused: {a} and {b} would land on "
                                "one grid point")
            for other in self.names():
                if other in sel:
                    continue
                for n in ids:
                    if math.dist(self.place_of(k, other), to[n]) < 1e-4:
                        return (0, 1, f"refused: {n} would land on {other}")
        offs = {}
        for n in ids:
            if not self.on_the_map(to[n]):
                return (0, 1, f"refused: {n} would leave the map on level "
                        f"{k + 1}")
            x, y = self.pos(n)
            offs[n] = (to[n][0] - x, to[n][1] - y)
        bad = self.set_offs(k, offs)
        if bad is not None:
            return (0, 1, "refused: " + bad)
        how = "a grid step" if gridded else ("1%" if fine else "5%")
        return (1, 0, f"level {k + 1}: {len(sel)} nodes "
                f"{'out' if direction > 0 else 'in'} {how}")

    def unshape(self, sel):
        k = self.cur
        back = [n for n in sel if self.off(k, n) != (0.0, 0.0)]
        if not back:
            return (0, 0, "already over their columns" if sel else "")
        bad = self.set_offs(k, {n: (0.0, 0.0) for n in back})
        if bad is not None:
            return (0, 1, "refused: " + bad)
        return (1, 0, f"{len(back)} node{'' if len(back) == 1 else 's'} back "
                f"over {'its column' if len(back) == 1 else 'their columns'} "
                f"on level {k + 1}")

    def weigh(self, p, z):
        """{(node name, level): weight} at a point, or None outside."""
        names = self.names()
        w = self.shaped().weigh(p, z)
        if w is None:
            return None
        return {(names[i], k): v for (i, k), v in w.items() if abs(v) > 1e-6}

    def received(self, w):
        """3B-7a, worked out from the reference's own links and owner record,
        by name: what each node receives from the others, given the nodes
        heard as {(node, level index): weight}. Returns ({(node, level):
        amount}, own, unowned, silence, heard). The amounts a node's weight
        shares out are its link weights over ALL its link weights, silence
        included. The weights are given, not worked out from a point: the
        geometry is the kernel's, checked by WEIGH.
        """
        got, own, unowned, silence, heard = {}, 0.0, 0.0, 0.0, 0.0
        for (nm, k), v in w.items():
            if v <= 0:
                continue
            heard += v
            links = self.levels[k]["links"].get(nm, [])
            total = sum(l[2] for l in links)
            if total <= 0:
                silence += v             # bound to nothing: nothing to divide
                continue
            for kind, out, lw in links:
                a = v * lw / total
                if kind == "sil":
                    silence += a
                    continue
                owner, lvl = self.rec.get(out, (None, None))
                if owner is None:
                    unowned += a
                    continue
                at = k if lvl is None else lvl
                if owner == nm and at == k:
                    own += a
                    continue
                got[(owner, at)] = got.get((owner, at), 0.0) + a
        return got, own, unowned, silence, heard

    def new_empty(self):
        self.nodes = []          # [name, (x, y)] in id order
        self.regions = []        # [tuple of names] in id order, ring order
        self.outputs = []        # [name, channel, trim] in id order
        # 3B-6i-1: who each output belongs to, BY OUTPUT NAME: {name: (node
        # name or None, level index or None)}. Kept by the operations below,
        # as the C++ Map3D keeps its record -- not worked out from names
        # afterwards; only derive_owner (a map opened, a rig's new outputs)
        # reads names. An output with no entry belongs to none (made with o).
        self.rec = {}
        # Levels (round 3A-6), bottom first. Each has its starting height,
        # the heights of its bent nodes BY NAME (absolute, and only where they
        # differ from the base), and its own bindings. `links` is the current
        # level's: every operation written before levels reads and writes
        # exactly what it did.
        self.levels = [dict(base=0.0, heights={}, links={}, values={})]
        self.cur = 0
        # Node values (round 3A-7): [name, fallback, lo, hi] in order, the
        # current one's index (None: no values), and on each level
        # {(name, node name): number} for the numbers set.
        self.defs = []
        self.cur_value = None
        self.derived = []        # [name, channel, [source names]]
        self.current = None
        self.out_sel = []        # selected outputs, by name; current among them

    # node name -> [(kind, output name|None, w)], on the current level
    @property
    def links(self):
        return self.levels[self.cur]["links"]

    @links.setter
    def links(self, value):
        self.levels[self.cur]["links"] = value

    def all_links(self):
        return [lv["links"] for lv in self.levels]

    def height(self, k, name):
        lv = self.levels[k]
        return lv["heights"].get(name, lv["base"])

    def set_height(self, k, name, h):
        lv = self.levels[k]
        if h == lv["base"]:
            lv["heights"].pop(name, None)
        else:
            lv["heights"][name] = h

    def settle_height(self, k, name, h):
        """3B-2d: within TOUCH past the level next to it, a height is on it."""
        if k > 0:
            lo = self.height(k - 1, name)
            if lo - TOUCH <= h < lo:
                h = lo
        if k + 1 < len(self.levels):
            hi = self.height(k + 1, name)
            if hi < h <= hi + TOUCH:
                h = hi
        return h

    def fits(self, k, name, h):
        """At or above the level below, at or below the level above: since
        3B-2d levels may touch, never pass."""
        h = self.settle_height(k, name, h)
        if k > 0 and not h >= self.height(k - 1, name):
            return False
        if k + 1 < len(self.levels) and not h <= self.height(k + 1, name):
            return False
        return True

    def three_d(self):
        """Anything only a 3D map has: what the dump shows past 'A'."""
        lv = self.levels
        return (len(lv) > 1 or lv[0]["base"] != 0.0 or bool(lv[0]["heights"])
                or self.is_shaped())

    # ---- helpers -------------------------------------------------------
    def names(self):
        return [n[0] for n in self.nodes]

    def pos(self, name):
        return dict(self.nodes)[name]

    def out_names(self):
        return [o[0] for o in self.outputs]

    def fresh(self):
        k = len(self.nodes)
        while True:
            nm = f"n{k}"
            if nm not in self.names() and nm not in self.out_names():
                return nm
            k += 1

    def next_channel(self):
        used = {o[1] for o in self.outputs} | {d[1] for d in self.derived}
        ch = 0
        while ch in used:
            ch += 1
        return ch

    def output_count(self, node):
        return sum(1 for l in self.links.get(node, []) if l[0] == "out")

    def in_use(self, out):
        # on ANY level: deleting a node must not take an output another
        # level's nodes still feed
        return any(l[0] == "out" and l[1] == out
                   for links in self.all_links()
                   for ls in links.values() for l in ls)

    def settle(self):
        if self.current not in self.out_names():
            self.current = None
        if self.current is None and self.outputs:
            self.current = self.outputs[0][0]
        self.out_sel = [o for o in self.out_sel if o in self.out_names()]
        if self.current is None:
            self.out_sel = []
        elif self.current not in self.out_sel:
            self.out_sel.append(self.current)

    def select_only(self, name):
        self.current = name
        self.out_sel = [] if name is None else [name]

    def bind_one(self, node, out, w=1.0):
        ls = self.links.setdefault(node, [])
        for i, l in enumerate(ls):
            if l[0] == "out" and l[1] == out:
                ls[i] = ("out", out, l[2] + w)
                return
        ls.append(("out", out, w))

    def silence_one(self, node, w):
        ls = self.links.setdefault(node, [])
        for i, l in enumerate(ls):
            if l[0] == "sil":
                ls[i] = ("sil", None, l[2] + w)
                return
        ls.append(("sil", None, w))

    def remove_output(self, name):
        self.outputs = [o for o in self.outputs if o[0] != name]
        self.rec.pop(name, None)
        # an after-fed derived output loses the source, and stays (3A-1)
        self.derived = [[d[0], d[1], [x for x in d[2] if x != ">" + name]]
                        + d[3:] for d in self.derived]
        for links in self.all_links():
            for n in list(links):
                links[n] = [l for l in links[n]
                            if not (l[0] == "out" and l[1] == name)]
                if not links[n]:
                    del links[n]
        self.out_sel = [o for o in self.out_sel if o != name]
        if self.current == name:
            self.current = self.out_sel[0] if self.out_sel else None
        self.settle()

    # ---- operations ----------------------------------------------------
    def occupied(self, p, addr, grid):
        for _nm, q in self.nodes:
            if addr is not None:
                if grid.snap(q)[1] == addr and \
                        math.dist(grid.point(addr), q) < 1e-4:
                    return True
            elif math.dist(p, q) < 0.01:
                return True
        return False

    # ---- round 3B-6c-2b: regions share edges and corners, never area ------
    def overlap_list(self):
        """[(level, earlier region, later region)], level by level, lower
        region first -- every pair that shares area ON THAT LEVEL, decided by
        the sampling oracle."""
        out = []
        for k in range(len(self.levels)):
            rings = [[self.place_of(k, n) for n in r] for r in self.regions]
            for i in range(len(rings)):
                for j in range(i + 1, len(rings)):
                    if OO.shares_area(rings[i], rings[j]):
                        out.append((k, self.regions[i], self.regions[j]))
        return out

    @staticmethod
    def overlap_key(pair):
        k, a, b = pair
        return (k, frozenset((frozenset(a), frozenset(b))))

    def overlap_note(self):
        """What opening a file with overlapping regions says, or "" """
        found = self.overlap_list()
        if not found:
            return ""
        k, a, b = found[0]
        more = f" and {len(found) - 1} more" if len(found) > 1 else ""
        return (f"regions overlap: {' '.join(a)} with {' '.join(b)} on level "
                f"{k + 1}{more}; unjoin one to fix")

    def inside_region(self, q):
        """"" or why a node may not be placed at q: strictly inside a region
        on some level (a node lands at the same x, y on every level)."""
        for k in range(len(self.levels)):
            for r in self.regions:
                if OO.strictly_inside([self.place_of(k, n) for n in r], q):
                    return (f"refused: inside {' '.join(r)} on level {k + 1} "
                            "-- unjoin it first")
        return ""

    def place(self, p, grid):
        q, addr = grid.snap(p)
        if not (0.0 <= q[0] <= 1.0 and 0.0 <= q[1] <= 1.0):
            return (0, 0, "")
        if self.occupied(q, addr, grid):
            return (0, 1, "a node is already there")
        inside = self.inside_region(q)
        if inside:
            return (0, 1, inside)
        self.place_at(q)
        return (1, 0, "")

    # ---- round 3A-8: a ring or a block in one step ------------------------

    # The triangle's sizes, in order (3A-9): an upright triangle of side k
    # points, and between side k and k + 1 the next row's inner points --
    # 3, 4 (a diamond), 6, 8, 10, 13, 15 ... 36. Each is joined whole.
    TRI_STAGES = [(k, mid) for k in range(2, 9) for mid in (False, True)
                  if not (mid and k == 8)]

    @staticmethod
    def tri_shape(stage):
        """(rows, regions) for triangle stage 1..13: rows of (r, c), apex
        first, left to right; regions as triples of (r, c)."""
        k, mid = Editor.TRI_STAGES[stage - 1]
        pts = [(r, c) for r in range(k) for c in range(r + 1)]
        if mid:
            pts += [(k, c) for c in range(1, k)]
        regs = []
        for r in range(k - 1):
            for c in range(r + 1):
                regs.append(((r, c), (r + 1, c), (r + 1, c + 1)))
                if c < r:
                    regs.append(((r, c), (r + 1, c + 1), (r, c + 1)))
        if mid:
            for c in range(k - 1):
                regs.append(((k - 1, c), (k, c + 1), (k - 1, c + 1)))
                if c >= 1:
                    regs.append(((k - 1, c), (k, c), (k, c + 1)))
        return pts, regs

    def plan_layout(self, p, grid, size, triangles):
        """What l would lay out, without doing it: (ok, message, points,
        addresses, regions as index tuples). l and its preview share it."""
        if isinstance(grid, G.Free):
            return (False, "pick a square, triangular or polar grid first "
                    "(2, 3 or 4)", [], [], [])
        q, addr = grid.snap(p)
        regs = []
        if isinstance(grid, G.Polar):
            ring = addr[0]
            if ring == 0:
                return (False, "point at a ring, not the centre", [], [], [])
            if size > ring + 1:
                return (False, "refused: the rings would pass the centre -- "
                        "point further out", [], [], [])
            S = grid.spokes
            best = None
            for b in range(S):
                t = grid.angle + b * 2.0 * math.pi / S
                cw = (math.pi / 2 - t) % (2.0 * math.pi)
                d = min(cw, 2.0 * math.pi - cw)
                if best is None or d < best[0] - 1e-5 or \
                        (abs(d - best[0]) <= 1e-5 and cw < best[1]):
                    best = (d, cw, b)
            b0 = best[2]
            # Outermost ring first, each clockwise from the front; the centre
            # last when the rings reach it.
            rings = [ring - k for k in range(size) if ring - k >= 1]
            centre = ring - size + 1 == 0
            addrs = [(r, (b0 - i) % S) for r in rings for i in range(S)]
            if centre:
                addrs.append((0, 0))
            at = {a: n for n, a in enumerate(addrs)}
            def sp(i):
                return (b0 - i) % S
            for r in rings[:-1]:
                for i in range(S):
                    regs.append((at[(r, sp(i))], at[(r, sp(i + 1))],
                                 at[(r - 1, sp(i + 1))], at[(r - 1, sp(i))]))
            last = rings[-1]
            if centre:
                for i in range(S):
                    regs.append((at[(0, 0)], at[(last, sp(i))],
                                 at[(last, sp(i + 1))]))
            else:
                regs.append(tuple(at[(last, sp(i))] for i in range(S)))
            if size == 1:
                msg = f"ring of {len(addrs)} nodes"
            else:
                msg = (f"{len(rings)} ring" + ("" if len(rings) == 1 else "s")
                       + (" and the centre" if centre else "")
                       + f", {len(addrs)} nodes")
            what = "ring"
        elif triangles:
            shape, tris = self.tri_shape(size)
            # Placed so its middle is nearest the point.
            o = grid.point((0, 0))
            ox = sum(grid.point((c, -r))[0] - o[0] for r, c in shape) / len(shape)
            oy = sum(grid.point((c, -r))[1] - o[1] for r, c in shape) / len(shape)
            _, (ia, ja) = grid.snap((p[0] - ox, p[1] - oy))
            addrs = [(ia + c, ja - r) for r, c in shape]
            at = {rc: n for n, rc in enumerate(shape)}
            regs = [tuple(at[v] for v in t) for t in tris]
            k, mid = self.TRI_STAGES[size - 1]
            msg = ("diamond of 4 nodes" if size == 2
                   else f"{len(addrs)} nodes in {len(regs)} triangles" if mid
                   else f"triangle of {len(addrs)} nodes")
            what = "triangle"
        else:
            i0, j0 = addr[0] - (size - 1) // 2, addr[1] - (size - 1) // 2
            addrs = [(i0 + i, j0 + j) for j in reversed(range(size))
                     for i in range(size)]
            at = {a: n for n, a in enumerate(addrs)}
            for j in range(j0, j0 + size - 1):
                for i in range(i0, i0 + size - 1):
                    regs.append((at[(i, j)], at[(i + 1, j)],
                                 at[(i + 1, j + 1)], at[(i, j + 1)]))
            msg = f"{size} x {size} block, {size * size} nodes"
            what = "block"
        # On the map within a hair (the editor's grid spacing is a float,
        # so a ring touching the edge can land a few 1e-9 outside it), and
        # then held on it.
        pts = [grid.point(a) for a in addrs]
        tol = 1e-5
        if any(not (-tol <= x <= 1.0 + tol and -tol <= y <= 1.0 + tol)
               for x, y in pts):
            return (False, f"refused: the {what} would run off the map",
                    [], [], [])
        pts = [(min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)) for x, y in pts]
        if any(self.occupied(pt, a, grid) for pt, a in zip(pts, addrs)):
            return (False, "refused: a node is already in the way", [], [], [])
        return (True, msg, pts, addrs, regs)

    def layout(self, p, grid, size, triangles, join=True):
        """l: on the polar grid, `size` rings from the one nearest the point
        inward -- one node per spoke on each, numbered clockwise from the
        spoke nearest the front, outermost first, the centre last if they
        reach it; joined as four-sided pieces between rings, the innermost
        ring whole (or as triangles to the centre). On the square grid a
        size x size block, numbered row by row from the front-left, joined
        as squares. On the triangular grid an upright triangle of stage
        `size`, numbered row by row from its point. Each node placed as a
        click places it. All or nothing."""
        ok, msg, pts, addrs, regs = self.plan_layout(p, grid, size, triangles)
        if not ok:
            return (0, 1, msg)
        for pt in pts:
            inside = self.inside_region(pt)
            if inside:
                return (0, 1, inside)
        # The nodes first, then their outputs level by level, so each level's
        # take one run of channels: a ring of 8 on two levels is 0-7, 8-15.
        names = [self.place_at(pt, outputs=False) for pt in pts]
        self.give_outputs(names)
        if not join:
            # L (3A-11): the nodes only, to thin out; F joins what is left.
            return (1, 0, f"{len(names)} nodes laid out, not joined -- "
                          "F joins the grid's cells")
        for r in regs:
            self.regions.append(tuple(names[i] for i in r))
        return (1, 0, msg)

    def place_at(self, q, outputs=True):
        """A node at q, exactly; its own outputs as a click gives it."""
        nm = self.fresh()
        self.nodes.append([nm, (q[0], q[1])])
        if outputs:
            self.give_outputs([nm])
        return nm

    def give_outputs(self, names):
        """With auto-output on, each node its own output on EVERY level
        (3A-6d): each level's node puts out its own number. Named after the
        node, and on levels past the first after the level too -- P, P-2,
        P-3 -- each made only if its name is free. Level by level, so one
        level's outputs take one run of channels."""
        if not self.auto:
            return
        made = None
        keep = self.cur
        for k in range(len(self.levels)):
            for nm in names:
                on = self.level_output(nm, k)
                if on in self.out_names():
                    continue
                self.outputs.append([on, self.next_channel(), 1.0])
                self.rec[on] = (nm, k)
                self.cur = k
                self.bind_one(nm, on)
                made = made or on
        self.cur = keep
        if made is not None and self.current is None:
            self.select_only(made)

    @staticmethod
    def level_output(nm, k):
        """The name of node nm's own output on level k (0-based)."""
        return nm if k == 0 else f"{nm}-{k + 1}"

    @staticmethod
    def owns(nm, out):
        """Is `out` node nm's own output: nm itself, or nm-<level>, maybe
        with a _<n> made to keep it unique?"""
        return out == nm or re.fullmatch(re.escape(nm) + r"-\d+(_\d+)?",
                                         out) is not None

    @staticmethod
    def own_level(nm, out):
        """The 1-based level an own output of node nm is named for."""
        if out == nm:
            return 1
        return int(re.fullmatch(re.escape(nm) + r"-(\d+)(_\d+)?", out).group(1))

    def owner(self, out):
        """The node whose own output `out` is, as recorded (3B-6i-1), or
        None."""
        return self.rec.get(out, (None, None))[0]

    def owner_level(self, out):
        """The level (0-based) it is that node's own output on, or None."""
        return self.rec.get(out, (None, None))[1]

    def own_output_on(self, nm, k):
        """The ONE choice of node nm's own output on level k: the outputs
        recorded as its there; if several, the one it feeds there; if still
        not one, the lowest output number (the first, in output order)."""
        mine = [o[0] for o in self.outputs
                if self.rec.get(o[0], (None, None)) == (nm, k)]
        if not mine:
            return None
        fed = {l[1] for l in self.levels[k]["links"].get(nm, [])
               if l[0] == "out"}
        for o in mine:
            if o in fed:
                return o
        return mine[0]

    def derive_owner(self, out):
        """From names and bindings: a map just opened, an output a rig adds.
        Node: the node of that name, else the first it is named after. Level:
        the one the name says, if it exists -- unless the node feeds the
        output on exactly one OTHER level and, on the level the name says,
        feeds a different output of its own: then the name is out of date and
        the level it is fed on wins. If the name's level does not exist, the
        one level it is fed on, if exactly one, else none."""
        names = self.names()
        node = out if out in names else next(
            (n for n in names if self.owns(n, out)), None)
        if node is None:
            return (None, None)
        fed = [k for k, lv in enumerate(self.levels)
               if any(l[0] == "out" and l[1] == out
                      for l in lv["links"].get(node, []))]
        say = self.own_level(node, out) - 1
        if 0 <= say < len(self.levels):
            level = say
            if len(fed) == 1 and fed[0] != say and any(
                    l[0] == "out" and l[1] != out and self.owns(node, l[1])
                    for l in self.levels[say]["links"].get(node, [])):
                level = fed[0]
            return (node, level)
        return (node, fed[0] if len(fed) == 1 else None)

    # ---- the grid's whole cells (3A-11) ----

    @staticmethod
    def on_map(q, tol=1e-5):
        return -tol <= q[0] <= 1.0 + tol and -tol <= q[1] <= 1.0 + tol

    @staticmethod
    def whole_rings(grid):
        """The polar grid's rings that lie wholly on the map."""
        r = 0
        while all(Editor.on_map(grid.point((r + 1, b)))
                  for b in range(grid.spokes)):
            r += 1
            if r > 1000:
                break
        return r

    @staticmethod
    def grid_cells(grid, triangles):
        """Every cell of the grid that lies wholly on the map, as tuples of
        addresses, counter-clockwise: squares, or triangles up then down,
        row by row from the bottom; on the polar grid the centre's
        triangles, then the four-sided pieces ring by ring outward."""
        cells = []
        if isinstance(grid, G.Polar):
            S, R = grid.spokes, Editor.whole_rings(grid)
            if R >= 1:
                for b in range(S):
                    cells.append(((0, 0), (1, b), (1, (b + 1) % S)))
            for r in range(1, R):
                for b in range(S):
                    cells.append(((r, b), (r, (b + 1) % S),
                                  (r + 1, (b + 1) % S), (r + 1, b)))
            return cells
        n = int(1.6 / grid.spacing()) + 2
        for j in range(-n, n + 1):
            for i in range(-n, n + 1):
                if triangles:
                    shapes = [((i, j), (i + 1, j), (i, j + 1)),
                              ((i + 1, j), (i + 1, j + 1), (i, j + 1))]
                else:
                    shapes = [((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                for c in shapes:
                    if all(Editor.on_map(grid.point(a)) for a in c):
                        cells.append(c)
        return cells

    def grid_addr(self, q, grid):
        """The grid point a node sits on, or None."""
        addr = grid.snap(q)[1]
        if addr is None or math.dist(grid.point(addr), q) >= 1e-4:
            return None
        return addr

    def join_cells(self, sel, grid, triangles):
        """F (3A-11): join the grid's whole cells among the selected nodes --
        every cell whose corners are all selected nodes on the grid. On the
        polar grid a ring whose every spoke is selected, with nothing joined
        inside it, is joined whole. Cells already a region are skipped."""
        if isinstance(grid, G.Free):
            return (0, 1, "pick a square, triangular or polar grid first "
                          "(2, 3 or 4)")
        at = {}
        for nm in sel:
            a = self.grid_addr(dict(self.nodes)[nm], grid)
            if a is not None:
                at[a] = nm
        if isinstance(grid, G.Polar):
            # The centre is one point whatever its spoke.
            at = {((0, 0) if a[0] == 0 else a): nm for a, nm in at.items()}
        made, skipped = [], 0
        failed = []             # the first cell that would not join
        have = {frozenset(r) for r in self.regions}
        def add(names):
            nonlocal skipped
            if frozenset(names) in have:
                skipped += 1
                return
            why = R.why_invalid([dict(self.nodes)[n] for n in names],
                                ids=list(names))
            if why is not None:
                if not failed:
                    failed.append(f"refused: cell {' '.join(names)} cannot "
                                  f"be joined: {why}")
                return
            self.regions.append(tuple(names))
            have.add(frozenset(names))
            made.append(names)
        cells = self.grid_cells(grid, triangles)
        for c in cells:
            if all(a in at for a in c):
                add(tuple(at[a] for a in c))
        if isinstance(grid, G.Polar):
            S = grid.spokes
            for r in range(1, self.whole_rings(grid) + 1):
                full = all((r, b) in at for b in range(S))
                inner_full = (r == 1 and (0, 0) in at) or \
                    (r > 1 and all((r - 1, b) in at for b in range(S)))
                if full and not inner_full:
                    add(tuple(at[(r, b)] for b in range(S)))
        if failed:
            return (0, 1, failed[0])    # all or nothing: the rest undone
        if not made:
            if skipped:
                return (0, 1, "those cells are joined already")
            return (0, 1, "no whole cell among the selected -- each needs "
                          "every corner selected and on the grid")
        msg = f"joined {len(made)} grid cell{'s' if len(made) > 1 else ''}"
        if skipped:
            msg += f", {skipped} joined already"
        return (1, 0, msg)

    def lined(self, p, grid, triangles):
        """The nodes on the grid lines through the grid point nearest p
        (3A-11): on a lattice its row and column -- and on the triangular
        grid the third direction -- on the polar grid its ring and spoke.
        What the map highlights while placing or moving a node."""
        if isinstance(grid, G.Free):
            return []
        _q, addr = grid.snap(p)
        out = []
        for nm, q in self.nodes:
            a = self.grid_addr(q, grid)
            if a is None:
                continue
            if isinstance(grid, G.Polar):
                if addr[0] == 0:
                    hit = True                       # every spoke meets there
                else:
                    hit = (a[0] == addr[0]) or a[0] == 0 or a[1] == addr[1]
            else:
                hit = a[0] == addr[0] or a[1] == addr[1] or \
                    (triangles and a[0] + a[1] == addr[0] + addr[1])
            if hit:
                out.append(nm)
        return sorted(out)

    def move(self, name, p):
        # 3B-5h: no node's place may leave the map -- here, or, its column
        # moved, on any level. One already off it may be brought back.
        here = self.place_of(self.cur, name)
        by = (p[0] - here[0], p[1] - here[1])
        for k in range(len(self.levels)):
            if self.this_only and k != self.cur:
                continue
            was = self.place_of(k, name)
            if self.on_the_map(was) and not self.on_the_map(
                    (was[0] + by[0], was[1] + by[1])):
                return (0, 1, f"move refused: {name} would leave the map on "
                        f"level {k + 1}")
        # 3B-5d: where the node should be on the CURRENT level.
        if self.this_only:
            x, y = self.pos(name)
            bad = self.set_offs(self.cur, {name: (p[0] - x, p[1] - y)})
            return (1, 0, "") if bad is None else (0, 1, "move refused: " + bad)
        if self.is_shaped():
            d = self.off(self.cur, name)
            col = (p[0] - d[0], p[1] - d[1])
            if not self.floor_sound_with({name: col}):
                return (0, 1, "move refused: a region would invert, flatten "
                        "or cross itself")
            was = self.pos(name)
            for n in self.nodes:
                if n[0] == name:
                    n[1] = col
            bad = self.fault_text()
            if bad is not None:
                for n in self.nodes:
                    if n[0] == name:
                        n[1] = was
                return (0, 1, "move refused: " + bad)
            return (1, 0, "")
        # Single-node moves only in these scripts, and only valid ones.
        for n in self.nodes:
            if n[0] == name:
                n[1] = (p[0], p[1])
        return (1, 0, "")

    def join(self, sel, ordered):
        if len(sel) < 3:
            return (0, 1, "select at least three nodes to join")
        ring = list(sel)
        if not ordered:
            pts = [self.pos(n) for n in sel]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            idx = sorted(range(len(pts)),
                         key=lambda i: (math.atan2(pts[i][1] - cy,
                                                   pts[i][0] - cx),
                                        (pts[i][0] - cx) ** 2
                                        + (pts[i][1] - cy) ** 2, i))
            ring = [sel[i] for i in idx]
        if any(sorted(r) == sorted(ring) for r in self.regions):
            return (0, 1, "those nodes already form a region")
        why = R.why_invalid([self.pos(n) for n in ring], ids=ring)
        if why is not None:
            return (0, 1, "refused: " + why
                    + (" (in click order)" if ordered else ""))
        self.regions.append(tuple(ring))
        return (1, 0, f"joined {len(ring)} nodes in "
                + ("click order" if ordered else "angle order"))

    def unjoin(self, sel):
        doomed = [r for r in self.regions if all(n in sel for n in r)]
        if not doomed:
            return (0, 1, "no region is made only of selected nodes")
        self.regions = [r for r in self.regions if r not in doomed]
        k = len(doomed)
        return (1, 0, f"unjoined {k} region" + ("" if k == 1 else "s"))

    def remove(self, sel):
        if not sel:
            return (0, 0, "")
        gone = set(sel)
        # their own outputs, by the record, before it forgets them
        owned = {nm: [o[0] for o in self.outputs if self.owner(o[0]) == nm]
                 for nm in sel}
        self.rec = {o: ((None, None) if nd in gone else (nd, lv))
                    for o, (nd, lv) in self.rec.items()}
        self.nodes = [n for n in self.nodes if n[0] not in gone]
        before = len(self.regions)
        self.regions = [r for r in self.regions
                        if not any(n in gone for n in r)]
        rg = before - len(self.regions)
        for n in gone:
            for lv in self.levels:
                lv["links"].pop(n, None)
                lv["heights"].pop(n, None)
                lv.get("places", {}).pop(n, None)
                lv["values"] = {key: x for key, x in lv["values"].items()
                                if key[1] != n}
        self.derived = [[d[0], d[1], [s for s in d[2] if s not in gone]]
                        + d[3:] for d in self.derived]
        og = 0
        for nm in sel:
            for out in owned[nm]:
                if not self.in_use(out):
                    self.remove_output(out)
                    og += 1
        k = len(sel)
        msg = f"removed {k} node" + ("" if k == 1 else "s")
        if rg:
            msg += f", and {rg} region" + ("" if rg == 1 else "s") \
                + " that used them"
        if og:
            msg += f", and {og} output" + ("" if og == 1 else "s")
        return (1, 0, msg)

    def new_output(self):
        ch = self.next_channel()
        nm = f"out{ch}"
        k = 2
        while nm in self.out_names():
            nm = f"out{ch}_{k}"
            k += 1
        self.outputs.append([nm, ch, 1.0])
        self.select_only(nm)
        return (1, 0, f"new output {nm} on channel {ch} "
                "-- select nodes and press b")

    def new_derived(self, sel):
        if not sel:
            return (0, 1, "select the nodes a derived output should sum")
        ch = self.next_channel()
        nm = f"sum{ch}"
        self.derived.append([nm, ch, list(sel)])
        return (1, 0, f"derived {nm} on channel {ch}, sum of {len(sel)}")

    # ---- round 3A-5: after the fader, and rigs -----------------------------
    #
    # A derived output fed by outputs is [name, channel, [">L", ">R"],
    # "after"]: its sources are output names, marked so they never match a
    # node's. One fed by nodes keeps its three fields, as before.

    @staticmethod
    def kind(d):
        return d[3] if len(d) > 3 else "filled"

    def new_derived_after(self):
        if not self.out_sel:
            return (0, 1, "no output yet -- press o to make one")
        ch = self.next_channel()
        nm = f"sum{ch}"
        self.derived.append([nm, ch, [">" + o for o in self.out_sel], "after"])
        return (1, 0, f"derived {nm} on channel {ch}, after "
                + ", ".join(self.out_sel))

    def rig(self):
        """The room: outputs, after-fed derived outputs, and the channels the
        map fills -- listed, with no sources."""
        return ([list(o) for o in self.outputs],
                [[d[0], d[1], list(d[2]) if self.kind(d) == "after" else [],
                  self.kind(d)] for d in self.derived])

    def use_rig(self, rig, name):
        routs, rder = rig
        rk = {o[0]: "output" for o in routs}
        rk.update({d[0]: d[3] for d in rder})
        mine = [(o[0], "output") for o in self.outputs] + \
               [(d[0], self.kind(d)) for d in self.derived]
        refused = sorted({n for n, k in mine if rk.get(n) != k})
        if refused:
            return (0, 1, f"cannot use rig {name} -- not in it, or not the "
                    f"same kind: {', '.join(refused)}")
        fills = {d[0]: d for d in self.derived if self.kind(d) == "filled"}
        had = set(self.out_names())
        self.outputs = [list(o) for o in routs]
        # the ones the map had keep their record, a recorded none too; only
        # the ones the rig adds are worked out
        for o in self.outputs:
            if o[0] not in had:
                self.rec[o[0]] = self.derive_owner(o[0])
        new = []
        for d in rder:
            if d[3] == "after":
                new.append([d[0], d[1], list(d[2]), "after"])
            else:
                new.append([d[0], d[1],
                            list(fills[d[0]][2]) if d[0] in fills else []])
        self.derived = new
        self.settle()
        return (1, 0, f"using rig {name}: {len(self.outputs)} outputs")

    def feeds(self, node, out):
        return any(l[0] == "out" and l[1] == out
                   for l in self.links.get(node, []))

    def unbind_one(self, node, out):
        ls = [l for l in self.links.get(node, [])
              if not (l[0] == "out" and l[1] == out)]
        if ls:
            self.links[node] = ls
        else:
            self.links.pop(node, None)

    def toggle_output(self, name):
        if name not in self.out_names():
            return (0, 0, "")
        if name in self.out_sel:
            if len(self.out_sel) == 1:
                return (0, 0, "")
            self.out_sel = [o for o in self.out_sel if o != name]
            if self.current == name:
                self.current = self.out_sel[0]
        else:
            self.out_sel.append(name)
            self.current = name
        head = "current output: " if len(self.out_sel) == 1 else "outputs: "
        return (0, 0, head + ", ".join(self.out_sel))

    def bind(self, sel):
        if not self.out_sel:
            return (0, 1, "no output yet -- press o to make one")
        if not sel:
            return (0, 0, "")
        every = all(self.feeds(n, t) for n in sel for t in self.out_sel)
        count, silenced = 0, []
        for n in sel:
            fill = self.fraction(n) if self.output_count(n) > 0 else 1.0
            touched = False
            for t in self.out_sel:
                if every != self.feeds(n, t):
                    continue
                if every:
                    self.unbind_one(n, t)
                else:
                    self.bind_one(n, t)
                touched = True
            if not touched:
                continue
            if self.output_count(n) == 0:
                self.links.pop(n, None)
                silenced.append(n)
            elif fill < 1.0:
                self.set_fraction(n, fill)
            count += 1
        msg = (("unbound " if every else "bound ") + str(count)
               + (" from " if every else " to ") + ", ".join(self.out_sel))
        if silenced:
            who = silenced[0] if len(silenced) == 1 \
                else f"{len(silenced)} nodes"
            return (1, 1, msg + f" -- {who} now silent; c gives back its own output")
        return (1, 0, msg)

    def fraction(self, node):
        ls = self.links.get(node, [])
        out_w = sum(l[2] for l in ls if l[0] == "out")
        tot = sum(l[2] for l in ls)
        return 0.0 if out_w <= 0 or tot <= 0 else out_w / tot

    def set_fraction(self, node, f):
        ls = self.links.get(node, [])
        out_w = sum(l[2] for l in ls if l[0] == "out")
        kept = [l for l in ls if l[0] != "sil"]
        if f < 1.0:
            kept.append(("sil", None, out_w * (1.0 - f) / f))
        self.links[node] = kept

    def step_fill(self, sel, direction, fine):
        """Restated from the rule: land on the next multiple of the step in
        its direction; a value already on a step moves a whole step."""
        if not sel:
            return (0, 0, "")
        unit = 0.01 if fine else 0.05
        vals, moved, any_ = [], False, False
        for n in sel:
            if self.output_count(n) == 0:
                continue
            any_ = True
            before = self.fraction(n)
            k = before / unit
            kr = round(k)
            if abs(k - kr) < 1e-3:
                nxt = kr + direction
            else:
                nxt = math.ceil(k) if direction > 0 else math.floor(k)
            f = min(1.0, max(0.01, nxt * unit))
            self.set_fraction(n, f)
            after = self.fraction(n)
            if abs(after - before) > 1e-6:
                moved = True
            vals.append(after)
        if not any_:
            return (0, 1, "no output to fill -- bind the node first")
        lo, hi = round(min(vals) * 100), round(max(vals) * 100)
        return (1 if moved else 0, 0,
                f"fill {lo}%" + ("" if lo == hi else f" to {hi}%"))

    def bind_all(self, sel):
        if not self.outputs:
            return (0, 1, "no output yet -- press o to make one")
        if not sel:
            return (0, 0, "")
        for n in sel:
            fill = self.fraction(n) if self.output_count(n) > 0 else 1.0
            self.links.pop(n, None)
            for o in self.out_names():
                self.bind_one(n, o)
            if fill < 1.0:
                self.set_fraction(n, fill)
        k = len(sel)
        return (1, 0, f"bound {k} node" + ("" if k == 1 else "s")
                + f" to every output ({len(self.outputs)})")

    def silence(self, sel):
        """C (3A-10): the selected nodes silent on this level, on purpose --
        every binding gone. c gives them back their own output."""
        for n in sel:
            self.links.pop(n, None)
        if not sel:
            return (0, 0, "")
        who = sel[0] if len(sel) == 1 else f"{len(sel)} nodes"
        return (1, 0, f"{who} now silent -- c gives back its own output")

    def own_output(self, nm):
        """Node nm's own output on this level, or None: the one named for
        this level (P, P-2 ...); else one named after nm that nm feeds on no
        other level."""
        names = self.out_names()
        on = self.own_output_on(nm, self.cur)
        if on is not None:
            return on
        elsewhere = {l[1] for k, lv in enumerate(self.levels) if k != self.cur
                     for l in lv["links"].get(nm, []) if l[0] == "out"}
        for o in names:
            if self.owner(o) == nm and o not in elsewhere:
                return o
        return None

    def clear(self, sel):
        """c (3A-10): the selected nodes back to their own output on this
        level -- every other binding gone, fill 100%, as when placed. With
        none, one is made (auto-output on) or the node is left as it was
        and named (off)."""
        if not sel:
            return (0, 0, "")
        made, done, without = 0, [], []
        for n in sel:
            on = self.own_output(n)
            if on is None:
                if not self.auto:
                    without.append(n)
                    continue
                stem = self.level_output(n, self.cur)
                on, j = stem, 2
                while on in self.out_names():
                    on, j = f"{stem}_{j}", j + 1
                self.outputs.append([on, self.next_channel(), 1.0])
                self.rec[on] = (n, self.cur)
                made += 1
            self.links[n] = [("out", on, 1.0)]
            done.append(n)
        if not done:
            who = without[0] if len(without) == 1 else f"{len(without)} nodes"
            return (0, 1, f"{who}: no output of its own -- p turns "
                          "auto-output on, or pick a fader and press b")
        msg = (f"{done[0]} back to its own output" if len(done) == 1
               else f"{len(done)} nodes back to their own outputs")
        if made:
            msg += f", {made} output{'s' if made > 1 else ''} made"
        if without:
            msg += (f" -- {without[0] if len(without) == 1 else str(len(without)) + ' nodes'}"
                    " left: no output of its own, p turns auto-output on")
            return (1, 1, msg)
        return (1, 0, msg)

    def cycle(self, step=1):
        """tab: the next output; shift-tab (3A-11): the one before."""
        if not self.outputs:
            return (0, 0, "")
        names = self.out_names()
        i = (-1 if step > 0 else 0) if self.current is None \
            else names.index(self.current)
        self.select_only(names[(i + step) % len(names)])
        return (0, 0, f"current output: {self.current}")

    def pick(self, name):
        if name not in self.out_names():
            return (0, 0, "")
        self.select_only(name)
        return (0, 0, f"current output: {name}")

    def trim(self, db):
        if not self.out_sel:
            return (0, 0, "")
        for o in self.outputs:
            if o[0] in self.out_sel:
                o[2] = min(o[2] * 10 ** (db / 20.0), 3.9810717)
        return (1, 0, "")

    def channel(self, d):
        """Round 3B-4b, restated: the one picked output a channel down or up;
        whoever is on that channel takes the one it left."""
        if self.current is None:
            return (0, 0, "")
        if len(self.out_sel) > 1:
            return (0, 1, "select one output to move to another speaker -- "
                    f"{len(self.out_sel)} are selected")
        mine = next(o for o in self.outputs if o[0] == self.current)
        frm = mine[1]
        to = frm - 1 if d < 0 else frm + 1
        if to < 0:
            return (0, 1, f"{mine[0]} is on the first speaker")
        there = [x for x in self.outputs + self.derived if x[1] == to]
        for x in there:
            x[1] = frm
        mine[1] = to
        msg = f"{mine[0]} on speaker {to + 1} (channel {to})"
        if there:
            msg += f", {there[0][0]} on speaker {frm + 1} (channel {frm})"
        return (1, 0, msg)

    def remove_current(self):
        if self.current is None:
            return (0, 0, "")
        if len(self.out_sel) > 1:
            return (0, 1, "select one output to remove -- "
                    f"{len(self.out_sel)} are selected")
        nm = self.current
        feeders = len({n for links in self.all_links()
                       for n, ls in links.items()
                       if any(l[0] == "out" and l[1] == nm for l in ls)})
        self.remove_output(nm)
        msg = f"removed output {nm}"
        if feeders:
            msg += f" -- {feeders} node" + ("" if feeders == 1 else "s") \
                + " no longer reach it"
        return (1, 1 if feeders else 0, msg)

    # ---- round 3A-6: levels ----------------------------------------------
    #
    # Restated from the plan, by name. New levels are placed halfway to the
    # neighbour, or a quarter of the map beyond the end, so starting heights
    # stay sums of halves and quarters -- exact in float and in double alike.

    def switch_level(self, d):
        n = len(self.levels)
        if n == 1:
            return (0, 0, "one level -- n makes another")
        k = self.cur + d
        if k < 0:
            return (0, 0, "already the bottom level")
        if k >= n:
            return (0, 0, "already the top level")
        self.cur = k
        return (0, 0, f"level {k + 1} of {n}, at "
                f"{fmt(self.levels[k]['base'])}")

    def new_level(self, above):
        import copy
        n, k = len(self.levels), self.cur
        b = self.levels[k]["base"]
        if above:
            base = b + 0.25 if k == n - 1 else (b + self.levels[k + 1]["base"]) * 0.5
            at = k + 1
        else:
            base = b - 0.25 if k == 0 else (self.levels[k - 1]["base"] + b) * 0.5
            at = k
        where = "above" if above else "below"
        shift = base - b
        made = {nm: self.height(k, nm) + shift for nm in self.names()}
        blocked = [nm for nm in self.names()
                   if not ((at == 0 or made[nm] >= self.height(at - 1, nm))
                           and (at == n or made[nm] <= self.height(at, nm)))]
        if blocked or any(lv["base"] == base for lv in self.levels):
            return (0, 1, f"no room for a new level {where} -- "
                    + (", ".join(blocked) or "a level starts there")
                    + " would pass the level next to it")
        level = dict(base=base, heights={}, links=copy.deepcopy(self.links),
                     values=copy.deepcopy(self.levels[k]["values"]),
                     places=dict(self.levels[k].get("places", {})))
        for nm, h in made.items():
            if h != base:
                level["heights"][nm] = h
        self.levels.insert(at, level)
        # every level from the new one up moves up; what they own with them
        self.rec = {o: (nd, lv + 1 if lv is not None and lv >= at else lv)
                    for o, (nd, lv) in self.rec.items()}
        self.cur = at
        msg = f"new level {at + 1} of {n + 1}, at {fmt(base)}"
        if self.auto:
            # Its own outputs (3A-6d): each node of the new level bound to
            # an output of its own, named after it and the level, on the next
            # free channel; what it sent to outputs goes to that one, its
            # silence stays, so its fill carries over.
            # The links between nodes are copied as a pattern (3A-9): a
            # link to node M's own output becomes a link to M's own output on
            # the new level, same weight -- A to B is A to B-2. What a node
            # sent to any other output goes to its own (3A-6d).
            #
            # 3B-6g2: the new level MIRRORS the level it was copied from. A
            # node's output X-k is made only if some copy on the new level
            # feeds it: its own copy sending to its own output, or another
            # copy sending to it (n0 feeds n1's output: n1-k is made and n0's
            # copy feeds it). A link to an output no node owns (made with o)
            # goes to the copy's own output, as it always did, so that copy
            # is never left silent by it. A silent node stays silent. No
            # output is made that nothing feeds.
            plan, needed = {}, set()
            for nm in self.names():
                sends = []
                for l in level["links"].get(nm, []):
                    if l[0] != "out":
                        continue
                    m = self.owner(l[1])
                    to = m if m is not None else nm
                    sends.append((to, l[2]))
                    needed.add(to)
                plan[nm] = sends
            made = 0
            own = {}
            for nm in self.names():
                if nm not in needed:
                    continue
                stem = f"{nm}-{at + 1}"
                on, j = stem, 2
                while on in self.out_names():
                    on, j = f"{stem}_{j}", j + 1
                self.outputs.append([on, self.next_channel(), 1.0])
                self.rec[on] = (nm, at)
                own[nm] = on
                made += 1
            for nm in self.names():
                ls = level["links"].get(nm, [])
                outs = []
                for to, w in plan[nm]:
                    for o in outs:
                        if o[1] == own[to]:
                            o[2] += w
                            break
                    else:
                        outs.append(["out", own[to], w])
                new = [tuple(o) for o in outs] + [l for l in ls if l[0] != "out"]
                if new:
                    level["links"][nm] = new
                else:
                    level["links"].pop(nm, None)
            msg += (f", with {made} output" + ("" if made == 1 else "s")
                    + " of its own")
        return (1, 0, msg)

    def raise_nodes(self, sel, direction, fine):
        """Each node's offset from the level's start steps to the next
        multiple of the step, as fill does. All or nothing."""
        if not sel:
            return (0, 0, "")
        unit = 0.01 if fine else 0.05
        k = self.cur
        base = self.levels[k]["base"]
        new = {}
        for nm in sel:
            q = (self.height(k, nm) - base) / unit
            qr = round(q)
            if abs(q - qr) < 1e-3:
                nxt = qr + direction
            else:
                nxt = math.ceil(q) if direction > 0 else math.floor(q)
            new[nm] = base + nxt * unit
        blocked = [nm for nm in sel if not self.fits(k, nm, new[nm])]
        if blocked:
            return (0, 1, ", ".join(blocked) + " would pass the level "
                    + ("above" if direction > 0 else "below"))
        for nm in sel:
            new[nm] = self.settle_height(k, nm, new[nm])
            self.set_height(k, nm, new[nm])
        offs = [new[nm] - base for nm in sel]
        lo, hi = f"{min(offs):+.3g}", f"{max(offs):+.3g}"
        return (1, 0, f"height {lo}" + ("" if lo == hi else f" to {hi}"))

    # ---- round 3A-7: node values ------------------------------------------

    def value(self, k, n, name):
        d = next(d for d in self.defs if d[0] == name)
        return self.levels[k]["values"].get((name, n), d[1])

    @staticmethod
    def parse_value_line(line):
        """'name' or 'name lo hi' -> (name, lo, hi), or an error string."""
        words = line.split()
        if not words:
            return "a value needs a name"
        if len(words) == 1:
            return (words[0], 0.0, 1.0)
        if len(words) != 3:
            return "type a name, or a name and its range: distance 0 10"
        try:
            lo, hi = float(words[1]), float(words[2])
        except ValueError:
            return "type a name, or a name and its range: distance 0 10"
        if not math.isfinite(lo) or not math.isfinite(hi):
            return "type a name, or a name and its range: distance 0 10"
        if not lo < hi:
            return "the low end must be below the high end"
        return (words[0], lo, hi)

    def describe(self, d):
        return f"{d[0]}, {fmt(d[2])} to {fmt(d[3])}"

    def new_value(self, line):
        """g, then a typed line: a value for every node on every level,
        each starting at the bottom of its range. It becomes current."""
        p = self.parse_value_line(line)
        if isinstance(p, str):
            return (0, 1, p)
        name, lo, hi = p
        if any(d[0] == name for d in self.defs):
            return (0, 1, f"a value named {name} already exists")
        self.defs.append([name, lo, lo, hi])
        self.cur_value = len(self.defs) - 1
        return (1, 0, "value " + self.describe(self.defs[-1]))

    def value_line(self):
        """What z opens the line with: the current value as typed."""
        if self.cur_value is None:
            return ""
        d = self.defs[self.cur_value]
        return f"{d[0]} {fmt(d[2])} {fmt(d[3])}"

    def edit_value(self, line):
        """z, then the line: the current value renamed and re-ranged; every
        number it holds, and its fallback, brought inside the range."""
        if self.cur_value is None:
            return (0, 1, "no values yet -- g makes one")
        p = self.parse_value_line(line)
        if isinstance(p, str):
            return (0, 1, p)
        name, lo, hi = p
        d = self.defs[self.cur_value]
        if name != d[0] and any(e[0] == name for e in self.defs):
            return (0, 1, f"a value named {name} already exists")
        if name == d[0] and lo == d[2] and hi == d[3]:
            return (0, 0, f"value {self.describe(d)}, unchanged")
        old = d[0]
        clamp = (lambda x: min(hi, max(lo, x)))
        d[0], d[1], d[2], d[3] = name, clamp(d[1]), lo, hi
        for lv in self.levels:
            lv["values"] = {((name if nm == old else nm), n):
                            (clamp(x) if nm == old else x)
                            for (nm, n), x in lv["values"].items()}
        return (1, 0, "value " + self.describe(d))

    def pick_value(self, direction):
        if not self.defs:
            return (0, 0, "no values yet -- g makes one")
        self.cur_value = (self.cur_value + direction) % len(self.defs)
        return (0, 0, "current value: " + self.describe(self.defs[self.cur_value]))

    def step_value(self, sel, direction, fine):
        """; and ': the selected nodes' current value, on the current level,
        by a twentieth of its range (a hundredth fine), landing on the next
        multiple as fill does, and held inside the range."""
        if self.cur_value is None:
            return (0, 1, "no values yet -- g makes one")
        if not sel:
            return (0, 0, "")
        d = self.defs[self.cur_value]
        name, lo, hi = d[0], d[2], d[3]
        unit = (hi - lo) / (100.0 if fine else 20.0)
        k = self.cur
        new = {}
        for n in sel:
            q = (self.value(k, n, name) - lo) / unit
            qr = round(q)
            if abs(q - qr) < 1e-3:
                nxt = qr + direction
            else:
                nxt = math.ceil(q) if direction > 0 else math.floor(q)
            x = lo + nxt * unit
            # The ends are exact: within a millionth of the range is the end
            # itself, so float and double agree on when the top is reached.
            eps = 1e-6 * (hi - lo)
            new[n] = hi if x >= hi - eps else lo if x <= lo + eps else x
        eps = 1e-6 * (hi - lo)
        moved = [n for n in sel if abs(new[n] - self.value(k, n, name)) > eps]
        if not moved:
            return (0, 0, f"already at the {'top' if direction > 0 else 'bottom'}"
                    f" of {name}'s range")
        for n in moved:
            self.levels[k]["values"][(name, n)] = new[n]
        vs = [new[n] for n in sel]
        a, b = fmt(min(vs)), fmt(max(vs))
        return (1, 0, f"{name} {a}" + ("" if a == b else f" to {b}"))

    def remove_value(self):
        if self.cur_value is None:
            return (0, 1, "no values yet -- g makes one")
        name = self.defs[self.cur_value][0]
        del self.defs[self.cur_value]
        for lv in self.levels:
            lv["values"] = {key: x for key, x in lv["values"].items()
                            if key[0] != name}
        self.cur_value = (None if not self.defs
                          else min(self.cur_value, len(self.defs) - 1))
        return (1, 0, f"removed value {name}")

    def values_at(self, weights, z):
        """Every value at the listening point, through the 3D weights;
        outside, each value's fallback."""
        share = self.level_share(weights, z)
        out = []
        for d in self.defs:
            if share is None:
                out.append((d[0], d[1]))
            else:
                out.append((d[0], sum(w * self.value(k, n, d[0])
                                      for k, n, w in share)))
        return out

    # ---- round 3A-6b: going to a level, moving a whole level -------------

    def go_level(self, k):
        """A click on a level's dot: that level becomes current."""
        if not 0 <= k < len(self.levels):
            return (0, 0, "")
        self.cur = k
        return (0, 0, f"level {k + 1} of {len(self.levels)}, at "
                f"{fmt(self.levels[k]['base'])}")

    def level_room(self, k):
        """How far level k can move, down and up, before a node or its start
        would pass a neighbour: it may go that far, and touch."""
        inf = float("inf")
        down = up = inf
        lv = self.levels
        if k > 0:
            down = min([lv[k]["base"] - lv[k - 1]["base"]]
                       + [self.height(k, n) - self.height(k - 1, n)
                          for n in self.names()])
        if k + 1 < len(lv):
            up = min([lv[k + 1]["base"] - lv[k]["base"]]
                     + [self.height(k + 1, n) - self.height(k, n)
                        for n in self.names()])
        return down, up

    def move_level(self, k, new_base):
        """The whole level: its start and every node, bends kept. It
        becomes current. All or nothing."""
        lv = self.levels[k]
        dz = new_base - lv["base"]
        if dz == 0:
            return (0, 0, "")
        where = "above" if dz > 0 else "below"
        bad = [n for n in self.names()
               if not self.fits(k, n, self.height(k, n) + dz)]
        nb = lv["base"] + dz
        bases_fit = ((k == 0 or nb >= self.levels[k - 1]["base"])
                     and (k + 1 >= len(self.levels)
                          or nb <= self.levels[k + 1]["base"]))
        if bad or not bases_fit:
            return (0, 1, f"level {k + 1} cannot start at {fmt(new_base)} -- "
                    + (", ".join(bad) + " would pass the level " + where
                       if bad else "it would pass the level " + where))
        moved = {n: self.settle_height(k, n, self.height(k, n) + dz)
                 for n in self.names()}
        lv["base"] = nb
        lv["heights"] = {}
        for n, h in moved.items():
            self.set_height(k, n, h)
        self.cur = k
        return (1, 0, f"level {k + 1} now starts at {fmt(new_base)}")

    def step_level(self, direction, fine):
        """i and k: the current level's start steps to the next multiple of
        0.05 (0.01 fine), as heights do, and every node with it."""
        unit = 0.01 if fine else 0.05
        q = self.levels[self.cur]["base"] / unit
        qr = round(q)
        if abs(q - qr) < 1e-3:
            nxt = qr + direction
        else:
            nxt = math.ceil(q) if direction > 0 else math.floor(q)
        return self.move_level(self.cur, nxt * unit)

    def level_drag_to(self, k, pixels, gap):
        """Where a dot dragged `pixels` down (negative: up) puts its level:
        a gap between dots is a quarter of the map, steps of 0.01. Since
        3B-2d it stops AT a neighbour, touching -- or a step short of it, if
        the touch would not land."""
        base = self.levels[k]["base"]
        nb = round((base - pixels / gap * 0.25) / 0.01) * 0.01
        down, up = self.level_room(k)
        if nb >= base + up:
            nb = base + up
            if not self.level_lands(k, nb):
                nb -= 0.01
        if nb <= base - down:
            nb = base - down
            if not self.level_lands(k, nb):
                nb += 0.01
        return nb

    def level_lands(self, k, nb):
        """Would level k, moved to start at nb, be allowed there?"""
        dz = nb - self.levels[k]["base"]
        if any(not self.fits(k, n, self.height(k, n) + dz)
               for n in self.names()):
            return False
        return ((k == 0 or nb >= self.levels[k - 1]["base"])
                and (k + 1 >= len(self.levels)
                     or nb <= self.levels[k + 1]["base"]))

    # ---- round 3A-6c: heights matched to the first node, or flattened ----

    def match_heights(self, sel, ordered):
        """m: the selected nodes take the height, on the current level, of
        the one selected FIRST. A box has no first. All or nothing."""
        if len(sel) < 2:
            return (0, 1, "select the node to match first, then the others")
        if not ordered:
            return (0, 1, "a box has no first node -- click the one to "
                    "match first, then the others")
        k, first = self.cur, sel[0]
        h0 = self.height(k, first)
        others = sel[1:]
        bad = [n for n in others if not self.fits(k, n, h0)]
        if bad:
            return (0, 1, ", ".join(bad) + " cannot be at " + first
                    + "'s height -- it would pass a level next to it")
        moved = [n for n in others if self.height(k, n) != h0]
        if not moved:
            return (0, 0, f"already at the height of {first}")
        for n in moved:
            self.set_height(k, n, self.settle_height(k, n, h0))
        off = f"{h0 - self.levels[k]['base']:+.3g}"
        return (1, 0, f"{len(moved)} {'node' if len(moved) == 1 else 'nodes'} to the height of "
                f"{first} ({off})")

    def flatten_heights(self, sel):
        """M: the selected nodes back to the current level's start."""
        if not sel:
            return (0, 0, "")
        k = self.cur
        base = self.levels[k]["base"]
        bad = [n for n in sel if not self.fits(k, n, base)]
        if bad:
            return (0, 1, ", ".join(bad) + " cannot go back to the level's "
                    "start -- it would pass a level next to it")
        moved = [n for n in sel if self.height(k, n) != base]
        if not moved:
            return (0, 0, "already at the level's start")
        for n in moved:
            self.set_height(k, n, self.settle_height(k, n, base))
        return (1, 0, f"{len(moved)} {'node' if len(moved) == 1 else 'nodes'} back to the "
                "level's start")

    def remove_level(self):
        n = len(self.levels)
        if n == 1:
            return (0, 1, "a map has at least one level")
        gone = self.cur
        used = {l[1] for ls in self.levels[gone]["links"].values()
                for l in ls if l[0] == "out"}
        # 3B-6g2: and the outputs its copies own, fed or not -- named
        # nm for level 1, nm-<level> for the others
        for o in self.outputs:
            if self.owner_level(o[0]) == gone:
                used.add(o[0])
        del self.levels[gone]
        # what that level owned keeps its node, with no level; above it, down
        self.rec = {o: (nd, None if lv == gone
                        else lv - 1 if lv is not None and lv > gone else lv)
                    for o, (nd, lv) in self.rec.items()}
        self.cur = max(0, gone - 1)
        # The outputs only that level used go with it (3A-6d), unless a node
        # on another level or an after-fed derived output still uses them.
        og = 0
        for out in [o[0] for o in self.outputs if o[0] in used]:
            if not self.in_use(out) and not any(
                    self.kind(d) == "after" and ">" + out in d[2]
                    for d in self.derived):
                self.remove_output(out)
                og += 1
        return (1, 0, f"removed level {gone + 1}"
                + (f" and {og} output" + ("" if og == 1 else "s") if og else "")
                + f"; now on level {self.cur + 1} of {n - 1}")

    # ---- round 3A-6: listening in three dimensions ------------------------
    #
    # Given the floor plan's weights at a point, as the CONTRIB records give
    # them, and a height z. Restated from the plan, not from Levels.

    def heights_at(self, weights):
        return [sum(w * self.height(k, n) for n, w in weights)
                for k in range(len(self.levels))]

    def where(self, weights, z):
        """(inside, below, t), as Levels::evaluate decides them."""
        n = len(self.levels)
        if n == 1:
            return True, 0, 0.0
        h = self.heights_at(weights)
        if z < h[0] - 1e-6 or z > h[-1] + 1e-6:
            return False, 0, 0.0
        k = 0
        while k + 2 < n and h[k + 1] <= z:
            k += 1
        # 3B-2d: at a pinch -- no gap in the cell, or z on its lower level
        # with the level below at the same height -- shared, t = 0.5
        if not h[k + 1] - h[k] > 0.0:
            return True, k, 0.5
        if k > 0 and not z > h[k] and not h[k] > h[k - 1]:
            return True, k - 1, 0.5
        t = min(1.0, max(0.0, (z - h[k]) / (h[k + 1] - h[k])))
        return True, k, t

    def level_share(self, weights, z):
        """[(level, node, weight)], the 3D weights."""
        inside, k, t = self.where(weights, z)
        if not inside:
            return None
        if len(self.levels) == 1:
            return [(0, nm, w) for nm, w in weights]
        out = []
        for nm, w in weights:
            if t < 1.0:
                out.append((k, nm, w * (1 - t)))
            if t > 0.0:
                out.append((k + 1, nm, w * t))
        return out

    def hear(self, sel, weights, z):
        """What the chart is handed at (weights, z): routed by channel
        before trim, silence, and the selection's part by channel."""
        used = [o[1] for o in self.outputs] + [d[1] for d in self.derived]
        size = (max(used) + 1) if used else 0
        routed, mine = [0.0] * size, [0.0] * size
        share = self.level_share(weights, z)
        if share is None:
            return False, routed, 0.0, (mine if sel else None)
        chan = {o[0]: o[1] for o in self.outputs}
        trim = {o[0]: o[2] for o in self.outputs}
        to_out = {o[0]: 0.0 for o in self.outputs}
        silence = 0.0
        for k, nm, w in share:
            ls = self.levels[k]["links"].get(nm, [])
            total = sum(l[2] for l in ls)
            if total <= 0:
                silence += w          # a null node is silent whole
                continue
            for l in ls:
                part = w * l[2] / total
                if l[0] == "out":
                    to_out[l[1]] += part
                    if nm in sel:
                        mine[chan[l[1]]] += part
                else:
                    silence += part
        for o, v in to_out.items():
            routed[chan[o]] = v
        floor = dict(weights)
        for d in self.derived:
            if self.kind(d) == "after":
                routed[d[1]] = sum(to_out[s[1:]] * trim[s[1:]] for s in d[2])
            else:
                routed[d[1]] = sum(floor.get(s, 0.0) for s in d[2])
        return True, routed, silence, (mine if sel else None)

    def dots(self, weights, z, top, bottom, listening):
        """The column of dots: one per level, top level at the top, evenly
        spaced; and the listening mark, between the dots it lies between,
        or half a space past an end dot when outside."""
        n = len(self.levels)
        if n == 1:
            return None
        gap = (bottom - top) / (n - 1)
        ys = [bottom - k * gap for k in range(n)]
        if not listening:
            return ys, None, False
        inside, k, t = self.where(weights, z)
        if inside:
            return ys, ys[k] + t * (ys[k + 1] - ys[k]), False
        above = z > self.heights_at(weights)[-1]
        return ys, (ys[-1] - gap / 2) if above else (ys[0] + gap / 2), True

    def toggle_auto(self):
        self.auto = not self.auto
        return (0, 0, "auto-output on: each new node gets its own output"
                if self.auto else "auto-output off: new nodes start unbound")

    def example(self):
        self.new_empty()
        for nm, p in [("O", (0.30, 0.50)), ("front", (0.30, 0.80)),
                      ("right", (0.50, 0.50)), ("rear", (0.30, 0.20)),
                      ("left", (0.10, 0.50)), ("A", (0.65, 0.35)),
                      ("B", (0.90, 0.35)), ("C", (0.90, 0.65)),
                      ("D", (0.65, 0.65))]:
            self.nodes.append([nm, p])
        self.regions = [("O", "front", "right"), ("O", "right", "rear"),
                        ("O", "rear", "left"), ("O", "left", "front"),
                        ("A", "B", "C", "D")]
        for i, nm in enumerate(["front", "left", "right", "rear"]):
            self.outputs.append([nm, i, 1.0])
            self.rec[nm] = (nm, 0)
        for n in ["front", "left", "right", "rear"]:
            self.bind_one(n, n)
        for o in ["front", "left", "right", "rear"]:
            self.bind_one("O", o)
        self.bind_one("B", "right")
        self.silence_one("B", 1.0)
        self.bind_one("C", "left")
        self.bind_one("C", "right")
        self.bind_one("D", "rear")
        self.silence_one("D", 1.0 / 3.0)
        self.derived = [["sub", 4, ["front", "O"]]]
        self.select_only("front")

    def room(self):
        """A room on three levels (3B-1): four corners on the floor, the
        middle and the top, each level's on outputs of its own."""
        self.new_empty()
        for nm, p in [("FL", (0.20, 0.80)), ("FR", (0.80, 0.80)),
                      ("RL", (0.20, 0.20)), ("RR", (0.80, 0.20))]:
            self.nodes.append([nm, p])
        self.regions = [("RL", "RR", "FR", "FL")]
        for i, nm in enumerate(["FL", "FR", "RL", "RR"]):
            self.outputs.append([nm, i, 1.0])
            self.rec[nm] = (nm, 0)
            self.bind_one(nm, nm)
        was = self.auto
        self.auto = True
        self.new_level(True)
        self.new_level(True)
        self.auto = was
        self.go_level(0)
        self.select_only("FL")

    # ---- round 3B-2b: where each output sits ------------------------------
    def output_places(self):
        """[(name, level, levels, placed, x, y, z)] in output order: the
        levels feeding each output, counted over every level's links, and
        its owner node's place and height on the lowest of them."""
        out = []
        for o in self.outputs:
            on = [k for k, lv in enumerate(self.levels)
                  if any(l[0] == "out" and l[1] == o[0]
                         for ls in lv["links"].values() for l in ls)]
            level = on[0] if on else -1
            owner = self.owner(o[0])
            if owner is None:
                out.append((o[0], level, len(on), False, 0.0, 0.0, 0.0))
            else:
                x, y = self.place_of(max(level, 0), owner)
                out.append((o[0], level, len(on), True, x, y,
                            self.height(max(level, 0), owner)))
        return out

    def own_output_here(self, name):
        """The node's own output on the current level, or None: the first
        it feeds here that is its own."""
        on = self.own_output_on(name, self.cur)
        if on is not None and any(
                l[0] == "out" and l[1] == on
                for l in self.levels[self.cur]["links"].get(name, [])):
            return on
        return None

    def octahedron(self):
        """The octahedron (3B-2d): a diamond rim and its centre on two levels
        that touch at the rim. Built here from the finished shape, not by
        the C++'s steps: the bottom starts at -0.5, the top at 0.5, C at the
        starts, the rim bent to 0 on both."""
        self.new_empty()
        for nm, p in [("N", (0.50, 0.80)), ("E", (0.80, 0.50)),
                      ("S", (0.50, 0.20)), ("W", (0.20, 0.50)),
                      ("C", (0.50, 0.50))]:
            self.nodes.append([nm, p])
        self.regions = [("C", "N", "E"), ("C", "E", "S"), ("C", "S", "W"),
                        ("C", "W", "N")]
        names = ["N", "E", "S", "W", "C"]
        for i, nm in enumerate(names):
            self.outputs.append([nm, i, 1.0])
            self.rec[nm] = (nm, 0)
        for i, nm in enumerate(names):
            self.outputs.append([nm + "-2", 5 + i, 1.0])
            self.rec[nm + "-2"] = (nm, 1)
        rim = {nm: 0.0 for nm in names[:4]}
        self.levels = [
            dict(base=-0.5, heights=dict(rim), values={},
                 links={nm: [("out", nm, 1.0)] for nm in names}),
            dict(base=0.5, heights=dict(rim), values={},
                 links={nm: [("out", nm + "-2", 1.0)] for nm in names})]
        self.cur = 0
        self.select_only("N")

    # ---- files -----------------------------------------------------------
    # A pair on "disk" is a snapshot of the map and, depending on the case, of
    # its outputs. The kernel's own suites pin the file FORMATS; this only has
    # to know what a correct round trip must restore.
    def snapshot(self, flat=False):
        """flat: as a file written the 2D way -- the floor plan, and the
        current level's bindings -- by an earlier editor or a test."""
        import copy
        levels = self.levels
        defs = self.defs
        if flat:
            levels = [dict(base=0.0, heights={}, links=self.links, values={})]
            defs = []
        return copy.deepcopy((self.nodes, self.regions, self.outputs,
                              levels, self.derived, defs))

    def restore(self, snap, with_outputs):
        import copy
        n, r, o, lv, d, defs = copy.deepcopy(snap)
        self.nodes, self.regions = n, r
        self.levels, self.cur = lv, 0
        self.defs = defs
        self.cur_value = 0 if defs else None
        if with_outputs:
            self.outputs, self.derived = o, d
        else:
            self.outputs, self.derived = [], []
            for level in self.levels:
                level["links"] = {}
        self.rec = {}
        if with_outputs:   # a file records no owner: worked out from names
            for o in self.outputs:
                self.rec[o[0]] = self.derive_owner(o[0])
        self.select_only(None)
        self.settle()

    def link_lines(self, sel):
        names = self.names()
        lines = []
        for n in names:
            ls = self.links.get(n, [])
            total = sum(l[2] for l in ls)
            for l in ls:
                # To the node the output belongs to: on a level past the
                # first, B's output is B-2 (3A-9).
                to = self.owner(l[1]) if l[0] == "out" else None
                if to is None or to == n:
                    continue
                if n not in sel and to not in sel:
                    continue
                lines.append([n, to, l[2] / total if total > 0 else 0.0,
                              n in sel, 0])
        for a in lines:
            if any(b[0] == a[1] and b[1] == a[0] for b in lines):
                a[4] = 1 if names.index(a[0]) < names.index(a[1]) else -1
        for a in lines:
            a.append(a[4] if a[4] else self.arc_side(a[0], a[1]))
        return lines

    # ---- arcs, restated: distance by DENSE POINT SAMPLING, where the C++
    # measures to sixteen straight pieces. Agreement means the side chosen
    # does not hang on how the arc is measured.
    def canon(self, a, b):
        names = self.names()
        return (a, b) if names.index(a) < names.index(b) else (b, a)

    @staticmethod
    def arc(p, q, side, t):
        cx = (p[0] + q[0]) / 2 - (q[1] - p[1]) * 0.25 * side
        cy = (p[1] + q[1]) / 2 + (q[0] - p[0]) * 0.25 * side
        u = 1 - t
        return (u * u * p[0] + 2 * u * t * cx + t * t * q[0],
                u * u * p[1] + 2 * u * t * cy + t * t * q[1])

    def arc_side(self, a, b):
        lo, hi = self.canon(a, b)
        p, q = self.pos(lo), self.pos(hi)
        clear = {}
        for side in (+1, -1):
            pts = [self.arc(p, q, side, k / 400) for k in range(401)]
            clear[side] = min((min(math.dist(x, s) for s in pts)
                               for n, x in self.nodes if n not in (a, b)),
                              default=1e9)
        return -1 if clear[-1] > clear[+1] + 1e-4 else +1

    def link_point(self, a, b, bend, t):
        lo, hi = self.canon(a, b)
        return self.arc(self.pos(lo), self.pos(hi), bend,
                        t if lo == a else 1 - t)

    def contributions(self, sel, weights):
        used = [o[1] for o in self.outputs] + [d[1] for d in self.derived]
        out = [0.0] * ((max(used) + 1) if used else 0)
        chan = {o[0]: o[1] for o in self.outputs}
        for n, w in weights:
            if n not in sel:
                continue
            ls = self.links.get(n, [])
            total = sum(l[2] for l in ls)
            if total <= 0:
                continue
            for l in ls:
                if l[0] == "out":
                    out[chan[l[1]]] += w * l[2] / total
        return out

    def taps(self, sel):
        return [d[0] for d in self.derived if any(s in sel for s in d[2])]

    def fill_marks(self, sel):
        marks = []
        for n in sel:
            f = self.fraction(n)
            for l in self.links.get(n, []):
                if l[0] == "out":
                    marks.append((l[1], n, f))
        return marks

    # ---- the keys --------------------------------------------------------
    def bind_preview(self, sel):
        """What b would do, found by DOING it on a copy and describing the
        difference. The C++ predicts without doing; agreement checks the
        prediction."""
        import copy
        if not self.out_sel or not sel:
            return False, "bind or unbind selected"
        trial = copy.deepcopy(self)
        before = {n: self.output_count(n) for n in sel}
        res = trial.bind(sel)
        unbind = res[2].startswith("unbound")
        changed = [n for n in sel
                   if sorted(self.links.get(n, [])) != sorted(trial.links.get(n, []))]
        silenced = [n for n in sel if before[n] > 0 and trial.output_count(n) == 0]
        t = (("unbind " if unbind else "bind ") + str(len(changed))
             + (" from " if unbind else " to ") + ", ".join(self.out_sel))
        if silenced:
            who = silenced[0] if len(silenced) == 1 else f"{len(silenced)} nodes"
            t += f" -- {who} " + ("goes silent" if len(silenced) == 1
                                   else "go silent")
        return True, t

    def keymap(self, sel, can_undo, can_redo, drag, aud, grid):
        """[(id, available)], in panel order, and b's action. The rules,
        restated from the plan: while dragging only free-hand and the window
        keys; while auditioning only the mouse editing actions dim."""
        nodes, outs, picked = len(self.nodes), len(self.outputs), len(self.out_sel)
        mouse = not aud and not drag
        any_out = any(self.output_count(n) > 0 for n in sel)
        any_bound = any(self.links.get(n) for n in sel)
        region_sel = any(all(n in sel for n in r) for r in self.regions)
        grid_on = grid != "free"
        possible, preview = self.bind_preview(sel)
        nd = not drag
        rules = [
            ("place", mouse), ("box", mouse and nodes > 0),
            ("toggle", mouse and nodes > 0), ("all", nd and nodes > 0),
            ("none", nd and bool(sel)),
            # 3B-6a-1: one node, or with none selected the picked fader
            ("rename", nd and (len(sel) == 1
                               or (not sel and self.current is not None))),
            ("move", mouse and nodes > 0), ("freehand", drag and grid_on),
            ("join", nd and len(sel) >= 3),
            ("joincells", nd and grid_on and len(sel) >= 3),
            ("unjoin", nd and region_sel),
            ("remove", nd and bool(sel)),
            ("gridkind", nd), ("rotate", nd and grid_on),
            ("spacing", nd and grid_on), ("spokes", nd and grid == "polar"),
            ("deadzone", nd and grid_on), ("layoutsize", nd and grid_on),
            ("layout", nd and grid_on), ("layoutnodes", nd and grid_on),
            ("newoutput", nd), ("pickoutput", nd and outs > 0),
            ("addoutput", nd and outs >= 2), ("nextoutput", nd and outs >= 2),
            ("bind", nd and possible), ("bindall", nd and outs > 0 and bool(sel)),
            ("fill", nd and any_out), ("clear", nd and bool(sel)),
            ("silence", nd and bool(any_bound)),
            ("derivedafter", nd and picked > 0),
            ("derived", nd and bool(sel)), ("trim", nd and picked > 0),
            ("channel", nd and picked == 1),
            ("removeoutput", nd and picked == 1), ("autooutput", nd),
            # round 3A-6: while auditioning, up and down move the listening
            # point, so they work with one level too
            ("levelswitch", nd and (aud or len(self.levels) > 1)),
            ("newlevel", nd), ("raise", nd and bool(sel)),
            ("movelevel", nd and len(self.levels) > 1),
            ("match", nd and bool(sel)),
            # round 3B-5d
            ("thislevel", nd), ("shape", nd and len(sel) >= 2),
            ("unshape", nd and any(self.off(self.cur, n) != (0.0, 0.0)
                                   for n in sel)),
            ("removelevel", nd and len(self.levels) > 1),
            # 3B-6a-2: T when some automatic name does not match its level
            ("renumber", nd and bool(self.level_renames())),
            ("view3d", True),
            # round 3A-7
            ("newvalue", nd), ("pickvalue", nd and bool(self.defs)),
            ("stepvalue", nd and bool(self.defs) and bool(sel)),
            ("editvalue", nd and bool(self.defs)),
            ("removevalue", nd and bool(self.defs)),
            ("audition", nd), ("lock", nd), ("second", nd),
            ("undo", nd and can_undo), ("redo", nd and can_redo),
            ("save", nd), ("saveas", nd), ("open", nd),
            ("userig", nd), ("saverig", nd and outs > 0), ("empty", nd),
            ("example", nd), ("octahedron", nd), ("fullscreen", True), ("textsize", True),
            ("keysheet", True),
        ]
        return rules, preview

    # ---- the fader layout ----------------------------------------------
    def chart(self, x0, top, w, h, cw=8.0, lh=13.0):
        """Fader geometry, restated from the rules. Every used channel and
        silence get a full bar; an unused channel a 4-pixel sliver; a gap
        before each item, after the last, and once more before silence; a
        column 16 characters wide kept at the right for the total. Gaps are
        8 until a bar would be narrower than 32, then a quarter of a bar."""
        if not self.outputs and not self.derived:
            return {"empty": True}
        owner = {}
        for o in self.outputs:
            owner[o[1]] = ("output", o[0], o[0])
        for d in self.derived:
            owner.setdefault(d[1], ("derived", d[0], None))
        channels = max(owner) + 1
        kinds = [owner.get(ch, ("unused", "", None)) for ch in range(channels)]
        room = w - 16 * cw
        full = 1 + sum(k[0] != "unused" for k in kinds)
        thin = channels - (full - 1)
        ngaps = full + thin + 2
        bw, gap = (room - 4 * thin - 8 * ngaps) / full, 8.0
        if bw < 32:
            bw = (room - 4 * thin) / (full + ngaps / 4)
            gap = max(1.0, bw / 4)
        bw = min(46.0, max(2.0, bw))
        room_for_label = bw + gap - 1
        x, bars = x0 + gap, []
        for ch, (kind, name, out) in enumerate(kinds):
            width = min(4.0, bw) if kind == "unused" else bw
            bars.append(dict(ch=ch, kind=kind, x=x, w=width, name=name,
                             out=out, label="", sub=""))
            x += width + gap
        sx = x + gap
        # Labels for the whole row: names on all, else numbers on all, else
        # a ruler -- the smallest step whose marks each fit before the next.
        used = [b for b in bars if b["kind"] != "unused"]
        fit = lambda t, room=room_for_label: len(t) * cw <= room
        all_names = all(fit(b["name"]) for b in used)
        all_numbers = all(fit(str(b["ch"])) for b in used)
        step = 0
        if all_names or all_numbers:
            for b in used:
                if all_names:
                    b["label"] = b["name"]
                    b["sub"] = str(b["ch"]) if all_numbers else ""
                else:
                    b["label"] = str(b["ch"])
        else:
            for k in (2, 5, 10, 20, 50, 100, 200, 500, 1000):
                marks = [i for i, b in enumerate(bars) if b["ch"] % k == 0]
                def mark_room(i):
                    end = bars[i + k]["x"] if i + k < len(bars) else sx
                    return end - bars[i]["x"] - 1
                if all(fit(str(bars[i]["ch"]), mark_room(i)) for i in marks):
                    step = k
                    for i in marks:
                        bars[i]["label"] = str(bars[i]["ch"])
                    break
        sl = next((o for o in ("silent", "sil")
                   if len(o) * cw <= room_for_label), "")
        lay = dict(empty=False, bw=bw, gap=gap, sx=sx, sl=sl, step=step,
                   tx=x0 + room + 8, bars=bars, top=top, h=h, x0=x0, w=w,
                   cw=cw, base=top + h - (2 * lh + 4))
        # The point of the reserved column: whatever the outputs, the bars
        # end before it and the total ends inside the chart. Asserted here,
        # so a layout that broke it would not even generate its vectors.
        if bw > 2.0:
            assert sx + bw <= x0 + room + 1e-3, ("bars overrun", sx + bw)
        assert lay["tx"] + 16 * cw - 8 <= x0 + w + 1e-3
        return lay

    @staticmethod
    def hover(lay, x, y):
        if lay["empty"] or not (lay["top"] <= y <= lay["top"] + lay["h"]):
            return "none"
        half = lay["gap"] / 2
        for b in lay["bars"]:
            if b["x"] - half <= x <= b["x"] + b["w"] + half:
                return f"bar:{b['ch']}"
        if lay["sx"] - half <= x <= lay["sx"] + lay["bw"] + half:
            return "silence"
        return "none"

    def output_at(self, lay, x, y):
        h = self.hover(lay, x, y)
        if not h.startswith("bar:"):
            return None
        b = lay["bars"][int(h[4:])]
        return b["out"] if b["kind"] == "output" else None

    # ---- the state, canonically ----------------------------------------
    # ---- round 3B-6a-1: names (restated from the plan) ---------------------
    FORBIDDEN = " #*,/?[]{}"
    WARNING = "update rigs and OSC: "

    @staticmethod
    def level_ending(name):
        m = re.search(r"-\d+(?:_\d+)?$", name)
        return m.group(0) if m else None

    def name_fault(self, name, automatic=None):
        if not name:
            return "a name cannot be empty"
        if any(c in self.FORBIDDEN for c in name):
            return "a name cannot hold a space or any of # * , / ? [ ] { }"
        if automatic is not None and name == automatic:
            return None
        e = self.level_ending(name)
        if e:
            return f"a name ending in {e} means a level"
        return None

    def name_clash(self, name, owner, following):
        """Why an output cannot take this name, or None."""
        if any(o[0] == name and o[0] not in following for o in self.outputs):
            return f"a fader named {name} already exists"
        if any(d[0] == name for d in self.derived):
            return f"a derived output named {name} already exists"
        if name in self.names() and name != owner:
            return (f"{name} is another node's name -- a fader can only "
                    f"share its own node's")
        return None

    def final_names_ok(self, renames):
        final = {o[0]: o[0] for o in self.outputs}
        for old, new in renames:
            final[old] = new
        vals = list(final.values())
        if len(set(vals)) != len(vals):
            return False
        return not any(new == d[0] for _old, new in renames
                       for d in self.derived)

    def apply_output_renames(self, ren):
        """{old: new}, all at once (so names may swap), on every level: the
        outputs, their owners, their links, the derived outputs' sources, the
        picked and selected outputs. Ids, channels, trims and owners stay."""
        def f(n):
            return ren.get(n, n)
        self.outputs = [[f(o[0])] + list(o[1:]) for o in self.outputs]
        self.rec = {f(o): v for o, v in self.rec.items()}
        for lv in self.levels:
            lv["links"] = {n: [(l[0], f(l[1]) if l[0] == "out" else l[1])
                               + tuple(l[2:]) for l in ls]
                           for n, ls in lv["links"].items()}
        self.derived = [[d[0], d[1],
                         [(">" + f(s[1:])) if s.startswith(">") else s
                          for s in d[2]]] + list(d[3:]) for d in self.derived]
        if self.current is not None:
            self.current = f(self.current)
        self.out_sel = [f(o) for o in self.out_sel]

    def rename_node_everywhere(self, old, new):
        def f(n):
            return new if n == old else n
        self.nodes = [[f(n), p] for n, p in self.nodes]
        self.regions = [tuple(f(n) for n in r) for r in self.regions]
        for lv in self.levels:
            lv["heights"] = {f(n): h for n, h in lv["heights"].items()}
            if "places" in lv:
                lv["places"] = {f(n): d for n, d in lv["places"].items()}
            lv["links"] = {f(n): ls for n, ls in lv["links"].items()}
            lv["values"] = {(v, f(n)): x for (v, n), x in lv["values"].items()}
        self.rec = {o: (f(nd) if nd is not None else None, lv)
                    for o, (nd, lv) in self.rec.items()}
        self.derived = [[d[0], d[1], [s if s.startswith(">") else f(s)
                                       for s in d[2]]] + list(d[3:])
                        for d in self.derived]

    def rename_node(self, old, new, use):
        if old not in self.names():
            return (0, 1, "no such node to rename")
        if new == old:
            return (0, 0, f"{old} keeps its name")
        why = self.name_fault(new)
        if why:
            return (0, 1, why)
        if new in self.names():
            return (0, 1, f"a node named {new} already exists")
        if any(o[0] == new and self.owner(o[0]) != old for o in self.outputs):
            return (0, 1, f"a fader named {new} is not this node's")
        renames, following = [], []
        for o in self.outputs:
            if self.owner(o[0]) != old or not self.owns(old, o[0]):
                continue
            renames.append((o[0], new + o[0][len(old):]))
            following.append(o[0])
        for _o, nm in renames:
            why = self.name_clash(nm, old, following)
            if why:
                return (0, 1, why)
        if not self.final_names_ok(renames):
            return (0, 1, "the faders cannot take those names")
        self.rename_node_everywhere(old, new)
        self.apply_output_renames(dict(renames))
        msg = f"{old} is now {new}"
        if renames:
            msg += (f", and {len(renames)} fader"
                    + ("" if len(renames) == 1 else "s") + " with it")
            if use:
                msg = self.WARNING + msg
        return (1, 0, msg)

    def rename_output(self, old, new, use):
        if old not in self.out_names():
            return (0, 1, "no fader to rename")
        if new == old:
            return (0, 0, f"fader {old} keeps its name")
        nd, lv = self.rec.get(old, (None, None))
        auto = None
        if nd is not None and lv is not None:
            auto = self.level_output(nd, lv)
        why = self.name_fault(new, auto)
        if why:
            return (0, 1, why)
        why = self.name_clash(new, nd, [old])
        if why:
            return (0, 1, why)
        if not self.final_names_ok([(old, new)]):
            return (0, 1, "could not rename fader " + old)
        self.apply_output_renames({old: new})
        msg = f"fader {old} is now {new}"
        return (1, 0, (self.WARNING + msg) if use else msg)

    # ---- round 3B-6a-2: level numbers in names -----------------------------

    @staticmethod
    def level_choice(who, k, i):
        """The i-th name node `who` may take on level k (0-based), best
        first: its automatic name, then that with _2, _3 ...; on level 1 the
        node's name, then -1, -1_2, -1_3 ..."""
        if k == 0:
            return who if i == 0 else (f"{who}-1" if i == 1 else f"{who}-1_{i}")
        a = f"{who}-{k + 1}"
        return a if i == 0 else f"{a}_{i + 1}"

    def level_renames(self):
        """{output: new name} for the names that must change so the numbers
        match the levels. Considered: an output recorded with a node AND a
        level, named for that node. Of two on one node and level, the one
        own_output_on chooses (else the first) has the plain name, the rest
        the next choices in output order. A name held by what is not being
        renamed -- an output not considered, a derived output, another node --
        is skipped. Names being renamed hold nothing, so they may swap."""
        cons = []
        for o in self.outputs:
            nd, lv = self.rec.get(o[0], (None, None))
            if nd is None or lv is None or lv >= len(self.levels):
                continue
            if self.owns(nd, o[0]):
                cons.append(o[0])
        taken = ({o[0] for o in self.outputs if o[0] not in cons}
                 | {d[0] for d in self.derived})
        nodes = set(self.names())
        groups = []
        for o in cons:
            if self.rec[o] not in groups:
                groups.append(self.rec[o])
        ren = {}
        for nd, lv in groups:
            members = [o for o in cons if self.rec[o] == (nd, lv)]
            pick = self.own_output_on(nd, lv)
            if pick in members:
                members.remove(pick)
                members.insert(0, pick)
            for j, out in enumerate(members):
                i = j
                while True:
                    c = self.level_choice(nd, lv, i)
                    if c not in taken and (c not in nodes or c == nd):
                        break
                    i += 1
                taken.add(c)
                if c != out:
                    ren[out] = c
        return ren

    def renumber(self, use):
        ren = self.level_renames()
        if not ren:
            return (0, 0, "names already match their levels")
        self.apply_output_renames(ren)
        msg = ("1 name now matches its level" if len(ren) == 1
               else f"{len(ren)} names now match their levels")
        return (1, 0, (self.WARNING + msg) if use else msg)

    def settle_names(self, res, use, existing):
        """After a level went in or out: private names follow the levels in
        the same step; relied-on names are kept, and the message says so."""
        if not res[0]:
            return res
        ren = self.level_renames()
        if not ren:
            return res
        if use:
            return (res[0], res[1], "names kept, T renumbers: " + res[2])
        if not self.auto:
            return res
        self.apply_output_renames(ren)
        if any(o in existing for o in ren):
            return (res[0], res[1], res[2] + ", names renumbered")
        return res

    def new_level_named(self, above, use):
        existing = set(self.out_names())
        return self.settle_names(self.new_level(above), use, existing)

    def remove_level_named(self, use):
        res = self.remove_level()
        return self.settle_names(res, use, set(self.out_names()))

    def dump(self):
        parts = ["N " + " ".join(f"{n}@{fmt(p[0])},{fmt(p[1])}"
                                 for n, p in self.nodes),
                 "R " + " ".join(",".join(r) for r in self.regions),
                 "O " + " ".join(f"{o[0]}:{o[1]}:{fmt(o[2])}"
                                 for o in self.outputs),
                 "L " + " ".join(
                     f"{n}>{l[1] if l[0] == 'out' else '~'}:{fmt(l[2])}"
                     for n in self.names() for l in self.links.get(n, [])),
                 "D " + " ".join(f"{d[0]}:{d[1]}:{','.join(d[2])}"
                                 for d in self.derived),
                 "C " + (self.current or "-"),
                 "S " + (",".join(self.out_sel) or "-"),
                 "A " + ("1" if self.auto else "0")]
        if self.this_only:
            parts.append("T 1")
        if self.defs:
            # Round 3A-7: the values -- the current one, each name and range
            # and fallback -- and on each level the numbers that differ from
            # the fallback.
            parts.append(f"U {'-' if self.cur_value is None else self.cur_value}"
                         + "".join(f" {d[0]}:{fmt(d[2])}:{fmt(d[3])}:{fmt(d[1])}"
                                   for d in self.defs))
            for k in range(len(self.levels)):
                parts.append(f"X{k}" + "".join(
                    f" {d[0]}/{n}={fmt(self.value(k, n, d[0]))}"
                    for d in self.defs for n in self.names()
                    if self.value(k, n, d[0]) != d[1]))
        if self.three_d():
            # Round 3A-6: the current level, then every level bottom first:
            # its starting height, its bent nodes' heights, its bindings.
            parts.append(f"V {self.cur}")
            for k, lv in enumerate(self.levels):
                parts.append(
                    f"Z{k} {fmt(lv['base'])}"
                    + "".join(f" {n}={fmt(lv['heights'][n])}"
                              for n in self.names() if n in lv["heights"])
                    + "".join(f" {n}+{fmt(self.off(k, n)[0])},"
                              f"{fmt(self.off(k, n)[1])}"
                              for n in self.names()
                              if self.off(k, n) != (0.0, 0.0))
                    + " K" + "".join(
                        f" {n}>{l[1] if l[0] == 'out' else '~'}:{fmt(l[2])}"
                        for n in self.names() for l in lv["links"].get(n, [])))
        return " | ".join(parts)


# ---------------------------------------------------------------------------
# scripts
# ---------------------------------------------------------------------------

S = 0.05
TOUCH = 1e-6        # 3B-2d: Levels::kTouch


# 3B-6c-2b: the operations that go through the overlap guard (Model::guarded)
OVERLAP_GUARDED = ("join", "joincells", "layout", "layoutnodes", "move",
                   "shape", "unshape")

LABELS = {"place": "place", "join": "join", "unjoin": "unjoin",
          "remove": "delete", "newoutput": "new output",
          "derived": "derived output", "bind": "binding",
          "bindall": "bind to every output", "fill": "fill",
          "clear": "back to own output", "silence": "silence", "trim": "trim",
          "channel": "speaker",
          "removeoutput": "remove output", "example": "example map",
          "room": "room example", "octahedron": "octahedron example",
          "empty": "new map", "move": "move", "openpair": "open",
          "derivedafter": "derived output", "userig": "use rig",
          "newlevel": "new level", "raise": "height",
          "removelevel": "remove level", "movelevel": "move level",
          "newlevelnamed": "new level", "removelevelnamed": "remove level",
          "renumber": "number the names", "renamenode": "rename",
          "renameoutput": "rename",
          "steplevel": "move level", "match": "height",
          "flatten": "height", "newvalue": "new value", "editvalue": "value",
          "layout": "lay out", "layoutnodes": "lay out the nodes",
          "joincells": "join the grid cells",
          "stepvalue": "value", "removevalue": "remove value",
          "shape": "shape", "unshape": "back over the column"}


@dataclass
class LPoint:
    x: float = 0.5
    y: float = 0.5
    z: float = 0.0
    free: bool = False


@dataclass
class Listening:
    """3B-6e, restated: one or two listening points, which is chosen, and
    what the faders follow. A point whose height is not free sits on the
    current level; a free one keeps the height it was glided to."""
    pts: list = field(default_factory=lambda: [LPoint()])
    chosen: int = 0

    def state(self):
        s = f"count {len(self.pts)} chosen {self.chosen}"
        for i, p in enumerate(self.pts):
            s += f" p{i} {fmt(p.x)} {fmt(p.y)} {fmt(p.z)} {int(p.free)}"
        c = self.pts[self.chosen]
        return s + f" follow {fmt(c.x)} {fmt(c.y)} {fmt(c.z)}"


class Script:
    def __init__(self, out, name, note, grid=None, spec="FREE", limit=200):
        self.out, self.ed = out, Editor()
        self.past, self.future, self.limit = [], [], limit
        self.disk = {}           # base name -> (snapshot, outputs state)
        self.disk_owners = {}    # base name -> owners a version 4 file holds
        self.rigs = {}           # base name -> rig
        self.grid = grid or G.Free()
        self.sel, self.ordered = [], True
        out.append(f"# {note}")
        out.append(f"EDIT {name} ANALYTIC")
        out.append(f"GRID {spec}")
        if limit != 200:
            out.append(f"HISTORY {limit}")

    def do(self, op, *args):
        if op in ("undo", "redo"):
            return self.history(op)
        import copy
        before = copy.deepcopy(self.ed)
        res = self._do(op, *args)
        # Recorded only if something changed, exactly as History::apply.
        if res[0]:
            self.past.append((before, LABELS[op]))
            if len(self.past) > self.limit:
                self.past.pop(0)
            self.future = []
        return res

    def rename_node(self, old, new, use):
        res = self.ed.rename_node(old, new, use)
        if res[0]:
            self.sel[:] = [new if n == old else n for n in self.sel]
        return res

    def history(self, op):
        import copy
        src, dst = (self.past, self.future) if op == "undo" \
            else (self.future, self.past)
        if not src:
            res = (0, 1, f"nothing to {op}")
        else:
            state, label = src.pop()
            dst.append((copy.deepcopy(self.ed), label))
            self.ed = state
            res = (1, 0, f"{'undid' if op == 'undo' else 'redid'} {label}")
        self.out.append(f"DO {op}")
        self.out.append(f'EXPECT {res[0]} {res[1]} "{res[2]}"')
        self.out.append(f"STATE {self.ed.dump()}")
        return res

    def _do(self, op, *args):
        e, s = self.ed, self.sel
        if op in OVERLAP_GUARDED:
            import copy
            before_overlap = copy.deepcopy(e)
            overlap_before = {e.overlap_key(p) for p in e.overlap_list()}
        res = {
            "place":    lambda: e.place(args[0], self.grid),
            "layout":   lambda: e.layout(args[0], self.grid, args[1], args[2]),
            "layoutnodes": lambda: e.layout(args[0], self.grid, args[1],
                                            args[2], join=False),
            "joincells": lambda: e.join_cells(s, self.grid, args[0]),
            "cycleback": lambda: e.cycle(-1),
            "join":     lambda: e.join(s, self.ordered),
            "unjoin":   lambda: e.unjoin(s),
            "remove":   lambda: e.remove(s),
            "newoutput": e.new_output, "derived": lambda: e.new_derived(s),
            "derivedafter": e.new_derived_after,
            "saverig":  lambda: self.save_rig(args[0]),
            "userig":   lambda: self.use_rig(args[0]),
            "bind":     lambda: e.bind(s),
            "bindall":  lambda: e.bind_all(s),
            "fill":     lambda: e.step_fill(s, args[0], args[1]),
            "move":     lambda: e.move(args[0], args[1]),
            "savepair": lambda: self.save_pair(args[0]),
            "openpair": lambda: self.open_pair(args[0]),
            "fixture":  lambda: self.fixture(args[0], args[1]),
            "fixturepair": lambda: self.fixture_pair(args[0], args[1], args[2]),
            "legacypair": lambda: self.write_as(args[0], "legacy"),
            "maponly":  lambda: self.write_as(args[0], None),
            "badoutputs": lambda: self.write_as(args[0], "bad"),
            "clear":    lambda: e.clear(s), "cycle": e.cycle,
            "silence":  lambda: e.silence(s),
            "trim":     lambda: e.trim(args[0]),
            "channel":  lambda: e.channel(args[0]),
            "pick":     lambda: e.pick(args[0]),
            "toggleout": lambda: e.toggle_output(args[0]),
            "removeoutput": e.remove_current, "auto": e.toggle_auto,
            "levelup":  lambda: e.switch_level(+1),
            "leveldown": lambda: e.switch_level(-1),
            "newlevel": lambda: e.new_level(args[0] > 0),
            "raise":    lambda: e.raise_nodes(s, args[0], args[1]),
            "removelevel": e.remove_level,
            "newlevelnamed": lambda: e.new_level_named(args[0] > 0, args[1]),
            "removelevelnamed": lambda: e.remove_level_named(args[0]),
            "renumber": lambda: e.renumber(args[0]),
            "renamenode": lambda: self.rename_node(args[0], args[1], args[2]),
            "renameoutput": lambda: e.rename_output(args[0], args[1], args[2]),
            "golevel":  lambda: e.go_level(args[0]),
            "newvalue": lambda: e.new_value(args[0]),
            "editvalue": lambda: e.edit_value(args[0]),
            "pickvalue": lambda: e.pick_value(args[0]),
            "stepvalue": lambda: e.step_value(s, args[0], args[1]),
            "removevalue": e.remove_value,
            "match":    lambda: e.match_heights(s, self.ordered),
            "flatten":  lambda: e.flatten_heights(s),
            "movelevel": lambda: e.move_level(args[0], args[1]),
            "steplevel": lambda: e.step_level(args[0], args[1]),
            "example":  lambda: (e.example(), (1, 0, ""))[1],
            "room":     lambda: (e.room(), (1, 0, ""))[1],
            "octahedron": lambda: (e.octahedron(), (1, 0, ""))[1],
            "empty":    lambda: (e.new_empty(), (1, 0, ""))[1],
            "thislevel": e.toggle_this_level,
            "shape":    lambda: e.shape_level(s, args[0], args[1], self.grid),
            "unshape":  lambda: e.unshape(s),
        }
        # 3B-5d: on a shaped map, a change to heights, levels or regions that
        # leaves a slice broken is undone whole, and refused.
        if op in ("newlevel", "raise", "movelevel", "steplevel", "match",
                  "flatten", "removelevel", "newlevelnamed",
                  "removelevelnamed", "join", "joincells", "layout",
                  "layoutnodes") and e.is_shaped():
            import copy
            before = copy.deepcopy(e)
            res = res[op]()
            if res[0]:
                bad = e.fault_text()
                if bad is not None:
                    self.ed = e = before
                    res = (0, 1, "refused: " + bad)
        else:
            res = res[op]()
        # 3B-6c-2b: no change may make regions share area that did not. Pairs
        # that did before are tolerated; a refusal undoes the whole step.
        if op in OVERLAP_GUARDED:
            if res[1] or res[0] == 0:
                pass
            else:
                new = [p for p in e.overlap_list()
                       if e.overlap_key(p) not in overlap_before]
                if new:
                    k, a, b = new[0]
                    self.ed = e = before_overlap
                    res = (0, 1, f"refused: {' '.join(b)} would overlap "
                           f"{' '.join(a)} on level {k + 1}")
            if res[1] and e is not before_overlap:
                self.ed = e = before_overlap
        argtxt = ""
        if op == "place":
            argtxt = f" {fmt(args[0][0])} {fmt(args[0][1])}"
        elif op in ("layout", "layoutnodes"):
            argtxt = (f" {fmt(args[0][0])} {fmt(args[0][1])} {args[1]} "
                      f"{1 if args[2] else 0}")
        elif op == "joincells":
            argtxt = f" {1 if args[0] else 0}"
        elif op == "trim":
            argtxt = f" {fmt(args[0])}"
        elif op == "channel":
            argtxt = f" {args[0]}"
        elif op in ("pick", "toggleout"):
            argtxt = f" {args[0]}"
        elif op == "golevel" or op == "pickvalue":
            argtxt = f" {args[0]}"
        elif op in ("newvalue", "editvalue"):
            argtxt = " \"" + args[0] + "\""
        elif op == "movelevel":
            argtxt = f" {args[0]} {fmt(args[1])}"
        elif op in ("fill", "raise", "steplevel", "stepvalue", "shape"):
            argtxt = f" {args[0]} {1 if args[1] else 0}"
        elif op == "newlevel":
            argtxt = f" {args[0]}"
        elif op == "newlevelnamed":
            argtxt = f" {args[0]} {args[1]}"
        elif op in ("removelevelnamed", "renumber"):
            argtxt = f" {args[0]}"
        elif op in ("renamenode", "renameoutput"):
            argtxt = f" {args[0]} {args[1]} {args[2]}"
        elif op in ("savepair", "openpair", "legacypair", "maponly",
                    "badoutputs", "saverig", "userig"):
            argtxt = f" {args[0]}"
        elif op == "move":
            argtxt = f" {args[0]} {fmt(args[1][0])} {fmt(args[1][1])}"
        elif op in ("fixture", "fixturepair"):
            argtxt = f" {args[0]} {args[1]}"
        self.out.append(f"DO {op}{argtxt}")
        self.out.append(f'EXPECT {res[0]} {res[1]} "{res[2]}"')
        self.out.append(f"STATE {e.dump()}")
        if op == "remove":           # the app clears after a removal
            self.sel, self.ordered = [], True
            self.out.append("SEL clear")
        return res

    def chart(self, x0, top, w, h, probes=(), cw=8.0, lh=13.0):
        lay = self.ed.chart(x0, top, w, h, cw, lh)
        self.out.append(f"CHART {fmt(x0)} {fmt(top)} {fmt(w)} {fmt(h)} "
                        f"{fmt(cw)} {fmt(lh)}")
        if lay["empty"]:
            self.out.append("EXPECTCHART EMPTY")
        else:
            d = lambda v: v if v else "-"
            bars = " ".join(f"{b['ch']}:{b['kind']}:{fmt(b['x'])}:"
                            f"{fmt(b['w'])}:{d(b['label'])}:{d(b['sub'])}"
                            for b in lay["bars"])
            self.out.append(f"EXPECTCHART {fmt(lay['gap'])} {fmt(lay['bw'])} "
                            f"{fmt(lay['sx'])} {d(lay['sl'])} "
                            f"{fmt(lay['tx'])} {fmt(lay['base'])} "
                            f"{lay['step']} {bars}")
        # Probes name a place in the reference's OWN layout -- the middle of
        # channel 3, the edge of its hit area -- and become coordinates. The
        # C++ lays out independently, so a disagreement lands a probe wrong.
        y_in = top + h / 2
        for p in probes:
            if lay["empty"]:
                x, y = x0 + 20, y_in
            else:
                bar = lambda ch: lay["bars"][ch]
                half = lay["gap"] / 2
                x, y = {
                    "mid": lambda: (bar(p[1])["x"] + bar(p[1])["w"] / 2, y_in),
                    "edge": lambda: (bar(p[1])["x"] + bar(p[1])["w"]
                                     + half - 0.25, y_in),
                    "below": lambda: (bar(p[1])["x"] + bar(p[1])["w"] / 2,
                                      top + h + 5),
                    "silence": lambda: (lay["sx"] + lay["bw"] / 2, y_in),
                    "before": lambda: (x0 + half - 1, y_in),
                }[p[0]]()
            hit = None if lay["empty"] else self.ed.output_at(lay, x, y)
            hov = "none" if lay["empty"] else self.ed.hover(lay, x, y)
            self.out.append(f"CLICK {fmt(x)} {fmt(y)} {hit or '-'}")
            self.out.append(f"HOVER {fmt(x)} {fmt(y)} {hov}")

    def chart_of(self, outputs, x0, top, w, h, cw=8.0, lh=13.0):
        """A chart for an outputs list given directly, as name:channel --
        for rows the editing operations reach only in hundreds of steps."""
        e = Editor()
        e.outputs = [[n, ch, 1.0] for n, ch in outputs]
        lay = e.chart(x0, top, w, h, cw, lh)
        d = lambda v: v if v else "-"
        self.out.append(f"CHARTMAP {fmt(x0)} {fmt(top)} {fmt(w)} {fmt(h)} "
                        f"{fmt(cw)} {fmt(lh)} OUT "
                        + " ".join(f"{n}:{ch}" for n, ch in outputs))
        bars = " ".join(f"{b['ch']}:{b['kind']}:{fmt(b['x'])}:"
                        f"{fmt(b['w'])}:{d(b['label'])}:{d(b['sub'])}"
                        for b in lay["bars"])
        self.out.append(f"EXPECTCHART {fmt(lay['gap'])} {fmt(lay['bw'])} "
                        f"{fmt(lay['sx'])} {d(lay['sl'])} {fmt(lay['tx'])} "
                        f"{fmt(lay['base'])} {lay['step']} {bars}")

    @staticmethod
    def base(chosen):
        for tail in ("-outputs.json", "-mapping.json", ".json"):
            if chosen.endswith(tail):
                return chosen[:-len(tail)]
        return chosen

    @staticmethod
    def rig_base(chosen):
        for tail in ("-rig.json", ".json"):
            if chosen.endswith(tail):
                return chosen[:-len(tail)]
        return chosen

    def save_rig(self, chosen):
        import copy
        b = self.rig_base(chosen)
        self.rigs[b] = copy.deepcopy(self.ed.rig())
        name = b.replace("\\", "/").split("/")[-1]
        return (0, 0, f"saved rig {name}-rig.json")

    def use_rig(self, chosen):
        b = self.rig_base(chosen)
        name = b.replace("\\", "/").split("/")[-1]
        if b not in self.rigs:
            return (0, 1, f"cannot open {name}-rig.json")
        return self.ed.use_rig(self.rigs[b], name)

    def save_pair(self, chosen):
        b = self.base(chosen)
        self.disk[b] = (self.ed.snapshot(), "ok")
        # 3B-6i-2: owners go into the file only when they are not what names
        # and bindings give (then it is version 4, whole truth); else the
        # file holds none and opening works them out.
        rec = {o[0]: tuple(self.ed.rec.get(o[0], (None, None)))
               for o in self.ed.outputs}
        differs = any(rec[o] != self.ed.derive_owner(o) for o in rec)
        self.disk_owners[b] = rec if differs else None
        return (0, 0, f"saved {b}.json and {b}-outputs.json")

    def write_as(self, chosen, outputs):
        """A file written some other way: by an earlier editor ("legacy"),
        with no outputs file (None), or with an outputs file that is
        refused ("bad")."""
        self.disk[self.base(chosen)] = (self.ed.snapshot(flat=True), outputs)
        self.disk_owners.pop(self.base(chosen), None)
        return (0, 0, "")

    def open_pair(self, chosen):
        b = self.base(chosen)
        if b not in self.disk:
            return (0, 1, f"cannot open {b}.json")
        snap, outs = self.disk[b]
        good = outs in ("ok", "legacy")
        self.ed.restore(snap, good)
        if good and self.disk_owners.get(b):
            self.ed.rec = dict(self.disk_owners[b])    # a version 4 file
        e = self.ed
        pl = lambda k, one, many: f"{k} {one if k == 1 else many}"
        msg = (f"opened {b}: {pl(len(e.nodes), 'node', 'nodes')}, "
               f"{pl(len(e.regions), 'region', 'regions')}, "
               f"{pl(len(e.outputs), 'output', 'outputs')}"
               + (f", {len(e.levels)} levels" if len(e.levels) > 1 else ""))
        note = e.overlap_note()
        over = f" -- {note}" if note else ""
        if outs is None:
            return (1, 1 if note else 0, msg + " (no outputs file)" + over)
        if outs == "bad":
            # The parser's own words follow; the runner matches the prefix.
            return (1, 1, msg + " -- outputs file refused: *")
        return (1, 1 if note else 0, msg + over)

    def fixture(self, name, chosen):
        """A map file written by a version that let regions overlap: read
        from tests/fixtures/<name>.json, put on the disk as <chosen>.json
        with no outputs file."""
        import json
        with open(f"tests/fixtures/{name}.json") as f:
            doc = json.load(f)
        snap = Editor().snapshot(flat=True)
        nodes = [[n["id"], (n["position"][0], n["position"][1])]
                 for n in doc["nodes"]]
        regions = [tuple(r) for r in doc["regions"]]
        self.disk[self.base(chosen)] = (
            (nodes, regions) + tuple(snap[2:]), None)
        self.disk_owners.pop(self.base(chosen), None)
        return (0, 0, "")

    def fixture_pair(self, name: str, chosen: str, snap: tuple) -> tuple:
        """A pair of files from tests/fixtures (name.json and
        name-outputs.json, version 3 and no owners), put on the disk as
        <chosen>. `snap` is the snapshot opening it must give: the model
        the same steps made, kept by the script that wrote the files."""
        self.disk[self.base(chosen)] = (snap, "ok")
        self.disk_owners.pop(self.base(chosen), None)
        return (0, 0, "")

    def overlaps(self):
        """OVERLAPS: what opening this map would say about overlap, or none."""
        note = self.ed.overlap_note()
        self.out.append(f"OVERLAPS {note if note else 'none'}")

    def pair(self, chosen):
        b = self.base(chosen)
        name = b.replace("\\", "/").split("/")[-1]
        self.out.append(f"PAIR {chosen} MAP {b}.json OUT {b}-outputs.json "
                        f"LEGACY {b}-mapping.json NAME {name}")

    def keys(self, drag=False, aud=False, grid="lattice"):
        rules, preview = self.ed.keymap(self.sel, bool(self.past),
                                        bool(self.future), drag, aud, grid)
        self.out.append(f"KEYS drag={int(drag)} aud={int(aud)} grid={grid} "
                        "EXPECT " + " ".join(f"{i}:{int(a)}" for i, a in rules)
                        + " BIND " + preview)

    def cells(self, triangles=False):
        """CELLS tri n: how many of the grid's cells lie wholly on the map
        (3A-11) -- what the map draws."""
        n = len(self.ed.grid_cells(self.grid, triangles))
        self.out.append(f"CELLS {1 if triangles else 0} {n}")

    def lined(self, p, triangles=False):
        """LINED x y tri -> the nodes on the grid lines through the grid
        point nearest (x, y) (3A-11)."""
        ns = self.ed.lined(p, self.grid, triangles)
        self.out.append(f"LINED {fmt(p[0])} {fmt(p[1])} {1 if triangles else 0} "
                        + (" ".join(ns) or "NONE"))

    def lines(self):
        ls = self.ed.link_lines(self.sel)
        def at(a, b, bd):
            x, y = self.ed.link_point(a, b, bd, 0.25)
            return f"{fmt(x)},{fmt(y)}"
        self.out.append("LINKS " + (" ".join(
            f"{a}>{b}:{fmt(sh)}:{1 if hv else 0}:{ln}:{bd}:{at(a, b, bd)}"
            for a, b, sh, hv, ln, bd in ls) or "NONE"))

    def contrib(self, weights):
        c = self.ed.contributions(self.sel, weights)
        self.out.append("CONTRIB " + " ".join(f"{n}={fmt(w)}"
                                              for n, w in weights)
                        + " EXPECT " + (" ".join(fmt(x) for x in c) or "NONE"))

    def hear(self, weights, z, top=0.0, bottom=90.0, listening=True):
        """Round 3A-6: what the chart is handed at the floor weights and
        height z, and where the column of dots puts each level and the
        listening mark."""
        e = self.ed
        inside, routed, sil, mine = e.hear(self.sel, weights, z)
        col = e.dots(weights, z, top, bottom, listening)
        if col is None:
            dots = "NONE"
        else:
            ys, mark, outside = col
            dots = (" ".join(fmt(y) for y in ys) + f" CUR {e.cur} MARK "
                    + ("-" if mark is None else
                       f"{fmt(mark)} {1 if outside else 0}"))
        self.out.append(
            "HEAR " + " ".join(f"{n}={fmt(w)}" for n, w in weights)
            + f" Z {fmt(z)} COL {fmt(top)} {fmt(bottom)} {int(listening)}"
            + f" EXPECT {int(inside)} ROUTED "
            + (" ".join(fmt(x) for x in routed) or "-")
            + f" SILENCE {fmt(sil)} SEL "
            + ("-" if mine is None else (" ".join(fmt(x) for x in mine) or "-"))
            + f" DOTS {dots}")

    def weigh(self, p, z):
        """3B-5d: the weights at a point, through the map at its height."""
        w = self.ed.weigh(p, z)
        self.out.append(
            f"WEIGH {fmt(p[0])} {fmt(p[1])} {fmt(z)} EXPECT "
            + ("OUTSIDE" if w is None else " ".join(
                f"{n}@{k} {fmt(v)}" for (n, k), v in sorted(w.items()))))

    def receive(self, heard):
        """3B-7a: what each node receives from the others, given the nodes
        heard as (name, level from 1, weight). Levels from 1 in the line."""
        w = {(n, k - 1): v for n, k, v in heard}
        got, own, unowned, silence, total = self.ed.received(w)
        assert abs(sum(got.values()) + own + unowned + silence - total) < 1e-6
        self.out.append(
            "RECEIVED " + " ".join(f"{n}@{k}={fmt(v)}" for n, k, v in heard)
            + " EXPECT "
            + (" ".join(f"{n}@{k + 1} {fmt(v)}"
                        for (n, k), v in sorted(got.items())) or "-")
            + f" OWN {fmt(own)} NOOWNER {fmt(unowned)} SILENCE {fmt(silence)}"
            + f" HEARD {fmt(total)}")

    def places(self):
        """3B-2b: each output's place, as the shape message says it."""
        self.out.append("PLACES EXPECT " + " ".join(
            f"{n} {lv} {lvs} {int(pl)} {fmt(x)} {fmt(y)} {fmt(z)}"
            for n, lv, lvs, pl, x, y, z in self.ed.output_places()))

    def owners(self):
        """3B-6i-1: each output's recorded owner, as output>node@level
        (level counted from 1), with - for none."""
        def one(o):
            nd, lv = self.ed.rec.get(o[0], (None, None))
            if nd is None:
                return f"{o[0]}>-"
            return f"{o[0]}>{nd}@{'-' if lv is None else lv + 1}"
        self.out.append("OWNERS EXPECT " + " ".join(
            one(o) for o in self.ed.outputs))

    def own(self):
        """3B-2b: each node's own output on the current level -- the colour
        of its name on the map."""
        self.out.append("OWN EXPECT " + " ".join(
            f"{nm} {self.ed.own_output_here(nm) or '-'}" for nm in self.ed.names()))

    def reach(self, weights, z):
        """3B-2e: the level the listening point has reached at height z --
        found here from `where`: the cell and how far up it, the upper
        level once at it."""
        L = len(self.ed.levels)
        if L < 2:
            k = 0
        else:
            inside, cell, t = self.ed.where(weights, z)
            if not inside:
                hs = self.ed.heights_at(weights)
                k = 0 if z < hs[0] else L - 1
            else:
                k = min(cell + 1, L - 1) if t >= 1.0 - 1e-6 else cell
        self.out.append("REACH " + " ".join(f"{n}={fmt(w)}" for n, w in weights)
                        + f" Z {fmt(z)} EXPECT {k}")

    def labels(self):
        """3B-2e: each node as the map names it on the current level -- its
        own output there, else its own name."""
        self.out.append("LABELS EXPECT " + " ".join(
            self.ed.own_output_here(nm) or nm for nm in self.ed.names()))

    def drag_level(self, k, pixels, gap):
        """Where dragging level k's dot puts it (round 3A-6b)."""
        nb = self.ed.level_drag_to(k, pixels, gap)
        self.out.append(f"DRAGLEVEL {k} {fmt(pixels)} {fmt(gap)} EXPECT {fmt(nb)}")
        return nb

    def dot_at(self, x, y, top, bottom, cx):
        """Which level's dot a click at (x, y) is on, or -1: within 8 pixels
        of a dot, in the column at cx."""
        col = self.ed.dots([], 0.0, top, bottom, False)
        k = -1
        if col is not None and abs(x - cx) <= 8.0:
            for i, yy in enumerate(col[0]):
                if abs(y - yy) <= 8.0:
                    k = i
        self.out.append(f"DOTAT {fmt(x)} {fmt(y)} {fmt(top)} {fmt(bottom)} "
                        f"{fmt(cx)} EXPECT {k}")
        return k

    def values_at(self, weights, z):
        """Round 3A-7: every value at the listening point."""
        vs = self.ed.values_at(weights, z)
        self.out.append("VALUESAT " + " ".join(f"{n}={fmt(w)}" for n, w in weights)
                        + f" Z {fmt(z)} EXPECT "
                        + (" ".join(f"{n}={fmt(x)}" for n, x in vs) or "-"))

    def value_line(self):
        """Round 3A-7: what z opens the typing line with."""
        self.out.append(f"VALUELINE EXPECT \"{self.ed.value_line()}\"")

    def type_keys(self, start, keys):
        """Round 3A-7: keys pressed on the typing line. Printable keys add
        (up to 40), backspace or delete take the last away, return ends it
        to be made, escape ends it unmade, anything else is ignored."""
        text, outcome = start, "open"
        for k in keys:
            if k in (13, 10):
                outcome = "enter"
                break
            if k == 27:
                outcome = "escape"
                break
            if k in (8, 127):
                text = text[:-1]
            elif 32 <= k <= 126 and len(text) < 40:
                text += chr(k)
        self.out.append(f"TYPE \"{start}\" " + " ".join(map(str, keys))
                        + f" EXPECT \"{text}\" {outcome}")
        return text

    def start_z(self, weights):
        """Where audition starts: the current level, under the point."""
        z = self.ed.heights_at(weights)[self.ed.cur]
        self.out.append("STARTZ " + " ".join(f"{n}={fmt(w)}" for n, w in weights)
                        + f" EXPECT {fmt(z)}")
        return z

    def clamp(self, x, y):
        """The listening point kept on the map: each of x, y held to 0..1."""
        cx, cy = min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)
        self.out.append(f"CLAMP {fmt(x)} {fmt(y)} EXPECT {fmt(cx)} {fmt(cy)}")

    def glide(self, z, direction, fine, seconds):
        """Holding up or down while auditioning: 0.25 a second, or 0.05
        with shift. Passing a level is nothing special."""
        z2 = z + direction * (0.05 if fine else 0.25) * seconds
        self.out.append(f"GLIDE {fmt(z)} {direction} {int(fine)} {fmt(seconds)}"
                        f" EXPECT {fmt(z2)}")
        return z2

    # ---- 3B-6e: the listening points ----

    def l_start(self, z):
        self.lis = Listening([LPoint(0.5, 0.5, z, False)])
        self.held = 0
        self.out.append(f"LSTART {fmt(z)} EXPECT {self.lis.state()}")

    def l_add(self, on_map, mx, my, z):
        """V with one point: at the mouse if over the map, else the centre,
        kept on the map; within 0.05 of point 1 it is moved 0.15 right, or
        left if that would leave the map. Chosen, on the current level."""
        L = self.lis
        if len(L.pts) == 1:
            x, y = (mx, my) if on_map else (0.5, 0.5)
            x, y = min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)
            if math.dist((x, y), (L.pts[0].x, L.pts[0].y)) <= 0.05:
                x = x + 0.15 if x + 0.15 <= 1.0 else x - 0.15
            L.pts.append(LPoint(x, y, z, False))
            L.chosen = 1
        self.out.append(f"LADD {int(on_map)} {fmt(mx)} {fmt(my)} {fmt(z)}"
                        f" EXPECT {L.state()}")

    def l_remove(self):
        L = self.lis
        if len(L.pts) == 2:
            L.pts.pop()
            L.chosen = 0
        self.out.append(f"LREMOVE EXPECT {L.state()}")

    def l_press(self, press, screens, at):
        """An audition press: the nearest point (screen terms), a tie to the
        chosen one, becomes chosen and goes to the press (map place `at`)
        and is the one a drag then moves."""
        L = self.lis
        if len(L.pts) == 2:
            d = [math.dist(press, s) for s in screens]
            if abs(d[0] - d[1]) > 1e-4:
                L.chosen = 0 if d[0] < d[1] else 1
        self.held = L.chosen
        p = L.pts[self.held]
        p.x, p.y = min(max(at[0], 0.0), 1.0), min(max(at[1], 0.0), 1.0)
        self.out.append(f"LPRESS {fmt(press[0])} {fmt(press[1])} "
                        f"{fmt(screens[0][0])} {fmt(screens[0][1])} "
                        f"{fmt(screens[1][0])} {fmt(screens[1][1])} "
                        f"{fmt(at[0])} {fmt(at[1])} EXPECT {L.state()}")

    def l_drag(self, at):
        p = self.lis.pts[self.held]
        p.x, p.y = min(max(at[0], 0.0), 1.0), min(max(at[1], 0.0), 1.0)
        self.out.append(f"LDRAG {fmt(at[0])} {fmt(at[1])} EXPECT {self.lis.state()}")

    def l_glide(self, direction, fine, seconds):
        """Up or down held: the chosen point's height glides and is free;
        the other keeps the height it has."""
        L = self.lis
        step = 0.05 if fine else 0.25
        for i, p in enumerate(L.pts):
            if i == L.chosen:
                p.z += direction * step * seconds
            p.free = True
        self.out.append(f"LGLIDE {direction} {int(fine)} {fmt(seconds)}"
                        f" EXPECT {L.state()}")

    def l_level(self, z0, z1):
        """The current level changed: every point that is not free takes the
        height of that level under it."""
        L = self.lis
        for p, z in zip(L.pts, (z0, z1)):
            if not p.free:
                p.z = z
        self.out.append(f"LLEVEL {fmt(z0)} {fmt(z1)} EXPECT {L.state()}")

    def l_end(self):
        for p in self.lis.pts:
            p.free = False
        self.out.append(f"LEND EXPECT {self.lis.state()}")

    def taps(self):
        self.out.append("TAPS " + (" ".join(self.ed.taps(self.sel)) or "NONE"))

    def marks(self):
        m = self.ed.fill_marks(self.sel)
        self.out.append("FILLMARKS " + (" ".join(
            f"{o}:{n}:{fmt(f)}" for o, n, f in m) or "NONE"))

    def select(self, *names):
        self.sel, self.ordered = [names[0]], True
        self.out.append(f"SEL only {names[0]}")
        for n in names[1:]:
            self.toggle(n)

    def toggle(self, n):
        if n in self.sel:
            self.sel.remove(n)
        else:
            self.sel.append(n)
        if not self.sel:
            self.ordered = True        # emptied: ordered again, as clear()
        self.out.append(f"SEL toggle {n}")

    def box(self, *names):
        self.sel, self.ordered = [], True
        self.out.append("SEL clear")
        for n in names:
            if n not in self.sel:
                self.sel.append(n)
                self.ordered = False
        self.out.append("SEL box " + " ".join(names))

    def box_toggle(self, *names):
        """A shift-box: each node inside comes out of the selection if it was
        in, goes in if not. No clear. A box has no order."""
        for n in names:
            if n in self.sel:
                self.sel.remove(n)
            else:
                self.sel.append(n)
            self.ordered = False
        if not self.sel:
            self.ordered = True        # emptied: ordered again, as clear()
        self.out.append("SEL boxtoggle " + " ".join(names))

    def clear_sel(self):
        self.sel, self.ordered = [], True
        self.out.append("SEL clear")

    def end(self):
        self.out.append("ENDEDIT")
        self.out.append("")


def build():
    out = ["# ofxManifoldEditor model conformance vectors",
           "# GENERATED by tests/ref/reference_editor.py -- do not hand edit",
           "#",
           "# Scripts: every operation followed by the complete state. The",
           "# reference tracks everything by NAME and renumbers nothing; the",
           "# C++ tracks ids and renumbers on every delete.",
           "", "TOL 1e-5", ""]

    t = Script(out, "place_auto_output",
               "placing nodes, free-hand: each gets its own output, on the "
               "next free channel, and becomes the current output")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("place", (0.5, 0.8))
    t.do("place", (0.2004, 0.2))           # within 0.01 of n0: occupied
    t.do("place", (1.3, 0.5))              # off the map: nothing at all
    t.end()

    sq = G.Lattice((S, 0), (0, S))
    t = Script(out, "place_on_grid",
               "on a square grid the node lands on the grid point, and a "
               "second click at the same address is refused", sq, sq.spec())
    t.do("place", (0.123, 0.337)); t.do("place", (0.11, 0.34))
    t.do("place", (0.3, 0.3))
    t.end()

    t = Script(out, "auto_output_off",
               "with auto-output off a node starts unbound and no output "
               "appears")
    t.do("auto"); t.do("place", (0.3, 0.3)); t.do("bind")
    t.do("auto"); t.do("place", (0.6, 0.3))
    t.end()

    t = Script(out, "join_orders",
               "joining: fewer than three refused; click order kept; a box "
               "joins in angle order; a set already joined is refused; a "
               "click order that crosses itself is refused WITH the reason")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1"); t.do("join")
    t.select("n0", "n2", "n1", "n3"); t.do("join")
    t.select("n0", "n1", "n2", "n3"); t.do("join")
    t.box("n3", "n1", "n0", "n2"); t.do("join")
    # 3B-6c-2b: a box triangle on the square's right edge (n1 n2) and a new
    # node beyond it, not over the square, so its join still succeeds
    t.do("place", (0.95, 0.5))
    t.box("n1", "n2", "n4"); t.do("join")
    t.end()

    t = Script(out, "box_join_orders_by_angle",
               "a box over four fresh corners, caught in CROSSING order. "
               "Angle order makes the square; the selection's own order would "
               "cross itself. The earlier box join landed on a set already "
               "joined, so the duplicate check answered before ordering was "
               "consulted, and ordering went untested -- one step exercising "
               "two checks proves neither, as with the bowties and D-022")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.box("n0", "n2", "n1", "n3"); t.do("join")
    t.select("n0", "n2", "n1", "n3"); t.do("unjoin")
    t.select("n0", "n2", "n1", "n3"); t.do("join")
    t.end()

    t = Script(out, "shift_box_toggles",
               "a box begun with shift toggles every node inside it: selected "
               "nodes come out, the others go in, the rest are untouched, and "
               "a box has no order so a join then goes by angle")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1")
    t.box_toggle("n1", "n2", "n3")
    t.do("place", (1.3, 0.5))              # off the map: only shows the state
    t.do("join")                           # n0 n2 n3, unordered
    t.box_toggle("n0", "n2", "n3")         # exactly the selection: empties it
    t.do("place", (1.3, 0.5))
    t.end()

    t = Script(out, "shift_box_over_nothing",
               "a shift-box that catches no node leaves the selection exactly "
               "as it was, and its click order")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8)]:
        t.do("place", p)
    t.select("n2", "n0", "n1")
    t.box_toggle()
    t.do("join")                           # still joined in CLICK order
    t.end()

    t = Script(out, "box_toggle_emptied_is_ordered",
               "a shift-box that empties the selection leaves it ordered again, "
               "as clear() does: the next picks, in an order that is NOT angle "
               "order, join in click order")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1")
    t.box_toggle("n0", "n1")               # empties it
    t.toggle("n0"); t.toggle("n2"); t.toggle("n1")
    t.do("join")                           # click order n0 n2 n1
    t.end()

    t = Script(out, "click_toggle_emptied_is_ordered",
               "a shift-click that empties a box-made selection leaves it "
               "ordered again: the next picks join in click order")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.box("n0")                            # unordered, one node
    t.toggle("n0")                         # empties it
    t.toggle("n0"); t.toggle("n2"); t.toggle("n1")
    t.do("join")                           # click order n0 n2 n1
    t.end()

    t = Script(out, "listening_point_kept_on_map",
               "the listening point is held to the square 0..1 in x and y: "
               "inside unchanged, stopped at each edge, a corner held in both, "
               "exactly on an edge unchanged")
    t.clamp(0.3, 0.7)                      # inside
    t.clamp(0.0, 0.0); t.clamp(1.0, 1.0); t.clamp(0.0, 1.0)   # on edges
    t.clamp(-0.4, 0.5)                     # past left
    t.clamp(1.6, 0.5)                      # past right
    t.clamp(0.5, -0.25)                    # past top (y low)
    t.clamp(0.5, 1.3)                      # past bottom (y high)
    t.clamp(1.5, -2.0); t.clamp(-1.0, 3.0)  # past corners
    t.end()

    t = Script(out, "plain_box_replaces",
               "a box without shift is unchanged: it clears the selection and "
               "selects what it covers")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1")
    t.box("n1", "n2", "n3")
    t.do("join")                           # n1 n2 n3 only, angle order
    t.end()

    t = Script(out, "current_output_follows_renumbering",
               "removing an output that comes BEFORE the current one: output "
               "ids after it shift down, so the current output must shift "
               "with them and still name the same output. Every earlier "
               "removal hit the current output or one after it")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.do("pick", "n2")                      # explicit: the current output is n2
    t.select("n0"); t.do("remove")          # removes output n0, before n2
    t.select("n1"); t.do("bind")            # binds to n2, the same output
    t.end()

    t = Script(out, "remove_and_outputs",
               "deleting a node takes its own output only if nothing else "
               "feeds it; renumbering must leave every other binding on its "
               "own node")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8), (0.5, 0.45)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    # Pick the output explicitly. This step used "cycle", relying on the newest
    # node's output being current; when placement stopped moving the current
    # output, cycle landed elsewhere, b UNBOUND instead, and the script still
    # passed while no longer testing a surviving output at all.
    t.do("pick", "n0")
    t.select("n1"); t.do("bind")            # n1 now also feeds n0's output
    t.select("n0"); t.do("remove")          # n0's output survives
    t.select("n2"); t.do("remove")          # n2's output goes with it
    t.select("n3"); t.do("bind")            # must land on n3, renumbered
    t.do("place", (0.3, 0.3))               # name must avoid output n0
    t.end()

    t = Script(out, "fresh_name_avoids_outputs",
               "an output that outlives its node keeps its name reserved: "
               "a new node skips it rather than being left unbound")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("pick", "n1")                     # explicit, not a placement side effect
    t.select("n0"); t.do("bind")           # n0 now also feeds n1's output
    t.select("n1"); t.do("remove")         # output n1 survives
    t.do("place", (0.5, 0.8))              # must be n2, not n1
    t.end()

    t = Script(out, "unjoin",
               "unjoin removes only regions made entirely of selected nodes, "
               "keeping the nodes")
    # 3B-6c-2b: n3 below the n0-n1 edge, so the second triangle shares that
    # edge with the first instead of lying over it
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8), (0.5, 0.05)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    t.select("n0", "n1", "n3"); t.do("join")
    t.select("n0", "n3"); t.do("unjoin")
    t.select("n0", "n1", "n2"); t.do("unjoin")
    t.end()

    t = Script(out, "outputs",
               "outputs: new, derived, bind, silence, clear, cycle, trim, "
               "remove. Round 2 replaced the quarter share of silence per press "
               "with fill steps, and this vector changed with it")
    t.do("auto")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.select("n0"); t.do("bind")            # no outputs yet: refused
    t.do("newoutput"); t.do("bind")
    t.do("newoutput"); t.select("n0", "n1"); t.do("bind")
    t.select("n0"); t.do("fill", -1, False); t.do("fill", -1, False)
    t.do("fill", -1, True); t.do("fill", +1, True); t.do("fill", +1, False)
    t.select("n1"); t.do("silence"); t.do("fill", -1, False)
    t.clear_sel(); t.do("derived")          # nothing selected: refused
    t.select("n0", "n1"); t.do("derived")
    t.do("cycle"); t.do("trim", -1.0); t.do("trim", 20.0)
    # Pick an output that is NOT already current. The first version picked
    # out0 while out0 was current, so a pick that did nothing left the state
    # exactly as expected and the step could not fail.
    t.do("pick", "out1"); t.do("pick", "nothing")
    t.do("removeoutput")
    t.do("newoutput")
    t.end()

    t = Script(out, "example",
               "the example map, and its outputs, exactly")
    t.do("example")
    # The window as it was: 1024 x 640, chart 118 high from y 502.
    t.chart(24, 502, 976, 118,
            probes=[("mid", 1),         # left's bar
                    ("mid", 4),         # the derived sub: hovered, not picked
                    ("silence",),       # hovered, not picked
                    ("below", 0),       # under the chart: nothing
                    ("edge", 0),        # in front's half of the gap: front
                    ("before",)])       # left of the first bar: nothing
    t.select("B"); t.do("fill", +1, False)
    t.do("empty")
    t.chart(24, 502, 976, 118, probes=[("mid", 0)])
    t.end()

    t = Script(out, "fill_same_step_every_shape",
               "THE REPORTED PROBLEM: a quarter share of silence stepped a "
               "triangle feeding four outputs far less than a circle feeding "
               "one. A fill step now moves every shape by exactly 5%")
    t.do("example")
    t.select("O"); t.do("fill", -1, False)     # the triangle: 100% -> 95%
    t.select("front"); t.do("fill", -1, False)     # a circle:     100% -> 95%
    t.select("C"); t.do("fill", -1, False)     # two outputs:  100% -> 95%
    t.end()

    t = Script(out, "fill_steps_land_on_round_numbers",
               "fine steps of 1%, then a coarse step lands on the next "
               "multiple of 5 in its direction: 97% down gives 95%, not 92%. "
               "A step from exactly 95% moves a whole step. The floor is 1% "
               "and the ceiling 100%; a step at either end changes nothing")
    t.do("place", (0.5, 0.5))
    t.select("n0")
    t.do("fill", -1, True); t.do("fill", -1, True); t.do("fill", -1, True)
    t.do("fill", -1, False)                     # 97% -> 95%
    t.do("fill", -1, False)                     # 95% -> 90%
    t.do("fill", +1, True); t.do("fill", +1, False)   # 91% -> 95%
    t.do("fill", +1, False); t.do("fill", +1, False)  # 100%, then 100% again
    for _ in range(22):
        t.do("fill", -1, False)                 # down past 5% to the floor
    t.do("fill", -1, True)                      # 1% stays 1%
    t.end()

    t = Script(out, "bind_to_every_output",
               "shift-B binds a node to EVERY output equally, replacing its "
               "output bindings rather than adding to them -- adding would "
               "feed the output it already had double -- and keeps its fill")
    t.select("n0"); t.do("bindall")             # nothing to bind to: refused
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n0"); t.do("bindall")
    t.do("fill", -1, False); t.do("fill", -1, False)   # 90%
    t.do("bindall")                             # still 90%, still equal
    t.select("n1", "n2"); t.do("bindall")
    t.end()

    t = Script(out, "outputs_selected_together",
               "shift-click selects several faders: b binds or unbinds every "
               "selected node to EVERY selected output, t and T trim them "
               "all, and removing an output needs exactly one selected. The "
               "set follows removals like the current output does")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8), (0.5, 0.45)]:
        t.do("place", p)                    # outputs n0..n3, current n0
    t.do("pick", "n1"); t.do("toggleout", "n2")
    t.select("n3"); t.do("bind")            # n3 -> n1 and n2 together
    t.do("bind")                            # every pair present: unbinds
    t.do("bind")
    t.do("trim", -3.0)                      # n1 and n2 both
    t.do("removeoutput")                    # two selected: refused
    t.do("toggleout", "n2")                 # back to n1 alone
    t.do("toggleout", "n1")                 # the last one stays
    t.do("toggleout", "n2"); t.do("pick", "n2"); t.do("toggleout", "n1")
    t.select("n2"); t.do("bind")            # n2 -> n1 as well (n2 has n2)
    t.select("n1"); t.do("remove")          # n1's output survives: n2 feeds it
    t.select("n0"); t.do("remove")          # output n0 goes; the set shifts
    t.end()

    t = Script(out, "link_lines",
               "the lines drawn on the map: only between two nodes, each "
               "link ONCE, heavy when its sender is selected and light when "
               "only its receiver is, side by side when two nodes feed each "
               "other. A line's share counts silence: a node's lines, plus "
               "its own output (no line), plus its silence, add up to 100%")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8), (0.9, 0.9)]:
        t.do("place", p)
    t.do("pick", "n1"); t.select("n0"); t.do("bind")      # n0 -> n1
    t.do("pick", "n0"); t.select("n1"); t.do("bind")      # n1 -> n0: mutual
    t.do("pick", "n2"); t.select("n0"); t.do("bind")      # n0 -> n2
    t.select("n0"); t.do("fill", -1, False); t.do("fill", -1, False)
    t.select("n0"); t.lines()               # out of n0, and n1 into it
    t.select("n0", "n1"); t.lines()         # the mutual pair, both heavy
    t.select("n2"); t.lines()               # only into n2: light
    t.select("n3"); t.lines()               # its own output only: none
    t.clear_sel(); t.lines()
    t.select("n0")
    t.contrib([("n0", 0.5), ("n1", 0.3), ("n2", 0.2)])
    t.select("n0", "n1")
    t.contrib([("n0", 0.5), ("n1", 0.3), ("n2", 0.2)])
    t.end()

    t = Script(out, "link_arcs_avoid_nodes",
               "a link arcs to the side with more CLEARANCE from other "
               "nodes, so a line never looks as if it connects to a node it "
               "passes. n2 sits just above the straight path from n0 to n1, "
               "so that line arcs BELOW; n2 to n3 has nothing near either "
               "side and takes +1; a mutual pair arcs to opposite sides. The "
               "point a quarter of the way from the sender is where its "
               "percentage goes")
    for p in [(0.2, 0.5), (0.8, 0.5), (0.5, 0.52), (0.9, 0.9)]:
        t.do("place", p)
    t.do("pick", "n1"); t.select("n0"); t.do("bind")      # n0 -> n1, past n2
    t.select("n0"); t.lines()
    t.do("pick", "n0"); t.select("n1"); t.do("bind")      # n1 -> n0: mutual
    t.select("n0"); t.lines()
    t.do("pick", "n3"); t.select("n2"); t.do("bind")      # n2 -> n3, clear
    t.select("n2"); t.lines()
    t.end()

    t = Script(out, "link_arcs_nearest_not_count",
               "TWO nodes a comfortable 0.028 from the upper arc, ONE just "
               "0.01 from the lower. Clearance sends the line ABOVE, past the "
               "pair: counting nodes would have sent it within a hair of the "
               "single one. Built so the two rules disagree, which the first "
               "fixture did not -- there both sides counted zero, and the "
               "count rule was never reached")
    for p in [(0.2, 0.5), (0.8, 0.5), (0.35, 0.585), (0.65, 0.585),
              (0.5, 0.415)]:
        t.do("place", p)
    t.do("pick", "n1"); t.select("n0"); t.do("bind")
    t.select("n0"); t.lines()
    t.end()

    t = Script(out, "keys_lit_when_they_act",
               "which keys are lit: the same rule an editor asks before "
               "acting, so a lit key acts and a dim one does not. While a "
               "node is dragged only free-hand and the window keys; while "
               "auditioning only the mouse editing dims. b's action is what "
               "it WOULD do -- worked out here by doing it on a copy, in "
               "the C++ by predicting")
    t.keys()                                    # an empty map
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)                        # current output n0
    t.keys()
    t.select("n0", "n1"); t.keys()              # two: join dim; b binds n1
    t.select("n0", "n1", "n2"); t.keys()        # three: join lit
    t.do("join"); t.keys()                      # unjoin lit
    t.keys(drag=True)                           # dragging: almost all dim
    t.keys(drag=True, grid="free")              # free-hand dims too
    t.keys(grid="polar")                        # spokes lit
    t.keys(grid="free")                         # grid keys dim
    t.keys(aud=True)                            # mouse editing dims
    t.do("pick", "n2"); t.select("n2"); t.keys()    # b: n2 would go silent
    t.do("toggleout", "n1"); t.keys()           # two outputs: O dims
    t.select("n0", "n1", "n2"); t.do("pick", "n0"); t.do("bind")
    # n1 and n2 feeding every output, and every output picked: b would
    # unbind them from all of them, leaving both silent.
    t.select("n1", "n2"); t.do("bindall")
    t.do("pick", "n0"); t.do("toggleout", "n1"); t.do("toggleout", "n2")
    t.keys()                                    # b: 2 nodes would go silent
    t.do("undo"); t.do("undo"); t.keys()        # redo lit
    t.clear_sel(); t.keys()
    t.end()

    t = Script(out, "derived_taps",
               "a selected node that a derived output reads from is marked "
               "on that fader: a tap, a copy the node loses nothing to")
    t.do("example")
    t.select("front"); t.taps()
    t.select("O", "A"); t.taps()
    t.select("A"); t.taps()
    t.end()

    t = Script(out, "current_output_stays_put",
               "placing a node no longer moves the current output. It used "
               "to follow every new node, so b on the newest node unbound "
               "it from its own output and left it silent. An unbind that "
               "leaves a node with no output says so: by name for one node, "
               "by count for several, and as a warning")
    for p in [(0.2, 0.2), (0.8, 0.2)]:
        t.do("place", p)                    # current output: n0, the first
    t.do("pick", "n1")
    t.do("place", (0.5, 0.8))               # current STAYS n1
    t.select("n2"); t.do("bind")            # n2 -> n1 as well: no surprise
    t.do("bind")                            # back off n1: n2 still has n2
    t.do("pick", "n2"); t.do("bind")        # n2's ONLY output: silent, named
    t.do("undo")
    # Two nodes whose only output is n0, unbound together: counted.
    t.do("pick", "n0"); t.select("n1"); t.do("bind")     # n1 -> n1, n0
    t.do("pick", "n1"); t.do("bind")                     # n1 -> n0 only
    t.do("pick", "n0"); t.select("n0", "n1"); t.do("bind")
    t.end()

    t = Script(out, "bind_toggles",
               "b toggles each selected node's binding to the CURRENT output. "
               "Pressing it twice unbinds rather than feeding the output "
               "double; a mixed selection binds only the nodes not yet bound; "
               "fill is kept through every change; a node losing its last "
               "output becomes cleanly null")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)                        # outputs n0, n1, n2
    t.do("pick", "n0")
    t.select("n1"); t.do("bind")                # n1 feeds n1 and n0
    t.do("bind")                                # again: unbinds, never doubles
    t.select("n0", "n1"); t.do("bind")          # mixed: binds n1 only
    t.do("bind")                                # all feed n0: unbinds both
    t.select("n1"); t.do("fill", -1, False); t.do("fill", -1, False)   # 90%
    t.do("pick", "n2"); t.do("bind")            # n1 -> n1 and n2, still 90%
    t.do("bind")                                # back to n1 alone, still 90%
    t.do("pick", "n1"); t.do("bind")            # its LAST output: null, clean
    t.do("undo")                                # "undid binding", 90% again
    t.end()

    t = Script(out, "fill_line_on_the_faders",
               "the fader line: for each output a selected node feeds, that "
               "node's fill -- the percentage its shape shows -- so the line "
               "and the shape move together on q and w")
    t.do("example")
    t.select("O"); t.marks()                    # four outputs, full
    t.select("B"); t.marks()                    # right, half
    t.select("B", "D"); t.marks()               # two nodes, two fills
    t.select("B"); t.do("fill", +1, False); t.marks()     # 55%
    t.select("A"); t.marks()                    # no outputs: no line
    t.end()

    t = Script(out, "files_save_and_open",
               "a named save writes the pair; opening either file of the pair "
               "restores it exactly, outputs and all; a missing file changes "
               "nothing; opening is one undo step")
    t.pair("sets/stage-left.json"); t.pair("sets/stage-left-outputs.json")
    t.pair("sets/stage-left-mapping.json"); t.pair("stage-left")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    t.do("trim", -3.0)
    t.select("n1"); t.do("fill", -1, False)
    t.do("savepair", "stage-left")
    t.do("empty")
    t.do("openpair", "stage-left.json")
    t.do("empty")
    t.do("openpair", "stage-left-outputs.json")   # the outputs name: the pair
    t.do("openpair", "nowhere.json")               # missing: nothing changes
    t.do("undo")                                   # back to the empty map
    t.end()

    t = Script(out, "files_old_partial_and_refused",
               "an earlier editor's -mapping.json pair still opens; a map "
               "with no outputs file opens with none; an outputs file that is "
               "refused opens the map, says why, and is flagged")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    t.do("legacypair", "old"); t.do("maponly", "bare")
    t.do("badoutputs", "broken")
    t.do("empty"); t.do("openpair", "old.json")
    t.do("empty"); t.do("openpair", "bare.json")
    t.do("empty"); t.do("openpair", "broken.json")
    t.end()

    t = Script(out, "undo_redo",
               "undo and redo over whole-state snapshots. Refusals and cursor "
               "moves are never steps; a new action discards the redo steps; "
               "undoing a delete restores the node, its output and its "
               "bindings, renumbering and all")
    t.do("undo")                                # nothing yet
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    t.do("undo"); t.do("undo"); t.do("redo")
    t.do("place", (0.2004, 0.2))               # refused: not a step
    t.do("cycle")                               # not a step
    t.do("undo")                                # undoes the redone place
    t.do("place", (0.9, 0.9))                   # new action: redo is gone
    t.do("redo")
    t.select("n0"); t.do("remove")
    t.do("undo")                                # n0, its output, back
    t.select("n1"); t.do("move", "n1", (0.7, 0.3))
    t.do("undo")
    t.do("empty"); t.do("undo")                 # even a new map undoes
    t.end()

    t = Script(out, "history_limit",
               "beyond the limit the OLDEST step goes, never the newest",
               limit=3)
    for p in [(0.1, 0.1), (0.3, 0.1), (0.5, 0.1), (0.7, 0.1), (0.9, 0.1)]:
        t.do("place", p)
    for _ in range(4):
        t.do("undo")                            # three undo, the fourth can't
    t.end()

    t = Script(out, "chart_layout",
               "the fader layout. Changed ON PURPOSE in round 2: unused "
               "channels are slivers; bars narrow, and their gaps with them, "
               "to fit however many outputs; a label is the name if it fits, "
               "else the channel number, else nothing; a column at the right "
               "keeps the total on screen -- with thirty outputs it used to "
               "be drawn past the window's edge. Every bar's hit area takes "
               "in half the gap each side, for hover and click alike")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n1"); t.do("remove")          # channel 1 left unused
    t.chart(24, 502, 976, 118,
            probes=[("mid", 1),             # the sliver: hovered, not picked
                    ("mid", 2), ("edge", 2)])
    t.do("auto")
    for _ in range(28):
        t.do("newoutput")
    t.chart(24, 502, 976, 118, probes=[("mid", 17), ("edge", 29)])
    # The same thirty outputs in a larger font, as text scaled to a big
    # window would be: names give way to channel numbers.
    t.chart(24, 900, 1700, 220, probes=[("mid", 17)], cw=13.0, lh=26.0)
    t.end()

    t = Script(out, "chart_labels_ruler",
               "a hundred channels: too narrow for any label of its own, so "
               "the row is marked like a ruler, every fifth channel. Under "
               "the old bar-by-bar rule nothing at all was written; with "
               "thirty, some bars kept a name, others a number, others "
               "nothing -- the patchwork reported in use")
    t.do("auto")
    for _ in range(100):
        t.do("newoutput")
    t.chart(24, 502, 976, 118, probes=[("mid", 55)])
    t.end()

    t = Script(out, "chart_labels_names_without_numbers",
               "names that fit where channel numbers do not: n0 on channel "
               "100, reachable by making a hundred outputs, then a node, "
               "then removing the hundred. Every name fits, so names are "
               "shown; not every number does, so no number line beneath. "
               "The second row is the reverse: numbers fit, names do not")
    t.chart_of([("n0", 100)], 24, 502, 976, 118)
    t.chart_of([("a", 3), ("loudspeaker", 4)], 24, 502, 260, 118)
    t.end()

    t = Script(out, "chart_slivers",
               "ten nodes, the middle eight deleted: outputs on channels 0 "
               "and 9 only. Eight unused channels become slivers, so the two "
               "real bars keep their full width")
    for k in range(10):
        t.do("place", (0.05 + 0.09 * k, 0.5))
    t.select(*[f"n{k}" for k in range(1, 9)]); t.do("remove")
    t.chart(24, 502, 976, 118,
            probes=[("mid", 0), ("mid", 5), ("edge", 5), ("mid", 9),
                    ("silence",)])
    t.end()
    build_round3(out)
    build_levels(out)
    build_levels_b(out)
    build_levels_c(out)
    build_levels_d(out)
    build_listening(out)
    build_values(out)
    build_layout(out)
    build_overlap(out)
    build_curves(out)
    build_own(out)
    build_owners(out)
    build_received(out)
    build_renumber(out)
    build_cells(out)
    return out


def build_round3(out):
    t = Script(out, "derived_after_and_before",
               "d makes a derived output from the PICKED FADERS, after their "
               "faders; D one from the selected NODES, before them, as d "
               "did. Three nodes, each its own output; pick n0 and shift-"
               "pick n1, press d; select n2, press D")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("place", (0.5, 0.8))
    t.keys()
    t.do("pick", "n0"); t.do("toggleout", "n1")
    t.do("derivedafter")
    t.select("n2"); t.do("derived")
    t.keys()
    t.taps()
    t.contrib([("n0", 0.5), ("n2", 0.5)])
    out.append("# n1 removed with its node: the after-fed sum loses that")
    out.append("# source and stays, reading n0 alone")
    t.select("n1"); t.do("remove")
    t.do("undo"); t.do("undo")
    t.end()

    t = Script(out, "derived_after_needs_an_output",
               "an empty map has no faders to follow: d is refused and says "
               "why; D with nothing selected likewise")
    t.do("empty")
    t.keys()
    t.do("derivedafter")
    t.do("derived")
    t.end()

    t = Script(out, "rig_save_and_use",
               "save the outputs as a rig; make a second map with two of the "
               "speakers, placed differently, n0 trimmed differently; use the rig "
               "on it. Outputs, channels and trims come from the rig, in its "
               "order; bindings follow by name; the after-fed sum comes with "
               "the rig. One undo step")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("place", (0.5, 0.8))
    t.do("pick", "n0"); t.do("toggleout", "n1"); t.do("derivedafter")
    t.do("pick", "n1"); t.do("trim", -6.0)
    t.do("saverig", "room")
    t.do("saverig", "room-rig.json")
    t.do("empty")
    t.do("place", (0.5, 0.8)); t.do("place", (0.2, 0.2))
    # n1 picked LAST, so it is current but not first among the picked:
    # settling would make the first current, which is how a rig that lost
    # the current output once passed unseen (CI gate run, 3A-5)
    t.do("pick", "n0"); t.do("trim", -3.0); t.do("toggleout", "n1")
    out.append("# the rig brings n2 and the sum, n0's trim back to 0 dB, and")
    out.append("# n1's -6 dB; the bindings here stay as they are, and n1 --")
    out.append("# not the rig's first output -- stays the current one, with")
    out.append("# n0 still picked beside it")
    t.do("userig", "room")
    t.keys()
    t.do("undo")
    t.do("redo")
    t.end()

    t = Script(out, "rig_refused",
               "a rig that lacks an output of this map is refused, naming "
               "it, and nothing changes; so is a rig file that is not there")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("saverig", "pair")
    t.do("place", (0.5, 0.8))
    t.do("userig", "pair")
    t.do("userig", "nowhere")
    t.do("undo")
    t.end()

    t = Script(out, "rig_kind_mismatch",
               "the rig computes sum2 from outputs; this map fills sum2 from "
               "its nodes. Same name, same channel, different meaning: "
               "refused rather than quietly replaced")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("pick", "n0"); t.do("derivedafter")
    t.do("saverig", "kinds")
    t.do("empty")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.select("n0"); t.do("derived")
    t.do("userig", "kinds")
    t.end()



def build_levels(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-6: LEVELS IN THE EDITOR")
    out.append("#")
    out.append("# The model holds a 3D map and a current level. Output keys act")
    out.append("# on every level; binding keys on the current one. Every state")
    out.append("# past the first level also lists each level: its starting")
    out.append("# height, its bent nodes, its bindings (Z0, Z1, ...).")
    out.append("#" + "-" * 68)

    t = Script(out, "levels_new_and_switch",
               "the example map: n copies the level above, halfway to the "
               "next or a quarter beyond the top; front below. The new level "
               "becomes current. Up and down move between levels and stop "
               "at the ends; they are not undo steps, new levels are")
    t.do("example")
    t.do("levelup")
    t.keys()
    t.do("newlevel", 1)
    t.keys()
    t.do("newlevel", 1)
    t.do("levelup")
    t.do("leveldown")
    out.append("# front from the middle level: halfway down to the ground")
    t.do("newlevel", 0)
    t.do("leveldown")
    out.append("# front from the ground: a quarter below it")
    t.do("newlevel", 0)
    t.do("leveldown")
    t.do("undo"); t.do("undo"); t.do("redo")
    t.end()

    t = Script(out, "levels_bind_one_level",
               "three levels of the example map: binding, fill and clear on "
               "the middle level leave the others alone, and the link lines "
               "are the current level's")
    t.do("example")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.do("leveldown")
    t.select("front")
    t.do("pick", "rear"); t.do("bind")
    t.lines()
    t.do("fill", -1, False)
    t.marks()
    t.do("levelup")
    t.lines()
    t.marks()
    t.do("leveldown"); t.do("leveldown")
    t.select("O"); t.do("silence")
    t.keys()
    t.do("bindall")
    t.end()

    t = Script(out, "levels_raise",
               "y and h raise and lower the selected nodes on the current "
               "level, 0.05 a step or 0.01 fine, each landing on the next "
               "multiple of its step as fill does. Refused, all or nothing, "
               "naming the nodes, past the level above or below -- reaching "
               "it is a touch, allowed since 3B-2d")
    t.do("example")
    t.select("O")
    t.keys()
    t.do("raise", 1, False)
    out.append("# one level: nothing to reach, so a raise is allowed")
    t.do("raise", -1, False)
    t.do("newlevel", 1)
    t.do("leveldown")
    t.do("raise", 1, True); t.do("raise", 1, False)
    t.do("raise", 1, False); t.do("raise", 1, False); t.do("raise", 1, False)
    out.append("# O now at 0.2: the next coarse step reaches the level at 0.25,")
    out.append("# a touch, allowed; a fine step more would pass it, refused")
    t.do("raise", 1, False)
    t.do("raise", 1, True)
    t.select("O", "front", "right")
    out.append("# O touching, front and right at the start: O refuses, nobody moves")
    t.do("raise", 1, True)
    t.do("raise", -1, False)
    t.do("levelup")
    t.do("raise", -1, False)
    t.select("left"); t.do("raise", -1, False)
    t.do("undo")
    t.end()

    t = Script(out, "levels_new_level_blocked",
               "a new level is a copy of the current one, bends and all; one "
               "that would pass a level next to it is refused, naming the "
               "nodes")
    t.do("example")
    t.do("newlevel", 1)
    t.do("leveldown")
    t.select("O")
    for _ in range(4):
        t.do("raise", 1, False)
    out.append("# O at 0.2 on the ground; a copy at 0.125 puts it at 0.325,")
    out.append("# past the level at 0.25")
    t.do("newlevel", 1)
    t.do("newlevel", 0)
    t.do("levelup")
    t.do("newlevel", 1)
    t.end()

    t = Script(out, "levels_remove",
               "cmd-delete removes the current level; the one below becomes "
               "current. The only level cannot be removed")
    t.do("example")
    t.do("removelevel")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.select("front"); t.do("pick", "rear"); t.do("bind")
    t.do("leveldown")
    t.do("removelevel")
    t.keys()
    t.do("leveldown")
    t.do("removelevel")
    t.keys()
    t.do("undo"); t.do("undo")
    t.end()

    t = Script(out, "levels_mirror_example",
               "3B-6g2: a new level's copies mirror their level. On the "
               "example map the compass nodes own front, right, rear and left, "
               "so a new level makes front-2, right-2, rear-2, left-2 and no "
               "O-2, B-2, C-2 or D-2; removing the level takes them and "
               "leaves nothing behind")
    t.do("example")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.do("newlevel", 0)
    t.do("removelevel")
    t.do("newlevel", 1)
    t.do("undo"); t.do("undo")
    t.end()

    t = Script(out, "levels_mirror_hand",
               "3B-6g2: n0 feeds n1's output (and not its own), n1 feeds its "
               "own, n2 is silent. The new level makes n1-2 only: n0's copy "
               "feeds it, n1's copy feeds it, n2's copy stays silent. "
               "Removing the level takes n1-2 and nothing else")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2)); t.do("place", (0.5, 0.8))
    t.select("n0"); t.do("pick", "n1"); t.do("bind")
    t.do("pick", "n0"); t.do("bind")
    t.select("n2"); t.do("pick", "n2"); t.do("bind")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.end()

    t = Script(out, "levels_mirror_target",
               "3B-6g2: n0 feeds n1's output and n1 feeds nothing. The new "
               "level still makes n1-2, because n0's copy feeds it; n0-2 is "
               "not made and n1's copy is silent")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2)); t.do("place", (0.5, 0.8))
    t.select("n0"); t.do("pick", "n1"); t.do("bind")
    t.do("pick", "n0"); t.do("bind")
    t.select("n1"); t.do("pick", "n1"); t.do("bind")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.end()

    t = Script(out, "levels_mirror_foreign",
               "3B-6g2: n0 feeds only an output no node owns (made with o). "
               "As before, its copy feeds its own output n0-2 -- never left "
               "silent -- and the foreign output is not fed on the new level. "
               "Removing the level takes n0-2")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newoutput")
    t.select("n0"); t.do("bind")
    t.do("pick", "n0"); t.do("bind")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.end()

    t = Script(out, "levels_remove_keeps",
               "3B-6g2: removing a level takes the outputs its copies own, "
               "fed or not, but keeps one a node on another level feeds (n1-2, "
               "fed from level 1) and one an after-fed derived output uses "
               "(n0-2); n2-2, unfed, goes")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2)); t.do("place", (0.5, 0.8))
    t.do("newlevel", 1)
    t.select("n2"); t.do("pick", "n2-2"); t.do("bind")
    t.do("pick", "n0-2"); t.do("derivedafter")
    t.do("leveldown")
    t.select("n0"); t.do("pick", "n1-2"); t.do("bind")
    t.do("levelup")
    t.do("removelevel")
    t.end()

    t = Script(out, "levels_mirror_room",
               "3B-6g2: the room map's levels are as they were: a new level "
               "on it, and its removal")
    t.do("room")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.end()

    t = Script(out, "levels_nodes",
               "placing a node on a map with levels: it gets an output of its "
               "own on "
               "every level -- P, P-2, P-3 -- and it starts at each level's "
               "own height. "
               "Removing nodes takes their heights and bindings from every "
               "level; a node's own output stays while ANY level still feeds "
               "it")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.do("place", (0.5, 0.8))
    t.select("n2"); t.do("raise", -1, False)
    t.do("leveldown")
    t.select("n0"); t.do("pick", "n1"); t.do("bind")
    t.do("leveldown")
    t.select("n1"); t.do("remove")
    out.append("# n1's own outputs on the upper levels go; n1 itself stays: n0")
    out.append("# still feeds it on the middle level")
    t.select("n2"); t.do("remove")
    t.do("undo")
    t.end()

    t = Script(out, "levels_outputs",
               "outputs belong to every level: a new output, a trim, a "
               "derived output and a removal reach all of them; the removal "
               "counts each node that fed it on any level once")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 1)
    t.do("newoutput")
    t.select("n0"); t.do("bind")
    t.do("leveldown")
    t.select("n0", "n1"); t.do("bind")
    t.do("trim", -6.0)
    t.do("derivedafter")
    out.append("# removed from the upper level, where only n0 feeds it: n1 feeds")
    out.append("# it on the ground, so two nodes no longer reach it")
    t.do("levelup")
    t.do("removeoutput")
    t.end()

    t = Script(out, "shape_level",
               "3B-5d: a node's own place on a level. 5 and 6 bring the "
               "selected nodes in and out about their own centre on the "
               "current level, out and in undoing each other; x puts them "
               "back over their columns; t turns 'this level only' on, and "
               "a move then moves a node on that level alone; off, a move "
               "moves the column, every level's copy with it. What would "
               "turn a region over is refused. Outputs' places and the "
               "weights at a point follow the shape; undo, save and open "
               "keep it")
    for q in ((0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)):
        t.do("place", q)
    t.select("n0", "n1", "n2"); t.do("join")
    t.select("n0", "n2", "n3"); t.do("join")
    t.do("newlevel", 1)
    t.keys()
    out.append("# one node selected: nothing to bring in or out about")
    t.select("n2"); t.do("shape", 1, False)
    out.append("# the whole of level 2 out twice, in once, in a little")
    t.select("n0", "n1", "n2", "n3")
    t.keys()
    t.do("shape", 1, False); t.do("shape", 1, False)
    t.do("shape", -1, False); t.do("shape", -1, True)
    t.places()
    out.append("# half way up the wider level: weighed through the slice")
    t.weigh((0.3, 0.6), 0.125)
    out.append("# past the floor plan's edge: inside high up, outside low down")
    t.weigh((0.805, 0.5), 0.2)
    t.weigh((0.805, 0.5), 0.02)
    out.append("# two of them a little further; one back over its column")
    t.select("n1", "n2"); t.do("shape", 1, False)
    t.select("n1"); t.keys(); t.do("unshape")
    t.do("unshape")
    t.do("undo"); t.do("undo"); t.do("redo")
    out.append("# this level only: n2 moved on level 2 alone, then on level 1")
    t.do("thislevel")
    t.do("move", "n2", (0.95, 0.9))
    out.append("# dragged across the map: refused, and still where it was")
    t.do("move", "n2", (0.0, 0.0))
    t.do("leveldown")
    t.do("move", "n2", (0.75, 0.75))
    t.do("thislevel")
    out.append("# every level: n0's column moved -- each level's copy with it,")
    out.append("# as far off its column as it was")
    t.do("move", "n0", (0.25, 0.15))
    t.do("levelup")
    t.do("move", "n0", (0.1, 0.1))
    out.append("# a column the floor plan refuses; then one it takes")
    t.do("move", "n0", (0.9, 0.9))
    t.do("leveldown")
    t.do("move", "n2", (0.4, 0.45))
    t.places()
    out.append("# a new level takes the shape of the one it is copied from")
    t.do("levelup"); t.do("newlevel", 1)
    t.do("savepair", "shaped"); t.do("empty"); t.do("openpair", "shaped")
    t.weigh((0.5, 0.5), 0.3)
    t.end()

    t = Script(out, "shape_sound",
               "3B-5d: on a shaped map, heights, levels and regions are held "
               "sound. The top level is pushed half a map to the right, so "
               "the columns lean; a ramp raised under them is taken while "
               "it climbs less steeply than they lean, and refused once it "
               "would fold the map; so are the top level lowered, and a "
               "level copied in between. A region joined where it would be "
               "turned over on one level is refused. Each refusal leaves "
               "everything as it was")
    for q in ((0.1, 0.2), (0.4, 0.2), (0.4, 0.8), (0.1, 0.8)):
        t.do("place", q)
    t.select("n0", "n1", "n2"); t.do("join")
    t.select("n0", "n2", "n3"); t.do("join")
    t.do("newlevel", 1)
    t.do("thislevel")
    for n, q in (("n1", (0.7, 0.2)), ("n2", (0.7, 0.8)),
                 ("n0", (0.4, 0.2)), ("n3", (0.4, 0.8))):
        t.do("move", n, q)
    t.do("leveldown")
    t.select("n1", "n2")
    out.append("# the ramp: two steps are taken, the third would fold the map")
    t.do("raise", 1, False); t.do("raise", 1, False); t.do("raise", 1, False)
    out.append("# the top level lowered toward the ramp: refused")
    t.do("levelup"); t.do("steplevel", -1, False); t.do("steplevel", -1, False)
    t.do("steplevel", 1, False)
    out.append("# a level copied in between, under the leaning columns")
    t.do("leveldown"); t.do("newlevel", 1)
    out.append("# two new nodes, one moved across on the top level alone; the")
    out.append("# region they would make with n1 is turned over there")
    t.do("place", (0.2, 0.05)); t.do("place", (0.3, 0.1))
    t.do("levelup")
    t.do("move", "n5", (0.5, 0.6))
    t.select("n4", "n5", "n1"); t.do("join")
    t.do("thislevel")
    t.end()

    t = Script(out, "shape_on_the_map",
               "3B-5h: a shaped level stays on the map and on the grid. No "
               "node's place may leave the map -- 0 to 1 each way: 6 is "
               "refused whole once any node would, and so is a drag, on "
               "this level or by its column. With a grid on, 5 and 6 move "
               "by the grid: the farthest node one grid step, every node "
               "then on its nearest grid point; two on one point, or one "
               "onto another node, is refused. Nodes placed free stay where "
               "they are until they are brought in or out")
    out.append("# free: out by 5% until a corner would leave the map")
    for q in ((0.15, 0.15), (0.85, 0.15), (0.85, 0.85), (0.15, 0.85)):
        t.do("place", q)
    t.select("n0", "n1", "n2"); t.do("join")
    t.select("n0", "n2", "n3"); t.do("join")
    t.do("newlevel", 1)
    t.select("n0", "n1", "n2", "n3")
    for _ in range(8):
        t.do("shape", 1, False)
    out.append("# a drag off the map on this level; a column carrying the")
    out.append("# wider level off it; both refused, and one that stays on")
    t.do("thislevel")
    for n, q in (("n2", (1.05, 0.9)), ("n2", (0.9, 1.05)),
                 ("n0", (-0.05, 0.1)), ("n0", (0.1, -0.05))):
        t.do("move", n, q)
    t.do("thislevel")
    t.do("leveldown")
    t.do("move", "n2", (0.95, 0.9))
    t.do("move", "n2", (0.86, 0.86))
    out.append("# this level only: level 1's n2 moved where the wider level's")
    out.append("# copy could not follow -- taken, since only this level moves")
    t.do("thislevel"); t.do("move", "n2", (0.95, 0.9)); t.do("thislevel")
    t.end()

    t = Script(out, "shape_on_the_grid",
               "3B-5h: with a grid on, 5 and 6 move by the grid",
               grid=G.Lattice((0.1, 0.0), (0.0, 0.1)),
               spec=G.Lattice((0.1, 0.0), (0.0, 0.1)).spec())
    out.append("# a square of eight nodes on the square grid, two cells out")
    ring8 = ((0.3, 0.3), (0.5, 0.3), (0.7, 0.3), (0.7, 0.5),
             (0.7, 0.7), (0.5, 0.7), (0.3, 0.7), (0.3, 0.5))
    for q in ring8:
        t.do("place", q)
    t.do("place", (0.5, 0.5))
    for a, b in zip(range(8), list(range(1, 8)) + [0]):
        t.select(f"n{a}", f"n{b}", "n8"); t.do("join")
    t.do("place", (0.5, 0.2))
    t.do("newlevel", 1)
    out.append("# two of them out a step: n1 would land where n9 is")
    t.select("n1", "n5"); t.do("shape", 1, False)
    t.select("n9"); t.do("remove")
    t.select(*[f"n{i}" for i in range(8)])
    out.append("# out: every node a cell further, on grid points -- shift the")
    out.append("# same -- three times, to the map's edge; a fourth is refused")
    t.do("shape", 1, False); t.do("shape", 1, True); t.do("shape", 1, False)
    t.do("shape", 1, False)
    out.append("# in four times; a fifth would put two on one grid point")
    for _ in range(4):
        t.do("shape", -1, False)
    t.do("shape", -1, False)
    out.append("# two neighbours a cell apart: no room to come in")
    t.select("n0", "n1"); t.do("shape", -1, False)
    t.do("undo"); t.do("redo")
    t.places()
    t.end()

    t = Script(out, "shape_on_the_polar_grid",
               "3B-5h: on the polar grid a ring moves out and in a ring at a "
               "time, each node staying on its spoke",
               grid=G.Polar((0.5, 0.5), 0.1, 8, 0.0),
               spec=G.Polar((0.5, 0.5), 0.1, 8, 0.0).spec())
    for j in range(8):
        ang = j * math.pi / 4
        t.do("place", (0.5 + 0.2 * math.cos(ang), 0.5 + 0.2 * math.sin(ang)))
    t.do("place", (0.5, 0.5))
    for a, b in zip(range(8), list(range(1, 8)) + [0]):
        t.select(f"n{a}", f"n{b}", "n8"); t.do("join")
    t.do("newlevel", 1)
    t.select(*[f"n{i}" for i in range(8)])
    t.do("shape", 1, False); t.do("shape", 1, False)
    t.do("shape", -1, False)
    t.places()
    t.end()

    t = Script(out, "speaker_order",
               "3B-4b: s and S move the one picked output to the speaker "
               "before or after -- its channel down or up one -- and whoever "
               "is there, an output or a derived output, takes the channel it "
               "left; the first speaker is the end; a gap is stepped into; "
               "several picked is refused; undo puts both back; the levels "
               "follow")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2)); t.do("place", (0.5, 0.8))
    t.do("pick", "n0")
    out.append("# n0 is on the first speaker: s is refused, nothing changes")
    t.do("channel", -1)
    out.append("# S: n0 and n1 change places")
    t.do("channel", 1)
    t.do("channel", 1)
    out.append("# a step past the last output: channel 3, nobody there")
    t.do("channel", 1)
    t.do("channel", -1)
    t.do("undo"); t.do("undo"); t.do("redo")
    out.append("# a derived output is on a channel too, and changes places")
    t.select("n1", "n2"); t.do("derived")
    t.do("pick", "n2")
    t.do("channel", 1)
    t.do("channel", 1)
    out.append("# two picked: refused")
    t.do("toggleout", "n1")
    t.do("channel", 1)
    out.append("# a second level's outputs, and what the point sends there")
    t.do("pick", "n1")
    t.do("newlevel", 1)
    t.do("pick", "n0-2"); t.do("channel", -1)
    t.do("savepair", "order"); t.do("empty"); t.do("openpair", "order")
    t.end()

    t = Script(out, "levels_files",
               "a map with three levels, one bent, saved and opened again: "
               "every level, its heights and its bindings come back; the "
               "first level is current")
    t.do("example")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.select("O"); t.do("raise", 1, False)
    t.select("front"); t.do("pick", "rear"); t.do("bind")
    t.do("savepair", "forest")
    t.do("empty")
    t.do("openpair", "forest.json")
    t.end()

    t = Script(out, "levels_rig",
               "a rig used on a map with levels moves every level onto it: "
               "each keeps its own bindings, by name")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("place", (0.5, 0.8))
    t.do("pick", "n0"); t.do("trim", -6.0)
    t.do("saverig", "room")
    t.do("empty")
    t.do("place", (0.8, 0.2)); t.do("place", (0.2, 0.2))
    out.append("# auto-output off: the new level shares the first's outputs")
    t.do("auto")
    t.do("newlevel", 1)
    t.select("n0"); t.do("pick", "n1"); t.do("bind")
    t.do("userig", "room")
    t.do("undo")
    out.append("# auto-output on: a new level brings outputs the rig lacks")
    t.do("auto")
    t.do("newlevel", 1)
    t.do("userig", "room")
    t.end()

    t = Script(out, "levels_listening",
               "audition in three dimensions: it starts on the current "
               "level under the point; up and down glide it through the "
               "levels and past them. The chart is handed what reaches the "
               "room there, and the column of dots places the listening "
               "mark between the levels it lies between, or past the ends, "
               "greyed, outside")
    t.do("example")
    w = [("O", 0.5), ("front", 0.25), ("right", 0.25)]
    out.append("# one level: z changes nothing, and there are no dots")
    t.hear(w, 0.0); t.hear(w, 3.0)
    t.keys(aud=True)
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.do("leveldown")
    t.select("front"); t.do("pick", "rear"); t.do("bind")
    t.do("levelup")
    t.select("O"); t.do("raise", -1, False)
    t.do("leveldown")
    t.clear_sel()
    z = t.start_z(w)
    t.hear(w, z)
    for _ in range(6):
        z = t.glide(z, +1, False, 0.25)
        t.hear(w, z)
    out.append("# past the top level: outside, silent, the mark greyed above")
    z = t.glide(z, +1, False, 1.0)
    t.hear(w, z)
    t.hear(w, -0.1)
    t.hear(w, 0.3, listening=False)
    out.append("# the selection's part, from every level it is heard on")
    t.select("front", "O")
    t.hear(w, 0.3)
    t.hear([("A", 0.25), ("B", 0.25), ("C", 0.25), ("D", 0.25)], 0.4,
           top=10.0, bottom=130.0)
    t.keys(aud=True)
    t.keys(aud=False)
    z = t.glide(0.6, -1, True, 2.0)
    out.append("# on the top level O is lowered: audition starts under the point,")
    out.append("# on the level as bent, not at its starting height")
    t.do("levelup")
    t.start_z(w)
    t.end()



def build_levels_b(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-6b: A LEVEL GONE TO BY ITS DOT, AND MOVED WHOLE")
    out.append("#" + "-" * 68)

    t = Script(out, "levels_go_and_move",
               "a click on a dot goes to that level (not an undo step); "
               "moving a level moves its start and every node on it, bends "
               "kept, and makes it current -- one undo step, refused where a "
               "node or its start would pass a neighbour; reaching one is a "
               "touch, allowed since 3B-2d")
    t.do("example")
    t.keys()
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.keys()
    t.do("golevel", 0)
    t.do("golevel", 1)
    t.select("O"); t.do("raise", 1, False); t.do("raise", 1, False)
    out.append("# O at 0.35 on the middle level; the top starts at 0.5: at 0.45")
    out.append("# O would pass the top's O, refused; at 0.4 it touches it")
    t.do("movelevel", 1, 0.45)
    t.do("movelevel", 1, 0.4)
    t.do("movelevel", 1, 0.3)
    t.do("movelevel", 1, 0.1)
    t.do("movelevel", 1, -0.1)
    out.append("# its start would pass the ground's, though no node touches")
    t.do("golevel", 0)
    t.select("O", "front", "right", "rear", "left", "A", "B", "C", "D")
    for _ in range(5):
        t.do("raise", -1, False)
    t.do("movelevel", 1, -0.05)
    t.do("movelevel", 2, 2.0)
    t.do("undo"); t.do("undo")
    t.end()

    t = Script(out, "levels_step",
               "i and k move the current level 0.05 (shift 0.01), landing on "
               "the next multiple as heights do")
    t.do("example")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.do("leveldown")
    t.do("steplevel", 1, False)
    t.do("steplevel", 1, True)
    t.do("steplevel", -1, False)
    for _ in range(4):
        t.do("steplevel", -1, False)
    t.do("steplevel", 1, True)
    t.end()

    t = Script(out, "levels_drag",
               "dragging a dot: a gap between dots is a quarter of the map, "
               "in steps of 0.01, stopping AT a neighbour, touching (0.01 "
               "short of it before 3B-2d); and which dot a click is on")
    t.do("example")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.select("O"); t.do("raise", -1, False)
    t.drag_level(1, 0.0, 60.0)
    t.drag_level(1, 12.0, 60.0)
    t.drag_level(1, -13.0, 60.0)
    t.drag_level(1, 200.0, 60.0)
    out.append("# up a whole gap: O on the top level is only 0.2 above, so it")
    out.append("# stops at 0.45, where O touches the top's O")
    t.drag_level(1, -60.0, 60.0)
    t.drag_level(2, 70.0, 60.0)
    t.drag_level(2, -500.0, 60.0)
    t.drag_level(0, 40.0, 60.0)
    t.dot_at(500.0, 100.0, 10.0, 100.0, 500.0)
    t.dot_at(503.0, 61.0, 10.0, 100.0, 500.0)
    t.dot_at(500.0, 17.0, 10.0, 100.0, 500.0)
    t.dot_at(520.0, 55.0, 10.0, 100.0, 500.0)
    t.dot_at(500.0, 80.0, 10.0, 100.0, 500.0)
    t.end()



def build_levels_c(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-6c: HEIGHTS MATCHED TO THE FIRST NODE, OR FLATTENED")
    out.append("#" + "-" * 68)

    t = Script(out, "levels_match",
               "m gives the selected nodes the height, on the current level, "
               "of the node selected FIRST; M puts them back at the level's "
               "start. All or nothing, refused where a node would pass a "
               "level next to it -- touching it is allowed. A box has no "
               "first node")
    t.do("example")
    t.do("newlevel", 1); t.do("newlevel", 1)
    t.do("leveldown")
    t.select("O")
    t.keys()
    t.do("match")
    for _ in range(3):
        t.do("raise", 1, False)
    t.select("front"); t.do("raise", -1, False)
    out.append("# on the middle level (0.25): O at 0.4, front at 0.2")
    t.select("front", "O", "right")
    t.keys()
    t.do("match")
    t.do("match")
    t.do("undo")
    t.select("O", "front", "right")
    t.do("match")
    t.box("O", "rear")
    t.do("match")
    t.do("flatten")
    t.do("flatten")
    out.append("# front and right at 0.4 on the middle; the top's front lowered to 0.45, and")
    out.append("# right raised to 0.45 here: front matched to right touches the top's front --")
    out.append("# allowed since 3B-2d")
    t.do("levelup")
    t.select("front"); t.do("raise", -1, False)
    t.do("leveldown")
    t.select("right"); t.do("raise", 1, False)
    t.select("right", "front")
    t.do("match")
    out.append("# right a step higher, to 0.5, touching the top's right: front matched to it")
    out.append("# would pass the top's front -- refused, and neither moves")
    t.select("right"); t.do("raise", 1, False)
    t.select("right", "front")
    t.do("match")
    t.select("front")
    t.do("flatten")
    out.append("# the top's left down to 0.2, the middle's left down to 0.1: back to")
    out.append("# the middle's start (0.25) would pass the top's left")
    t.select("left")
    for _ in range(3):
        t.do("raise", -1, False)
    t.do("levelup")
    for _ in range(6):
        t.do("raise", -1, False)
    t.do("leveldown")
    t.do("flatten")
    t.end()


def build_levels_d(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-6d: EACH LEVEL PUTS OUT ITS OWN NUMBERS")
    out.append("#")
    out.append("# With auto-output on, a new level's nodes each get an output of")
    out.append("# their own -- front-2, right-2 -- on the next free channels; what each")
    out.append("# sent to outputs goes to that one, its silence stays. What the")
    out.append("# outputs drive is up to what they are connected to.")
    out.append("#" + "-" * 68)

    t = Script(out, "levels_own_outputs",
               "a new level's own outputs: named after the node and the level "
               "it was made as, kept unique with _2; fills and silence carry "
               "over; with auto-output off the level shares the outputs it "
               "was copied from. Removing a level takes the outputs only it "
               "used")
    t.do("example")
    t.do("newlevel", 1)
    t.do("leveldown")
    out.append("# n from the ground with level 2 there: halfway, and the new")
    out.append("# level is level 2 now -- its names are taken, so _2")
    t.do("newlevel", 1)
    t.do("auto")
    t.do("newlevel", 1)
    t.do("removelevel")
    t.do("removelevel")
    t.do("undo")
    out.append("# deleting O takes its own outputs on every level, O-2_2 too")
    t.select("O")
    t.do("remove")
    t.end()

    t = Script(out, "levels_own_outputs_links",
               "3B-6g2 follow-up: an own output kept unique with _2 (front-2_2) "
               "still belongs to its node. On the example map: a level, back "
               "down, another above it -- its names are taken, so _2. (a) with "
               "O selected there, the lines run from O to the compass nodes; "
               "(b) a further level copied from that one: O's copy feeds the "
               "compass nodes' copies and no output of its own, so the lines "
               "are the same and no line names O itself")
    t.do("example")
    t.do("newlevel", 1)
    t.do("leveldown")
    t.do("newlevel", 1)
    t.select("O"); t.lines()                # (a) on the level with front-2_2
    t.select("C"); t.lines()
    t.select("front"); t.lines()
    t.do("newlevel", 1)                     # (b) copied from that level
    t.select("O"); t.lines()
    t.select("C"); t.lines()
    t.select("front"); t.lines()
    t.end()



def build_values(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-7: NODE VALUES")
    out.append("#")
    out.append("# A named number each node carries on each level; what it means")
    out.append("# is up to what reads it. U lists the values (name:lo:hi:fallback),")
    out.append("# X<k> each level's numbers that differ from the fallback.")
    out.append("#" + "-" * 68)

    t = Script(out, "values_made_and_named",
               "g makes a value from a typed line -- a name, or a name and its "
               "range; z renames or re-ranges the current one, bringing every "
               "number inside; j cycles; G removes. Refused: no name, a name "
               "taken, a range that is not two numbers low then high")
    t.do("example")
    t.keys()
    t.do("newvalue", "")
    t.do("newvalue", "reverb")
    t.keys()
    t.do("newvalue", "reverb")
    t.do("newvalue", "distance 0 10")
    t.do("newvalue", "x 1")
    t.do("newvalue", "x 5 2")
    t.do("newvalue", "x a b")
    t.do("newvalue", "x 0 1 2")
    out.append("# a range below zero: every node starts at its bottom, -1")
    t.do("newvalue", "pan -1 1")
    t.do("pickvalue", 1)
    t.do("pickvalue", -1)
    t.do("pickvalue", -1)
    t.value_line()
    t.do("editvalue", "distance 0 10")
    t.select("O", "front")
    t.do("stepvalue", 1, False)
    t.do("stepvalue", 1, True)
    t.select("front")
    t.do("stepvalue", -1, False)
    t.do("editvalue", "far 0 4")
    t.value_line()
    out.append("# narrowed to 1..2: O at 0.6 and front at 0.5 come up to 1, and so")
    out.append("# does the fallback every other node reads")
    t.do("editvalue", "far 1 2")
    t.do("editvalue", "reverb 0 1")
    t.do("editvalue", "far 2 1")
    t.do("removevalue")
    t.do("undo")
    t.do("pickvalue", 1)
    t.do("removevalue")
    t.do("removevalue")
    t.keys()
    t.do("removevalue")
    t.do("undo"); t.do("undo")
    t.end()

    t = Script(out, "values_stepped",
               "; and ' step the selected nodes' current value by a twentieth "
               "of its range (a hundredth with shift), landing on the next "
               "multiple, held inside the range")
    t.do("example")
    t.do("newvalue", "distance 0 10")
    t.keys()
    t.select("O", "front", "right")
    t.keys()
    t.do("stepvalue", 1, False)
    t.select("O")
    t.do("stepvalue", 1, True)
    t.select("O", "front", "right")
    out.append("# O at 0.6, front and right at 0.5: each to its next multiple of 0.5")
    t.do("stepvalue", 1, False)
    t.do("stepvalue", -1, False)
    for _ in range(3):
        t.do("stepvalue", -1, False)
    t.select("left")
    for _ in range(21):
        t.do("stepvalue", 1, False)
    out.append("# left at the top, O at the bottom: each a fine step its own way")
    t.select("O", "left")
    t.do("stepvalue", -1, True)
    t.do("stepvalue", 1, True)
    t.end()

    t = Script(out, "values_levels_and_files",
               "values are set on the current level; a new level copies them; "
               "deleting a node takes its numbers; the value at the listening "
               "point reads them through the 3D weights, and outside the map "
               "is each value's fallback; a pair saved and opened keeps them")
    t.do("example")
    t.do("newvalue", "bright")
    t.do("newvalue", "far 0 10")
    t.do("pickvalue", -1)
    t.select("O", "front")
    for _ in range(4):
        t.do("stepvalue", 1, False)
    t.do("newlevel", 1)
    t.select("O")
    for _ in range(10):
        t.do("stepvalue", 1, False)
    w = [("O", 0.5), ("front", 0.25), ("right", 0.25)]
    t.values_at(w, 0.0)
    t.values_at(w, 0.125)
    t.values_at(w, 0.25)
    t.values_at(w, 0.4)
    t.do("savepair", "lit")
    t.do("empty")
    t.do("openpair", "lit.json")
    t.select("front")
    t.do("remove")
    t.end()

    t = Script(out, "values_typing",
               "what each key does to the typing line: printable keys add, up "
               "to 40; backspace and delete take the last away; return ends it "
               "to be made, escape unmade; other keys are ignored")
    t.type_keys("", [ord(c) for c in "reverb"] + [13])
    t.type_keys("", [ord(c) for c in "distx"] + [8] + [ord(c) for c in " 0 10"]
                + [13])
    t.type_keys("far 0 4", [127, 127, ord("9")])
    t.type_keys("", [ord("a"), 27, ord("b")])
    t.type_keys("", [357, 9, ord("q")])
    t.type_keys("", [ord("x")] * 45)
    t.end()



def build_overlap(out):
    """3B-6c-2b: the editor never makes regions share area. Overlap is decided
    by tests/ref/overlap_oracle.py; touching is allowed."""
    square = G.Lattice((0.1, 0.0), (0.0, 0.1))

    def at(t, x, y):
        for nm, p in t.ed.nodes:
            if abs(p[0] - x) < 1e-6 and abs(p[1] - y) < 1e-6:
                return nm
        raise AssertionError(f"no node at {x} {y}")

    def twins(t, gap_x):
        """Two squares side by side: A (n0-n3) on the left, B (n4-n7) on
        the right, starting at gap_x."""
        for p in [(0.1, 0.1), (0.4, 0.1), (0.4, 0.4), (0.1, 0.4),
                  (gap_x, 0.1), (0.8, 0.1), (0.8, 0.4), (gap_x, 0.4)]:
            t.do("place", p)
        t.select("n0", "n1", "n2", "n3"); t.do("join")
        t.select("n4", "n5", "n6", "n7"); t.do("join")

    t = Script(out, "overlap_place",
               "3B-6c-2b: a node may not be placed strictly inside a region, "
               "on any level; on an edge it may. The node lands at the same "
               "x, y on every level, so a place inside a LARGER region on "
               "another level is refused too, and says which level")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]:
        t.do("place", p)
    t.box("n0", "n1", "n2", "n3"); t.do("join")
    out.append("# inside: refused; on an edge: allowed")
    t.do("place", (0.5, 0.5))
    t.do("place", (0.8, 0.5))
    t.do("place", (0.5, 0.2))
    out.append("# level 2 opened out five times: its region reaches x = 0.117")
    t.do("newlevel", 1)
    t.box("n0", "n1", "n2", "n3")
    for _ in range(5):
        t.do("shape", 1, False)
    out.append("# x = 0.15 is outside level 1's region and inside level 2's")
    t.do("place", (0.15, 0.5))
    t.do("place", (0.05, 0.5))
    t.end()

    t = Script(out, "overlap_join",
               "3B-6c-2b: a join that would share area with a region is "
               "refused whole, naming both; one that shares an edge, or only "
               "a corner, is taken")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8),
              (0.5, 0.05), (0.95, 0.5)]:
        t.do("place", p)
    t.box("n0", "n1", "n2", "n3"); t.do("join")
    out.append("# below the square, on its bottom edge: shares the edge only")
    t.select("n0", "n1", "n4"); t.do("join")
    out.append("# across the square: refused")
    t.select("n0", "n2", "n4"); t.do("join")
    out.append("# beyond its right edge: taken")
    t.select("n1", "n2", "n5"); t.do("join")
    t.end()

    t = Script(out, "overlap_cells_refused_whole",
               "3B-6c-2b: F joins every whole cell or none. A triangle laid "
               "over half of a 2 x 2 block: the cells it overlaps refuse F "
               "whole, and no cell is joined", grid=square, spec=square.spec())
    t.do("layoutnodes", (0.5, 0.5), 3, False)
    t.select(at(t, 0.4, 0.4), at(t, 0.6, 0.4), at(t, 0.6, 0.6)); t.do("join")
    t.select(*[nm for nm, _ in t.ed.nodes]); t.do("joincells", False)
    out.append("# the triangle taken away: the same F joins all four")
    t.select(at(t, 0.4, 0.4), at(t, 0.6, 0.4), at(t, 0.6, 0.6)); t.do("unjoin")
    t.select(*[nm for nm, _ in t.ed.nodes]); t.do("joincells", False)
    t.end()

    polar2 = G.Polar((0.5, 0.5), 0.1, 2, 0.0)
    t = Script(out, "overlap_cell_will_not_join",
               "3B-6c-2b: a grid cell that cannot be a region (two spokes put "
               "the centre and both spoke points on one line) refuses F with "
               "the cell and the reason; it is not dropped quietly",
               grid=polar2, spec=polar2.spec())
    for p in [(0.5, 0.5), (0.6, 0.5), (0.4, 0.5)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("joincells", False)
    t.end()

    t = Script(out, "overlap_layout_refused_whole",
               "3B-6c-2b: l over an existing region is refused whole: a thin "
               "triangle between grid rows, none of the block's nodes inside "
               "it but its cells across it, and no node is left behind")
    for p in [(0.42, 0.45), (0.58, 0.45), (0.5, 0.47)]:
        t.do("place", p)
    t.select("n0", "n1", "n2"); t.do("join")
    t.grid = square
    out.append(f"GRID {square.spec()}")
    t.do("layout", (0.5, 0.5), 3, False)
    out.append("# the nodes alone, with none inside the triangle: taken")
    t.do("layoutnodes", (0.5, 0.5), 3, False)
    t.end()

    t = Script(out, "overlap_move_plain",
               "3B-6c-2b: a move that carries a corner into a neighbour is "
               "refused and nothing moves; short of it, taken")
    twins(t, 0.5)
    t.do("move", "n1", (0.45, 0.1))
    t.do("move", "n1", (0.6, 0.1))
    t.do("move", "n4", (0.3, 0.1))
    t.end()

    t = Script(out, "overlap_move_levels",
               "3B-6c-2b: on a map of two levels, B opened out on level 2 "
               "reaches x = 0.428. Moving A's corner n1 to x = 0.47 by "
               "column puts it into B on level 2 only: refused, naming "
               "level 2. With 'this level only' on, level 2 refuses it the "
               "same; on level 1 the same move is taken, and level 2 keeps "
               "n1 where it was")
    twins(t, 0.5)
    t.do("newlevel", 1)
    t.select("n4", "n5", "n6", "n7")
    for _ in range(8):
        t.do("shape", 1, False)
    t.do("move", "n1", (0.47, 0.1))
    t.do("thislevel")
    t.do("move", "n1", (0.47, 0.1))
    t.do("leveldown")
    t.do("move", "n1", (0.47, 0.1))
    t.places()
    t.end()

    t = Script(out, "overlap_shape",
               "3B-6c-2b: 6 on a whole level only scales every region about "
               "one centre, so it is never refused for overlap; on part of a "
               "level it can push a region into a neighbour, and is refused "
               "there")
    twins(t, 0.42)
    t.do("newlevel", 1)
    t.select("n0", "n1", "n2", "n3", "n4", "n5", "n6", "n7")
    for _ in range(3):
        t.do("shape", 1, False)
    out.append("# back over their columns, then A alone: out twice, then "
               "into B")
    t.do("unshape")
    t.select("n0", "n1", "n2", "n3")
    for _ in range(3):
        t.do("shape", 1, False)
    t.end()

    t = Script(out, "overlap_old_map",
               "3B-6c-2b: a map file from before the editor refused overlap "
               "(tests/fixtures/map3_overlap_old.json) opens, says so in "
               "red, takes an edit that adds no overlap -- even one that "
               "moves a node of the overlapping pair -- refuses one that "
               "adds a new overlap, and unjoins")
    t.do("fixture", "map3_overlap_old", "overlap_old")
    t.do("openpair", "overlap_old")
    t.overlaps()
    t.select("n8"); t.do("move", "n8", (0.07, 0.93))
    t.do("move", "n6", (0.9, 0.95))
    out.append("# a new overlap on an old map is still refused")
    t.select("n8", "n0", "n1"); t.do("join")
    t.select("n0", "n1", "n2", "n3"); t.do("unjoin")
    t.overlaps()
    t.end()

    t = Script(out, "overlap_builtin_maps",
               "3B-6c-2b: the three built-in maps have no region sharing "
               "area with another, on any level")
    for op in ("example", "room", "octahedron"):
        t.do(op)
        t.overlaps()
    t.end()


def build_layout(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-8: A RING OR A BLOCK IN ONE STEP")
    out.append("#" + "-" * 68)

    polar = G.Polar((0.5, 0.5), 0.1, 8, 0.0)
    t = Script(out, "layout_ring",
               "l on the polar grid: a ring on the ring nearest the point, one "
               "node per spoke, numbered clockwise from the spoke nearest the "
               "front, joined as one region, each with its own outputs -- on "
               "every level. Refused at the centre, off the map, or on a node",
               grid=polar, spec=polar.spec())
    t.keys(grid="polar")
    t.do("newlevel", 1)
    t.do("layout", (0.52, 0.79), 1, False)
    t.do("layout", (0.5, 0.82), 1, False)
    t.do("layout", (0.51, 0.49), 1, False)
    # 3B-6c-2b: rings on one grid nest, and nested regions overlap: each ring
    # is undone before the next goes down
    t.do("undo")
    t.do("layout", (0.5, 0.95), 1, False)
    t.do("undo")
    out.append("# the outermost ring that fits: radius 0.5 touches the edges")
    t.do("layout", (0.5, 1.0), 1, False)
    t.do("undo")
    t.do("layout", (0.5, 1.08), 1, False)
    t.do("layout", (0.62, 0.5), 1, False)
    t.end()

    tilted = G.Polar((0.5, 0.5), 0.1, 8, math.pi / 8)
    t = Script(out, "layout_ring_tilted",
               "with the spokes tilted so two are equally near the front, the "
               "ring starts at the one just right of it",
               grid=tilted, spec=tilted.spec())
    t.do("layout", (0.5, 0.7), 1, False)
    t.end()

    square = G.Lattice((0.1, 0.0), (0.0, 0.1))
    t = Script(out, "layout_block",
               "l on the square grid: an n x n block centred on the grid point "
               "nearest the point, numbered row by row from the front-left, "
               "joined as squares; refused off the map or on a node; nothing "
               "on the free grid",
               grid=square, spec=square.spec())
    t.do("layout", (0.49, 0.52), 3, False)
    t.do("layout", (0.5, 0.5), 3, False)
    t.do("layout", (0.21, 0.19), 4, False)
    t.do("layout", (0.11, 0.19), 4, False)
    t.do("layout", (0.05, 0.05), 4, False)
    t.do("layout", (0.8, 0.8), 2, False)
    t.end()

    out.append("# 3A-9: [ ] set how many rings deep, from the one pointed at")
    out.append("# inward; reaching the centre, it is joined to the centre")
    t = Script(out, "layout_rings",
               "l on the polar grid with a depth: that many rings from the one "
               "nearest the point inward, outermost first, joined as four-sided "
               "pieces between rings and the innermost ring whole -- or, when "
               "they reach it, the centre last, joined to the innermost ring "
               "as triangles. Refused past the centre",
               grid=polar, spec=polar.spec())
    t.do("layout", (0.5, 0.8), 2, False)
    t.do("undo")
    t.do("layout", (0.5, 0.71), 3, False)
    t.do("undo")
    t.do("layout", (0.5, 0.8), 4, False)
    t.do("undo")
    t.do("layout", (0.5, 0.8), 5, False)
    t.do("layout", (0.62, 0.5), 3, False)
    t.do("layout", (0.62, 0.5), 2, False)
    t.end()

    tri = G.Lattice((0.1, 0.0), (0.05, 0.08660254))
    t = Script(out, "layout_triangles",
               "3A-9: on the triangular grid an upright triangle that grows "
               "as triangles -- 3 nodes, then a diamond of 4, then 6, then the "
               "next row's inner points (8), then its corners (10), and on to "
               "36 -- placed so its middle is nearest the point, numbered row "
               "by row from its point, joined as small triangles",
               grid=tri, spec=tri.spec())
    t.do("layout", (0.22, 0.83), 1, True)
    t.do("layout", (0.52, 0.81), 2, True)
    t.do("layout", (0.8, 0.8), 3, True)
    t.do("layout", (0.25, 0.37), 4, True)
    t.do("layout", (0.7, 0.33), 5, True)
    t.do("undo"); t.do("undo"); t.do("undo"); t.do("undo"); t.do("undo")
    t.do("layout", (0.49, 0.47), 13, True)
    t.do("undo")
    t.do("layout", (0.2, 0.2), 13, True)
    t.end()

    t = Script(out, "layout_free",
               "on the free grid there is nothing to lay out on")
    t.keys(grid="free")
    t.do("layout", (0.5, 0.5), 3, False)
    t.end()


def main():
    out = build()
    path = "tests/vectors/editor.vec"
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    scripts = sum(1 for l in out if l.startswith("EDIT "))
    steps = sum(1 for l in out if l.startswith("DO "))
    print(f"wrote {path}")
    print(f"  {scripts} scripts, {steps} checked steps")
    return 0



def build_curves(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-9: THE CURVES ON EVERY LEVEL")
    out.append("#")
    out.append("# A new level copies the links between nodes as a pattern: A to")
    out.append("# B's output is A to B-2 on level 2. A line is drawn to the node")
    out.append("# an output belongs to, so B-2's line lands on B.")
    out.append("#" + "-" * 68)

    t = Script(out, "curves_on_levels",
               "a new level keeps the links between nodes, pointed at the "
               "level's own outputs, weights kept; the curves are drawn on "
               "every level, to the node whose output it is")
    t.do("empty")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.select("n0")
    t.do("pick", "n1")
    t.do("bind")
    t.lines()
    out.append("# level 2: n0 sends to n0-2 and n1-2, as it sent to n0 and n1")
    t.do("newlevel", 1)
    t.lines()
    out.append("# a node placed on level 2, bound on level 2 to n0-2: its line")
    out.append("# lands on n0; on level 1 it has none")
    t.do("place", (0.5, 0.8))
    t.select("n2")
    t.do("pick", "n0-2")
    t.do("bind")
    t.lines()
    t.select("n0")
    t.lines()
    t.do("leveldown")
    t.select("n2")
    t.lines()
    t.end()


def build_own(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-10: c GIVES A NODE BACK ITS OWN OUTPUT, C SILENCES IT")
    out.append("#")
    out.append("# c: every binding on this level gone but the node's own output,")
    out.append("# at full fill, as when placed -- made if it has none and")
    out.append("# auto-output is on. C: silent on purpose.")
    out.append("#" + "-" * 68)

    t = Script(out, "own_output_and_silence",
               "c puts the selected nodes back to their own output on this "
               "level, fill 100%, links to other nodes dropped; C makes them "
               "silent; c brings a silent node back; on a level past the "
               "first its own output is P-2")
    t.do("empty")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.select("n0")
    t.do("pick", "n1"); t.do("bind")
    t.do("fill", -1, False)
    t.keys()
    t.do("clear")
    t.do("silence")
    t.keys()
    t.do("clear")
    out.append("# level 2: its own output there is n0-2")
    t.do("newlevel", 1)
    t.do("silence")
    t.do("clear")
    out.append("# its own output removed: c makes it again")
    t.do("pick", "n0-2"); t.do("removeoutput")
    t.do("clear")
    out.append("# auto-output off: c makes nothing; a node without one is named")
    t.do("pick", "n1-2"); t.do("removeoutput")
    t.do("auto")
    t.select("n1")
    t.do("clear")
    t.select("n0", "n1")
    t.do("silence")
    t.do("clear")
    out.append("# level 1 still has n1's own output")
    t.do("leveldown")
    t.select("n1")
    t.do("silence")
    t.do("clear")
    t.end()


def build_owners(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3B-6i-1: EACH OUTPUT RECORDS ITS OWNER")
    out.append("#")
    out.append("# OWNERS lists each output as output>node@level (level from 1),")
    out.append("# output>- for none, output>node@- for a node with no level.")
    out.append("# The reference keeps its own record, changed by its own")
    out.append("# operations; only a map just opened, and the outputs a rig")
    out.append("# adds, are worked out from names and bindings.")
    out.append("#" + "-" * 68)

    t = Script(out, "owners_builtin_maps",
               "3B-6i-1: each built-in map: outputs named for a node belong "
               "to it, on the level the names say")
    for op in ("example", "room", "octahedron"):
        t.do(op)
        t.owners()
    t.end()

    t = Script(out, "owners_placing",
               "3B-6i-1: a placed node's own outputs belong to it, one per "
               "level; with auto-output off a node has none; an output made "
               "with o belongs to no node")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.owners()
    t.do("newlevel", 1)
    t.do("place", (0.5, 0.8))
    t.owners()
    t.do("auto")
    t.do("place", (0.5, 0.5))
    t.owners()
    t.do("auto")
    t.do("newoutput")
    t.owners()
    t.do("undo")
    t.owners()
    t.end()

    polar = G.Polar((0.5, 0.5), 0.1, 8, 0.0)
    t = Script(out, "owners_layout",
               "3B-6i-1: a ring laid out on two levels: every node's outputs "
               "belong to it on each level",
               grid=polar, spec=polar.spec())
    t.do("newlevel", 1)
    t.do("layout", (0.5, 0.82), 1, False)
    t.owners()
    t.end()

    t = Script(out, "owners_levels_above_and_below",
               "3B-6i-1: a level above, then one BELOW it: n0-2 moves to "
               "level 3 and the new level's output is n0-2_2, on level 2; "
               "then each level removed, and undone")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 1)
    t.owners()
    t.do("newlevel", 0)
    t.owners()
    out.append("# the new level 2 goes: its outputs go, n0-2 comes down to 2")
    t.do("removelevel")
    t.owners()
    t.do("undo")
    t.owners()
    t.do("golevel", 2)
    out.append("# level 3 goes, its nodes silent: n0-2 and n1-2 are named for")
    out.append("# level 2 but are level 3's, fed or not, and go with it")
    t.select("n0", "n1"); t.do("silence")
    t.do("removelevel")
    t.owners()
    t.do("undo"); t.do("redo")
    t.owners()
    t.end()

    t = Script(out, "owners_level_below_first",
               "3B-6i-1: a level BELOW level 1: the plain names n0 and n1 "
               "now belong to level 2, and the new level's are n0-1, n1-1")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 0)
    t.owners()
    t.do("removelevel")
    t.owners()
    t.end()

    t = Script(out, "owners_level_removed_output_kept",
               "3B-6i-1: a level removed whose output another node still "
               "feeds: the output stays, with its node and no level")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 1)
    out.append("# n1 feeds n0's output on level 2 too")
    t.select("n1"); t.do("pick", "n0-2"); t.do("bind")
    t.do("leveldown")
    t.select("n1"); t.do("pick", "n0-2"); t.do("bind")
    t.owners()
    t.do("levelup")
    t.do("removelevel")
    t.owners()
    out.append("# and a new level above takes the name n0-2_2: n0-2 has none")
    t.do("newlevel", 1)
    t.owners()
    t.end()

    t = Script(out, "owners_delete_node",
               "3B-6i-1: a node deleted whose output another node feeds: "
               "the output stays and belongs to nobody; the nodes after it "
               "keep their outputs when the ids move")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.select("n0"); t.do("pick", "n1"); t.do("bind")
    t.select("n1")
    t.do("remove")
    t.owners()
    t.select("n2")
    t.do("remove")
    t.owners()
    t.do("undo")
    t.owners()
    t.end()

    t = Script(out, "owners_clear_makes_own",
               "3B-6i-1: c on a node whose own output is gone makes one, "
               "and it belongs to the node on that level")
    t.do("place", (0.2, 0.2))
    t.do("pick", "n0"); t.do("removeoutput")
    t.owners()
    t.select("n0"); t.do("clear")
    t.owners()
    t.do("newlevel", 1)
    t.do("pick", "n0-2"); t.do("removeoutput")
    t.do("clear")
    t.owners()
    t.end()

    t = Script(out, "owners_rig_adds_and_reorders",
               "3B-6i-1: a rig that adds outputs and brings the order of its "
               "own: the outputs the map had keep their owner, the added "
               "ones are worked out from their names")
    for p in [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)]:
        t.do("place", p)
    t.do("newoutput")
    t.do("newlevel", 1)
    t.do("saverig", "owned")
    t.do("pick", "n0"); t.do("removeoutput")
    t.do("pick", "n1-2"); t.do("removeoutput")
    t.owners()
    t.do("userig", "owned")
    t.owners()
    t.do("undo")
    t.owners()
    t.do("redo")
    t.owners()
    t.end()

    t = Script(out, "owners_o_output_stays_unowned_through_rig",
               "3B-6i-1: an output made with o is unowned, and stays so "
               "through a rig even though a node of that name fits it "
               "(the map file has a node called out1)")
    t.do("fixture", "map3_owner_names", "owner_names")
    t.do("openpair", "owner_names")
    t.do("place", (0.9, 0.9))
    t.do("newoutput")
    t.owners()
    t.do("saverig", "names")
    t.do("pick", "n3"); t.do("removeoutput")
    t.owners()
    t.do("userig", "names")
    t.owners()
    out.append("# deleting the node called out1 leaves the output called out1:")
    out.append("# it never belonged to that node")
    t.select("out1"); t.do("remove")
    t.owners()
    t.end()

    t = Script(out, "owners_file_with_stale_level_numbers",
               "3B-6i-1: a map saved after a level went in BELOW and opened "
               "again: its names say level 1 for n0 and 2 for n0-2, but it "
               "is fed on 2 and 3, so the record says that")
    t.do("place", (0.2, 0.2))
    t.do("newlevel", 1)
    t.do("golevel", 0)
    t.do("newlevel", 0)
    t.owners()
    t.do("savepair", "stale")
    t.do("empty")
    t.do("openpair", "stale")
    t.owners()
    t.end()

    t = Script(out, "owners_stale_names_second_insertion",
               "3B-6i-1: the same with a level in the middle: n0-2 is fed "
               "on level 3 and n0-2_2 on level 2, as the names n0-2 and "
               "n0-2_2 cannot say")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
    t.do("newlevel", 1)
    t.do("newlevel", 0)
    t.do("savepair", "middle")
    t.do("empty")
    t.do("openpair", "middle")
    t.owners()
    t.end()

    t = Script(out, "owners_silent_on_level_one_bound_on_two",
               "3B-6i-1: n0 silenced on level 1 and bound by hand to its own "
               "plain output on level 2 only: the name is not out of date "
               "(nothing on level 1 is a different output of its own), so "
               "n0 stays with level 1 when the map is opened")
    t.do("place", (0.2, 0.2))
    t.do("newlevel", 1)
    t.select("n0"); t.do("pick", "n0"); t.do("bind")
    t.do("leveldown")
    t.do("silence")
    t.owners()
    t.do("savepair", "quiet")
    t.do("empty")
    t.do("openpair", "quiet")
    t.owners()
    t.end()

    # The same map, made the same way (steps), twice: once saved and opened
    # (3B-6i-2: it keeps its owners, since they are not what the names say),
    # once as a version 3 pair written the old way, which has no owners: the
    # names give them, and the choice between twins is tested on that.
    def twin_steps(t: "Script") -> None:
        t.do("place", (0.2, 0.2))
        t.do("newlevel", 1)
        t.do("golevel", 0)
        t.do("newlevel", 0)
        t.do("golevel", 1)
        t.select("n0"); t.do("silence")
        t.do("golevel", 2)
        t.do("silence")

    t = Script(out, "owners_twins_survive_save_and_reopen",
               "3B-6i-2: three levels made by two insertions, n0 silent on "
               "two of them, saved and opened again: the owners it had "
               "(n0 on level 2, n0-2 on 3, n0-1 on 1) are not what the "
               "names say, so the file is version 4 and keeps them")
    twin_steps(t)
    t.do("savepair", "twins")
    t.do("empty")
    t.do("openpair", "twins")
    t.owners()
    t.end()

    # The pair a version 3 writer would have made, from a model made by the
    # same steps: written here, not by the C++.
    src = Script([], "twins_source", "")
    twin_steps(src)
    twin_map = {
        "version": 3, "space": "normalized",
        "nodes": [{"id": "n0", "position": [0.2, 0.2], "weight": 1.0}],
        "regions": [], "values": [],
        "levels": [{"base": b, "heights": [], "values": []}
                   for b in (-0.25, 0.0, 0.25)]}
    twin_outs = {
        "version": 3,
        "outputs": [{"name": o[0], "channel": o[1],
                     "trim": o[2]} for o in src.ed.outputs],
        "bindings": [{"node": "n0", "target": "n0-1", "weight": 1.0}],
        "aggregators": []}
    write_fixture("map3_owner_twins.json", twin_map)
    write_fixture("map3_owner_twins-outputs.json", twin_outs)

    t = Script(out, "owners_same_node_and_level",
               "3B-6i-1: two outputs the same node's on the same level (a "
               "file's names allow it): the one it feeds there is its own; "
               "if it feeds neither, the lower-numbered. c shows which. "
               "Since 3B-6i-2 a saved map keeps its owners, so the twins "
               "come from a version 3 pair, which has none")
    t.do("fixturepair", "map3_owner_twins", "twins_v3", src.ed.snapshot())
    t.do("openpair", "twins_v3")
    t.owners()
    t.select("n0")
    t.do("clear")
    t.do("undo")
    t.do("silence")
    t.do("clear")
    t.end()


def build_received(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3B-7a: WHAT A NODE RECEIVES FROM OTHERS")
    out.append("#")
    out.append("# RECEIVED lists the nodes heard as node@level=weight (levels from")
    out.append("# 1), then node@level amount for every node that receives, then")
    out.append("# where the rest went: OWN (its own output, same level), NOOWNER")
    out.append("# (outputs no node owns), SILENCE (silence links, nodes bound to")
    out.append("# nothing). Those four and what is received add up to HEARD.")
    out.append("#" + "-" * 68)

    t = Script(out, "received_example",
               "3B-7a: the example map. Point at C: left and right receive; "
               "at O the four outputs' nodes; at B half is silent; at A, "
               "bound to nothing, nothing is received; between C and O and "
               "between B and C")
    t.do("example")
    for heard in ([("C", 1, 1.0)], [("O", 1, 1.0)], [("B", 1, 1.0)],
                  [("A", 1, 1.0)], [("C", 1, 0.5), ("O", 1, 0.5)],
                  [("B", 1, 0.25), ("C", 1, 0.5), ("D", 1, 0.25)]):
        t.receive(heard)
    t.end()

    def three(t):
        t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2))
        t.do("place", (0.5, 0.8))

    t = Script(out, "received_own_only",
               "3B-7a: every node feeds only its own output: nothing is "
               "received, at a node or between them")
    three(t)
    for heard in ([("n0", 1, 1.0)], [("n0", 1, 0.5), ("n1", 1, 0.5)]):
        t.receive(heard)
    t.end()

    t = Script(out, "received_two_senders",
               "3B-7a: n0 and n1 both feed n2's output: n2 receives from "
               "both, in one sum")
    three(t)
    t.select("n0", "n1"); t.do("pick", "n2"); t.do("bind")
    for heard in ([("n0", 1, 1.0)], [("n0", 1, 0.5), ("n1", 1, 0.5)],
                  [("n0", 1, 0.25), ("n1", 1, 0.25), ("n2", 1, 0.5)]):
        t.receive(heard)
    t.end()

    t = Script(out, "received_levels",
               "3B-7a: two levels. n1 on level 2 feeds n0's output, which "
               "belongs to n0 on level 1: n0@1 receives, whichever level n1 "
               "is heard on; heard on both, n1@1 feeds only its own")
    three(t)
    t.do("newlevel", 1)
    t.do("golevel", 1)
    t.select("n1"); t.do("pick", "n0"); t.do("bind")
    for heard in ([("n1", 2, 1.0)], [("n1", 1, 0.5), ("n1", 2, 0.5)],
                  [("n1", 1, 1.0)]):
        t.receive(heard)
    t.end()

    t = Script(out, "received_own_other_level",
               "3B-7a: n0 on level 2 feeds n0's own output of level 1: that "
               "is another level, so n0@1 receives it")
    three(t)
    t.do("newlevel", 1)
    t.do("golevel", 1)
    t.select("n0"); t.do("pick", "n0"); t.do("bind")
    for heard in ([("n0", 2, 1.0)], [("n0", 1, 0.5), ("n0", 2, 0.5)]):
        t.receive(heard)
    t.end()

    t = Script(out, "received_made_with_o",
               "3B-7a: an output made with o belongs to no node: what n0 "
               "sends to it is counted in NOOWNER")
    three(t)
    t.select("n0"); t.do("newoutput"); t.do("bind")
    t.receive([("n0", 1, 1.0)])
    t.end()

    t = Script(out, "received_hand_named",
               "3B-7a: n1's output renamed by hand to kick keeps its owner: "
               "n0 feeding kick makes n1 receive")
    three(t)
    t.do("renameoutput", "n1", "kick", 0)
    t.select("n0"); t.do("pick", "kick"); t.do("bind")
    t.receive([("n0", 1, 1.0)])
    t.end()

    t = Script(out, "received_owner_no_level",
               "3B-7a: level 2 goes while n1 on level 1 still feeds n0-2: "
               "that output keeps its owner n0 with no level, and what n1 "
               "sends lands on n1's own level")
    three(t)
    t.do("newlevel", 1)
    t.do("golevel", 0)
    t.select("n1"); t.do("pick", "n0-2"); t.do("bind")
    t.do("golevel", 1)
    t.do("removelevel")
    t.owners()
    t.receive([("n1", 1, 1.0)])
    t.end()

    t = Script(out, "received_no_links",
               "3B-7a: a node bound to nothing: nothing received, its weight "
               "counted as silence, no division by a sum of 0")
    three(t)
    t.select("n0"); t.do("silence")
    for heard in ([("n0", 1, 1.0)], [("n0", 1, 0.5), ("n1", 1, 0.5)]):
        t.receive(heard)
    t.end()


def build_renumber(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3B-6a-2: LEVEL NUMBERS IN NAMES. The reference works out its")
    out.append("# own renames (Editor.level_renames); newlevelnamed, removelevelnamed")
    out.append("# and renumber take 0 for names nobody can rely on yet, 1 for names")
    out.append("# that may be relied on. renamenode and renameoutput are 3B-6a-1's Z.")
    out.append("#" + "-" * 68)

    def names_of(t):
        return [o[0] for o in t.ed.outputs]

    # -- Z, the 3B-6a-1 renames, with a few vectors of its own --
    t = Script(out, "renumber_z_renames",
               "3B-6a-1 in the reference: Z renames a node (its faders still "
               "named after it go with it) or a fader (its node stays); names "
               "may be relied on outside, a hand-named fader stays, refusals "
               "change nothing, undo and redo are one step")
    t.do("example")
    t.do("renamenode", "front", "drum", 0)
    t.owners()
    t.do("renamenode", "drum", "drum", 0)
    t.do("renamenode", "left", "lefty", 1)
    t.do("renameoutput", "right", "kick", 0)
    t.do("renamenode", "right", "rt", 0)
    t.do("renameoutput", "kick", "right", 1)
    t.do("renameoutput", "rear", "a#b", 0)
    t.do("renameoutput", "rear", "rear-2", 0)
    t.do("renameoutput", "rear", "drum", 0)
    t.do("renamenode", "rt", "O", 0)
    t.do("undo")
    t.do("redo")
    t.end()

    # -- the example map, private --
    def base3(t, use):
        t.do("example")
        t.do("newlevelnamed", 1, use)
        t.do("leveldown")
        t.do("newlevelnamed", 1, use)     # in the middle

    t = Script(out, "renumber_private_up_down",
               "3B-6a-2: private names. n above the top needs no renumbering; "
               "N below level 2 makes the new level front-2 and the old one "
               "front-3; N under level 1 makes the new lowest plain front "
               "and moves the rest up; undo and redo are each one step")
    t.do("example")
    t.do("newlevelnamed", 1, 0)
    t.do("newlevelnamed", 0, 0)       # N on level 2
    t.owners()
    t.do("undo")
    t.do("redo")
    t.do("golevel", 0)
    t.do("newlevelnamed", 0, 0)       # N under level 1
    t.owners()
    t.do("undo")
    t.do("redo")
    t.end()

    t = Script(out, "renumber_private_middle",
               "3B-6a-2: private, n in the middle of two levels renumbers the "
               "upper one; undo and redo")
    base3(t, 0)
    t.owners()
    t.do("undo")
    t.do("redo")
    t.end()

    for which, k in (("middle", 1), ("lowest", 0), ("top", 2)):
        t = Script(out, "renumber_private_remove_" + which,
                   f"3B-6a-2: private, removing the {which} of three levels "
                   "closes the gap in the names; undo and redo")
        base3(t, 0)
        t.do("golevel", k)
        t.do("removelevelnamed", 0)
        t.owners()
        t.do("undo")
        t.do("redo")
        t.end()

    # -- the same, relied on: kept, then T --
    for what, setup in (("below_2", lambda t: (t.do("example"), t.do("newlevelnamed", 1, 1),
                                               t.do("newlevelnamed", 0, 1))),
                        ("under_1", lambda t: (t.do("example"), t.do("newlevelnamed", 0, 1))),
                        ("middle", lambda t: base3(t, 1))):
        t = Script(out, "renumber_relied_" + what,
                   "3B-6a-2: names that may be relied on are kept, the "
                   "message says so; T then gives the names the private map "
                   "has, says how many changed with the outside warning, and "
                   "T again changes nothing; one undo step")
        setup(t)
        t.owners()
        kept = names_of(t)
        t.do("renumber", 1)
        t.owners()
        t.do("renumber", 1)
        t.do("undo")
        t.do("redo")
        assert kept != names_of(t)
        p = Script([], "x", "x")
        if what == "below_2":
            p.do("example"); p.do("newlevelnamed", 1, 0); p.do("newlevelnamed", 0, 0)
        elif what == "under_1":
            p.do("example"); p.do("newlevelnamed", 0, 0)
        else:
            base3(p, 0)
        assert names_of(p) == names_of(t), (names_of(p), names_of(t))
        t.end()

    t = Script(out, "renumber_remove_relied",
               "3B-6a-2: relied on, removing a middle level keeps the names "
               "and says so; T renumbers them")
    base3(t, 1)
    t.do("renumber", 1)
    t.do("golevel", 1)
    t.do("removelevelnamed", 1)
    t.do("renumber", 0)
    t.do("renumber", 0)
    t.end()

    # -- hand-named outputs, an output with no level, one made with o --
    t = Script(out, "renumber_hand_named",
               "3B-6a-2: outputs named by hand, on several levels, are never "
               "renumbered, private or by T; the others around them are")
    t.do("example")
    t.do("newlevelnamed", 1, 0)
    t.do("newlevelnamed", 1, 0)
    t.do("renameoutput", "front-2", "kick", 0)
    t.do("renameoutput", "left-3", "snare", 0)
    t.do("renameoutput", "front", "bass", 0)
    t.do("golevel", 0)
    t.do("newlevelnamed", 0, 0)
    t.owners()
    t.do("golevel", 2)
    t.do("removelevelnamed", 0)
    t.owners()
    t.do("renumber", 0)
    t.do("newlevelnamed", 1, 1)
    t.do("renumber", 1)
    t.do("undo")
    t.end()

    t = Script(out, "renumber_orphan_holds_name",
               "3B-6a-2: an output whose level was removed but is still fed "
               "from another level has no level, so it is never renamed, and "
               "its name is held: the next level's output takes front-2_2")
    t.do("example")
    t.do("newlevelnamed", 1, 0)
    t.do("leveldown")
    t.do("pick", "front-2")
    t.select("left")
    t.do("bind")
    t.do("levelup")
    t.do("removelevelnamed", 0)
    t.owners()
    t.do("newlevelnamed", 1, 0)
    t.owners()
    t.do("renumber", 0)
    t.do("newlevelnamed", 0, 0)
    t.owners()
    t.do("renumber", 1)
    t.end()

    t = Script(out, "renumber_output_from_o",
               "3B-6a-2: an output made with o has no owner and is left alone, "
               "though it sits among the renumbered ones")
    t.do("example")
    t.do("newoutput")
    t.do("newlevelnamed", 1, 0)
    t.do("newlevelnamed", 0, 0)
    t.owners()
    t.do("golevel", 0)
    t.do("removelevelnamed", 0)
    t.owners()
    t.end()

    # -- auto-output off, both ways --
    for use, nm in ((0, "private"), (1, "relied")):
        t = Script(out, "renumber_auto_off_" + nm,
                   "3B-6a-2: with auto-output off a level change renumbers "
                   "nothing" + (" and (names relied on) says the names are "
                   "kept" if use else "") + "; T works whatever auto-output is")
        t.do("example")
        t.do("newlevelnamed", 1, 0)
        t.do("newlevelnamed", 1, 0)
        t.do("auto")
        t.do("golevel", 1)
        t.do("removelevelnamed", use)
        t.owners()
        t.do("newlevelnamed", 0, use)
        t.owners()
        t.do("renumber", use)
        t.owners()
        t.do("undo")
        t.end()

    # -- a node renamed after renumbering; files --
    t = Script(out, "renumber_then_rename_node",
               "3B-6a-2: after T a node renamed still takes its faders with "
               "it, numbers and all")
    t.do("example")
    t.do("newlevelnamed", 0, 1)
    t.do("renumber", 1)
    t.do("renamenode", "front", "drum", 1)
    t.owners()
    t.do("renamenode", "drum", "front", 0)
    t.end()

    t = Script(out, "renumber_stale_file",
               "3B-6a-2: names that are out of date for a node silent on two "
               "levels (3B-6i-2's twins): the saved file keeps the owners; "
               "after T the names say them, the file is written the older "
               "way, and opens with the same owners")
    t.do("place", (0.2, 0.2))
    t.do("newlevel", 1)
    t.do("golevel", 0)
    t.do("newlevel", 0)
    t.do("golevel", 1)
    t.select("n0"); t.do("silence")
    t.do("golevel", 2)
    t.do("silence")
    t.owners()
    t.do("savepair", "twins_stale")
    t.do("renumber", 1)
    t.owners()
    t.do("savepair", "twins_fresh")
    t.do("empty")
    t.do("openpair", "twins_fresh")
    t.owners()
    t.do("renumber", 1)
    t.end()

    t = Script(out, "renumber_files",
               "3B-6a-2: a map saved with out-of-date names opens with the "
               "same owners; after T it saves and opens again the same")
    t.do("example")
    t.do("newlevelnamed", 0, 1)
    t.do("savepair", "stale")
    t.do("newlevelnamed", 1, 1)
    t.do("openpair", "stale")
    t.owners()
    t.do("renumber", 1)
    t.do("savepair", "fresh")
    t.do("openpair", "fresh")
    t.owners()
    t.do("openpair", "stale")
    t.do("renumber", 1)
    t.owners()
    t.end()


def build_cells(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3A-11: L LAYS OUT THE NODES ONLY, F JOINS THE GRID'S CELLS,")
    out.append("# THE NODES IN LINE, SHIFT-TAB")
    out.append("#" + "-" * 68)

    sq = G.Lattice((0.1, 0.0), (0.0, 0.1))
    t = Script(out, "cells_square",
               "L lays out a block of nodes, not joined; thin it out, then F "
               "joins every whole square whose corners are all selected and on "
               "the grid; cells already joined are skipped. LINED: the nodes "
               "on the row and column through the grid point nearest a point",
               grid=sq, spec=sq.spec())
    t.keys()
    t.cells()
    t.do("layoutnodes", (0.5, 0.5), 3, False)
    t.lined((0.5, 0.71))
    t.lined((0.42, 0.38))
    t.lined((0.9, 0.9))
    t.select("n2"); t.do("remove")
    t.select("n0", "n1", "n3", "n4", "n5", "n6", "n7", "n8")
    t.keys()
    t.do("joincells", False)
    t.do("joincells", False)
    t.select("n0", "n1")
    t.do("joincells", False)
    out.append("# three corners of a square are not a cell")
    t.do("undo"); t.do("undo")
    t.select("n3", "n4", "n1")
    t.do("joincells", False)
    t.end()

    tri = G.Lattice((0.1, 0.0), (0.05, 0.08660254))
    t = Script(out, "cells_triangles",
               "on the triangular grid F joins whole triangles, up and down; L "
               "then F gives what l gives; LINED takes the third direction "
               "too", grid=tri, spec=tri.spec())
    t.cells(True)
    t.do("layoutnodes", (0.5, 0.5), 3, True)
    t.select("n0", "n1", "n2", "n3", "n4", "n5")
    t.do("joincells", True)
    t.lined((0.5, 0.5), True)
    t.lined((0.5, 0.5), False)
    t.do("undo")
    t.select("n0", "n1", "n2", "n3", "n5")
    t.do("joincells", True)
    t.end()

    polar = G.Polar((0.5, 0.5), 0.1, 8, 0.0)
    t = Script(out, "cells_polar",
               "on the polar grid F joins the pieces between two rings, the "
               "centre's triangles, and a ring all of whose spokes are "
               "selected with nothing joined inside it, whole; LINED: the "
               "nodes on the ring and the spoke", grid=polar, spec=polar.spec())
    t.cells()
    t.do("layoutnodes", (0.5, 0.8), 2, False)
    t.lined((0.5, 0.8))
    t.select(*[f"n{i}" for i in range(16)])
    t.do("joincells", False)
    t.do("undo")
    t.select(*[f"n{i}" for i in range(8)])
    t.do("joincells", False)
    out.append("# rings that reach the centre: its triangles")
    t.do("empty")
    t.do("layoutnodes", (0.5, 0.71), 3, False)
    t.select(*[f"n{i}" for i in range(17)])
    t.do("joincells", False)
    t.lined((0.5, 0.5))
    t.lined((0.6, 0.5))
    t.end()

    t = Script(out, "cells_refused_and_shift_tab",
               "F is refused on the free grid and where no whole cell is "
               "selected; shift-tab picks the output before, tab the one after")
    t.do("empty")
    t.do("place", (0.2, 0.2)); t.do("place", (0.8, 0.2)); t.do("place", (0.5, 0.8))
    t.select("n0", "n1", "n2")
    t.keys()
    t.do("joincells", False)
    t.do("cycle"); t.do("cycleback"); t.do("cycleback"); t.do("cycle")
    t.end()

    out.append("# ROUND 3B-1: THE ROOM EXAMPLE")
    t = Script(out, "room_three_levels",
               "the room: four corners on the floor, the middle and the top, "
               "each level's on outputs of its own, the floor current; made "
               "with auto-output on even when it is off, and left as it was")
    t.do("auto")
    t.do("room")
    t.keys()
    t.do("levelup"); t.do("levelup")
    out.append("# auto-output is still off: a node placed now starts unbound")
    out.append("# (beside the room: a node inside its floor would be refused)")
    t.do("place", (0.5, 0.9))
    t.do("undo"); t.do("undo"); t.do("redo")
    t.end()

    out.append("# ROUND 3B-2d: LEVELS THAT TOUCH, AND THE OCTAHEDRON")
    t = Script(out, "levels_touch",
               "a node may be raised or lowered onto the level next to it -- a "
               "touch -- never past it; a level moved onto a node of its "
               "neighbour likewise; where they touch, a point is on both and "
               "the chart hears it shared equally")
    t.do("example")
    t.do("newlevel", 1)
    t.do("leveldown")
    t.select("O")
    for _ in range(5):
        t.do("raise", 1, False)
    out.append("# O on the ground at 0.25 touches O on the level above")
    t.do("raise", 1, True)
    t.do("levelup")
    t.do("raise", -1, False)
    t.do("raise", 1, False)
    t.do("raise", -1, False)
    out.append("# O touching again; the whole top level down 0.05 would put")
    out.append("# O past the ground's: refused, naming it")
    t.do("movelevel", 1, 0.2)
    w = [("O", 1.0)]
    out.append("# at O, z = 0.25 is on both levels: shared, the mark half way")
    t.hear(w, 0.25)
    t.hear(w, 0.26)
    out.append("# beside O the gap opens: divided as anywhere")
    t.hear([("O", 0.5), ("right", 0.5)], 0.2)
    t.end()

    t = Script(out, "octahedron",
               "shift-cmd-e: the octahedron -- a diamond rim N E S W and its "
               "centre C on two levels, the bottom starting at -0.5 and the "
               "top at 0.5, C at the starts and the rim at 0 on both, where "
               "the levels touch. Each level's nodes on outputs of their own")
    t.do("octahedron")
    t.keys()
    out.append("# at the rim the two faces meet: a point there is on both")
    t.hear([("E", 1.0)], 0.0)
    t.hear([("E", 1.0)], 0.01)
    out.append("# at the centre, between the apexes")
    t.hear([("C", 1.0)], 0.0)
    t.hear([("C", 1.0)], 0.25)
    t.hear([("C", 0.5), ("E", 0.5)], -0.25)
    out.append("# the rim cannot go below on the top, nor above on the bottom")
    t.select("E")
    t.do("raise", 1, True)
    t.do("levelup")
    t.do("raise", -1, True)
    t.do("raise", 1, True)
    out.append("# saved and opened again: the touch survives the files")
    t.do("savepair", "octahedron")
    t.do("empty")
    t.do("openpair", "octahedron.json")
    t.end()

    out.append("# ROUND 3B-2b: THE MAP'S SHAPE, AND NAMES ON THE LEVEL YOU ARE ON")
    t = Script(out, "output_places",
               "each output's place, as the shape message tells SuperCollider: "
               "the lowest level feeding it and how many do, and its owner "
               "node's place and height there; and each node's own output "
               "on the current level, the colour of its name on the map")
    t.do("room")
    t.places()
    t.own()
    t.do("levelup")
    t.own()
    t.do("levelup")
    t.own()
    out.append("# the middle's FR raised: FR-2 rides up with it")
    t.do("leveldown")
    t.select("FR")
    t.do("raise", 1, False)
    t.places()
    out.append("# FL moved: every output of its own moves with it")
    t.select("FL"); t.do("move", "FL", (0.25, 0.75))
    t.places()
    out.append("# the middle's FL sent to the floor's FL as well: FL fed by two")
    out.append("# levels, and FL on the middle has two outputs of its own --")
    out.append("# the first it feeds is its colour")
    t.do("pick", "FL")
    t.do("bind")
    t.places()
    t.own()
    out.append("# RL silenced on the floor: RL fed by no level, still placed,")
    out.append("# at its height on the ground")
    t.do("leveldown")
    t.select("RL")
    t.do("silence")
    t.places()
    t.own()
    t.end()

    t = Script(out, "output_places_unplaced",
               "the flat example: one level, its outputs named after no node, "
               "so unplaced -- and no node has an own output to colour it")
    t.do("example")
    t.places()
    t.own()
    t.end()

    t = Script(out, "output_places_octahedron",
               "the octahedron: each level's own outputs, placed at the "
               "apexes and the rim")
    t.do("octahedron")
    t.places()
    t.own()
    t.do("levelup")
    t.own()
    t.end()

    out.append("# 3B-2e: THE MAP NAMES EACH NODE AS ON THE LEVEL SHOWN")
    t = Script(out, "labels_by_level",
               "each node named on the map, and in the point's readout, by "
               "its own output on the current level -- FL-2 on level 2 -- or "
               "its own name where it has none there")
    t.do("room")
    t.labels()
    t.do("levelup")
    t.labels()
    t.do("levelup")
    t.labels()
    out.append("# RL silenced on the top: no output of its own there, its name")
    t.select("RL")
    t.do("silence")
    t.labels()
    t.do("example")
    t.labels()
    t.end()

    t = Script(out, "level_reached",
               "3B-2e: the level the editor's listening point has reached as "
               "it glides -- the one it is on or above, by the surfaces under "
               "it, held to the bottom and the top -- which becomes the one "
               "shown")
    t.do("room")
    corner = [("FL", 1.0)]
    for z in (-0.1, 0.0, 0.1, 0.25, 0.3, 0.5, 0.7):
        t.reach(corner, z)
    out.append("# the middle's FR raised to 0.5, touching the top: at FR,")
    out.append("# 0.3 is still below the middle; 0.5 is the top")
    t.do("levelup")
    t.select("FR")
    for _ in range(5):
        t.do("raise", 1, False)
    t.reach([("FR", 1.0)], 0.3)
    t.reach([("FR", 1.0)], 0.5)
    t.reach([("FR", 0.5), ("RR", 0.5)], 0.3)
    out.append("# the octahedron's rim, where its levels meet: the bottom")
    t.do("octahedron")
    t.reach([("E", 1.0)], 0.0)
    t.reach([("C", 1.0)], 0.0)
    t.reach([("C", 1.0)], 0.5)
    t.do("example")
    t.reach([("O", 1.0)], 3.0)
    t.end()

    out.append("# ROUND 3B-6g: THE EXAMPLE MAP'S BINDINGS DRAW CURVES")
    t = Script(out, "example_links",
               "the example map's compass nodes are named front, right, rear "
               "and left, like its outputs, so every output has an owner: "
               "with O selected, four lines run from O to them; C draws two, "
               "B and D one each; a compass node alone draws the line from "
               "O; nothing selected, nothing drawn")
    t.do("example")
    t.clear_sel(); t.lines()                # nothing selected: none
    t.select("O"); t.lines()                # front, right, rear, left
    t.select("C"); t.lines()                # left and right
    t.select("B"); t.lines()                # right
    t.select("D"); t.lines()                # rear
    t.select("A"); t.lines()                # bound to nothing: none
    t.select("front"); t.lines()            # the line in from O
    t.end()

def build_listening(out):
    out.append("#" + "-" * 68)
    out.append("# ROUND 3B-6e: A SECOND LISTENING POINT")
    out.append("#")
    out.append("# V adds point 2 (or takes it away); the faders follow the point moved")
    out.append("# last. State only: the Python model restates it on its own.")
    out.append("#" + "-" * 68)

    t = Script(out, "second_add_remove",
               "V adds point 2 at the mouse when over the map, else at the "
               "centre; too near point 1 it moves 0.15 right, or left at the "
               "right edge; it is chosen and on the current level; V again "
               "removes it and point 1 is chosen")
    t.l_start(1.0)
    t.l_add(True, 0.8, 0.3, 1.0)            # at the mouse
    t.l_remove()
    t.l_add(False, 0.9, 0.9, 1.0)           # off the map: the centre
    t.l_remove()
    t.l_add(True, 0.52, 0.5, 1.0)           # too near point 1 (at the centre): right
    t.l_remove()
    t.l_press((10, 10), [(0, 0), (0, 0)], (0.95, 0.5))   # point 1 to 0.95, 0.5
    t.l_add(True, 0.97, 0.5, 1.0)           # too near, no room right: left
    t.l_remove()
    t.l_add(True, 1.4, 0.8, 1.0)            # past the map's edge, kept on: x 1.0
    t.end()

    t = Script(out, "second_press",
               "an audition press picks the nearest point in screen terms, a "
               "tie to the chosen one; it goes to the press and is the one "
               "moved until release, even past the other; both stay on the map")
    t.l_start(1.0)
    t.l_add(True, 0.8, 0.3, 1.0)            # chosen: 2
    t.l_press((110, 100), [(100, 100), (400, 100)], (0.2, 0.5))   # nearer 1
    t.l_drag((0.9, 0.5))                    # past point 2: still point 1
    t.l_drag((1.3, 0.5))                    # off the map: kept on it
    t.l_press((390, 100), [(100, 100), (400, 100)], (0.7, 0.4))   # nearer 2
    t.l_press((250, 100), [(100, 100), (400, 100)], (0.5, 0.5))   # a tie: the chosen
    t.l_press((100, 100), [(100, 100), (100, 100)], (0.3, 0.3))   # on top: the chosen
    t.end()

    t = Script(out, "second_glide",
               "up or down glides the chosen point only, and the other keeps "
               "its height while auditioning; when audition ends both return "
               "to the current level")
    t.l_start(1.0)
    t.l_add(True, 0.8, 0.3, 1.0)
    t.l_glide(1, False, 0.5)                # point 2 up by 0.125
    t.l_glide(1, True, 1.0)                 # fine: 0.05
    t.l_glide(-1, False, 1.0)
    t.l_end()
    t.l_level(1.0, 1.0)
    t.end()

    t = Script(out, "second_other_level",
               "two points on level 1 (heights 1.0 and 1.2 there); one glides "
               "up to level 2, so the current level changes: the other is "
               "still at its level 1 height. Choosing the other shows the "
               "level it has reached; audition ends and both are on the "
               "current level")
    t.l_start(1.0)
    t.l_add(True, 0.8, 0.3, 1.2)
    t.l_glide(1, False, 4.0)                # point 2: 1.2 -> 2.2, level 2
    t.l_level(2.0, 2.3)                     # the current level is level 2 now
    t.l_press((10, 10), [(10, 10), (400, 100)], (0.2, 0.5))   # choose point 1
    t.l_level(2.0, 2.3)                     # point 1 free still: height 1.0
    t.l_glide(1, False, 1.0)
    t.l_end()
    t.l_level(2.0, 2.3)
    t.end()

    t = Script(out, "second_glide_first",
               "the first point glides up to level 2; point 2 is still at its "
               "level 1 height")
    t.l_start(1.0)
    t.l_add(True, 0.8, 0.3, 1.2)
    t.l_press((400, 100), [(100, 100), (400, 100)], (0.8, 0.3))   # chose 2 anyway
    t.l_press((100, 100), [(100, 100), (400, 100)], (0.5, 0.5))   # choose 1
    t.l_glide(1, False, 4.0)
    t.l_level(2.0, 2.3)
    t.end()


if __name__ == "__main__":
    sys.exit(main())
