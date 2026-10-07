"""Bounded clean bake: original rigid upper + native cloth only on hanging rear.

Run on R55 Upper_Haunch_Binding_DIAGNOSTIC.blend. No garment fitting, no inflation.
Six native gait cycles; retains honest unclosed results for inspection.
"""
import bpy,bmesh,numpy as np,json,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design');O=D/'design_r55';S=bpy.context.scene
S.render.fps=40;S.render.fps_base=1
N='Cataphract_R7_Hind_Quarter_Armor';source=bpy.data.objects['R55_Original_'+N]
rig=bpy.data.objects['AnimalArmature'];body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
cache=np.load(O/'rigid_baseline.npz');q0=cache[N][0];ref=np.load(O/'original_reference.npz')[N]
# original_reference has subdivided topology. Reconstruct the reference height
# from the phase-0 native Back transform, rather than guessing by current pose.
r=json.loads((O/'original_reference.json').read_text(encoding='utf-8'));B0=Matrix(r['back_matrix'])
S.frame_set(0);bpy.context.view_layer.update();B=rig.matrix_world@rig.pose.bones['Back'].matrix
inv=np.array(B0@B.inverted());standing=np.c_[q0,np.ones(len(q0))]@inv.T
mask=standing[:,2]>=1.128
faces=[list(p.vertices) for p in source.data.polygons]
upper=[i for i,f in enumerate(faces) if all(mask[j] for j in f)]
lower=[i for i,f in enumerate(faces) if i not in set(upper)]
assert upper and lower
# Clear hidden old Surface Deform/collision dependencies from this diagnostic's
# active scene. Original source files are never written.
for ob in S.objects:
 ob.hide_render=True
 if ob.type=='MESH' and ob!=body:
  for m in ob.modifiers:m.show_viewport=m.show_render=False
body.hide_render=False;body.color=(.25,.28,.32,1)
body.modifiers.new('R55 live horse collision','COLLISION')
body.collision.thickness_outer=.004;body.collision.thickness_inner=.003;body.collision.cloth_friction=5
skin=rig.matrix_world@rig.pose.bones['Back'].matrix@rig.data.bones['Back'].matrix_local.inverted()@rig.matrix_world.inverted()
parts={};pin_count=0
for label,keep in [('fixed_upper',upper),('hanging_lower',lower)]:
 me=source.data.copy();ob=bpy.data.objects.new('R55_'+label,me);S.collection.objects.link(ob);ob.hide_render=False
 me.vertices.foreach_set('co',q0.ravel());me.update()
 # Evaluated meshes retain anonymous source deform-layer indices. Clear them
 # before creating named groups; otherwise old torso weights become false pins.
 clear=bmesh.new();clear.from_mesh(me);dl=clear.verts.layers.deform.active
 if dl:
  for v in clear.verts:v[dl].clear()
 clear.to_mesh(me);clear.free()
 vg=ob.vertex_groups.new(name='Back');vg.add(list(range(len(me.vertices))),1,'REPLACE')
 pin=ob.vertex_groups.new(name='R55_Sewn_Edge')
 ids=np.where(mask)[0].tolist();pin.add(ids,1,'REPLACE')
 bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();remove=[f for i,f in enumerate(bm.faces) if i not in set(keep)]
 bmesh.ops.delete(bm,geom=remove,context='FACES');bm.verts.ensure_lookup_table()
 # Rebase to Back's bind coordinates; preserves phase-0 visible shape.
 for v in bm.verts:v.co=skin.inverted()@v.co
 bm.to_mesh(me);bm.free();me.update()
 arm=ob.modifiers.new('R55 Back attachment','ARMATURE');arm.object=rig
 if label=='hanging_lower':
  pinned=[v.index for v in me.vertices if any(g.group==pin.index and g.weight>.999 for g in v.groups)];pin_count=len(pinned)
  assert pin_count>0
  cl=ob.modifiers.new('R55 hanging skirt only','CLOTH');cs=cl.settings;cs.quality=8;cs.mass=7.5/len(me.vertices);cs.air_damping=3
  cs.tension_stiffness=2500;cs.compression_stiffness=2500;cs.shear_stiffness=1500;cs.bending_stiffness=80
  cs.tension_damping=30;cs.compression_damping=30;cs.shear_damping=30;cs.bending_damping=30
  cs.vertex_group_mass=pin.name;cs.pin_stiffness=25;cs.effector_weights.wind=0
  cc=cl.collision_settings;cc.use_collision=True;cc.distance_min=.004;cc.collision_quality=3;cc.use_self_collision=False
  cc.vertex_group_object_collisions=pin.name
  cl.point_cache.frame_start=0;cl.point_cache.frame_end=192
 so=ob.modifiers.new('R55 original thickness','SOLIDIFY');so.thickness=.005;so.offset=0;so.use_even_offset=False
 ob.color=(.52,.24,.08,1) if label=='fixed_upper' else (.42,.19,.07,1)
 parts[label]=ob
