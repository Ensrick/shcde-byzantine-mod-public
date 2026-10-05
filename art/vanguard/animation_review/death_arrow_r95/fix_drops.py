"""Reject stale evaluated prop coordinates; freeze release roll and correct belt sheath."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
import numpy as np
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());scene=bpy.context.scene;rig=bpy.data.objects[m['rig']]
def setf(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def put(keys,path,val,f):
 for j,v in enumerate(val):keys.setdefault((path,j),[]).extend((float(f),float(v)))
def smooth(a,b,t):w=max(0,min(1,(t-a)/(b-a)));return w*w*(3-2*w)
setf(0);copies={k:bpy.data.objects['Vanguard_R95_Death_'+k] for k in ('shield','sword')};originals={k:bpy.data.objects[n] for k,n in [('shield','Vanguard_Kite_Shield'),('sword','Vanguard_Sword')]}
localcoords={k:[v.co.copy() for v in o.data.vertices] for k,o in copies.items()};proxies={};offsets={};first={}
for k,o in copies.items():
 assert not o.modifiers and not o.constraints
 o.animation_data_clear();o.rotation_mode='QUATERNION'
 source=originals[k];source.hide_set(False);setf(0);o.matrix_world=source.matrix_world.copy()
 setf(4);first[k]=source.matrix_world.copy();center=sum(localcoords[k],Vector())/len(localcoords[k]);offsets[k]=Matrix.Translation(center)
 mesh=bpy.data.meshes.new('R95 corrected '+k+' collider');mesh.from_pydata([list(v-center) for v in localcoords[k]],[],[])
 proxy=bpy.data.objects.new('R95 corrected '+k+' physics',mesh);scene.collection.objects.link(proxy);proxy.matrix_world=first[k]@offsets[k]
 bpy.context.view_layer.objects.active=proxy;bpy.ops.rigidbody.object_add();proxy.rotation_mode='QUATERNION';proxy.hide_render=True;rb=proxy.rigid_body
 rb.collision_shape='CONVEX_HULL';rb.mass=3 if k=='shield' else 1.3;rb.friction=.9;rb.restitution=.01;rb.linear_damping=.45;rb.angular_damping=.65;rb.use_margin=True;rb.collision_margin=.002
 keys={};last=None
 for f in range(4,7):
  # No shoulder-derived angular launch. Deliberate small outward roll seeds the shield tipping.
  mat=first[k].copy();rotation=Quaternion(Vector((0,1,0)),math.radians((1 if k=='shield' else -1)*4*(f-4)))
  mat=Matrix.Translation(mat.translation)@rotation.to_matrix().to_4x4()@Matrix.Translation(-mat.translation)@mat
  mat.translation+=Vector(((1 if k=='shield' else -1)*.9*(f-4)/30,0,-.5*9.81*((f-4)/30)**2))
  low=min((mat@v).z for v in localcoords[k]);mat.translation.z+=max(0,.008-low)
  matrix=mat@offsets[k];loc,q,s=matrix.decompose()
  if last:q.make_compatible(last)
  last=q.copy();put(keys,'location',loc,f);put(keys,'rotation_quaternion',q,f);put(keys,'scale',s,f)
 ac.write_keys('R95 controlled '+k+' release',proxy,keys);rb.kinematic=True;proxy.keyframe_insert('rigid_body.kinematic',frame=6);rb.kinematic=False;proxy.keyframe_insert('rigid_body.kinematic',frame=7);proxies[k]=proxy
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));floor=bpy.context.object;floor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.9;floor.hide_render=True
world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100;world.point_cache.frame_start=4;world.point_cache.frame_end=82;scene.gravity=(0,0,-9.81);trajectory={}
for f in range(4,83):
 setf(f);dg=bpy.context.evaluated_depsgraph_get();trajectory[f]={k:[list(r) for r in p.evaluated_get(dg).matrix_world] for k,p in proxies.items()}
assert len(world.collection.objects)==3
out=Path(m['raw_render_root'])/'controlled_drop';out.mkdir(exist_ok=True);(out/'equipment_trajectory.json').write_text(json.dumps(trajectory)+'\n')
for k,o in copies.items():
 keys={};prev=None;lifts=[]
 for i in range(449):
  t=i*.25;setf(t)
  if t<4:matrix=originals[k].matrix_world.copy()
  else:
   ft=min(t,82);a=int(ft);b=min(a+1,82);la,qa,sa=Matrix(trajectory[a][k]).decompose();lb,qb,sb=Matrix(trajectory[b][k]).decompose();matrix=Matrix.LocRotScale(la.lerp(lb,ft-a),qa.slerp(qb,ft-a),sa.lerp(sb,ft-a))@offsets[k].inverted()
  low=min((matrix@v).z for v in localcoords[k]);lift=max(0,.004-low);matrix.translation.z+=lift;lifts.append(lift)
  loc,q,s=matrix.decompose()
  if prev:q.make_compatible(prev)
  prev=q.copy()
  for field,val in [('location',loc),('rotation_quaternion',q),('scale',s)]:put(keys,field,val,t)
 ac.write_keys('Vanguard_R95_Controlled_'+k+'_Drop',o,keys);m['prop_floor_max_lift_m'][k]=max(lifts)
for p in list(proxies.values())+[floor]:bpy.data.objects.remove(p,do_unlink=True)
bpy.ops.rigidbody.world_remove()
# Death-specific sheath copy swings around its upper belt anchor, rather than lifting the whole corpse.
setf(0);original=bpy.data.objects['Vanguard_Belt_Scabbard'];copy=original.copy();copy.data=original.data;copy.name='Vanguard_R95_Death_Scabbard';scene.collection.objects.link(copy);copy.animation_data_clear();copy.parent=None;copy.matrix_parent_inverse=Matrix.Identity(4);copy.rotation_mode='QUATERNION'
coords=np.asarray([list(v.co) for v in original.data.vertices]);values,vectors=np.linalg.eigh(np.cov(coords.T));axis=Vector(vectors[:,-1]);pivot=min([Vector(v) for v in coords],key=lambda v:(original.matrix_world@v-rig.matrix_world@rig.pose.bones['pelvis'].head).length)
far=max([Vector(v) for v in coords],key=lambda v:(v-pivot).length)
keys={};last=None;tilts=[]
for i in range(449):
 t=i*.25;setf(t);matrix=original.matrix_world.copy();anchor=matrix@pivot;long=(matrix.to_3x3()@(far-pivot)).normalized();flat=Vector((long.x,long.y,0))
 if flat.length<.05:flat=Vector((0,1,0))
 flat.normalize();tilt=long.rotation_difference(flat);best=matrix.copy();fraction=0
 if min((matrix@Vector(v)).z for v in coords)<.004:
  for fraction in np.linspace(0,1,41):
   q=Quaternion().slerp(tilt,float(fraction));best=Matrix.Translation(anchor)@q.to_matrix().to_4x4()@Matrix.Translation(-anchor)@matrix
   if min((best@Vector(v)).z for v in coords)>=.004:break
  assert min((best@Vector(v)).z for v in coords)>=-.001,('sheath cannot clear around belt',t)
 loc,q,s=best.decompose()
 if last:q.make_compatible(last)
 last=q.copy();tilts.append(float(fraction))
 for field,val in [('location',loc),('rotation_quaternion',q),('scale',s)]:put(keys,field,val,t)
ac.write_keys('Vanguard_R95_Belt_Scabbard_Floor_Fit',copy,keys);original.hide_render=True;original.hide_set(True)
bpy.data.objects['Cube'].hide_render=True
for o in originals.values():o.hide_set(True)
setf(0);dest=out/'vanguard_arrow_death_r95.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
import hashlib
m.update(rejected_first_candidate=dict(scene=m['scene'],sha256=m['sha256'],reason='Stale dependency graph at cloned-prop intake produced incorrect local collider/floor coordinates; arm-derived release spin launched sword; belt sheath penetrated floor.'),scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),raw_render_root=str(out),sheath='Death-only copy rotates around upper belt anchor for floor clearance; original mesh/mount unchanged',equipment_method='Fresh static-mesh local coordinates, frozen release roll plus controlled outward tip, newly simulated Bullet drops; no body-equipment collision response.',status='Controlled equipment correction pending independent checks and full review')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R95 controlled drops saved',m['sha256'],flush=True)
