from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
A=json.loads((H.parent/'design_r88/scene_receipt.json').read_text());B=json.loads((H.parent/'design_r90/scene_receipt.json').read_text());sources={'lamellar':(A['source_scene'],A['source_sha256']),'scale':(B['source_scene'],B['source_sha256'])}
out={}
for key,(path,sha) in sources.items():
 assert g.sha(path)==sha;bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 names=['CC0_Head_Only','Male_Peasant_Body','Male_Peasant_Arms','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Mameluke_R88_Cataphract_R83_Full_Original_Torso']
 rows={}
 for n in names:
  o=bpy.data.objects.get(n)
  if not o:continue
  vv,tt=old.gk.world_mesh(o);rows[n]=dict(visible=not o.hide_render,coordinates=[list(v.co) for v in o.data.vertices],world_mesh=vv.tolist(),bounds=[vv.min(axis=0).tolist(),vv.max(axis=0).tolist()],world_matrix=[list(r) for r in o.matrix_world],geometry=g.geo(o),groups=[q.name for q in o.vertex_groups],weights=[{o.vertex_groups[q.group].name:q.weight for q in v.groups} for v in o.data.vertices])
 bones={n:dict(bind_head=list(rig.data.bones[n].head_local),bind_tail=list(rig.data.bones[n].tail_local),world_head=list(rig.matrix_world@rig.pose.bones[n].head),world_tail=list(rig.matrix_world@rig.pose.bones[n].tail)) for n in ['spine_03','neck_01','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r'] if n in rig.pose.bones}
 out[key]=dict(scene=path,sha256=sha,objects=rows,bones=bones,rig_hash=old.c.rig_hash(rig),rig_world=[list(r) for r in rig.matrix_world])
 print('## R91 actual anchors',key,json.dumps(dict(bones=bones,objects={n:dict(visible=r['visible'],bounds=r['bounds']) for n,r in rows.items()})),flush=True)
(H/'anatomy.json').write_text(json.dumps(out,indent=2))
assert out['lamellar']['objects']['CC0_Head_Only']['geometry']==out['scale']['objects']['CC0_Head_Only']['geometry']
assert out['lamellar']['objects']['CC0_Head_Only']['world_matrix']==out['scale']['objects']['CC0_Head_Only']['world_matrix']
assert out['lamellar']['rig_hash']==out['scale']['rig_hash'] and out['lamellar']['rig_world']==out['scale']['rig_world']
print('## Head position/mesh and whole rig pose/world unchanged from pre-full-scale Mameluke',flush=True)
