"""Sentinel R60: the lowered belt axe (R59) angled out by the skirt instead of passing into it.

Author, 2026-10-06, on R59: "The axe sometimes clips into the skirt instead of resting on it.
can you make the shaft at more of an angle". Where the skirt (or a leg) would pass into the haft,
the axe swings out on its frog at the belt, the least that clears it (the R58 hook swing, now
pushed by the skirt as well as the legs, and only outward, about the belt, so it cannot flick
forward and back between frames), so it lies against the skirt at the angle the skirt gives it.
A fixed outward lean was tried first and rejected (see BASE_TILT below).

Commands (headless):
  tilt_scan   skirt/leg/hard contacts and skirt gap per fixed tilt, idle and shots (tilt_scan.json)
  rest_scan   standing poses, fixed tilt x inward shift (rest_scan.json)
  shift_scan  walk and celebration hard contacts per inward shift at 6 deg (shift_scan.json)
  then R58/R59's commands on the angled axe, outputs here: abduct_scan, curve, check, anchor,
  render, celebrate
  blender -b -t 2 --python-exit-code 1 --python r60.py -- <command>
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r60_r59', HERE.parent / 'belt_axe_low_r59/r59.py')
r59 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r59)
r58, belt, a, root = r59.r58, r59.belt, r59.a, r59.root
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_angle_r60')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
TILT = float(sys.argv[sys.argv.index('--tilt') + 1]) if '--tilt' in sys.argv else None
SKIRT = 'Male_Peasant_Body'


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


def frog_z():
    return belt.axe_scale.loop_z() + r59.DROP


def outward_sign(sen, w):
    """+1 if rotating about the axe-local x axis (along the belt) by +angle swings the haft bottom
    away from the body (the pelvis line), else -1."""
    piv = w @ Vector((0, 0, frog_z()))
    bottom = w @ Vector((0, 0, 0))
    pel = sen.rig.matrix_world @ sen.pose_now.head('pelvis') if hasattr(sen, 'pose_now') else sen.rig.matrix_world.translation
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(5), 4, (w.to_3x3() @ Vector((1, 0, 0))).normalized()) @ Matrix.Translation(-piv)
    moved = R @ bottom

    def flat(v):
        return Vector((v.x - pel.x, v.y - pel.y, 0.0)).length
    return 1 if flat(moved) > flat(bottom) else -1


def tilted(w, deg, sign):
    """The axe turned about the belt tangent (axe-local x) through the frog top."""
    piv = Vector((0, 0, frog_z()))
    return w @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(sign * deg), 4, 'X') @ Matrix.Translation(-piv)


class Tilt:
    def __init__(self, low, deg, sign):
        self.low, self.deg, self.sign = low, deg, sign
        self.tri = low.tri
        piv = Vector((0, 0, frog_z()))
        self.rel = low.rel @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(sign * deg), 4, 'X') @ Matrix.Translation(-piv)

    def world(self, sen=None, trees=None):
        w, piv = self.low.world()
        return tilted(w, self.deg, self.sign), piv


def counts(sen, w, objs):
    trees = belt.sample_trees(sen, objs)
    tree, world = belt.axe_tree(sen, w)
    legs = sum(len(tree.overlap(trees[k])) for k in r58.LEG_OBJS if k in trees)
    hard = sum(len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k))
    skirt = len(tree.overlap(trees[SKIRT])) if SKIRT in trees else 0
    gap = 9.0
    if SKIRT in trees:
        for v in world[::5]:
            hit = trees[SKIRT].find_nearest(v, 0.2)
            if hit[0] is not None:
                gap = min(gap, hit[3])
    return legs, hard, skirt, gap


SCAN_POSES = (('Sentinel_Alert_Idle_R39', 0.0), ('Sentinel_Alert_Idle_R38', 0.0)) + \
    tuple(('Sentinel_Rear_Foot_Bow_R27', j / 15) for j in range(16)) + \
    tuple(('Sentinel_Downward_Bow_R30', j / 15) for j in range(0, 16, 3))


def tilt_scan():
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    low, fit = r59.holder_for(sen)
    sen.rig.animation_data.action = None
    rows = {}
    sign = None
    for action, t in SCAN_POSES:
        belt.play(sen, action, t)
        w, _ = low.world()
        if sign is None:
            sen.pose_now = belt.pose_of(sen)
            sign = outward_sign(sen, w)
        for deg in range(-6, 31, 2):
            c = counts(sen, tilted(w, deg, sign), objs)
            rows.setdefault(str(deg), []).append([action, round(t, 3), c])
        print('R60 SCAN', action, round(t, 3), {d: rows[str(d)][-1][2] for d in (0, 6, 12, 18, 24)}, flush=True)
    summary = {d: {'idle_skirt_gap_m': [r[2][3] for r in v[:2]], 'skirt_pairs_total': sum(r[2][2] for r in v),
                   'legs_total': sum(r[2][0] for r in v), 'hard_total': sum(r[2][1] for r in v),
                   'samples_with_skirt': sum(1 for r in v if r[2][2])} for d, v in rows.items()}
    write('tilt_scan.json', {'outward_sign': sign, 'rows': rows, 'summary': summary,
                             'note': 'counts = (legs, hard, skirt pairs, nearest axe-to-skirt distance m)'})
    for d, s_ in summary.items():
        print('R60 TILT', d, s_, flush=True)


def inward_dir(sen, w):
    """Horizontal unit vector from the frog toward the body's vertical axis (through the pelvis)."""
    piv = w @ Vector((0, 0, frog_z()))
    pel = sen.rig.matrix_world @ belt.pose_of(sen).head('pelvis')
    d = Vector((pel.x - piv.x, pel.y - piv.y, 0.0))
    return d.normalized()


