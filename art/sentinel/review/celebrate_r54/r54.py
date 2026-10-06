"""Sentinel R54 celebrate: both arms up together, bow raised in the left fist.

Native block: Archer celebrate, 12 phases x 4 facings (640-687), played 1-12-1 three
times, so phase 1 is the resting pose and 12 the apex; the ping-pong is the pump.
Following the author's approved Hoplite cheer ("raise his spear and shield at the same
time ... bring his arm out a little wider"):

  * phase 1 = the approved relaxed idle R39 at its start (bow down at his side);
  * body, legs and the right-arm fist raise come from the existing Sentinel_Celebrate
    (look 2), blended in from R39 over phases 1-4;
  * the left arm is that right-arm raise mirrored across the body, so the bow, held in
    the left fist by the walk's carry grip, rises with it;
  * fingers are the scene's stored original fists.

  blender -b -t 2 --python-exit-code 1 --python r54.py -- fit|keys
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, Quaternion

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r54_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root = belt.a, belt.root
MEDIA = Path('D:/CodexArtReviews/sentinel_celebrate_r54')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
ARM = ('clavicle', 'upperarm', 'lowerarm', 'hand')
BLEND_IN = 4   # phases over which R39 hands over to the cheer arms
CHEST_LIFT = 8  # degrees of upper-spine extension at the apex
HEAD_LIFT = 10  # degrees of head tilt up at the apex
ARC_OUT = float(sys.argv[sys.argv.index('--arc') + 1]) if '--arc' in sys.argv else 0.0
ARC_FWD = 0.10
HAND_FIXED = '--hand-fixed' in sys.argv
LONG_WAY = '--long-way' in sys.argv
LONG_FRACTIONS = {2: float(sys.argv[sys.argv.index('--f2') + 1]) if '--f2' in sys.argv else 0.33,
                  3: float(sys.argv[sys.argv.index('--f3') + 1]) if '--f3' in sys.argv else 0.67}
HAND_GAMMA = float(sys.argv[sys.argv.index('--gamma') + 1]) if '--gamma' in sys.argv else 1.0


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def basis_at(sen, action, frame):
    rig = sen.rig
    rig.animation_data.action = bpy.data.actions[action]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    out = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data.action = None
    return out


def mirror_fix(rig):
    """Per arm bone: S_b with rest_l = S @ rest_r @ S_b (S reflects x)."""
    S = Matrix.Diagonal((-1, 1, 1, 1))
    fix = {}
    for b in ARM:
        rr = rig.data.bones[b + '_r'].matrix_local
        rl = rig.data.bones[b + '_l'].matrix_local
        fix[b] = rr.inverted() @ S.inverted() @ rl
    return S, fix


def mirrored_left(p, S, fix):
    q = p.clone()
    for b in ARM:
        q.set(b + '_l', S @ p.m[b + '_r'] @ fix[b])
    return q


def clean(basis):
    return {k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1))) for k, v in basis.items()}


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def mix(m0, m1, w):
    return Matrix.LocRotScale(m0.translation.lerp(m1.translation, w),
                              m0.to_quaternion().slerp(m1.to_quaternion(), w), Vector((1, 1, 1)))


V_TARGET = Vector((-0.22, -0.05, 0.46))   # right fist from the shoulder at the apex (out, forward, up)
V_POLE = Vector((-1.0, 0.4, -0.3))        # elbow out, a little back and down


def fit():
    fit_into(belt.setup())


def fit_into(sen):
    """Phase 1 = R39; 4 = fists up beside the head (look-2 cheer apex); 12 = arms up in a V.
    The game plays 1-3 only on the way in and out and pumps 4<->12, so 4-12 is the pump."""
    rig = sen.rig
    Pose = belt.a.c.br.Pose
    S, fix = mirror_fix(rig)
    rest39 = basis_at(sen, 'Sentinel_Alert_Idle_R39', 1)
    cheer = basis_at(sen, 'Sentinel_Celebrate', 12)
    digits = {n: Matrix(a.MOUNT['basis'][n]) for n in sen.digits if n in a.MOUNT['basis']}
    arm_r = [b + '_r' for b in ARM]
    arm_l = [b + '_l' for b in ARM]
    base = dict(rest39)
    base.update({n: m.copy() for n, m in digits.items()})
    # A: the look-2 cheer's raised right fist, mirrored onto the bow arm.
    a_b = dict(base)
    a_b.update({n: cheer[n].copy() for n in arm_r})
    pa = mirrored_left(Pose(rig).fk(a_b), S, fix)
    A = clean(pa.basis())
    # V: right arm solved to an extended raise, hand kept in its local pose; mirrored left.
    # Each arm solved to its own target (the rig's left and right arm bones are not exact
    # mirrors, so copying the right arm's matrices put the left arm into the helmet).
    pv = Pose(rig).fk(A)
    short, bend = {}, {}
    for side, tgt, pole in (('r', V_TARGET, V_POLE),
                            ('l', Vector((-V_TARGET.x, V_TARGET.y, V_TARGET.z)),
                             Vector((-V_POLE.x, V_POLE.y, V_POLE.z)))):
        sh = pv.head('upperarm_' + side)
        short[side], bend[side] = belt.a.c.br.hinge_limb(pv, 'upperarm_' + side, 'lowerarm_' + side, sh + tgt,
                                                         pole, sen.signs['upperarm_' + side])
    V = clean(pv.basis())
    rows, info = [], []
    for k in range(1, 13):
        if k <= 4:
            w = ease((k - 1) / 3)
            arms = {n: mix(base[n], A[n], w) for n in arm_r + arm_l}
            # The bow hand turns on its own schedule so the bow clears the forearm on the way up.
            arms['hand_l'] = mix(base['hand_l'], A['hand_l'], w ** HAND_GAMMA)
        else:
            w = ease((k - 4) / 8)
            arms = {n: mix(A[n], V[n], w) for n in arm_r + arm_l}
        b = dict(base)
        b.update(arms)
        lift = ease((k - 1) / 11)
        for n, deg in (('spine_02', CHEST_LIFT / 2), ('spine_03', CHEST_LIFT / 2), ('Head', HEAD_LIFT)):
            b[n] = b[n] @ Quaternion(Vector((1, 0, 0)), math.radians(-deg * lift)).to_matrix().to_4x4()
        if LONG_WAY and k in (2, 3):
            # Bow hand turns from R39 to the phase-4 wrist the long way round.
            q0 = base['hand_l'].to_quaternion()
            q1 = A['hand_l'].to_quaternion()
            if q0.dot(q1) > 0:
                q1 = -q1
            # Blender's slerp flips to the short path; step the long path by axis-angle.
            d = q0.inverted() @ q1
            ax, ang = d.to_axis_angle()
            fr = LONG_FRACTIONS[k]
            b['hand_l'] = (q0 @ Quaternion(ax, ang * fr)).to_matrix().to_4x4()
            b['hand_l'].translation = base['hand_l'].translation
        elif HAND_FIXED and k <= 3:
            # The bow hand keeps R39's wrist: the bow stays square to the forearm and is
            # carried level overhead as the arm rises (no turn through the arm or body).
            b['hand_l'] = base['hand_l'].copy()
        q = Pose(rig).fk(b)
        if k in (2, 3) and ARC_OUT > 0:
            # Bow arm swings out away from the body on the way up; the bow turns out there.
            p1 = Pose(rig).fk({**b, **{n: base[n] for n in arm_l}})
            p4 = Pose(rig).fk({**b, **{n: A[n] for n in arm_l}})
            t = (k - 1) / 3
            fist = p1.head('hand_l').lerp(p4.head('hand_l'), t) + Vector((ARC_OUT, -ARC_FWD, 0)) * math.sin(math.pi * t)
            pole = Vector((1.0, 0.3, -0.6))
            belt.a.c.br.hinge_limb(q, 'upperarm_l', 'lowerarm_l', fist, pole, sen.signs['upperarm_l'])
            h1 = p1.m['hand_l'].to_quaternion()
            h4 = p4.m['hand_l'].to_quaternion()
            hand = h1.slerp(h4, t).to_matrix().to_4x4()
            hand.translation = q.head('hand_l')
            q.set('hand_l', hand)
        rows.append(clean(q.basis()))
        info.append({'phase': k, 'arm_weight': w, 'lift': lift})
    write('fitted.json', {'basis': rows, 'anchors': {'1': 'R39 frame 1', '4': 'look-2 cheer phase 12 right arm, mirrored',
                                                     '12': 'V: right fist at shoulder + V_TARGET, mirrored'},
                          'v_target': V_TARGET, 'v_pole': V_POLE, 'v_short_m': short, 'v_elbow_bend_deg': bend,
                          'hand_gamma': HAND_GAMMA, 'arc_out_m': ARC_OUT, 'hand_fixed': HAND_FIXED, 'arc_fwd_m': ARC_FWD, 'chest_lift_deg': CHEST_LIFT, 'head_lift_deg': HEAD_LIFT, 'phases': info})
    print('R54 FIT V short', short, 'elbow bend', bend, flush=True)


# Fist targets from each shoulder (armature space: x out to his side, -y forward, +z up),
# mirrored per side. Arms lift out to the side; wrists keep R39's pose throughout.
ARC = {2: (0.33, -0.10, -0.28), 3: (0.44, -0.10, -0.02), 4: (0.36, -0.06, 0.27), 12: (0.22, -0.05, 0.46)}
POLES = {2: (1.0, 0.15, -0.7), 3: (1.0, 0.2, -0.7), 4: (1.0, 0.25, -0.6), 12: (1.0, 0.4, -0.3)}


def lerp3(a_, b_, t):
    return tuple(x + (y - x) * t for x, y in zip(a_, b_))


def fit2():
    """Natural raise: each arm solved to a fist target per phase; wrists never turn."""
    sen = belt.setup()
    rig = sen.rig
    Pose = belt.a.c.br.Pose
    rest39 = basis_at(sen, 'Sentinel_Alert_Idle_R39', 1)
    digits = {n: Matrix(a.MOUNT['basis'][n]) for n in sen.digits if n in a.MOUNT['basis']}
    base = dict(rest39)
    base.update({n: m.copy() for n, m in digits.items()})
    rows, info = [], []
    for k in range(1, 13):
        b = dict(base)
        lift = ease((k - 1) / 11)
        for n, deg in (('spine_02', CHEST_LIFT / 2), ('spine_03', CHEST_LIFT / 2), ('Head', HEAD_LIFT)):
            b[n] = b[n] @ Quaternion(Vector((1, 0, 0)), math.radians(-deg * lift)).to_matrix().to_4x4()
        q = Pose(rig).fk(b)
        rec = {'phase': k}
        if k > 1:
            if k <= 4:
                tgt, pole = ARC[k], POLES[k]
            else:
                t = ease((k - 4) / 8)
                tgt, pole = lerp3(ARC[4], ARC[12], t), lerp3(POLES[4], POLES[12], t)
            for side, sx in (('r', -1.0), ('l', 1.0)):
                hand_local = b['hand_' + side].copy()
                sh = q.head('upperarm_' + side)
                target = sh + Vector((sx * tgt[0], tgt[1], tgt[2]))
                pv = Vector((sx * pole[0], pole[1], pole[2]))
                short, bend = belt.a.c.br.hinge_limb(q, 'upperarm_' + side, 'lowerarm_' + side, target, pv,
                                                     sen.signs['upperarm_' + side])
                rec[side] = {'short_m': short, 'elbow_bend_deg': bend}
                q = Pose(rig).fk({**clean(q.basis()), 'hand_' + side: hand_local})
        rows.append(clean(q.basis()))
        info.append(rec)
    write('fitted.json', {'basis': rows, 'method': 'fit2: per-phase two-bone IK fist targets, wrists kept at R39',
                          'arc': ARC, 'poles': POLES, 'chest_lift_deg': CHEST_LIFT, 'head_lift_deg': HEAD_LIFT,
                          'phases': info})
    print('R54 FIT2', [(r['phase'], {s: round(r[s]['elbow_bend_deg']) for s in 'lr' if s in r}) for r in info], flush=True)


def keys():
    sen = belt.setup()
    rig = sen.rig
    rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
    root.OUT = OUT
    phases = (1, 2, 3, 4, 7, 10, 12) if '--early' in sys.argv else (1, 4, 7, 10, 12)
    for k in phases:
        p = belt.a.c.br.Pose(rig).fk(rows[k - 1])
        f = a.frame(sen, p, 'walk', k - 1)
        f['phase'] = k
        for view, angle in (('front', 0), ('right', 90), ('quarter', 45), ('left', -90)):
            root.render(sen, f, 'r54_' + view, angle)
        print('R54 KEY', k, flush=True)


def bow_hits(sen, f, objs):
    """Show the frame, then count bow and string triangle crossings with the body and gear."""
    root.old.show(sen, f)
    bpy.context.view_layer.update()
    trees = belt.sample_trees(sen, objs)
    out = {}
    for ob in (sen.bow, sen.string):
        if ob is None or ob.hide_render:
            continue
        co, tris = belt.world_mesh(ob)
        t = belt.BVHTree.FromPolygons(co, tris, all_triangles=True)
        for name, tree in trees.items():
            c = len(t.overlap(tree))
            if c:
                out[name] = out.get(name, 0) + c
    return out


def tune():
    """Bow-hand timing over phases 2-3: refit per gamma, count bow crossings, keep the cleanest."""
    sen = belt.setup()
    results = {}
    global HAND_GAMMA
    objs = None
    for g in (0.25, 0.5, 1.0, 2.0, 3.0):
        HAND_GAMMA = g
        fit_into(sen)
        rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
        objs = objs or [o for o in belt.targets(sen) if o not in (sen.bow, sen.string)]
        tot = {}
        for k in (2, 3):
            p = belt.a.c.br.Pose(sen.rig).fk(rows[k - 1])
            bh = bow_hits(sen, a.frame(sen, p, 'walk', k - 1), objs)
            tot[k] = bh
        extra = sum(v for k in tot for n, v in tot[k].items()) - 2 * 159
        results[g] = {'phases': tot, 'excess_over_grip': extra}
        print('R54 TUNE', g, extra, tot, flush=True)
    best = min(results, key=lambda g: (results[g]['excess_over_grip'], abs(g - 1)))
    HAND_GAMMA = best
    fit_into(sen)
    write('tune.json', {'results': results, 'chosen_gamma': best})
    print('R54 TUNE CHOSEN', best, flush=True)


def clips():
    """All 12 native phases in six views."""
    sen = belt.setup()
    rig = sen.rig
    rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
    root.OUT = OUT
    for k in range(1, 13):
        p = belt.a.c.br.Pose(rig).fk(rows[k - 1])
        f = a.frame(sen, p, 'walk', k - 1)
        f['phase'] = k
        for view, angle in (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45)):
            root.render(sen, f, 'cel_' + view, angle)
        root.render(sen, f, 'cel_game', 45, True)
        print('R54 CLIP', k, flush=True)


def check():
    sen = belt.setup()
    rig = sen.rig
    rows = [{k: Matrix(v) for k, v in r.items()} for r in read('fitted.json')['basis']]
    objs = [o for o in belt.targets(sen) if o not in (sen.bow, sen.string)]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    out = []
    for k in range(1, 13):
        p = belt.a.c.br.Pose(rig).fk(rows[k - 1])
        f = a.frame(sen, p, 'walk', k - 1)
        bh = bow_hits(sen, f, objs)
        hits, regions = a.a.totals(sen, sel, allowed)
        arm = {s: {n: v for n, v in regions[s]['surface_pairs'].items() if v} for s in 'lr'}
        # Joint sanity: wrist relative to the forearm and its change from R39 (no impossible turns).
        wrist = {}
        for s_ in 'lr':
            rel = rows[k - 1]['hand_' + s_].to_quaternion()
            rel0 = rows[0]['hand_' + s_].to_quaternion()
            wrist[s_] = round(math.degrees(rel0.rotation_difference(rel).angle), 1)
        out.append({'phase': k, 'bow': bh, 'arm_body_hits': hits, 'arm_regions': arm, 'wrist_change_from_r39_deg': wrist})
        print('R54 CHECK', k, 'bow', bh, 'arms', hits, arm, 'wrist change', wrist, flush=True)
    write('contacts.json', {'rows': out, 'coverage': '12 native phases; bow and string vs body, helmet, arms, quiver, '
                                                     'strap, shield; arm/body checker with seam permissions.'})


if __name__ == '__main__':
    {'fit': fit, 'fit2': fit2, 'keys': keys, 'check': check, 'tune': tune, 'clips': clips}[sys.argv[sys.argv.index('--') + 1]]()
