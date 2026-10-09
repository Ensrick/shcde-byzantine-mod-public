"""Bake the independent own-kit physics onto original rigid props."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;B=json.loads((H/'body_receipt.json').read_text());P=json.loads((H/'props_recipe.json').read_text());I=json.loads((H/'intake.json').read_text());O=Path(B['scene']).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(B['scene'])==B['sha256'] and sha(P['raw'])==P['raw_sha256']
assert not json.loads((H/'body_saved_checks.json').read_text())['failed_samples']
assert json.loads((H/'body_saved_checks.json').read_text())['scene_sha256']==B['sha256']
bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();raw=np.load(P['raw'])
shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28'];handle=bpy.data.objects['Mameluke_Original_Round_VikingShieldHandle_R16'];sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
first={o.name:o.matrix_world.copy() for o in [shield,handle,sabre]}
carrier=bpy.data.objects.new('Mameluke_R70_Released_Shield_Carrier',None);s.collection.objects.link(carrier);carrier.rotation_mode='QUATERNION'
for o in [shield,handle]:o.animation_data_clear();o.parent=carrier;o.parent_type='OBJECT';o.parent_bone='';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=first[o.name]
sabre.animation_data_clear();sabre.parent=None;sabre.rotation_mode='QUATERNION'
previous={};held=193
for f in range(1,234):
    j=min(f,held)-1
    for key,o in [('shield',carrier),('sabre',sabre)]:
        m=Matrix(raw[key][j])@Matrix.Translation(-Vector(raw[key+'_center']))
        o.matrix_world=m if key=='shield' else m@first[sabre.name]
        if key in previous and o.rotation_quaternion.dot(previous[key])<0:o.rotation_quaternion.negate()
        previous[key]=o.rotation_quaternion.copy()
        for prop in ['location','rotation_quaternion','scale']:o.keyframe_insert(prop,frame=f)
for o in [carrier,sabre]:
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
# Extend the last actual cloth pose rather than letting the terminal one-hot
# shape key fade back to its standing basis after the original source end.
for name in B['allowed_mesh_changes']:
    o=bpy.data.objects[name];k=o.data.shape_keys.key_blocks['Fall_193']
    for f in [193,194,233]:k.value=1;k.keyframe_insert('value',frame=f)
    for fc in o.data.shape_keys.animation_data.action.fcurves:
        for key in fc.keyframe_points:key.interpolation='LINEAR'
assert sha(I['donor']['path'])==I['donor']['sha256']
with bpy.data.libraries.load(I['donor']['path'],link=False) as (src,dst):
    assert 'R68_Donor_Ground_Blood' in src.objects;dst.objects=['R68_Donor_Ground_Blood']
blood=dst.objects[0];s.collection.objects.link(blood);blood.name='Mameluke_R70_Death_Ground_Blood'
s.frame_start=1;s.frame_end=233;s.render.fps=40;s.frame_set(1);bpy.context.view_layer.update()
out=O/'Mameluke_R70_Ordinary_Death_Sabre_Complete_Kit_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(out),'sha256':sha(out),'body_scene_sha256':B['sha256'],'props_raw_sha256':P['raw_sha256'],
    'source_approval':I['source_approval'],'frames':[1,233],'fps':40,'loadout':'sabre and Seljuk shield; lance hidden','release':15,
    'physics_pose_held_from':193,'final_corpse_hold_seconds':1,'blood_source':'Original approved Cataphract R72 rider pool, appended unchanged',
    'status':'PROPOSED; actual saved complete action contact/geometry/visual checks required','installed':False},indent=2),encoding='utf-8')
print('## saved own-kit native death candidate',out,flush=True)
