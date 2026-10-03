import bpy,sys,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent; R=HERE.parents[3]; OUT=R/'art/cataphract/review/rider_skirt_fit_r11';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
bpy.data.objects['Review_Turntable'].rotation_euler.z=0;bpy.context.view_layer.update()
names=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2'];rec={}
for n in names:
 ob=bpy.data.objects[n];co,tr=gk.world_mesh(ob);used=np.unique(tr);raw=np.array([list(v.co) for v in ob.data.vertices]);arm=next(m for m in ob.modifiers if m.type=='ARMATURE');rig=arm.object
 rec[n]={'raw_bounds':[raw.min(0).tolist(),raw.max(0).tolist()],'world_bounds':[co[used].min(0).tolist(),co[used].max(0).tolist()],
  'verts':len(raw),'evalverts':len(co),'tris':len(tr),'modifiers':[(m.name,m.type) for m in ob.modifiers],'rig':rig.name,
  'materials':[(s.material.name,sum(p.material_index==i for p in ob.data.polygons)) for i,s in enumerate(ob.material_slots)],
  'groups':[(g.name,sum(any(w.group==g.index and w.weight>.05 for w in v.groups) for v in ob.data.vertices)) for g in ob.vertex_groups]}
 np.savez(OUT/(n+'.npz'),raw=raw,co=co,tr=tr,material=np.array([p.material_index for p in ob.data.polygons]))
 rec[n]['bones']={b.name:{'rest_head':list(b.head_local),'rest_tail':list(b.tail_local),'head_world':list(rig.matrix_world@rig.pose.bones[b.name].head),'tail_world':list(rig.matrix_world@rig.pose.bones[b.name].tail)} for b in rig.data.bones if b.name.startswith(('thigh','calf','pelvis','spine'))}
a,b=[bpy.data.objects[n] for n in names];rec['contacts']=len(gk.world_bvh(a).overlap(gk.world_bvh(b)))
(OUT/'probe.json').write_text(json.dumps(rec,indent=2));print('## fit probe',json.dumps(rec),flush=True)
