"""Read-only native body source before rendering-only masks; no scene saves."""
import bpy,sys,json,numpy as np
from pathlib import Path
P=Path(__file__).parent.parent;sys.path.insert(0,str(P.parents[1]/'tools'));import gear_kit as gk
next(m for m in bpy.data.objects['Lord_R10_Native_Free_Cloak'].modifiers if m.type=='CLOTH').show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();rows=[]
for name in ['R10 active collision Male_Peasant_Body','R10 active collision Varangian_Armour_Torso','R10 active collision Male_Peasant_Arms']:
 ob=bpy.data.objects[name];mods=[dict(name=m.name,type=m.type,enabled=m.show_viewport) for m in ob.modifiers];samples=[]
 for mode in ['current','without_render_masks']:
  if mode!='current':
   for m in ob.modifiers:
    if m.type=='MASK':m.show_viewport=False
   bpy.context.view_layer.update()
  v,t=gk.world_mesh(ob);edges={}
  for tri in t:
   for a,b in zip(tri,np.roll(tri,-1)):
    e=tuple(sorted((int(a),int(b))));edges[e]=edges.get(e,0)+1
  welded=[]
  for quantum in [1e-6,1e-5,.0001]:
   _,inverse=np.unique(np.rint(v/quantum).astype(np.int64),axis=0,return_inverse=True);tt=inverse[t];ee={};degenerate=0
   for face in tt:
    if len(set(face))<3:degenerate+=1;continue
    for a,b in zip(face,np.roll(face,-1)):
     e=tuple(sorted((int(a),int(b))));ee[e]=ee.get(e,0)+1
   welded.append(dict(quantum_m=quantum,vertices=int(inverse.max()+1),boundary_edges=sum(n==1 for n in ee.values()),nonmanifold_edges=sum(n>2 for n in ee.values()),degenerate_triangles=degenerate))
  samples.append(dict(mode=mode,vertices=len(v),triangles=len(t),boundary_edges=sum(n==1 for n in edges.values()),nonmanifold_edges=sum(n>2 for n in edges.values()),geometric_weld_samples=welded))
 rows.append(dict(object=name,modifiers=mods,samples=samples))
Path(sys.argv[-1]).write_text(json.dumps(rows,indent=2));print('## Uncropped body survey',[(r['object'],r['samples']) for r in rows],flush=True)
