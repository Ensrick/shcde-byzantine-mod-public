"""Sentinel R57 deaths: the Hoplite's approved deaths with the Sentinel's own kit.

Author, 2026-10-05: "Obviously he dies with the bow in hand when he dies from a bow and he
dies with the axe and shield in hand in melee. That's how it works in the game."

Sources (same rig rest as the Sentinel, applied 1:1; the Sentinel's stored fists):
  melee: Hoplite R4 knees-first forward death, death_physics_r4/death_forward_phases.json
         (author "That will do, let's use that, we'll need blood pooling for both", commit 271e450)
  arrow: Hoplite R2 back/arrow death, death_physics_r2/death_back_arrow_phases.json
         (author "it works for the ranged death", commit 5f62b06b)
Both: 24 native phases at 75 ms; blood pool in phase 24 only (Hoplite convention).

Kit: melee holds the 75% axe (right hand) and the round shield (left forearm). Arrow holds the
bow down at his side in the left hand (the relaxed idle R39 arm until release); the round
shield stays on his back, an arrow sits in his chest from phase 1. The belt axe is hidden.
After the Hoplite's release frame held items drop kinematically (see drop) and the releasing
hand relaxes from the fist.

  blender -b -t 2 --python-exit-code 1 --python r57.py -- fit|refine|check|clips --kind melee|arrow
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
KIND = sys.argv[sys.argv.index('--kind') + 1] if '--kind' in sys.argv else 'melee'
sp = importlib.util.spec_from_file_location('r57_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root, r51, r50 = belt.a, belt.root, belt.r51, belt.r50
MEDIA = Path('D:/CodexArtReviews/sentinel_deaths_r57')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
SRC = {'melee': REPO / 'art/hoplite/actions/death_physics_r4/death_forward_phases.json',
       'arrow': REPO / 'art/hoplite/actions/death_physics_r2/death_back_arrow_phases.json'}[KIND]
FLOOR = 0.002


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def m4(rows):
    return Matrix([rows[j:j + 4] for j in range(0, 16, 4)]) if len(rows) == 16 else Matrix(rows)


def source():
    d = json.loads(SRC.read_text())
    act = next(iter(d['actions'].values()))
    n = len(act['frames'])
    rows = []
    for i in range(n):
        b = {}
        for bone, qs in act['rotation_quaternion'].items():
            loc = act['location'].get(bone, [[0, 0, 0]] * n)[i]
            b[bone] = Matrix.LocRotScale(Vector(loc), Quaternion(qs[i]).normalized(), Vector((1, 1, 1)))
        rows.append(b)
    props = {k: [m4(v) for v in vals] for k, vals in d['meta']['props_armature_space_4x4_row_major'].items()}
    frames = d['meta']['phase_source_frames']
    release = next(i for i, f in enumerate(frames) if f >= d['meta']['release_frame'])
    return rows, props, release, d


def setup():
    if KIND == 'melee':
        sen = r51.setup()                       # melee kit: axe in hand, shield on forearm
        root.old.show = r50.show
        belt.axe_scale.apply(sen.axe)           # the author's smaller axe
    else:
        sen = belt.setup()                      # bow kit
    sen.rig.animation_data.action = None
    return sen


def pose_rows(sen, rows):
    digits = {n: Matrix(a.MOUNT['basis'][n]) for n in sen.digits if n in a.MOUNT['basis']}
    out = []
    for b in rows:
        full = {pb.name: Matrix.Identity(4) for pb in sen.rig.pose.bones}
        full.update(b)
        full.update({n: m.copy() for n, m in digits.items()})
        out.append(full)
    return out


LET_GO = (1.0, 0.35)   # share of the stored fist kept at the release phase (still holding), then after it (relaxed curl)


# Author, 2026-10-06: "The axe should fall from his hand before he hits the ground" (the Hoplite's
# release at phase 12 had him lay it on the ground). Phase 7: still falling, knees not yet down.
AXE_RELEASE_PHASE = 7


def releases(release):
    """Release index per item and per hand."""
    if KIND == 'melee':
        return {'axe': AXE_RELEASE_PHASE - 1, 'shield': release}, {'_r': AXE_RELEASE_PHASE - 1, '_l': release}
    return {'bow': release}, {'_l': release}


def let_go(sen, full, hands):
    """A released grip relaxes: from its release phase the releasing hand's digits ease from the stored
    fist toward the rig rest (open), ending in a loose dead-hand curl."""
    for side, release in hands.items():
        for j in range(release, len(full)):
            w = LET_GO[0] if j == release else LET_GO[1]
            for n in sen.digits:
                if n.endswith(side) and n in full[j]:
                    q = full[j][n].to_quaternion()
                    full[j][n] = Quaternion().slerp(q, w).to_matrix().to_4x4()
    return full


BOW_ARM = ('clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l')
ARM_BLEND = (0.67, 0.33)   # share of the R39 arm kept at the release phase and the one after


def basis_at(sen, action, frame):
    rig = sen.rig
    rig.animation_data.action = bpy.data.actions[action]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    out = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data.action = None
    return out


def bow_at_side(sen, full, release):
    """Arrow death: the Hoplite source's left arm carries a shield across the chest. The Sentinel holds
    the bow down at his side as in the approved relaxed idle R39, so its left-arm local bases replace
    the source's until he lets go, then hand back to the source arm over two phases."""
    rest39 = basis_at(sen, 'Sentinel_Alert_Idle_R39', 1)
    for j in range(len(full)):
        w = 1.0 if j < release else (ARM_BLEND[j - release] if j - release < len(ARM_BLEND) else 0.0)
        if w <= 0:
            continue
        for n in BOW_ARM:
            src = full[j][n]
            q = src.to_quaternion().slerp(rest39[n].to_quaternion(), w)
            t = src.translation.lerp(rest39[n].translation, w)
            full[j][n] = Matrix.LocRotScale(t, q, Vector((1, 1, 1)))
    return full


