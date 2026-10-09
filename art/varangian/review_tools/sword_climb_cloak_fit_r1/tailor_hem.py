"""Local mantle hem tailoring around the untouched left-hip sheathed sword."""
import bpy,sys,json,shutil,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION in ('r13','r15','r16') and not (OUT/'manifest.json').exists()
prior=OUT.parent/'r12';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
failure=prior/'failure_hem_bridge';failure.mkdir(exist_ok=True)
for p in (prior/'quick_contacts.json',prior/'quick_contacts.log',H/'fit_display.py'):shutil.copy2(p,failure/p.name)
(failure/'reason.json').write_text(json.dumps(dict(observed='Actual rendered mantle crosses sword/scabbard at all three diagnostic phases despite clear sample points. Quad/triangle interiors bridge narrow prop volumes. R12 immutable.',correction='Local collided-face hem tuck on body side of the unchanged sword/sheath; rendered full native contacts remain required.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mantle=bpy.data.objects['Fitted climbing cloak | Back mantle']
faces=[tuple(p.vertices) for p in mantle.data.polygons];neighbors=[set() for v in mantle.data.vertices]
for face in faces:
 for i in face:neighbors[i].update(j for j in face if j!=i)
prop_names=['Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension'];props=[bpy.data.objects[n] for n in prop_names]
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();points=[e.matrix_world@v.co for v in me.vertices];tri=[tuple(t.vertices) for t in me.loop_triangles];e.to_mesh_clear();return points,tri
rows=[];samples=[];edge_cache={}
def section_boundary(name,lo,hi,projections):
 s,x=projections[name];edges=edge_cache[name];selected=x[(s>=lo)&(s<=hi)].tolist();sa=s[edges[:,0]];sb=s[edges[:,1]];xa=x[edges[:,0]];xb=x[edges[:,1]]
 for limit in (lo,hi):
  mask=((sa-limit)*(sb-limit)<=0)&(np.abs(sb-sa)>1e-9)
  if np.any(mask):selected.extend((xa[mask]+(xb[mask]-xa[mask])*(limit-sa[mask])/(sb[mask]-sa[mask])).tolist())
 assert selected,('Missing actual prop slice',name,lo,hi)
 return max(selected)+.009
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;ci=chest.inverted();forward=(chest.to_3x3()@Vector((0,0,1))).normalized();side=(chest.to_3x3()@Vector((1,0,0))).normalized()
 points=[v.co.copy() for v in mantle.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data];original=[p.copy() for p in points]
 surfaces={o.name:surf(o) for o in props};trees={n:BVHTree.FromPolygons(v,t,all_triangles=True) for n,(v,t) in surfaces.items()}
 center=sum(surfaces[props[1].name][0],Vector())/len(surfaces[props[1].name][0]);delta=center-chest.translation;inward=side*(-1 if delta.dot(side)>0 else 1)
 if REVISION=='r15':inward=-inward
 if REVISION=='r16':inward=-(chest.to_3x3()@Vector((0,0,1))).normalized()
 axis=(props[1].matrix_world.to_3x3()@Vector((0,0,1))).normalized();projections={}
 for n,(v,t) in surfaces.items():
  if n not in edge_cache:
   tri=np.array(t,dtype=np.int32);edge_cache[n]=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
  coordinates=np.array([list(p) for p in v]);projections[n]=(coordinates@np.array(axis),coordinates@np.array(inward))
 if f==0:print('HEM_SOURCE_SIDE',delta.dot(side),list(inward),{n:[min(p.dot(inward) for p in v),max(p.dot(inward) for p in v)] for n,(v,t) in surfaces.items()},flush=True)
 body_trees=[BVHTree.FromPolygons(*surf(bpy.data.objects[n]),all_triangles=True) for n in ('Varangian_Armour_Torso','Varangian_Armour_BG')]
 changed=set();initial_pairs=0
 for iteration in range(12):
  tree=BVHTree.FromPolygons(points,faces);hits={n:tree.overlap(t) for n,t in trees.items()};count=sum(len(p) for p in hits.values())
  if iteration==0:initial_pairs=count
  required={}
  for n,pairs in hits.items():
   if not pairs:continue
   for face_id,_ in pairs:
    along=[points[i].dot(axis) for i in faces[face_id]];boundary=section_boundary(n,min(along)-.003,max(along)+.003,projections)
    for i in faces[face_id]:required[i]=max(required.get(i,0),boundary-points[i].dot(inward))
  # Shell-only near contacts also need clearance; true cloth thickness is3mm.
  for i,p in enumerate(points):
   for n,t in trees.items():
    q,normal,idx,d=t.find_nearest(p)
    if d<.006:
     along=p.dot(axis);boundary=section_boundary(n,along-.006,along+.006,projections);required[i]=max(required.get(i,0),boundary-p.dot(inward))
  required={i:max(0,d) for i,d in required.items() if d>0}
  if not required:break
  # Spread the hem displacement gently through two neighboring rings, rather
  # than leaving a single protruding polygon. The original neckline stays fixed.
  for _ in range(2):
   spread=dict(required)
   for i,d in required.items():
    for j in neighbors[i]:spread[j]=max(spread.get(j,0),d*.45)
   required=spread
  for i,d in required.items():points[i]+=inward*d;changed.add(i)
  # Reseat only the changed rear hem against the actual rendered back surfaces.
  for i in (changed if REVISION=='r13' else ()):
   local=ci@points[i];origin=chest@Vector((local.x,local.y,-.8));hits=[t.ray_cast(origin,forward,1.5) for t in body_trees];valid=[h for h in hits if h[0] is not None]
   if valid:
    back=min(valid,key=lambda h:h[3])[0]-forward*.009
    if (points[i]-back).dot(forward)>0:points[i]-=forward*(points[i]-back).dot(forward)
  maximum=max((p-q).length for p,q in zip(points,original))
  if maximum>=.15:
   record('hem_failure.json',dict(frame=f,iteration=iteration,maximum_shift_m=maximum,points=[list(p) for p in points],original=[list(p) for p in original],inward=list(inward),required=required));raise RuntimeError(('Hem tuck exceeds15cm bound',f,maximum))
 tree=BVHTree.FromPolygons(points,faces);remaining=sum(len(tree.overlap(t)) for t in trees.values())
 rows.append(dict(frame=f,original_base_contact_pairs=initial_pairs,remaining_base_pairs=remaining,changed_vertices=len(changed),maximum_shift_m=max((p-q).length for p,q in zip(points,original))))
 samples.append(points)
 if f%24==0:print('TAILORED_HEM',rows[-1],flush=True)
# Keep the already-correct moving-root seam; correct only numerical tailoring
# variation at the two adjacent samples, distributed over six frames.
sc.frame_set(0);a=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-a
samples[-1]=[p+travel for p in samples[0]]
for i in range(len(samples[0])):
 v=((samples[1][i]-samples[0][i])+(samples[-1][i]-samples[-2][i]))*.5;a=samples[0][i]+v-samples[1][i];b=samples[-1][i]-v-samples[-2][i]
 for j in range(1,7):w=(1-(j-1)/6)**2;samples[j][i]+=a*w;samples[-1-j][i]+=b*w
for f,points in enumerate(samples):
 key=mantle.data.shape_keys.key_blocks[f'Native cloth {f:03}']
 for v,p in zip(key.data,points):v.co=p
for v,p in zip(mantle.data.shape_keys.key_blocks[0].data,samples[0]):v.co=p
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/f'Varangian_Sword_Climb_Fitted_Cloak_{REVISION.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json'):shutil.copy2(prior/n,OUT/n)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='Resting cloak constrained fit with locally tailored hem; raw R10 physics retained separately. Full rendered contact/visual review pending.',physics_proxy_used=False)
record('manifest.json',r);record('hem_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),rows=rows,source_gear_moved=False,limits='Base cloth polygons drive local tailoring; final rendered-thickness full native checks remain required. Both-end velocity closure may alter adjacent fitting by sub-centimeter amounts.'))