# Bake the exact 32 integer source phases. A generic Cycles modifier can use a
# source curve's 31-frame extent, shifting the stride against our cached frames.
action=rig.animation_data.action
for fc in action.fcurves:
 values=[float(fc.evaluate(ph)) for ph in range(32)]
 for mod in list(fc.modifiers):fc.modifiers.remove(mod)
 fc.keyframe_points.clear();fc.keyframe_points.add(193)
 fc.keyframe_points.foreach_set('co',np.array([(f,values[f%32]) for f in range(193)]).ravel())
 for k in fc.keyframe_points:k.interpolation='LINEAR'
 fc.update()
TAIL={}
for n in ('Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather'):
 ob=bpy.data.objects['R55_Original_'+n];ob.hide_render=False
 for mod in ob.modifiers:mod.show_viewport=mod.show_render=True
 TAIL[n]=ob
cam=S.camera;cam.data.ortho_scale=1.55;S.render.resolution_x=512;S.render.resolution_y=512
def view(v):
 target=Vector((0,.36,1.1));direction=Vector((-.7,-1,-.35) if v=='rump' else (-1,-.15,-.16));cam.location=target-direction.normalized()*5;cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
def surface(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();q=np.array([tuple(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();return q
loops={n:[] for n in parts};start=time.time()
for f in range(193):
 S.frame_set(f);bpy.context.view_layer.update()
 # Force Cloth evaluation every step even when not rendering.
 for n,ob in parts.items():
  q=surface(ob)
  if f>=160:loops[n].append(q)
 for n,ob in TAIL.items():
  p=cache[n][f%32];ob.data.vertices.foreach_set('co',p.ravel());ob.data.update()
 if 160<=f<192 and f%2==0:
  for v in ('rump','side'):
   view(v);p=O/'cloth2_frames'/v/f'{f-160:02d}.png';p.parent.mkdir(parents=True,exist_ok=True);S.render.filepath=str(p);bpy.ops.render.render(write_still=True)
 if f%8==0:print('## R55 lower-only cloth frame',f,'elapsed',round(time.time()-start,1),flush=True)
np.savez_compressed(O/'lower_only_clean_groups_unclosed.npz',**{n:np.array(v) for n,v in loops.items()})
seam={n:float(np.linalg.norm(v[0]-v[-1],axis=1).max()*1000) for n,v in loops.items()}
(H/'cloth2_receipt.json').write_text(json.dumps({'scope':'Original fixed upper, six-cycle lower-only native cloth; cleared old deform-layer indices, no display fitting or seam closing','pinned_boundary_vertices':pin_count,'upper_faces':len(upper),'lower_faces':len(lower),'native_loop_seam_mm':seam,'seconds':time.time()-start,'author_review':'pending','deployed':False},indent=2)+'\n',encoding='utf-8')
view('rump');bpy.ops.wm.save_as_mainfile(filepath=str(O/'Lower_Only_Clean_Groups_Cloth_DIAGNOSTIC.blend'),compress=True)
print('## R55 bounded lower-only cloth diagnostic complete',seam,flush=True)