def held(sen, p):
    """Armature-space matrices of the hand-held items at pose p (before release)."""
    if KIND == 'melee':
        return {'axe': p.m['hand_r'] @ sen.axe_mount, 'shield': p.m['lowerarm_l'] @ sen.held_mount}
    return {'bow': p.m['hand_l'] @ Matrix(a.MOUNT['bow_mount'])}


G = 9.81
MAX_TRAVEL = 0.5   # metres of sideways travel for a released item


def item_points(sen, k):
    """Item geometry in its own (mount) frame, for flat-landing and floor tests."""
    if k == 'axe':
        return [v.co.copy() for v in sen.axe.data.vertices]
    if k == 'bow':
        return [v.co.copy() for v in sen.bow.data.vertices]
    mount = sen.shield_mount
    pts = []
    for o in sen.review_shield:
        rel = mount.matrix_world.inverted() @ o.matrix_world
        pts += [rel @ v.co for v in o.data.vertices]
    return pts


def flat_rotation(m, pts):
    """Smallest rotation that lays the item flat: its thinnest axis vertical."""
    arr = np.array([tuple(m.to_3x3() @ p) for p in pts])
    w, v = np.linalg.eigh(np.cov((arr - arr.mean(0)).T))
    thin = Vector(v[:, 0])
    if thin.z < 0:
        thin = -thin
    return thin.rotation_difference(Vector((0, 0, 1)))


def drop(m_rel, m_prev, dt_prev, times, pts, corpse_tree):
    """Kinematic drop: hand velocity + gravity, turning to lie flat as it lands; kept off the corpse."""
    p0 = m_rel.translation.copy()
    v0 = (m_rel.translation - m_prev.translation) / max(dt_prev, 1e-3)
    v0.z = v0.z * 0.5 if v0.z > 0 else v0.z    # let go: no upward throw, but it falls on with the hand
    v0.x *= 0.6
    v0.y *= 0.6
    q0 = m_rel.to_quaternion()
    qf = flat_rotation(m_rel, pts) @ q0
    centre = sum(pts, Vector()) / len(pts)

    def lowest(q, pos):
        R = q.to_matrix()
        return min((R @ (p - centre)).z for p in pts) + pos.z

    # Fall time: when the flattening item's lowest point reaches the floor.
    t_land, t = None, 0.0
    while t < 2.0 and t_land is None:
        s_ = min(1.0, t / 0.45)
        q = q0.slerp(qf, s_ * s_ * (3 - 2 * s_))
        pos = p0 + v0 * t + Vector((0, 0, -0.5 * G * t * t))
        if lowest(q, pos) <= FLOOR:
            t_land = t
        t += 0.005
    t_land = t_land or 2.0
    # A dropped item does not fly far: cap its sideways travel by the landing time.
    flat_v = Vector((v0.x, v0.y, 0.0))
    if flat_v.length * t_land > MAX_TRAVEL:
        scale = MAX_TRAVEL / (flat_v.length * t_land)
        v0.x *= scale
        v0.y *= scale
    out = []
    for t in times:
        tt = min(t, t_land)
        s_ = min(1.0, tt / t_land)
        q = q0.slerp(qf, s_ * s_ * (3 - 2 * s_))
        pos = p0 + v0 * tt + Vector((0, 0, -0.5 * G * tt * tt))
        R = q.to_matrix().to_4x4()
        # Rotate about the item's centre so its centre follows the ballistic path.
        c0 = m_rel @ centre
        m = Matrix.Translation(pos + (c0 - p0)) @ R @ Matrix.Translation(-centre)
        low = min((m @ p).z for p in pts)
        if low < FLOOR:
            m = Matrix.Translation(Vector((0, 0, FLOOR - low))) @ m
        out.append(m)
    # Keep the landed item off the corpse: push it straight out from the body if it overlaps.
    final = out[-1]
    shift = Vector((0, 0, 0))
    for _ in range(40):
        tris = [(final @ p) for p in pts]
        hits = sum(1 for p in tris[::7] if corpse_tree.find_nearest(Vector(p) + shift, 0.02)[0] is not None)
        if not hits:
            break
        d = (final.translation + shift)
        d.z = 0
        shift += (d.normalized() if d.length > 1e-6 else Vector((1, 0, 0))) * 0.02
    if shift.length:   # the push happens during the fall: still in the hand at release, at rest once landed
        for i, t in enumerate(times):
            w = min(1.0, max(0.0, t / t_land))
            out[i] = Matrix.Translation(shift * w * w * (3 - 2 * w)) @ out[i]
    return out, {'land_s': t_land, 'v0_mps': list(v0), 'corpse_push_m': shift.length}


