"""Wider visible leather reins with full strap-section neck clearance."""
import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rear_saddle_r31 as rear

WIDTH = .032
THICK = .006
MARGIN = .008
COUNT = 81


def section(points, side):
    normals, corners = [], []
    for i, p in enumerate(points):
        t = (points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        n = Vector((side,0,0))
        n = (n-t*n.dot(t)).normalized()
        if n.length < .5:
            n = t.cross(Vector((0,0,1))).normalized()
        w = t.cross(n).normalized()
        normals.append(n)
        corners.append([p+w*sw*WIDTH/2+n*sn*THICK/2 for sw,sn in ((-1,-1),(1,-1),(1,1),(-1,1))])
    return normals, corners


def safe_path(tree, start, end, side):
    points = []
    for i in range(COUNT):
        t = i/(COUNT-1)
        p = start.lerp(end,t)
        p.x += side*.24*math.sin(math.pi*t)
        p.z -= .05*math.sin(math.pi*t)
        points.append(p)
    # First solve the full centerline swept radius, not just a point at the
    # horse surface. Include a little smoothing, reprojecting after each pass.
    radius = math.hypot(WIDTH/2,THICK/2)+MARGIN
    def corridor(p, t):
        # The far rein must cross above the withers on its way to the free
        # hand, rather than switching nearest-surface branches through neck.
        if side*end.x < 0 and .45 < t < .99:
            hit,_,_,_ = tree.ray_cast(Vector((p.x,p.y,3.5)),Vector((0,0,-1)),4.)
            if hit is not None:
                p.z = max(p.z,hit.z+radius+.006)
        return p
    for iteration in range(20):
        if iteration < 14:
            old = [p.copy() for p in points]
            for i in range(1,COUNT-1):
                points[i] = old[i]*.65+(old[i-1]+old[i+1])*.175
        for i in range(1,COUNT-1):
            p = corridor(points[i], i/(COUNT-1))
            hit,n,_,_ = tree.find_nearest(p)
            signed = (p-hit).dot(n)
            if signed < radius:
                points[i] = hit+n*radius
            points[i] = corridor(points[i], i/(COUNT-1))
    # Fixed bit/palm ends: inspect actual four corners, where a full bounding
    # radius is overly conservative for the bit's flat strap orientation.
    for iteration in range(10):
        normals,corners = section(points,side)
        changed = False
        for i in range(1,COUNT-1):
            push = Vector()
            for q in corners[i]:
                hit,n,_,_ = tree.find_nearest(q)
                signed = (q-hit).dot(n)
                if signed < MARGIN:
                    push += n*(MARGIN-signed)
            if push.length > 1e-7:
                points[i] += push
                changed = True
        if not changed:
            break
    for iteration in range(12):
        for i in range(COUNT-1):
            p = (points[i]+points[i+1])*.5
            hit,n,_,_ = tree.find_nearest(p)
            signed = (p-hit).dot(n)
            if signed < radius:
                push = n*(radius-signed)
                for j in (i,i+1):
                    if 0 < j < COUNT-1:
                        points[j] += push
                        points[j] = corridor(points[j],j/(COUNT-1))
    return points, section(points,side)[0]


def apply(state,stage,base,f):
    joins = rear.apply(state,stage,base,f)
    tree = base.bm.tree_of([stage.sc.horse_mesh])
    inv = stage.sc.tt.matrix_world.inverted()
    head = f['hp']['Head']
    palm = stage.sc.tt.matrix_world @ (f['pose'].m['hand_r'] @ stage.sc.grip['r']['socket']).translation
    bm = bmesh.new()
    paths = []
    for side in (-1,1):
        bit = stage.sc.tt.matrix_world @ (head @ state['bit_head_local'][side])
        end = palm+stage.sc.tt.matrix_world.to_3x3() @ Vector((side*.008,0,0))
        # Head local X is reversed against world X on this rig. Derive the
        # physical side from the actual bit, not its local dictionary key.
        world_side = 1 if bit.x > 0 else -1
        points,normals = safe_path(tree,bit,end,world_side)
        base.br.add_band(bm,[inv@p for p in points],[(inv.to_3x3()@n).normalized() for n in normals],WIDTH,THICK)
        paths.append(points)
    base.br.replace_mesh(state['reins'],bm)
    bpy.context.view_layer.update()
    return joins,paths


def checks(state,stage,base,paths):
    co,tr = base.hc.ac.world_mesh(stage.sc.horse_mesh)
    me = stage.sc.horse_mesh.data
    names = {g.index:g.name for g in stage.sc.horse_mesh.vertex_groups}
    neck = {v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group] in ('Neck1','Neck2','Neck3')) > .2}
    assert len(neck) > 100
    tri = [list(t) for t in tr if any(int(i) in neck for i in t)]
    assert tri
    neck_tree = BVHTree.FromPolygons(co.tolist(),tri,all_triangles=True)
    rein_tree = base.bm.tree_of([state['reins']])
    overlaps = rein_tree.overlap(neck_tree)
    pairs = len(overlaps)
    signed = []
    # Actual strap vertices plus edge centers; full triangle pairs are separate.
    rc,rt = base.hc.ac.world_mesh(state['reins'])
    for p in list(rc)+[rc[t].mean(axis=0) for t in rt]:
        hit,n,_,distance = neck_tree.find_nearest(Vector(p))
        # Only samples whose closest neck triangle has a small tangential
        # displacement are used for signed normal diagnostics; open boundaries
        # cannot classify containment across head/torso regions.
        d = Vector(p)-hit
        if (d-n*d.dot(n)).length < .006:
            signed.append(d.dot(n))
    if pairs:
        print('## R32 failed triangle locations', [(a,list(rc[rt[a]].mean(axis=0))) for a,b in overlaps], flush=True)
    assert pairs == 0, f'Neck/rein triangle crossings: {pairs}'
    assert signed and min(signed) > .001, min(signed) if signed else 'empty'
    return {'neck_vertices':len(neck),'neck_triangles':len(tri),'neck_rein_triangle_crossings':pairs,
            'min_neck_normal_clearance_mm':min(signed)*1000,'normal_clearance_samples':len(signed),
            'full_horse_triangle_crossings':len(rein_tree.overlap(base.bm.tree_of([stage.sc.horse_mesh]))),
            'right_palm_endpoint_mm':[1000*(p[-1]-(stage.sc.tt.matrix_world @ (stage.sc.rig.pose.bones['hand_r'].matrix @ stage.sc.grip['r']['socket']).translation)).length for p in paths]}
