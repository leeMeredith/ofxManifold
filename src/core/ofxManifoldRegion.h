#pragma once

// ofxManifold — generalized regions.
//
// A region is an ordered ring of N >= 3 nodes. Three nodes take the barycentric
// solve in ofxManifoldTriangle.h; more take mean-value coordinates, after
// Hormann & Floater (2006), "Mean value coordinates for arbitrary planar
// polygons", ACM TOG 25(4), 1424-1441.
//
// WHY A VALUE TYPE RATHER THAN AN INTERFACE (DECISIONS.md D-016b (D-A)).
//
// The architecture document committed to `Region` as an interface with
// `Triangle` implementing it, as an escape hatch for exactly this moment. Now
// that the moment is here, one value type holding a vector of NodeID does the
// same job with less machinery: Manifold2D stays copyable, there is no heap
// allocation per region, no virtual call, and no unique_ptr in a class that
// gets moved by loadManifold.
//
// The argument that settles it: an interface here would be a
// one-implementation abstraction that stays that way. A tetrahedron belongs to
// a Manifold3D taking a vec3 point, not here. An abstraction with two members
// and no prospect of a third is a struct wearing a costume.
//
// WHY THE TRIANGLE PATH SURVIVES.
//
// MVC reduces to barycentric coordinates at N = 3 exactly -- measured at
// 3.33e-16 over a full interior sweep -- so one path would suffice. It is kept
// because the triangle solve has 31 vectors and four mutation gates behind it,
// and because it is four multiplies and a subtract against MVC's divisions and
// square roots. Fewer operations is fewer places for D-001 to happen again.
//
// NON-CONVEX REGIONS ARE ACCEPTED (DECISIONS.md D-016b (D-C)).
//
// A star is a legitimate control surface and MVC handles it. Weights can go
// negative at some interior points of a non-convex region -- measured at
// -0.0004 on a deep star and -0.013 on an L-shape -- and that is the algorithm
// working rather than a fault. A negative weight is a relationship; whether it
// is acceptable is interpretation, and clampNegative() in that layer is there
// for consumers who need it.

#include "ofxManifoldTriangle.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

namespace ofxManifold {

// A point closer than this to a vertex is treated as coincident with it, and
// an area smaller than this as zero. Chosen the way kAreaEpsilon was
// (DECISIONS.md D-001): above the float noise floor, far below anything an
// author would author.
static constexpr float kRingEpsilon = 1e-9f;

// Twice the signed area of a ring. Positive for counter-clockwise winding.
inline float ringArea2(const std::vector<glm::vec2>& p) {
    float a = 0.0f;
    const std::size_t n = p.size();
    for (std::size_t i = 0; i < n; ++i) {
        const glm::vec2& u = p[i];
        const glm::vec2& v = p[(i + 1) % n];
        a += u.x * v.y - v.x * u.y;
    }
    return a;
}

// Every turn the same way round.
//
// Reported as INFORMATION by validate(), never as a reason to refuse a region.
// An author who meant a star sees a note; one who mistyped a vertex order sees
// the same note and looks.
inline bool ringIsConvex(const std::vector<glm::vec2>& p,
                         float eps = kRingEpsilon) {
    const std::size_t n = p.size();
    int sign = 0;
    for (std::size_t i = 0; i < n; ++i) {
        const glm::vec2& a = p[i];
        const glm::vec2& b = p[(i + 1) % n];
        const glm::vec2& c = p[(i + 2) % n];
        const float z = (b.x - a.x) * (c.y - b.y) - (c.x - b.x) * (b.y - a.y);
        if (std::fabs(z) < eps) continue;
        const int s = (z > 0.0f) ? 1 : -1;
        if (sign == 0) sign = s;
        else if (s != sign) return false;
    }
    return true;
}

// Do two open segments properly cross, sharing no endpoint?
inline bool segmentsCross(glm::vec2 p1, glm::vec2 p2,
                          glm::vec2 p3, glm::vec2 p4,
                          float eps = kRingEpsilon) {
    auto orient = [eps](glm::vec2 a, glm::vec2 b, glm::vec2 c) {
        const float z = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
        return (std::fabs(z) < eps) ? 0 : (z > 0.0f ? 1 : -1);
    };
    const int o1 = orient(p1, p2, p3), o2 = orient(p1, p2, p4);
    const int o3 = orient(p3, p4, p1), o4 = orient(p3, p4, p2);
    return o1 != o2 && o3 != o4 && o1 != 0 && o2 != 0 && o3 != 0 && o4 != 0;
}

// A bowtie has no coherent inside, so its vertex ordering is meaningless
// rather than merely unusual. The one shape refused at construction besides
// the genuinely degenerate.
inline bool ringSelfIntersects(const std::vector<glm::vec2>& p) {
    const std::size_t n = p.size();
    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = i + 1; j < n; ++j) {
            if ((j + 1) % n == i || (i + 1) % n == j) continue;
            if (segmentsCross(p[i], p[(i + 1) % n],
                              p[j], p[(j + 1) % n])) {
                return true;
            }
        }
    }
    return false;
}

