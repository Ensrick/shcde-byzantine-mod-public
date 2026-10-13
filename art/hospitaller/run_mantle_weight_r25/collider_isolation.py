"""First-step collider isolation on the exact clean static fixture."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from static_isolation import SOURCE_SHA, dump, fit, frame, sha, solver_properties


def rna_values(original):
    values = {}
    for prop in original.bl_rna.properties:
        if prop.identifier == 'rna_type' or prop.is_readonly or prop.type == 'COLLECTION':
            continue
        value = getattr(original, prop.identifier)
        if getattr(prop, 'is_array', False):
            value = list(value)
        values[prop.identifier] = value
    return values


def apply_rna(values, target):
    for name, value in values.items():
        setattr(target, name, value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.source) == SOURCE_SHA
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R23 | native mantle']
    original = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=original.point_cache):
        bpy.ops.ptcache.free_bake()
    frame(1)
    obstacles = list(original.collision_settings.collection.objects)
    rig = bpy.data.objects['Templar']
    for item in [rig, obj, *obstacles]:
        if item.animation_data:
            item.animation_data_clear()
        if item.type == 'MESH' and item.data.shape_keys and item.data.shape_keys.animation_data:
            item.data.shape_keys.animation_data_clear()
    bpy.context.view_layer.update()
    rest = np.array([list(vertex.co) for vertex in obj.data.vertices])
    edges = np.array([list(edge.vertices) for edge in obj.data.edges])
    lengths = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
    reference = np.load(args.reference)['mantle'][1]
    settings = rna_values(original.settings)
    effectors = rna_values(original.settings.effector_weights)
    collision = rna_values(original.collision_settings)
    # Blender permits one Cloth modifier per object; each case gets a fresh one.
    obj.modifiers.remove(original)
    collection = bpy.data.collections.new('R25 | diagnostic collider subset')
    bpy.context.scene.collection.children.link(collection)
    rows = []
    for label, subset in [('all', obstacles), ('none', []), *[(item.name, [item]) for item in obstacles]]:
        for item in list(collection.objects):
            collection.objects.unlink(item)
        for item in subset:
            collection.objects.link(item)
        frame(1)
        trial = obj.modifiers.new('R25 | fresh diagnostic cloth', 'CLOTH')
        apply_rna(settings, trial.settings)
        apply_rna(effectors, trial.settings.effector_weights)
        apply_rna(collision, trial.collision_settings)
        trial.settings.effector_weights.wind = 0.
        trial.collision_settings.collection = collection
        trial.point_cache.frame_start, trial.point_cache.frame_end = 1, 2
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 2
        frame(1)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        initial = np.array([list(vertex.co) for vertex in evaluated.data.vertices])
        assert float(np.abs(initial - rest).max()) < 2e-6
        assert solver_properties(evaluated.modifiers[trial.name]) is None
        frame(2)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords = np.array([list(vertex.co) for vertex in evaluated.data.vertices])
        ratios = np.linalg.norm(coords[edges[:, 1]] - coords[edges[:, 0]], axis=1) / lengths
        row = dict(collider=label, maximum_edge_ratio=float(ratios.max()),
            max_displacement=float(np.linalg.norm(coords - rest, axis=1).max()),
            stretched_above_double=int((ratios > 2).sum()),
            solver=solver_properties(evaluated.modifiers[trial.name]))
        if label == 'all':
            row['reference_max_abs_drift'] = float(np.abs(coords - reference).max())
            assert row['reference_max_abs_drift'] < 2e-6, row
        np.savez_compressed(args.out / f'case_{len(rows):02d}.npz', mantle=coords, rest=rest, edges=edges)
        rows.append(row)
        dump(args.out / 'diagnostic.json', dict(source_sha256=SOURCE_SHA,
            reference_sha256=sha(args.reference), helper_sha256=sha(Path(__file__)), rows=rows,
            limits='One simulated static step with fresh native modifier; diagnostic only, not clearance or complete motion. No output scene or promotion.'))
        print('R25 COLLIDER', json.dumps(row), flush=True)
        trial.show_viewport = trial.show_render = False
        obj.modifiers.remove(trial)
    print('R25 COLLIDER COMPLETE', flush=True)


if __name__ == '__main__':
    main()
