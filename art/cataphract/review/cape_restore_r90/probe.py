from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
r88=json.loads((R/'art/cataphract/review/scale_tone_r88/scene_receipt.json').read_text(encoding='utf-8'))
r77=json.loads((R/'art/cataphract/review/movement_shields_r77/scene_receipt.json').read_text(encoding='utf-8'))
sources={'scale_r88':{'scene':r88['scene'],'sha':r88['scene_sha256'],'frames':[1]},'lamellar_r81':{'scene':'art/cataphract/review/shield_elbow_r81/_work/Cataphract_Shield_Elbow_R81_Static.blend','sha':'0aa9b3c2f1b3a2b1cbab54b05f1875a5512be22b4e6e2ddbd0751c7cd7a8a9c1','frames':[1]},'walk_r77':{'scene':r77['scene'],'sha':r77['scene_sha256'],'frames':[0,1,16]}}
rows={}
for key,ref in sources.items():
 p=R/ref['scene'];assert c.sha(p)==ref['sha'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;frames=[]
 for f in ref['frames']:
  scene.frame_set(f);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
  objects=[]
  for n in ['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch']:
   o=bpy.data.objects[n];v,t=gk.world_mesh(o);ks=o.data.shape_keys
   objects.append({'name':n,'raw_mesh_hash':c.mesh_hash(o),'vertices':len(v),'world_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()],'matrix_world':c.matrix(o.matrix_world),'chest_relative':c.matrix(chest.inverted()@o.matrix_world),'state':c.state(o),'shape_keys':len(ks.key_blocks) if ks else 0,'active_keys':[(k.name,k.value) for k in ks.key_blocks if k.value!=0] if ks else [],'shape_action':ks.animation_data.action.name if ks and ks.animation_data and ks.animation_data.action else None,'vertex_groups':[(g.name,sum(any(w.group==g.index and w.weight>.5 for w in x.groups) for x in o.data.vertices)) for g in o.vertex_groups]})
  frames.append({'frame':f,'chest_world':c.matrix(chest),'objects':objects})
 rows[key]={'scene':ref['scene'],'scene_sha256':ref['sha'],'frames':frames};print('## probed',key,flush=True)
(H/'source_probe.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
