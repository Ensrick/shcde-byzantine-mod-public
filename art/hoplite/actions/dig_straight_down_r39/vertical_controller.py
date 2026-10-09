"""Static R39 target: world-down translation only; no body or grip controller."""
import math
from mathutils import Vector


def reach_intervals(shoulder, wrist, a, b, flex_bounds=(3, 150)):
    r = wrist - shoulder
    h2, z = r.x*r.x + r.y*r.y, r.z
    min2 = a*a+b*b+2*a*b*math.cos(math.radians(flex_bounds[1]))
    max2 = a*a+b*b+2*a*b*math.cos(math.radians(flex_bounds[0]))
    U, L = max2-h2, min2-h2
    intervals = []
    if U >= -1e-12:
        u = math.sqrt(max(0, U))
        candidates = [(z-u, z+u)] if L <= 0 else [(z-u, z-math.sqrt(L)), (z+math.sqrt(L), z+u)]
        intervals = [[max(0, lo), hi] for lo,hi in candidates if hi>=max(0,lo)]
    return {'r_world': list(r), 'horizontal_squared_m2': h2, 'min_span_m': math.sqrt(min2),
            'max_span_m': math.sqrt(max2), 'downward_intervals_m': intervals,
            'initial_reachable': any(lo<=1e-9 and hi>=0 for lo,hi in intervals)}


def shared_intervals(left, right):
    rows = []
    for a,b in left:
        for c,d in right:
            lo,hi = max(a,c), min(b,d)
            if hi>=lo:
                rows.append([lo,hi])
    return rows


def target(initial, down_m):
    result = initial.copy()
    result.translation -= Vector((0,0,down_m))
    return result