def fit():
    sen = setup()
    rows, props, release, d = source()
    full = pose_rows(sen, rows)
    if KIND == 'arrow':
        full = bow_at_side(sen, full, release)
    item_release, hand_release = releases(release)
    full = let_go(sen, full, hand_release)
    Pose = belt.a.c.br.Pose
    poses = [Pose(sen.rig).fk(b) for b in full]
    times = [f / 30.0 for f in d['meta']['phase_source_frames']]
    hands = [held(sen, p) for p in poses]
    # The corpse in its final pose, for keeping released items off it.
    sen.apply(poses[-1])
    bpy.context.view_layer.update()
    inv = sen.rig.matrix_world.inverted()
    co, tris = [], []
    for name in ('Male_Peasant_Body', 'Male_Peasant_Legs', 'Male_Peasant_Arms', 'Byzantine_Quilted_Cuirass', 'Look2_Helmet'):
        c_, t_ = belt.world_mesh(bpy.data.objects[name])
        base = len(co)
        co += [inv @ x for x in c_]
        tris += [tuple(i + base for i in t) for t in t_]
    corpse = BVHTree.FromPolygons(co, tris, all_triangles=True)
    items = [dict(h) for h in hands]
    info = {}
    for k in hands[0]:
        r_ = item_release[k]
        pts = item_points(sen, k)
        path, info[k] = drop(hands[r_][k], hands[r_ - 1][k], times[r_] - times[r_ - 1],
                             [t - times[r_] for t in times[r_:]], pts, corpse)
        info[k]['release_phase'] = r_ + 1
        for j, m in zip(range(r_, len(poses)), path):
            items[j][k] = m
    out = {'basis': [{n: m for n, m in b.items()} for b in full], 'items': items,
           'release_phase': release + 1, 'source': SRC.relative_to(REPO).as_posix(),
                                  'source_sha256': belt.a.c.shot.sha(SRC), 'arrow': d['meta']['arrow'],
                                  'blood': d['meta']['blood'], 'drop': info,
                                  'method': 'items held to the release phase, then a kinematic drop: 60% of hand '
                                            'velocity (sideways travel capped at 0.5 m), gravity, turning flat as they '
                                            'land, kept off the corpse; the releasing hand relaxes from the fist',
           'let_go_fist_share': LET_GO,
           'bow_arm': ('R39 relaxed idle frame 1 left arm until release, blended back to the source arm '
                       f'with shares {ARM_BLEND}') if KIND == 'arrow' else None}
    write(f'fitted_{KIND}.json', out)
    write(f'fitted_{KIND}_raw.json', out)        # refine always restarts from this
    print('R57 FIT', KIND, 'drop', info, flush=True)


SWIVELS = (0, -8, 8, -16, 16, -24, 24, -32, 32, -40, 40)


def swivel_side(p, side, deg):
    """Elbow swing about the shoulder-wrist line; the hand keeps its world matrix (so the held item)."""
    q = p.clone()
    hand = q.m['hand_' + side].copy()
    sh, wr = q.head('upperarm_' + side), q.head('hand_' + side)
    q.rotate('upperarm_' + side, Quaternion((wr - sh).normalized(), math.radians(deg)), pivot=sh)
    q.set('hand_' + side, hand)
    return q