// ---- mean-value coordinates ----------------------------------------------

struct RingResult {
    std::vector<float> w;
    bool valid = false;
};

// MVC over a ring, written as a free function of positions and a point so the
// arithmetic stays transcribable, as solveRaw() is.
//
// Two special cases, both of which the naive formula divides by zero on, and
// neither of which is rare -- a control point dragged along an edge sits in
// the second one continuously.
inline RingResult solveRing(const std::vector<glm::vec2>& p,
                            const glm::vec2& v) {
    RingResult out;
    const std::size_t n = p.size();
    if (n < 3) return out;

    std::vector<glm::vec2> s(n);
    std::vector<float> r(n);
    for (std::size_t i = 0; i < n; ++i) {
        s[i] = p[i] - v;
        r[i] = std::sqrt(s[i].x * s[i].x + s[i].y * s[i].y);
    }

    // Case 1: on a vertex. That vertex takes everything.
    for (std::size_t i = 0; i < n; ++i) {
        if (r[i] < kRingEpsilon) {
            out.w.assign(n, 0.0f);
            out.w[i] = 1.0f;
            out.valid = true;
            return out;
        }
    }

    std::vector<float> A(n), D(n);
    for (std::size_t i = 0; i < n; ++i) {
        const std::size_t j = (i + 1) % n;
        A[i] = 0.5f * (s[i].x * s[j].y - s[j].x * s[i].y);
        D[i] = s[i].x * s[j].x + s[i].y * s[j].y;
    }

    // Case 2: on an edge. Zero area with the endpoints on opposite sides,
    // which the negative dot product detects. The two endpoints split the
    // weight by distance and every other vertex is exactly zero.
    for (std::size_t i = 0; i < n; ++i) {
        const std::size_t j = (i + 1) % n;
        if (std::fabs(A[i]) < kRingEpsilon && D[i] < 0.0f) {
            out.w.assign(n, 0.0f);
            const float total = r[i] + r[j];
            if (total < kRingEpsilon) return out;
            out.w[i] = r[j] / total;
            out.w[j] = r[i] / total;
            out.valid = true;
            return out;
        }
    }

    out.w.assign(n, 0.0f);
    for (std::size_t i = 0; i < n; ++i) {
        const std::size_t h = (i + n - 1) % n;
        const std::size_t j = (i + 1) % n;
        if (std::fabs(A[h]) > kRingEpsilon) {
            out.w[i] += (r[h] - D[h] / r[i]) / A[h];
        }
        if (std::fabs(A[i]) > kRingEpsilon) {
            out.w[i] += (r[j] - D[i] / r[i]) / A[i];
        }
    }

    float total = 0.0f;
    for (float x : out.w) total += x;
    if (std::fabs(total) < 1e-12f) return out;

    const float inv = 1.0f / total;
    for (float& x : out.w) x *= inv;
    out.valid = true;
    return out;
}