def placed(w, deg, sign, shift, inward):
    """Tilted about the frog, then moved toward the body by shift metres (world)."""
    return Matrix.Translation(inward * shift) @ tilted(w, deg, sign)


def rest_scan():
    """Standing poses: tilt x inward shift; the haft should lie on the skirt (small gap, no overlap)."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    low, fit = r59.holder_for(sen)
    sen.rig.animation_data.action = None
    sign = read('tilt_scan.json')['outward_sign']
    rows = []
    poses = []
    for action, t in (('Sentinel_Alert_Idle_R39', 0.0), ('Sentinel_Alert_Idle_R38', 0.0)):
        belt.play(sen, action, t)
        w, _ = low.world()
        poses.append((action, w, inward_dir(sen, w), belt.sample_trees(sen, objs)))
    for deg in (0, 4, 6, 8, 10, 12, 14):
        for cm in range(0, 9):
            res = []
            for action, w, inward, trees in poses:
                m = placed(w, deg, sign, cm / 100, inward)
                tree, world = belt.axe_tree(sen, m)
                hard = sum(len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k))
                skirt = len(tree.overlap(trees[SKIRT]))
                legs = sum(len(tree.overlap(trees[k])) for k in r58.LEG_OBJS if k in trees)
                # gap along the haft: nearest skirt distance from haft points at three heights
                prof = []
                for z in (0.05, 0.15, 0.25):
                    best = 9.0
                    for v, c in zip(world, sen._axe_local[0]):
                        if abs(c.z - z) < 0.02:
                            hit = trees[SKIRT].find_nearest(v, 0.3)
                            if hit[0] is not None:
                                best = min(best, hit[3])
                    prof.append(round(best, 4))
                res.append({'action': action, 'hard': hard, 'skirt': skirt, 'legs': legs, 'gap_at_z_0.05_0.15_0.25': prof})
            rows.append({'tilt': deg, 'shift_cm': cm, 'poses': res})
            print('R60 REST', deg, cm, [(r['hard'], r['skirt'], r['legs'], r['gap_at_z_0.05_0.15_0.25']) for r in res], flush=True)
    write('rest_scan.json', {'outward_sign': sign, 'rows': rows,
                             'note': 'standing poses; tilt about the frog, then a horizontal shift toward the body'})


# A fixed lean does not fit: shift_scan.json / check.json (first run, 6 deg out and 5 cm in) put
# the head into the quiver strap through the walk (2,528-5,072 pairs), and without the 5 cm the
# leaning haft meets the walking arm (6,568 pairs at 0 cm). So the axe keeps R59's hang and the
# skirt pushes the haft out only where it would go through (push swing, below).
BASE_TILT = 0.0
SHIFT = 0.0


class Placed:
    """The lowered axe tilted out about the frog and moved in toward the skirt, fixed relative to
    the belt anchor (the offset is measured once, standing, in the anchor's frame)."""

    def __init__(self, sen, low, sign):
        belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
        w0, _ = low.world()
        m0 = placed(w0, BASE_TILT, sign, SHIFT, inward_dir(sen, w0))
        co, _ = belt.cuirass_mesh()
        self.tri = low.tri
        self.rel = belt.anchor_frame(co, self.tri).inverted() @ m0

    def world(self, sen=None, trees=None):
        co, _ = belt.cuirass_mesh()
        w = belt.anchor_frame(co, self.tri) @ self.rel
        return w, w @ Vector((0, 0, frog_z()))


LEAN_MAX = 40


def lean_swing(sen, w, objs):
    """Outward lean only: the skirt or a leg pushes the haft out about the belt (axe-local x through
    the frog), the least whole degree that clears them with no new hard contacts. Same return shape
    as r58.hook_swing: (axe-local matrix, rigid counts, leaned counts, degrees; -1 if none clears)."""
    trees = belt.sample_trees(sen, objs)
    sign = read('tilt_scan.json')['outward_sign']

    def count(m):
        tree, _ = belt.axe_tree(sen, m)
        legs = sum(len(tree.overlap(trees[k])) for k in r58.LEG_OBJS if k in trees)
        hard = sum(len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k))
        skirt = len(tree.overlap(trees[SKIRT])) if SKIRT in trees else 0
        return legs, hard, skirt

    base = count(w)
    if base[0] == 0:
        return Matrix.Identity(4), base, base, 0
    piv = Vector((0, 0, frog_z()))
    for deg in range(1, LEAN_MAX + 1):
        loc = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(sign * deg), 4, 'X') @ Matrix.Translation(-piv)
        c_ = count(w @ loc)
        if c_[0] == 0 and c_[1] <= base[1]:
            return loc, base, c_, deg
    return Matrix.Identity(4), base, base, -1


