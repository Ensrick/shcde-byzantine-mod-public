"""Native contact rebake, separate scene; original actors/data are never altered.

The saved cape is a separate copy with the original topology, UVs/materials and
neckline anchors. Gravity/collision is native Blender Cloth, wind/noise off.
"""
import json,math
import bpy,numpy as np
from mathutils import Vector

def bake(module,states):
 m=module;sc=bpy.context.scene;old=bpy.data.objects['BR_R89_Loop_Fitted_Cloth'];copy=old.copy();copy.data=old.data.copy();sc.collection.objects.link(copy);copy.name='R154_Cape_Raw_Capture';copy.hide_render=True
 for mod in copy.modifiers:mod.show_viewport=False;mod.show_render=False
 goals=[];colliders={};faces={};names=[n for n in m.visible_for_physics if n!='BR_R89_Loop_Fitted_Cloth' and any(k in n for k in ('Warrior_Part','Male_Peasant_Arms','BR_Tack','Kenchoo_Body','VikingShieldWood','VikingShielRIm'))]
 for j in range(120):
  m.read.frame(691+j);goals.append(m.geo.world(copy)[0]);
  for name in names:
   p,t=m.geo.world(bpy.data.objects[name]);colliders.setdefault(name,[]).append(p);faces[name]=t
  bottom,tip=states['guide'][j];axis=tip-bottom;rotation=np.array(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());colliders.setdefault('R154_CANONICAL_POLE',[]).append(m.RAW['points']@rotation.T+bottom);faces['R154_CANONICAL_POLE']=m.RAW['triangles']
  if j%30==0:print('## CAPE INPUTS',m.IDENT,j,flush=True)
 assert all(len(p)==735 for p in goals)
 rawfaces=[tuple(p.vertices) for p in old.data.polygons];pins=[];group=old.vertex_groups.get('Sewn neckline and chest clasp ONLY');assert group is not None
 for v in old.data.vertices:
  if any(g.group==group.index and g.weight>.99 for g in v.groups):pins.append(v.index)
 assert len(pins)>20
 bpy.data.objects.remove(copy,do_unlink=True)
 sim=bpy.data.scenes.new('R154_Native_Cape_Contact_'+m.IDENT);bpy.context.window.scene=sim;sim.render.fps=30;sim.gravity=(0,0,-9.81);PREROLL=45;END=PREROLL+240-1
 made=[]
 def animate(ob,poses):
  for i,p in enumerate(poses):
   k=ob.shape_key_add(name='actual_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
   if i==0:ob.data.shape_keys.use_relative=False
  keys=ob.data.shape_keys
  for f,value in ((1,0),(PREROLL,0),(PREROLL+119,1190),(PREROLL+120,0),(END,1190)):
   keys.eval_time=value;keys.keyframe_insert('eval_time',frame=f)
  for fc in keys.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 for name,poses in colliders.items():
  ob=m.mesh('R154_COLLIDER_'+name,poses[0],faces[name],None);ob.hide_render=True;made.append(ob);animate(ob,poses);ob.modifiers.new('Native enabled collision','COLLISION');ob.collision.thickness_outer=.004;ob.collision.thickness_inner=.002;ob.collision.cloth_friction=6
 cloth=m.mesh('R154_NATIVE_CLOTH',goals[0],rawfaces,None);made.append(cloth);animate(cloth,goals)
 vg=cloth.vertex_groups.new(name='Original sewn neck plus guided original cloak motion');vg.add(list(range(735)),.55,'REPLACE');vg.add(pins,1.,'REPLACE')
 mod=cloth.modifiers.new('R154_NATIVE_CAPE_CONTACT','CLOTH');s=mod.settings;s.quality=10;s.mass=.09;s.air_damping=3;s.tension_stiffness=35;s.compression_stiffness=35;s.shear_stiffness=20;s.bending_stiffness=.4;s.tension_damping=8;s.compression_damping=8;s.shear_damping=6;s.bending_damping=4;s.vertex_group_mass=vg.name;s.pin_stiffness=8;s.use_dynamic_mesh=True;s.effector_weights.wind=0;s.effector_weights.turbulence=0
 c=mod.collision_settings;c.use_collision=True;c.collision_quality=6;c.distance_min=.006;c.friction=6;c.use_self_collision=True;c.self_distance_min=.004;c.self_friction=5;mod.point_cache.frame_start=1;mod.point_cache.frame_end=END
 native=[];sim.frame_start=1;sim.frame_end=END
 for f in range(1,END+1):
  m.read.frame(f);p,t=m.geo.world(cloth);assert np.all(np.isfinite(p)),('Invalid native cape',f)
  if f>=PREROLL+120:native.append(p.copy())
  if f%30==0:print('## CAPE NATIVE',m.IDENT,f,'bounds',p.min(0).round(3).tolist(),p.max(0).round(3).tolist(),flush=True)
 assert len(native)==120
 np.savez_compressed(m.O/'_work'/('native_cape_'+m.IDENT+'.npz'),native=np.array(native),goals=np.array(goals),pins=np.array(pins),faces=np.array(rawfaces))
 bpy.context.window.scene=sc
 for ob in made:bpy.data.objects.remove(ob,do_unlink=True)
 bpy.data.scenes.remove(sim)
 new=old.copy();new.data=old.data.copy();new.animation_data_clear();sc.collection.objects.link(new);new.name='R154_Cape_Saddle_Contact';new.shape_key_clear();new.data.vertices.foreach_set('co',np.asarray(native[0],np.float32).ravel());m.keyed(new,native,bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys);new.hide_render=False;new.visible_camera=True
 info={'method':'Native Blender Cloth against actual captured body/shield/horse/saddle and full rigid pole, dedicated simulation scene, native samples unfiltered. Original actors/cape data remain intact. New cape copy uses original UV/materials/subdivision/thickness and sewn neckline.','quality':10,'collision_quality':6,'preroll':PREROLL,'warmup_cycles':1,'retained_samples':120,'pins':len(pins),'other_goals':.55,'wind':0,'turbulence':0,'original_cape':old.name,'replacement':new.name,'native_seam_m':float(np.linalg.norm(native[-1]-native[0],axis=1).max()),'cache':('_work/native_cape_'+m.IDENT+'.npz')}
 (m.O/(m.IDENT+'_cape_contact.json')).write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
 # Refit the same snug band to the new actual evaluated cape; geometry and
 # source actor clocks remain separate. No painted/filtered cloth substitution.
 m.read.frame(691)
 def fitted_world(ob):return m.geo.world(new if ob.name==old.name else ob)
 for j in range(120):
  m.read.frame(691+j);rot,off,_=m.body_frame.fit(m.REF,m.geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);bottom,tip=states['guide'][j];axis=tip-bottom;m.seed.COLLAR_HEIGHTS=(bottom[2]+.22,2.075);p,ff,rp,rf,_=m.seed.fit(bottom,axis,rot,off,bpy.data.objects,fitted_world,m.shapes);states['sling'][j]=p
 return new,info
