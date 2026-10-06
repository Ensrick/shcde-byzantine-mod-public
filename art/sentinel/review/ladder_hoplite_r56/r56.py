"""Sentinel R56 ladder climb: the Hoplite's three-limb method, bow held in one hand.

Author, 2026-10-05: "For the climb animation on this guy you might be able to use the hoplite
method where he uses 3 limbs to climb while holding the weapon in one hand".

Source: the Hoplite's approved climb, round 2 motion (Hoplite_Ladder_Climb_Phases,
art/hoplite/actions/ladder_candidate/round2/climb.json; author "Good", 2026-10-01) with the
round 3 lean (30 deg rigid tilt about the ladder foot 0.2 m ahead, source rise kept;
author "That looks right, get it in-game", 2026-10-02). The Hoplite's base rig has exactly
the Sentinel's rest (0.0 m), so its local channels apply 1:1. The spear's place in the
right fist takes the bow, held upright on the shared right-hand grip socket. Shield on his
back and quiver at the hip as in his bow kit; the belt axe is hidden (author: hide what clips).

  blender -b -t 2 --python-exit-code 1 --python r56.py -- fit|check|clips [--string 1|-1]
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sp = importlib.util.spec_from_file_location('r56_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root = belt.a, belt.root
MEDIA = Path('D:/CodexArtReviews/sentinel_ladder_r56')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
CLIMB = REPO / 'art/hoplite/actions/ladder_candidate/round2/climb.json'
ACTION = 'Hoplite_Ladder_Climb_Phases'
ANCHOR = Vector((0.0, -0.2, 0.0))            # ladder foot line (round 3)
TILT = Matrix.Translation(ANCHOR) @ Matrix.Rotation(math.radians(30), 4, 'X') @ Matrix.Translation(-ANCHOR)
STRING_SIDE = float(sys.argv[sys.argv.index('--string') + 1]) if '--string' in sys.argv else 1.0
STRING_AXIS = sys.argv[sys.argv.index('--axis') + 1] if '--axis' in sys.argv else 'x'


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def source_rows():
    d = json.loads(CLIMB.read_text())
    act = d['actions'][ACTION]
    n = len(act['frames'])
    rows = []
    for i in range(n):
        b = {}
        for bone, qs in act['rotation_quaternion'].items():
            loc = act['location'].get(bone, [[0, 0, 0]] * n)[i]
            b[bone] = Matrix.LocRotScale(Vector(loc), Quaternion(qs[i]).normalized(), Vector((1, 1, 1)))
        rows.append(b)
    return rows, d


def fit():
    sen = belt.setup()
    rig = sen.rig
    Pose = belt.a.c.br.Pose
    rows, d = source_rows()
    digits = {n: Matrix(a.MOUNT['basis'][n]) for n in sen.digits if n in a.MOUNT['basis']}
    rest_root = rig.data.bones['root'].matrix_local
    out = []
    for b in rows:
        full = {pb.name: Matrix.Identity(4) for pb in rig.pose.bones}
        full.update(b)
        full.update({n: m.copy() for n, m in digits.items()})
        p = Pose(rig).fk(full)
        # Round 3 lean: the whole figure tilts 30 deg about the ladder foot; baked into the root.
        full['root'] = rest_root.inverted() @ TILT @ p.m['root']
        q = Pose(rig).fk(full)
        out.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1)))
                    for k, v in q.basis().items()})
    write('fitted.json', {'basis': out, 'source': str(CLIMB.relative_to(REPO)).replace('\\', '/'),
                          'source_sha256': belt.a.c.shot.sha(CLIMB), 'tilt_deg': 30, 'anchor': ANCHOR,
                          'ladder': d['meta']['ladder']})
    print('R56 FIT', len(out), flush=True)


def bow_in_right_hand(sen):
    """Bow upright in the right fist: limbs along the grip socket's axis, grip at the socket."""
    me = sen.bow.data
    pts = np.array([tuple(v.co) for v in me.vertices])
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    limb, depth = Vector(v[:, 2]), Vector(v[:, 1])
    nock = Vector(a.MOUNT['rest_nock'])
    if (nock - Vector(c)).dot(depth) < 0:
        depth = -depth
    thick = limb.cross(depth)
    Mb = Matrix((limb, depth, thick)).transposed()
    lt = Vector((0, 0, 1))
    dt = Vector((STRING_SIDE, 0, 0)) if STRING_AXIS == 'x' else Vector((0, STRING_SIDE, 0))
    Mt = Matrix((lt, dt, lt.cross(dt))).transposed()
    q = (Mt @ Mb.inverted()).to_4x4()
    # The handle, not the mesh centroid (a recurve's centroid sits toward the string; author:
    # "His hand is gripping the string not the bow"): the point of the bow that the approved
    # left-hand carry puts at the left fist's grip socket.
    grip = Matrix(a.MOUNT['bow_mount']).inverted() @ sen.sock_l.translation
    return sen.sock_r @ q @ Matrix.Translation(-grip)


