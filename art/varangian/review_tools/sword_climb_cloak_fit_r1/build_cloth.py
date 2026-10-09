"""Independent fitted initial garments, narrow sewn seams, fresh native cloth.
No edits to the protected R2 mesh, rig motion, mounts, materials or fingers.
"""
import bpy,bmesh,sys,json,math,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
assert sha(SOURCE)==SOURCE_SHA and not (OUT/'manifest.json').exists()
assert sha(GUARD)==GUARD_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
sc.frame_set(0);bpy.context.view_layer.update()
chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix
neck0=rig.matrix_world@rig.pose.bones['neck_01'].matrix
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];shield_world=shield.matrix_world.copy();shield_world.translation+=chest0.to_3x3()@Vector((0,0,-.020));shield.matrix_world=shield_world;bpy.context.view_layer.update()
old=[o for o in sc.objects if o.name.startswith('Sword Ladder Overnight R1 cloak | ') and not o.hide_render];assert len(old)==2
body_names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension','Overnight ladder preview only']
mail=bpy.data.objects['Varangian_Helmet_Mail'];group_names={g.index:g.name for g in mail.vertex_groups}
rigid_ids={v.index for v in mail.data.vertices if [(group_names[g.group],g.weight) for g in v.groups if g.weight>1e-6]==[('Head',1.0)]};assert len(rigid_ids)==142800
bm=bmesh.new();source_index=bm.verts.layers.int.new('Source index')
for i in sorted(rigid_ids):v=bm.verts.new(mail.data.vertices[i].co);v[source_index]=i
bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
unused=[v for v in bm.verts if not v.link_faces];bmesh.ops.delete(bm,geom=unused,context='VERTS');bm.normal_update()
me=bpy.data.meshes.new('Rigid detailed mail conservative envelope');bm.to_mesh(me);bm.free()
cap=bpy.data.objects.new('Cloth collision only | rigid Head mail envelope',me);sc.collection.objects.link(cap)
cap.parent=mail.parent;cap.matrix_parent_inverse=mail.matrix_parent_inverse.copy();cap.matrix_basis=mail.matrix_basis.copy();cap.hide_render=True
head_group=cap.vertex_groups.new(name='Head');head_group.add(list(range(len(me.vertices))),1,'REPLACE');arm=cap.modifiers.new('Exact original rigid Head skinning','ARMATURE');arm.object=rig
faces=[list(p.vertices) for p in mail.data.polygons if any(i not in rigid_ids for i in p.vertices)];indices=sorted({i for p in faces for i in p});mapping={i:j for j,i in enumerate(indices)}
me=bpy.data.meshes.new('Exact mixed-weight detailed mail collision faces');me.from_pydata([mail.data.vertices[i].co for i in indices],[],[[mapping[i] for i in p] for p in faces]);me.update()
mixed=bpy.data.objects.new('Cloth collision only | exact mixed mail',me);sc.collection.objects.link(mixed);mixed.parent=mail.parent;mixed.matrix_parent_inverse=mail.matrix_parent_inverse.copy();mixed.matrix_basis=mail.matrix_basis.copy();mixed.hide_render=True
for group in mail.vertex_groups:mixed.vertex_groups.new(name=group.name)
for i in indices:
 for g in mail.data.vertices[i].groups:mixed.vertex_groups[g.group].add([mapping[i]],g.weight,'REPLACE')
arm=mixed.modifiers.new('Exact original mixed mail skinning','ARMATURE');arm.object=rig
body_names.remove(mail.name);body_names.extend([cap.name,mixed.name])
record('mail_collision_recipe.json',dict(original_vertices=len(mail.data.vertices),original_faces=len(mail.data.polygons),rigid_Head_vertices=len(rigid_ids),envelope_vertices=len(cap.data.vertices),envelope_faces=len(cap.data.polygons),exact_mixed_vertices=len(indices),exact_mixed_faces=len(faces),method='Convex envelope of only exact Head1 bind vertices; same affine Armature/parent transform. Mixed-weight mail faces copied with exact original vertex positions and weights. Coif original retained. Original rendered mail unchanged. Convex rigid envelope coverage invariant under its identical affine transform; final actual displayed-surface contacts separately checked.'))
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@x.co for x in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();assert v and t,o.name;return v,t
def hull(v):
 bm=bmesh.new()
 for p in v:bm.verts.new(p)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.faces.ensure_lookup_table();bm.verts.ensure_lookup_table();bm.normal_update()
 tree=BVHTree.FromBMesh(bm);bm.free();return tree
