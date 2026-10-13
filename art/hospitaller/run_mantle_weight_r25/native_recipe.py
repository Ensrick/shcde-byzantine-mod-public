"""Compare actual pre-bake E and R25 inputs; exactly one mass field may differ."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, frame, sha


def properties(value):
    result = {}
    for prop in value.bl_rna.properties:
        name = prop.identifier
        if name == 'rna_type' or prop.is_readonly or prop.type == 'COLLECTION':
            continue
        item = getattr(value, name)
        if prop.type == 'POINTER':
            item = item.name if item else None
        elif getattr(prop, 'is_array', False):
            item = list(item)
        result[name] = item
    return result


def mesh(obj):
    coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get('co', coords)
    uv = {}
    for layer in obj.data.uv_layers:
        values = np.empty(len(layer.data) * 2, dtype=np.float32)
        layer.data.foreach_get('uv', values)
        uv[layer.name] = hashlib.sha256(values.tobytes()).hexdigest()
    return dict(coordinates=hashlib.sha256(coords.tobytes()).hexdigest(),
                topology=[list(face.vertices) for face in obj.data.polygons],
                groups=[group.name for group in obj.vertex_groups],
                weights=[[(group.group, group.weight) for group in vertex.groups] for vertex in obj.data.vertices],
                uv=uv, materials=[mat.name for mat in obj.data.materials],
                matrix=[list(row) for row in obj.matrix_world])


def snapshot(source):
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    frame(1)
    obj = bpy.data.objects['R23 | native mantle']
    cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    assert cloth.show_viewport and cloth.show_render and not cloth.point_cache.is_baked
    collection = cloth.collision_settings.collection
    wind = cloth.settings.effector_weights.collection
    assert collection and wind
    return dict(settings=properties(cloth.settings), collision=properties(cloth.collision_settings),
                effectors=properties(cloth.settings.effector_weights), seed=mesh(obj),
                gravity=list(bpy.context.scene.gravity), cache=[cloth.point_cache.frame_start, cloth.point_cache.frame_end],
                colliders={item.name:dict(mesh=mesh(item), collision=properties(item.collision),
                           modifiers=[dict(type=mod.type, viewport=mod.show_viewport, render=mod.show_render)
                                      for mod in item.modifiers]) for item in collection.objects},
                wind={item.name:dict(field=properties(item.field), matrix=[list(row) for row in item.matrix_world])
                      for item in wind.objects})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.before) == '8d4875719bd726c8647e0e377fd0ae0d7878a2903f3ed024e7b35531b2342d16'
    original, candidate = [snapshot(source) for source in (args.before, args.after)]
    masses = [value['settings'].pop('mass') for value in (original, candidate)]
    report = dict(before_sha256=sha(args.before), after_sha256=sha(args.after),
                  before_mass=masses[0], after_mass=masses[1],
                  mass_multiplier=masses[1] / masses[0],
                  changed_categories=[name for name in original if original[name] != candidate[name]],
                  exact_nonmass_recipe_equal=original == candidate,
                  scope='Actual E versus R25 native-stage RNA, raw mesh/UV/material/groups, collider geometry/settings, wind and gravity; protected animation separately audited.')
    dump(args.out, report)
    assert report['exact_nonmass_recipe_equal'], report['changed_categories']
    assert abs(report['mass_multiplier'] - 2) < 1e-6
    print('R25 EXACT NATIVE RECIPE VERIFIED', masses, flush=True)


if __name__ == '__main__':
    main()
