"""R61 belt axe (head resting on the belt) on the approved R27 level shot (its own scene and
renderer).

Copy of belt_axe_angle_r60/shot_r60.py reading anchor_r61.json (4 cm below R58, 2 cm in); where the
skirt or a leg would pass into the haft it leans out about the belt, the least that clears them,
smoothed over neighbouring frames (r60.lean_swing, same rule).

Same method as belt_axe_r52/shot.py: imports R27's audit chain unchanged and wraps the show
step its renderer calls; after R27 poses the body, the 75% axe is placed from the cuirass
anchor (transferred by undeformed coordinates). Writes only to
D:/CodexArtReviews/sentinel_belt_axe_rest_r61/out.

  blender -b -t 2 --python-exit-code 1 --python shot_r61.py
"""
import importlib.util, json, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r61_r27_audit', HERE.parent / 'rear_foot_r27/audit.py')
au = importlib.util.module_from_spec(sp)
sp.loader.exec_module(au)
pk = au.pk
m = pk.m
c = m.c
_sp = importlib.util.spec_from_file_location('r61_axe_scale', HERE.parent / 'belt_axe_r52/axe_scale.py')
axe_scale = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(axe_scale)
OUT = Path('D:/CodexArtReviews/sentinel_belt_axe_rest_r61/out')
DATA = json.loads((HERE / 'anchor_r61.json').read_text())
REL = Matrix(DATA['rel'])
LOOP_Z = DATA['loop_z']
STEP = 4  # every 4th native 60 fps frame: 15 fps preview
LEGS = ('Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Body')   # the skirt pushes too
HARD = ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_R', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Quilted_Cuirass',
        'Hip_Quiver_Strap', 'Shared_Humanoid_Rectangular_Buckle', 'Sentinel_Hip_Quiver', 'Hoplite_Shoulder_Cover_R')
TRI = None


def world_mesh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = [ob.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return co, tris


def anchor_frame(co):
    v0, v1, v2 = (co[i] for i in TRI)
    x = (v1 - v0).normalized()
    nrm = (v1 - v0).cross(v2 - v0).normalized()
    y = nrm.cross(x)
    return Matrix.Translation((v0 + v1 + v2) / 3) @ Matrix((x, y, nrm)).transposed().to_4x4()


SIGN = json.loads((HERE.parent / 'belt_axe_angle_r60/tilt_scan.json').read_text())['outward_sign']


def lean_rot(deg):
    piv = Vector((0, 0, LOOP_Z))
    return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(SIGN * deg), 4, 'X') @ Matrix.Translation(-piv)


def lean_need(axe_data, w, names):
    """Least outward lean (whole degrees, about the belt) that clears legs and skirt, no new hard."""
    trees = {}
    for n in names:
        co, tris = world_mesh(bpy.data.objects[n])
        trees[n] = BVHTree.FromPolygons(co, tris, all_triangles=True)
    local = [v.co.copy() for v in axe_data.vertices]
    axe_data.calc_loop_triangles()
    atris = [tuple(t.vertices) for t in axe_data.loop_triangles]

    def count(mw):
        t = BVHTree.FromPolygons([mw @ v for v in local], atris, all_triangles=True)
        legs = sum(len(t.overlap(trees[k])) for k in LEGS if k in trees)
        hard = sum(len(t.overlap(tr)) for k, tr in trees.items() if k in HARD or k.startswith('Sentinel_Alt_Round'))
        skirt = len(t.overlap(trees['Male_Peasant_Body'])) if 'Male_Peasant_Body' in trees else 0
        return legs, hard, skirt

    base = count(w)
    if base[0] == 0:
        return 0, base, base
    for deg in range(1, 41):
        c_ = count(w @ lean_rot(deg))
        if c_[0] == 0 and c_[1] <= base[1]:
            return deg, base, c_
    return -1, base, base


