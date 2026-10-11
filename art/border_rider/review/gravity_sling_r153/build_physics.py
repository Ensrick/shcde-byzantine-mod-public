"""Bounded gravity/contact trial; captured actors are immutable.

Rigid pole: gravity plus damped compliant shoulder support and right-flank heel.
Sling: actual Blender Cloth, pinned only at shaft cuffs; moving actor collision
duplicates. Native samples are retained, then frozen to original source clock.
"""
import sys,json,math,hashlib,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';OLD=R/'art/border_rider/review/body_sling_r152'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(OLD)]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,rigid_lance,propagate as preserve
import body_sling_clean as seed
ref=np.load(P/'_work/body_reference.npz')['points'];raw=np.load(P/'_work/canonical_lance.npz')
LENGTH=2.76;HEEL=np.array([-.37,.36,.78]);PREROLL=75

def mesh(name,p,f,mat=None):
 me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],f);me.update();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 if mat:me.materials.append(mat)
 return ob

def keyed(ob,states,clock):
 for i,p in enumerate(states):
  k=ob.shape_key_add(name='R153_native_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
  if i==0:ob.data.shape_keys.use_relative=False
 d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='clock'

def ribbon(p,width=.026):
 # Parallel transport avoids arbitrary twisting along a thin leather strip.
 out=[];previous=np.array([1.,0,0])
 for i,c in enumerate(p):
  t=p[min(i+1,len(p)-1)]-p[max(0,i-1)];t/=np.linalg.norm(t);w=previous-t*np.dot(t,previous)
  if np.linalg.norm(w)<1e-5:w=np.cross(t,[0,0,1])
  w/=np.linalg.norm(w);previous=w
  for j in (-1,0,1):out.append(c+w*width/2*j)
 return np.array(out),[(i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1) for i in range(len(p)-1) for j in range(2)]

def cloth_settings(ob):
 pin=ob.vertex_groups.new(name='Shaft cuff attachments ONLY');pin.add(list(range(3))+list(range(len(ob.data.vertices)-3,len(ob.data.vertices))),1.,'REPLACE')
 mod=ob.modifiers.new('R153_NATIVE_GRAVITY_LEATHER','CLOTH');s=mod.settings;s.quality=12;s.mass=.009;s.air_damping=4.;s.tension_stiffness=90;s.compression_stiffness=90;s.shear_stiffness=60;s.bending_stiffness=.08;s.tension_damping=12;s.compression_damping=12;s.shear_damping=10;s.bending_damping=3;s.vertex_group_mass=pin.name;s.pin_stiffness=1.;s.goal_friction=10
 s.effector_weights.gravity=1.;s.effector_weights.wind=0.;s.effector_weights.turbulence=0.
 c=mod.collision_settings;c.use_collision=True;c.collision_quality=6;c.distance_min=.004;c.friction=8;c.use_self_collision=True;c.self_distance_min=.003;c.self_friction=6
 mod.point_cache.frame_start=1;mod.point_cache.frame_end=PREROLL+120
 return mod

def build(ident):
 bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
 originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};act=preserve.actions();read.frame(691)
 protected=[o.name for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera];samples={}
 for f in (691,706,721,736,751,766,781,796,810):
  read.frame(f);samples[str(f)]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in protected}
 read.frame(691);tref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys
 mat=bpy.data.objects['BR_Spear_Strap'].data.materials[0].copy();mat.name='R153_Brown_Leather';mat.use_nodes=True
 for n in mat.node_tree.nodes:
  if n.type=='BSDF_PRINCIPLED':n.inputs['Base Color'].default_value=(.19,.075,.033,1);n.inputs['Roughness'].default_value=.72;n.inputs['Metallic'].default_value=0
 # Physical, fixed-length lance response. Lower heel is a soft contact at the
 # horse right flank; shoulder spring has inertia, gravity and damping.
 targets=[];frames=[];bottoms=[];axes=[];angle=None;velocity=np.zeros(2);prev_b=None
 collider_names=['BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth','BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF']
 colliders={n:[] for n in collider_names};faces={};fits=[];pole_contacts=[]
 for j in range(120):
  read.frame(691+j);cur=geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0];rot,off,_=body_frame.fit(ref,cur);tr,to,_=body_frame.fit(tref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bottom=tr@HEEL+to
  # Above-heel support traces the back shoulder, not the camera or static rig.
  upper=rot@np.array([-.19,.04,2.055])+off
  desired=upper-bottom;desired/=np.linalg.norm(desired)
  target=desired[:2]/desired[2]
  if angle is None:angle=target.copy()
  dt=1/240
  for step in range(8):
   # Rigid uniform pole COM is L/2 above heel. Gravity torque tries to topple
   # it; a compliant torso sling restores it. Damping dissipates movement.
   inertia=2.*LENGTH**2/3.;torque=2.*9.81*LENGTH/2*angle/(1+np.dot(angle,angle))**.5
   acceleration=(95.*(target-angle)-11.*velocity+torque)/inertia
   velocity+=acceleration*dt;angle+=velocity*dt
  axis=np.append(angle,1.);axis/=np.linalg.norm(axis)
  parts=[]
  for n in collider_names:
   pp,tt=geo.world(bpy.data.objects[n]);colliders[n].append(pp);faces[n]=tt;parts.append((n,BVHTree.FromPolygons(pp,tt,all_triangles=True)))
  polep=(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());pp=raw['points']@np.array(polep).T+bottom;tree=BVHTree.FromPolygons(pp,raw['triangles'],all_triangles=True)
  hits=[(n,len(tree.overlap(t))) for n,t in parts if tree.overlap(t)];pole_contacts.append({'frame':691+j,'hits':hits})
  # Use the current semantic surface-fit solely as a collision-safe seed and
  # cuff animation target. The entire band interior is then simulated freely.
  seed.COLLAR_HEIGHTS=(1.36,1.97)
  _,_,_,_,info=seed.fit(bottom,axis,rot,off,bpy.data.objects,geo.world,shapes);center=np.array(info['centerline'])[::2]
  center=np.vstack([center,info['centerline'][-1]]) if np.linalg.norm(center[-1]-info['centerline'][-1])>1e-7 else center
  rp,rf=ribbon(center);targets.append(rp);fits.append(info);bottoms.append(bottom);axes.append(axis)
  if j%30==0:print('## PHYSICS CAPTURE',ident,j,'pole_hits',hits,flush=True)
 # Actual moving collision duplicates. Pose source clock held for settling;
 # never edit any protected source keys or host modifiers.
 proxies=[]
 for n,poses in colliders.items():
  ob=mesh('R153_COLLIDER_'+n,poses[0],faces[n]);ob.hide_render=True;ob.visible_camera=False;proxies.append(ob)
  for i,p in enumerate(poses):
   k=ob.shape_key_add(name='native_'+str(i));k.data.foreach_set('co',p.astype(np.float32).ravel());k.interpolation='KEY_LINEAR'
   if i==0:ob.data.shape_keys.use_relative=False
  ob.data.shape_keys.eval_time=0;ob.data.shape_keys.keyframe_insert('eval_time',frame=1);ob.data.shape_keys.keyframe_insert('eval_time',frame=PREROLL)
  ob.data.shape_keys.eval_time=1190;ob.data.shape_keys.keyframe_insert('eval_time',frame=PREROLL+119)
  for fc in ob.data.shape_keys.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
  mod=ob.modifiers.new('Enabled actual evaluated surface collision','COLLISION');ob.collision.thickness_outer=.004;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=8
 band=mesh('R153_Sling_Native_Simulation',targets[0],rf,mat)
 for i,p in enumerate(targets):
  k=band.shape_key_add(name='attachment_'+str(i));k.data.foreach_set('co',p.astype(np.float32).ravel());k.interpolation='KEY_LINEAR'
  if i==0:band.data.shape_keys.use_relative=False
 keys=band.data.shape_keys;keys.eval_time=0;keys.keyframe_insert('eval_time',frame=1);keys.keyframe_insert('eval_time',frame=PREROLL);keys.eval_time=1190;keys.keyframe_insert('eval_time',frame=PREROLL+119)
 for fc in keys.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 mod=cloth_settings(band);sc.gravity=(0,0,-9.81);sc.frame_start=1;sc.frame_end=PREROLL+119;native=[];settled=None
 for f in range(1,PREROLL+120):
  read.frame(f);p,t=geo.world(band)
  assert np.all(np.isfinite(p)),('Invalid physics',f)
  if f==PREROLL:settled=p.copy()
  if f>=PREROLL:native.append(p.copy())
  if f%30==0:print('## NATIVE CLOTH',ident,f,'max_z',float(p[:,2].max()),flush=True)
 np.savez_compressed(O/'_work'/('native_'+ident+'.npz'),sling=np.array(native),targets=np.array(targets),bottom=np.array(bottoms),axis=np.array(axes),faces=np.array(rf),settled=settled)
 # Native samples, unfiltered. Freeze to exact captured actor clock. Close
 # loop explicitly; seam will be separately measured, not silently smoothed.
 for ob in proxies+[band]:bpy.data.objects.remove(ob,do_unlink=True)
 sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1
 guide=mesh('R153_Physical_Rigid_Lance_Guide',np.array([bottoms[0],bottoms[0]+axes[0]]),[]);keyed(guide,[np.array([b,b+a]) for b,a in zip(bottoms,axes)]+[np.array([bottoms[0],bottoms[0]+axes[0]])],clock);guide.hide_render=True;guide.visible_camera=False
 lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
 with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
 pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R153_Gravity_Supported_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,raw['points'])
 final=mesh('R153_Gravity_Draped_Leather_Sling',native[0],rf,mat);keyed(final,native+[native[0]],clock);solid=final.modifiers.new('Leather physical thickness 2mm','SOLIDIFY');solid.thickness=.002;solid.offset=0
 for polygon in final.data.polygons:polygon.use_smooth=True
 rings=[]
 for j in range(120):
  p=[];ff=[]
  for h in (1.36,1.97):
   c=bottoms[j]+axes[j]*((h-bottoms[j][2])/axes[j][2]);q,t=shapes.ring(c,axes[j]);ff+= [tuple(k+len(p) for k in face) for face in t];p.extend(q)
  rings.append(np.array(p))
 cuff=mesh('R153_Shaft_Cuffs',rings[0],ff,mat);keyed(cuff,rings+[rings[0]],clock)
 for n,h in originals.items():assert preserve.mesh_digest(bpy.data.objects[n])==h,n
 aa=preserve.actions();assert all(aa.get(n)==h for n,h in act.items())
 read.frame(691);bpy.context.preferences.filepaths.save_version=0;dest=O/'_work'/('Border_Rider_'+ident+'_Gravity_R153A.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 result={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'original_mesh_fingerprints':originals,'original_action_fingerprints':act,'protected_samples':samples,'protected_names':protected,'native_cloth_frames':PREROLL+120-1,'retained_native_samples':120,'pre_roll_frames':PREROLL,'physics':'Native Blender Cloth sling: gravity, collisions, cuff pins only. Pole: uniform rigid rod gravity torque + compliant damped support (explicit numerical integration), fixed right-flank heel. Not coupled Bullet/cloth.','lower_heel_reference':HEEL.tolist(),'pole_contacts':pole_contacts,'loop_native_seam_m':float(np.linalg.norm(native[-1]-native[0],axis=1).max()),'installed':False,'author_review':'pending'}
 (O/(ident+'_build.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('## SAVED',ident,dest.name,'seam',result['loop_native_seam_m'],flush=True)

if __name__=='__main__':
 (O/'_work').mkdir(exist_ok=True)
 build(os.environ.get('R153_AIM','standing_aim_0'))
