"""Transfer only the source-matched approved wrist visibility and cuff geometry."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
assert n.read(H/'right_source_compatibility.json')['scoped_transfer_compatible']
ref=n.read(H/'source_inventory.json');patch=n.read(W/'reference_patch.json')
rare='--' in sys.argv and sys.argv[-1]=='rare';prefix='rare_' if rare else ''
source=n.read(H.parent/'rider_rest_r110'/(prefix+'scene_receipt.json'))
assert n.sha(R/source['scene'])==source['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/source['scene']))
s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();n.retain();before=n.protected()
hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];group=hand.vertex_groups[patch['mask_group']]
hand_raw=np.array([v.co[:] for v in hand.data.vertices]);changed=[]
for i in patch['restored_mask_vertices']:
    weight=next((g.weight for g in hand.data.vertices[i].groups if g.group==group.index),0)
    assert abs(weight-patch['old_mask_weights'][str(i)])<1e-6
    group.add([i],1,'REPLACE');changed.append(i)
parts={}
for donor,name in ref['mapping'].items():
    o=bpy.data.objects[name];p=patch['parts'][donor];ids=np.array(p['changed_vertex_ids'])
    raw=np.array([v.co[:] for v in o.data.vertices],np.float32)
    assert np.array_equal(raw[ids],np.array(p['original_positions'],np.float32))
    for i,co in zip(ids,p['final_positions']):o.data.vertices[int(i)].co=co
    o.data.update();actual=np.array([v.co[:] for v in o.data.vertices],np.float32)
    fixed=np.setdiff1d(np.arange(len(raw)),ids)
    assert np.array_equal(actual[fixed],raw[fixed]);assert np.array_equal(actual[ids],np.array(p['final_positions'],np.float32))
    parts[name]={'changed_vertices':ids.tolist(),'untouched_vertices':len(fixed)}
assert np.array_equal(hand_raw,np.array([v.co[:] for v in hand.data.vertices]))
bpy.context.view_layer.update();after=n.protected();allowed=set(parts)|{hand.name}
for key,items in before.items():
    assert all(after[key].get(name)==value for name,value in items.items() if key!='meshes' or name not in allowed),key
(W/(prefix+'protected_before.json')).write_text(json.dumps(before,indent=2)+'\n',encoding='utf8')
bpy.context.preferences.filepaths.save_version=0;s.frame_set(0);bpy.context.view_layer.update()
dest=W/('Cataphract_Rare_Rest_Fitted_Wrist_R111A.blend' if rare else 'Cataphract_Rest_Fitted_Wrist_R111A.blend');assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(H/(prefix+'scene_receipt.json')).write_text(json.dumps({'source':source['scene'],'source_sha256':source['scene_sha256'],
    'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'source_match':'right_source_compatibility.json',
    'approved_reference_sha256':ref['reference_approved_scene_sha256'],'reference_patch_sha256':ref['reference_patch_sha256'],
    'operation':'Restore80 original right wrist visibility entries and transfer the source-matched approved134/190 existing cuff coordinate fits. No new mesh, rig, deform weight or fist/pose/grip/material/cache changes.',
    'parts':parts,'hand_visibility_group':group.name,'restored_mask_vertices':changed,
    'original_other_meshes_materials_images_actions_and_rest_bind_retained':True,
    'status':'PROPOSED; actual native wrist-fit visual proof and complete saved-action checks required. No export/install/acceptance.'},indent=2)+'\n',encoding='utf8')
print('## R111 saved native wrist fitting',prefix or 'gentle',len(changed),{k:len(v['changed_vertices']) for k,v in parts.items()},flush=True)