def refine():
    """Ease both elbows off the cuirass (hands fixed), then, if the back gear sinks, lift the body onto it."""
    sen = setup()
    raw = read(f'fitted_{KIND}_raw.json')
    data = dict(raw)                            # every refine starts from the fit, never from an earlier refine
    Pose = belt.a.c.br.Pose
    rows = [{k: Matrix(v) for k, v in r.items()} for r in raw['basis']]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    picks = {'r': [], 'l': []}
    out = []
    for j, b in enumerate(rows):
        p = Pose(sen.rig).fk(b)
        for side in ('r', 'l'):
            res = []
            for deg in SWIVELS:
                q = swivel_side(p, side, deg)
                sen.apply(q)
                bpy.context.view_layer.update()
                hits, regions = a.a.totals(sen, sel, allowed)
                own = sum(regions[side]['surface_pairs'].values()) + sum(regions[side]['contained_points'].values())
                res.append((own, abs(deg), deg))
            best = min(res)
            picks[side].append(best[2])
            p = swivel_side(p, side, best[2])
        out.append(p)
        print('R57 EASE', KIND, j + 1, {s_: picks[s_][-1] for s_ in 'rl'}, flush=True)
    # Smooth each side's swing over the (one-shot) phases.
    n = len(out)
    sm = {}
    for side in 'rl':
        v = picks[side]
        sm[side] = [sum(v[max(0, min(n - 1, i + d_))] * math.exp(-0.5 * d_ * d_) for d_ in range(-2, 3)) /
                    sum(math.exp(-0.5 * d_ * d_) for d_ in range(-2, 3)) for i in range(n)]
    final = []
    for j, b in enumerate(rows):
        p = Pose(sen.rig).fk(b)
        for side in 'rl':
            p = swivel_side(p, side, sm[side][j])
        final.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1)))
                      for k, v in p.basis().items()})
    # Floor guard: an eased elbow may not go lower into the ground than the source arm did.
    limbs = [bpy.data.objects[n] for n in ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R')]

    def arm_low(p):
        sen.apply(p)
        bpy.context.view_layer.update()
        inv = sen.rig.matrix_world.inverted()
        return min(min((inv @ c).z for c in belt.world_mesh(ob)[0]) for ob in limbs)

    guard = []
    for j, b in enumerate(rows):
        p0 = Pose(sen.rig).fk(b)
        allow = min(FLOOR, arm_low(p0))
        for k_ in (1.0, 0.75, 0.5, 0.25, 0.0):
            p = p0
            for side in 'rl':
                p = swivel_side(p, side, sm[side][j] * k_)
            if k_ == 0.0 or arm_low(p) >= allow - 1e-4:
                break
        if k_ < 1.0:
            guard.append({'phase': j + 1, 'swivel_kept': k_})
            for side in 'rl':
                sm[side][j] *= k_
            final[j] = {k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1)))
                        for k, v in p.basis().items()}
    data['basis'] = final
    data['elbow_swivel_deg'] = {'picks': picks, 'smoothed': sm, 'floor_guard': guard}
    lifts = [0.0] * n
    if KIND == 'arrow':
        # Back shield and hip quiver must not sink into the ground: lift the whole body (root) onto them.
        write(f'fitted_{KIND}.json', data)
        sc = Scene(sen)
        need = []
        for j in range(n):
            f = sc.frame(j)
            root.old.show(sen, f)
            bpy.context.view_layer.update()
            inv = sen.rig.matrix_world.inverted()
            low = 9.0
            for ob in list(sen.review_shield):
                co, _ = belt.world_mesh(ob)
                low = min(low, min((inv @ c).z for c in co))
            need.append(max(0.0, FLOOR - low))
        peak = 0.0
        for j in range(n):            # once he lies on it, he stays up on it
            peak = max(peak, need[j]) if need[j] > 0 or peak > 0 else 0.0
            lifts[j] = max(need[j], peak * 0.0 + need[j]) if j < n else 0.0
        # Smooth the lift and never let it drop below the requirement.
        smooth = [sum(need[max(0, min(n - 1, i + d_))] for d_ in range(-1, 2)) / 3 for i in range(n)]
        lifts = [max(need[i], smooth[i]) for i in range(n)]
        rest_root = sen.rig.data.bones['root'].matrix_local
        for j in range(n):
            if lifts[j] > 0:
                p = Pose(sen.rig).fk(data['basis'][j] if isinstance(data['basis'][j], dict) else data['basis'][j])
                b = {k: Matrix(v) for k, v in data['basis'][j].items()}
                p = Pose(sen.rig).fk(b)
                b['root'] = rest_root.inverted() @ Matrix.Translation(Vector((0, 0, lifts[j]))) @ p.m['root']
                data['basis'][j] = b
        data['back_gear_lift_m'] = lifts
        write(f'fitted_{KIND}.json', data)
        data['bow_turn'] = bow_clear(sen, data)
    write(f'fitted_{KIND}.json', data)
    data['quiver_hang'] = quiver_hang(sen)
    write(f'fitted_{KIND}.json', data)
    print('R57 REFINE', KIND, 'swivel r', [round(x) for x in sm['r']], 'l', [round(x) for x in sm['l']],
          'lift', [round(x, 3) for x in lifts], flush=True)


