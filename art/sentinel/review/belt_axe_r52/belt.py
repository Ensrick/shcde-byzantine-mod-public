"""R52 Sentinel belt axe: the hand axe hangs from the belt, right side front, in bow mode.

Author, 2026-10-05: "That axe also needs to hang from his belt right side front
when the bow is out."

The axe is rigid in the pelvis frame: its head rests on top of the belt, the haft
hangs straight down (world vertical in the approved R39 relaxed idle), just
outside the cuirass. Variants differ in where round the waist it hangs (degrees
from front centre toward his right) and which way the bit points along the belt.

Commands (headless; setup opens the frozen R48 checkpoint, bow-mode gear):
  blender -b -t 2 --python-exit-code 1 --python belt.py -- fit
  blender -b -t 2 --python-exit-code 1 --python belt.py -- render
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r52_r51', HERE.parent / 'axe_chop_r51/r51.py')
r51 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r51)
r50, a, n, root = r51.r, r51.a, r51.n, r51.root
root.old.show = r50.oldshow  # undo R50's melee override: bow-mode renderer

_sp = importlib.util.spec_from_file_location('r52_axe_scale', HERE / 'axe_scale.py')
axe_scale = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(axe_scale)
SMALL = '--full-size' not in sys.argv   # author 2026-10-05: make the axe smaller

MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_r52')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)

ACTIONS = ('Sentinel_Walk_R48', 'Sentinel_Sprint_R45', 'Sentinel_Alert_Idle_R38', 'Sentinel_Alert_Idle_R39',
           'Sentinel_Rear_Foot_Bow_R27', 'Sentinel_Direct_Up_Bow_R31', 'Sentinel_Direct_Down_Bow_R31')
SAMPLES = 24
BELT_Y = (0.10, 0.22)      # pelvis-space height band of the belt line
LOOP_Z = axe_scale.loop_z() if SMALL else 0.44   # haft height at the belt, just under the head
CLEAR = 0.030              # haft centre outside the cuirass surface, metres
ANGLES = (35, 50, 65)      # round the waist from front centre toward his right
BITS = ('forward', 'back')
TILTS = (0, 6)             # haft bottom swung outward, degrees


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def setup():
    sen = a.setup()
    sen.axe = bpy.data.objects['Sentinel_Hand_Axe']  # the author's iedalton axe, worn by setup
    if SMALL:
        axe_scale.apply(sen.axe)
    return sen


def pose_of(sen):
    return a.c.br.Pose(sen.rig).fk({b.name: b.matrix_basis.copy() for b in sen.rig.pose.bones})


def play(sen, action, t):
    """Pose the rig at fraction t of the action's range; return the Pose."""
    act = bpy.data.actions[action]
    sen.rig.animation_data.action = act
    lo, hi = act.frame_range
    f = lo + t * (hi - lo)
    bpy.context.scene.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
    bpy.context.view_layer.update()
    return pose_of(sen)


def world_mesh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = ob.matrix_world
    co = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return co, tris


def mount(sen, p0, angle, bit, tilt, clear=CLEAR, rake=0):
    """Pelvis-space matrix of the belt axe for one variant, fitted at pose p0."""
    rw = sen.rig.matrix_world
    pel = rw @ p0.m['pelvis']
    inv = pel.inverted()
    co, _ = world_mesh(bpy.data.objects['Byzantine_Quilted_Cuirass'])
    q = np.array([tuple(inv @ c) for c in co])
    band = q[(q[:, 1] > BELT_Y[0]) & (q[:, 1] < BELT_Y[1])]
    th = math.radians(angle)
    d = np.array((-math.sin(th), 0.0, math.cos(th)))       # pelvis +z forward, -x his right
    ang = np.degrees(np.arctan2(-band[:, 0], band[:, 2]))
    sector = band[np.abs(ang - angle) < 12]
    radius = float((sector @ d).max())
    top = float(band[:, 1].max())
    up = (inv.to_3x3() @ Vector((0, 0, 1))).normalized()   # world up in pelvis space at p0
    radial = Vector(d) - up * Vector(d).dot(up)
    radial.normalize()
    side = Vector((math.cos(th), 0.0, math.sin(th)))         # along the belt toward front centre
    side = (side - up * side.dot(up) - radial * side.dot(radial)).normalized()
    if bit == 'back':
        side = -side
    z = up.copy()
    if tilt:
        # Swing the haft bottom outward: rotate about the belt tangent.
        z = Matrix.Rotation(math.radians(tilt), 3, side) @ z
        if (-z).dot(radial) < 0:
            z = Matrix.Rotation(-2 * math.radians(tilt), 3, side) @ z
    if rake:
        # Haft bottom raked back along the belt toward his side (about the radial axis).
        back = Vector((-math.cos(th), 0.0, -math.sin(th)))
        # Positive rake sends the haft bottom back toward his side, negative forward.
        r1 = Matrix.Rotation(math.radians(abs(rake)), 3, radial) @ z
        r2 = Matrix.Rotation(-math.radians(abs(rake)), 3, radial) @ z
        toward = back if rake > 0 else -back
        z = r1 if (-r1).dot(toward) > (-r2).dot(toward) else r2
    x = (side - z * side.dot(z)).normalized()
    y = z.cross(x)
    belt = Vector(d) * (radius + clear) + Vector((0, top, 0))
    origin = belt - z * LOOP_Z
    rot = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation(origin) @ rot, {'belt_radius_m': radius, 'belt_top_y_m': top}


