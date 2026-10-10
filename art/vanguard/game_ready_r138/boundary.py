"""Trace the actual shield front's planar boundary, including shared vertices.

The front has material seam/hole junctions, so degree-two-only traversal is not
valid. Directed planar half-edge traversal extracts closed faces; the largest
absolute area is the outside silhouette. No convex-hull approximation or bitmap
painting is used. Coordinates are in the donor's native x/z plane.
"""
import math
from collections import Counter, defaultdict


def trace(vertices, faces):
    points = {i: (round(v[0], 6), round(v[2], 6)) for i, v in enumerate(vertices)}
    counts = Counter(tuple(sorted((points[a], points[b])))
                     for f in faces for a, b in zip(f, f[1:]+f[:1]) if points[a] != points[b])
    assert max(counts.values()) <= 2, 'Nonmanifold projected edge'
    edges = [edge for edge, count in counts.items() if count == 1]
    neighbors = defaultdict(set)
    for a, b in edges: neighbors[a].add(b); neighbors[b].add(a)
    assert all(len(v) >= 2 for v in neighbors.values()), 'Open boundary'
    remaining = {(a, b) for a, b in edges} | {(b, a) for a, b in edges}
    loops = []
    while remaining:
        first = min(remaining); edge = first; path = []
        for _ in range(len(edges)*2+1):
            assert edge in remaining, ('Boundary traversal reused a half edge', edge)
            remaining.remove(edge); a, b = edge; path.append(a)
            reverse = math.atan2(a[1]-b[1], a[0]-b[0])
            candidates = [p for p in neighbors[b] if p != a]
            nxt = min(candidates, key=lambda p: (reverse-math.atan2(p[1]-b[1], p[0]-b[0])) % (2*math.pi))
            edge = (b, nxt)
            if edge == first: break
        else: raise AssertionError('Boundary loop did not close')
        area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(path, path[1:]+path[:1]))/2
        loops.append((area, path))
    area, outline = max(loops, key=lambda pair: abs(pair[0]))
    assert abs(area) > .15 and len(outline) >= 4, 'Missing complete front silhouette'
    return {'outline': outline, 'nativeArea': abs(area), 'edges': len(edges),
            'loopCount': len(loops), 'junctions': sum(len(v)>2 for v in neighbors.values())}
