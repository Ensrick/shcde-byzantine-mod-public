"""Actual saved RED/GREEN garment-size audit and fitted native skin coverage."""
from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
result=[]
for label,receipt in [('failed','scene_receipt.json'),('bad_region','corrected_scene_receipt.json'),('corrected','final_scene_receipt.json')]:
 S=json.loads((H/receipt).read_text());assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rows=[]
 for fit in S['fit']:
  o=bpy.data.objects[fit['object']];raw=np.array([v.co[:] for v in o.data.vertices]);v,t=old.bulk_surface.surface(o);v=np.array(v);r=dict(object=o.name,bind_absmax=float(np.max(np.abs(raw))),bind_size_pass=bool(np.max(np.abs(raw))<2.),bounds=[v.min(0).tolist(),v.max(0).tolist()],vertices=len(v),triangles=len(t),finite=bool(np.isfinite(v).all()))
  if label=='corrected':
   valid={g.index for g in o.vertex_groups if g.name in bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones}
   errors=[abs(sum(g.weight for g in q.groups if g.group in valid)-1) for q in o.data.vertices];r['skin_sum_max_error']=max(errors);assert max(errors)<2e-6 and r['bind_size_pass'] and r['finite']
   assert all(np.isfinite(np.array([x.uv[:] for x in l.data])).all() for l in o.data.uv_layers)
   r['uv_finite']=True;r['mask_live']=any(m.type=='MASK' and m.show_render for m in o.modifiers)
   for slot in o.material_slots:
    for n in slot.material.node_tree.nodes:
     if n.type=='TEX_IMAGE' and n.image:assert n.image.packed_file or n.image.packed_files,n.image.name
  rows.append(r)
 if label=='failed':assert not all(r['bind_size_pass'] for r in rows)
 else:assert all(bpy.data.objects[n].hide_render for n in S['hidden'])
 coat=bpy.data.objects['Mameluke_R86_Full_Scale_Coat_Sleeves_Trousers'];part=next(r for r in json.loads((H/'donor_inventory.json').read_text())['objects'] if r['name']=='Torso')['parts'][56]
 arm_groups={g.index for g in coat.vertex_groups if any(k in g.name for k in ['upperarm','lowerarm','hand_'])}
 arm_weight=max(sum(g.weight for g in coat.data.vertices[j].groups if g.group in arm_groups) for j in part['ids'])
 if label=='bad_region':assert arm_weight>.99
 if label=='corrected':assert arm_weight==0
 result.append(dict(hem_component56_arm_weight=arm_weight,kind=label,scene_sha256=S['scene_sha256'],rows=rows))
(H/'size_skin_regression.json').write_text(json.dumps(dict(actual_saved_native_rows=result,red_oversize_reproduced=True,green_scale_uv_weights_packed_maps=True,scope='Fitted full-outfit saved-native size/finite geometry/UV/skin and source-armor visibility. Original pose/geometry/material/action preservation checked separately in corrected_scene_receipt. This is not an all-action intersection or author-approval certificate.'),indent=2));print('## R86b saved-native size RED/GREEN and actual skin/UV coverage passed',flush=True)