def ladder_object(sen, d):
    L = d['meta']['ladder']
    verts, faces = [], []

    def box(x0, x1, y0, y1, z0, z1):
        s = len(verts)
        verts.extend([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)])
        faces.extend([tuple(s + i for i in f) for f in [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                                                         (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]])
    y = -L['fwd']
    for x in (-L['rails'], L['rails']):
        box(x - .022, x + .022, y - .028, y + .028, -1.5, 4.5)
    for k in range(-5, 15):
        z = L['rung0'] + L['rung'] * k
        box(-L['rails'], L['rails'], y - .017, y + .017, z - .017, z + .017)
    me = bpy.data.meshes.new('R56_Ladder_Guide')
    me.from_pydata([tuple(TILT @ Vector(p)) for p in verts], [], faces)
    me.update()
    mat = bpy.data.materials.new('R56_Ladder_Wood')
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.2, 0.1, 1)
    me.materials.append(mat)
    ob = bpy.data.objects.new('R56_Ladder_Guide', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = sen.rig
    ob.matrix_parent_inverse = Matrix.Identity(4)
    return ob


def frames(sen):
    rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
    mount = bow_in_right_hand(sen)
    out = []
    for j, b in enumerate(rows):
        p = belt.a.c.br.Pose(sen.rig).fk(b)
        f = a.frame(sen, p, 'walk', j)
        f['bow'] = p.m['hand_r'] @ mount
        f['nock'] = f['bow'] @ Vector(a.MOUNT['rest_nock'])
        f['phase'] = j + 1
        out.append(f)
    return out


SWIVELS = (0, -6, 6, -12, 12, -18, 18, -24, 24, -32, 32, -40, 40)


def ease():
    """Right elbow swivel per phase (hand, so the bow, fixed) to clear the bulky cuirass; smoothed over the rung."""
    sen = belt.setup()
    rig = sen.rig
    rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    best = []
    for j, b in enumerate(rows):
        p = belt.a.c.br.Pose(rig).fk(b)
        res = []
        for deg in SWIVELS:
            q = belt.r51.swivel_pose(p, deg)
            sen.apply(q)
            bpy.context.view_layer.update()
            hits, _ = a.a.totals(sen, sel, allowed)
            res.append((hits, abs(deg), deg))
        pick = min(res)
        best.append(pick[2])
        print('R56 EASE', j + 1, 'pick', pick, flush=True)
    n = len(best)
    smooth = []
    for i in range(n):
        acc = wsum = 0.0
        for d_ in range(-2, 3):
            w = math.exp(-0.5 * (d_ / 1.0) ** 2)
            acc += w * best[(i + d_) % n]
            wsum += w
        smooth.append(acc / wsum)
    out = []
    for j, b in enumerate(rows):
        q = belt.r51.swivel_pose(belt.a.c.br.Pose(rig).fk(b), smooth[j])
        out.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1)))
                    for k, v in q.basis().items()})
    data = read('fitted.json')
    if not (HERE / 'fitted_transfer.json').is_file():
        write('fitted_transfer.json', data)
    data['basis'] = out
    data['right_elbow_swivel_deg'] = {'per_phase_pick': best, 'smoothed': smooth}
    write('fitted.json', data)
    print('R56 EASE smoothed', [round(x, 1) for x in smooth], flush=True)


def check():
    sen = belt.setup()
    _, d = source_rows()
    lad = ladder_object(sen, d)
    objs = [o for o in belt.targets(sen) if o not in (sen.bow, sen.string, sen.quiver)]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    rows = []
    for f in frames(sen):
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        trees = belt.sample_trees(sen, objs + [lad, sen.quiver])
        rec = {'phase': f['phase']}
        for label, ob, skip in (('bow', sen.bow, ()), ('string', sen.string, ()),
                                ('quiver', sen.quiver, (sen.quiver.name,))):
            co, tris = belt.world_mesh(ob)
            t = belt.BVHTree.FromPolygons(co, tris, all_triangles=True)
            rec[label] = {}
            for n, tr in trees.items():
                if n in skip:
                    continue
                c = len(t.overlap(tr))
                if c:
                    rec[label][n] = c
        hits, regions = a.a.totals(sen, sel, allowed)
        rec['arm_body'] = hits
        rec['arm_regions'] = {s_: {n: v for n, v in regions[s_]['surface_pairs'].items() if v} for s_ in 'lr'}
        rows.append(rec)
        print('R56 CHECK', json.dumps(rec), flush=True)
    write('contacts.json', {'string_side': STRING_SIDE, 'string_axis': STRING_AXIS, 'rows': rows,
                            'coverage': '12 phases; bow, string, quiver vs body, shield and ladder; arm/body checker.'})


def clips():
    sen = belt.setup()
    _, d = source_rows()
    ladder_object(sen, d)
    root.OUT = OUT
    for f in frames(sen):
        for view, angle in (('right', 90), ('left', -90), ('rear', 180), ('rquarter', 135)):
            root.render(sen, f, 'lad_' + view, angle)
        root.render(sen, f, 'lad_game', 135, True)
        print('R56 CLIP', f['phase'], flush=True)


def probe():
    """Phases 1 and 7 in three views, labelled by bow orientation, for a close look at the hand."""
    sen = belt.setup()
    _, d = source_rows()
    ladder_object(sen, d)
    root.OUT = OUT
    tag = f'{STRING_AXIS}{int(STRING_SIDE)}'
    fs = frames(sen)
    for f in (fs[0], fs[6]):
        for view, angle in (('right', 90), ('rquarter', 135), ('rear', 180)):
            root.render(sen, f, f'probe_{tag}_{view}', angle)


if __name__ == '__main__':
    {'fit': fit, 'check': check, 'clips': clips, 'ease': ease, 'probe': probe}[sys.argv[sys.argv.index('--') + 1]]()