HANG_TILT = (35.0, 70.0)   # deg from plumb: the rigid mount holds below the first, gravity rules past the second
HANG_RAKE = 0.02           # m of centre height worth one radian of swing (prefer the smallest swing)
HANG_KEEP = 0.05           # m of centre height worth one radian of change from the previous phase (continuity)
PEN_DEPTH = 0.012          # m: deepest a quiver point may sit inside the body surface (resting contact)


def fib_axes(n=40):
    g = math.pi * (3 - math.sqrt(5))
    return [Vector((math.cos(g * i) * math.sqrt(1 - (1 - 2 * (i + 0.5) / n) ** 2),
                    math.sin(g * i) * math.sqrt(1 - (1 - 2 * (i + 0.5) / n) ** 2),
                    1 - 2 * (i + 0.5) / n)) for i in range(n)]


def quiver_hang(sen):
    """The hip quiver hangs from his belt by its strap: once the body tips over, it swings about where
    the strap holds it (gravity: the lowest centre) to lie on the ground or on him instead of sticking
    up stiffly or into the floor (Vanguard R95 precedent: the sheath rotated about its belt anchor).
    No new contact with the body or floor; it prefers small swings and stays near the previous phase.
    Returns per-phase rig-space rotations about the hinge (None = rigid mount)."""
    sc = Scene(sen)
    q = sen.quiver
    strap = bpy.data.objects['Hip_Quiver_Strap']
    obst = [bpy.data.objects[n] for n in ('Male_Peasant_Body', 'Male_Peasant_Legs', 'Male_Peasant_Arms',
                                          'Male_Peasant_Feet', 'Byzantine_Quilted_Cuirass')]
    obst += [o for o in sen.review_shield] if KIND == 'arrow' else []
    local = [v.co.copy() for v in q.data.vertices]
    q.data.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in q.data.loop_triangles]
    axes = fib_axes()
    hinge = None
    rots, info = [], []
    prev = Quaternion()
    sc.data['quiver_hang'] = None
    for j in range(len(sc.poses)):
        f = sc.frame(j)
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        inv = sen.rig.matrix_world.inverted()
        m = inv @ q.matrix_world
        if hinge is None:   # where the strap holds the quiver, from the standing first phase
            sco, stri = belt.world_mesh(strap)
            st = BVHTree.FromPolygons([inv @ c for c in sco], stri, all_triangles=True)
            near = [c for c in local if (d_ := st.find_nearest(m @ c))[0] is not None and d_[3] < 0.02]
            if not near:
                top = max(c.z for c in local)
                near = [c for c in local if c.z > top - 0.15 * (top - min(c_.z for c_ in local))]
            hinge = sum(near, Vector()) / len(near)
        h = m @ hinge
        axis = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        tilt = math.degrees(axis.angle(Vector((0, 0, 1))))
        pts = [m @ c - h for c in local]
        trees = []
        for ob in obst:
            co, tr = belt.world_mesh(ob)
            trees.append(BVHTree.FromPolygons([inv @ c - h for c in co], tr, all_triangles=True))

        step = max(1, len(pts) // 90)
        sample = pts[::step]
        # The weight hangs in the tube below the strap: its mid-point stands in for the centre of mass.
        mass = m.to_3x3() @ (Vector((0.0, 0.0, 0.5 * (min(c.z for c in local) + hinge.z))) - hinge)

        def cost(Q):
            # (deepest point inside the body, lowest point, weight height): resting on him is fine
            R = Q.to_matrix()
            moved = [R @ p_ for p_ in sample]
            low = min(p_.z for p_ in moved) + h.z
            depth = 0.0
            for p_ in moved:
                for tr in trees:
                    loc, nrm, _i, _d = tr.find_nearest(p_, 0.1)
                    if loc is not None:
                        depth = max(depth, -(p_ - loc).dot(nrm))
            return depth, low, (R @ mass).z

        base = cost(Quaternion())
        deep = max(PEN_DEPTH, base[0] + 1e-3)
        w = min(1.0, max(0.0, (tilt - HANG_TILT[0]) / (HANG_TILT[1] - HANG_TILT[0])))
        w = w * w * (3 - 2 * w)
        if base[1] < FLOOR:
            w = 1.0
        Q, why = Quaternion(), 'rigid'
        if w > 0:
            def energy(Qc, c_):
                return c_[2] + HANG_RAKE * Qc.angle + HANG_KEEP * prev.rotation_difference(Qc).angle
            best = None
            for Qc in [Quaternion(), prev] + [Quaternion(ax, math.radians(d)) for ax in axes for d in range(10, 151, 10)]:
                c_ = cost(Qc)
                if c_[0] > deep or c_[1] < FLOOR:
                    continue
                e = energy(Qc, c_)
                if best is None or e < best[0]:
                    best = (e, Qc)
            if best is not None and best[1].angle > 1e-4:   # settle: finer steps about the chosen axis
                ax0, an0 = best[1].axis, best[1].angle
                for dd in (-6, -4, -2, 2, 4, 6):
                    Qc = Quaternion(ax0, an0 + math.radians(dd))
                    c_ = cost(Qc)
                    if c_[0] <= deep and c_[1] >= FLOOR and (e := energy(Qc, c_)) < best[0]:
                        best = (e, Qc)
            if best is None:   # nothing clears both: the least floor and body depth (the holdout floor hides the rest)
                for Qc in [Quaternion(), prev] + [Quaternion(ax, math.radians(d)) for ax in axes for d in range(10, 151, 10)]:
                    c_ = cost(Qc)
                    bad = max(0.0, FLOOR - c_[1]) + max(0.0, c_[0] - deep)
                    e = energy(Qc, c_) + 10 * bad
                    if best is None or e < best[0]:
                        best = (e, Qc)
                why = 'least bad'
                Q = best[1]
                best = None
            if best is not None:
                Qg = best[1]
                Q = Quaternion().slerp(Qg, w)
                c_ = cost(Q)
                if c_[0] > deep or c_[1] < FLOOR:
                    Q = Qg
                why = 'gravity' if w >= 1 else f'blend {w:.2f}'
        prev = Q
        R = Matrix.Translation(h) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-h)
        rots.append(None if Q.angle < 1e-4 else R)
        after = cost(Q)
        info.append({'phase': j + 1, 'tilt_deg': round(tilt, 1), 'swing_deg': round(math.degrees(Q.angle), 1),
                     'why': why, 'low_rigid_m': round(base[1], 4), 'low_m': round(after[1], 4),
                     'depth_in_body_rigid_m': round(base[0], 4), 'depth_in_body_m': round(after[0], 4)})
        print('R57 HANG', info[-1], flush=True)
    return {'rot': rots, 'hinge_quiver_space': hinge, 'phases': info,
            'method': f'swing about the strap hold, weighted in from {HANG_TILT[0]} to {HANG_TILT[1]} deg off plumb '
                      f'(always when in the floor): lowest centre + {HANG_RAKE} m/rad swing + {HANG_KEEP} m/rad change '
                      f'from the previous phase (weight = tube mid-point); no point deeper than {PEN_DEPTH} m in the '
                      'body (or the rigid mount depth), nothing in the floor'}


