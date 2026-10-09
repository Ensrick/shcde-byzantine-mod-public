"""Joint real-surface fitting of four seam samples; never blend after contact fitting."""
import bpy,sys,json,collections,itertools,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION=='r25' and not (OUT/'manifest.json').exists()
prior=OUT.parent/'r21';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
native=OUT.parent/'r17';native_manifest=json.loads((native/'manifest.json').read_text());assert sha(native/native_manifest['candidate'])==native_manifest['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(native/native_manifest['candidate']),load_ui=False)
neighbor_frames=list(range(2,7))+list(range(138,143))
native_neighbors={o.name:{f:[v.co.copy() for v in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data] for f in neighbor_frames} for o in bpy.context.scene.objects if o.name.startswith('Fitted climbing cloak | ')}
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];garments=[bpy.data.objects['Fitted climbing cloak | '+s] for s in ('Shoulder wrap','Back mantle')]
names=['Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Core_sword_shield_Shield']
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear();return v,t
roots={}
for f in range(145):
 sc.frame_set(f);roots[f]=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy()
origin=roots[0];offset={f:p-origin for f,p in roots.items()};maps={};dominant={}
for o in garments:
 tri=collections.defaultdict(set);edge=collections.defaultdict(set)
 for p in o.data.polygons:
  face=tuple(p.vertices)
  for ids in itertools.combinations(face,3):tri[frozenset(ids)].add(p.index)
  for a,b in zip(face,face[1:]+face[:1]):edge[frozenset((a,b))].add(p.index)
 maps[o.name]=(tri,edge)
for name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
 o=bpy.data.objects[name];groups={g.index:g.name for g in o.vertex_groups};dominant[name]=[groups[max((g for g in v.groups if groups[g.group] in rig.pose.bones),key=lambda g:g.weight).group] for v in o.data.vertices]
def direction(name,center,body,triangle):
 if 'Shield' in name:return ((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3()@Vector((0,0,1))).normalized()
 if 'Helmet' in name:
  head=rig.matrix_world@rig.pose.bones['Head'].matrix;axis=(head.to_3x3()@Vector((0,1,0))).normalized();a=head.translation;near=a+axis*(center-a).dot(axis)
 else:
  bone=rig.pose.bones[collections.Counter(dominant[name][i] for i in triangle).most_common(1)[0][0]];a=rig.matrix_world@bone.head;b=rig.matrix_world@bone.tail;d=b-a;near=a+d*max(0,min(1,(center-a).dot(d)/d.length_squared))
 d=center-near;assert d.length>.001;return d.normalized()
cache={};rows=[];started=time.time()
frames=[0,1,143,144]+list(range(2,7))+list(range(138,143))
for f in frames:
 sc.frame_set(f);bpy.context.view_layer.update();cache[f]={}
 for name in names:
  v,t=surface(bpy.data.objects[name]);cache[f][name]=(v,t,BVHTree.FromPolygons(v,t,all_triangles=True))
def fit(o,points,frames,cap):
 original=[p.copy() for p in points];N=len(points);tri,edge=maps[o.name]
 relative={f:[v.co-offset[f]-points[i] for i,v in enumerate(o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data)] for f in frames}
 for iteration in range(12):
  changes={};total=0
  for f in frames:
   sc.frame_set(f);key=o.data.shape_keys.key_blocks[f'Native cloth {f:03}']
   for i,(p,q) in enumerate(zip(key.data,points)):p.co=q+relative[f][i]+offset[f]
   bpy.context.view_layer.update();v,t=surface(o);assert len(v)==2*N;tree=BVHTree.FromPolygons(v,t,all_triangles=True)
   for name,(body,bt,other) in cache[f].items():
    pairs=tree.overlap(other);total+=len(pairs);faces=collections.defaultdict(set)
    for i,j in pairs:
     ids=frozenset(k%N for k in t[i]);found=tri[ids] if len(ids)==3 else edge[ids] if len(ids)==2 else set();assert found
     for face in found:faces[face].add(j)
    for face,body_faces in faces.items():
     ids=tuple(o.data.polygons[face].vertices);center=sum((points[i]+relative[f][i]+offset[f] for i in ids),Vector())/len(ids);d=direction(name,center,body,bt[next(iter(body_faces))]);boundary=max(body[k].dot(d) for j in body_faces for k in bt[j])-offset[f].dot(d)+.005
     for i in ids:
      amount=boundary-(points[i]+relative[f][i]).dot(d)
      if amount>0:
       delta=d*amount
       if i not in changes or delta.length>changes[i].length:changes[i]=delta
  if not total:break
  assert changes
  for i,d in changes.items():points[i]+=d
  maximum=max((a-b).length for a,b in zip(points,original))
  if maximum>cap:
   record('seam_fit_failure.json',dict(garment=o.name,frames=frames,iteration=iteration,maximum_shift_m=maximum,cap_m=cap,contacts=total));raise RuntimeError('Bounded seam fitting exceeded')
 else:raise RuntimeError('Joint seam fitting did not clear actual surfaces')
 rows.append(dict(garment=o.name,frames=frames,iterations=iteration+1,last_pairs=total,maximum_shift_m=max((a-b).length for a,b in zip(points,original))))
 # Final successful iteration wrote the corrected points into every requested key.
 return points
for o in garments:
 base=[p.co.copy() for p in o.data.shape_keys.key_blocks['Native cloth 000'].data]
 base=fit(o,base,[0,1,143,144],.04)
 for f in list(range(2,7))+list(range(138,143)):
  for v,p in zip(o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data,native_neighbors[o.name][f]):v.co=p
  old=[p.co-offset[f] for p in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data]
  fit(o,old,[f],.04)
 for p,q in zip(o.data.shape_keys.key_blocks[0].data,base):p.co=q
 print('JOINT_SEAM_CLEAR',o.name,round(time.time()-started,1),flush=True)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Climb_Fitted_Cloak_R25.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for name in ('climb_setup.json','mail_collision_recipe.json','opening_receipt.json'):shutil.copy2(prior/name,OUT/name)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='R21 local surface fit with joint four-sample loop displacement and restored pre-blend, contact-corrected transition samples; fitted display deformation, full review pending.');record('manifest.json',r);record('seam_fit_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),neighbor_source_sha256=native_manifest['candidate_sha256'],rows=rows,seconds=time.time()-started,method='Four endpoint samples retain original relative motion and share only the fitting displacement, preserving position and velocity closure algebraically. Neighboring samples restored from pre-blend R17 then contact-corrected independently; no post-fit blending. Native body/gear/rig/materials preserved.'))