# Independent convex reference for initial placement only. Simulation uses actual
# displayed meshes; neither the visible body nor its motion is inflated.
fit_trees=[]
for names in [('Varangian_Armour_Torso','Varangian_Armour_BG'),('Varangian_Helmet_Mail','Varangian_Helmet_Coif')]:
 v=[p for n in names for p in surf(bpy.data.objects[n])[0]]
 if len(names)==2 and 'Armour' in names[0]:v=[p for p in v if -.5<(chest0.inverted()@p).y<.17 and abs((chest0.inverted()@p).x)<.2]
 fit_trees.append(hull(v))
fit_trees.append(hull(surf(bpy.data.objects['Varangian_Core_sword_shield_Shield'])[0]))
garments=[];entries=[]
guard_setup=json.loads((ROOT/'art/varangian/review/sword_ladder_sheathed_r1/r2/climb_setup.json').read_text());guard_transport=Matrix(guard_setup['guard_transport'])
head0=rig.matrix_world@rig.pose.bones['Head'].matrix
receivers=[bpy.data.objects[n] for n in ('Varangian_Helmet_Coif','Varangian_Armour_Torso')];receiver_points={o.name:surf(o)[0] for o in receivers};receiver_ids=[]
kd=KDTree(sum(len(v) for v in receiver_points.values()))
for o in receivers:
 assert len(receiver_points[o.name])==len(o.data.vertices)
 for i,p in enumerate(receiver_points[o.name]):kd.insert(p,len(receiver_ids));receiver_ids.append((o,i))
