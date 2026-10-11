from pathlib import Path
import json,bpy,numpy as np
H=Path(__file__).resolve().parent
A=json.loads((H.parent/'design_r88/scene_receipt.json').read_text());S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text())
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
with bpy.data.libraries.load(A['donor_scene'],link=False) as (a,b):b.objects=['Shared_Humanoid_CC0_Rig']
nr=b.objects[0];s.collection.objects.link(nr);bpy.context.view_layer.update()
extra={n:dict(parent=p.parent.name if p.parent else None,head=list(p.head_local),tail=list(p.tail_local),rest=[list(z) for z in p.matrix_local],pose=[list(z) for z in r.pose.bones[n].matrix],basis=[list(z) for z in r.pose.bones[n].matrix_basis],deform=p.use_deform) for n,p in r.data.bones.items() if n not in nr.data.bones}
rows=[]
for o in s.objects:
 if o.type!='MESH' or not any(m.type=='ARMATURE' and m.object==r for m in o.modifiers):continue
 names={o.vertex_groups[q.group].name for v in o.data.vertices for q in v.groups if o.vertex_groups[q.group].name in r.data.bones}
 errors={n:float(np.max(np.abs(np.array(r.data.bones[n].matrix_local)-np.array(nr.data.bones[n].matrix_local)))) if n in nr.data.bones else None for n in names}
 bad={n:v for n,v in errors.items() if v is None or v>=2e-6}
 rows.append(dict(object=o.name,visible=not o.hide_render,bad=bad,extra_weighted={n:sorted({q.weight for v in o.data.vertices for q in v.groups if o.vertex_groups[q.group].name==n}) for n in names if n not in nr.data.bones}))
(H/'bind_probe.json').write_text(json.dumps(dict(extra_bones=extra,objects=rows),indent=2))
print('## R92 additional skin controls',json.dumps(extra),flush=True)
print('## R92 affected actual meshes',json.dumps([x for x in rows if x['bad']]),flush=True)
