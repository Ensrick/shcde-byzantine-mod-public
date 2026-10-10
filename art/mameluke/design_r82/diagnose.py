from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources=[]
for tag,path,digest,offset in [('cloth',I['cloth_source'],I['cloth_sha256'],0),('target',I['source_scene'],I['source_sha256'],1)]:
 assert sha(path)==digest
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;horse=bpy.data.objects['AnimalArmature'];body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];rows=[]
 for phase in range(33):
  s.frame_set(phase+offset);bpy.context.view_layer.update();v,t=a.old.bulk_surface.surface(body)
  rows.append(dict(vertices=np.array(v),horse_world=np.array(horse.matrix_world),body_world=np.array(body.matrix_world),bones={b.name:np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones}))
 sources.append(rows)
 if tag=='cloth':
  info=[]
  for n in ['R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges']:
   ob=bpy.data.objects[n];info.append(dict(name=n,world=[list(x) for x in ob.matrix_world],parent=ob.parent.name if ob.parent else None,materials=[x.material.name for x in ob.material_slots],modifiers=[dict(name=m.name,type=m.type) for m in ob.modifiers],verts=len(ob.data.vertices)))
  (H/'cloth_inventory.json').write_text(json.dumps(info,indent=2))
report=[]
for phase,(r,q) in enumerate(zip(*sources)):
 d=q['vertices']-r['vertices'];mean=d.mean(0);res=d-mean
 report.append(dict(phase=phase,max_component_m=float(abs(d).max()),delta_min=d.min(0).tolist(),delta_max=d.max(0).tolist(),mean=mean.tolist(),nontranslation_error=float(abs(res).max()),horse_world_error=float(abs(q['horse_world']-r['horse_world']).max()),body_world_error=float(abs(q['body_world']-r['body_world']).max()),bone_errors={n:float(abs(q['bones'][n]-r['bones'][n]).max()) for n in q['bones'] if abs(q['bones'][n]-r['bones'][n]).max()>1e-6}))
np.savez_compressed(O/'horse_comparison.npz',reference=np.array([r['vertices'] for r in sources[0]]),target=np.array([r['vertices'] for r in sources[1]]))
(H/'horse_diagnosis.json').write_text(json.dumps(report,indent=2));print('## horse correspondence',json.dumps(report[0]),flush=True)
