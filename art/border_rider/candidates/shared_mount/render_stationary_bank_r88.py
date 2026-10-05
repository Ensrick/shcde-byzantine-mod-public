"""Complete stationary bank using accepted R80–R87 upper motions; review only."""
import sys, json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import riding_shot_r80 as forward
import riding_diagonal_r81 as front_right
import riding_right_r82 as right
import riding_rear_right_r83 as rear_right
import riding_rear_r84 as rear
import riding_rear_left_r85 as rear_left
import riding_left_r86 as left
import riding_front_left_r87 as front_left
base, c = forward.base, forward.c
OUT = HERE.parents[1] / 'review/stationary_bank_r88'
AIMS = (
    ('forward', 0, forward, 'riding_shot_r80'),
    ('front_right', -45, front_right, 'riding_diagonal_r81'),
    ('right', -90, right, 'riding_right_r82'),
    ('rear_right', -135, rear_right, 'riding_rear_right_r83'),
    ('rear', 180, rear, 'riding_rear_r84'),
    ('rear_left', 135, rear_left, 'riding_rear_left_r85'),
    ('left', 90, left, 'riding_left_r86'),
    ('front_left', 45, front_left, 'riding_front_left_r87'),
)
FPS, COUNT = 30, 120
PROOF_INDICES = (0, 25, 55, 62, 70, 90)
NAMES = ('pelvis', 'spine_03', 'upperarm_l', 'lowerarm_l', 'hand_l',
         'upperarm_r', 'lowerarm_r', 'hand_r')

