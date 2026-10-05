"""Actual Blender Cloth: heavy barding, wind-driven cloak and pinned plume.

All motion targets/collision meshes come from the captured full native canter.
No output pushout, hand deformation or invented secondary sine animation.
"""
import bpy,bmesh,json,math,sys,os,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import colors,gear_kit as gk,common as c
meta=json.loads((H/'capture_receipt.json').read_text());cache=np.load(W/'capture.npz')
bpy.ops.wm.open_mainfile(filepath=str(W/'Captured_Canter_R53.blend'))
scene=bpy.context.scene;scene.render.fps=40;scene.use_gravity=True;scene.gravity=(0,0,-9.81)
scene.render.threads=2
PERIOD=32;SETTLE=int(os.environ.get('CAT_HEAVY_SETTLE','8'));END=1+(SETTLE+1)*PERIOD
for ob in scene.objects:
 for m in ob.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
 if ob.field and ob.field.type!='NONE':ob.field.type='NONE'
cam=gk.ensure_camera('Cataphract_Heavy_R50_Review')
gk.aim_camera(cam,Vector((0,-.02,1.28)),(-.72,.7,-.24),3.45)
(W/'review').mkdir(exist_ok=True)
gk.render_png(cam,W/'review/team_before.png',(640,640))
palette=colors.apply('red')
gk.render_png(cam,W/'review/team_after.png',(640,640))
(H/'palette_receipt.json').write_text(json.dumps(palette,indent=2))

def collection(name):
 co=bpy.data.collections.new(name);scene.collection.children.link(co);return co
HORSE=collection('R50_Horse_Collision');CAPECOL=collection('R50_Cloak_Collision');HELMET=collection('R50_Plume_Collision')

