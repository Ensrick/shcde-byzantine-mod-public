"""Debug one coverage ray: every mesh it hits (both directions) with distance. Read-only.
Usage: blender -b SCENE --python debug_ray.py -- SIDE T ANGLE
"""
import bpy, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
s, ti, a = argv[0], float(argv[1]), int(argv[2])
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb = rig.pose.bones
W = rig.matrix_world
sh = W @ pb['upperarm_' + s].head
el = W @ pb['lowerarm_' + s].head
ax = (el - sh).normalized()
L = (el - sh).length
ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
p1 = (ref - ax * ref.dot(ax)).normalized()
p2 = ax.cross(p1)
c = sh + ax * L * ti
ang = a * math.pi / 12
d = p1 * math.cos(ang) + p2 * math.sin(ang)
print('RAY origin', tuple(round(x, 4) for x in c), 'dir', tuple(round(x, 3) for x in d), flush=True)
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    tree = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
    for sign in (1, -1):
        hits = []
        start = c.copy()
        for _ in range(6):
            h = tree.ray_cast(start, d * sign, .3)
            if h[0] is None:
                break
            dist = (h[0] - c).length
            mat = o.material_slots[me.polygons[h[2]].material_index].material.name if o.material_slots else None
            hits.append((round(dist, 4), mat))
            start = h[0] + d * sign * 1e-4
        if hits:
            print('HIT', '+' if sign > 0 else '-', o.name, hits, flush=True)
    e.to_mesh_clear()