def main():
    global TRI
    c.a.r18.CANDIDATE = m.CANDIDATE
    sen = m.setup()
    sen.rig.animation_data.action = bpy.data.actions[m.ACTION]
    path = m.Path(sen)
    front = sen.H.to_3x3() @ sen.chest_front(path.rows[20]['pose'])
    zero = -90 - math.degrees(math.atan2(front.y, front.x))
    axe = bpy.data.objects['Sentinel_Hand_Axe']
    belt = bpy.data.objects.new('Sentinel_Belt_Axe', axe.data)
    axe_scale.apply(belt)                  # the author's 75% axe (mesh data, in RAM only)
    bpy.context.scene.collection.objects.link(belt)
    belt.parent = sen.tt
    belt.matrix_parent_inverse = Matrix.Identity(4)
    me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
    TRI, err = [], 0.0
    for target in DATA['anchor_rest_object_space']:
        t = Vector(target)
        i = min(range(len(me.vertices)), key=lambda k: (me.vertices[k].co - t).length)
        TRI.append(i)
        err = max(err, (me.vertices[i].co - t).length)
    print('R61 SHOT anchor', TRI, 'max match error m', err, flush=True)
    assert err < 1e-5, 'cuirass differs between scenes; anchor cannot be transferred'
    names = [o.name for o in sen.body] + [sen.quiver.name, 'Hip_Quiver_Strap'] + [o.name for o in sen.review_shield]
    names = [n for n in dict.fromkeys(names) if n in bpy.data.objects and not bpy.data.objects[n].hide_render]
    root = m.prior.source
    original = root.old.show
    state = {'lean': 0.0}

    def show(s, f):
        original(s, f)
        bpy.context.view_layer.update()
        w = s.tt.matrix_world.inverted() @ (anchor_frame(world_mesh(bpy.data.objects['Byzantine_Quilted_Cuirass'])[0]) @ REL)
        belt.matrix_basis = w @ lean_rot(state['lean'])
        belt.hide_render = belt.hide_viewport = False

    root.old.show = show
    last = round(path.duration * m.FPS)
    frames = sorted(set(list(range(0, last + 1, STEP)) + [last]))
    # Pass 1: the lean each frame needs.
    need, rows = [], []
    for n, j in enumerate(frames):
        f = pk.native(sen, j / m.FPS)
        state['lean'] = 0.0
        sen.tt.rotation_euler.z = 0
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        deg, before, after = lean_need(belt.data, belt.matrix_world, names)
        need.append(max(deg, 0))
        rows.append({'frame_60fps': j, 'lean_need_deg': deg, 'legs_hard_skirt_rigid': before, 'legs_hard_skirt': after})
        print('R61 SHOT LEAN', n, j, deg, before, after, flush=True)
    # Smooth: the largest need within +-1 frame, then a 1-2-1 average lifted back over the need.
    k_ = len(need)
    dil = [max(need[max(0, i - 1):i + 2]) for i in range(k_)]
    eased = [max(need[i], (dil[max(0, i - 1)] + 2 * dil[i] + dil[min(k_ - 1, i + 1)]) / 4) for i in range(k_)]
    previous = root.OUT
    root.OUT = OUT
    try:
        for n, j in enumerate(frames):
            f = pk.native(sen, j / m.FPS)
            f['phase'] = n + 1
            state['lean'] = eased[n]
            for name, angle in (('quarter', 45), ('front', zero), ('right', zero - 90)):
                root.render(sen, f, 'shot_' + name, angle)
            root.render(sen, f, 'shot_game', 45, True)
            print('R61 SHOT', n, j, flush=True)
    finally:
        root.OUT = previous
    (HERE / 'shot_inputs.json').write_text(json.dumps({'r27_candidate_sha256': c.shot.sha(m.CANDIDATE),
                                                        'frames_60fps': frames, 'step': STEP, 'anchor': 'anchor_r61.json',
                                                        'lean': rows, 'outward_sign': SIGN,
                                                        'eased_deg': [round(x, 1) for x in eased]},
                                                       indent=2) + '\n', encoding='utf-8', newline='\n')


main()
