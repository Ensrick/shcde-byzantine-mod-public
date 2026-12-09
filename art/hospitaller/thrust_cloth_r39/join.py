"""Restore named garment UVs and ease this baked thrust into its ready drape."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, GARMENT_UV_REFERENCES, START, coordinates, dump, frame, restore_uv, sha

SOURCE_SHA = '52fd05032266c5ac4838ee6dc014274d272bf008dd639793869b9ecef75c2271'
RECOVERY_START = 169
SETTLED = 190


def fade(x):
    x = np.clip(x, 0., 1.)
    return x**3 * (x * (6*x - 15) + 10)


def magnitude(a, b):
    distance = np.linalg.norm(a-b, axis=-1)
    return dict(rms=float(np.sqrt(np.mean(distance**2))), maximum=float(distance.max()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source) == SOURCE_SHA
    base = json.loads(a.source.with_name('bake.json').read_text())
    bank = a.source.with_name('native_cloth.npz')
    assert sha(bank) == base['raw_samples_sha256']
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Templar']
    assert rig.animation_data.action.name == base['action']
    assert (scene.frame_start, scene.frame_end) == (START, END)
    assert not any(m.type in ('CLOTH', 'COLLISION') and (m.show_render or m.show_viewport)
                   for obj in scene.objects for m in obj.modifiers)
    frame(START)
    entry = np.asarray([list(row) for b in rig.pose.bones for row in b.matrix])
    frame(END)
    exit_pose = np.asarray([list(row) for b in rig.pose.bones for row in b.matrix])
    assert np.max(np.abs(entry-exit_pose)) < 2e-6
    metrics, output = {}, {}
    with np.load(bank) as raw:
        for garment in base['garments']:
            role = garment['role']
            obj = bpy.data.objects[garment['display']]
            ref = bpy.data.objects[GARMENT_UV_REFERENCES[role]]
            assert obj.data.materials[0] == ref.data.materials[0]
            uv = restore_uv(obj.data, ref.data)
            samples = raw[role]
            phases = np.arange(START, END+1)
            # Ease into existing cloth motion on entry and blend into the same
            # actor-local drape as recovery completes. Bake the result offline.
            amount = fade((phases-(START+1))/9) * (1-fade((phases-RECOVERY_START)/(SETTLED-RECOVERY_START)))
            new = (samples[0] + amount[:, None, None]*(samples-samples[0])).astype(np.float32)
            new[amount == 1.] = samples[amount == 1.]
            assert np.array_equal(new[:2], np.broadcast_to(new[0], new[:2].shape))
            assert np.array_equal(new[-2:], np.broadcast_to(new[0], new[-2:].shape))
            assert np.array_equal(new[phases==157], samples[phases==157])
            keys = obj.data.shape_keys.key_blocks
            assert keys[-1].name.startswith('Baked')
            for key, sample in zip(list(keys)[-len(phases):], new, strict=True):
                key.data.foreach_set('co', sample.ravel())
            output[role] = new
            metrics[role] = dict(uv_layers=uv,
                source_join=magnitude(samples[0], samples[-1]), corrected_join=magnitude(new[0],new[-1]),
                last_step=magnitude(new[-2],new[-1]), first_step=magnitude(new[0],new[1]),
                maximum_step_before=float(np.linalg.norm(np.diff(samples,axis=0),axis=-1).max()),
                maximum_step_after=float(np.linalg.norm(np.diff(new,axis=0),axis=-1).max()))
            for ph in (START,157,181,SETTLED,END):
                frame(ph)
                actual = coordinates(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                assert np.max(np.abs(actual-new[ph-START])) < 2e-6
    frame(START)
    scene['r40_cloth_scope'] = 'R39 native cloth samples, eased into shared ready shape, named UVs restored'
    target = a.out/'inspection_frozen.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    np.savez_compressed(a.out/'native_cloth.npz', **output)
    base.update(candidate_sha256=sha(target), raw_samples_sha256=sha(a.out/'native_cloth.npz'),
                join=dict(source_scene_sha256=SOURCE_SHA, entry_ease_end=START+10,
                          recovery_start=RECOVERY_START, settled=SETTLED, garments=metrics,
                          body_endpoint_error=float(np.max(np.abs(entry-exit_pose))),
                          scope='Offline fitted recovery from existing native samples.'))
    dump(a.out/'bake.json', base)
    print('MATCHED READY DRAPE', json.dumps(metrics), flush=True)


if __name__ == '__main__':
    main()