def targets(sen):
    names = [o.name for o in sen.body] + [sen.quiver.name, 'Hip_Quiver_Strap'] + [o.name for o in sen.review_shield]
    seen, out = set(), []
    for nme in names:
        if nme not in seen and nme in bpy.data.objects and not bpy.data.objects[nme].hide_render:
            seen.add(nme)
            out.append(bpy.data.objects[nme])
    return out


def fit():
    sen = setup()
    sen.rig.animation_data.action = None
    p0 = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    axe_co = [v.co.copy() for v in sen.axe.data.vertices]
    sen.axe.data.calc_loop_triangles()
    axe_tris = [tuple(t.vertices) for t in sen.axe.data.loop_triangles]
    variants = {}
    for ang in ANGLES:
        for bit in BITS:
            for tilt in TILTS:
                m, info = mount(sen, p0, ang, bit, tilt)
                variants[f'{ang}_{bit}_{tilt}'] = {'mount': m, 'info': info, 'angle': ang, 'bit': bit, 'tilt': tilt}
    objs = targets(sen)
    totals = {k: {} for k in variants}
    worst = {k: {} for k in variants}
    for action in ACTIONS:
        if action not in bpy.data.actions:
            print('R52 MISSING', action, flush=True)
            continue
        for s in range(SAMPLES):
            p = play(sen, action, s / (SAMPLES - 1))
            trees = {}
            for ob in objs:
                co, tris = world_mesh(ob)
                trees[ob.name] = BVHTree.FromPolygons(co, tris, all_triangles=True)
            rw = sen.rig.matrix_world
            for k, v in variants.items():
                mw = rw @ p.m['pelvis'] @ v['mount']
                axe = BVHTree.FromPolygons([mw @ c for c in axe_co], axe_tris, all_triangles=True)
                for name, tree in trees.items():
                    c = len(axe.overlap(tree))
                    if c:
                        totals[k][name] = totals[k].get(name, 0) + c
                        key = f'{action}:{name}'
                        worst[k][key] = max(worst[k].get(key, 0), c)
        print('R52 ACTION', action, {k: sum(t.values()) for k, t in totals.items()}, flush=True)
    rank = sorted(variants, key=lambda k: sum(totals[k].values()))
    write('variants.json', {'variants': {k: {**{x: v[x] for x in ('mount', 'info', 'angle', 'bit', 'tilt')},
                                             'pairs_total': sum(totals[k].values()), 'pairs_by_target': totals[k],
                                             'worst_sample_by_action_target': worst[k]} for k, v in variants.items()},
                            'ranking': rank, 'actions': ACTIONS, 'samples_per_action': SAMPLES,
                            'fitted_at': 'Sentinel_Alert_Idle_R39 frame start',
                            'coverage': 'Belt axe triangles vs body, arms, legs, cuirass, helmet, quiver, strap and shield at '
                                        f'{SAMPLES} samples per approved bow-mode action; bow, string and arrow not checked.'})
    print('R52 RANK', [(k, sum(totals[k].values())) for k in rank], flush=True)


REST_ANGLE = 45
REST_CLEARS = (0.035, 0.045, 0.055, 0.065, 0.075)
REST_TILTS = (0, 4, 8, 12, 16, 20, 25)
STANDING = (('Sentinel_Alert_Idle_R39', 0.0), ('Sentinel_Alert_Idle_R38', 0.0), ('Sentinel_Alert_Idle_R39', 0.5))


def axe_tree(sen, mw):
    if not hasattr(sen, '_axe_local'):
        sen.axe.data.calc_loop_triangles()
        sen._axe_local = ([v.co.copy() for v in sen.axe.data.vertices],
                          [tuple(t.vertices) for t in sen.axe.data.loop_triangles])
    co, tris = sen._axe_local
    world = [mw @ c for c in co]
    return BVHTree.FromPolygons(world, tris, all_triangles=True), world


def clearance(sen, mw, trees):
    """Overlapping triangle pairs per target and the nearest axe-vertex distance."""
    tree, world = axe_tree(sen, mw)
    pairs, nearest = {}, 9.0
    for name, t in trees.items():
        c = len(tree.overlap(t))
        if c:
            pairs[name] = c
        for w in world[::7]:
            hit = t.find_nearest(w, 0.05)
            if hit[0] is not None:
                nearest = min(nearest, hit[3])
    return pairs, nearest


