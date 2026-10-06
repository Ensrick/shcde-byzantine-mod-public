"""Sentinel R58: the belt axe at the author's position C, beside the quiver.

Author, 2026-10-06, choosing among the R52 positions A (48 deg), B (54 deg) and C (66 deg):
"Good, C". C is R52's belt-held carry at 66 deg round the waist from front centre toward his
right, haft raked 12 deg (belt_axe_r52/sweep3_small.json, key 66_12, the 75% axe). At C the
walk's right arm meets the axe head (R52 sweep: 5,907 sleeve/arm pairs over 16 samples), so
the walk's right arm swings wider here.

Commands (headless):
  measure      contacts of the rigid C axe over every bow-mode action (measure.json)
  abduct_scan  least outward swing of the walk's right arm that clears the axe (abduct_scan.json)
  curve        smooth arm swing curve over the walk loop (arm_curve.json)
  check        all bow-mode actions with the curve and the hook swing (check.json)
  anchor       C's cuirass anchor for other scenes (anchor_c.json)
  render       relaxed idle stills and the walk loop
  blender -b -t 2 --python-exit-code 1 --python r58.py -- <command>
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, Quaternion

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r58_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root = belt.a, belt.root
FIT = ('sweep3_small.json', '66_12')
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_c_r58')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
WALK = 'Sentinel_Walk_R48'
WALK_SAMPLES = 40
OTHERS = ('Sentinel_Alert_Idle_R38', 'Sentinel_Alert_Idle_R39', 'Sentinel_Rear_Foot_Bow_R27',
          'Sentinel_Direct_Up_Bow_R31', 'Sentinel_Downward_Bow_R30')
ARM = ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_R')


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def holder_for(sen):
    fit = belt.read(FIT[0])['fits'][FIT[1]]
    belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    return belt.BeltRigid(sen, Matrix(fit['mount'])), fit


def contacts(sen, holder, objs):
    trees = belt.sample_trees(sen, objs)
    w, _ = holder.world()
    tree, world = belt.axe_tree(sen, w)
    out = {}
    for nme, tr in trees.items():
        pairs = tree.overlap(tr)
        if pairs:
            # where on the axe (axe-local height: head ~0.47 up, haft below)
            zs = [sum((sen._axe_local[0][i] for i in sen._axe_local[1][p_]), Vector()).z / 3 for p_, _ in pairs]
            out[nme] = (len(pairs), round(min(zs), 2), round(max(zs), 2))
    return out, w


def abduct(p, deg):
    """Right arm swung outward by deg about the shoulder; the axis is the chest's forward direction
    (perpendicular to the shoulder line and the spine), signed so positive moves the hand out."""
    q = p.clone()
    sh = q.head('upperarm_r')
    across = (q.head('upperarm_r') - q.head('upperarm_l')).normalized()      # toward his right
    up = (q.head('neck_01') - q.head('spine_01')).normalized()
    fwd = across.cross(up).normalized()
    # Rotating about across x up takes 'down' toward 'across': positive = outward.
    q.rotate('upperarm_r', Quaternion(fwd, math.radians(deg)), pivot=sh)
    return q


def abduct_scan():
    """Per walk sample: least outward swing of the right arm that clears the axe; arm/body checker too."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = holder_for(sen)
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    rows = []
    for j in range(WALK_SAMPLES):
        t = j / WALK_SAMPLES
        p = belt.play(sen, WALK, t)
        sen.rig.animation_data.action = None
        res = []
        for deg in range(0, 32, 2):
            q = abduct(p, deg)
            sen.apply(q)
            bpy.context.view_layer.update()
            c, _ = contacts(sen, holder, objs)
            arm = sum(c[k][0] for k in ARM if k in c)
            if deg == 0:
                out0 = (q.head('hand_r') - q.head('pelvis'))
            res.append((deg, arm))
            if arm == 0:
                break
        hits, regions = a.a.totals(sen, sel, allowed)
        hand = q.head('hand_r') - q.head('pelvis')
        rows.append({'t': t, 'deg': res[-1][0], 'arm_pairs': res, 'arm_body_after': hits,
                     'hand_out_m': [round(out0.x, 3), round(hand.x, 3)]})
        print('R58 ABD', j, rows[-1]['deg'], res[-1], 'armbody', hits, 'hand x', rows[-1]['hand_out_m'], flush=True)
    write('abduct_scan.json', {'fit': FIT, 'rows': rows})


