"""Fresh gravity-only Lord cape simulation with deforming fitted colliders.

Trial 10 (Claude, 2026-10-05), derived from cloth_r21.py trial 9. Changes:
- Sleeve colliders are the actual closed bound sleeve meshes (constant
  topology). Trial 9 used a per-frame Geometry Nodes convex hull whose vertex
  count changed between frames (12 and 18 distinct counts), so Blender's
  Collision modifier reset each change and lost the arm's velocity.
- Belt, waist cushion and head are added as colliders (trial 9 measured
  crossings with each).
- Collision quality 5 -> 8.
The initial-fit and collar-goal envelopes are unchanged from trial 9.

Run on the motion candidate. Raw native solver capture and setup are retained;
the deterministic review bake is derived directly from the solver, not painted.
"""
import bpy,bmesh,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent;ART=P.parents[2];sys.path[:0]=[str(ART/'tools'),str(P.parent)]
import gear_kit as gk,anim_cookbook as ac,guard_attachment_bindings as bindings
OUT=Path('D:/CodexArtBackups/lord-attack-r21');OUT.mkdir(exist_ok=True)
# Per-trial settings; trial 10 kept reproducible. Trial 11: collider friction 8 -> 2 (trial 10 dragged the flap into the helmet and caught the hem on the belt).
# Trials 12-14: belt and waist cushion become closed convex envelopes (trial 11
# tucked the hem through the open belt band into the body), and friction /
# bending stiffness are varied (trial 11 twisted the mantle into a band).
TRIALS={'trial10':dict(folder='cloth_trial_10',friction=8),'trial11':dict(folder='cloth_trial_11',friction=2),
 'trial12':dict(folder='cloth_trial_12',friction=5,waist_hull=True),
 'trial13':dict(folder='cloth_trial_13',friction=2,bending=4,waist_hull=True),
 'trial14':dict(folder='cloth_trial_14',friction=5,bending=4,waist_hull=True),
 # Trials 15-17 refine trial 14, which let the rising right arm through the flap at review frames 172-184.
 'trial15':dict(folder='cloth_trial_15',friction=5,bending=4,waist_hull=True,quality=24,collision_quality=12),
 'trial16':dict(folder='cloth_trial_16',friction=5,bending=2,waist_hull=True),
 'trial17':dict(folder='cloth_trial_17',friction=5,bending=4,waist_hull=True,sleeve_thickness=.015),
 # Trials 18-19: the visible jacket (Male_Peasant_Body, outward normals verified by ray test)
 # becomes a collider, and the initial sheet and sewn collar goals are fitted outside it.
 'trial18':dict(folder='cloth_trial_18',friction=5,bending=4,waist_hull=True,quality=24,collision_quality=12,body=True),
 'trial19':dict(folder='cloth_trial_19',friction=5,bending=4,waist_hull=True,body=True),
 # R22 strike (elbows in, follow-through) with the trial 19 cloth settings unchanged.
 'r22t1':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_1',friction=5,bending=4,waist_hull=True,body=True),
 'r22t2':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_2',friction=5,bending=4,waist_hull=True,body=True,quality=24,collision_quality=12),
 'r22t3':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_3',friction=4,bending=5,waist_hull=True,body=True),
 # Variants of r22t2, which touched the jacket at review frames 184-188 only.
 'r22t4':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_4',friction=5,bending=5,waist_hull=True,body=True,quality=24,collision_quality=12),
 'r22t5':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_5',friction=6,bending=4,waist_hull=True,body=True,quality=24,collision_quality=12),
 'r22t6':dict(folder='D:/CodexArtBackups/lord-attack-r22/cloth_trial_6',friction=5,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15),
 # R23 straight raise and hit, with the R22 trial 6 settings.
 'r23t1':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_1',friction=5,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15),
 'r23t2':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_2',friction=6,bending=4,waist_hull=True,body=True,quality=24,collision_quality=12),
 'r23t3':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_3',friction=5,bending=4,waist_hull=True,body=True,quality=36,collision_quality=18),
 # The straight raise sweeps the right sleeve through the cape's shoulder flap (review frame 100).
 'r23t4':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_4',friction=5,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15,sleeve_thickness=.015),
 'r23t5':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_5',friction=3,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15),
 'r23t6':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_6',friction=5,bending=6,waist_hull=True,body=True,quality=30,collision_quality=15),
 'r23t7':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_7',friction=5,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15,distance_min=.015),
 'r23t8':dict(folder='D:/CodexArtBackups/lord-attack-r23/cloth_trial_8',friction=4,bending=4,waist_hull=True,body=True,quality=40,collision_quality=20),
 # Rebuilt Lord (art/lord/rebuild, 2026-10-05): no height stretch, cape starts from its skinned
 # position in the first pose, collar pins from the approved R20 cape. Settings of R22 t6 / R23 t2.
 'rb1':dict(folder='D:/CodexArtBackups/lord-rebuild/cloth_chop_1',friction=5,bending=4,waist_hull=True,body=True,quality=30,collision_quality=15,rebuild=True),
 'rb2':dict(folder='D:/CodexArtBackups/lord-rebuild/cloth_chop_2',friction=6,bending=4,waist_hull=True,body=True,quality=24,collision_quality=12,rebuild=True)}
