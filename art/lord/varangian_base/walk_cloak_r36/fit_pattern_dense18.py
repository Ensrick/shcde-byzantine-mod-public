"""Dense physical shoulder mantle around actual equipped armor.

Upper intervals5->18; lower23 identical. No playback projection/subdivision."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UPPER_INTERVALS = 18
LOWER_INTERVALS = 23
ROWS, COLS = UPPER_INTERVALS + LOWER_INTERVALS + 1, 37
PINS = np.asarray([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int32)


def make_pattern(surfaces, clearance=.014):
    trees = {n: BVHTree.FromPolygons(v, t, all_triangles=True)
             for n, (v, t) in surfaces.items() if len(v) and len(t)}
    assert trees and len(trees) >= 20, 'Missing current equipped collision inventory'
    center = np.array([.015, .085])
    vertices = []
    offsets = []
    for r in range(ROWS):
        if r <= UPPER_INTERVALS:
            u = r / UPPER_INTERVALS
            start = .16 + (math.pi / 2 - .16) * (u*u*(3-2*u))
            rx = .145 + .205*u
            ry = .155 + .065*u
            zmid = 1.384 - .172*u
            zfront = 1.305 - .093*u
        else:
            u = (r-UPPER_INTERVALS)/LOWER_INTERVALS
            start = math.pi / 2
            rx = .350 + .018*u
            ry = .220 + .04*u
            zmid = zfront = 1.212 - .89*u
        for c in range(COLS):
            theta = start + (2*math.pi - 2*start)*c/(COLS-1)
            direction = np.array([-math.sin(theta), -math.cos(theta), 0.])
            # zfront only affects front-facing shoulder mantle; back skirt is level.
            front = max(math.cos(theta), 0.)
            z = zmid + (zfront-zmid)*front
            p = np.array([center[0]-rx*math.sin(theta), center[1]-ry*math.cos(theta), z])
            origin = Vector((center[0]+direction[0]*1.5, center[1]+direction[1]*1.5, z))
            inward = Vector(-direction)
            outside = None
            # First inward hit is the actual outer surface at this X/Y ray.
            for n, tree in trees.items():
                if n.startswith('Chest clasp'):
                    continue  # Physical closure remains visible in front; checked separately.
                location, normal, index, distance = tree.ray_cast(origin, inward, 1.5)
                if location is not None:
                    radius = float((np.array(location)[:2]-center) @ direction[:2])
                    if outside is None or radius > outside:
                        outside = radius
            old_radius = float((p[:2]-center) @ direction[:2])
            new_radius = max(old_radius, (outside+clearance) if outside is not None else old_radius)
            p[:2] = center + new_radius*direction[:2]
            vertices.append(p)
            offsets.append(new_radius-old_radius)
    vertices = np.asarray(vertices)
    # Slightly over-sample the outer envelope per quad before choosing the
    # initial pattern. Only the new garment is fitted; simulation output is never projected.
    for iteration in range(12):
        changes = np.zeros(len(vertices))
        for r in range(ROWS-1):
            for c in range(COLS-1):
                ids = [r*COLS+c, r*COLS+c+1, (r+1)*COLS+c, (r+1)*COLS+c+1]
                for a in (.25, .5, .75):
                    for b in (.25, .5, .75):
                        p = ((1-a)*(1-b)*vertices[ids[0]] + (1-a)*b*vertices[ids[1]]
                             + a*(1-b)*vertices[ids[2]] + a*b*vertices[ids[3]])
                        radial = p[:2]-center
                        length = np.linalg.norm(radial)
                        if length < 1e-5:
                            continue
                        direction = np.r_[radial/length, 0.]
                        origin = Vector((center[0]+direction[0]*1.5, center[1]+direction[1]*1.5, p[2]))
                        for n, tree in trees.items():
                            if n.startswith('Chest clasp'):
                                continue
                            hit = tree.ray_cast(origin, Vector(-direction), 1.5)[0]
                            if hit is not None:
                                wanted = float((np.array(hit)[:2]-center) @ direction[:2])+clearance
                                if wanted > length:
                                    changes[ids] = np.maximum(changes[ids], wanted-length+.002)
        if changes.max() < .0001:
            break
        # Fit smooth new pattern coherently, never stretch a neighbor across fixed old pins.
        grid = changes.reshape(ROWS, COLS)
        for repeat in range(2):
            nxt = grid.copy()
            nxt[1:] = np.maximum(nxt[1:], grid[:-1]*.65)
            nxt[:-1] = np.maximum(nxt[:-1], grid[1:]*.65)
            nxt[:,1:] = np.maximum(nxt[:,1:], grid[:,:-1]*.65)
            nxt[:,:-1] = np.maximum(nxt[:,:-1], grid[:,1:]*.65)
            grid = nxt
        displacement = grid.ravel()
        radial = vertices[:,:2]-center
        radial /= np.linalg.norm(radial, axis=1)[:,None]
        vertices[:,:2] += radial*displacement[:,None]
    # Actual V1 exact-contact review localized fifteen contacts to the tiny
    # left clasp-tip quad. Fit only that new closure tip, with a soft neighbor blend.
    vertices[0,1] -= .010
    vertices[1,1] -= .003
    vertices[COLS,1] -= .003
    assert np.isfinite(vertices).all()
    assert np.abs(vertices[:,:2]).max() < .65, 'New cloak inflated beyond garment scale'
    faces = [(r*COLS+c, r*COLS+c+1, (r+1)*COLS+c+1, (r+1)*COLS+c)
             for r in range(ROWS-1) for c in range(COLS-1)]
    return vertices, faces, {'rows': ROWS, 'columns': COLS, 'upper_intervals': UPPER_INTERVALS, 'lower_intervals': LOWER_INTERVALS, 'pins': PINS.tolist(),
                             'rest_state': 'Same fitted 3D coordinates; no mean-row flattening',
                             'clearance_m': clearance, 'radial_input_fit_iterations': iteration+1,
                             'maximum_initial_ray_offset_m': max(offsets)}
