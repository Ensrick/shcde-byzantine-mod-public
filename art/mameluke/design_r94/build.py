"""Stage the inherited ten finish/trim sets on the accepted R93 anatomy."""
from pathlib import Path
import sys, json, bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'design_r93'), str(HERE.parent/'design_r89')]
import fit, preservation, palettes

source = json.loads((HERE.parent/'design_r93/scene_receipt.json').read_text())
assert fit.g.sha(source['scene']) == source['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=source['scene'])
scene = bpy.context.scene
scene.frame_set(1)
bpy.context.view_layer.update()
before = preservation.snapshot()
registry = json.loads(scene['Mameluke_R89_registry'])
assert registry == source['registry'] and len(registry) == 10
default = scene['Mameluke_R89_appearance']
assert default == palettes.DEFAULT


def verify_set(key):
    palettes.apply(registry, key)
    expected = json.loads(json.dumps(before))
    all_slots = []
    for row in registry[key]['bindings']:
        obj = bpy.data.objects[row['object']]
        slot = obj.material_slots[row['slot']]
        assert slot.material and slot.link == 'OBJECT' and slot.material.name == row['material']
        assert slot.material.use_nodes
        assert any(n.type == 'BSDF_PRINCIPLED' for n in slot.material.node_tree.nodes)
        assert any(n.type == 'OUTPUT_MATERIAL' for n in slot.material.node_tree.nodes)
        # The inherited state helper records mesh slots only; verify curve slots
        # explicitly as well rather than treating an empty list as coverage.
        if obj.type == 'MESH':
            expected['states'][obj.name]['materials'][row['slot']] = ['OBJECT', row['material']]
        all_slots.append(dict(object=obj.name, type=obj.type, slot=row['slot'], material=slot.material.name))
    assert preservation.snapshot() == expected, ('Palette changed protected data', key)
    for name, signature in registry[key]['material_signatures'].items():
        assert fit.g.material(bpy.data.materials[name]) == signature, ('Stored palette shader drift', key, name)
    return all_slots


bindings_before = {key: verify_set(key) for key in registry}
palettes.apply(registry, default)
assert preservation.snapshot() == before
scene['Mameluke_R94_scope'] = 'Static ten-set scale outfit color/trim review on accepted R93 anatomy. Motion and integration remain open.'
scene['Mameluke_R94_source_sha256'] = source['scene_sha256']
scene['Mameluke_R94_default'] = default
output = Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r94')
output.mkdir(parents=True, exist_ok=True)
destination = output/'Mameluke_R94_Corrected_Scale_Finishes_And_Trims.blend'
assert not destination.exists()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)
bpy.ops.wm.open_mainfile(filepath=str(destination))
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
assert preservation.snapshot() == before
bindings_after = {key: verify_set(key) for key in registry}
assert bindings_before == bindings_after
palettes.apply(registry, default)
assert preservation.snapshot() == before
assert fit.g.sha(source['scene']) == source['scene_sha256']
receipt = dict(scene=str(destination), scene_sha256=fit.g.sha(destination),
    source_scene=source['scene'], source_sha256=source['scene_sha256'],
    source_commit='88d87eb1', default=default, registry=registry,
    effective_slots_checked=bindings_after,
    preserved=dict(meshes=len(before['geometry']), object_states=len(before['states']),
                   rest_rigs=len(before['rest']), actions=len(before['actions']),
                   material_graphs=len(before['materials']), packed_images=len(before['packed_images']),
                   head_geometry_normals_pose=True, all_geometry_uvs_weights_poses_attachments=True),
    saved_and_reopened=True, inherited_library_no_new_recolor_graphs=True,
    author_review='pending', motion_validation='not performed', installed=False)
(HERE/'scene_receipt.json').write_text(json.dumps(receipt, indent=2))
print('## R94 saved/reopened; ten sets, all protected source data exact', flush=True)