_low_holder_for = r59.holder_for


def holder_for(sen):
    low, fit = _low_holder_for(sen)
    sign = read('tilt_scan.json')['outward_sign']
    return Placed(sen, low, sign), fit


def use_r60():
    """R58/R59's commands with the angled axe; the skirt now pushes the haft too; outputs here."""
    r59.holder_for = holder_for
    r59.HERE, r59.OUT, r59.MEDIA = HERE, OUT, MEDIA
    r58.LEG_OBJS = ('Male_Peasant_Legs', 'Male_Peasant_Feet', SKIRT)
    r58.hook_swing = lean_swing
    scan = HERE / 'abduct_scan.json'
    if scan.is_file() and all(r['deg'] == 0 for r in read('abduct_scan.json')['rows']):
        r58.MARGIN = 0.0     # the arm never meets the axe: the approved walk stays unchanged


def run(cmd):
    use_r60()
    if cmd == 'celebrate':
        r59.celebrate()
        return
    if cmd == 'anchor':
        sen = belt.setup()
        sen.tt.rotation_euler.z = 0
        holder, fit = holder_for(sen)
        me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
        write('anchor_r60.json', {'fit': r58.FIT, 'drop_m': r59.DROP, 'base_tilt_deg': BASE_TILT, 'shift_m': SHIFT,
                                  'anchor_triangle': holder.tri, 'rel': holder.rel, 'loop_z': frog_z(),
                                  'anchor_rest_object_space': [list(me.vertices[i].co) for i in holder.tri],
                                  'cuirass_vertex_count': len(me.vertices), 'axe_scale': belt.axe_scale.SCALE})
        print('R60 ANCHOR', holder.tri, flush=True)
        return
    r59.run(cmd)


def shift_scan():
    """Walk (20 samples) and celebration (12 phases): hard contacts per inward shift at a 6 deg lean."""
    global SHIFT, BASE_TILT
    BASE_TILT = 6.0
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    low, fit = _low_holder_for(sen)
    sign = read('tilt_scan.json')['outward_sign']
    cel = [{k: Matrix(v) for k, v in r.items()} for r in
           json.loads((HERE.parent / 'celebrate_r54/fitted.json').read_text())['basis']]
    out = {}
    for cm in (0, 1, 2, 3, 4, 5):
        SHIFT = cm / 100
        holder = Placed(sen, low, sign)
        sen.rig.animation_data.action = None
        tot = {'walk': 0, 'celebrate': 0, 'idle_gap_m': None}
        for j in range(20):
            belt.play(sen, r58.WALK, j / 20)
            w, _ = holder.world()
            tree, _w = belt.axe_tree(sen, w)
            trees = belt.sample_trees(sen, objs)
            tot['walk'] += sum(len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k))
        sen.rig.animation_data.action = None
        for k in range(12):
            p = belt.a.c.br.Pose(sen.rig).fk(cel[k])
            sen.apply(p)
            bpy.context.view_layer.update()
            w, _ = holder.world()
            tree, _w = belt.axe_tree(sen, w)
            trees = belt.sample_trees(sen, objs)
            tot['celebrate'] += sum(len(tree.overlap(t)) for k_, t in trees.items() if belt.is_hard(k_))
        belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
        w, _ = holder.world()
        tot['idle_gap_m'] = counts(sen, w, objs)[3]
        out[cm] = tot
        print('R60 SHIFT', cm, tot, flush=True)
    write('shift_scan.json', {'base_tilt_deg': 6.0, 'hard_pairs_by_shift_cm': out,
                              'coverage': 'walk 20 samples, celebration 12 phases; idle = nearest axe-to-skirt distance'})


if __name__ == '__main__':
    cmd = sys.argv[sys.argv.index('--') + 1]
    {'tilt_scan': tilt_scan, 'rest_scan': rest_scan, 'shift_scan': shift_scan}.get(cmd, lambda: run(cmd))()
