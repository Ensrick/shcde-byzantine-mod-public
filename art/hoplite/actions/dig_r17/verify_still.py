"""Reopen the saved R17 still and re-run the gates independently of the render session.

Usage: blender -b out/hoplite_dig_start_r17.blend --python verify_still.py
Checks: frozen profile/skins (sleeves = frozen sleeve join), native anatomy, actual contacts, both grips
relative to the shovel, nonempty distal arm/hand/padded-sleeve surfaces vs cuirass (zero crossings).
Scope: one static pose; not full-volume, shoulder-closure or motion proof.
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H)]
from contact_guard_r17 import ContactGuardR17

PRINTS_SHA = '00e42c4dafd22b12c9e93b5b018017c486916d12e26aef6444a8a62c3ef9e0ca'
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
g = ContactGuardR17(rig, H.parent / 'dig_grip_r14' / 'surface_calibration.json', PRINTS_SHA)
g.check()
contacts = g.require_dig_contacts()


def evaluated(n):
    o = bpy.data.objects[n]
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = e.to_mesh()
    T = rig.matrix_world.inverted() @ e.matrix_world
    v = [T @ x.co for x in mesh.vertices]
    f = [list(p.vertices) for p in mesh.polygons]
    weights = [[(o.vertex_groups[a.group].name, a.weight) for a in x.groups] for x in mesh.vertices]
    e.to_mesh_clear()
    return v, f, weights


def surface(v, f):
    return BVHTree.FromPolygons(v, f, all_triangles=False, epsilon=.000001)


av, af, _ = evaluated('Byzantine_Quilted_Cuirass')
armor = surface(av, af)
result = {}
for side in 'lr':
    vv, ff = [], []
    for name in ['Male_Peasant_Arms', 'Male_Peasant_Body', 'Byzantine_Padded_Sleeve_' + side.upper()]:
        v, f, w = evaluated(name)   # full saved modifiers, as R16 verify_still
        ids = {i for i, ww in enumerate(w) if sum(wt for n, wt in ww if n in ['lowerarm_' + side, 'hand_' + side, 'HOPLITE_DIG_R5_ARM_' + side.upper() + '_Twist'] or (n.endswith('_' + side) and any(n.startswith(p) for p in ['thumb', 'index', 'middle', 'ring', 'pinky']))) > .75}
        faces = [x for x in f if all(i in ids for i in x)]
        used = sorted({i for x in faces for i in x})
        mapping = {j: i + len(vv) for i, j in enumerate(used)}
        ff.extend([[mapping[i] for i in x] for x in faces])
        vv.extend([v[i] for i in used])
    assert vv and ff, 'Empty arm coverage'
    result[side] = {'vertices': len(vv), 'faces': len(ff), 'armor_triangle_crossings': len(surface(vv, ff).overlap(armor))}
    assert result[side]['armor_triangle_crossings'] == 0, 'Distal arm intersects cuirass ' + side
pose = json.loads((H / 'pose.json').read_text())
shovel = rig.matrix_world.inverted() @ bpy.data.objects['B3_Shovel'].matrix_world
assert max(abs(shovel[i][j] - pose['tool'][i][j]) for i in range(4) for j in range(4)) < 1e-5, 'Shovel hold changed'
lock = {}
for s in 'lr':
    rel = shovel.inverted() @ rig.pose.bones['hand_' + s].matrix
    ref = Matrix(pose['locked_grip']['hand_rel_tool'][s])
    lock[s] = max(abs(rel[i][j] - ref[i][j]) for i in range(4) for j in range(4))
    assert lock[s] < 1e-5, 'Grip relative to shovel changed ' + s
(H / 'out' / 'reopened_checks.json').write_text(json.dumps({
    'scope': 'One saved static pose; nonempty distal arm, hand and padded sleeve triangle checks against cuirass; not full-volume or shoulder-closure proof',
    'anatomy': g.observation(), 'grip_relative_to_shovel_max_error': lock, 'contacts': contacts, 'distal_arms': result,
    'sleeve_join': 'sleeve_join_r1 frozen fingerprints enforced by ContactGuardR17', 'author_approved': False, 'installed': False}, indent=2) + '\n')
print('R17_REOPENED_CHECKS', json.dumps(result), json.dumps(lock), flush=True)