def body_tree():
 q,t=gk.world_mesh(bpy.data.objects['Male_Peasant_Body']);return BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
# Rebuild: also keep the cape outside the actual armour and arm surfaces (the fixed-shape
# shells cannot follow the skinned cuirass/belt). Nearest-face test, outward normals assumed.
SURFACES=['Male_Peasant_Body','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R','Male_Peasant_Arms','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R','Lord_R12_Articulated_Lamellar_Skirt','CC0_Head_Only']
def surface_trees():
 out=[]
 for n in SURFACES:
  ob=bpy.data.objects.get(n)
  if ob is not None and not ob.hide_render:
   q,t=gk.world_mesh(ob);out.append(BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True))
 return out
def outside_all(p,trees,reach=.08,margin=.010):
 p=Vector(p)
 for _ in range(3):
  moved=False
  for tree in trees:
   near,n,i,d=tree.find_nearest(p)
   if near is not None and d<reach and n.dot(p-near)<margin:p=near+n*margin;moved=True
  if not moved:break
 return p
def outside_body(p,tree):
 # Only near-surface points under the jacket move, 8 mm out along the face normal.
 p=Vector(p);near,n,i,d=tree.find_nearest(p)
 if near is not None and d<.06 and n.dot(p-near)<.006:return near+n*.008
 return p
CFG=TRIALS.get(sys.argv[-1])
if CFG:OUT=OUT/CFG['folder'];OUT.mkdir(exist_ok=True)
elif sys.argv[-1] in ['trial','trial3','trial4','trial5','trial6','trial7','trial8','trial9']:OUT=OUT/({'trial':'cloth_trial_2','trial3':'cloth_trial_3','trial4':'cloth_trial_4','trial5':'cloth_trial_5','trial6':'cloth_trial_6','trial7':'cloth_trial_7','trial8':'cloth_trial_8','trial9':'cloth_trial_9'}[sys.argv[-1]]);OUT.mkdir(exist_ok=True)
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=bpy.data.objects['Lord_R43_Settled_Cape']
REBUILD=bool(CFG and CFG.get('rebuild'))
if REBUILD:
 # The rebuilt Lord has no height stretch: both mappings are the identity.
 bindings.forward_height=bindings.inverse_height=lambda point:Vector(point)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=bpy.data.filepath;source_sha=sha(source)
WARM=60;DURATION=scene.frame_end-scene.frame_start;END=WARM+DURATION
scene.frame_set(scene.frame_start);bpy.context.view_layer.update()
# R43 snapshot positions were baked in world space at the fitted model. R20's
# inherited rigid transform is the rejected placement; never bake it twice or
# inverse-bind that lowered/rotated placement as a new cloth rest authority.
if REBUILD:
 # Rebuilt Lord: the R43 cape was settled by cloth in the R43 A-pose; the pre-roll scene starts
 # in that pose (make_preroll.py with the extracted A-pose), so start from the stored drape
 # (already un-stretched by extract_assets.py), placed with the Lord's uniform scale.
 co=np.array([list(old.matrix_world@v.co) for v in old.data.vertices])
else:
 co=np.array([list(v.co) for v in old.data.vertices])
live=bpy.data.objects['Lord_R43_Gravity_Cape'];N=len(live.data.vertices);assert len(co)==2*N
data=live.data.copy();data.name='R21 visible settled single-sheet cape';data.vertices.foreach_set('co',co[:N].ravel());data.update()
cape=bpy.data.objects.new('Lord_R21_Cloth_Solver_Cape',data);scene.collection.objects.link(cape)
for group in live.vertex_groups:
 if group.name not in cape.vertex_groups:cape.vertex_groups.new(name=group.name)