def mesh(name,q,faces):
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(q,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 return ob

def shape_cycle(ob,samples):
 ob.shape_key_add(name='Basis')
 for i,q in enumerate(samples):
  key=ob.shape_key_add(name=f'Native_Walk_{i:02d}');key.data.foreach_set('co',q.ravel())
  knots={1:0.,33:0.}
  if i==0:knots.update({1:1.,2:0.,32:0.,33:1.})
  else:knots.update({i:0.,i+1:1.,i+2:0.})
  for frame,value in sorted(knots.items()):key.value=value;key.keyframe_insert('value',frame=frame)
  key.value=0
 for fc in ob.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')

def add_collision(ob,col):
 col.objects.link(ob);mod=ob.modifiers.new('R50_Enabled_Native_Collision','COLLISION')
 mod.show_viewport=mod.show_render=True
 ob.collision.thickness_outer=.009;ob.collision.thickness_inner=.002
 ob.collision.damping=.8;ob.collision.cloth_friction=6
 ob.collision.use_culling=False;ob.collision.use_normal=False

proxy={}
for name,faces in meta['collider_faces'].items():
 q=cache['collider_'+name]
 ob=mesh('R50_Collider_'+name,q[0].tolist(),faces);ob.hide_render=True;ob.display_type='WIRE'
 shape_cycle(ob,q);proxy[name]=ob
 if name in ['Horse','Rider','Saddle']:add_collision(ob,HORSE);CAPECOL.objects.link(ob)
 else:add_collision(ob,HELMET);CAPECOL.objects.link(ob)

def tree(q,faces):return BVHTree.FromPolygons(q.tolist(),faces,all_triangles=False)
horse_tree=tree(cache['collider_Horse'][0],meta['collider_faces']['Horse'])
def initial_fit(q,kind,pinned):
 """Only fit the INITIAL layout; native solver owns all final samples."""
 out=q.copy();count=0;largest=0.
 for i,x in enumerate(q):
  near=horse_tree.find_nearest(Vector(x))
  if near[0] is None:continue
  p,n,_,dist=near;v=Vector(x)-p
  if v.dot(n)<.026:
   candidate=np.array(p+n*.030)
   # The armor collar is a sewn rest region; don't pull it across the horse.
   change=np.linalg.norm(candidate-x)
   if change<.24:out[i]=candidate;count+=1;largest=max(largest,change)
 return out,{'adjusted_initial_vertices':count,'initial_adjustment_max_m':largest,'post_bake_pushout':False}

bpy.ops.object.effector_add(type='WIND',location=(0,-2,1.2))
wind=bpy.context.object;wind.name='R50_Steady_Headwind_No_Noise'
wind.field.strength=.15;wind.field.noise=0.0
wind.rotation_euler=Vector((0,1,0)).to_track_quat('Z','Y').to_euler()
wind['direction']='horse front (-Y) toward hindquarters (+Y)';wind['no_turbulence']=True

garments={};reports={};native_inputs={}
for source_name in meta['armor']+meta['cloth']:
 template=bpy.data.objects[meta['templates'][source_name]]
 ob=template.copy();ob.data=template.data.copy();ob.name='R50_Physics_'+source_name;scene.collection.objects.link(ob)
 ob.hide_render=False;ob.hide_viewport=False;ob.parent=None;ob.matrix_world=Matrix.Identity(4)
 for m in list(ob.modifiers):ob.modifiers.remove(m)
 q=cache['cloth_'+source_name]
 armor=source_name in meta['armor'];plume=source_name=='Cataphract_Plume'
 pin_name='R50_Upper_Sewn_Attachment' if armor else 'R50_Plume_Root' if plume else 'Sewn_top_edge_15_vertices'
 if armor:
  source_group=ob.vertex_groups.get('R15_Upper_Armor_Attachment' if 'Front' in source_name else 'Full_upper_barding')
  assert source_group is not None
  eligible=[v.index for v in ob.data.vertices if any(g.group==source_group.index and g.weight>.5 for g in v.groups)]
  assert len(eligible)>15,('Empty upper attachment',source_name)
  cutoff=float(np.quantile(q[0,eligible,2],.50))
  upper=ob.vertex_groups[pin_name];upper.remove(list(range(len(q[0]))))
  for i in eligible:
   w=1. if q[0,i,2]>=cutoff else .08 if q[0,i,2]>cutoff-.025 else 0.
   if w:upper.add([i],w,'REPLACE')
 assert ob.vertex_groups.get(pin_name),('Missing native sewing region',source_name)
 group=ob.vertex_groups[pin_name];pinned={v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>=.99 for g in v.groups)}
 assert len(pinned)>5,(source_name,len(pinned))
 # Lamellar has many tied rows, unlike a free wool sheet. A weak distributed
 # guide represents that suspension without replacing the collision solver.
 # Plume bundles likewise retain weak root-relative support along their spine.
 for v in ob.data.vertices:
  if v.index not in pinned:group.add([v.index],.35 if armor or plume else .16,'REPLACE')
 topology_note={}
 if 'Hind_Quarter_Armor' in source_name:
  # Refine only the sewn crown. Its coarse quads span up to 16 cm; clear
  # corners do not imply a clear polygon across the moving shoulder bulge.
  bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
  layers=[bm.verts.layers.float_vector.new(f'R50_Captured_Phase_{i:02d}') for i in range(32)]
  for v in bm.verts:
   for i,layer in enumerate(layers):v[layer]=Vector(q[i,v.index])
  sew_edges=[e for e in bm.edges if all(v.index in pinned for v in e.verts)]
  old_count=len(bm.verts);assert len(sew_edges)>100
  bmesh.ops.subdivide_edges(bm,edges=sew_edges,cuts=2,use_grid_fill=True)
  bm.verts.ensure_lookup_table();bm.verts.index_update()
  q=np.array([[list(v[layer]) for v in bm.verts] for layer in layers])
  assert np.isfinite(q).all() and q[:,:,2].min()>.1, 'Target layers failed to interpolate'
  for layer in layers:bm.verts.layers.float_vector.remove(layer)
  bm.to_mesh(ob.data);bm.free();ob.data.update()
  actual=np.array([list(v.co) for v in ob.data.vertices]);assert np.max(np.abs(actual-q[0]))<1e-5
  pinned={v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>=.99 for g in v.groups)}
  topology_note={'original_vertices':old_count,'simulation_vertices':len(q[0]),'refinement':'Two cuts on sewn-crown edges only; UVs and native per-phase targets interpolate, lower curtains unchanged.'}
 if armor:
  # Freeze sewn-panel diagonals before fitting and Cloth. Deformed quads
  # otherwise tessellate differently in the input BVH and final render.
  bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
  fixed=[face for face in bm.faces if all(v.index in pinned for v in face.verts)]
  bmesh.ops.triangulate(bm,faces=fixed,quad_method='FIXED',ngon_method='EAR_CLIP')
  bm.to_mesh(ob.data);bm.free();ob.data.update()
  topology_note['fully_sewn_panels_triangulated_before_fit']=True
 initial=q[0].copy();fit={}
 if armor:initial,fit=initial_fit(initial,'armor',pinned)
 elif not plume:
  # Lay the existing garment over the upper horse/armor contact surfaces.
  # Keep sewn neck/shoulder locations, and only correct its starting layout.
  top_trees=[horse_tree]+[tree(cache['cloth_'+n][0],meta['topology'][n]) for n in meta['armor']]
  for i,x in enumerate(initial):
   if i<30 or x[2]>1.65:continue
   hits=[t.ray_cast(Vector((x[0],x[1],3.0)),Vector((0,0,-1))) for t in top_trees]
   zs=[hit[0].z for hit in hits if hit[0] is not None]
   if zs and x[2]<max(zs)+.035:initial[i,2]=max(zs)+.035
  fit={'initial_fitted_to_horse_armor':True,'post_bake_pushout':False}
 ob.data.vertices.foreach_set('co',initial.ravel());ob.data.update()
 # All native target displacements stay exactly captured. Only pin regions
 # use these targets; unpinned vertices are advanced by actual Cloth.
 targets=q+(initial-q[0])[None,:,:]
 if armor:
  # The sewn crown must be outside the actual moving hind shoulder as well.
  # Cloth cannot move a fully pinned vertex out of a collider. This is an
  # INPUT attachment fit at every native phase, never an output pushout.
  anchor_max=0.;anchor_count=0
  for phase in range(32):
   ht=tree(cache['collider_Horse'][phase],meta['collider_faces']['Horse'])
   for i in pinned:
    pos=Vector(targets[phase,i]);near=ht.find_nearest(pos)
    if near[0] is None:continue
    p,n,_,dist=near
    if (pos-p).dot(n)<.05:
     fitpos=np.array(p+n*.055);shift=float(np.linalg.norm(fitpos-targets[phase,i]))
     assert shift<.12,('Invalid sewing fit',source_name,phase,i,shift)
     targets[phase,i]=fitpos;anchor_count+=1;anchor_max=max(anchor_max,shift)
    if 'Hind' in source_name:
     # The horse has overlapping body/upper-leg surfaces. Nearest-point fitting
     # can choose a buried body surface; take the topmost vertical intersection
     # for this upper crown so it sits outside the complete skin envelope.
     pos=targets[phase,i]
     hit=ht.ray_cast(Vector((float(pos[0]),float(pos[1]),3.0)),Vector((0,0,-1)))
     if hit[0] is not None and hit[0].z+.055>pos[2]:
      shift=float(hit[0].z+.055-pos[2]);assert shift<.15,('Crown envelope fit too large',phase,i,shift)
      targets[phase,i,2]=hit[0].z+.055;anchor_count+=1;anchor_max=max(anchor_max,shift)
  initial=targets[0].copy();ob.data.vertices.foreach_set('co',initial.ravel());ob.data.update()
  fit.update({'moving_sewn_target_fits':anchor_count,'moving_sewn_target_max_shift_m':anchor_max,'target_clearance_m':.055})
 if armor:
  import fit_sewn_envelope
  fit['sewn_face_envelope']=fit_sewn_envelope.fit(targets,ob,pinned,cache['collider_Horse'],meta['collider_faces']['Horse'])
 shape_cycle(ob,targets)
 native_inputs[source_name]=targets
 mod=ob.modifiers.new('R50_Native_Heavy_Cloth' if armor else 'R50_Native_Plume_Cloth' if plume else 'R50_Native_Wind_Cloak','CLOTH')
 s=mod.settings;mass=7.5 if armor else .09 if plume else .9
 s.quality=16;s.mass=mass/len(initial);s.air_damping=3 if armor else .08
 s.tension_stiffness=2500 if armor else 100 if plume else 80
 s.compression_stiffness=2500 if armor else 100 if plume else 80
 s.shear_stiffness=1500 if armor else 60 if plume else 45
 s.bending_stiffness=80 if armor else .3 if plume else .08
 s.tension_damping=30 if armor else 3;s.compression_damping=30 if armor else 3
 s.shear_damping=30 if armor else 6;s.bending_damping=30 if armor else 3
 s.goal_default=0;s.goal_min=0;s.goal_max=1;s.goal_friction=8 if armor else 4
 s.vertex_group_mass=pin_name;s.pin_stiffness=25
 # Use the fitted source's real rest metric; the historical flat pattern had
 # individual edges up to 88% longer than this mounted garment's fitted seams.
 if plume:
  s.use_internal_springs=True;s.internal_tension_stiffness=80;s.internal_compression_stiffness=80
  s.internal_spring_max_length=.085;s.internal_spring_max_diversion=math.radians(70)
 s.effector_weights.wind=.03 if armor else .65 if plume else .45
 s.effector_weights.turbulence=0;s.effector_weights.gravity=1
 co=mod.collision_settings;co.use_collision=True;co.collision_quality=8
 co.distance_min=.018 if armor else .009 if plume else .012
 co.use_self_collision=not plume;co.self_distance_min=.002
 co.self_friction=8;co.impulse_clamp=0;co.self_impulse_clamp=0
 co.collection=HORSE if armor else HELMET if plume else CAPECOL
 exclusion=ob.vertex_groups.new(name='R50_Sewn_Contact_Exclusion');exclusion.add(sorted(pinned),1.,'REPLACE')
 co.vertex_group_object_collisions=exclusion.name;co.vertex_group_self_collisions=exclusion.name
 mod.point_cache.frame_start=1;mod.point_cache.frame_end=END
 garments[source_name]=(ob,mod)
 if armor:
  # Cloak contacts the actual simulated armor, not a frozen proxy bake.
  add_collision(ob,CAPECOL)
 for p in ob.data.polygons:p.use_smooth=True
 bpy.data.objects[source_name].hide_render=True
 reports[source_name]={'vertices':len(initial),'pinned_vertices':len(pinned),'topology':topology_note,'distributed_goal_weight':.35 if armor or plume else .16,'total_mass_kg':mass,'mass_per_vertex':s.mass,'bending_stiffness':s.bending_stiffness,'bending_damping':s.bending_damping,'structural_stiffness':s.tension_stiffness,'wind_weight':s.effector_weights.wind,'collision_collection':co.collection.name,'collision_quality':co.collision_quality,'collision_gap':co.distance_min,'self_collision':co.use_self_collision,'initial_fit':fit}

