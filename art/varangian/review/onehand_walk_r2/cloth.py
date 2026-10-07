"""Fresh native Cloth over the one-handed walk (template: danish_forward_death_r4/cloth.py), baked to a seamless loop.

Sim timeline: frames 1-10 hold the approved rest pose (the cloak starts from its approved frame-1 shape), 11-30 blend
into walk frame 0, then N walk cycles (default 3). Output cycle = the cycle (3rd or later) closest to its predecessor; its last 15 frames cross-fade
into the predecessor's matching frames, whose continuation is the output cycle's first frame, so the loop closes.
No wind, no noise, no smoothing of the solve itself."""
import bpy,json,sys,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix,Quaternion,Vector
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];ART=REV.parents[1]
sys.path[:0]=[str(ART/'tools'),str(REV/'danish_straight_legs_r5')];import anim_cookbook as ac,controls
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=json.loads((H/f'build_checks_{KEY}.json').read_text());BODY=report.get('body_candidate',report['candidate']);BODY_SHA=report.get('body_candidate_sha256',report['candidate_sha256']);assert sha(BODY)==BODY_SHA
fit=json.loads((H/'fitted.json').read_text());src=json.loads((H/f'cloak_source_{KEY}.json').read_text());cal=json.loads((H/'calibration.json').read_text());S=cal['scenes'][KEY]
bpy.ops.wm.open_mainfile(filepath=BODY);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
setups=report['setups'];LEGS={n+'_'+s for n in ('thigh','calf','foot') for s in 'lr'}
WEAPON=bpy.data.objects[S['weapon']];SHIELD=bpy.data.objects['Varangian_Core_sword_shield_Shield'];CLASPS=[bpy.data.objects[n] for n in S['clasps_in_chest']]
HOLD,BLEND,T=10,20,60;CYCLES=int(args[2]) if len(args)>2 else 3;AIR=float(args[3]) if len(args)>3 else 3.;TAG=args[4] if len(args)>4 else '';START=HOLD+BLEND+1;LAST=START+CYCLES*T;M=15
rest_body={n:p for n,p in S['pose'].items() if n not in LEGS};rows=fit['rows']
def pose_at(f):
 """Body quaternions/locations and leg control values for sim frame f."""
 if f<=HOLD:return {n:(p['q'],p['loc']) for n,p in rest_body.items()},fit['rest_controls']
 if f<START:
  u=(f-HOLD)/BLEND;u=u*u*(3-2*u);w0=rows[0];body={}
  for n,p in rest_body.items():
   a=Quaternion(p['q']);b=Quaternion(w0['body'][n]['q']);b.make_compatible(a);body[n]=(list(a.slerp(b,u)),list((1-u)*np.array(p['loc'])+u*np.array(w0['body'][n]['loc'])))
  ctl={k:{q:([(1-u)*x+u*y for x,y in zip(fit['rest_controls'][k][q],w0['controls'][k][q])] if isinstance(w0['controls'][k][q],list) else (1-u)*fit['rest_controls'][k][q]+u*w0['controls'][k][q]) for q in ('proximal','flex','end')} for k in w0['controls']}
  return body,ctl
 t=(f-START)%T;r=rows[2*t];return {n:(r['body'][n]['q'],r['body'][n]['loc']) for n in rest_body},r['controls']
keys={};pkeys={o.name:{} for o in [WEAPON,SHIELD]+CLASPS};prev={};pprev={}
def put(dst,path,val,t):
 for i,v in enumerate(val):dst.setdefault((path,i),[]).extend([float(t),float(v)])
for f in range(1,LAST+1):
 body,ctl=pose_at(f)
 for n,(q,l) in body.items():
  b=rig.pose.bones[n];b.rotation_quaternion=Quaternion(q);b.location=l
 for k,v in ctl.items():controls.set_pose(rig,setups[k],v['proximal'],v['flex'],0,v['end'])
 bpy.context.view_layer.update()
 for n in body:
  q=rig.pose.bones[n].rotation_quaternion.copy();q.make_compatible(prev.get(n,q));prev[n]=q.copy();put(keys,f'pose.bones["{n}"].rotation_quaternion',q,f);put(keys,f'pose.bones["{n}"].location',rig.pose.bones[n].location,f)
 for k,s in setups.items():
  for role in ('Proximal','Hinge','End'):put(keys,f'pose.bones["{s["controls"][role]}"].rotation_euler',rig.pose.bones[s['controls'][role]].rotation_euler,f)
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 for o,m in [(WEAPON,hand@Matrix(S['weapon_in_hand'])),(SHIELD,fore@Matrix(S['shield_in_forearm']))]+[(c,chest@Matrix(S['clasps_in_chest'][c.name])) for c in CLASPS]:
  l,q,s=(turn.matrix_world.inverted()@m).decompose();q.make_compatible(pprev.get(o.name,q));pprev[o.name]=q.copy();put(pkeys[o.name],'location',l,f);put(pkeys[o.name],'rotation_quaternion',q,f);put(pkeys[o.name],'scale',s,f)