def rest():
    """Smallest standoff and outward tilt that clear the standing poses."""
    sen = setup()
    sen.rig.animation_data.action = None
    objs = targets(sen)
    p0 = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    poses = []
    for action, t in STANDING:
        p = play(sen, action, t)
        trees = {}
        for ob in objs:
            co, tris = world_mesh(ob)
            trees[ob.name] = BVHTree.FromPolygons(co, tris, all_triangles=True)
        poses.append((action, t, p, trees))
    rows = []
    for bit in BITS:
        for clear in REST_CLEARS:
            for tilt in REST_TILTS:
                play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
                m, info = mount(sen, p0, REST_ANGLE, bit, tilt, clear)
                total, near, by = 0, 9.0, {}
                for action, t, p, trees in poses:
                    pairs, nd = clearance(sen, sen.rig.matrix_world @ p.m['pelvis'] @ m, trees)
                    total += sum(pairs.values())
                    near = min(near, nd)
                    for k, v in pairs.items():
                        by[k] = by.get(k, 0) + v
                rows.append({'bit': bit, 'clear': clear, 'tilt': tilt, 'pairs': total, 'by': by, 'nearest_m': near,
                             'mount': m, 'info': info})
                print('R52 REST', bit, clear, tilt, total, by, round(near * 1000, 1), flush=True)
    ok = [r for r in rows if r['pairs'] == 0 and r['nearest_m'] >= 0.003]
    best = min(ok, key=lambda r: (r['clear'] + 0.004 * r['tilt'])) if ok else min(rows, key=lambda r: r['pairs'])
    write('rest_fit.json', {'angle_deg': REST_ANGLE, 'rows': rows, 'chosen': best, 'standing_poses': STANDING,
                            'rule': 'zero overlaps and >= 3 mm sampled nearest distance; then least standoff + tilt'})
    print('R52 REST CHOSEN', {k: best[k] for k in ('bit', 'clear', 'tilt', 'pairs', 'nearest_m')}, flush=True)


SWING_PLAN = (('Sentinel_Walk_R48', 40, True), ('Sentinel_Sprint_R45', 32, True),
              ('Sentinel_Alert_Idle_R38', 32, True), ('Sentinel_Alert_Idle_R39', 32, True),
              ('Sentinel_Rear_Foot_Bow_R27', 32, False), ('Sentinel_Direct_Up_Bow_R31', 32, False),
              ('Sentinel_Downward_Bow_R30', 32, False))
PUSHERS = ('Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Body')
GAP = 0.0015


def swung(world0, pivot, rotvec):
    """World matrix of the axe rotated by rotvec (axis * radians, world) about the pivot."""
    ang = rotvec.length
    if ang < 1e-9:
        return world0.copy()
    return Matrix.Translation(pivot) @ Matrix.Rotation(ang, 4, rotvec / ang) @ Matrix.Translation(-pivot) @ world0


def sample_trees(sen, objs):
    trees = {}
    for ob in objs:
        co, tris = world_mesh(ob)
        trees[ob.name] = BVHTree.FromPolygons(co, tris, all_triangles=True)
    return trees


def clear_ok(sen, mw, trees):
    pairs, near = clearance(sen, mw, trees)
    return (not pairs) and near >= GAP, pairs, near


