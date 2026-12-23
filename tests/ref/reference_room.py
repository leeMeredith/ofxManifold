#!/usr/bin/env python3
"""Reference for the room on headphones (round 3B-3a).

Writes tests/vectors/room.vec. tests/sc/check_room.scd checks the patch's
own ~manifold[\\speakerAt] and ~manifold[\\hear] against every line.

Worked out here another way than the patch: the listener as two unit
vectors -- forward and to the right, turned by `facing` -- and a speaker's
direction as a unit vector; the azimuth from its components along them, the
side the sound is on (the lateral angle) from its component along the ears'
axis, and "behind" from its component along forward -- not from the azimuth
and elevation's sines and cosines.

    HEAR name placed x y z | heights | width depth height facing
        EXPECT az el dist gain delayL delayR gainL gainR shelfL shelfR notch air wet

`gain` (3B-3b): the distance's level alone, before either ear -- what the
ATK's room uses, its ears its own.

One source (3B-3c), three more kinds of line:

    SHARES name mode players n | number: l l l ; number: l l l | last number: s s ; ... | EXPECT number: s s ; ...
    SOURCE name x y z | heights | width depth height EXPECT right ahead up inside pan
    UNWRAP name | az az az ... | EXPECT u u u ...

SHARES: each playing point's level at an output over the playing points'
level sum there, worked out output by output; "-" for no last shares.
SOURCE: where a point's source is; x y z all "none" before any position.
UNWRAP: wrapped azimuths in, the continuous angle out, by the nearest turn
(math.remainder) rather than the patch's wrap.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "vectors", "room.vec")

HEAD = 0.0875          # the head's radius, metres
SOUND = 343.0          # metres a second


def f(x):
    return f"{x:.9g}"


def speaker_at(placed, x, y, z, heights, size):
    """(right, ahead, up) in metres from the listener, or None: inside."""
    if not placed:
        return None
    lo, hi = min(heights), max(heights)
    up = ((z - lo) / (hi - lo) - 0.5) * size[2] if hi > lo else 0.0
    return ((x - 0.5) * size[0], (y - 0.5) * size[1], up)


def hear(at, facing):
    t = math.radians(facing)
    forward = (math.sin(t), math.cos(t), 0.0)
    right = (math.cos(t), -math.sin(t), 0.0)
    if at is None:
        az = el = 0.0
        dist = 1.0
        side = 0.0          # the component along the ears' axis, as a sine
        ahead = 1.0         # along forward
    else:
        dist = math.sqrt(sum(c * c for c in at))
        along_f = sum(a * b for a, b in zip(at, forward))
        along_r = sum(a * b for a, b in zip(at, right))
        flat = math.hypot(along_f, along_r)
        az = math.atan2(along_r, along_f) if flat > 0 else 0.0
        el = math.asin(at[2] / dist) if dist > 0 else 0.0
        side = along_r / dist if dist > 0 else 0.0
        ahead = along_f / dist if dist > 0 else 1.0
    dist = max(dist, 0.3)
    lat = math.asin(max(-1.0, min(1.0, side)))
    itd = HEAD / SOUND * (abs(lat) + math.sin(abs(lat)))
    far = 10 ** (-6 * math.sin(abs(lat)) / 20)
    shade = -12 * math.sin(abs(lat))
    behind = -5 * max(0.0, -ahead)
    gain = min(1.0, 2 / dist) * math.sqrt(0.5)
    right_side = lat > 0
    left_side = lat < 0
    return (az, el, dist, gain,
            itd if right_side else 0.0, itd if left_side else 0.0,
            gain * (far if right_side else 1.0), gain * (far if left_side else 1.0),
            behind + (shade if right_side else 0.0), behind + (shade if left_side else 0.0),
            6000 * 2 ** (0.75 * el / (math.pi / 2)),
            20000 * 0.93 ** dist,
            dist / (dist + 3))


def shares(mode, players, n, pts, last):
    """pts: {number: levels}. Playing: all, or the first `players` by number.
    Returns {number: [share per output]}, output by output."""
    numbers = sorted(pts)
    playing = numbers[:max(players, 1)] if mode == "carrier" else numbers
    out = {k: [0.0] * n for k in playing}
    for i in range(n):
        col = {k: (pts[k][i] if i < len(pts[k]) else 0.0) for k in playing}
        total = sum(col.values())
        for k in playing:
            if total > 0:
                out[k][i] = col[k] / total
            elif last and k in last and i < len(last[k]):
                out[k][i] = last[k][i]
            else:
                out[k][i] = 1.0 / len(playing)
    return out


def fmt_pts(d):
    return " ; ".join(f"{k}: " + " ".join(f(v) for v in vs) for k, vs in sorted(d.items()))


def source_at(xyz, heights, size):
    """(right, ahead, up, inside, pan): the point's height held between the
    lowest and highest level before it is placed."""
    if xyz is None:
        return (0.0, 0.0, 0.0, 1, 0.0)
    x, y, z = xyz
    z = min(max(z, min(heights)), max(heights))
    r, a, u = speaker_at(True, x, y, z, heights, size)
    pan = min(max(-0.9 + 1.8 * x, -0.9), 0.9)
    return (r, a, u, 0, pan)


def unwrap(azs):
    out = [azs[0]]
    for a in azs[1:]:
        out.append(out[-1] + math.remainder(a - out[-1], 2 * math.pi))
    return out


def main():
    out = [
        "# ofxManifold -- the room on headphones (round 3B-3a)",
        "# Generated by tests/ref/reference_room.py -- do not edit.",
        "#",
        "# HEAR name placed x y z | heights | width depth height facing",
        "#     EXPECT az el dist gain delayL delayR gainL gainR shelfL shelfR notch air wet",
        "# SHARES name mode players n | number: levels ; ... | last number: shares ; ... | EXPECT number: shares ; ...",
        "# SOURCE name x y z | heights | width depth height EXPECT right ahead up inside pan",
        "# UNWRAP name | az az ... | EXPECT u u ...",
        "",
    ]
    n = 0
    room = (0.0, 0.25, 0.5)          # the room example's three levels
    octa = (-0.5, 0.5)               # the octahedron's two
    size = (8.0, 8.0, 4.0)

    def case(name, placed, x, y, z, heights=room, sz=size, facing=0.0):
        nonlocal n
        h = hear(speaker_at(placed, x, y, z, heights, sz), facing)
        out.append(f"HEAR {name} {int(placed)} {f(x)} {f(y)} {f(z)} | "
                   + " ".join(f(v) for v in heights) + " | "
                   + " ".join(f(v) for v in sz) + f" {f(facing)} EXPECT "
                   + " ".join(f(v) for v in h))
        n += 1

    # Around the listener, on the ears' level (the middle of three).
    case("left", True, 0.1, 0.5, 0.25)
    case("right", True, 0.9, 0.5, 0.25)
    case("ahead", True, 0.5, 0.9, 0.25)
    case("behind", True, 0.5, 0.1, 0.25)
    case("ahead_left", True, 0.2, 0.8, 0.25)
    case("behind_right", True, 0.8, 0.2, 0.25)
    case("near_right", True, 0.6, 0.5, 0.25)
    # A wider tier (3B-5g): a level whose nodes are off their columns puts
    # its outputs past the floor plan's edge -- past 0..1, and past the walls.
    case("tier_right", True, 1.3, 0.5, 0.25)
    case("tier_ahead_left", True, -0.2, 1.2, 0.25)
    case("tier_top_corner", True, 1.15, 1.15, 0.5)
    # Above and below: the top level and the floor.
    case("overhead", True, 0.5, 0.5, 0.5)
    case("underfoot", True, 0.5, 0.5, 0.0)
    case("ahead_up", True, 0.5, 0.8, 0.5)
    case("ahead_down", True, 0.5, 0.8, 0.0)
    # The room example's corners on each level.
    for lvl, z in (("floor", 0.0), ("middle", 0.25), ("top", 0.5)):
        for name, x, y in (("FL", 0.2, 0.8), ("FR", 0.8, 0.8), ("RL", 0.2, 0.2), ("RR", 0.8, 0.2)):
            case(f"{name}_{lvl}", True, x, y, z)
    # Turned: right a quarter, and right round.
    case("ahead_facing_right", True, 0.5, 0.9, 0.25, facing=90.0)
    case("left_facing_right", True, 0.1, 0.5, 0.25, facing=90.0)
    case("ahead_turned_round", True, 0.5, 0.9, 0.25, facing=180.0)
    case("left_turned_round", True, 0.1, 0.5, 0.25, facing=180.0)
    case("FR_facing_left", True, 0.8, 0.8, 0.5, facing=-45.0)
    # No place: inside the head, whatever its numbers.
    case("unplaced", False, 0.9, 0.1, 0.5)
    # One level: everything at the ears' height.
    case("one_level", True, 0.2, 0.8, 0.0, heights=(0.0,))
    # At the listener: held 0.3 m off.
    case("at_the_ears", True, 0.5, 0.5, 0.25)
    # The octahedron: its rim on neither level, halfway up.
    case("octahedron_rim", True, 0.8, 0.5, 0.0, heights=octa)
    case("octahedron_top", True, 0.5, 0.5, 0.5, heights=octa)
    # Another room: small and low, and long.
    case("small_room", True, 0.1, 0.9, 0.5, sz=(3.0, 3.0, 2.5))
    case("long_room", True, 0.5, 1.0, 0.25, sz=(4.0, 30.0, 4.0))

    # One source (3B-3c): the shares.
    def share_case(name, mode, players, n, pts, last=None):
        nonlocal n_vec
        got = shares(mode, players, n, pts, last)
        out.append(f"SHARES {name} {mode} {players} {n} | {fmt_pts(pts)} | last "
                   + (fmt_pts(last) if last else "-") + f" | EXPECT {fmt_pts(got)}")
        n_vec += 1

    n_vec = 0
    share_case("one_point", "together", 1, 3, {1: [1.0, 0.5, 0.0]})
    share_case("two_points", "together", 1, 3, {1: [1.0, 0.3, 0.0], 2: [0.0, 0.1, 0.5]})
    share_case("equal_on_a_shared_output", "together", 1, 2, {1: [0.5, 0.0], 2: [0.5, 0.0]})
    share_case("none_sounding_keeps_the_last", "together", 1, 2, {1: [0.0, 0.0], 2: [0.0, 0.0]},
               last={1: [0.8, 0.25], 2: [0.2, 0.75]})
    share_case("none_sounding_no_last_even", "together", 1, 2, {1: [0.0, 0.0], 2: [0.0, 0.0]})
    share_case("one_silent_one_not", "together", 1, 3, {1: [0.0, 0.0, 0.0], 2: [0.0, 0.4, 0.0]})
    share_case("short_levels_count_as_zero", "together", 1, 3, {1: [1.0], 2: [0.0, 1.0, 1.0]})
    share_case("carrier_one_player", "carrier", 1, 3,
               {1: [1.0, 0.5, 0.0], 2: [0.5, 0.5, 0.5], 3: [0.0, 1.0, 0.0]})
    share_case("carrier_two_players", "carrier", 2, 3,
               {3: [0.0, 1.0, 0.5], 1: [1.0, 0.5, 0.0], 2: [0.5, 0.5, 0.5]})
    share_case("carrier_the_shaper_leaves_the_players_alone", "carrier", 1, 2,
               {1: [0.4, 0.0], 2: [0.0, 0.9]})
    share_case("carrier_keeps_last", "carrier", 1, 2, {1: [0.0, 0.0], 2: [1.0, 1.0]},
               last={1: [0.6, 0.4]})
    n += n_vec

    # Where a source is, and its pan.
    def source_case(name, xyz, heights=room, sz=size):
        nonlocal n
        r = source_at(xyz, heights, sz)
        pos = "none none none" if xyz is None else " ".join(f(v) for v in xyz)
        out.append(f"SOURCE {name} {pos} | " + " ".join(f(v) for v in heights) + " | "
                   + " ".join(f(v) for v in sz) + " EXPECT " + " ".join(f(v) for v in r))
        n += 1

    source_case("no_position_the_middle_of_the_head", None)
    source_case("left", (0.1, 0.5, 0.25))
    source_case("right", (0.9, 0.5, 0.25))
    source_case("ahead", (0.5, 0.9, 0.25))
    source_case("behind", (0.5, 0.1, 0.25))
    source_case("pan_stops_at_the_edge", (1.2, 0.5, 0.25))
    source_case("height_held_at_the_ceiling", (0.5, 0.5, 0.9))
    source_case("height_held_at_the_floor", (0.5, 0.5, -0.4))
    source_case("one_level_at_the_ears", (0.2, 0.8, 0.7), heights=(0.0,))
    source_case("octahedron_rim", (0.8, 0.5, 0.0), heights=octa)
    source_case("small_room", (0.1, 0.9, 0.5), sz=(3.0, 3.0, 2.5))

    # An angle that passes behind the listener.
    def unwrap_case(name, azs):
        nonlocal n
        out.append(f"UNWRAP {name} | " + " ".join(f(a) for a in azs) + " | EXPECT "
                   + " ".join(f(u) for u in unwrap(azs)))
        n += 1

    unwrap_case("steady", [0.1, 0.2, 0.3])
    unwrap_case("behind_going_right", [2.8, 3.0, -3.0, -2.8, -2.6])
    unwrap_case("behind_going_left", [-2.8, -3.0, 3.0, 2.8, 2.6])
    unwrap_case("round_and_round", [1.0, 2.5, -2.0, -0.5, 1.0, 2.5, -2.0])
    unwrap_case("one_value", [-3.1])

    with open(OUT, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"room.vec: {n} vectors")


if __name__ == "__main__":
    main()
