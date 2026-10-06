"""R59 belt axe at C, 12 cm lower, on the approved R27 level shot (its own scene and renderer).

Copy of belt_axe_c_r58/shot_c.py reading anchor_low.json (the R58 anchor with the axe moved
12 cm down its haft; the hook swing turns about the belt). Otherwise unchanged:

Same method as belt_axe_r52/shot.py: imports R27's audit chain unchanged and wraps the show
step its renderer calls; after R27 poses the body, the 75% axe is placed from C's cuirass
anchor (anchor_c.json, transferred by undeformed coordinates). Where a leg would pass through
the haft, the axe swings on its belt hook the least that clears it (r58.hook_swing, same rule),
eased over the neighbouring frames. Writes only to D:/CodexArtReviews/sentinel_belt_axe_low_r59/out.

  blender -b -t 2 --python-exit-code 1 --python shot_low.py
"""
import importlib.util, json, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r59_r27_audit', HERE.parent / 'rear_foot_r27/audit.py')
au = importlib.util.module_from_spec(sp)
sp.loader.exec_module(au)
pk = au.pk
m = pk.m
c = m.c
_sp = importlib.util.spec_from_file_location('r59_axe_scale', HERE.parent / 'belt_axe_r52/axe_scale.py')
axe_scale = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(axe_scale)
OUT = Path('D:/CodexArtReviews/sentinel_belt_axe_low_r59/out')
DATA = json.loads((HERE / 'anchor_low.json').read_text())
REL = Matrix(DATA['rel'])
LOOP_Z = DATA['loop_z']
STEP = 4  # every 4th native 60 fps frame: 15 fps preview
LEGS = ('Male_Peasant_Legs', 'Male_Peasant_Feet')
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


def hook_swing(axe_data, w, names):
    """Least swing on the hook (about the haft at the belt) that clears the legs, no new hard contacts."""
    trees = {}
    for n in names:
        co, tris = world_mesh(bpy.data.objects[n])
        trees[n] = BVHTree.FromPolygons(co, tris, all_triangles=True)
    local = [v.co.copy() for v in axe_data.vertices]
    axe_data.calc_loop_triangles()
    atris = [tuple(t.vertices) for t in axe_data.loop_triangles]
    piv = w @ Vector((0, 0, LOOP_Z))

    def count(mw):
        t = BVHTree.FromPolygons([mw @ v for v in local], atris, all_triangles=True)
        legs = sum(len(t.overlap(trees[k])) for k in LEGS if k in trees)
        hard = sum(len(t.overlap(tr)) for k, tr in trees.items() if k in HARD or k.startswith('Sentinel_Alt_Round'))
        skirt = len(t.overlap(trees['Male_Peasant_Body'])) if 'Male_Peasant_Body' in trees else 0
        return legs, hard, skirt

    base = count(w)
    if base[0] == 0:
        return Quaternion(), base, base, 0
    for deg in range(2, 42, 2):
        best = None
        for az in range(0, 360, 20):
            ax = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.0))
            R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-piv)
            c_ = count(R @ w)
            if c_[0] == 0 and c_[1] <= base[1] and (best is None or c_[2] < best[1][2]):
                best = (R, c_)
        if best:
            return (w.inverted() @ best[0] @ w).to_quaternion(), base, best[1], deg
    return Quaternion(), base, base, -1


def local_swing(q):
    piv = Vector((0, 0, LOOP_Z))
    return Matrix.Translation(piv) @ q.to_matrix().to_4x4() @ Matrix.Translation(-piv)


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
    print('R59 SHOT anchor', TRI, 'max match error m', err, flush=True)
    assert err < 1e-5, 'cuirass differs between scenes; anchor cannot be transferred'
    names = [o.name for o in sen.body] + [sen.quiver.name, 'Hip_Quiver_Strap'] + [o.name for o in sen.review_shield]
    names = [n for n in dict.fromkeys(names) if n in bpy.data.objects and not bpy.data.objects[n].hide_render]
    root = m.prior.source
    original = root.old.show
    state = {'swing': Quaternion()}

    def show(s, f):
        original(s, f)
        bpy.context.view_layer.update()
        w = s.tt.matrix_world.inverted() @ (anchor_frame(world_mesh(bpy.data.objects['Byzantine_Quilted_Cuirass'])[0]) @ REL)
        belt.matrix_basis = w @ local_swing(state['swing'])
        belt.hide_render = belt.hide_viewport = False

    root.old.show = show
    last = round(path.duration * m.FPS)
    frames = sorted(set(list(range(0, last + 1, STEP)) + [last]))
    # Pass 1: the swing each frame needs.
    swings, rows = [], []
    for n, j in enumerate(frames):
        f = pk.native(sen, j / m.FPS)
        state['swing'] = Quaternion()
        sen.tt.rotation_euler.z = 0
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        q, before, after, deg = hook_swing(belt.data, belt.matrix_world, names)
        swings.append(q)
        rows.append({'frame_60fps': j, 'hook_swing_deg': deg, 'legs_hard_skirt_rigid': before, 'legs_hard_skirt': after})
        print('R59 SHOT SWING', n, j, deg, before, after, flush=True)
    # Ease: a frame next to a swung one takes at least half of it.
    eased = []
    for i, q in enumerate(swings):
        for d in (-1, 1):
            if 0 <= i + d < len(swings) and swings[i + d].angle > 2 * q.angle + 1e-6:
                q = Quaternion().slerp(swings[i + d], 0.5)
        eased.append(q)
    previous = root.OUT
    root.OUT = OUT
    try:
        for n, j in enumerate(frames):
            f = pk.native(sen, j / m.FPS)
            f['phase'] = n + 1
            state['swing'] = eased[n]
            for name, angle in (('quarter', 45), ('front', zero), ('right', zero - 90)):
                root.render(sen, f, 'shot_' + name, angle)
            root.render(sen, f, 'shot_game', 45, True)
            print('R59 SHOT', n, j, flush=True)
    finally:
        root.OUT = previous
    (HERE / 'shot_inputs.json').write_text(json.dumps({'r27_candidate_sha256': c.shot.sha(m.CANDIDATE),
                                                        'frames_60fps': frames, 'step': STEP, 'anchor': 'anchor_low.json',
                                                        'swing': rows,
                                                        'eased_deg': [round(math.degrees(q.angle), 1) for q in eased]},
                                                       indent=2) + '\n', encoding='utf-8', newline='\n')


main()