def swing():
    """Per-sample pivot swing that keeps the hanging haft clear of the legs and skirt."""
    chosen = read('rest_fit.json')['chosen']
    mnt = Matrix(chosen['mount'])
    pivot_local = mnt @ Vector((0, 0, LOOP_Z))  # pelvis space
    sen = setup()
    sen.rig.animation_data.action = None
    objs = targets(sen)
    out = {}
    for action, count, loop in SWING_PLAN:
        if action not in bpy.data.actions:
            print('R52 MISSING', action, flush=True)
            continue
        times = [j / count for j in range(count)] if loop else [j / (count - 1) for j in range(count)]
        need, axes, info = [], [], []
        cache = []
        for t in times:
            p = play(sen, action, t)
            trees = sample_trees(sen, objs)
            rw = sen.rig.matrix_world
            pel = rw @ p.m['pelvis']
            w0 = pel @ mnt
            piv = pel @ pivot_local
            cache.append((t, p, trees, pel, w0, piv))
            ok, pairs, near = clear_ok(sen, w0, trees)
            if ok:
                need.append(Vector((0, 0, 0)))
                info.append({'t': t, 'rest_clear': True, 'pairs': {}, 'near_m': near})
                continue
            haft = (w0.to_3x3() @ Vector((0, 0, 1))).normalized()
            bottom = w0 @ Vector((0, 0, -0.10))
            mid = w0 @ Vector((0, 0, 0.15))
            push = Vector((0, 0, 0))
            for nme in PUSHERS:
                for q in (bottom, mid):
                    hit = trees[nme].find_nearest(q, 0.4)
                    if hit[0] is not None:
                        push += (q - hit[0]).normalized() / max(hit[3], 0.01)
            push -= haft * push.dot(haft)
            if push.length < 1e-6:
                push = (pel.to_3x3() @ Vector((0, 0, 1)))
                push -= haft * push.dot(haft)
            axis = (-haft).cross(push.normalized()).normalized()   # bottom swings toward push
            found = None
            for deg in range(2, 62, 2):
                rv = axis * math.radians(deg)
                ok, pairs2, near2 = clear_ok(sen, swung(w0, piv, rv), trees)
                if ok:
                    found = (deg, rv, near2)
                    break
            if found is None:
                rv = axis * math.radians(60)
                need.append(pel.to_3x3().inverted() @ rv)
                info.append({'t': t, 'rest_clear': False, 'solved': False, 'pairs_at_rest': pairs})
            else:
                need.append(pel.to_3x3().inverted() @ found[1])  # store in pelvis space
                info.append({'t': t, 'rest_clear': False, 'solved': True, 'deg': found[0], 'near_m': found[2],
                             'pairs_at_rest': pairs})
        # Smooth the swing (circular for loops), then re-verify and grow where needed.
        k = len(need)
        smooth = []
        for i in range(k):
            acc, wsum = Vector((0, 0, 0)), 0.0
            for d in range(-4, 5):
                j = (i + d) % k if loop else min(k - 1, max(0, i + d))
                w = math.exp(-0.5 * (d / 1.6) ** 2)
                acc += need[j] * w
                wsum += w
            smooth.append(acc / wsum)
        final, checks = [], []
        for i, (t, p, trees, pel, w0, piv) in enumerate(cache):
            rv = smooth[i]
            if need[i].length > rv.length:
                rv = rv.normalized() * need[i].length if rv.length > 1e-9 else need[i].copy()
            for _ in range(20):
                ok, pairs, near = clear_ok(sen, swung(w0, piv, pel.to_3x3() @ rv), trees)
                if ok or rv.length > math.radians(70):
                    break
                rv = rv + (rv.normalized() if rv.length > 1e-9 else Vector((0, 0, 0))) * math.radians(2)
            final.append(rv)
            checks.append({'t': t, 'swing_deg': math.degrees(rv.length), 'clear': ok, 'pairs': pairs, 'near_m': near})
        out[action] = {'loop': loop, 'times': times, 'rotvec_pelvis': final, 'checks': checks, 'solve': info}
        print('R52 SWING', action, 'max deg', round(max(c['swing_deg'] for c in checks), 1),
              'unclear', [round(c['t'], 3) for c in checks if not c['clear']],
              {nm: sum(c['pairs'].get(nm, 0) for c in checks) for nm in {x for c in checks for x in c['pairs']}}, flush=True)
    write('swing.json', {'mount': mnt, 'pivot_pelvis': pivot_local, 'actions': out, 'gap_m': GAP,
                         'coverage': 'Belt axe vs body, arms, legs, feet, cuirass, helmet, quiver, strap, shield at the listed '
                                     'samples; overlap pairs and sampled nearest distance. Bow, string and arrow not checked.'})


SWEEP_ANGLES = (18, 26, 34, 42)
HARD = ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_R', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Quilted_Cuirass',
        'Hip_Quiver_Strap', 'Shared_Humanoid_Rectangular_Buckle', 'Sentinel_Hip_Quiver', 'Hoplite_Shoulder_Cover_R')


def cuirass_mesh():
    ob = bpy.data.objects['Byzantine_Quilted_Cuirass']
    return world_mesh(ob)


def anchor_frame(co, tri):
    v0, v1, v2 = (co[i] for i in tri)
    x = (v1 - v0).normalized()
    nrm = (v1 - v0).cross(v2 - v0).normalized()
    y = nrm.cross(x)
    return Matrix.Translation((v0 + v1 + v2) / 3) @ Matrix((x, y, nrm)).transposed().to_4x4()


def plumb(w, pivot):
    """Rotate the axe about its belt loop so the haft hangs straight down in world."""
    haft = (w.to_3x3() @ Vector((0, 0, 1))).normalized()
    q = haft.rotation_difference(Vector((0, 0, 1)))
    return Matrix.Translation(pivot) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ w


class Hanger:
    """Axe hung from a cuirass belt triangle: follows the belt as the torso twists, hangs plumb."""

    def __init__(self, sen, mnt):
        p0 = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
        w0 = sen.rig.matrix_world @ p0.m['pelvis'] @ mnt
        piv = w0 @ Vector((0, 0, LOOP_Z))
        co, tris = cuirass_mesh()
        tree = BVHTree.FromPolygons(co, tris, all_triangles=True)
        hit = tree.find_nearest(piv)
        self.tri = tris[hit[2]]
        self.rel = anchor_frame(co, self.tri).inverted() @ w0

    def world(self, sen=None, trees=None):
        """Belt-anchored axe, turned toward plumb only as far as it stays off the body."""
        co, _ = cuirass_mesh()
        w = anchor_frame(co, self.tri) @ self.rel
        piv = w @ Vector((0, 0, LOOP_Z))
        full = plumb(w, piv)
        if trees is None:
            return full, piv
        for f in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
            m = blend(w, full, piv, f)
            pairs, _ = clearance(sen, m, trees)
            if not any(is_hard(k) for k in pairs):
                return m, piv, f
        return w, piv, 0.0


def is_hard(name):
    return name in HARD or name.startswith('Sentinel_Alt_Round')


