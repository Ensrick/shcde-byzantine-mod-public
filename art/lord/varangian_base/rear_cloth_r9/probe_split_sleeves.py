"""Read-only actual source-weight split for rigid convex sleeve supports."""
import bpy,sys,json,numpy as np,bmesh
from pathlib import Path
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools')]
import gear_kit as gk
from closed_surface_clearance_r8h import ClosedSurfaceClearance
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
source=Path(bpy.data.filepath);manifest=json.loads((source.parent/'arm_support_manifest.json').read_text())
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R10_Native_Free_Cloak']
next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
group=cape.vertex_groups[0];pins=[v.index for v in cape.data.vertices if any(q.group==group.index and q.weight>.99 for q in v.groups)]
sc.frame_set(120);bpy.context.view_layer.update();parts={}
for entry in manifest:
 for name,ids in entry['selected'].items():
  ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();names={g.index:g.name for g in ob.vertex_groups}
  for i in ids:
   weights=[(q.weight,names[q.group]) for q in me.vertices[i].groups if names[q.group] in rig.pose.bones]
   bone=max(weights)[1];parts.setdefault(bone,{}).setdefault(name,set()).add(i)
  ev.to_mesh_clear()
parts={bone:{name:sorted(ids) for name,ids in selections.items()} for bone,selections in parts.items()}
clouds={bone:[] for bone in parts};goals=[];matrices={bone:[] for bone in parts}
for f in range(120,301):
 sc.frame_set(f);bpy.context.view_layer.update();geometry={name:gk.world_mesh(bpy.data.objects[name])[0] for name in {n for sel in parts.values() for n in sel}}
 q,_=gk.world_mesh(cape);goals.append(q[pins])
 for bone,selected in parts.items():
  mat=rig.matrix_world@rig.pose.bones[bone].matrix;matrices[bone].append(mat.copy());inv=np.array(mat.inverted())
  cloud=np.concatenate([geometry[name][ids] for name,ids in selected.items()]);clouds[bone].extend((cloud@inv[:3,:3].T+inv[:3,3]).tolist())
results=[]
for bone,cloud in clouds.items():
 cloud=np.unique(np.array(cloud),axis=0);bm=bmesh.new()
 for v in cloud:bm.verts.new(v)
 hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 unused=[x for x in hull['geom_unused'] if isinstance(x,bmesh.types.BMVert)]
 if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
 me=bpy.data.meshes.new('Read-only split support');bm.to_mesh(me);bm.free();me.calc_loop_triangles()
 v=np.array([x.co[:] for x in me.vertices]);t=np.array([list(x.vertices) for x in me.loop_triangles]);support=ClosedSurfaceClearance(v,t)
 conflicts=[];minimum=999.
 for j,(mat,goal) in enumerate(zip(matrices[bone],goals)):
  inv=np.array(mat.inverted());points=goal@inv[:3,:3].T+inv[:3,3]
  for pin,point in zip(pins,points):
   d=support.signed(point);minimum=min(minimum,d)
   if d<.012:conflicts.append(dict(frame=j+120,pin=pin,signed_m=float(d)))
 np.savez_compressed(out/f'{bone}.npz',vertices=v,triangles=t)
 results.append(dict(bone=bone,source_selection=parts[bone],vertices=len(v),triangles=len(t),minimum_pin_clearance_m=float(minimum),conflicts=conflicts))
(out/'survey.json').write_text(json.dumps(dict(results=results,all_pin_goals_clear=not any(r['conflicts'] for r in results),scope='Actual sleeve sources split by dominant original skinning bone. Fixed convex envelope in each bone frame covers assigned source vertices at all181 samples by construction. Read-only; pin clearance alone is not body/cloth visual approval.'),indent=2))
print('## Split sleeve support survey',[(r['bone'],r['minimum_pin_clearance_m'],len(r['conflicts'])) for r in results],flush=True)
