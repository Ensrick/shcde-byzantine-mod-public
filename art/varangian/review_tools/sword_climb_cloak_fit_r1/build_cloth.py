"""Independent fitted initial garments, narrow sewn seams, fresh native cloth.
No edits to the protected R2 mesh, rig motion, mounts, materials or fingers.
"""
import bpy,bmesh,sys,json,math,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
assert sha(SOURCE)==SOURCE_SHA and not (OUT/'manifest.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
sc.frame_set(0);bpy.context.view_layer.update()
chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix
neck0=rig.matrix_world@rig.pose.bones['neck_01'].matrix
old=[o for o in sc.objects if o.name.startswith('Sword Ladder Overnight R1 cloak | ') and not o.hide_render];assert len(old)==2
body_names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension','Overnight ladder preview only']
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
 if len(names)==2 and 'Armour' in names[0]:v=[p for p in v if (chest0.inverted()@p).y>-.25]
 fit_trees.append(hull(v))
fit_trees.append(hull(surf(bpy.data.objects['Varangian_Core_sword_shield_Shield'])[0]))
garments=[];entries=[]
for original in old:
 solid=next(m for m in original.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;bpy.context.view_layer.update()
 e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());me=bpy.data.meshes.new_from_object(e);world=[e.matrix_world@x.co for x in me.vertices];solid.show_viewport=True
 fitted=[]
 for p in world:
  q=p.copy()
  for iteration in range(5):
   for tree in fit_trees:
    hit,normal,idx,distance=tree.find_nearest(q)
    signed=(q-hit).dot(normal)
    if signed<.009 and distance<.14:q+=normal*(.009-signed)
  fitted.append(q)
 max_shift=max((p-q).length for p,q in zip(world,fitted));assert max_shift<.22,(original.name,max_shift)
 # Only the actual inner neckline and clasp anchors are sewn. Shoulder panels
 # remain free to respond to the restored two-arm motion and body collision.
 counts={}
 for p in me.polygons:
  for k in p.edge_keys:counts[k]=counts.get(k,0)+1
 boundary=set(i for edge,count in counts.items() if count==1 for i in edge)
 local=[chest0.inverted()@p for p in fitted]
 if 'Shoulder wrap' in original.name:
  pins=[i for i in boundary if local[i].y>.15 and math.hypot(local[i].x,local[i].z)<.21]
  clasp=bpy.data.objects['Chest clasp disk'].matrix_world.translation
  clasp_pins=sorted(range(len(fitted)),key=lambda i:(fitted[i]-clasp).length)[:6]
  pins=sorted(set(pins+clasp_pins))
 else:pins=[i for i in range(len(fitted)) if local[i].y>max(p.y for p in local)-.024]
 assert 4<len(pins)<len(fitted)*.3,(original.name,len(pins),len(fitted))
 for v,p in zip(me.vertices,fitted):v.co=p
 label='Shoulder wrap' if 'Shoulder wrap' in original.name else 'Back mantle'
 o=bpy.data.objects.new('Fitted climbing cloak | '+label,me);sc.collection.objects.link(o);o.matrix_world=Matrix.Identity(4)
 # The neckline follows the neck; the chest clasp and mantle seam follow chest.
 targets=[]
 for i,p in enumerate(fitted):
  bone='neck_01' if label=='Shoulder wrap' and i in pins and i not in clasp_pins else 'spine_03'
  targets.append((bone,(neck0 if bone=='neck_01' else chest0).inverted()@p))
 # Use the native armature deformation as the solver's animated seam input.
 # Direct mesh-data writes during evaluation invalidated R1's cloth cache.
 arm=o.modifiers.new('Native sewn seam skinning','ARMATURE');arm.object=rig
 for bone in ('neck_01','spine_03'):
  indices=[i for i,t in enumerate(targets) if t[0]==bone]
  if not indices:continue
  g=o.vertex_groups.new(name=bone);g.add(indices,1,'REPLACE')
  rest_world=rig.matrix_world@rig.data.bones[bone].matrix_local
  pose_world=rig.matrix_world@rig.pose.bones[bone].matrix
  unpose=rest_world@pose_world.inverted()
  for i in indices:me.vertices[i].co=unpose@fitted[i]
 c=o.modifiers.new('Fresh native cloak cloth','CLOTH');c.show_viewport=False;c.show_render=False;s=c.settings
 s.quality=10;s.mass=.3;s.air_damping=1;s.tension_stiffness=15;s.compression_stiffness=15;s.shear_stiffness=15;s.bending_stiffness=.5;s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.5
 group=o.vertex_groups.new(name='Narrow sewn collar and clasp');group.add(pins,1,'REPLACE');s.vertex_group_mass=group.name;s.pin_stiffness=1;s.effector_weights.wind=0
 cc=c.collision_settings;cc.use_collision=True;cc.collision_quality=5;cc.distance_min=.006;cc.use_self_collision=True;cc.self_distance_min=.0015
 c.point_cache.frame_start=0;c.point_cache.frame_end=432
 sm=o.modifiers.new('Original wool thickness','SOLIDIFY')
 for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(sm,a,getattr(solid,a))
 sm.show_viewport=False;sm.show_render=False
 original.hide_render=True;original.hide_viewport=True
 entries.append(dict(name=o.name,source=original.name,points=[list(p) for p in fitted],pins=pins,original_vertex_count=len(me.vertices),initial_fit_maximum_m=max_shift,neck_pin_count=sum(targets[i][0]=='neck_01' for i in pins)))
 garments.append((o,c,sm,arm,targets))
# Acquire exact native body/neck tracks first, while every candidate cloth is off.
track=[]
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update()
 track.append({n:(rig.matrix_world@rig.pose.bones[n].matrix).copy() for n in ('spine_03','neck_01','root')})
travel=track[-1]['root'].translation-track[0]['root'].translation
record('climb_setup.json',dict(source_cloth=entries,travel_world=list(travel),source_sha256=SOURCE_SHA,method='Narrow sewn neck/clasp targets, current body tracks; independent initial placement fit only. Actual meshes enabled for native collision.'))
# Extend ONLY a copied climbing action for lead-in cycles. Restore the exact
# protected original action on the final file; first-cycle body curves never change.
original_action=rig.animation_data.action;extended=original_action.copy();extended.name='Cloth solve only: three exact body cycles';rig.animation_data.action=extended
for fc in extended.fcurves:
 vals=[fc.evaluate(f) for f in range(145)];delta=vals[-1]-vals[0] if fc.data_path=='pose.bones["root"].location' else 0
 for f in range(145,433):
  cycle=min(f//144,2);phase=f-cycle*144;fc.keyframe_points.insert(f,vals[phase]+delta*cycle,options={'FAST'})
 fc.update()
 for key in fc.keyframe_points:key.interpolation='LINEAR'
for name in body_names:
 o=bpy.data.objects[name]
 if not any(m.type=='COLLISION' for m in o.modifiers):o.modifiers.new('Fitted cloak actual surface collision','COLLISION')
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=True;m.show_render=True
 o.collision.thickness_outer=.003;o.collision.thickness_inner=.001;o.collision.cloth_friction=5;o.collision.use_culling=False
sc.frame_start=0;sc.frame_end=432;sc.gravity=(0,0,-9.81);sc.frame_set(0)
for o,c,sm,target,targets in garments:c.show_viewport=True;c.show_render=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Native_Cloth_Setup_R1.blend'),compress=False)
samples={o.name:[] for o,_,_,_,_ in garments};start=time.time()
for f in range(433):
 cycle=min(f//144,2);phase=f-cycle*144
 sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for o,c,sm,target,targets in garments:
  e=o.evaluated_get(dg);m=e.to_mesh();points=[e.matrix_world@p.co for p in m.vertices];e.to_mesh_clear()
  radius=max((p-(track[phase]['spine_03'].translation+travel*cycle)).length for p in points)
  if not math.isfinite(radius) or radius>2.5:
   record('cloth_failure.json',dict(frame=f,garment=o.name,maximum_radius=radius));raise RuntimeError('Native cloth diverged')
  pins=next(e['pins'] for e in entries if e['name']==o.name)
  pin_error=max((points[i]-(track[phase][targets[i][0]]@targets[i][1]+travel*cycle)).length for i in pins)
  if pin_error>.04:
   record('cloth_failure.json',dict(frame=f,garment=o.name,pin_error_m=pin_error,reason='Sewn output not following current native target'))
   raise RuntimeError('Native seam tracking failed; preserve trial')
  if f>=288:samples[o.name].append([list(p-travel*2) for p in points])
 if f%10==0:print('FRESH_CLOTH',f,'elapsed',round(time.time()-start,1),flush=True)
record('raw_native_samples.json',dict(source_sha256=SOURCE_SHA,simulated_frames=[0,432],selected_cycle=[288,432],samples=samples,travel_world=list(travel),method='Actual native Blender Cloth output, no post-solve geometric fitting.'))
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
 o['motion_method']='Fresh native gravity cloth, narrow sewn neckline and chest clasp, actual body/gear contacts, settled third cycle.'
for o in sc.objects:
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=False;m.show_render=False
sc.frame_start=0;sc.frame_end=144;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update()
candidate=OUT/f'Varangian_Sword_Climb_Fitted_Cloak_{REVISION.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
record('manifest.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=candidate.name,candidate_sha256=sha(candidate),frames=[0,144],fps=30,cloth='Fresh native solve, pending complete contact/loop/visual review',ground_shadow=False,author_review='pending',protected='Exact R2 rig action, all original meshes, material graphs, decoded images, sword/sheath/shield mounts and40 finger bases. New cloak meshes only.'))
record('cloth_receipt.json',dict(settings=dict(quality=10,mass=.3,air_damping=1,tension=15,compression=15,shear=15,bending=.5,collision_margin=.006,self_margin=.0015),actual_collision_objects=body_names,seams=entries,simulated_frames=[0,432],retained_frames=[288,432],seconds=time.time()-start))
print('FRESH_CLOTH_CANDIDATE_READY',flush=True)