def blend(w, full, piv, f):
    """Rotate w about the pivot by fraction f of the rotation that takes it to full."""
    q = (full.to_3x3() @ w.to_3x3().inverted()).to_quaternion()
    q = q.slerp(q.__class__(), 1 - f) if f < 1 else q
    return Matrix.Translation(piv) @ q.to_matrix().to_4x4() @ Matrix.Translation(-piv) @ w


def sweep():
    """Per hang angle: rest fit, then hard vs pushable contacts over every bow-mode action."""
    sen = setup()
    sen.rig.animation_data.action = None
    objs = targets(sen)
    standing = []
    for action, t in STANDING:
        p = play(sen, action, t)
        standing.append((action, t, p, sample_trees(sen, objs)))
    p0 = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    fits = {}
    for ang in SWEEP_ANGLES:
        best = None
        for clear in (0.03, 0.04, 0.05, 0.06, 0.07, 0.08):
            for tilt in (0, 4, 8):
                play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
                m, info = mount(sen, p0, ang, 'forward', tilt, clear)
                tot, near = 0, 9.0
                for action, t, p, trees in standing:
                    pr, nd = clearance(sen, sen.rig.matrix_world @ p.m['pelvis'] @ m, trees)
                    tot += sum(pr.values())
                    near = min(near, nd)
                if tot == 0 and near >= 0.003:
                    best = {'angle': ang, 'clear': clear, 'tilt': tilt, 'mount': m, 'info': info, 'nearest_m': near}
                    break
            if best:
                break
        fits[ang] = best
        print('R52 SWEEP FIT', ang, None if best is None else (best['clear'], best['tilt'], round(best['nearest_m'] * 1000, 1)), flush=True)
    hangers = {}
    for ang, f in fits.items():
        if f:
            play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
            hangers[ang] = Hanger(sen, Matrix(f['mount']))
    report = {ang: {'hard': {}, 'push': {}, 'hard_samples': []} for ang in hangers}
    for action, count, loop in SWING_PLAN:
        times = [j / 16 for j in range(16)] if loop else [j / 15 for j in range(16)]
        for t in times:
            play(sen, action, t)
            trees = sample_trees(sen, objs)
            for ang, h in hangers.items():
                w, _ = h.world()
                pr, _ = clearance(sen, w, trees)
                hard = {k: v for k, v in pr.items() if k in HARD or k.startswith('Sentinel_Alt_Round')}
                for k, v in pr.items():
                    bucket = 'hard' if k in hard else 'push'
                    report[ang][bucket][k] = report[ang][bucket].get(k, 0) + v
                if hard:
                    report[ang]['hard_samples'].append([action, round(t, 3), hard])
        print('R52 SWEEP', action, {ang: sum(r['hard'].values()) for ang, r in report.items()}, flush=True)
    write('sweep.json', {'fits': fits, 'report': report, 'hard_targets': HARD,
                         'note': 'Belt-anchored (cuirass triangle) plumb axe, no swing; 16 samples per action.'})
    print('R52 SWEEP DONE', {ang: (sum(r['hard'].values()), sum(r['push'].values())) for ang, r in report.items()}, flush=True)


RIGID_ANGLES = (42, 52)
RAKES = (0, 12, 24, 36)
LEGS = ('Male_Peasant_Legs', 'Male_Peasant_Feet')


class BeltRigid(Hanger):
    """Held by the belt (frog/loop): follows the belt anchor, no plumb."""

    def world(self, sen=None, trees=None):
        co, _ = cuirass_mesh()
        w = anchor_frame(co, self.tri) @ self.rel
        piv = w @ Vector((0, 0, LOOP_Z))
        return (w, piv) if trees is None else (w, piv, 0.0)