// Geometric point-in-ring, boundary inclusive.
//
// This is the containment test for regions of four or more nodes, and it is
// deliberately NOT "every weight non-negative". Those two agree for convex
// shapes -- for a triangle and a convex polygon they are the same predicate --
// and disagree for non-convex ones, where MVC gives legitimate negative
// weights at points genuinely inside the ring.
//
// Testing weight sign here silently reported 63% of an L-shape's interior as
// OUTSIDE the region: every point that carried a negative weight fell through
// to "not found". Non-convex regions were accepted at construction and then
// refused at evaluation, and the negative weights the acceptance was about
// could never reach a consumer. See DECISIONS.md D-018.
//
// Points within eps of an edge count as inside, so a point dragged along a
// shared boundary does not flicker between regions and outside.
inline bool ringContains(const std::vector<glm::vec2>& p, const glm::vec2& v,
                         float eps = kEdgeEpsilon) {
    const std::size_t n = p.size();

    // On the boundary: inside.
    for (std::size_t i = 0; i < n; ++i) {
        const glm::vec2& a = p[i];
        const glm::vec2& b = p[(i + 1) % n];
        const glm::vec2 ab = b - a;
        const float len2 = ab.x * ab.x + ab.y * ab.y;
        float t = (len2 > 0.0f)
                ? ((v.x - a.x) * ab.x + (v.y - a.y) * ab.y) / len2 : 0.0f;
        t = std::max(0.0f, std::min(1.0f, t));
        const glm::vec2 q = a + ab * t;
        const float dx = v.x - q.x, dy = v.y - q.y;
        if (dx * dx + dy * dy <= eps * eps) return true;
    }

    // Crossing number. Winding would also do; for a simple ring -- and
    // self-intersecting rings are refused at construction -- they agree.
    bool c = false;
    for (std::size_t i = 0, j = n - 1; i < n; j = i++) {
        if (((p[i].y > v.y) != (p[j].y > v.y)) &&
            (v.x < (p[j].x - p[i].x) * (v.y - p[i].y) / (p[j].y - p[i].y)
                   + p[i].x)) {
            c = !c;
        }
    }
    return c;
}

// ---- do two rings share area? --------------------------------------------

// Strictly inside: inside by ringContains AND farther than eps from every edge.
// ringContains counts the boundary as inside, which is right for "where is
// this point" and wrong for "do these share area".
inline bool pointStrictlyInside(const std::vector<glm::vec2>& p,
                                const glm::vec2& v,
                                float eps = kEdgeEpsilon) {
    if (!ringContains(p, v, eps)) return false;
    const std::size_t n = p.size();
    for (std::size_t i = 0; i < n; ++i) {
        const glm::vec2& a = p[i];
        const glm::vec2& b = p[(i + 1) % n];
        const glm::vec2 ab = b - a;
        const float len2 = ab.x * ab.x + ab.y * ab.y;
        float t = (len2 > 0.0f)
                ? ((v.x - a.x) * ab.x + (v.y - a.y) * ab.y) / len2 : 0.0f;
        t = std::max(0.0f, std::min(1.0f, t));
        const glm::vec2 q = a + ab * t;
        const float dx = v.x - q.x, dy = v.y - q.y;
        if (dx * dx + dy * dy <= eps * eps) return false;
    }
    return true;
}

// A point inside the ring, away from its boundary: the centroid of an ear --
// three consecutive vertices whose corner turns the ring's way and whose
// triangle holds no other vertex. For a convex ring the first corner is one.
// Empty when the ring has no ear (a degenerate ring; a simple one always does).
inline std::optional<glm::vec2> ringInteriorPoint(
        const std::vector<glm::vec2>& p) {
    const std::size_t n = p.size();
    if (n < 3) return std::nullopt;
    const float way = ringArea2(p) > 0.0f ? 1.0f : -1.0f;
    for (std::size_t i = 0; i < n; ++i) {
        const glm::vec2& a = p[(i + n - 1) % n];
        const glm::vec2& b = p[i];
        const glm::vec2& c = p[(i + 1) % n];
        const float z = (b.x - a.x) * (c.y - b.y) - (c.x - b.x) * (b.y - a.y);
        if (z * way <= kRingEpsilon) continue;
        const std::vector<glm::vec2> tri = {a, b, c};
        bool empty = true;
        for (std::size_t j = 0; j < n && empty; ++j) {
            if (j == i || j == (i + n - 1) % n || j == (i + 1) % n) continue;
            if (ringContains(tri, p[j])) empty = false;
        }
        if (!empty) continue;
        return (a + b + c) / 3.0f;
    }
    return std::nullopt;
}

