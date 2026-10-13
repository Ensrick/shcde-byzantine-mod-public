"""Freeze the real-wrist fit, compare actual source motion, save and reopen."""
from pathlib import Path
import sys,json,hashlib,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_real_wrist as f
c=f.c
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r101/Mameluke_R101_Scale_Attentive_Saber_Fitted_Wrist.blend');assert not out.exists()
clearance=json.loads((H/'clearance_trials.json').read_text(encoding='utf-8'))['chosen_clearance_m'];assert clearance==.004
c.open_source();protected=c.a.snapshot();structures={n:c.structure(bpy.data.objects[n]) for n in c.ARMOR}

def hand_integrity():
 o=bpy.data.objects[c.common.HAND];mask=next(m for m in o.modifiers if m.type=='MASK');names={g.index:g.name for g in o.vertex_groups}
 return c.a.g.digest({'coordinates':[v.co[:] for v in o.data.vertices],'edges':[e.vertices[:] for e in o.data.edges],'polygons':[(p.vertices[:],p.material_index,p.use_smooth) for p in o.data.polygons],'UV':{l.name:[q.uv[:] for q in l.data] for l in o.data.uv_layers},'groups':[g.name for g in o.vertex_groups],'deform_weights':[(v.index,[(names[q.group],q.weight) for q in v.groups if names[q.group]!=mask.vertex_group]) for v in o.data.vertices],'modifiers':[(m.name,m.type,m.show_render,m.show_viewport,getattr(getattr(m,'object',None),'name',None),getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None)) for m in o.modifiers]})

hand_hash=hand_integrity();baseline=[];hand=bpy.data.objects[c.common.HAND];mask=next(m for m in hand.modifiers if m.type=='MASK')
mask.show_viewport=False;bpy.context.view_layer.update()
for phase in np.arange(1,145.1,.5):
 c.a.frame(float(phase));baseline.append({'frame':float(phase),'pose':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [c.a.ACTOR,c.a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [c.a.SWORD,c.a.SHIELD]},'unmasked_source_hand':c.a.surface(hand)})
mask.show_viewport=True;c.a.frame(1);assert hand_integrity()==hand_hash
delta,original,final=f.apply(clearance);assert hand_integrity()==hand_hash
for name in c.ARMOR:assert c.structure(bpy.data.objects[name])==structures[name]
for name in c.ARMOR+[c.common.HAND]:protected['meshes'][name]=c.a.g.geo(bpy.data.objects[name])
counts=c.a.verify_protected(protected)

def check(label):
 rows=[];hand=bpy.data.objects[c.common.HAND]
 attribute=hand.data.attributes.new('R101_VERIFY_RAW_ID','INT','POINT');attribute.data.foreach_set('value',np.arange(len(hand.data.vertices),dtype=np.int32));hand.data.update()
 for before in baseline:
  c.a.frame(before['frame']);pose_error=max(c.a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),v) for n,v in before['pose'].items());gear_error=max(c.a.err(bpy.data.objects[n].matrix_world,v) for n,v in before['gear'].items())
  assert pose_error<2e-5 and gear_error<2e-5
  e=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();raw=np.empty(len(m.vertices),np.int32);m.attributes['R101_VERIFY_RAW_ID'].data.foreach_get('value',raw);world=np.array([list(e.matrix_world@v.co) for v in m.vertices]);hand_error=c.a.err(world,before['unmasked_source_hand'][raw]);e.to_mesh_clear();assert hand_error<2e-5
  row=c.contact();assert row['crossing_pairs']==0,('Cuff crosses actual intact hand',label,row)
  row.update(pose_error=pose_error,gear_error=gear_error,hand_surface_error=hand_error);rows.append(row)
  if (before['frame']-1)%24==0:print('## Complete source/candidate wrist check',label,before['frame'],flush=True)
 hand.data.attributes.remove(attribute);hand.data.update();bpy.context.view_layer.update()
 assert hand_integrity()==hand_hash
 for name in c.ARMOR:
  ob=bpy.data.objects[name];assert c.structure(ob)==structures[name] and np.array_equal(np.array([v.co[:] for v in ob.data.vertices],np.float32),final[name])
 return rows

checks=check('candidate');c.a.frame(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=c.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('saved/reopened');c.a.verify_protected(protected);assert c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'source_scene':c.S['scene'],'source_sha256':c.S['scene_sha256'],'operation':delta['operation'],'outer_clearance_m':clearance,'source_hand_integrity_sha256':hand_hash,'protected_hand_coordinates_topology_UV_deform_weights_modifiers':True,'hand_visibility_group_only_changed':delta['mask_group'],'restored_mask_vertices':len(delta['restored_mask_vertices']),'changed_cuff_vertices':{n:len(p['changed_vertex_ids']) for n,p in delta['parts'].items()},'original_protected_data':counts,'other_original_meshes_unchanged':counts['meshes']-3,'source_vs_candidate_checks':checks,'saved_reopened_checks':reopened,'coverage':'Complete original 3.6 second attentive saber idle; 289 half-frame phases compared with actual immutable source poses, gear and native hand surface, then repeated on saved/reopened scene. Two actual cuff layers against right glove/hand surface. Native visual review separate; no other action or future variant coverage inferred.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## Saved/reopened fitted wrist',receipt['changed_cuff_vertices'],receipt['restored_mask_vertices'],len(checks),len(reopened),flush=True)