def sweep3():
    """Hang angle x rake, belt-held: rest fit, then hard / legs / skirt contacts over every action."""
    global RIGID_ANGLES, RAKES
    if '--angles' in sys.argv:
        RIGID_ANGLES = tuple(int(x) for x in sys.argv[sys.argv.index('--angles') + 1].split(','))
    if '--rakes' in sys.argv:
        RAKES = tuple(int(x) for x in sys.argv[sys.argv.index('--rakes') + 1].split(','))
    tag = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else ''
    sen = setup()
    sen.rig.animation_data.action = None
    sen.tt.rotation_euler.z = 0
    objs = targets(sen)
    standing = []
    for action, t in STANDING:
        p = play(sen, action, t)
        standing.append((action, t, p, sample_trees(sen, objs)))
    p0 = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    fits = {}
    for ang in RIGID_ANGLES:
        for rake in RAKES:
            best = None
            for clear in (0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09):
                play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
                m, info = mount(sen, p0, ang, 'forward', 0, clear, rake)
                tot, near = 0, 9.0
                for action, t, p, trees in standing:
                    pr, nd = clearance(sen, sen.rig.matrix_world @ p.m['pelvis'] @ m, trees)
                    tot += sum(pr.values())
                    near = min(near, nd)
                if tot == 0 and near >= 0.003:
                    best = {'angle': ang, 'rake': rake, 'clear': clear, 'mount': m, 'info': info, 'nearest_m': near}
                    break
            fits[f'{ang}_{rake}'] = best
            print('R52 FIT3', ang, rake, None if best is None else (best['clear'], round(best['nearest_m'] * 1000, 1)), flush=True)
    holders = {}
    for key, f in fits.items():
        if f:
            play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
            holders[key] = BeltRigid(sen, Matrix(f['mount']))
    report = {k: {'hard': 0, 'legs': 0, 'skirt': 0, 'by_action': {}} for k in holders}
    for action, count, loop in SWING_PLAN:
        times = [j / 16 for j in range(16)] if loop else [j / 15 for j in range(16)]
        for t in times:
            play(sen, action, t)
            trees = sample_trees(sen, objs)
            for key, h in holders.items():
                w, _ = h.world()
                pr, _ = clearance(sen, w, trees)
                hard = sum(v for k_, v in pr.items() if is_hard(k_))
                legs = sum(v for k_, v in pr.items() if k_ in LEGS)
                skirt = pr.get('Male_Peasant_Body', 0)
                r = report[key]
                r['hard'] += hard
                r['legs'] += legs
                r['skirt'] += skirt
                b = r['by_action'].setdefault(action, [0, 0, 0])
                b[0] += hard
                b[1] += legs
                b[2] += skirt
        print('R52 SWEEP3', action, {k: (r['by_action'][action]) for k, r in report.items()}, flush=True)
    write(f'sweep3{tag}.json', {'fits': fits, 'report': report,
                          'note': 'Belt-held (no plumb, no swing); counts = [hard, legs+feet, skirt] pairs over 16 samples per action.'})
    print('R52 SWEEP3 DONE', {k: (r['hard'], r['legs'], r['skirt']) for k, r in report.items()}, flush=True)


CHOSEN = ('sweep3_fine.json', '42_15')


def render3():
    """Chosen belt-held carry: relaxed idle stills (five views) and the walk loop (four views)."""
    fit = read(CHOSEN[0])['fits'][CHOSEN[1]]
    sen = setup()
    sen.tt.rotation_euler.z = 0
    play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    holder = BeltRigid(sen, Matrix(fit['mount']))
    belt = belt_object(sen)
    root.OUT = OUT
    jobs = [('Sentinel_Alert_Idle_R39', 'idle3', [0.0], (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45)))]
    if '--still' not in sys.argv:
        jobs.append(('Sentinel_Walk_R48', 'walk3', [j / 40 for j in range(40)], (('front', 0), ('right', 90), ('quarter', 45))))
    record = {}
    for action, label, times, views in jobs:
        mats = []
        for j, t in enumerate(times):
            sen.tt.rotation_euler.z = 0
            p = play(sen, action, t)
            w, _ = holder.world()
            m = tt_local(sen, w)
            mats.append(m)
            sen.rig.animation_data.action = None
            f = a.frame(sen, p, 'walk', j)
            f['phase'] = j + 1
            for view, angle in views:
                belt.matrix_basis = m
                root.render(sen, f, label + '_' + view, angle)
            if label != 'idle3':
                belt.matrix_basis = m
                root.render(sen, f, label + '_game', 45, True)
            print('R52 RENDER3', label, j, flush=True)
        record[action] = {'times': times, 'axe_tt': mats}
    me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
    write('render3_inputs.json', {'chosen': CHOSEN, 'fit': fit, 'anchor_triangle': holder.tri, 'rel': holder.rel,
                                  'anchor_rest_object_space': [list(me.vertices[i].co) for i in holder.tri],
                                  'cuirass_vertex_count': len(me.vertices), 'actions': record})


def anchor_record():
    """Add the anchor triangle's undeformed object-space coordinates to render3_inputs.json."""
    data = read('render3_inputs.json')
    fit = read(CHOSEN[0])['fits'][CHOSEN[1]]
    sen = setup()
    sen.tt.rotation_euler.z = 0
    play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    holder = BeltRigid(sen, Matrix(fit['mount']))
    assert list(holder.tri) == list(data['anchor_triangle'])
    me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
    data['anchor_rest_object_space'] = [list(me.vertices[i].co) for i in holder.tri]
    data['cuirass_vertex_count'] = len(me.vertices)
    write('render3_inputs.json', data)
    print('R52 ANCHOR', data['anchor_rest_object_space'], len(me.vertices), flush=True)


def diag():
    """Per-object contacts over the walk for one fit: belt.py -- diag <file> <key>."""
    args = [x for x in sys.argv[sys.argv.index('--') + 2:] if not x.startswith('--')]
    fit = read(args[0])['fits'][args[1]]
    sen = setup()
    sen.tt.rotation_euler.z = 0
    objs = targets(sen)
    play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    holder = BeltRigid(sen, Matrix(fit['mount']))
    for action in ('Sentinel_Walk_R48',):
        for j in range(16):
            t = j / 16
            play(sen, action, t)
            trees = sample_trees(sen, objs)
            w, _ = holder.world()
            tree, world = axe_tree(sen, w)
            out = {}
            for nme, tr in trees.items():
                pairs = tree.overlap(tr)
                if pairs:
                    zs = [sum((sen._axe_local[0][i] for i in sen._axe_local[1][a]), Vector()).z / 3 for a, _ in pairs]
                    out[nme] = (len(pairs), round(min(zs), 2), round(max(zs), 2))
            print('R52 DIAG', args[1], round(t, 3), out, flush=True)


