"""Read exact complete Vanguard source and Cataphract; identify outfit parts."""
from pathlib import Path
import bpy,json,sys,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
catrec=json.loads((R/'art/cataphract/review/shield_elbow_r81/scene_receipt.json').read_text(encoding='utf-8'))
cat=R/catrec['scene'];assert c.sha(cat)==catrec['scene_sha256']
approval=json.loads((R/'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json').read_text(encoding='utf-8'))
van=R/approval['approved'][0]['path'];assert c.sha(van)==approval['approved'][0]['sha256']
records=[]
for path in [cat,van]:
 bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];parts=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  if path==cat and not any(s in o.name for s in ['Varangian','Male_Peasant','Torso','Sleeve','Padding']):continue
  if path==van and (o.hide_render or not any(s in o.name for s in ['Scale','Lining','Sleeve','Male_Peasant','Glove','Padded'])):continue
  v,t=gk.world_mesh(o)
  parts.append({'name':o.name,'render':not o.hide_render,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'materials':[m.name if m else None for m in o.data.materials],'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'world':c.matrix(o.matrix_world),'modifiers':[(m.name,m.type,getattr(getattr(m,'object',None),'name',None),getattr(m,'use_deform_preserve_volume',None)) for m in o.modifiers],'evaluated_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()] if len(v) else None,'groups':[g.name for g in o.vertex_groups]})
 records.append({'scene':path.relative_to(R).as_posix(),'sha256':c.sha(path),'rig_world':c.matrix(rig.matrix_world),'bone_rest':{b.name:c.matrix(b.matrix_local) for b in rig.data.bones},'parts':parts})
(H/'source_probe.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
print('## R82 source parts',[(r['scene'],[(p['name'],p['vertices'],p['evaluated_bounds']) for p in r['parts']]) for r in records],flush=True)
