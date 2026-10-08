"""One-second Border Rider timing candidates; original pose/cache data retained."""
import json, sys, hashlib
from pathlib import Path
import bpy
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import verify_rear_draw_r124 as preservation
R = H.parents[3]
O = R / 'art/border_rider/review/attack_timing_r129'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def curves():
    return {a.name: [(fc.data_path, fc.array_index,
                     [(list(k.co), list(k.handle_left), list(k.handle_right), k.interpolation)
                      for k in fc.keyframe_points])
                    for l in a.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
            for a in bpy.data.actions}

def samples(start, count):
    result = []
    for phase in (0., .2, .42, .65, .9, 1.):
        frame = start + phase * count
        bpy.context.scene.frame_set(int(frame), subframe=frame-int(frame))
        result.append({o.name: np.array(o.matrix_world).tolist() for o in bpy.data.objects})
    return result

def main():
    O.mkdir(parents=True, exist_ok=True)
    (O/'_work').mkdir(exist_ok=True)
    (O/'.gitignore').write_text('_work/\n', newline='\n')
    (O/'.gitattributes').write_text('*.json -text\n', newline='\n')
    rows = {}
    for name in ('medium', 'high', 'low'):
        folder = R / ('art/border_rider/review/shoulder_draw_r127' if name=='medium'
                      else f'art/border_rider/review/height_{name}_r128')
        rec = json.loads((folder/('shoulder_draw_r127_receipt.json' if name=='medium'
                                 else f'{name}_r128_receipt.json')).read_text())
        frames = json.loads((folder/'native_frames.json').read_text())
        source = R / rec['candidate']
        assert sha(source)==rec['candidate_sha256']==frames['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(source))
        old_fps = bpy.context.scene.render.fps
        n = rec['samples']
        assert old_fps==30 and n==frames['samples'] and n in (75, 90)
        inv = preservation.inventory()
        before = curves()
        poses = samples(rec['start'], n)
        bpy.context.scene.frame_set(rec['start'])
        bpy.context.scene.render.fps = n
        bpy.context.scene.render.fps_base = 1.
        dest = O / f'_work/Border_Rider_{name.title()}_One_Second_R129.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(dest))
        assert preservation.inventory()==inv, 'Model/material drift'
        assert curves()==before, 'Action or cloth cache curve changed'
        actual = samples(rec['start'], n)
        error = max(float(np.max(np.abs(np.array(a[k])-np.array(b[k]))))
                    for a,b in zip(poses,actual) for k in a)
        assert error<2e-6, ('Evaluated object drift', name, error)
        assert bpy.context.scene.render.fps==n
        assert sha(source)==rec['candidate_sha256'], 'Original scene changed'
        audit = json.loads((R / ('art/border_rider/review/shoulder_draw_r127/saved_motion_audit.json'
                              if name=='medium' else f'art/border_rider/review/height_draw_r128/{name}_saved_motion_audit.json')).read_text())
        factor = n/old_fps
        rows[name] = dict(source=rec['candidate'], source_sha256=rec['candidate_sha256'],
            candidate=dest.relative_to(R).as_posix(), candidate_sha256=sha(dest),
            start=rec['start'], sample_count=n, source_fps=old_fps, fps=n,
            loop_seconds=1., speed_factor=factor, original_meshes=len(inv[0]),
            original_shaders=len(inv[1]), all_action_curves_exact=True,
            evaluated_object_phases=6, max_object_matrix_error=error,
            anatomy_pose_limits_changed=False, fingers_and_grips_changed=False,
            source_native_frames=(folder/'native_frames.json').relative_to(R).as_posix(),
            source_native_frames_sha256=sha(folder/'native_frames.json'),
            scaled_prior_max_joint_speed_deg_s=audit['max_joint_rotation_speed_deg_s' if name=='medium'
                else 'max_joint_rotation_speed_deg_s']*factor,
            velocity_status='Exceeds former slow-motion700deg/s diagnostic; declared authorized timing change, not a new velocity safety pass.',
            cloth='Existing fitted cloth cache uniformly retimed with whole scene; not a new fast-motion physics simulation. Known armor crossings remain.',
            author_review='pending', installed=False)
        print('## R129 saved one-second action', name, flush=True)
    report = dict(author_request='Make them faster, this should take closer1second or less for an attack',
        source_commit='0aada633', actions=rows, recipe_sha256=sha(__file__),
        scope='Uniform whole-scene clock edit only. Six evaluated object phases, every stored action curve and mesh/shader inventory compared after reopen. Prior spatial guard/contact checks transfer by exact poses; velocity scales and is explicitly not claimed below the former slow fixture. Cloth is retimed cached motion.',
        author_review='pending', installed=False)
    (O/'timing_receipt.json').write_text(json.dumps(report, indent=2)+'\n', newline='\n')

if __name__=='__main__':main()
