"""Mounted salute draft: full-body CC0 motion reference, bounded native arm.

Never edits source scenes, digits, geometry, shader art, or installed sprites.
"""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sentinel_shields_r51 as shields
import straight_jab_r47 as jab
base = jab.base
OUT = base.ART / 'border_rider/review/victory_r52'
GLB = base.ART / 'shared_humanoid/assets/UAL1_Standard.glb'
ACTION = 'Border_Rider_Mounted_Lance_Salute_R52_DRAFT'
SETUP = json.loads((jab.OUT / 'build_receipt.json').read_text())['setup']
SOCKET = Matrix(json.loads((jab.OUT / 'build_receipt.json').read_text())['socket_hand_local'])
CAL = json.loads((jab.build.OUT / 'rig_checks.json').read_text())['calibration']

def donor():
    before = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    objects = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in objects if o.type == 'ARMATURE')
    for o in objects: o.hide_render = True
    action = next(a for a in bpy.data.actions if a not in actions and a.name.startswith('Dance_Loop'))
    base.hc.ac.play(rig, action)
    a, b = map(float, action.frame_range)
    head_name = next(b.name for b in rig.pose.bones if b.name.lower().startswith('head'))
    rows = []
    for i in range(49):
        t = a + (b - a) * i / 48
        bpy.context.scene.frame_set(int(t), subframe=t % 1)
        m = jab.build.matrices(rig, ['pelvis', 'spine_03', head_name, 'upperarm_r', 'lowerarm_r', 'hand_r'])
        rows.append({'frame': t, 'hand': list(rig.matrix_world.to_3x3() @ (m['hand_r'].translation - m['pelvis'].translation)),
            'chest': list(map(list, rig.matrix_world.to_3x3() @ m['spine_03'].to_3x3())),
            'head': list(map(list, rig.matrix_world.to_3x3() @ m[head_name].to_3x3()))})
    for o in objects: bpy.data.objects.remove(o, do_unlink=True)
    return rows, dict(author='Quaternius', license='CC0', clip='UAL1 Dance_Loop', frames=[a, b],
        file=str(GLB), sha256=base.sha(GLB),
        adaptation='Human whole-body rhythm/upper-body coordination reference; seated lower body fixed. '
                   'Not a mounted celebration source. Native arm targets replace dancing gestures.')

class Arm(jab.Arm):
    def __init__(self, *args):
        super().__init__(*args)
        # Salute profile: use the existing guarded distal roll, with a tighter
        # wrist than the thrust. Native bone constraints are never widened.
        self.hi[4] = 68
        self.lo[5:] = (-15, -8)
        self.hi[5:] = (15, 8)
    def solve_salute(self, target, direction, parent, seed, right):
        target = np.array(target, float)
        direction = np.array(Vector(direction).normalized(), float)
        right = np.array(right, float)
        hinge = np.array(self.hinge, float)
        rest = np.array(seed, float)
        x = np.clip(rest, self.lo, self.hi)
        def error(v):
            m, grip, axis, palm = self.features64(v, parent)
            s, e = m['upperarm_r'][:3, 3], m['lowerarm_r'][:3, 3]
            u = e - s; u /= np.linalg.norm(u)
            h = m['upperarm_r'][:3, :3] @ hinge; h /= np.linalg.norm(h)
            guide = right - u * np.dot(right, u); guide /= np.linalg.norm(guide)
            return np.r_[(grip - target) * 45, (axis - direction) * 70,
                max(0, .04 - np.dot(e - s, right)) * 110,
                max(0, math.cos(math.radians(35)) - np.dot(h, guide)) * 100,
                (v - rest) * np.array([.004, .004, .004, .002, .004, .009, .009])]
        best = (float('inf'), x.copy())
        for _ in range(170):
            residual = error(x); score = float(residual @ residual)
            if score < best[0]: best = score, x.copy()
            j = jab.r.bounded_jacobian(error, x, self.lo, self.hi, eps=.02)
            gradient = j.T @ residual
            free = ~(((x <= self.lo + 1e-7) & (gradient > 0)) | ((x >= self.hi - 1e-7) & (gradient < 0)))
            step = np.zeros(7)
            if np.any(free):
                jf = j[:, free]
                step[free] = np.linalg.solve(jf.T @ jf + np.eye(sum(free)) * .001, -gradient[free])
            step *= min(1, 5 / max(1e-9, float(np.max(np.abs(step)))))
            candidate = x.copy()
            for scale in (1, .5, .2, .05, .01):
                trial = np.clip(x + step * scale, self.lo, self.hi)
                if float(error(trial) @ error(trial)) < score:
                    candidate = trial; break
            if np.linalg.norm(candidate - x) < .0001: break
            x = candidate
        x = best[1]
        m, p, d, palm = self.features(x, parent)
        s, e = (m[n].translation for n in ('upperarm_r', 'lowerarm_r'))
        u = (e - s).normalized()
        h = (m['upperarm_r'].to_3x3() @ self.hinge).normalized()
        right = Vector(right); guide = (right - u * right.dot(u)).normalized()
        return x, dict(target_error_m=(p - Vector(target)).length,
            shaft_angle_deg=math.degrees(d.angle(Vector(direction))), grip=list(p), shaft=list(d),
            elbow_outward_m=(e - s).dot(right), hinge_guide_deg=math.degrees(h.angle(guide)),
            controls=x.tolist(), score=best[0])

def prepare():
    source = Path(bpy.data.filepath)
    approved = json.loads((shields.OUT / 'receipt.json').read_text())['patterns'][0]
    assert base.sha(source) == approved['candidate_sha256']
    bpy.context.scene.frame_set(1)
    rig = bpy.data.objects[base.br.RIG]
    original = rig.animation_data.action
    rig.animation_data.action = None
    body = jab.r.Body(rig)
    arm = Arm(rig, SETUP, SOCKET, CAL)
    seed = jab.controls_vector(rig, SETUP)
    return source, approved, rig, original, body, arm, seed

def proof():
    source, row, rig, original, body, arm, seed = prepare()
    references, provenance = donor()
    bpy.context.scene.frame_set(1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / '_work').mkdir(exist_ok=True)
    base.rs.setup_render(base.CFG, 8)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('Border_Rider_Salute_Proof')
    rows = []
    for label, point in [('low', (-.40, -.50, 1.94)), ('raised', (-.48, -.50, 2.22))]:
        body.pose(Quaternion())
        right, _ = body.frame()
        parent = jab.build.matrices(rig, [arm.parent])[arm.parent]
        x, metrics = arm.solve_salute(point, (0, -.10, 1), parent, seed, right)
        arm.apply(x)
        print('## R52 salute key', label, json.dumps(metrics), flush=True)
        rows.append({'label': label, 'metrics': metrics})
        for view, direction in [('threequarter', (1, 1, -.28)), ('front', (0, 1, -.10))]:
            base.hc.gk.aim_camera(cam, (0, -.05, 1.75), direction, 4.30)
            path = OUT / 'proof_v2' / f'{label}_{view}.png'
            path.parent.mkdir(exist_ok=True)
            base.hc.gk.render_png(cam, path, (560, 560))
    (OUT / 'probe_v2.json').write_text(json.dumps({'source': str(source), 'source_sha256': row['candidate_sha256'],
        'keys': rows, 'reference': provenance, 'donor_samples': references}, indent=2), encoding='utf-8')
    assert base.sha(source) == row['candidate_sha256']

if __name__ == '__main__': proof()
