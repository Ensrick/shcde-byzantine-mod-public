from pathlib import Path
import sys,json,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff as c,fit_cuff
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r100/Mameluke_R100_Scale_Attentive_Saber_Cuff_Fit.blend')
assert not out.exists()
c.open_source();protected=c.a.snapshot();structure=c.structure(bpy.data.objects[c.a.TORSO])
pose_names=[c.a.ACTOR,c.a.HORSE]
baseline=[]
for f in np.arange(1,145.1,.5):
 c.a.frame(float(f))
 baseline.append({'frame':float(f),'pose':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in pose_names},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [c.a.SWORD,c.a.SHIELD]}})
c.a.frame(1)
delta,original,final=fit_cuff.apply()
body=bpy.data.objects[c.a.TORSO];assert c.structure(body)==structure
protected['meshes'][body.name]=c.a.g.geo(body)
counts=c.a.verify_protected(protected)

def check():
 rows=[]
 for before in baseline:
  c.a.frame(before['frame'])
  pe=max(c.a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),v) for n,v in before['pose'].items())
  ge=max(c.a.err(bpy.data.objects[n].matrix_world,v) for n,v in before['gear'].items())
  assert pe<2e-5 and ge<2e-5,('Protected pose/gear changed',before['frame'],pe,ge)
  row=c.contact();row['pose_error']=pe;row['gear_error']=ge;rows.append(row)
 assert all(r['crossing_pairs']==0 for r in rows),'Actual cuff/hand intersections remain'
 assert c.structure(bpy.data.objects[c.a.TORSO])==structure
 assert np.array_equal(np.array([v.co[:] for v in bpy.data.objects[c.a.TORSO].data.vertices],np.float32),final)
 return rows

checks=check();c.a.frame(1)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out))
digest=c.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check();c.a.verify_protected(protected)
assert c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'source_scene':c.S['scene'],'source_sha256':c.S['scene_sha256'],'source_commit':'b4b6cb8d','operation':{k:v for k,v in delta.items() if k not in ['original_positions','final_positions','coordinate_delta','changed_vertex_ids']},'changed_vertices':len(delta['changed_vertex_ids']),'body_topology_uv_weights_material_indices_preserved':True,'protected_other_data':counts,'actual_checks':checks,'saved_reopened_checks':reopened,'author_review':'pending','installed':False,'coverage':'Complete current attentive saber idle at289 half phases; actual right cuff and actual gloved hand surfaces. No other actions or future sprite/variant authority promotion inferred.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('## Complete cuff fit and saved reopen',len(delta['changed_vertex_ids']),len(checks),len(reopened),flush=True)
