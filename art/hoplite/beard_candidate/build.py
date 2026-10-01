"""Save an isolated optional-beard scene and inspect it in approved run poses."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / 'actions'), str(HERE.parent / 'gear'), str(HERE.parent / 'sprites')]
import b1_common as b1
import b2_common as b2
import b3_common
import beard_variant
import render_sprites as rs


def main():
    assert Path(bpy.data.filepath).resolve() == b2.BASE.resolve()
    baseline_hash = hashlib.sha256(b2.BASE.read_bytes()).hexdigest()
    baseline = list(bpy.data.objects)
    protected = beard_variant.protected_digest(baseline)
    report = beard_variant.apply()
    ctx = b1.Ctx()
    beard = bpy.data.objects[beard_variant.OBJECT]
    cfg = {'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': 'Hoplite_Run'}}}
    _, blockmeta, _ = rs.load_block(cfg, 'clip')
    poses = {}
    for action in ('Hoplite_Run_Phases', 'Hoplite_Run_X'):
        selected, _, _ = rs.load_block({'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': action}}}, 'clip')
        poses.update({f'{action}:{phase}': pose for phase, pose in selected.items()})
    assert len(poses) == 32
    original_pose = b1.capture(ctx.rig)
    checks = []
    for phase, pose in poses.items():
        b1.apply_pose(ctx, pose)
        pts = [beard.matrix_world @ Vector(p) for p in beard.bound_box]
        checks.append({'sample': phase,
                       'helmet_crossing_pairs': b1.ac.overlap_pairs(beard, bpy.data.objects['Byzantine_Fitted_Helmet']),
                       'gorget_crossing_pairs': b1.ac.overlap_pairs(beard, bpy.data.objects['Byzantine_Mail_Gorget']),
                       'bound_box_world_m': [[round(min(p[i] for p in pts), 5) for i in range(3)],
                                            [round(max(p[i] for p in pts), 5) for i in range(3)]]})
    b1.apply_pose(ctx, original_pose)
    assert protected == beard_variant.protected_digest(baseline)
    for image in bpy.data.images:
        if image.source == 'FILE' and image.users and not image.packed_file:
            image.pack()
    bpy.context.preferences.filepaths.save_version = 0
    output = HERE / 'hoplite_black_beard_r1.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    report.update(base=str(b2.BASE), base_sha256=baseline_hash,
                  candidate=str(output), candidate_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                  protected_scene_sha256=protected, run_source=blockmeta, run_sample_checks=checks,
                  max_helmet_crossing_pairs=max(c['helmet_crossing_pairs'] for c in checks),
                  max_gorget_crossing_pairs=max(c['gorget_crossing_pairs'] for c in checks),
                  coverage='32 saved run phase/halfway poses; beard/helmet and beard/gorget surface intersections only. Face-root overlap is intentional; no continuous or full-body clearance claim.')
    (HERE / 'manifest.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('## beard', report['vertices'], 'vertices;', report['max_helmet_crossing_pairs'],
          'helmet crossing pairs;', report['max_gorget_crossing_pairs'], 'gorget crossing pairs', flush=True)


if __name__ == '__main__':
    main()
