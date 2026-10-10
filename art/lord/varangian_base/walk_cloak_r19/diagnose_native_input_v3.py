"""Audit actual saved physics input and source motion after two rejected bakes."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools')];import gear_kit as gk
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'input_diagnostic_v3';out.mkdir(exist_ok=False);source=Path(bpy.data.filepath);s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R19_Animated_Collision_Native_Cloak'];cloth=next(m for m in cape.modifiers if m.type=='CLOTH');settings=cloth.settings;cloth.show_viewport=False
faces=np.array([p.vertices[:] for p in cape.data.polygons]);edges=np.array([e.vertices[:] for e in cape.data.edges]);d=np.load(root/'native_v3/checkpoint.npz');raw=d['positions'];edge_len=np.linalg.norm(raw[:,edges[:,0]]-raw[:,edges[:,1]],axis=2);ratio=edge_len[-1]/edge_len[0];checks=[];bone_ref={};pinref=None
for frame in [0,1,2,10,15,30,60,120]:
 s.frame_set(frame);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);pins=np.arange(37);pin0=v[pins];T=r.matrix_world@r.pose.bones['spine_03'].matrix
 if pinref is None:pinref=[T.inverted()@Vector(p) for p in pin0]
 expected=np.array([T@p for p in pinref]);pin_error=float(np.linalg.norm(expected-pin0,axis=1).max());pairs={};collider_errors={}
 for ob in bpy.data.collections['R19 actual native animated collider collection'].objects:
  n=ob.name.removeprefix('R19 active collider ');a,f=gk.world_mesh(ob);b,g=gk.world_mesh(bpy.data.objects[n]);collider_errors[n]=float(np.linalg.norm(a-b,axis=1).max());tree=BVHTree.FromPolygons(a,f,all_triangles=True);cape_tree=BVHTree.FromPolygons(v,t,all_triangles=True);count=len(tree.overlap(cape_tree))
  if count:pairs[n]=count
 bone_ref[frame]={b.name:np.array(b.matrix) for b in r.pose.bones};checks.append(dict(frame=frame,pin_error_m=pin_error,collider_error_m=collider_errors,presim_pattern_contacts=pairs));print('## R19 native input checked',frame,pin_error,flush=True)
group=cape.vertex_groups[settings.vertex_group_mass];weights={v.index:next((g.weight for g in v.groups if g.group==group.index),0) for v in cape.data.vertices}
physics=dict(rest_key=settings.rest_shape_key.name if settings.rest_shape_key else None,dynamic_mesh=settings.use_dynamic_mesh,quality=settings.quality,mass=settings.mass,pin_stiffness=settings.pin_stiffness,goal_default=settings.goal_default,goal_min=settings.goal_min,goal_max=settings.goal_max,goal_spring=settings.goal_spring,goal_friction=settings.goal_friction,pin_vertex_count=sum(w>.99 for w in weights.values()),free_weight_max=max(weights[i] for i in range(37,1073)))
bpy.ops.wm.open_mainfile(filepath=str(root/'prepared_v3/Lord_Armed_Walk_R19_PREPARED.blend'));r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];error=0.
for frame,matrices in bone_ref.items():
 time=(frame%120)/2;bpy.context.scene.frame_set(int(time),subframe=time-int(time));bpy.context.view_layer.update()
 for b in r.pose.bones:error=max(error,float(np.abs(np.array(b.matrix)-matrices[b.name]).max()))
result=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),status='DIAGNOSTIC after rejected raw native V1/V2',body_clock_error=error,physics=physics,checks=checks,raw_edge_ratio_percentiles=np.percentile(ratio,[0,1,5,50,95,99,100]).tolist(),raw_position_min=raw[-1].min(axis=0).tolist(),raw_position_max=raw[-1].max(axis=0).tolist(),limits=['Triangle crossing and vertex spring lengths, not all containment/contact resolution or a completed action.','No source or pose/physics edits saved.'])
(out/'diagnostic.json').write_text(json.dumps(result,indent=2));print('## R19 input result',json.dumps({k:v for k,v in result.items() if k!='checks'}),flush=True)
