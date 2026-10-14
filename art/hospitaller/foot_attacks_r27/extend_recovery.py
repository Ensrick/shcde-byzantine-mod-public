"""Preserve the fitted cut and replace its hard final reset with native recovery."""
import argparse
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard
from mathutils import Euler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    old = json.loads(args.source.with_name('build.json').read_text())
    audit = json.loads(args.source.with_name('audit_motion.json').read_text())
    trace = json.loads(args.source.with_name('speed_trace.json').read_text())
    digest = sha(args.source)
    assert digest == old['candidate_sha256'] == audit['candidate_sha256'] == trace['candidate_sha256']
    assert not audit['failures'] and not audit['original_asset_deficits']
    assert len(trace['failures']) == 1 and trace['failures'][0]['frame'] == 181
    assert trace['failures'][0]['worst_bone'] == P + 'RightForeArm'
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'extend_recovery.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    rig, scene = bpy.data.objects['Templar'], bpy.context.scene
    frame(121)
    guard = Guard(rig)
    assert prior.limits(rig) == old['native_limits']
    ready = old['source_pose']
    frame(180.5)
    last = pose(rig)
    upper, fore = [rig.pose.bones[P + 'Right' + name] for name in ('Arm', 'ForeArm')]
    upper_start = Quaternion(last[upper.name]['rotation'])
    upper_end = Quaternion(ready[upper.name]['rotation'])
    fore_start = Quaternion(last[fore.name]['rotation']).to_euler('XYZ')
    fore_end = Quaternion(ready[fore.name]['rotation']).to_euler('XYZ', fore_start)
    keys, records, previous = {}, [], {}
    for phase in np.arange(1., 241.001, .5):
        phase = float(phase)
        frame(float(phase))
        if phase >= 181:
            restore(rig, ready)
            if phase < 201:
                progress = min(1., (phase - 180.5) / 20.5)
                progress = progress * progress * (3 - 2 * progress)
                upper.rotation_quaternion = upper_start.slerp(upper_end, progress)
                fore.rotation_quaternion = Euler(tuple(a + (b - a) * progress
                    for a, b in zip(fore_start, fore_end)), 'XYZ').to_quaternion()
                fit.update()
        metric = guard.check()
        for bone in rig.pose.bones:
            q = np.asarray(bone.rotation_quaternion, dtype=np.float64)
            if bone.name in previous and float(q @ previous[bone.name]) < 0:
                q = -q
            previous[bone.name] = q.copy()
            for path, value in (('rotation_quaternion', q), ('location', bone.location), ('scale', bone.scale)):
                put(keys, f'pose.bones["{bone.name}"].' + path, value, float(phase))
        records.append(dict(frame=float(phase), anatomy=metric, native_recovery=181 <= phase <= 201))
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    action = prior.ac.write_keys('Foot R27 | shielded chop with explicit recovery', rig, keys)
    scene.frame_start, scene.frame_end, scene.render.fps = 121, 201, 30
    frame(121)
    target = args.out / 'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    result = copy.deepcopy(old)
    result.update(candidate=str(target), candidate_sha256=sha(target), action=action.name,
                  end=201, samples=records, author_status='MOTION CANDIDATE; not approved',
                  recovery_source=dict(path=str(args.source), sha256=digest,
                    preserved_cut_range=[121, 180.5], native_return_range=[180.5, 201],
                    method='Upper-arm quaternion and native XYZ forearm flex/pronation return; original guard checks every key.'))
    dump(args.out / 'build.json', result)
    print('R27 EXPLICIT RECOVERY SAVED', sha(target), flush=True)


if __name__ == '__main__':
    main()