def measure():
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = holder_for(sen)
    rows = {}
    for action in (WALK,) + OTHERS:
        loop = action in (WALK, 'Sentinel_Alert_Idle_R38', 'Sentinel_Alert_Idle_R39')
        n = WALK_SAMPLES if action == WALK else 16
        times = [j / n for j in range(n)] if loop else [j / (n - 1) for j in range(n)]
        rows[action] = []
        for t in times:
            belt.play(sen, action, t)
            c, _ = contacts(sen, holder, objs)
            rows[action].append({'t': round(t, 4), 'contacts': c})
            print('R58 MEASURE', action, round(t, 3), c, flush=True)
    # Abduction sign and size: which way moves the right hand away from the body midline?
    p = belt.play(sen, WALK, 0.0)
    h0 = p.head('hand_r')
    q = abduct(p, 10)
    print('R58 SIGN', 'hand x', round(h0.x, 3), '->', round(q.head('hand_r').x, 3),
          'pelvis x', round(p.head('pelvis').x, 3), flush=True)
    write('measure.json', {'fit': FIT, 'rows': rows,
                           'note': 'contacts = (axe/target triangle pairs, axe-local height range of the touching axe triangles)'})


def peek():
    """Quick look: rigid C on a few shot and walk samples (body only; the bow is not the shot's)."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    holder, fit = holder_for(sen)
    ob = belt.belt_object(sen)
    root.OUT = OUT
    for action, t in (('Sentinel_Rear_Foot_Bow_R27', 0.2), ('Sentinel_Rear_Foot_Bow_R27', 0.5),
                      ('Sentinel_Rear_Foot_Bow_R27', 0.933), ('Sentinel_Downward_Bow_R30', 0.5)):
        sen.tt.rotation_euler.z = 0
        p = belt.play(sen, action, t)
        w, _ = holder.world()
        m = belt.tt_local(sen, w)
        sen.rig.animation_data.action = None
        f = a.frame(sen, p, 'walk', 0)
        f['phase'] = int(t * 1000)
        for view, angle in (('front', 0), ('right', 90), ('quarter', 45)):
            ob.matrix_basis = m
            root.render(sen, f, f'peek_{action[9:13]}_{view}', angle)
        print('R58 PEEK', action, t, flush=True)


MARGIN = 2.0      # deg beyond the least clearing swing
HARMONICS = 2     # the walk swings the arm past the axe twice per loop


def arm_curve():
    """Smooth, cyclic outward swing (deg) over the walk loop, never below the scan's need + MARGIN."""
    rows = read('abduct_scan.json')['rows']
    n = len(rows)
    need = [r['deg'] + MARGIN for r in rows]
    coef = []
    for k in range(HARMONICS + 1):
        c_ = sum(need[j] * math.cos(2 * math.pi * k * j / n) for j in range(n)) * (1 if k == 0 else 2) / n
        s_ = sum(need[j] * math.sin(2 * math.pi * k * j / n) for j in range(n)) * (1 if k == 0 else 2) / n
        coef.append((c_, s_))
    lift = max(0.0, max(need[j] - deg_at(coef, j / n) for j in range(n)))
    coef[0] = (coef[0][0] + lift, 0.0)
    return coef


def deg_at(coef, t):
    return sum(c_ * math.cos(2 * math.pi * k * t) + s_ * math.sin(2 * math.pi * k * t) for k, (c_, s_) in enumerate(coef))


def curve():
    coef = arm_curve()
    vals = [deg_at(coef, j / WALK_SAMPLES) for j in range(WALK_SAMPLES)]
    write('arm_curve.json', {'fourier_deg': coef, 'samples_deg': vals, 'margin_deg': MARGIN, 'harmonics': HARMONICS,
                             'rule': 'low-passed scan need + margin, lifted to cover the need everywhere'})
    print('R58 CURVE', [round(v, 1) for v in vals], flush=True)


def walk_pose(sen, t, coef):
    p = belt.play(sen, WALK, t)
    sen.rig.animation_data.action = None
    q = abduct(p, deg_at(coef, t))
    sen.apply(q)
    bpy.context.view_layer.update()
    return q


LEG_OBJS = ('Male_Peasant_Legs', 'Male_Peasant_Feet')


def hook_swing(sen, w, objs):
    """The axe hangs from a belt frog: where a leg would pass through the haft, it swings on its hook
    (about the haft at the belt) the least that clears the legs without new hard contacts.
    Returns (axe-local rotation, rigid counts, swung counts, degrees); counts = (legs, hard, skirt)."""
    trees = belt.sample_trees(sen, objs)
    piv = w @ Vector((0, 0, belt.LOOP_Z))

    def count(m):
        tree, _ = belt.axe_tree(sen, m)
        legs = sum(len(tree.overlap(trees[k])) for k in LEG_OBJS if k in trees)
        hard = sum(len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k))
        skirt = len(tree.overlap(trees['Male_Peasant_Body'])) if 'Male_Peasant_Body' in trees else 0
        return legs, hard, skirt

    base = count(w)
    if base[0] == 0:
        return Matrix.Identity(4), base, base, 0
    for deg in range(2, 42, 2):
        best = None
        for az in range(0, 360, 20):
            ax = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.0))
            R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-piv)
            c_ = count(R @ w)
            if c_[0] == 0 and c_[1] <= base[1] and (best is None or c_[2] < best[1][2]):
                best = (R, c_)
        if best:
            return w.inverted() @ best[0] @ w, base, best[1], deg
    return Matrix.Identity(4), base, base, -1


