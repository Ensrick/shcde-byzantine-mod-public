"""Sentinel R55 ladder climb: the Vanguard's approved R94 climb on the Sentinel.

r94_motion.json holds R94's bone matrices for one rung (12 native phases) in the upright
base frame, so the shared ladder convention's 30 deg lean of body and ladder is kept.
The two rigs share bones, lengths and parents but not their rest pose, so the Sentinel's
local channels are solved so its bones take the same rig-space matrices:
basis = (parent matrix @ parent_rest^-1 @ rest)^-1 @ target. `test` checks this on the
deformed shared body meshes against R94's own.

  blender -b -t 2 --python-exit-code 1 --python r55.py -- test|fit|keys|check|clips
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r55_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root = belt.a, belt.root
MEDIA = Path('D:/CodexArtReviews/sentinel_ladder_r55')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
SRC = json.loads((HERE / 'r94_motion.json').read_text())


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def solve_basis(rig, target):
    """Local channels that give each bone the target rig-space matrix (top-down)."""
    bones = rig.data.bones
    rest = {b.name: b.matrix_local for b in bones}
    out, M = {}, {}
    order = [b.name for b in bones if b.parent is None]
    i = 0
    while i < len(order):
        n = order[i]
        order += [c.name for c in bones[n].children]
        i += 1
    for n in order:
        if n not in target:
            continue
        p = bones[n].parent.name if bones[n].parent else None
        rel = rest[p].inverted() @ rest[n] if p else rest[n]
        parent_m = (M[p] @ rel) if p else rel
        b = parent_m.inverted() @ Matrix(target[n])
        b = Matrix.LocRotScale(b.translation, b.to_quaternion().normalized(), Vector((1, 1, 1)))
        out[n] = b
        M[n] = parent_m @ b
    return out


def mesh_rig_space(sen, name):
    ob = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    inv = sen.rig.matrix_world.inverted()
    pts = [inv @ ob.matrix_world @ v.co for v in me.vertices][::25]
    ev.to_mesh_clear()
    return pts


def test():
    sen = belt.setup()
    rig = sen.rig
    rig.animation_data.action = None
    res = {}
    for j, ref in SRC['mesh_tests'].items():
        b = solve_basis(rig, SRC['phases'][int(j)]['bones'])
        sen.apply(belt.a.c.br.Pose(rig).fk(b))
        bpy.context.view_layer.update()
        res[j] = {}
        for name, pts in ref.items():
            mine = mesh_rig_space(sen, name)
            if len(mine) != len(pts):
                res[j][name] = {'count_mismatch': [len(mine), len(pts)]}
                continue
            d = np.linalg.norm(np.array([tuple(x) for x in mine]) - np.array(pts), axis=1)
            res[j][name] = {'max_mm': float(d.max() * 1000), 'mean_mm': float(d.mean() * 1000)}
        print('R55 TEST', j, res[j], flush=True)
    write('transfer_test.json', {'rows': res, 'note': 'Sentinel rig driven to R94 rig-space bone matrices; '
                                                      'shared body meshes compared in rig space (every 25th vertex).'})


def fit():
    """12 phases of one rung: R94's rig-space bones on the Sentinel (fingers included)."""
    sen = belt.setup()
    rig = sen.rig
    rows = [solve_basis(rig, ph['bones']) for ph in SRC['phases']]
    write('fitted.json', {'basis': rows[:12], 'next_rung_start': rows[12], 'source': 'r94_motion.json',
                          'phase_frames_60fps': [ph['frame'] for ph in SRC['phases']]})
    print('R55 FIT', len(rows), flush=True)


def bow_slung(sen, p_stand):
    """The bow flat across the round shield's face on his back (look-2 stow), as a spine_03-relative matrix."""
    import numpy as np
    me = sen.bow.data
    pts = np.array([tuple(v.co) for v in me.vertices])
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    limb, depth, thick = Vector(v[:, 2]), Vector(v[:, 1]), Vector(v[:, 0])
    # String side: the rest nock lies on the string, so it fixes the depth axis's sign.
    nock = Vector(a.MOUNT['rest_nock'])
    if (nock - Vector(c)).dot(depth) < 0:
        depth = -depth
    if limb.cross(depth).dot(thick) < 0:
        thick = -thick
    local = Matrix((limb, depth, thick)).transposed()          # bow-local axes as columns
    # Shield on his back at the standing pose, in rig space.
    sm = bpy.data.objects['Sentinel_Alt_Round_R8_Mount']
    root.old.show(sen, a.frame(sen, p_stand, 'walk', 0))
    bpy.context.view_layer.update()
    inv = sen.rig.matrix_world.inverted()
    shield = inv @ sm.matrix_world
    centre = shield.translation
    face = (shield.to_3x3() @ Vector((0, -1, 0))).normalized()  # boss side
    if face.dot(Vector((0, 1, 0))) < 0:                        # must point backward (+y)
        face = -face
    axis = Vector((-0.52, 0, 0.85))                            # up and toward his right (-x)
    axis = (axis - face * axis.dot(face)).normalized()
    strside = face.cross(axis).normalized()
    if strside.dot(Vector((0.5, 0, 0.5))) < 0:                 # string above and to his left (+x, +z)
        strside = -strside
    world_axes = Matrix((axis, strside, face)).transposed()
    rot = world_axes @ local.inverted()
    bow = Matrix.Translation(centre + face * 0.07) @ rot.to_4x4() @ Matrix.Translation(-Vector(c))
    return p_stand.m['spine_03'].inverted() @ bow


