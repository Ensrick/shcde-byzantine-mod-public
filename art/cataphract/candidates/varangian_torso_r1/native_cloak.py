"""Native Blender Cloth over the complete preserved Cataphract idle.

The older Python cloth cache is only a starting garment and attachment reference.
Every output sample below is evaluated by Blender's CLOTH modifier. No geometric
pushout is applied to the baked output. Collision proxies are sampled from the
current evaluated assembly, including the new torso, and driven through the full
source idle. Source meshes, rigs, fingers and motion channels are not edited.
"""
import json,math,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ROWS,COLS=19,15
FPS,PERIOD,SETTLE_CYCLES=20,36,8
GAP=.025

def mesh(name,points,faces,parent=None):
 me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(points,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4)
 for f in me.polygons:f.use_smooth=True
 return ob

def dense(q):
 a=q.reshape(19,15,3);out=[]
 for r in np.linspace(0,18,ROWS):
  i=min(int(r),17);u=r-i
  for c in np.linspace(0,14,COLS):
   j=min(int(c),13);v=c-j
   out.append((1-u)*((1-v)*a[i,j]+v*a[i,j+1])+u*((1-v)*a[i+1,j]+v*a[i+1,j+1]))
 return np.array(out)

def sampled_keys(ob,samples,prefix):
 """Exact full-body sample interpolation, not independently invented motion."""
 ob.shape_key_add(name='Basis')
 for i,q in enumerate(samples):
  key=ob.shape_key_add(name=f'{prefix}_{i+1:02d}')
  key.data.foreach_set('co',q.ravel())
  # Plain native F-curves need neither executable drivers nor relaxed security.
  for cycle in range(SETTLE_CYCLES+2):
   for phase in range(12):
    key.value=float(phase==i);key.keyframe_insert('value',frame=1+cycle*PERIOD+phase*3)
 for fc in ob.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def evaluated(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 points=np.array([list(e.matrix_world@v.co) for v in me.vertices])
 faces=np.array([list(f.vertices) for f in me.loop_triangles],dtype=np.int32)
 e.to_mesh_clear();return points,faces

def join(objects):
 points=[];faces=[];offset=0
 for ob in objects:
  q,t=evaluated(ob);points.append(q);faces.append(t+offset);offset+=len(q)
 return np.concatenate(points),np.concatenate(faces)

def exterior_field(objects,kind):
 """Single outward contact surface; internal armor/skin layers are excluded.

 It is an actual animated mesh with Blender Collision, not a Python cloth solve.
 Its contact samples come from rays against the current evaluated assembly.
 """
 q,t=join(objects);tree=BVHTree.FromPolygons(q,t,all_triangles=True)
 if kind=='back':xs=np.linspace(-.65,.65,53);bs=np.linspace(.65,2.60,79)
 else:xs=np.linspace(-.75,.75,61);bs=np.linspace(-1.5,1.2,109)
 points=[];hits=0
 for b in bs:
  for x in xs:
   origin=Vector((x,1.6,b)) if kind=='back' else Vector((x,b,3.2))
   direction=Vector((0,-1,0)) if kind=='back' else Vector((0,0,-1))
   hit=tree.ray_cast(origin,direction)
   if hit[0] is not None:hits+=1;d=hit[0].y if kind=='back' else hit[0].z
   else:d=-1.2 if kind=='back' else -.05
   points.append((x,d,b) if kind=='back' else (x,b,d))
 n=len(xs);faces=[]
 for r in range(len(bs)-1):
  for c in range(n-1):
   a=r*n+c;b=a+1;d=a+n;e=d+1
   faces.extend(((a,d,b),(b,d,e)) if kind=='back' else ((a,b,d),(b,e,d)))
 assert hits>500,('Empty anatomical field',kind,hits)
 return np.array(points),np.array(faces,dtype=np.int32)

class NativeCloak:
 def __init__(self,p,armor,torso,show,out):
  self.p,self.armor,self.torso,self.out=p,armor,torso,out
  self.proxy=[];self.show_source=show
  sc=p.st.sc;sc.tt.rotation_euler.z=0
  show(p,armor,1)
  original=np.array([list(v.co) for v in p.cloak.obj.data.vertices])
  q,t=evaluated(torso);tree=BVHTree.FromPolygons(q,t,all_triangles=True)
  anchors=[]
  for i,x in enumerate(original[:15]):
   if i in (0,14):
    hit=tree.ray_cast(Vector((x[0],x[1],3)),Vector((0,0,-1)))
    direction=Vector((0,0,1))
   else:
    hit=tree.ray_cast(Vector((x[0],1.5,x[2])),Vector((0,-1,0)))
    direction=Vector((0,1,0))
   assert hit[0] is not None,('torso shoulder anchor ray missed',i)
   anchors.append(np.array(hit[0]+direction*GAP))
  anchors=np.array(anchors);delta=anchors-original[:15]
  # Fitted garment as INITIAL geometry only. The flat tailoring key remains
  # the spring rest pattern, and the native bake owns all final movement.
  initial=original.reshape(19,15,3).copy()
  for row in range(19):initial[row]+=delta*max(0,1-row/8)
  # Fit only the initial layout over the new donor's back; no output pushout.
  fit_count=0
  horseq,horset=evaluated(bpy.data.objects['Kenchoo_Barding_Collider'])
  fittedq,fittedt=join(armor.objects+[p.st.tack])
  horse_tree=BVHTree.FromPolygons(np.concatenate((horseq,fittedq)),np.concatenate((horset,fittedt+len(horseq))),all_triangles=True)
  for row in range(1,19):
   for col in range(15):
    x=initial[row,col]
    if x[2]<1.45:continue
    hit=tree.ray_cast(Vector((x[0],1.5,x[2])),Vector((0,-1,0)))
    if hit[0] is not None and x[1]<hit[0].y+GAP:
     initial[row,col,1]=hit[0].y+GAP;fit_count+=1
  # Resolve initial points above the mount before enabling Cloth. Do not
  # modify native output after simulation to make it appear collision-free.
  for row in range(1,19):
   for col in range(15):
    x=initial[row,col];hit=horse_tree.ray_cast(Vector((x[0],x[1],3.2)),Vector((0,0,-1)))
    if hit[0] is not None and x[2]<hit[0].z+GAP:
     initial[row,col,2]=hit[0].z+GAP;fit_count+=1
  self.rest=dense(initial.reshape(-1,3))
  faces=[(r*COLS+c,r*COLS+c+1,(r+1)*COLS+c+1,(r+1)*COLS+c) for r in range(ROWS-1) for c in range(COLS-1)]
  self.ob=mesh('Cataphract_Native_Cloth_Cloak_R1',self.rest.tolist(),faces,sc.tt)
  self.ob['team_colour']=1;self.ob.data.materials.append(p.cloak.mat)
  uv=self.ob.data.uv_layers.new(name='Cloak_wool')
  for f in self.ob.data.polygons:
   for li in f.loop_indices:
    r,c=divmod(self.ob.data.loops[li].vertex_index,COLS);uv.data[li].uv=(c/(COLS-1),1-r/(ROWS-1))
  # Capture exact source collider surfaces and pin motion for each idle phase.
  rider=[o for o in p.st.body if not o.hide_render]+[torso]
  # The visible source horse contains inward normals on some skin islands.
  # Use its existing outward-normal skin proxy for native physical collision.
  horse_proxy=bpy.data.objects['Kenchoo_Barding_Collider']
  horse=[horse_proxy,p.st.tack]+armor.objects
  groups={'Rider_torso_helmet_limbs':rider,'Horse_barding_saddle':horse,'Shield':[p.shield.obj],'Weapon_reins':[p.st.mace,p.st.reins]}
  samples={k:[] for k in groups};topology={};pin_samples=[];brooch_samples=[];field_binding={}
  reduced=[]  # Physical armor now uses its actual dense, fitted surface.
  for phase in range(1,13):
   show(p,armor,phase)
   for name,obs in groups.items():
    if name in ('Rider_torso_helmet_limbs','Horse_barding_saddle'):
     source,source_tris=join(obs)
     if phase==1:
      q,t=exterior_field(obs,'back' if name=='Rider_torso_helmet_limbs' else 'top')
      kd=KDTree(len(source))
      for k,v in enumerate(source):kd.insert(Vector(v),k)
      kd.balance();indices=[];weights=[]
      for v in q:
       near=kd.find_n(Vector(v),4);indices.append([hit[1] for hit in near])
       w=1/np.maximum([hit[2] for hit in near],.001)**2;weights.append(w/w.sum())
      field_binding[name]=(q.copy(),t.copy(),source.copy(),np.array(indices),np.array(weights))
     else:
      reference,t,source0,indices,weights=field_binding[name]
      assert source.shape==source0.shape
      q=reference+np.sum((source[indices]-source0[indices])*weights[:,:,None],axis=1)
    else:q,t=join(obs)
    if name in topology:
     # Blender may choose the other diagonal of a deforming quad. Freeze the
     # first triangulation over its unchanged indexed vertices for the driver.
     assert q.shape==samples[name][0].shape and t.shape==topology[name].shape,('changing collider topology',name)
    else:topology[name]=t
    samples[name].append(q)
   current=np.array([list(v.co) for v in p.cloak.obj.data.vertices])
   pins=dense(initial.reshape(-1,3)).reshape(ROWS,COLS,3)
   # Only sewn top-edge targets move. The solver handles the rest of the cloak.
   change=dense((current-original)).reshape(ROWS,COLS,3)
   pins[0]+=change[0]
   pin_samples.append(pins.reshape(-1,3));brooch_samples.append(p.cloak.brooch.matrix_basis.copy())
  for m,l in reduced:m.levels=l
  show(p,armor,1)
  sampled_keys(self.ob,pin_samples,'Sewn_top_edge')
  # A draped starting shape is not a tailoring pattern. Native Cloth otherwise
  # treats compressed folds in the old Python surface as tiny rest springs.
  top_arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(anchors,axis=0),axis=1))];top_length=float(top_arc[-1])
  self.pattern=np.array([((top_arc[c]-top_length*.5)*(1-r/(ROWS-1))+(c/(COLS-1)-.5)*r/(ROWS-1),0,-1.17*r/(ROWS-1))
                        for r in range(ROWS) for c in range(COLS)])
  flat=self.ob.shape_key_add(name='Tailored_flat_rest_pattern');flat.data.foreach_set('co',self.pattern.ravel());flat.value=0
  reference=mesh('Cataphract_Cloak_Flat_Pattern_Reference',self.pattern.tolist(),faces)
  reference.hide_render=True;reference.hide_viewport=True
  pin=self.ob.vertex_groups.new(name=f'Sewn_top_edge_{COLS}_vertices');pin.add(list(range(COLS)),1.,'REPLACE')
  cloth=self.ob.modifiers.new('Native_Blender_Cloth_no_wind','CLOTH');self.cloth=cloth;s=cloth.settings
  # Blender assigns this mass to EACH vertex (cloth.cc), not the whole cape.
  # Keep physical garment mass independent of simulation tessellation.
  s.quality=8;s.mass=.9/len(self.rest);s.air_damping=.03;s.rest_shape_key=flat;s.use_dynamic_mesh=False
  s.tension_stiffness=80;s.compression_stiffness=80;s.shear_stiffness=60;s.bending_stiffness=1.0
  s.tension_damping=1;s.compression_damping=1;s.shear_damping=1;s.bending_damping=.1
  s.bending_stiffness=.0001;s.bending_damping=.001;s.goal_default=0
  s.vertex_group_mass=pin.name;s.pin_stiffness=1
  s.effector_weights.wind=0;s.effector_weights.turbulence=0;s.effector_weights.all=1;s.effector_weights.gravity=1
  for ob in bpy.context.scene.objects:
   if ob.field and ob.field.type!='NONE':ob.field.type='NONE'
  co=cloth.collision_settings;co.use_collision=True;co.distance_min=.012;co.collision_quality=4
  co.use_self_collision=True;co.self_distance_min=.003;co.self_friction=5
  co.impulse_clamp=.15;co.self_impulse_clamp=.15
  seam=self.ob.vertex_groups.new(name='Sewn_seam_contact_exclusion');seam.add(list(range(2*COLS)),1,'REPLACE')
  co.vertex_group_object_collisions=seam.name;co.vertex_group_self_collisions=seam.name
  # Never inherit disabled Collision modifiers from a frozen review.
  for ob in list(bpy.context.scene.objects):
   for m in ob.modifiers:
    if m.type=='COLLISION':m.show_viewport=False;m.show_render=False
  for name,values in samples.items():
   ob=mesh('Native_cloak_collider_'+name,values[0].tolist(),topology[name].tolist())
   # Open back/top sheets have an explicit anatomical outward orientation.
   # Recalculating normals on an open grid can reverse that intended side.
   if name not in ('Rider_torso_helmet_limbs','Horse_barding_saddle'):
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
   ob.hide_render=True;ob.display_type='WIRE';sampled_keys(ob,values,name)
   collision=ob.modifiers.new('Enabled_native_cloak_collision','COLLISION')
   collision.show_viewport=collision.show_render=True
   ob.collision.thickness_outer=.006;ob.collision.thickness_inner=.002
   ob.collision.damping=.6;ob.collision.cloth_friction=8
   ob.collision.use_culling=True;ob.collision.use_normal=True
   self.proxy.append(ob)
  p.cloak.obj.hide_render=True
  thick=self.ob.modifiers.new('Wool_thickness_after_physics','SOLIDIFY');thick.thickness=.002;thick.offset=0
  smooth=self.ob.modifiers.new('Cloak_surface_smoothing','SUBSURF');smooth.levels=smooth.render_levels=2
  self.report={'solver':'Blender 4.4 native CLOTH modifier','vertices':len(self.rest),'quads':len(faces),'pinned_vertices':COLS,'fps':FPS,
   'cycle_frames':PERIOD,'cycle_seconds':1.8,'settle_cycles':SETTLE_CYCLES,'wind':0,'turbulence':0,'external_effectors':0,'gravity':-9.81,
   'initial_anchor_adjustment_mm':float(np.linalg.norm(delta,axis=1).max()*1000),'initial_back_layout_fit_vertices':fit_count,
   'post_bake_fit':False,'self_collision':True,'collision_normals':'outward ray-sampled back/top contact sheets, current armor outer surface',
   'collision_seam_excluded_vertices':2*COLS,'collision_proxy_type':'exterior back/top height meshes; shield/weapon direct meshes',
   'field_motion':'fixed reference topology, four-nearest-source displacement weights; no ray hit/miss popping',
   'flat_pattern_top_width_m':top_length,'flat_pattern_length_m':1.17,'rest_shape_key':'Tailored_flat_rest_pattern',
   'garment_total_mass_kg':float(s.mass*len(self.rest)),'flat_pattern_top_spacing':'measured sewn seam arc lengths',
   'colliders':[{ 'name':o.name,'vertices':len(o.data.vertices),'triangles':len(o.data.polygons),
       'enabled':all(m.show_viewport and m.show_render for m in o.modifiers if m.type=='COLLISION'),
       'source_members':[q.name for q in groups[o.name.replace('Native_cloak_collider_','')]]} for o in self.proxy]}
  self.report['settings']={'quality':s.quality,'mass':s.mass,'air_damping':s.air_damping,'tension_stiffness':s.tension_stiffness,
   'compression_stiffness':s.compression_stiffness,'shear_stiffness':s.shear_stiffness,'bending_stiffness':s.bending_stiffness,
   'tension_damping':s.tension_damping,'shear_damping':s.shear_damping,'bending_damping':s.bending_damping,
   'collision_quality':co.collision_quality,'distance_min':co.distance_min,'self_distance_min':co.self_distance_min}
  for row in self.report['colliders']:
   vals=np.array(samples[row['name'].replace('Native_cloak_collider_','')])
   row['captured_motion_mm']=float(np.linalg.norm(vals-vals[0],axis=2).max()*1000)
  self.report['interpolation']='Native linear shape-key F-curves; 12 complete source samples per cycle'
  self.cache=None;self.brooch_samples=brooch_samples;self.initial=original

 def bake(self):
  scene=bpy.context.scene;scene.render.fps=FPS;scene.use_gravity=True;scene.gravity=(0,0,-9.81)
  start=1+SETTLE_CYCLES*PERIOD;end=start+PERIOD
  self.cloth.point_cache.frame_start=1;self.cloth.point_cache.frame_end=end
  disabled=[]
  for m in self.ob.modifiers:
   if m.type!='CLOTH':disabled.append((m,m.show_viewport));m.show_viewport=False
  raw=[]
  for f in range(1,end+1):
   if (self.out/'_work/cancel_native_bake').exists():raise RuntimeError('Cancelled this candidate bake')
   scene.frame_set(f);bpy.context.view_layer.update()
   e=self.ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
   q=np.array([list(v.co) for v in me.vertices]);e.to_mesh_clear()
   assert q.shape==self.rest.shape and np.isfinite(q).all(),(f,q.shape)
   if f>=start:raw.append(q)
   if f%PERIOD==1:print('## native cloak cycle',f,len(raw),flush=True)
  self.raw=np.array(raw);self.cache=self.raw[:-1].copy()
  edges=np.array([list(e.vertices) for e in self.ob.data.edges]);length=np.linalg.norm(self.pattern[edges[:,0]]-self.pattern[edges[:,1]],axis=1)
  actual=np.linalg.norm(self.raw[:,edges[:,0]]-self.raw[:,edges[:,1]],axis=2)
  self.report.update(raw_loop_join_mm=float(np.linalg.norm(self.raw[-1]-self.raw[0],axis=1).max()*1000),
   max_step_mm=float(np.linalg.norm(np.diff(self.raw,axis=0),axis=2).max()*1000),
   edge_ratio_min=float((actual/length).min()),edge_ratio_max=float((actual/length).max()),
   minimum_height_m=float(self.raw[:,:,2].min()),post_bake_loop_correction_mm=0,
   raw_cache_sha256=hashlib.sha256(self.raw.tobytes()).hexdigest())
  np.savez_compressed(self.out/'_work/native_cloak_idle_raw.npz',raw=self.raw,rest=self.rest,pattern=self.pattern,report=json.dumps(self.report))
  (self.out/'native_cloth.json').write_text(json.dumps(self.report,indent=2))
  self.cloth.show_viewport=self.cloth.show_render=False
  # Frozen result does not run source pin drivers a second time.
  self.ob.shape_key_clear()
  for m,state in disabled:m.show_viewport=state
  for o in self.proxy:
   for m in o.modifiers:
    if m.type=='COLLISION':m.show_viewport=m.show_render=False
  scene.frame_set(1)
  self.display(1)
  print('## native cloak bake measurements',self.report,flush=True)
  return self.report

 def display(self,phase):
  self.show_source(self.p,self.armor,phase)
  self.p.cloak.obj.hide_render=True
  if self.cache is not None:
   self.ob.data.vertices.foreach_set('co',self.cache[(phase-1)*3].ravel());self.ob.data.update()
  # The brooch moves with the refitted right-shoulder seam, not its old socket.
  delta=Vector(self.cache[(phase-1)*3,0]-self.initial[0]) if self.cache is not None else Vector((0,0,0))
  self.p.cloak.brooch.matrix_basis.translation+=delta
  bpy.context.view_layer.update()

 def load_cache(self):
  with np.load(self.out/'_work/native_cloak_idle_raw.npz') as data:
   self.raw=data['raw'].copy();rest=data['rest'];pattern=data['pattern'];report=json.loads(str(data['report']))
  assert np.array_equal(self.rest,rest),'Cloak initial layout changed; rebake required'
  assert np.array_equal(self.pattern,pattern),'Cloth tailoring pattern changed; rebake required'
  assert report['settings']==self.report['settings'],'Native solver settings changed; rebake required'
  assert report['settle_cycles']==SETTLE_CYCLES,'Settling time changed; rebake required'
  assert report['raw_cache_sha256']==hashlib.sha256(self.raw.tobytes()).hexdigest()
  # Capture-motion inventory is independent of solver output; keep it with the
  # current reconstructed source, even for an earlier uninstrumented raw bake.
  for old,new in zip(report['colliders'],self.report['colliders']):
   assert old['name']==new['name'] and old['vertices']==new['vertices']
   old['captured_motion_mm']=new['captured_motion_mm']
  report['interpolation']=self.report['interpolation']
  report['settings']=self.report['settings']
  self.report=report;self.cache=self.raw[:-1].copy()
  self.cloth.show_viewport=self.cloth.show_render=False;self.ob.shape_key_clear()
  for o in self.proxy:
   for m in o.modifiers:
    if m.type=='COLLISION':m.show_viewport=m.show_render=False
  self.display(1)
