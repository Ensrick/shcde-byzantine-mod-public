"""Read original attack bones and actual body on every source quarter frame."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_cloth import action_sha, core


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    record = json.loads(args.source.with_name('build.json').read_text())
    audit = json.loads(args.source.with_name('audit_motion.json').read_text())
    digest = core.sha(args.source)
    assert digest == record['candidate_sha256'] == audit['candidate_sha256']
    assert audit['status'] == 'PASS equipped motion'
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'capture_actor_authority.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    rig, body = bpy.data.objects['Templar'], bpy.data.objects['Foot R1 | body']
    body.hide_viewport = False
    body.hide_set(False)
    for obj in bpy.context.scene.objects:
        for modifier in obj.modifiers:
            if modifier.type == 'CLOTH':
                modifier.show_viewport = modifier.show_render = False
    action = rig.animation_data.action
    assert action.name == record['action']
    bones, points, triangles = [], [], []
    started = time.monotonic()
    for index, phase in enumerate(np.arange(1., 241.001, .25)):
        core.frame(float(phase))
        values, faces = core.fit.evaluated(body)
        bones.append(np.asarray([np.asarray(core.fit.world(rig, bone)) for bone in rig.pose.bones], dtype=np.float32))
        points.append(np.asarray(values, dtype=np.float32))
        triangles.append(hashlib.sha256(np.asarray(faces, dtype=np.int32).tobytes()).hexdigest())
        if index % 240 == 0:
            print('R27 ACTOR AUTHORITY', phase, flush=True)
    np.savez_compressed(args.out / 'references.npz', bones=np.asarray(bones), body=np.asarray(points),
                        body_triangles=np.asarray(triangles))
    assert core.sha(args.source) == digest
    core.dump(args.out / 'receipt.json', dict(status='PASS captured original R27 quarter-frame authority; no cloth proof',
        source=str(args.source), source_sha256=digest, original_action=action.name,
        original_action_digest=action_sha(action), bone_names=[bone.name for bone in rig.pose.bones],
        count=len(bones), domain=dict(source_first=1., source_last=241., source_step=.25),
        sample_sha256=core.sha(args.out / 'references.npz'), elapsed_seconds=time.monotonic() - started,
        reviewer='Codex root self-review', no_simulation=True, no_render=True, no_scene_save=True))


if __name__ == '__main__':
    main()