if REBUILD and 'R43 neck seam and chest clasp anchors' not in cape.vertex_groups:
 # The rebuild re-skinned the cape, so read the sewn collar from the approved R20 cape (same vertex order).
 with bpy.data.libraries.load('D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend') as (_s,_d):_d.objects=['Lord_R43_Gravity_Cape']
 _src=_d.objects[0];_g=_src.vertex_groups['R43 neck seam and chest clasp anchors'];_ids=[v.index for v in _src.data.vertices if any(x.group==_g.index and x.weight>.99 for x in v.groups)];bpy.data.objects.remove(_src)
 cape.vertex_groups.new(name='R43 neck seam and chest clasp anchors').add(_ids,1.0,'REPLACE')
pin=cape.vertex_groups['R43 neck seam and chest clasp anchors']
initial_pin_ids=[v.index for v in cape.data.vertices if any(g.group==pin.index and g.weight>.99 for g in v.groups)]
anchors=np.array([cape.data.vertices[i].co[:] for i in initial_pin_ids]);print('## R21 initial pinned seam',len(anchors),flush=True);assert len(anchors)>=37
for ob in bpy.context.selected_objects:ob.select_set(False)
cape.select_set(True);bpy.context.view_layer.objects.active=cape
dec=cape.modifiers.new('R21 restore original physical sheet resolution','DECIMATE');dec.decimate_type='UNSUBDIV';dec.iterations=2
bpy.ops.object.modifier_apply(modifier=dec.name);N=len(cape.data.vertices)
pin=cape.vertex_groups['R43 neck seam and chest clasp anchors'];xyz=np.array([v.co[:] for v in cape.data.vertices]);distance=np.linalg.norm(xyz[:,None]-anchors[None,:],axis=2).min(1);pin_ids=np.flatnonzero(distance<.002).tolist()
pin.remove(list(range(N)));pin.add(pin_ids,1,'REPLACE');print('## R21 coarse cloth',N,'fixed collar anchors',len(pin_ids),flush=True);assert len(pin_ids)>=20
# Store actual collar goal bindings, without deforming the free rest sheet.
chest=rig.pose.bones['spine_03'];T=rig.matrix_world@chest.matrix@chest.bone.matrix_local.inverted()@rig.matrix_world.inverted()
coll=bpy.data.collections.new('R21 active deforming actual cape colliders');scene.collection.children.link(coll)
names=['Male_Peasant_Arms','Male_Peasant_Legs','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R','Lord_R14_Belt','Lord_R14_Waist_Cushion','CC0_Head_Only']
if CFG and CFG.get('body'):names.append('Male_Peasant_Body')
names += [o.name for o in bpy.data.objects if not o.hide_render and (o.name.startswith('Lord_Helmet_') or o.name.startswith('Lord_Guard_R3_Bound_Sleeve_'))]
colliders=[]
proxy_names=['Lord_R14_Lamellar_Torso','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']
if CFG and CFG.get('waist_hull'):proxy_names+=['Lord_R14_Belt','Lord_R14_Waist_Cushion']
if REBUILD:
 # The rebuilt cuirass is skinned and bends with the spine and collarbones, so a fixed-shape
 # hull cannot contain it (needed x1.51). Collide with the actual cuirass mesh instead.
 proxy_names=[n for n in proxy_names if n not in ('Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion')]  # belt/waist bend with the hips too
proxy_data={}
for name in proxy_names:
 src=bpy.data.objects.get(name)
 if not src or src.hide_render:continue
 if 'Sleeve' in name:
  proxy_data[name]=dict(mode='live_hull',frames=[],polys_frames=[],scale=[]);continue
 q,_=gk.world_mesh(src);bm=bmesh.new();tag=bm.verts.layers.int.new('source_vertex');verts=[]
 for i,p in enumerate(q):v=bm.verts.new(p);v[tag]=i;verts.append(v)
 h=bmesh.ops.convex_hull(bm,input=verts,use_existing_faces=False);faces=[x for x in h['geom'] if isinstance(x,bmesh.types.BMFace)];used=list({v for f in faces for v in f.verts});idx={v:i for i,v in enumerate(used)};polys=[[idx[v] for v in f.verts] for f in faces];ids=np.array([v[tag] for v in used]);bm.free();assert len(polys)>8
 proxy_data[name]=dict(mode='hull',ids=ids,polys=polys,frames=[],scale=[])