def ladder_object(sen):
    lad = SRC['ladder_base_space']
    me = bpy.data.meshes.new('R55_Ladder_Guide')
    me.from_pydata([tuple(v) for v in lad['verts']], [], [tuple(t) for t in lad['tris']])
    me.update()
    mat = bpy.data.materials.new('R55_Ladder_Wood')
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.2, 0.1, 1)
    me.materials.append(mat)
    ob = bpy.data.objects.new('R55_Ladder_Guide', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = sen.rig
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    return ob


def frames(sen):
    rig = sen.rig
    data = read('fitted.json')
    rows = [{k: Matrix(v) for k, v in r.items()} for r in data['basis']]
    stand = belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    rig.animation_data.action = None
    rel = bow_slung(sen, stand)
    out = []
    for j, b in enumerate(rows):
        p = belt.a.c.br.Pose(rig).fk(b)
        f = a.frame(sen, p, 'walk', j)
        f['bow'] = p.m['spine_03'] @ rel
        f['nock'] = f['bow'] @ Vector(a.MOUNT['rest_nock'])
        f['phase'] = j + 1
        out.append(f)
    return out


def keys():
    sen = belt.setup()
    ladder_object(sen)
    root.OUT = OUT
    fs = frames(sen)
    for f in fs if '--all' in sys.argv else [fs[i] for i in (0, 3, 6, 9)]:
        for view, angle in (('right', 90), ('left', -90), ('rear', 180), ('rquarter', 135)):
            root.render(sen, f, 'lad_' + view, angle)
        if '--all' in sys.argv:
            root.render(sen, f, 'lad_game', 135, True)
        print('R55 KEY', f['phase'], flush=True)


SWIVELS = (0, -6, 6, -12, 12, -18, 18, -24, 24, -32, 32, -40, 40)


def ease():
    """Right elbow swivel per phase (hand fixed on its rung) to clear the bulky cuirass; smoothed over the rung."""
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
        print('R55 EASE', j + 1, 'pick', pick, 'grid', [(d_, h) for h, _, d_ in res][:7], flush=True)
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
    print('R55 EASE smoothed', [round(x, 1) for x in smooth], flush=True)


def check():
    """All 12 phases: bow/string and quiver vs body, shield, ladder; arm/body checker; hands on the ladder."""
    sen = belt.setup()
    lad = ladder_object(sen)
    fs = frames(sen)
    objs = [o for o in belt.targets(sen) if o not in (sen.bow, sen.string, sen.quiver)]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    rows = []
    for f in fs:
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        trees = belt.sample_trees(sen, objs + [lad, sen.quiver])
        rec = {'phase': f['phase']}
        for label, ob, skip in (('bow', sen.bow, ()), ('string', sen.string, ()), ('quiver', sen.quiver, (sen.quiver.name,))):
            co, tris = belt.world_mesh(ob)
            t = belt.BVHTree.FromPolygons(co, tris, all_triangles=True)
            rec[label] = {n: c for n, tr in trees.items() if n not in skip and (c := len(t.overlap(tr)))}
        hits, regions = a.a.totals(sen, sel, allowed)
        rec['arm_body'] = hits
        rec['arm_regions'] = {s_: {n: v for n, v in regions[s_]['surface_pairs'].items() if v} for s_ in 'lr'}
        # Hands and feet on the ladder (expected grip/step contact, reported not judged).
        rec['ladder'] = {}
        for name in ('Male_Peasant_Arms', 'Male_Peasant_Feet', 'Male_Peasant_Legs', 'Byzantine_Quilted_Cuirass'):
            co, tris = belt.world_mesh(bpy.data.objects[name])
            t = belt.BVHTree.FromPolygons(co, tris, all_triangles=True)
            c = len(t.overlap(trees[lad.name]))
            if c:
                rec['ladder'][name] = c
        rows.append(rec)
        print('R55 CHECK', rec, flush=True)
    write('contacts.json', {'rows': rows, 'coverage': '12 native phases of one rung; bow, string and quiver vs body, '
                                                      'shield and ladder; arm/body checker; body vs ladder reported.'})


def clips():
    sen = belt.setup()
    ladder_object(sen)
    root.OUT = OUT
    for f in frames(sen):
        for view, angle in (('right', 90), ('left', -90), ('rear', 180), ('rquarter', 135)):
            root.render(sen, f, 'lad_' + view, angle)
        root.render(sen, f, 'lad_game', 135, True)
        print('R55 CLIP', f['phase'], flush=True)


if __name__ == '__main__':
    {'test': test, 'fit': fit, 'keys': keys, 'check': check, 'clips': clips, 'ease': ease}[sys.argv[sys.argv.index('--') + 1]]()