def bow_clear(sen, data):
    """Before release, turn the bow about its grip (it stays in the fist) the least that keeps it off
    the torso; measured on the evaluated, placed bow; the fist's own grip contact may not grow."""
    sc = Scene(sen)
    release = data['release_phase'] - 1
    body = [bpy.data.objects[n] for n in ('Byzantine_Quilted_Cuirass', 'Male_Peasant_Body', 'Male_Peasant_Legs',
                                            'Hip_Quiver_Strap', 'Sentinel_Hip_Quiver')]
    arms = bpy.data.objects['Male_Peasant_Arms']
    grip_local = Matrix(a.MOUNT['bow_mount']).inverted() @ sen.sock_l.translation
    turns = []
    for j in range(release):
        f = sc.frame(j)
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        trees = belt.sample_trees(sen, body)
        arm_tree = belt.sample_trees(sen, [arms])[arms.name]
        bw = sen.bow.matrix_world.copy()
        bow0 = Matrix(data['items'][j]['bow'])
        X = bw @ bow0.inverted()                       # armature item -> world
        co0, tris = belt.world_mesh(sen.bow)
        grip = bw @ grip_local
        base_arm = None
        best = None
        for deg in (0, 6, 12, 18, 24, 30):
            for c in range(3):
                ax = (bw.to_3x3() @ Vector([1.0 if i_ == c else 0.0 for i_ in range(3)])).normalized()
                for sgn in ((1,) if deg == 0 else (1, -1)):
                    R = Matrix.Translation(grip) @ Matrix.Rotation(math.radians(sgn * deg), 4, ax) @ Matrix.Translation(-grip)
                    t = BVHTree.FromPolygons([R @ v for v in co0], tris, all_triangles=True)
                    hits = sum(len(t.overlap(tr)) for tr in trees.values())
                    arm = len(t.overlap(arm_tree))
                    if base_arm is None:
                        base_arm = arm
                    score = hits + max(0, arm - base_arm)
                    if best is None or (score, deg) < (best[0], best[1]):
                        best = (score, deg, X.inverted() @ R @ X @ bow0, c * sgn, hits, arm)
                if deg == 0:
                    break
            if best[0] == 0:
                break
        data['items'][j]['bow'] = best[2]
        turns.append({'phase': j + 1, 'deg': best[1], 'bow_local_axis': best[3], 'body_hits': best[4],
                      'fist_hits': best[5], 'fist_hits_untouched': base_arm})
        print('R57 BOW', turns[-1], flush=True)
    return turns