for f in range(DURATION+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for name,d in proxy_data.items():
  q,visible_tri=gk.world_mesh(bpy.data.objects[name])
  if d['mode']=='live_hull':
   bm=bmesh.new();verts=[bm.verts.new(p) for p in q[np.unique(visible_tri)]];h=bmesh.ops.convex_hull(bm,input=verts,use_existing_faces=False);faces=[v for v in h['geom'] if isinstance(v,bmesh.types.BMFace)];used=list({v for face in faces for v in face.verts});idx={v:i for i,v in enumerate(used)};bm.normal_update();p=np.array([list(v.co+v.normal*.008) for v in used]);polys=[[idx[v] for v in face.verts] for face in faces];bm.free();d['frames'].append(p);d['polys_frames'].append(polys);d['scale'].append(1);continue
  p=q[d['ids']];center=p.mean(0);normals=[];offset=[]
  for face in d['polys']:
   a,b,c=p[face[:3]];n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
   if n@(a-center)<0:n=-n
   normals.append(n);offset.append(n@(a-center))
  normals=np.array(normals);offset=np.array(offset);assert offset.min()>.001
  scale=max(1.01,float(np.max(((q-center)@normals.T).max(0)/offset+.006/offset)));assert scale<1.4,(name,f,scale)
  d['frames'].append(center+(p-center)*scale);d['scale'].append(scale)
scene.frame_set(0);bpy.context.view_layer.update()
# Fit the initial mantle outside the actual torso's closed outer envelope.
# This is a documented initial fitting change, never an offset on solver output.
fitting=[]
def shell(frame):
 result=[]
 for name,d in proxy_data.items():
  q=d['frames'][frame];polys=d['polys_frames'][frame] if d['mode']=='live_hull' else d['polys'];tree=BVHTree.FromPolygons(q.tolist(),polys);center=q.mean(0);planes=[]
  for face in polys:
   a,b,c=q[face[:3]];n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
   if n@(a-center)<0:n=-n
   planes.append((n,n@a))
  result.append((name,tree,center,planes))
 return result
def fit_outside(point,envelopes,sign=None):
 original=Vector(point);p=original.copy()
 for iteration in range(10):
  changed=False
  for name,tree,center,planes in envelopes:
   if all(n@np.array(p[:])-h<.004 for n,h in planes):
    near,normal,index,distance=tree.find_nearest(p)
    if normal.dot(near-Vector(center))<0:normal=-normal
    p=near+normal*.012;changed=True
  if not changed:break
 assert (p-original).length<.12,('Mantle fitting exceeds local garment scope',(p-original).length,list(original),list(p))
 return p
initial_shell=shell(0)
pin_sides={i:1 if i<925 else -1 for i in pin_ids}
for v in cape.data.vertices:
 fit=fit_outside(v.co,initial_shell,1 if v.index<925 else -1);move=(fit-v.co).length
 if move>1e-7:fitting.append(dict(vertex=v.index,displacement_m=move));v.co=fit
if CFG and CFG.get('body'):
 tree=body_tree();body_fit=[]
 for v in cape.data.vertices:
  fit=outside_body(v.co,tree);move=(fit-v.co).length
  if move>1e-7:body_fit.append(dict(vertex=v.index,displacement_m=move));v.co=fit
 assert all(r['displacement_m']<.07 for r in body_fit);fitting+=body_fit;print('## jacket fit moved',len(body_fit),'max',max([r['displacement_m'] for r in body_fit] or [0]),flush=True)
if REBUILD:
 strees=surface_trees();extra=[]
 # Puff the R43 drape out 3.5 cm from every surface: it was settled on the old modified body,
 # so it crosses the clean rebuilt body; the settle frames drape it back down onto the new body.
 for v in cape.data.vertices:
  fit=outside_all(v.co,strees,reach=.15,margin=.035);move=(fit-v.co).length
  if move>1e-7:extra.append(move);v.co=fit
 print('## rebuild surface fit moved',len(extra),'max',max(extra or [0]),flush=True)
cape.data.update();pin_bind={i:T.inverted()@bindings.inverse_height(cape.data.vertices[i].co) for i in pin_ids}
for name in names:
 src=bpy.data.objects.get(name)
 if src is None or src.hide_render:continue
 if name in proxy_data and proxy_data[name]['mode']!='live_hull':
  d=proxy_data[name];mesh=bpy.data.meshes.new('R21 actual evaluated outer envelope '+name);mesh.from_pydata(d['frames'][0].tolist(),[],d['polys']);mesh.update();ob=bpy.data.objects.new('R21 collision '+name,mesh);coll.objects.link(ob);ob.shape_key_add(name='Basis')
  for f,q in enumerate(d['frames']):
   key=ob.shape_key_add(name=f'R21 actual envelope {f:03d}');key.data.foreach_set('co',q.ravel());key.value=0;key.keyframe_insert('value',frame=WARM+f-1);key.value=1;key.keyframe_insert('value',frame=WARM+f);key.value=0;key.keyframe_insert('value',frame=WARM+f+1)
  for fc in ac.channelbag(ob.data.shape_keys.animation_data.action).fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 else:
  ob=src.copy();ob.name='R21 collision '+name;coll.objects.link(ob)
  # Trial 10: sleeves collide as their actual closed, armature-deformed meshes.
 ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
 if name in ['Lord_Helmet_Cylinder.001','Lord_Helmet_Plane','Lord_Helmet_Lips_Jan_27']:
  ob.data=src.data.copy();bm=bmesh.new();bm.from_mesh(ob.data);h=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=True);keep={v for v in h['geom'] if isinstance(v,bmesh.types.BMFace)};assert len(keep)>8
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in keep],context='FACES_ONLY');bm.normal_update();bm.to_mesh(ob.data);bm.free();ob.data.update();ob['R21_collision_scope']='Closed outer convex torso envelope, original skin weights/modifiers; compare cloth against actual display armor separately'
 for m in list(ob.modifiers):
  if m.type in ['COLLISION','CLOTH']:ob.modifiers.remove(m)
  else:m.show_viewport=m.show_render
 ob.modifiers.new('R21 enabled deforming collision','COLLISION');ob.collision.thickness_outer=(CFG.get('sleeve_thickness',.008) if CFG else .008) if 'Sleeve' in name else .004;ob.collision.thickness_inner=.002;ob.collision.cloth_friction=CFG['friction']
 colliders.append(ob)
