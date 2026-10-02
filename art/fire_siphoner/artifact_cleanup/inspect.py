"""Identify visible stray components at the idle waist without changing the scene."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;ART=HERE.parent.parent
sys.path[:0]=[str(ART/'tools')]
import anim_cookbook as ac,gear_kit as gk
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];prop=bpy.data.objects['Sol_Hand_Siphon']
ac.play(rig,bpy.data.actions['FS_Relaxed_Idle_R1']);ac.play(prop,bpy.data.actions['FS_Relaxed_Idle_R1_Prop']);bpy.context.scene.frame_set(1)
rows=[]
for obj in bpy.data.objects:
 if obj.type!='MESH' or obj.hide_render:continue
 vs,ts=gk.world_mesh(obj)
 if not len(vs):continue
 lo=vs.min(axis=0);hi=vs.max(axis=0)
 parent=list(range(len(vs)))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for tri in ts:
  a,b,c=(int(i) for i in tri);a=root(a)
  for i in (b,c):r=root(i);parent[r]=a
 groups={}
 for i in range(len(vs)):groups.setdefault(root(i),[]).append(i)
 candidates=[]
 for ids in groups.values():
  xyz=vs[ids];clo=xyz.min(axis=0);chi=xyz.max(axis=0);cen=xyz.mean(axis=0)
  if .7<cen[2]<1.1 and max(chi-clo)<.12:
   candidates.append({'n':len(ids),'center':cen.tolist(),'min':clo.tolist(),'max':chi.tolist(),'evaluated_vertex_ids':ids})
 row={'object':obj.name,'vertices':len(vs),'components':len(groups),'min':lo.tolist(),'max':hi.tolist(),'parent':obj.parent.name if obj.parent else None,'bone':obj.parent_bone,'modifiers':[(m.name,m.type) for m in obj.modifiers],'waist_components':candidates}
 rows.append(row)
 print('OBJECT',obj.name,len(vs),'BOUNDS',list(lo),list(hi),'WAIST',len(candidates),flush=True)
(HERE/'inspection.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('INSPECTION SAVED',flush=True)