def load(sen):
    data = read(f'fitted_{KIND}.json')
    Pose = belt.a.c.br.Pose
    rows = [{k: Matrix(v) for k, v in r.items()} for r in data['basis']]
    items = [{k: Matrix(v) for k, v in it.items()} for it in data['items']]
    return [Pose(sen.rig).fk(b) for b in rows], items, data


def make_arrow(sen, p0, params):
    """Hoplite R2 convention: tip embedded in the cuirass from inside the chest, shaft out forward-left-up;
    uses the Sentinel's own arrow model, kept fixed to spine_03."""
    rig = sen.rig
    chest = p0.head('spine_03')
    right, up = params['ray_from_chest']
    inside = chest + Vector((-right, 0.0, up))
    cu = bpy.data.objects['Byzantine_Quilted_Cuirass']
    sen.apply(p0)
    bpy.context.view_layer.update()
    co, tris = belt.world_mesh(cu)
    inv = rig.matrix_world.inverted()
    tree = BVHTree.FromPolygons([inv @ c for c in co], tris, all_triangles=True)
    hit, _n, _i, _d = tree.ray_cast(inside, Vector((0.0, -1.0, 0.0)))
    assert hit is not None
    od = params['out_dir']
    out = Vector((-od[1], -od[0], od[2])).normalized()
    tip = hit - out * params['embed']
    src = sen.arrow
    pts = np.array([tuple(v.co) for v in src.data.vertices])
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    axis = Vector(v[:, 2])
    # The head is the metal part: orient the shaft axis toward it, tip = farthest point that way.
    metal = {i for i, m in enumerate(src.data.materials) if m and 'metal' in m.name.lower()}
    head_ids = sorted({vi for poly in src.data.polygons if poly.material_index in metal for vi in poly.vertices})
    assert head_ids, 'arrow head material not found'
    head = Vector(pts[head_ids].mean(0))
    if (head - Vector(c)).dot(axis) < 0:
        axis = -axis
    tip_local = Vector(pts[int(((pts - c) @ np.array(axis)).argmax())])
    # Arrow-local axis points tip-ward; place it pointing INTO the chest (-out), tip at `tip`.
    rot = axis.rotation_difference(-out).to_matrix().to_4x4()
    m = Matrix.Translation(tip) @ rot @ Matrix.Translation(-tip_local)
    ob = bpy.data.objects.new('R57_Chest_Arrow', src.data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = sen.tt
    ob.matrix_parent_inverse = Matrix.Identity(4)
    return ob, p0.m['spine_03'].inverted() @ m


def make_blood(sen, p_last, params):
    c = p_last.head('spine_02')
    rng = np.random.default_rng(params['seed'])
    n = 28
    lo, hi = params['radius']
    radii = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 3 + 0.7))
    radii = radii * (0.85 + 0.3 * rng.random(n))
    radii = np.convolve(np.concatenate([radii[-2:], radii, radii[:2]]), np.ones(5) / 5, mode='valid')
    verts = [(c.x + radii[j] * math.cos(2 * math.pi * j / n), c.y + radii[j] * math.sin(2 * math.pi * j / n), 0.0015)
             for j in range(n)]
    me = bpy.data.meshes.new('R57_Blood')
    me.from_pydata(verts, [], [list(range(n))])
    me.update()
    mat = bpy.data.materials.new('R57_Blood')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = tuple(params['colour'])
    bsdf.inputs['Roughness'].default_value = 0.25
    me.materials.append(mat)
    ob = bpy.data.objects.new('R57_Blood', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = sen.rig
    ob.matrix_parent_inverse = Matrix.Identity(4)
    return ob


class Scene:
    """Per-phase placement of the kit on top of the unit's normal show()."""

    def __init__(self, sen):
        self.sen = sen
        self.poses, self.items, self.data = load(sen)
        self.arrow = self.arrow_rel = None
        if KIND == 'arrow':
            self.arrow, self.arrow_rel = make_arrow(sen, self.poses[0], self.data['arrow'])
        self.blood = make_blood(sen, self.poses[-1], self.data['blood'])
        # The ground occludes what lies below it: the scene's Ground plane (3.5 mm under the rig floor)
        # renders as a holdout, invisible in the sprite but hiding what a lying body presses into the ground.
        g = bpy.data.objects.get('Ground')
        if g is not None:
            g.hide_render = False
            g.is_holdout = True
        self.original = root.old.show
        root.old.show = self.show
        self.quiver_basis = sen.quiver.matrix_basis.copy()   # the hang is applied on top of this every phase
        self.j = 0

    def frame(self, j):
        self.j = j
        p = self.poses[j]
        f = a.frame(self.sen, p, 'walk', j)
        if KIND == 'arrow':
            f['bow'] = self.items[j]['bow']
            f['nock'] = f['bow'] @ Vector(a.MOUNT['rest_nock'])
        f['phase'] = j + 1
        return f

    def show(self, s, f):
        s.quiver.matrix_basis = self.quiver_basis
        self.original(s, f)
        j, H = self.j, s.H
        if KIND == 'melee':
            s.axe.matrix_basis = H @ self.items[j]['axe']
            s.shield_mount.matrix_basis = H @ self.items[j]['shield']
        if self.arrow is not None:
            self.arrow.matrix_basis = H @ self.poses[j].m['spine_03'] @ self.arrow_rel
            self.arrow.hide_render = False
        qh = self.data.get('quiver_hang')
        if qh and qh['rot'][j] is not None:     # the quiver swings about where its (shoulder) strap holds it
            bpy.context.view_layer.update()
            s.quiver.matrix_world = s.rig.matrix_world @ Matrix(qh['rot'][j]) @ s.rig.matrix_world.inverted() @ s.quiver.matrix_world
        self.blood.hide_render = j != len(self.poses) - 1
        bpy.context.view_layer.update()


def render(sen, f, label, angle, native=False):
    """root.render with a camera framed for a body on the ground (non-native views)."""
    if native:
        root.render(sen, f, label, angle, True)
        return
    root.old.show(sen, f)
    sen.tt.rotation_euler.z = math.radians(angle)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 560, 440   # a lying body reaches 1.8 m from the turntable axis
    cam = bpy.data.objects['Sentinel_Body_Review_Camera']
    sc.camera = cam
    cam.data.ortho_scale = 4.0
    cam.location = (0, -8, 3.9)
    cam.rotation_euler = (Vector((0, -0.25, 0.55)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = str(OUT / f'{label}_{f["phase"]:04}.png')
    bpy.ops.render.render(write_still=True)


def check():
    sen = setup()
    sc = Scene(sen)
    objs = belt.targets(sen)
    held_names = {sen.axe.name} if KIND == 'melee' else {sen.bow.name, sen.string.name}
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    rows = []
    body = [bpy.data.objects[n] for n in ('Male_Peasant_Body', 'Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Arms',
                                          'Byzantine_Quilted_Cuirass', 'Look2_Helmet', 'Look2_Helmet_Skirt',
                                          'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R')]
    for j in range(len(sc.poses)):
        f = sc.frame(j)
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        rw = sen.rig.matrix_world.inverted()
        floor = {}
        for ob in body + [o for o in sen.review_shield] + [sen.quiver, bpy.data.objects['Hip_Quiver_Strap']] + ([sen.axe] if KIND == 'melee' else [sen.bow]):
            co, _ = belt.world_mesh(ob)
            floor[ob.name] = min((rw @ c).z for c in co)
        trees = belt.sample_trees(sen, [o for o in objs if o.name not in held_names])
        item = sen.axe if KIND == 'melee' else sen.bow
        co, tris = belt.world_mesh(item)
        t = BVHTree.FromPolygons(co, tris, all_triangles=True)
        hits = {n: c for n, tr in trees.items() if (c := len(t.overlap(tr)))}
        arm, regions = a.a.totals(sen, sel, allowed)
        rows.append({'phase': j + 1, 'lowest_z_m': {k: round(v, 4) for k, v in floor.items() if v < 0.01},
                     'item_contacts': hits, 'arm_body': arm})
        print('R57 CHECK', KIND, json.dumps(rows[-1]), flush=True)
    write(f'contacts_{KIND}.json', {'rows': rows, 'coverage': '24 native phases; lowest point of body, gear and '
                                    'held item (z < 1 cm listed); held item vs body/gear; arm/body checker.'})


def clips():
    sen = setup()
    sc = Scene(sen)
    root.OUT = OUT
    for j in range(len(sc.poses)):
        f = sc.frame(j)
        for view, angle in (('front', 0), ('right', 90), ('quarter', 45), ('left', -90)):
            render(sen, f, f'{KIND}_{view}', angle)
        render(sen, f, f'{KIND}_game', 45, True)
        print('R57 CLIP', KIND, j + 1, flush=True)


if __name__ == '__main__':
    {'fit': fit, 'check': check, 'clips': clips, 'refine': refine}[sys.argv[sys.argv.index('--') + 1]]()