# New native garment surfaces replace obsolete independently skinned trim.
# Render-stage edge strips will follow the exact simulated garment border.
hidden=[]
for o in scene.objects:
 if o.hide_render or o.type!='MESH':continue
 if any(m.type=='SURFACE_DEFORM' and m.target and ('Quarter_Armor' in m.target.name or 'Front_Driver' in m.target.name) for m in o.modifiers):
  o.hide_render=True;hidden.append(o.name)
report={'solver':'Blender 4.4 native CLOTH, sequential scene evaluation','fps':40,'period_frames':32,'settle_cycles':SETTLE,'simulation_end':END,'wind':{'strength':.15,'world_direction':[0,1,0],'noise':0,'turbulence':0},'garments':reports,'hidden_old_independent_trims':hidden,'collider_sources':meta['collider_sources'],'post_bake_fitting':False,'status':'baking; not reviewed or installed'}
(H/'physics_settings.json').write_text(json.dumps(report,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Physics_Setup_R53.blend'),compress=True)
np.savez_compressed(W/'physics_input.npz',**native_inputs)
if '--setup-only' in sys.argv:
 print('## native setup only; inspect sewing targets before simulation',flush=True)
 sys.exit(0)
raw={n:[] for n in garments}
start=1+SETTLE*PERIOD
for frame in range(1,END+1):
 scene.frame_set(frame);bpy.context.view_layer.update()
 for n,(ob,mod) in garments.items():
  e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
  q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
  assert q.shape==native_inputs[n][0].shape and np.isfinite(q).all(),('Invalid native cloth',n,frame,q.shape)
  if frame>=start:raw[n].append(q)
 if (frame-1)%32==0:print('## heavy native cycle',int((frame-1)/32),frame,'of',END,flush=True)
data={n:np.array(v) for n,v in raw.items()}
np.savez_compressed(W/'native_physics_raw.npz',**data)
for n,values in data.items():
 ob,mod=garments[n];mod.show_viewport=mod.show_render=False
 ob.shape_key_clear();ob.data.vertices.foreach_set('co',values[0].ravel());ob.data.update()
 reports[n]['raw_loop_join_mm']=float(np.linalg.norm(values[-1]-values[0],axis=1).max()*1000)
 reports[n]['maximum_frame_step_mm']=float(np.linalg.norm(np.diff(values,axis=0),axis=2).max()*1000)
 reports[n]['raw_bbox_m']=[values.min(axis=(0,1)).tolist(),values.max(axis=(0,1)).tolist()]
 reports[n]['output_object']=ob.name
for o in proxy.values():
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
for ob,mod in garments.values():
 for m in ob.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
scene.frame_set(1)
report['status']='native output complete; collision/visual review pending; not installed'
(H/'physics_settings.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Physics_Baked_R53.blend'),compress=True)
print('## heavy native bake complete',json.dumps({n:reports[n]['raw_loop_join_mm'] for n in reports}),flush=True)
