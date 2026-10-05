"""R52 belt axe on the approved R27 level shot (its own scene and renderer).

Imports R27's audit chain unchanged and wraps the show step its renderer calls, so
after R27 poses the body the belt axe is placed from the same cuirass anchor as in
belt.py (render3_inputs.json: anchor triangle and offset). Writes only to
D:/CodexArtReviews/sentinel_belt_axe_r52/out, never to R27's folder.

  blender -b -t 2 --python-exit-code 1 --python shot.py
"""
import importlib.util, json, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r52_r27_audit', HERE.parent / 'rear_foot_r27/audit.py')
au = importlib.util.module_from_spec(sp)
sp.loader.exec_module(au)
pk = au.pk
m = pk.m
c = m.c
OUT = Path('D:/CodexArtReviews/sentinel_belt_axe_r52/out')
DATA = json.loads((HERE / 'render3_inputs.json').read_text())
REL = Matrix(DATA['rel'])
TRI = None  # remapped in this scene from the undeformed anchor coordinates
STEP = 4  # every 4th native 60 fps frame: 15 fps preview


def cuirass_world():
    ob = bpy.data.objects['Byzantine_Quilted_Cuirass']
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ob.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return co


def anchor_frame(co):
    v0, v1, v2 = (co[i] for i in TRI)
    x = (v1 - v0).normalized()
    nrm = (v1 - v0).cross(v2 - v0).normalized()
    y = nrm.cross(x)
    return Matrix.Translation((v0 + v1 + v2) / 3) @ Matrix((x, y, nrm)).transposed().to_4x4()


def main():
    c.a.r18.CANDIDATE = m.CANDIDATE
    sen = m.setup()
    sen.rig.animation_data.action = bpy.data.actions[m.ACTION]
    path = m.Path(sen)
    front = sen.H.to_3x3() @ sen.chest_front(path.rows[20]['pose'])
    zero = -90 - math.degrees(math.atan2(front.y, front.x))
    axe = bpy.data.objects['Sentinel_Hand_Axe']
    belt = bpy.data.objects.new('Sentinel_Belt_Axe', axe.data)
    bpy.context.scene.collection.objects.link(belt)
    belt.parent = sen.tt
    belt.matrix_parent_inverse = Matrix.Identity(4)
    global TRI
    me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
    TRI, err = [], 0.0
    for target in DATA['anchor_rest_object_space']:
        t = Vector(target)
        i = min(range(len(me.vertices)), key=lambda k: (me.vertices[k].co - t).length)
        TRI.append(i)
        err = max(err, (me.vertices[i].co - t).length)
    print('R52 SHOT anchor', TRI, 'max match error m', err, 'vertices', len(me.vertices), DATA['cuirass_vertex_count'], flush=True)
    assert err < 1e-5, 'cuirass differs between scenes; anchor cannot be transferred'
    root = m.prior.source
    original = root.old.show

    def show(s, f):
        original(s, f)
        bpy.context.view_layer.update()
        belt.matrix_basis = s.tt.matrix_world.inverted() @ (anchor_frame(cuirass_world()) @ REL)
        belt.hide_render = belt.hide_viewport = False

    root.old.show = show
    previous = root.OUT
    root.OUT = OUT
    try:
        last = round(path.duration * m.FPS)
        frames = sorted(set(list(range(0, last + 1, STEP)) + [last]))
        for n, j in enumerate(frames):
            f = pk.native(sen, j / m.FPS)
            f['phase'] = n + 1
            for name, angle in (('quarter', 45), ('front', zero), ('right', zero - 90)):
                root.render(sen, f, 'shot_' + name, angle)
            root.render(sen, f, 'shot_game', 45, True)
            print('R52 SHOT', n, j, flush=True)
    finally:
        root.OUT = previous
    (HERE / 'shot_inputs.json').write_text(json.dumps({'r27_candidate_sha256': c.shot.sha(m.CANDIDATE),
                                                        'frames_60fps': frames, 'step': STEP,
                                                        'anchor': 'render3_inputs.json'}, indent=2) + '\n')


main()
