"""First equipped cloth passes on the approved overhead and diagonal cuts."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / 'thrust_cloth_r39'
sys.path.insert(0, str(SCRIPTS))
import bake
from join import fade

SOURCE = 'f596a2ea81711d9c3f8cdf9972c49b54d89f7b0ccc5bb0aac01edd44261debb1'
DIAGONAL_SOURCE = 'fda32e65547a3b69327f6c12bd613b89113cbb459484da395f2cef5a999ddb63'
START, END = 121, 197


def shape(role, obj, raw):
    samples = raw.copy()
    times = np.arange(START, END+1)
    # Keep the same drape on entry and exit. Let the mantle follow the arms
    # closely, and soften and delay the cape below its shoulder attachment.
    blend = fade((times-START)/9.)*(1.-fade((times-181.)/15.))
    if role == 'cloak':
        assert raw.shape[1] == 33*41
        rows = np.arange(raw.shape[1])//41
        hem = fade(rows/18.)
        lag = np.arange(-4, 5)
        weights = np.exp(-.5*(lag/1.7)**2)
        weights /= weights.sum()
        index = np.arange(len(raw))[:, None]+lag[None, :]-2
        index = np.clip(index, 0, len(raw)-1)
        softened = np.einsum('k,fkij->fij', weights, raw[index])
        # Keep the upper wrap and most of its contact response. The lower
        # cape responds more slowly and with a smaller excursion.
        samples += hem[None, :, None]*(softened*.56 + raw[0]*.44 - raw)
    sewn = obj.vertex_groups['Hard-sewn edge'].index
    fixed = [v.index for v in obj.data.vertices
             if any(g.group == sewn and g.weight > .99 for g in v.groups)]
    samples = (raw[0]+blend[:, None, None]*(samples-raw[0])).astype(np.float32)
    # Anchor to the garment's sewn rest vertices. Blender's baked pin
    # coordinates retain small motion at the seam even on matching poses.
    sewn_rest = bake.coordinates(obj)[fixed]
    samples[:, fixed] = sewn_rest
    print('SEWN FIT', role, len(fixed),
          float(np.linalg.norm(raw[:, fixed]-sewn_rest, axis=-1).max()), flush=True)
    assert np.max(np.abs(samples[0]-samples[-1])) < 2e-6
    return samples


def actor_state():
    scene = bpy.context.scene
    armature = bpy.data.objects['Templar']
    meshes = sorted((obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render
                     and not any(tag in obj.name.lower() for tag in ('cape','cloak','mantle'))),
                    key=lambda obj: obj.name)
    assert len(meshes) == 17
    poses = []
    for t in np.arange(START, END+.01, .5):
        bake.frame(float(t))
        poses.append([np.asarray(armature.matrix_world @ bone.matrix) for bone in armature.pose.bones]
                     + [np.asarray(obj.matrix_world) for obj in meshes])
    return armature.animation_data.action.name, np.asarray(poses)


def verify(source_sha):
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--verify', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert bake.sha(a.source) == source_sha
    baked = json.loads(a.verify.with_name('bake.json').read_text(encoding='utf-8'))
    assert bake.sha(a.verify) == baked['candidate_sha256'] and baked['source_sha256'] == source_sha
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    name, poses = actor_state()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.verify), load_ui=False, use_scripts=False)
    new_name, new_poses = actor_state()
    assert name == new_name and np.array_equal(poses, new_poses)
    assert not any(mod.type in ('CLOTH','COLLISION') and (mod.show_viewport or mod.show_render)
                   for obj in bpy.context.scene.objects for mod in obj.modifiers)
    final = a.verify.with_name('native_cloth.npz')
    native = a.verify.with_name('simulation_cloth.npz')
    assert bake.sha(final) == baked['raw_samples_sha256']
    assert bake.sha(native) == baked['simulation_sha256']
    with np.load(final) as shaped, np.load(native) as raw:
        for item in baked['garments']:
            role = item['role']
            obj = bpy.data.objects[item['display']]
            assert 'Tabard cloth UV' in obj.data.uv_layers
            if role == 'mantle':
                assert 'Mantle emblem UV' in obj.data.uv_layers
            fixed_group = obj.vertex_groups['Hard-sewn edge'].index
            pins = [v.index for v in obj.data.vertices
                    if any(g.group == fixed_group and g.weight > .99 for g in v.groups)]
            assert len(pins) == item['hard_pins']
            sewn_rest = bake.coordinates(obj)[pins]
            assert np.array_equal(shaped[role][:, pins],
                                  np.broadcast_to(sewn_rest, shaped[role][:, pins].shape))
            assert raw[role].shape == shaped[role].shape
            assert np.max(np.abs(shaped[role][0]-shaped[role][-1])) < 2e-6
            last = list(obj.data.shape_keys.key_blocks)[-(END-START+1):]
            for key, sample in zip(last, shaped[role], strict=True):
                values = np.empty_like(sample)
                key.data.foreach_get('co', values.ravel())
                assert np.array_equal(values, sample)
    a.out.mkdir(parents=True, exist_ok=False)
    bake.dump(a.out/'readback.json', dict(source_sha256=source_sha, candidate_sha256=baked['candidate_sha256'],
              checked_body_equipment_poses=len(poses), body_equipment_exact=True, live_physics=False,
              garment_keys_match=True, sewn_points_match_rest=True, cloth_loop_match=True))


if __name__ == '__main__':
    source_sha = SOURCE
    if '--opposite-diagonal' in sys.argv:
        sys.argv.remove('--opposite-diagonal')
        source_sha = DIAGONAL_SOURCE
    if '--verify' in sys.argv:
        verify(source_sha)
    else:
        bake.SOURCE_SHA, bake.START, bake.END = source_sha, START, END
        bake.main(shape=shape, headwind=3)
