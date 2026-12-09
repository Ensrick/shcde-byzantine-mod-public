"""Extract the approved run's native garment pattern, not its animation."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    with a.source.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    assert digest == '71539a506f7b3e8b2fcb89715976cd24ddf63d3a58099e244c4d22723f765a3e'
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    live = {bpy.data.objects['Templar'], *[bpy.data.objects['R26 | native '+r] for r in ('mantle', 'cloak')]}
    for obj in list(bpy.context.scene.objects):
        if obj not in live and obj.type == 'MESH':
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    bpy.context.scene.frame_set(1)
    rig = bpy.data.objects['Templar']
    chest = rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix
    result = dict(source=str(a.source), sha256=digest, chest=[list(row) for row in chest], garments={})
    for role in ('mantle', 'cloak'):
        obj = bpy.data.objects['R26 | native ' + role]
        cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
        vertices = obj.data.vertices
        keys = obj.data.shape_keys
        if keys:
            assert len(keys.key_blocks) == 2
            vertices = keys.key_blocks[1].data
        pin = obj.vertex_groups[cloth.settings.vertex_group_mass].index
        group = {str(v.index): g.weight for v in obj.data.vertices for g in v.groups if g.group == pin}
        settings = {key: getattr(cloth.settings, key) for key in
                    ('quality', 'mass', 'pin_stiffness', 'tension_stiffness', 'compression_stiffness',
                     'shear_stiffness', 'bending_stiffness', 'air_damping', 'goal_friction',
                     'tension_damping', 'compression_damping', 'shear_damping', 'bending_damping')}
        result['garments'][role] = dict(
            source_object=obj.name, vertices=[list(obj.matrix_world @ v.co) for v in vertices],
            faces=[list(p.vertices) for p in obj.data.polygons],
            uv=[list(d.uv) for d in obj.data.uv_layers.active.data],
            materials=[m.name for m in obj.data.materials], pin=group, settings=settings,
            solidify=[dict(thickness=m.thickness, offset=m.offset) for m in obj.modifiers if m.type == 'SOLIDIFY'],
            native_distance=cloth.collision_settings.distance_min,
            self_distance=cloth.collision_settings.self_distance_min)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('NATIVE PATTERN EXTRACTED', {r: len(v['vertices']) for r, v in result['garments'].items()}, flush=True)


if __name__ == '__main__':
    main()