def matrix_error(a, b):
    return max(float(np.abs(np.array(a[n]) - np.array(b[n])).max()) for n in a)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = forward.setup()
    # R84 used the separately accepted R79 rear keys, not a yaw of straight keys.
    # Build its exact curve in this same protected assembly, without a second rig.
    rows = json.loads((c.OUT / 'fit_probe.json').read_text(encoding='utf-8'))
    frames = []
    for j in range(32):
        f, _ = rear.source.old.apply(s, j, rows)
        frames.append(rear.approved.cache_source(s, rear.source.correct(s, f)))
    s['rear_curve'] = rear.approved.PoseCurve(frames)
    diagnostic_path = OUT / 'diagnosis/native_idle_probe.json'
    diagnostic = json.loads(diagnostic_path.read_text(encoding='utf-8'))
    idle_index = diagnostic['best_native_idle_index']
    assert idle_index == 16 and diagnostic['scores'][str(idle_index)] == 0
    native_idle = s['idle'][idle_index]
    low = forward.r28.synchronize_seat(s['stage'],
        {**native_idle, 'pose': native_idle['pose'].clone(), 'reins': []})
    low['action'] = 'R88_stationary_horse_hold'
    frozen = {str(Path(m.__file__)): base.sha(Path(m.__file__))
              for m in list(sys.modules.values()) if getattr(m, '__file__', None)
              and Path(m.__file__).parent == HERE}
    for path in (Path(__file__), base.warrior.rb.MODEL_BLEND, c.old.SHIELD_SCENE,
                 c.old.prior.source.REFERENCE, c.OUT / 'fit_probe.json',
                 forward.source.OUT / 'review_receipt.json', diagnostic_path):
        frozen[str(path)] = base.sha(path)
    baselines = {}
    for name, degrees, edit, root in AIMS:
        path = OUT.parent / root / 'review_receipt.json'
        receipt = json.loads(path.read_text(encoding='utf-8'))
        assert receipt['checks_pass']
        baselines[name] = {x['index']: x for x in receipt['checks'] if x['horse_offset_s'] == 0}
        frozen[str(path)] = base.sha(path)
    guards = {o.name: c.old.prior.cloth.geometry_digest(o) for o in
              (base.warrior._STATE['source'], bpy.data.objects[base.warrior.ARMS],
               s['stage'].sc.horse_mesh, *s['shieldparts'])}
    materials = {m.name: c.old.prior.r14.r6.material_signature(m)
                 for m in bpy.data.materials if m.use_nodes and m.node_tree}
    checks, prepared, seams = [], {}, {}
    for name, degrees, edit, root in AIMS:
        previous = None
        prepared[name] = []
        for i in range(COUNT + 1):
            up = edit.upper(s, i / FPS)
            frame, carry = edit.combine(s, up, low)
            try:
                bow, fitting = edit.apply(s, frame)
                result = edit.check(s, up, low, frame, carry, bow, fitting)
            except Exception as err:
                (OUT / 'failed_evaluation.json').write_text(json.dumps(dict(
                    aim=name, index=i + 1, error=repr(err), completed_checks=checks), indent=2))
                raise
            result.update(aim=name, relative_aim_degrees=degrees, index=i + 1)
            result['stationary_horse_error'] = matrix_error(frame['hp'], low['hp'])
            result['stationary_lower_error'] = matrix_error(
                {n: frame['pose'].m[n] for n in frame['pose'].order
                 if n not in frame['pose'].subtree('spine_01')},
                {n: low['pose'].m[n] for n in low['pose'].order
                 if n not in low['pose'].subtree('spine_01')})
            result['step_deg'] = {n: c.short_delta(frame['pose'].m[n].to_quaternion(),
                previous.m[n].to_quaternion()) for n in NAMES} if previous else {}
            if max(result['step_deg'].values(), default=0) > 22:
                result['failures'].append('continuity')
            if max(result['stationary_horse_error'], result['stationary_lower_error']) > 5e-6:
                result['failures'].append('stationary_lower')
            if fitting['contacts']['arrow']:
                result['failures'].append('shield_arrow')
            if .82 <= i / FPS <= 3.0 and fitting['contacts']['torso']:
                result['failures'].append('turn_shield_torso')
            baseline = baselines[name][i + 1 if i < COUNT else 1]
            result['moving_baseline_shield_torso_pairs'] = baseline['shield_contacts']['torso']
            if fitting['contacts']['torso'] > result['moving_baseline_shield_torso_pairs']:
                result['failures'].append('shield_torso_regression')
            if i == COUNT:
                first = prepared[name][0]
                result['loop_pose_error'] = matrix_error(frame['pose'].m, first['pose'].m)
                result['loop_weapon_error'] = max(float(np.abs(np.array(frame[n]) - np.array(first[n])).max())
                                                 for n in ('bow_m', 'spear'))
                if max(result['loop_pose_error'], result['loop_weapon_error']) > 5e-6:
                    result['failures'].append('loop')
                seams[name] = result
            else:
                prepared[name].append(frame)
            checks.append(result)
            previous = frame['pose']
            if result['failures']:
                print('## R88 FAILED', name, i + 1, result['failures'], flush=True)
                (OUT / 'failed_evaluation.json').write_text(json.dumps(dict(
                    aim=name, index=i + 1, failures=result['failures'], completed_checks=checks), indent=2))
                (OUT / 'pose_probe.json').write_text(json.dumps(checks, indent=2))
                raise AssertionError(f"R88 equipped pose rejected: {name} {i+1} {result['failures']}")
            if i % 12 == 0:
                print('## R88 checked', name, i + 1, flush=True)
        (OUT / 'pose_probe.json').write_text(json.dumps(checks, indent=2))
        print('## R88 full aim passed', name, flush=True)
    assert len(checks) == 968 and not any(x['failures'] for x in checks)
    base.rs.setup_render(base.CFG, 8)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    bpy.context.scene.cycles.device = 'GPU'
    cam = base.hc.gk.ensure_camera('R88_Stationary_Bank')
    images = {}
    for name, degrees, edit, root in AIMS:
        for i, frame in enumerate(prepared[name]):
            edit.apply(s, frame)
            views = {'game': (0, .866, -.5)}
            if i in PROOF_INDICES:
                views['side'] = (-1, 0, -.12)
            for view, direction in views.items():
                path = OUT / '_frames' / view / name / f'{i + 1:03d}.png'
                path.parent.mkdir(parents=True, exist_ok=True)
                base.hc.gk.aim_camera(cam, Vector((0, 0, 1.55)), Vector(direction), 4.25)
                base.hc.gk.render_png(cam, path, (512, 512))
                images[str(path.relative_to(OUT)).replace('\\', '/')] = base.sha(path)
            if i % 12 == 0:
                print('## R88 rendered', name, i + 1, flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n]) == h for n, h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n]) == h for n, h in materials.items())
    assert all(base.sha(Path(p)) == h for p, h in frozen.items())
    receipt = dict(source_hashes=frozen, protected_geometry=guards, checks=checks,
        seams=seams, frames=images, native_fps=FPS, native_output_count=COUNT,
        duration_seconds=4, shot_seconds=3.6, release_seconds=2.05,
        aims=[(name, deg, root) for name, deg, edit, root in AIMS], standing_idle_index=idle_index,
        side_proof_indices=list(PROOF_INDICES), checks_pass=True,
        author_review='pending', installed=False,
        scope='Eight accepted R80–R87 complete upper actions on fixed synchronized native idle pose16 of the standing horse/seat. Original upper motion and equipment unchanged; no retiming.',
        limitations=['Finite native samples and local guards, not continuous collision or clinical anatomy proof.',
            'Slung-spear overlap retains prior scoped acceptance; no new spear sweep.',
            'Inherited shield/torso entry/rest observations reported and compared per-phase to each moving source.',
            'One horse facing; no mantle, sprite-layer export, native runtime timing or installation.'])
    (OUT / 'review_receipt.json').write_text(json.dumps(receipt, indent=2))
    print('## R88 complete: 968 native checks; 1008 Cycles frames', flush=True)

if __name__ == '__main__':
    main()