def contacts_at(sen, w, objs):
    trees = belt.sample_trees(sen, objs)
    tree, world = belt.axe_tree(sen, w)
    out = {}
    for nme, tr in trees.items():
        pairs = tree.overlap(tr)
        if pairs:
            zs = [sum((sen._axe_local[0][i] for i in sen._axe_local[1][p_]), Vector()).z / 3 for p_, _ in pairs]
            out[nme] = (len(pairs), round(min(zs), 2), round(max(zs), 2))
    return out


def check():
    """Every bow-mode action at C, the walk with the arm curve; hook swing where a leg meets the haft."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = holder_for(sen)
    coef = arm_curve()
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    report = {}
    for action in (WALK,) + OTHERS:
        loop = action in (WALK, 'Sentinel_Alert_Idle_R38', 'Sentinel_Alert_Idle_R39')
        n = WALK_SAMPLES if action == WALK else 16
        times = [j / n for j in range(n)] if loop else [j / (n - 1) for j in range(n)]
        rows = []
        for t in times:
            if action == WALK:
                walk_pose(sen, t, coef)
            else:
                belt.play(sen, action, t)
            w, _ = holder.world()
            rel, before, after, deg = hook_swing(sen, w, objs)
            row = {'t': round(t, 4), 'hook_swing_deg': deg, 'legs_hard_skirt_rigid': before,
                   'contacts': contacts_at(sen, w @ rel, objs)}
            if action == WALK:
                row['arm_deg'] = round(deg_at(coef, t), 2)
                row['arm_body'] = a.a.totals(sen, sel, allowed)[0]
            rows.append(row)
            print('R58 CHECK', action, row, flush=True)
        report[action] = rows
    write('check.json', {'fit': FIT, 'arm_curve': 'arm_curve.json', 'report': report,
                         'coverage': '40 walk samples, 16 per other action; contacts = (axe/target triangle pairs, axe-local '
                                     'height range); hard = arms, sleeves, cuirass, quiver, strap, buckle, shield; skirt = '
                                     'Male_Peasant_Body (tunic); walk arm/body = shared arm checker'})


def anchor():
    """C's cuirass anchor (triangle, offset, undeformed coordinates) for the R27 shot scene."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    holder, fit = holder_for(sen)
    me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
    write('anchor_c.json', {'fit': FIT, 'anchor_triangle': holder.tri, 'rel': holder.rel, 'loop_z': belt.LOOP_Z,
                            'anchor_rest_object_space': [list(me.vertices[i].co) for i in holder.tri],
                            'cuirass_vertex_count': len(me.vertices), 'axe_scale': belt.axe_scale.SCALE})
    print('R58 ANCHOR', holder.tri, flush=True)


def render():
    """Relaxed idle stills (five views) and the walk loop with the arm curve (three views + game)."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = holder_for(sen)
    coef = arm_curve()
    ob = belt.belt_object(sen)
    root.OUT = OUT
    jobs = [('idle', [0.0], (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45)))]
    if '--still' not in sys.argv:
        jobs.append(('walk', [j / WALK_SAMPLES for j in range(WALK_SAMPLES)], (('front', 0), ('right', 90), ('quarter', 45))))
    for label, times, views in jobs:
        for j, t in enumerate(times):
            sen.tt.rotation_euler.z = 0
            p = walk_pose(sen, t, coef) if label == 'walk' else belt.play(sen, 'Sentinel_Alert_Idle_R39', t)
            sen.rig.animation_data.action = None
            w, _ = holder.world()
            rel = hook_swing(sen, w, objs)[0]
            m = belt.tt_local(sen, w @ rel)
            f = a.frame(sen, p, 'walk', j)
            f['phase'] = j + 1
            for view, angle in views:
                ob.matrix_basis = m
                root.render(sen, f, f'{label}_{view}', angle)
            if label == 'walk':
                ob.matrix_basis = m
                root.render(sen, f, 'walk_game', 45, True)
            print('R58 RENDER', label, j, flush=True)


if __name__ == '__main__':
    {'measure': measure, 'abduct_scan': abduct_scan, 'peek': peek, 'curve': curve, 'check': check,
     'anchor': anchor, 'render': render}[sys.argv[sys.argv.index('--') + 1]]()
