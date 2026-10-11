"""Saved native candidate; exact protection except derived palette slots and shield mount."""
from pathlib import Path
import bpy, json, sys
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,preservation,palettes,model
S=json.loads((H.parent/'design_r94/scene_receipt.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
before=preservation.snapshot()
registry,material=model.rebuild_sets(S)
shield=model.fix_shield()
palettes.apply(registry,S['default'])
expected=json.loads(json.dumps(before))
for row in registry[S['default']]['bindings']:
    if row['object'] in expected['states'] and bpy.data.objects[row['object']].type=='MESH':
        expected['states'][row['object']]['materials'][row['slot']]=['OBJECT',row['material']]
expected['states'][model.SHIELD]['basis']=[list(x) for x in bpy.data.objects[model.SHIELD].matrix_basis]


def verify():
    after=preservation.snapshot()
    assert set(before['materials']).issubset(after['materials'])
    for name,value in before['materials'].items():assert after['materials'][name]==value,('Old shader altered',name)
    assert len(after['materials'])==len(before['materials'])+50
    after['materials']=before['materials']
    assert after==expected, 'Unscoped anatomy/geometry/rig/action/attachment/texture change'
    return True


verify()
scene=bpy.context.scene
scene['Mameluke_R95_registry']=json.dumps(registry)
scene['Mameluke_R95_source_sha256']=S['scene_sha256']
scene['Mameluke_R95_scope']='Static armor color selection and shield attitude correction; accepted R93 head/neck unchanged.'
output=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r95');output.mkdir(parents=True,exist_ok=True)
dest=output/'Mameluke_R95_Scale_Color_Coverage_Shield_Attitude.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();verify()
assert fit.g.sha(S['scene'])==S['scene_sha256']
receipt=dict(scene=str(dest),scene_sha256=fit.g.sha(dest),source_scene=S['scene'],source_sha256=S['scene_sha256'],
    default=S['default'],registry=registry,material_correction=material,shield_correction=shield,
    preserved=S['preserved'],all_protected_mesh_rig_pose_action_original_shader_texture_signatures_exact=True,
    saved_and_reopened=True,author_review='pending',installed=False)
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2))
print('## R95 new material selection and original shield attitude saved/reopened; protected data exact',flush=True)