originals=[(o,o.animation_data.action) for o in [rig,WEAPON,SHIELD]+CLASPS];temporary=[ac.write_keys('Walk R2 cloth timeline | rig',rig,keys)]
for o in [WEAPON,SHIELD]+CLASPS:temporary.append(ac.write_keys('Walk R2 cloth timeline | '+o.name,o,pkeys[o.name]))
sc.frame_set(1);bpy.context.view_layer.update()
collision_col=bpy.data.collections.new('Walk R2 cloth collision surfaces');sc.collection.children.link(collision_col);colliders=[];added=[]
for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms',SHIELD.name,WEAPON.name]:
 o=bpy.data.objects[n];m=next((x for x in o.modifiers if x.type=='COLLISION'),None)
 if m is None:m=o.modifiers.new('Walk R2 cloth contact','COLLISION');added.append(o)
 collision_col.objects.link(o);o.collision.thickness_outer=.003;o.collision.thickness_inner=.001;o.collision.cloth_friction=6;o.collision.damping=.3;o.collision.use_culling=False;colliders.append(o.name)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.251));ground=bpy.context.object;ground.name='Walk R2 cloth ground';ground.scale=(8,8,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ground.hide_render=True;ground.modifiers.new('ground','COLLISION');ground.collision.thickness_outer=.002;collision_col.objects.link(ground)
chest_world=Matrix(src['chest_world']);rest_world=rig.matrix_world@rig.data.bones['spine_03'].matrix_local;unpose=rest_world@chest_world.inverted();neck=rig.matrix_world@rig.pose.bones['neck_01'].head
cloths=[];info=[]
for name,label in [('Broad shoulder drape and clasp fronts','Shoulder wrap'),('Varangian back mantle | Corrective bake','Back mantle')]:
 source=bpy.data.objects[name];points=[Vector(p) for p in src['cloak'][name]];mesh=source.data.copy();mesh.name='Walk R2 '+label+' midsurface'
 o=bpy.data.objects.new('Walk R2 cloak | '+label,mesh);sc.collection.objects.link(o);o.matrix_world=Matrix.Identity(4);o.shape_key_clear()
 assert len(mesh.vertices)==len(points),(name,len(mesh.vertices),len(points))
 for v,p in zip(mesh.vertices,points):v.co=unpose@p
 solid=next(m for m in source.modifiers if m.type=='SOLIDIFY');source.hide_render=True;source.hide_viewport=True
 arm=o.modifiers.new('Sewn neckline follows chest','ARMATURE');arm.object=rig;g=o.vertex_groups.new(name='spine_03');g.add(list(range(len(points))),1,'REPLACE');pins=o.vertex_groups.new(name='Walk R2 sewn neck only')
 if label=='Back mantle':top=max(p.z for p in points);selected=[i for i,p in enumerate(points) if p.z>=top-.035]
 else:selected=[i for i,p in enumerate(points) if Vector((p.x-neck.x,p.y-neck.y,0)).length<.15 and p.z>neck.z-.14]
 assert 8<len(selected)<len(points)*.5,(label,len(selected),len(points));pins.add(selected,1,'REPLACE')
 cloth=o.modifiers.new('Walk R2 wool Cloth','CLOTH');s=cloth.settings;s.quality=12;s.mass=.2;s.air_damping=AIR;s.tension_stiffness=30;s.compression_stiffness=30;s.shear_stiffness=20;s.bending_stiffness=.45;s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.6;s.vertex_group_mass=pins.name;s.pin_stiffness=1;s.use_dynamic_mesh=False;s.effector_weights.wind=0;s.effector_weights.gravity=1
 c=cloth.collision_settings;c.use_collision=True;c.collection=collision_col;c.collision_quality=5;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.0015;c.self_friction=6;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=LAST
 sm=o.modifiers.new(solid.name,'SOLIDIFY')
 for attr in ('thickness','offset','use_even_offset','use_rim','use_flip_normals','material_offset','material_offset_rim'):setattr(sm,attr,getattr(solid,attr))
 sm.show_viewport=False;sm.show_render=False;cloths.append((o,cloth,sm,source));info.append(dict(name=o.name,source=name,vertices=len(points),faces=len(mesh.polygons),pins=len(selected),free=len(points)-len(selected),mass=.2,quality=12,body_distance_m=.004,self_distance_m=.0015))
 print('CLOTH_SETUP',label,len(points),len(selected),flush=True)
sc.frame_start=1;sc.frame_end=LAST;sc.gravity=(0,0,-9.81);sc.frame_set(1);samples={o.name:{} for o,_,_,_ in cloths}
import time;t0=time.time()
for f in range(1,LAST+1):
 sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 if f>=START:
  for o,_,_,_ in cloths:
   ev=o.evaluated_get(dg);me=ev.to_mesh();co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);ev.to_mesh_clear();samples[o.name][f]=(co.reshape(-1,3)@np.array(ev.matrix_world)[:3,:3].T+np.array(ev.matrix_world)[:3,3])
 if f%10==0:print('CLOTH_SOLVED',KEY,f,round(time.time()-t0,1),flush=True)
