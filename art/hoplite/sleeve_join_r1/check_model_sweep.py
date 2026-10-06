"""Model-level sleeve coverage: sweep each arm through its range and ray-test the tunic/sleeve join.

Poses: upper arm aimed at 5 elevations x 5 headings (front, across, side, back-side) from hanging,
3 twists about the arm and 3 elbow bends; clavicles and torso at rest. Plus every frame (step 2) of
each action stored in the scene. Rays as check_coverage.py: t = 0.50..0.95 of the posed upper arm,
24 angles, 0.16 m, against evaluated tunic linen + padded sleeve.
Usage: blender -b SCENE --python check_model_sweep.py -- REPORT.json
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

report_path = Path(sys.argv[sys.argv.index('--') + 1])
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
RANGE = .16


def tree(obj, material_filter=None):
    dg = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(dg)
    me = e.to_mesh()
    W = e.matrix_world
    verts = [W @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons
             if material_filter is None or (obj.material_slots[p.material_index].material and material_filter in obj.material_slots[p.material_index].material.name)]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def coverage(sides='lr'):
    bpy.context.view_layer.update()
    tun = tree(bpy.data.objects['Male_Peasant_Body'], 'Linen')
    out = {}
    pb = rig.pose.bones
    W = rig.matrix_world
    for s in sides:
        sl = tree(bpy.data.objects['Byzantine_Padded_Sleeve_' + s.upper()])
        sh = W @ pb['upperarm_' + s].head
        el = W @ pb['lowerarm_' + s].head
        ax = (el - sh).normalized()
        L = (el - sh).length
        ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
        p1 = (ref - ax * ref.dot(ax)).normalized()
        p2 = ax.cross(p1)
        open_, poke = 0, 0
        worst = 0
        for ti in [x / 1000 for x in range(500, 951, 25)]:
            c = sh + ax * L * ti
            for a in range(24):
                ang = a * math.pi / 12
                d = p1 * math.cos(ang) + p2 * math.sin(ang)
                ht = tun.ray_cast(c, d, RANGE)
                hs = sl.ray_cast(c, d, RANGE)
                if ht[0] is None and hs[0] is None:
                    open_ += 1
                elif ht[0] is not None and hs[0] is not None and hs[3] > ht[3] + .0015:
                    poke += 1
                    worst = max(worst, hs[3] - ht[3])
        out[s] = (open_, poke, round(worst, 4))
    return out


def reset():
    if rig.animation_data:
        rig.animation_data.action = None
    for p in rig.pose.bones:
        p.matrix_basis = Matrix()


rows = []
reset()
rows.append({'pose': 'rest', **{k: v for k, v in coverage().items()}})
# Elbow flex sign: the one that moves the hand forward (-Y) with the arm hanging.
bones = rig.data.bones
flex_sign = {}
for s in 'lr':
    reset()
    bpy.context.view_layer.update()
    h0 = rig.pose.bones['hand_' + s].head.copy()
    rig.pose.bones['lowerarm_' + s].matrix_basis = Matrix.Rotation(math.radians(60), 4, 'X')
    bpy.context.view_layer.update()
    flex_sign[s] = 1 if rig.pose.bones['hand_' + s].head.y < h0.y else -1
reset()
down = Vector((0, 0, -1))
fwd = Vector((0, -1, 0))
for s in 'lr':
    outv = Vector((1, 0, 0)) if s == 'l' else Vector((-1, 0, 0))
    b = bones['upperarm_' + s]
    rest_dir = (b.tail_local - b.head_local).normalized()
    for elev in (20, 60, 90, 120, 150):
        for az in (-30, 0, 45, 90, 135):
            if az == 135 and elev >= 120:
                continue
            e, z = math.radians(elev), math.radians(az)
            d = (down * math.cos(e) + (fwd * math.cos(z) + outv * math.sin(z)) * math.sin(e)).normalized()
            for twist in (-40, 0, 40):
                for flex in (10, 70, 120):
                    reset()
                    bpy.context.view_layer.update()
                    pbu = rig.pose.bones['upperarm_' + s]
                    q = Quaternion(d, math.radians(twist)) @ rest_dir.rotation_difference(d)
                    M = pbu.matrix.copy()
                    R = q.to_matrix().to_4x4() @ Matrix.Translation(-M.translation)
                    pbu.matrix = Matrix.Translation(M.translation) @ R @ M
                    bpy.context.view_layer.update()
                    rig.pose.bones['lowerarm_' + s].matrix_basis = Matrix.Rotation(math.radians(flex * flex_sign[s]), 4, 'X')
                    cov = coverage(s)
                    rows.append({'pose': f'{s} elev{elev} az{az} tw{twist} flex{flex}', s: cov[s]})
reset()
# Stored actions, every 2nd frame.
for act in bpy.data.actions:
    if not any(f.data_path.startswith('pose.bones') for f in act.fcurves):
        continue
    rig.animation_data_create()
    rig.animation_data.action = act
    f0, f1 = (int(x) for x in act.frame_range)
    for fr in range(f0, f1 + 1, 2):
        scene.frame_set(fr)
        rows.append({'pose': f'{act.name}@{fr}', **coverage()})
reset()
tot = {'poses': len(rows), 'open_rays': sum(r.get(s, (0, 0, 0))[0] for r in rows for s in 'lr'),
       'poses_with_open': sum(1 for r in rows if any(r.get(s, (0, 0, 0))[0] for s in 'lr')),
       'poke_rays': sum(r.get(s, (0, 0, 0))[1] for r in rows for s in 'lr'),
       'max_poke_m': max(r.get(s, (0, 0, 0))[2] for r in rows for s in 'lr')}
worst = sorted(rows, key=lambda r: -max(r.get(s, (0, 0, 0))[0] for s in 'lr'))[:12]
report_path.write_text(json.dumps({'file': bpy.data.filepath, 'flex_sign': flex_sign, 'totals': tot, 'worst_open': worst, 'rows': rows}, indent=1))
print('SWEEP', json.dumps(tot), flush=True)
print('WORST', json.dumps(worst), flush=True)
