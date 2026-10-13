from pathlib import Path
import sys,json,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c,fit_layers
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r100/Mameluke_R100_Scale_Attentive_Saber_Cuff_Fit.blend')
assert not out.exists()
c.open_source();protected=c.a.snapshot();structures={n:c.structure(bpy.data.objects[n]) for n in c.ARMOR}
modifier_states={n:c.a.g.digest([(m.name,m.type,m.show_render,m.show_viewport,c.a.g.value(getattr(m,'vertex_group',None)),c.a.g.value(getattr(m,'invert_vertex_group',None))) for m in bpy.data.objects[n].modifiers]) for n in c.ARMOR}
baseline=[]
for f in np.arange(1,145.1,.5):
 c.a.frame(float(f));baseline.append({'frame':float(f),'pose':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [c.a.ACTOR,c.a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [c.a.SWORD,c.a.SHIELD]}})
c.a.frame(1);delta,final=fit_layers.apply()
for name in c.ARMOR:
 assert c.structure(bpy.data.objects[name])==structures[name]
 protected['meshes'][name]=c.a.g.geo(bpy.data.objects[name])
counts=c.a.verify_protected(protected)

def check(label):
 rows=[]
 for before in baseline:
  c.a.frame(before['frame'])
  pe=max(c.a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),v) for n,v in before['pose'].items())
  ge=max(c.a.err(bpy.data.objects[n].matrix_world,v) for n,v in before['gear'].items())
  assert pe<2e-5 and ge<2e-5,('Pose/gear must remain unchanged',before['frame'],pe,ge)
  row=c.contact();row['pose_error']=pe;row['gear_error']=ge;rows.append(row)
  if (before['frame']-1)%24==0:print('## actual cuff/hand phase',label,before['frame'],row['crossing_pairs'],flush=True)
 assert all(r['crossing_pairs']==0 for r in rows),'Actual armor/hand intersections remain'
 for name in c.ARMOR:
  ob=bpy.data.objects[name];assert c.structure(ob)==structures[name]
  assert np.array_equal(np.array([v.co[:] for v in ob.data.vertices],np.float32),final[name])
  assert c.a.g.digest([(m.name,m.type,m.show_render,m.show_viewport,c.a.g.value(getattr(m,'vertex_group',None)),c.a.g.value(getattr(m,'invert_vertex_group',None))) for m in ob.modifiers])==modifier_states[name]
  assert 'R100_TEMP_RAW_ID' not in ob.data.attributes
 return rows

checks=check('candidate');c.a.frame(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=c.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('reopened');c.a.verify_protected(protected)
assert c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'source_scene':c.S['scene'],'source_sha256':c.S['scene_sha256'],'source_commit':'b4b6cb8d','endpoint_m':delta['endpoint_m'],'operation':delta['operation'],'changed_vertices':{n:len(p['changed_vertex_ids']) for n,p in delta['parts'].items()},'unchanged_vertices_on_edited_meshes':{n:p['unchanged_vertices'] for n,p in delta['parts'].items()},'topology_uv_weights_material_indices_and_modifiers_preserved':True,'other_original_meshes_unchanged':counts['meshes']-2,'protected_original_data':counts,'actual_checks':checks,'saved_reopened_checks':reopened,'author_review':'pending','installed':False,'coverage':'Complete unchanged R99 attentive saber idle at289 half phases, both actual local right cuffs against the actual gloved hand/finger surface. No other action or future appearance/sprite authority promotion.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('## Complete two-layer cuff fit/reopen',receipt['changed_vertices'],len(checks),len(reopened),flush=True)
