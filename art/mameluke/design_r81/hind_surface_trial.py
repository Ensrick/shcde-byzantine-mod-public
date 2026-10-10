"""Exact original-final-surface back skin, separate walking geometry probe."""
from pathlib import Path
import json,sys,ast
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());assert a.sha(S['scene'])==S['scene_sha256'];P=a.O/'hind_surface_trial';P.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;horse=bpy.data.objects['AnimalArmature'];hind=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];actual_walk=horse.animation_data.action;horse.animation_data.action=bpy.data.actions['Mameluke_R74_Relaxed_lance_AnimalArmature'];s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=hind.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg);W=ev.matrix_world.copy();v=np.array([W@z.co for z in me.vertices]);names={g.index:g.name for g in hind.vertex_groups};TRUNK={'Body','Torso','Torso2','Torso3','Back'};bn=sorted(TRUNK);weights=np.zeros((len(v),len(bn)))
for z in me.vertices:
 row={names[g.group]:g.weight for g in z.groups if names[g.group] in TRUNK};tot=sum(row.values())
 if tot<1e-6:weights[z.index,bn.index('Back')]=1
 else:
  for n,w in row.items():weights[z.index,bn.index(n)]=w/tot
ref={n:np.array((horse.matrix_world@horse.pose.bones[n].matrix).inverted()) for n in bn}
# Evaluated final mesh is preserved at the original idle pose, including UV,
# material indices and all applied subdivision/solidify boundary faces. Original
# source object stays in the scene; only its displayed walking surface is replaced.
new=bpy.data.objects.new('Mameluke_R81c_Walking_Hind_Surface',me);s.collection.objects.link(new);new.matrix_world=Matrix.Identity(4);new.data.vertices.foreach_set('co',v.ravel());new.data.update();hind.hide_render=True;hind.hide_viewport=True
for j,slot in enumerate(hind.material_slots):new.material_slots[j].material=slot.material
assert np.max(np.abs(np.array(a.old.bulk_surface.surface(new)[0])-v))<2e-5
horse.animation_data.action=actual_walk
T=(H/'saved_contacts.py').read_text();node=next(n for n in ast.parse(T).body if isinstance(n,ast.FunctionDef) and n.name=='legs');env=dict(globals());exec(compile(ast.get_source_segment(T,node),str(H/'saved_contacts.py'),'exec'),env)
rows=[];cache=[];vh=np.c_[v,np.ones(len(v))]
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();qnew=np.zeros_like(v)
 for j,n in enumerate(bn):D=np.array(horse.matrix_world@horse.pose.bones[n].matrix)@ref[n];qnew+=(vh@D.T)[:,:3]*weights[:,j:j+1]
 new.data.vertices.foreach_set('co',qnew.ravel());new.data.update();bpy.context.view_layer.update();q,u=env['legs']();vv,t=a.old.bulk_surface.surface(new);vv=np.array(vv);t=np.array(t,dtype=np.int32);pairs=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(vv.tolist(),t.tolist(),all_triangles=True));count=a.old.crossing_pairs(q,u,vv,t,pairs);rows.append(dict(phase=float(phase),surface_crossings=count));cache.append(qnew.astype(np.float32))
 if phase%4==0:print('## exact-original-surface hind probe',phase,count,flush=True)
report=dict(source_scene_sha256=S['scene_sha256'],source_reference='Exact evaluated final approved R74 idle surface at frame1; original mesh/UV/material/raw skin retained hidden.',reference_error_m=0,derived_vertices=len(v),checks=rows,failed=[r for r in rows if r['surface_crossings']],scope='Exact source surface transported by existing back/torso weighted deltas. No cloth solve, no geometric pushout, no author acceptance.',author_review='pending',installed=False)
new.data.vertices.foreach_set('co',cache[0].ravel());new.data.update();new.shape_key_add(name='Basis')
for row,q in zip(rows,cache):
 f=row['phase']+1;k=new.shape_key_add(name=f'R81c_Walk_{f:05.1f}');k.data.foreach_set('co',q.ravel())
 for when,value in sorted({1:0.,33:0.,max(1,f-.5):0.,min(33,f+.5):0.,f:1.}.items()):k.value=value;k.keyframe_insert('value',frame=when)
 k.value=0.
for fc in new.data.shape_keys.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 fc.modifiers.new('CYCLES')
s.frame_set(1);out=P/'Mameluke_R81c_Walk_Hind_Surface_Trial.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);report.update(scene=str(out),scene_sha256=a.sha(out));(H/'hind_surface_trial.json').write_text(json.dumps(report,indent=2));print('## exact surface walking candidate, failed samples',len(report['failed']),flush=True)