kd.balance();rest_world={b.name:rig.matrix_world@b.matrix_local for b in rig.data.bones}
torso_v,torso_t=surf(bpy.data.objects['Varangian_Armour_Torso']);torso_tree=BVHTree.FromPolygons(torso_v,torso_t,all_triangles=True)
shield_v,shield_t=surf(bpy.data.objects['Varangian_Core_sword_shield_Shield']);shield_tree=BVHTree.FromPolygons(shield_v,shield_t,all_triangles=True)
for original in old:
 solid=next(m for m in original.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;bpy.context.view_layer.update()
 e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());me=bpy.data.meshes.new_from_object(e)
 seed=next(x for x in guard_setup['source_cloth'] if ('Shoulder wrap' in x['name'])==('Shoulder wrap' in original.name))
 world=[guard_transport@Vector(p) for p in seed['points']];assert len(world)==len(me.vertices);solid.show_viewport=True
 fitted=[]
 clearance=.5*abs(solid.thickness)*(1+abs(solid.offset))+.020
 for p in world:
  q=p.copy()
  if (chest0.inverted()@p).y>.13:
   local=head0.inverted()@p;axis=head0@Vector((0,local.y,0));direction=(p-axis).normalized()
   hit,normal,idx,distance=fit_trees[1].ray_cast(axis,direction,.4)
   if hit is not None and (p-axis).length<distance+clearance:q=axis+direction*(distance+clearance)
  fitted.append(q)
 # Seat the existing rear seams against the current back, in the gap ahead of
 # the slung shield. No whole-mantle inflation or shoulder-height projection.
 rear_indices=[i for i,p in enumerate(fitted) if (chest0.inverted()@p).z<-.05] if 'Shoulder wrap' in original.name else list(range(len(fitted)))
 for i in rear_indices:
  local=chest0.inverted()@fitted[i]
  origin=chest0@Vector((local.x,local.y,-.5));direction=(chest0.to_3x3()@Vector((0,0,1))).normalized()
  hits=[tree.ray_cast(origin,direction,.8) for tree in (torso_tree,fit_trees[1])]
  valid=[x for x in hits if x[0] is not None]
  if valid:
   hit=min(valid,key=lambda x:x[3])[0]
   sh=shield_tree.ray_cast(chest0@Vector((local.x,local.y,.6)),-direction,1.2)
   if sh[0] is not None:
    gap=(hit-sh[0]).dot(direction);assert gap>.013,('Body/shield space insufficient for fabric',original.name,i,gap)
    fitted[i]=(hit+sh[0])/2
   elif i<41 or 'Shoulder wrap' in original.name or (fitted[i]-hit).dot(direction)>-.014:fitted[i]=hit-direction*.014
 if 'Back mantle' in original.name:
  backward=(chest0.to_3x3()@Vector((0,0,-1))).normalized()
  for i in range(41*4):fitted[i]+=backward*(.004*(1-(i//41)/4))
 max_shift=max((p-q).length for p,q in zip(world,fitted));assert max_shift<.35,(original.name,max_shift)
 # Only the actual inner neckline and clasp anchors are sewn. Shoulder panels
 # remain free to respond to the restored two-arm motion and body collision.
 counts={}
 for p in me.polygons:
  for k in p.edge_keys:counts[k]=counts.get(k,0)+1
 boundary=set(i for edge,count in counts.items() if count==1 for i in edge)
 local=[chest0.inverted()@p for p in fitted]
 if 'Shoulder wrap' in original.name:
  assert len(fitted)==1491,'Known source panel rows must be reidentified after topology changes'
  pins=list(range(49))+list(range(735,784))
  clasp=bpy.data.objects['Chest clasp disk'].matrix_world.translation
  clasp_pins=sorted(range(len(fitted)),key=lambda i:(fitted[i]-clasp).length)[:6]
  pins=sorted(set(pins+clasp_pins))
 else:pins=[i for i in range(41) if abs(local[i].x)<.105]
 assert 4<len(pins)<len(fitted)*.3,(original.name,len(pins),len(fitted))
 for v,p in zip(me.vertices,fitted):v.co=p
 label='Shoulder wrap' if 'Shoulder wrap' in original.name else 'Back mantle'
 o=bpy.data.objects.new('Fitted climbing cloak | '+label,me);sc.collection.objects.link(o);o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
 # The neckline follows the neck; the chest clasp and mantle seam follow chest.
 targets=[]
 for i,p in enumerate(fitted):
  weights=[('spine_03',1.0)]
  if i in pins and (label!='Shoulder wrap' or i not in clasp_pins):
   _,idx,_=kd.find(p);receiver,j=receiver_ids[idx];names={g.index:g.name for g in receiver.vertex_groups};weights=[(names[g.group],g.weight) for g in receiver.data.vertices[j].groups if g.weight>1e-6]
  assert all(n in rest_world for n,w in weights),weights
  deform=sum(((rig.matrix_world@rig.pose.bones[n].matrix)@rest_world[n].inverted()*w for n,w in weights),Matrix.Identity(4)*0)
  targets.append((weights,deform.inverted()@p))
 # Use the native armature deformation as the solver's animated seam input.
 # Direct mesh-data writes during evaluation invalidated R1's cloth cache.
 arm=o.modifiers.new('Native sewn seam skinning','ARMATURE');arm.object=rig
 for bone in sorted({n for weights,bind in targets for n,w in weights}):o.vertex_groups.new(name=bone)
 for i,(weights,bind) in enumerate(targets):
  me.vertices[i].co=bind
  for bone,weight in weights:o.vertex_groups[bone].add([i],weight,'REPLACE')
 c=o.modifiers.new('Fresh native cloak cloth','CLOTH');c.show_viewport=False;c.show_render=False;s=c.settings
 s.quality=5;s.mass=.3;s.air_damping=1;s.tension_stiffness=15;s.compression_stiffness=15;s.shear_stiffness=15;s.bending_stiffness=.5;s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.5
 group=o.vertex_groups.new(name='Narrow sewn collar and clasp');group.add(pins,1,'REPLACE');s.vertex_group_mass=group.name;s.pin_stiffness=1;s.effector_weights.wind=0
 cc=c.collision_settings;cc.use_collision=True;cc.collision_quality=5;cc.distance_min=.006;cc.use_self_collision=True;cc.self_distance_min=.0015
 c.point_cache.frame_start=0;c.point_cache.frame_end=288
 sm=o.modifiers.new('Original wool thickness','SOLIDIFY')
 for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(sm,a,getattr(solid,a))
 sm.show_viewport=False;sm.show_render=False
 original.hide_render=True;original.hide_viewport=True
 entries.append(dict(name=o.name,source=original.name,points=[list(p) for p in fitted],pins=pins,original_vertex_count=len(me.vertices),initial_fit_maximum_m=max_shift,neck_pin_count=sum(any(n=='Head' for n,w in targets[i][0]) for i in pins),attachment='Nearest actual coif Head/spine skinning for neckline; chest clasp and mantle seam on spine_03',rendered_shell_clearance_m=clearance))
 garments.append((o,c,sm,arm,targets))
# Acquire exact native body/neck tracks first, while every candidate cloth is off.
track=[]
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update()
 track.append({n:(rig.matrix_world@rig.pose.bones[n].matrix).copy() for n in rest_world})
travel=track[-1]['root'].translation-track[0]['root'].translation
record('climb_setup.json',dict(source_cloth=entries,travel_world=list(travel),source_sha256=SOURCE_SHA,method='Narrow sewn neck/clasp targets, current body tracks; independent initial placement fit only. Actual meshes enabled for native collision.'))
# Extend ONLY a copied climbing action for lead-in cycles. Restore the exact
# protected original action on the final file; first-cycle body curves never change.
original_action=rig.animation_data.action;extended=original_action.copy();extended.name='Cloth solve only: two exact body cycles';rig.animation_data.action=extended
for fc in extended.fcurves:
 vals=[fc.evaluate(f) for f in range(145)];delta=vals[-1]-vals[0] if fc.data_path=='pose.bones["root"].location' else 0
 for f in range(145,289):
  cycle=min(f//144,2);phase=f-cycle*144;fc.keyframe_points.insert(f,vals[phase]+delta*cycle,options={'FAST'})
 fc.update()
 for key in fc.keyframe_points:key.interpolation='LINEAR'
for name in body_names:
 o=bpy.data.objects[name]
 if not any(m.type=='COLLISION' for m in o.modifiers):o.modifiers.new('Fitted cloak actual surface collision','COLLISION')
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=True;m.show_render=True
 o.collision.thickness_outer=.003;o.collision.thickness_inner=.001;o.collision.cloth_friction=5;o.collision.use_culling=False
sc.frame_start=0;sc.frame_end=288;sc.gravity=(0,0,-9.81);sc.frame_set(0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Native_Cloth_Setup_R1.blend'),compress=False)
# Reject fixed seam collisions on actual displayed surfaces before an expensive
# solve. Free input contact is recorded separately and still requires final review.
preflight_bodies={n:BVHTree.FromPolygons(*surf(bpy.data.objects[n]),all_triangles=True) for n in ('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Shield')}
preflight=[]
for o,c,sm,arm,targets in garments:
 sm.show_viewport=True;bpy.context.view_layer.update();v,t=surf(o);tree=BVHTree.FromPolygons(v,t,all_triangles=True);N=len(o.data.vertices);pins=set(next(x['pins'] for x in entries if x['name']==o.name))
 for name,body in preflight_bodies.items():
  pairs=tree.overlap(body);fixed=sum(all(i%N in pins for i in t[j]) for j,_ in pairs)
  pin_hits=[]
  for i in pins:
   hit,normal,index,distance=body.find_nearest(v[i]);signed=(v[i]-hit).dot(normal)
   if distance<.003:pin_hits.append(dict(index=i,nearest_distance=distance,signed_distance=signed))
  preflight.append(dict(garment=o.name,body=name,triangle_pairs=len(pairs),fully_pinned_pairs=fixed,pinned_point_failures=pin_hits))
 sm.show_viewport=False
record('initial_contact_checks.json',dict(rows=preflight,setup_sha256=sha(OUT/'Native_Cloth_Setup_R1.blend'),limits='All actual rendered shell triangles before native solve; fully sewn contacts reject the input.'))
assert not any(x['fully_pinned_pairs'] or x['pinned_point_failures'] for x in preflight),('Fixed seam still intersects actual body',preflight)
for o,c,sm,target,targets in garments:c.show_viewport=True;c.show_render=True
samples={o.name:[] for o,_,_,_,_ in garments};start=time.time()
for f in range(289):
 cycle=min(f//144,2);phase=f-cycle*144
 sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for o,c,sm,target,targets in garments:
  e=o.evaluated_get(dg);m=e.to_mesh();points=[e.matrix_world@p.co for p in m.vertices];e.to_mesh_clear()
  radius=max((p-(track[phase]['spine_03'].translation+travel*cycle)).length for p in points)
  if not math.isfinite(radius) or radius>2.5:
   record('cloth_failure.json',dict(frame=f,garment=o.name,maximum_radius=radius));raise RuntimeError('Native cloth diverged')
  pins=next(e['pins'] for e in entries if e['name']==o.name)
  pin_error=max((points[i]-(sum((track[phase][n]@rest_world[n].inverted()@targets[i][1]*w for n,w in targets[i][0]),Vector())+travel*cycle)).length for i in pins)
  if pin_error>.04:
   record('cloth_failure.json',dict(frame=f,garment=o.name,pin_error_m=pin_error,reason='Sewn output not following current native target'))
   raise RuntimeError('Native seam tracking failed; preserve trial')
  if f>=144:samples[o.name].append([list(p-travel) for p in points])
 if f%10==0:print('FRESH_CLOTH',f,'elapsed',round(time.time()-start,1),flush=True)
record('raw_native_samples.json',dict(source_sha256=SOURCE_SHA,simulated_frames=[0,288],selected_cycle=[144,288],samples=samples,travel_world=list(travel),method='Actual native Blender Cloth output, no post-solve geometric fitting.'))
rig.animation_data.action=original_action
for o,c,sm,arm,targets in garments:
 o.modifiers.remove(c);o.modifiers.remove(arm);o.shape_key_clear();o.vertex_groups.clear();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
 basis=o.shape_key_add(name='Native cloth basis')
 for v,p in zip(basis.data,samples[o.name][0]):v.co=p
 for f,points in enumerate(samples[o.name]):
  k=o.shape_key_add(name=f'Native cloth {f:03}')
  for v,p in zip(k.data,points):v.co=p
  k.value=0;k.keyframe_insert('value',frame=f-1);k.value=1;k.keyframe_insert('value',frame=f);k.value=0;k.keyframe_insert('value',frame=f+1)
 for fc in o.data.shape_keys.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
 sm.show_viewport=True;sm.show_render=True
 o['motion_method']='Fresh native gravity cloth, narrow sewn neckline and chest clasp, current body/gear contacts, settled second cycle.'
for o in sc.objects:
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=False;m.show_render=False
sc.frame_start=0;sc.frame_end=144;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update()
candidate=OUT/f'Varangian_Sword_Climb_Fitted_Cloak_{REVISION.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
record('manifest.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=candidate.name,candidate_sha256=sha(candidate),frames=[0,144],fps=30,cloth='Fresh native solve, pending complete contact/loop/visual review',ground_shadow=False,shield_back_clearance_m=.020,author_review='pending',protected='Exact R2 rig action, all original meshes, material graphs, decoded images, sword/sheath mounts and40 finger bases. Shield gets20mm back clearance for cloth, no size/shape/paint changes.'))
record('cloth_receipt.json',dict(settings=dict(quality=5,mass=.3,air_damping=1,tension=15,compression=15,shear=15,bending=.5,collision_margin=.006,self_margin=.0015),actual_collision_objects=body_names,seams=entries,simulated_frames=[0,288],retained_frames=[144,288],seconds=time.time()-start))
print('FRESH_CLOTH_CANDIDATE_READY',flush=True)