inline bool anyEdgeCrosses(const std::vector<glm::vec2>& a,
                           const std::vector<glm::vec2>& b) {
    for (std::size_t i = 0; i < a.size(); ++i) {
        const glm::vec2& a0 = a[i];
        const glm::vec2& a1 = a[(i + 1) % a.size()];
        for (std::size_t j = 0; j < b.size(); ++j) {
            const glm::vec2& b0 = b[j];
            const glm::vec2& b1 = b[(j + 1) % b.size()];
            // Edges that meet at a shared endpoint touch there and cannot
            // properly cross. segmentsCross cannot tell in float: the cross
            // product at the shared point is rounding noise above its epsilon
            // (3B-6c-2b), so the shared point is decided here, exactly.
            if (a0 == b0 || a0 == b1 || a1 == b0 || a1 == b1) continue;
            if (segmentsCross(a0, a1, b0, b1)) return true;
        }
    }
    return false;
}

inline bool anyVertexInside(const std::vector<glm::vec2>& of,
                            const std::vector<glm::vec2>& in) {
    for (const glm::vec2& v : of) {
        if (pointStrictlyInside(in, v)) return true;
    }
    return false;
}

inline bool anyEdgeMidpointInside(const std::vector<glm::vec2>& of,
                                  const std::vector<glm::vec2>& in) {
    for (std::size_t i = 0; i < of.size(); ++i) {
        if (pointStrictlyInside(in, (of[i] + of[(i + 1) % of.size()]) * 0.5f)) {
            return true;
        }
    }
    return false;
}

// Do two rings overlap: do their interiors share area? Touching is NOT
// overlap -- a shared corner, a shared edge, a node on the other's edge, edges
// lying along each other with the interiors on opposite sides.
//
// In this order, true at the first hit:
//   1. an edge of a properly crosses an edge of b;
//   2. a vertex of a is strictly inside b, or of b in a;
//   3. the midpoint of an edge of a is strictly inside b, or of b in a;
//   4. one interior point of each ring is strictly inside the other.
// Otherwise false. Step 4 is what finds identical rings, which share every
// vertex and edge and so offer steps 1 to 3 nothing strictly inside.
inline bool ringsOverlap(const std::vector<glm::vec2>& a,
                         const std::vector<glm::vec2>& b) {
    if (anyEdgeCrosses(a, b)) return true;
    if (anyVertexInside(a, b) || anyVertexInside(b, a)) return true;
    if (anyEdgeMidpointInside(a, b) || anyEdgeMidpointInside(b, a)) return true;
    const std::optional<glm::vec2> ia = ringInteriorPoint(a);
    const std::optional<glm::vec2> ib = ringInteriorPoint(b);
    if (ia && ib && pointStrictlyInside(b, *ia) && pointStrictlyInside(a, *ib)) {
        return true;
    }
    return false;
}

// Every pair of rings that overlap, each once, lower index first.
inline std::vector<std::pair<std::size_t, std::size_t>> overlappingRingPairs(
        const std::vector<std::vector<glm::vec2>>& rings) {
    std::vector<std::pair<std::size_t, std::size_t>> out;
    for (std::size_t i = 0; i < rings.size(); ++i) {
        for (std::size_t j = i + 1; j < rings.size(); ++j) {
            if (ringsOverlap(rings[i], rings[j])) out.emplace_back(i, j);
        }
    }
    return out;
}

// ---- the region value type ------------------------------------------------

class Region {
public:
    Region() = default;