cycle_diff={o.name:[float(max(np.linalg.norm(samples[o.name][START+k*T+t]-samples[o.name][START+(k-1)*T+t],axis=1).max() for t in range(T))) for k in range(1,CYCLES)] for o,_,_,_ in cloths}
print('CYCLE_DIFF',json.dumps(cycle_diff),flush=True)
np.savez_compressed(H/f'_cloth_raw_{KEY}{TAG}.npz',**{o.name.split('| ')[-1].replace(' ','_'):np.array([samples[o.name][f] for f in range(START,LAST+1)]) for o,_,_,_ in cloths},start=START,period=T)
if TAG:print('PROBE_ONLY',TAG,flush=True);sys.exit(0)
# Output cycle: among cycles 3..N, the one closest to its predecessor over the cross-fade window (the cloth is a
# multithreaded, collision-driven solve and does not settle into an exact period).
def window(k):return max(float(np.linalg.norm(samples[o.name][START+k*T+t]-samples[o.name][START+(k-1)*T+t],axis=1).max()) for o,_,_,_ in cloths for t in range(T-M-1,T))
scores={k+1:window(k) for k in range(2,CYCLES)};K=min(scores,key=scores.get)-1;print('CYCLE_CHOICE',K+1,scores,flush=True)
loops={};seam={}
for o,_,_,_ in cloths:
 X2=lambda t:samples[o.name][START+(K-1)*T+t];X3=lambda t:samples[o.name][START+K*T+t];Y=[]
 for t in range(T):
  u=min(1,max(0,(t-(T-M-1))/M));w=u*u*(3-2*u);Y.append((1-w)*X3(t)+w*X2(t))
 loops[o.name]=Y;diff=[float(np.linalg.norm(X3(t)-X2(t),axis=1).max()) for t in range(T)]
 seam[o.name]=dict(output_vs_previous_cycle_max_m=max(diff),output_vs_previous_in_blend_window_max_m=max(diff[T-M-1:]),closing_step_max_m=float(np.linalg.norm(Y[0]-Y[-1],axis=1).max()),typical_step_max_m=float(np.median([np.linalg.norm(Y[t+1]-Y[t],axis=1).max() for t in range(T-1)])))
print('CLOTH_LOOP',json.dumps(seam),flush=True)
for o,a in originals:ac.play(o,a)
for a in temporary:bpy.data.actions.remove(a)
for o in added:o.modifiers.remove(next(m for m in o.modifiers if m.name=='Walk R2 cloth contact'))
for n in colliders:collision_col.objects.unlink(bpy.data.objects[n])
bpy.data.objects.remove(ground,do_unlink=True);bpy.data.collections.remove(collision_col)
floor_clamps={}
for o,cloth,sm,source in cloths:
 Y=loops[o.name];low=min(float(y[:,2].min()) for y in Y);floor_clamps[o.name]=low
 o.modifiers.remove(cloth);o.modifiers.remove(o.modifiers['Sewn neckline follows chest']);o.vertex_groups.clear();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
 basis=o.shape_key_add(name='Walk R2 cloth basis')
 for p,v in zip(basis.data,Y[0]):p.co=Vector(v)
 for f in range(T+1):
  k=o.shape_key_add(name=f'Walk R2 cloth {f:03d}');row=Y[f%T]
  for p,v in zip(k.data,row):p.co=Vector(v)
  k.value=0;k.keyframe_insert('value',frame=f-1);k.value=1;k.keyframe_insert('value',frame=f);k.value=0;k.keyframe_insert('value',frame=f+1)
 for fc in o.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 sm.show_viewport=True;sm.show_render=True;o['motion_method']='Actual Blender Cloth over three walk cycles with gravity, sewn neckline pins, body/shield/weapon/floor collisions and self collision; chosen cycle frozen raw, last 15 frames cross-faded into its predecessor cycle so the loop closes.'
sc.frame_start=0;sc.frame_end=60;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
out=H/f'Varangian_OneHand_Walk_R2_{KEY}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
report['body_candidate']=BODY;report['body_candidate_sha256']=BODY_SHA;report['candidate']=str(out);report['candidate_sha256']=sha(out);report['cloth_objects']=[o.name for o,_,_,_ in cloths];report['hidden_source_cloak']=[s.name for _,_,_,s in cloths]
report['limitations']=[x for x in report['limitations'] if 'Cloak in this body file' not in x]+['Cloak is a fresh native Cloth solve frozen as shape keys; only the last 15 loop frames are a linear cross-fade between two solved cycles.']
(H/f'build_checks_{KEY}.json').write_text(json.dumps(report,indent=1))
(H/f'cloth_checks_{KEY}.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],method=__doc__.strip(),timeline=dict(hold=HOLD,blend=BLEND,cycles=CYCLES,output_cycle=K+1,cycle_choice_window_max_m=scores,crossfade_frames=M,air_damping=AIR),cycle_to_cycle_max_m=cycle_diff,garments=info,colliders=colliders+['ground'],loop=seam,lowest_cloak_vertex_m=floor_clamps,wind=0),indent=1))
print('ONEHAND_WALK_CLOTH_BAKED',KEY,report['candidate_sha256'],flush=True)
