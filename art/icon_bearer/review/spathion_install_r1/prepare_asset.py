"""Bake the approved equipped R3's rigid pieces into the retained prop-local frames.

Headless Blender --python prepare_asset.py -- --source APPROVED_R3.blend.
No source scene is saved; only two independent mesh datablocks are written.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
APPROVED_SHA = 'fe55a37b749c3b716c58f981bceaa99165f54244251cfe3bf55419b8e4e9b425'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert hashlib.sha256(args.source.read_bytes()).hexdigest() == APPROVED_SHA
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    bpy.context.scene.frame_set(265)
    deps = bpy.context.evaluated_depsgraph_get()
    groups = {
        'IB_Approved_R3_Sword': ('IB_Spathion', [o for o in bpy.data.objects
            if o.type == 'MESH' and o.name.startswith('Drawn_') and not o.hide_render]),
        'IB_Approved_R3_Scabbard': ('IB_Scabbard', [bpy.data.objects[n] for n in (
            'Sheathed_Brass_chape', 'Sheathed_Leather_over_wood_core',
            'Sheathed_Lower_brass_suspension_band', 'Sheathed_Lower_suspension_ring',
            'Sheathed_Upper_brass_suspension_band', 'Sheathed_Upper_leather_hanger',
            'Sheathed_Upper_suspension_ring', 'IB_R2_Belt_Suspension_Bridge')]),
    }
    meshes, records = [], {}
    for mesh_name, (parent_name, parts) in groups.items():
        assert len(parts) >= 8, (mesh_name, len(parts))
        copies = []
        reference = bpy.data.objects[parent_name].matrix_world.inverted()
        for part in parts:
            evaluated = part.evaluated_get(deps)
            mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=deps)
            mesh.transform(reference @ evaluated.matrix_world)
            obj = bpy.data.objects.new('Export_' + part.name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.matrix_world = Matrix.Identity(4)
            copies.append(obj)
        bpy.ops.object.select_all(action='DESELECT')
        for obj in copies:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = copies[0]
        bpy.ops.object.join()
        mesh = copies[0].data
        mesh.name = mesh_name
        assert not any(m and m.get('team_colour') for m in mesh.materials)
        records[mesh_name] = dict(parts=[p.name for p in parts], vertices=len(mesh.vertices),
                                  polygons=len(mesh.polygons), materials=[m.name for m in mesh.materials],
                                  local_frame=parent_name, custom_normals=mesh.has_custom_normals)
        meshes.append(mesh)
    asset = HERE / 'approved_r3_prop_meshes.blend'
    bpy.data.libraries.write(str(asset), set(meshes), fake_user=True, compress=True)
    record = dict(schema='icon-bearer-approved-props/1', approval='art/icon_bearer/review/spathion_fit_r1/APPROVAL.json',
                  source_sha256=APPROVED_SHA, frame=265, asset=asset.relative_to(REPO).as_posix(),
                  sha256=hashlib.sha256(asset.read_bytes()).hexdigest(), meshes=records,
                  method='Evaluated approved pieces joined in original prop local frames; no pose or action edits.')
    (HERE / 'asset.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print('APPROVED ASSET:', record['sha256'], records, flush=True)

if __name__ == '__main__':
    main()