    // Why a ring is not constructible. Empty string when it is.
    //
    // ORDER MATTERS. Self-intersection is tested before area, because a
    // bowtie's lobes have opposite signed area and cancel to zero -- an area
    // test placed first reports "degenerate", which is the right verdict for
    // the wrong reason and sends the author looking for a collapsed region
    // instead of a swapped vertex. Same failure as DECISIONS.md D-007.
    static std::string invalidReason(const std::vector<NodeID>& ids,
                                     const std::vector<glm::vec2>& p) {
        if (ids.size() < 3) return "fewer than three nodes";
        for (std::size_t i = 0; i < ids.size(); ++i) {
            for (std::size_t j = i + 1; j < ids.size(); ++j) {
                if (ids[i] == ids[j]) return "repeated node";
            }
        }
        if (ringSelfIntersects(p)) return "self-intersecting";
        if (std::fabs(ringArea2(p)) < kAreaEpsilon) {
            return "degenerate: area below epsilon";
        }
        return "";
    }

    static bool make(std::vector<NodeID> ids,
                     const std::vector<glm::vec2>& p,
                     Region& out) {
        if (!invalidReason(ids, p).empty()) return false;
        out.ids_ = std::move(ids);
        const float a2 = ringArea2(p);
        out.constructionSign_ = (a2 > 0.0f) ? 1 : -1;
        out.convex_ = ringIsConvex(p);
        return true;
    }

    const std::vector<NodeID>& ids() const { return ids_; }
    std::size_t size() const { return ids_.size(); }

    // Winding recorded at construction, so the animated-position flip test
    // (architecture doc 8.6) has a comparand at any arity.
    int  constructionSign() const { return constructionSign_; }

    // Information, not a verdict. See DECISIONS.md D-016b (D-C).
    bool convex() const { return convex_; }

    // Weights for a point, dispatching on arity.
    //
    // Three nodes take the barycentric path; the rest take MVC. The two agree
    // at N = 3 -- asserted by the N3AGREE vectors rather than assumed -- which
    // is what makes this an extension rather than a replacement.
    RingResult evaluate(const std::vector<glm::vec2>& p,
                        const glm::vec2& v,
                        const std::vector<float>& bias) const {
        RingResult out;
        if (ids_.size() == 3) {
            const BarycentricResult b =
                solveBiased(p[0], p[1], p[2], v,
                            bias[0], bias[1], bias[2]);
            if (!b.valid) return out;
            out.w.assign(b.w.begin(), b.w.end());
            out.valid = true;
            return out;
        }

        out = solveRing(p, v);
        if (!out.valid) return out;

        // Per-node bias, applied before renormalization exactly as it is for
        // triangles (architecture doc 6.3). The same rule at any arity.
        float total = 0.0f;
        for (std::size_t i = 0; i < out.w.size(); ++i) {
            out.w[i] *= bias[i];
            total += out.w[i];
        }
        if (std::fabs(total) < kAreaEpsilon) {
            out.valid = false;
            return out;
        }
        const float inv = 1.0f / total;
        for (float& x : out.w) x *= inv;
        return out;
    }

    // Is the point inside this region?
    //
    // Three nodes: barycentric non-negativity, unchanged -- for a triangle
    // that IS geometric containment, and 31 vectors depend on it exactly.
    //
    // Four or more: geometric point-in-ring. NOT weight sign, which agrees
    // with geometry only for convex shapes and silently refused most of a
    // non-convex region's interior (DECISIONS.md D-018).
    bool contains(const std::vector<glm::vec2>& p, const glm::vec2& v,
                  float eps = kEdgeEpsilon) const {
        if (ids_.size() == 3) {
            const BarycentricResult b = solveRaw(p[0], p[1], p[2], v);
            if (!b.valid) return false;
            return b.w[0] >= -eps && b.w[1] >= -eps && b.w[2] >= -eps;
        }
        return ringContains(p, v, eps);
    }

private:
    std::vector<NodeID> ids_;
    int  constructionSign_ = 0;
    bool convex_ = true;
};

} // namespace ofxManifold