def stills():
    """Relaxed-idle stills for several fits: belt.py -- stills <file> <key> [<key> ...]."""
    args = [x for x in sys.argv[sys.argv.index('--') + 2:] if not x.startswith('--')]
    data = read(args[0])
    sen = setup()
    belt = belt_object(sen)
    root.OUT = OUT
    for key in args[1:]:
        fit = data['fits'][key]
        sen.tt.rotation_euler.z = 0
        p = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
        holder = BeltRigid(sen, Matrix(fit['mount']))
        w, _ = holder.world()
        m = tt_local(sen, w)
        sen.rig.animation_data.action = None
        f = a.frame(sen, p, 'walk', 0)
        f['phase'] = 1
        for view, angle in (('front', 0), ('right', 90), ('quarter', 45), ('rear', 180)):
            belt.matrix_basis = m
            root.render(sen, f, f'pos_{key}_{view}', angle)
        print('R52 STILL', key, flush=True)


def chosen_angle():
    sw = read('sweep.json')
    ok = [int(a_) for a_, r in sw['report'].items() if sum(r['hard'].values()) == 0]
    if '--angle' in sys.argv:
        return int(sys.argv[sys.argv.index('--angle') + 1]), sw
    return (max(ok) if ok else min(sw['report'], key=lambda a_: sum(sw['report'][a_]['hard'].values()))), sw


def tt_local(sen, w):
    return sen.tt.matrix_world.inverted() @ w


def swing2():
    """Belt-anchored plumb hanger plus the minimal leg/skirt-driven pivot swing, smoothed."""
    ang, sw = chosen_angle()
    fit = sw['fits'][str(ang)]
    sen = setup()
    sen.rig.animation_data.action = None
    sen.tt.rotation_euler.z = 0
    objs = targets(sen)
    hanger = Hanger(sen, Matrix(fit['mount']))
    out = {}
    for action, count, loop in SWING_PLAN:
        times = [j / count for j in range(count)] if loop else [j / (count - 1) for j in range(count)]
        need, cache = [], []
        for t in times:
            p = play(sen, action, t)
            trees = sample_trees(sen, objs)
            w0, piv, frac = hanger.world(sen, trees)
            cache.append((t, trees, w0, piv, frac))
            ok, pairs, near = clear_ok(sen, w0, trees)
            if ok or not any(k in PUSHERS for k in pairs):
                need.append(Vector((0, 0, 0)))
                continue
            haft = (w0.to_3x3() @ Vector((0, 0, 1))).normalized()
            push = Vector((0, 0, 0))
            for q in (w0 @ Vector((0, 0, -0.10)), w0 @ Vector((0, 0, 0.15))):
                for nme in PUSHERS:
                    hit = trees[nme].find_nearest(q, 0.4)
                    if hit[0] is not None:
                        push += (q - hit[0]).normalized() / max(hit[3], 0.01)
            push -= haft * push.dot(haft)
            axis = (-haft).cross(push.normalized()).normalized() if push.length > 1e-6 else Vector((1, 0, 0))
            best = (sum(pairs.values()), Vector((0, 0, 0)))
            for deg in range(2, 42, 2):
                okk, pr, _ = clear_ok(sen, swung(w0, piv, axis * math.radians(deg)), trees)
                if okk or not pr:
                    best = (0, axis * math.radians(deg))
                    break
                if sum(pr.values()) < best[0] and not any(is_hard(k) for k in pr):
                    best = (sum(pr.values()), axis * math.radians(deg))
            need.append(best[1])
        k = len(need)
        final, checks = [], []
        for i, (t, trees, w0, piv, frac) in enumerate(cache):
            acc, wsum = Vector((0, 0, 0)), 0.0
            for d in range(-4, 5):
                j = (i + d) % k if loop else min(k - 1, max(0, i + d))
                w = math.exp(-0.5 * (d / 1.6) ** 2)
                acc += need[j] * w
                wsum += w
            rv = acc / wsum
            if need[i].length > rv.length:
                rv = rv.normalized() * need[i].length if rv.length > 1e-9 else need[i].copy()
            m = swung(w0, piv, rv)
            ok, pairs, near = clear_ok(sen, m, trees)
            final.append(tt_local(sen, m))
            if any(is_hard(k) for k in pairs) and rv.length > 1e-9:
                # Smoothing pushed it into the body: fall back to the solved need.
                m2 = swung(w0, piv, need[i])
                ok2, pairs2, near2 = clear_ok(sen, m2, trees)
                if sum(pairs2.values()) <= sum(pairs.values()):
                    m, ok, pairs, near, rv = m2, ok2, pairs2, near2, need[i]
                    final[-1] = tt_local(sen, m)
            checks.append({'t': t, 'swing_deg': math.degrees(rv.length), 'plumb_fraction': frac, 'clear': ok,
                           'pairs': pairs, 'near_m': near})
        out[action] = {'loop': loop, 'times': times, 'axe_tt': final, 'checks': checks}
        print('R52 SWING2', action, 'max deg', round(max(c['swing_deg'] for c in checks), 1),
              'unclear', len([c for c in checks if not c['clear']]),
              {nm: sum(c['pairs'].get(nm, 0) for c in checks) for nm in {x for c in checks for x in c['pairs']}}, flush=True)
    write('swing2.json', {'angle_deg': ang, 'fit': fit, 'anchor_triangle': hanger.tri, 'actions': out, 'gap_m': GAP,
                          'coverage': 'Belt-anchored plumb axe plus pivot swing from legs/skirt; overlap pairs and sampled '
                                      'nearest distance vs body, arms, legs, feet, cuirass, helmet, quiver, strap, shield. '
                                      'Bow, string and arrow not checked.'})