assert len(colliders)>=10
# Historical hidden cloth jobs must be disabled before the pin-input pass.
for ob in bpy.data.objects:
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=mod.show_render=False
# Animate only the seam goals. Full rest lengths are frozen explicitly to the
# Basis key; no skinning/height modifier can alter the free panel's rest shape.
cape.shape_key_add(name='R21 Fixed World Rest Shape')
for f in range(DURATION+1):
 scene.frame_set(f);bpy.context.view_layer.update();pb=rig.pose.bones['spine_03'];now=rig.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@rig.matrix_world.inverted()
 key=cape.shape_key_add(name=f'R21 collar goals {f:03d}')
 envelopes=shell(f)
 tree=body_tree() if CFG and CFG.get('body') else None;strees=surface_trees() if REBUILD else []
 for i,p in pin_bind.items():
  g=fit_outside(bindings.forward_height(now@p),envelopes,pin_sides[i]);g=outside_body(g,tree) if tree else g;key.data[i].co=outside_all(g,strees) if strees else g
 key.value=0;key.keyframe_insert('value',frame=WARM+f-1);key.value=1;key.keyframe_insert('value',frame=WARM+f);key.value=0;key.keyframe_insert('value',frame=WARM+f+1)
for fc in ac.channelbag(cape.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(0);bpy.context.view_layer.update()
cloth=cape.modifiers.new('R21 actual animated gravity cloth','CLOTH');s=cloth.settings;s.rest_shape_key=cape.data.shape_keys.key_blocks[0];s.quality=CFG.get('quality',18) if CFG else 18;s.mass=.02;s.air_damping=3;s.vertex_group_mass=pin.name;s.pin_stiffness=1
s.tension_stiffness=s.compression_stiffness=40;s.shear_stiffness=25;s.bending_stiffness=CFG.get('bending',.4) if CFG else .4;s.tension_damping=s.compression_damping=10;s.shear_damping=10;s.bending_damping=4
for p in s.effector_weights.bl_rna.properties:
 if p.type=='FLOAT' and not p.is_readonly:setattr(s.effector_weights,p.identifier,1 if p.identifier in ['all','gravity'] else 0)
c=cloth.collision_settings;c.use_collision=True;c.collection=coll;c.collision_quality=CFG.get('collision_quality',8) if CFG else 8;c.distance_min=CFG.get('distance_min',.008) if CFG else .008;c.use_self_collision=True;c.self_distance_min=.003;c.self_friction=5
cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=END
solid=cape.modifiers.new('R21 cloth thickness 2 mm','SOLIDIFY');solid.thickness=.002;solid.offset=0
old.hide_render=True;old.hide_set(True)
# Disable other historical hidden cloth jobs explicitly. Only R21 is simulated.
for ob in bpy.data.objects:
 if ob==cape:continue
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=mod.show_render=False
# Copy active motion curves before shifting the solver clock; keep old actions.
shifted=[]
for ob in [rig,bpy.data.objects['Lord_Drawn_Spathion']]:
 a=ob.animation_data.action;copy=a.copy();copy.name='R21 cloth clock '+a.name;ac.play(ob,copy)
 for fc in ac.channelbag(copy).fcurves:
  for k in fc.keyframe_points:k.co.x+=WARM;k.handle_left.x+=WARM;k.handle_right.x+=WARM
 shifted.append(copy.name)
scene.frame_start=1;scene.frame_end=END;scene.render.fps=30
bpy.context.preferences.filepaths.save_version=0
setup=OUT/'Lord_R21_Native_Cloth_Setup.blend';scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
captured=[];checks=[];tri=None
solid.show_viewport=False
for f in range(1,END+1):
 scene.frame_set(f);bpy.context.view_layer.update();ev=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();q=np.array([list(ev.matrix_world@v.co) for v in me.vertices]);assert len(q)==N and np.isfinite(q).all();ev.to_mesh_clear();captured.append(q)
 if f%10==0 or f in [1,WARM,END]:
  capeTree=gk.world_bvh(cape);counts={ob.name:len(capeTree.overlap(gk.world_bvh(ob))) for ob in colliders};actual={n:len(capeTree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in names};checks.append(dict(frame=f,crossings=counts,actual_display_crossings=actual));print('## R21 fresh cloth',f,'/',END,'crossing pairs',sum(counts.values()),'display',sum(actual.values()),flush=True)
  np.savez_compressed(OUT/'cloth_latest.npz',frame=f,positions=q)
  (OUT/'cloth_progress.json').write_text(json.dumps(checks,indent=2))
raw=np.array(captured);np.savez_compressed(OUT/'cloth_raw.npz',positions=raw,pins=np.array(pin_ids))
# Preserve editable solver disabled; bake its direct output into a separate
# display object. No smoothing/offset can conceal solver-body intersections.
cloth.show_viewport=cloth.show_render=False;solid.show_viewport=solid.show_render=True;cape.hide_render=True;cape.hide_set(True)
display=bpy.data.objects.new('Lord_R21_Simulated_Cape_Bake',data.copy());scene.collection.objects.link(display)
assert not display.data.shape_keys or display.data.shape_keys!=cape.data.shape_keys
display.shape_key_clear()
display.data.vertices.foreach_set('co',raw[WARM-1].ravel());display.data.update();display.shape_key_add(name='Basis')
for i in range(WARM-1,END):
 key=display.shape_key_add(name=f'R21 cloth solver frame {i+1:03d}');key.data.foreach_set('co',raw[i].ravel());key.value=0;key.keyframe_insert('value',frame=i);key.value=1;key.keyframe_insert('value',frame=i+1);key.value=0;key.keyframe_insert('value',frame=i+2)
for fc in ac.channelbag(display.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
display.modifiers.new('R21 cloth thickness 2 mm','SOLIDIFY').thickness=.002
scene.frame_start=WARM;scene.frame_end=END;scene.frame_set(WARM);bpy.context.view_layer.update()
candidate=OUT/'Lord_R21_Cloth_Attack_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(source=source,source_sha256=source_sha,candidate=str(candidate),candidate_sha256=sha(candidate),setup=str(setup),setup_sha256=sha(setup),raw_capture_sha256=sha(OUT/'cloth_raw.npz'),warmup_frames=WARM,duration_frames=DURATION,frame_start=WARM,frame_end=END,fps=30,solver='Blender 4.4 Cloth; gravity only; no wind/noise; 18 solver / 8 collision quality; closed weighted convex torso envelope, actual closed sleeve meshes (constant topology), actual remaining colliders incl. belt, waist cushion, head; collider friction '+str(CFG['friction'])+'; bending '+str(CFG.get('bending',.4))+('; closed belt/waist envelopes' if CFG.get('waist_hull') else '')+'; settings '+json.dumps(CFG),solver_vertices=N,pin_count=len(pin_ids),active_colliders=[ob.name for ob in colliders],checks=checks,all_sampled_surfaces_clear=all(not any(r['actual_display_crossings'].values()) for r in checks if r['frame']>=WARM),author_review=False)
(OUT/'cloth_report.json').write_text(json.dumps(report,indent=2));print('## R21 cloth saved; sampled clear',report['all_sampled_surfaces_clear'],flush=True)