def render2():
    sw = read('swing2.json')
    sen = setup()
    belt = belt_object(sen)
    root.OUT = OUT

    def shoot(m, f, label, views, native=False):
        for view, angle in views:
            belt.matrix_basis = Matrix(m)
            root.render(sen, f, label + '_' + view, angle, native)

    jobs = [('Sentinel_Alert_Idle_R39', 'idle', (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45)), 1)]
    if '--still' not in sys.argv:
        jobs += [('Sentinel_Walk_R48', 'walk', (('front', 0), ('right', 90), ('quarter', 45)), None),
                 ('Sentinel_Sprint_R45', 'sprint', (('right', 90), ('quarter', 45)), None)]
    for action, label, views, limit in jobs:
        rec = sw['actions'][action]
        for j, t in enumerate(rec['times'][:limit]):
            sen.tt.rotation_euler.z = 0
            p = play(sen, action, t)
            sen.rig.animation_data.action = None
            f = a.frame(sen, p, 'walk', j)
            f['phase'] = j + 1
            shoot(rec['axe_tt'][j], f, label, views)
            if label != 'idle':
                shoot(rec['axe_tt'][j], f, label + '_game', (('view', 45),), native=True)
            print('R52 RENDER', label, j, flush=True)


def belt_object(sen):
    ob = bpy.data.objects.get('Sentinel_Belt_Axe')
    if ob is None:
        ob = bpy.data.objects.new('Sentinel_Belt_Axe', sen.axe.data)
        bpy.context.scene.collection.objects.link(ob)
    ob.parent = sen.tt
    ob.parent_type = 'OBJECT'
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.hide_render = ob.hide_viewport = False
    return ob


def render():
    """Relaxed idle stills (five views); walk and sprint loops with the solved swing."""
    sw = read('swing.json')
    mnt = Matrix(sw['mount'])
    pivot_local = Vector(sw['pivot_pelvis'])
    sen = setup()
    belt = belt_object(sen)
    root.OUT = OUT

    def place(p, rv_pelvis):
        a0 = p.m['pelvis'] @ mnt
        piv = p.m['pelvis'] @ pivot_local
        belt.matrix_basis = sen.H @ swung(a0, piv, p.m['pelvis'].to_3x3() @ Vector(rv_pelvis))

    def shoot(p, rv, f, label, views, native=False):
        for view, angle in views:
            place(p, rv)
            root.render(sen, f, label + '_' + view, angle, native)

    p = play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
    sen.rig.animation_data.action = None
    f = a.frame(sen, p, 'walk', 0)
    f['phase'] = 1
    rv0 = sw['actions']['Sentinel_Alert_Idle_R39']['rotvec_pelvis'][0]
    shoot(p, rv0, f, 'idle', (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45)))
    if '--still' in sys.argv:
        return
    for action, label, views in (('Sentinel_Walk_R48', 'walk', (('front', 0), ('right', 90), ('quarter', 45))),
                                 ('Sentinel_Sprint_R45', 'sprint', (('right', 90), ('quarter', 45)))):
        rec = sw['actions'][action]
        for j, t in enumerate(rec['times']):
            p = play(sen, action, t)
            sen.rig.animation_data.action = None
            f = a.frame(sen, p, 'walk', j)
            f['phase'] = j + 1
            shoot(p, rec['rotvec_pelvis'][j], f, label, views)
            shoot(p, rec['rotvec_pelvis'][j], f, label + '_game', (('view', 45),), native=True)
            print('R52 RENDER', label, j, flush=True)
    write('render_inputs.json', {'mount': mnt, 'pivot_pelvis': pivot_local, 'swing': 'swing.json',
                                 'idle': 'Sentinel_Alert_Idle_R39 start', 'walk_samples': 40, 'sprint_samples': 32})


if __name__ == '__main__':
    {'fit': fit, 'rest': rest, 'swing': swing, 'sweep': sweep, 'swing2': swing2, 'render2': render2, 'sweep3': sweep3, 'render3': render3, 'anchor_record': anchor_record, 'diag': diag, 'stills': stills, 'render': render}[sys.argv[sys.argv.index('--') + 1]]()
