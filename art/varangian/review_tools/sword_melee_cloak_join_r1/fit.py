"""Bounded actual upper-back cloth fit, no body/action changes."""
import bpy,sys,json,numpy as np,collections,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert REV=='r6' and not (OUT/'manifest.json').exists()
prior=BASE/'r2';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
checks=json.loads((prior/'native_checks.json').read_text());assert checks['changed_upper_contact_rows']
assert (prior/'failure_preserved.json').exists(),'Preserve complete failed attempt before repair'
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0)
rig=bpy.data.objects[RIG];o=bpy.data.objects[r['garment']];N=len(o.data.vertices);nc=r['original_wrap_vertices'];original=np.load(prior/'joined_samples.npz',allow_pickle=True)['positions'];samples=original.copy()
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;back_local=chest.to_3x3().inverted()@Vector((0,1,0));back_local.normalize()
adj=collections.defaultdict(set)
for p in o.data.polygons:
 for a,b in zip(p.vertices,list(p.vertices)[1:]+list(p.vertices)[:1]):adj[a].add(b);adj[b].add(a)
seam=set(r['seam']);distance={i:0 for i in seam};level=set(seam)
for d in range(1,7):
 nxt=set().union(*(adj[i] for i in level))-set(distance)
 for i in nxt:distance[i]=d
 level=nxt
allowed={i for i,d in distance.items() if i>=nc or d<6}|set(range(nc,nc+6*34))
def surface(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();v=[ev.matrix_world@p.co for p in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];pi=[p.polygon_index for p in me.loop_triangles];ev.to_mesh_clear();return v,t,pi,BVHTree.FromPolygons(v,t,all_triangles=True)
rows=[];start=time.time()
target_names=('Varangian_Armour_Torso','Varangian_Armour_BG')
dominant={}
for name in target_names:
 body_object=bpy.data.objects[name];groups={g.index:g.name for g in body_object.vertex_groups}
 dominant[name]=[groups[max((g for g in v.groups if groups[g.group] in rig.pose.bones),key=lambda g:g.weight).group] for v in body_object.data.vertices]
def outward(name,center,triangle):
 bone=rig.pose.bones[collections.Counter(dominant[name][i%len(dominant[name])] for i in triangle).most_common(1)[0][0]]
 a=rig.matrix_world@bone.head;b=rig.matrix_world@bone.tail;axis=b-a;near=a+axis*max(0,min(1,(center-a).dot(axis)/axis.length_squared));d=center-near
 assert d.length>.001,'Ambiguous body exterior direction';return d.normalized()
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();targets=[surface(bpy.data.objects[name]) for name in target_names];key=o.data.shape_keys.key_blocks[f'Joined fitted cloth {f:03}'];points=[Vector(x) for x in samples[f]]
 for iteration in range(12):
  key.data.foreach_set('co',np.array(points).ravel());bpy.context.view_layer.update();v,t,pi,own=surface(o)
  pairs=[]
  for target_index,(body,bt,_,tree) in enumerate(targets):
   pairs.extend((i,j,target_index) for i,j in own.overlap(tree) if any(k%N>=nc for k in t[i]) and all(k%N<nc+6*34 for k in t[i]))
  if not pairs:break
  changes={}
  for a,b,target_index in pairs:
   body,bt,_,tree=targets[target_index]
   ids={i%N for i in t[a]};center=sum((points[i] for i in ids),Vector())/len(ids);radial=outward(target_names[target_index],center,bt[b]);v0,v1,v2=[body[j] for j in bt[b]];direction=(v1-v0).cross(v2-v0)
   assert direction.length>1e-10;direction.normalize()
   if direction.dot(radial)<0:direction.negate()
   target=v0.dot(direction)+.006
   for i in ids:
    assert i in allowed
    step=max(0,target-points[i].dot(direction));delta=direction*step
    if i not in changes or delta.length>changes[i].length:changes[i]=delta
  assert any(x.length>0 for x in changes.values()),'No justified outward fitting direction'
  # Spread a local seam correction onto adjoining wrap rows to avoid a hard tear-like crease.
  spread={}
  for i,delta in changes.items():
   if i not in spread or delta.length>spread[i].length:spread[i]=delta
   for j in adj[i]:
    if j in allowed and (j not in spread or delta.length*.35>spread[j].length):spread[j]=delta*.35
  for i,delta in spread.items():points[i]+=delta
  maximum=max((p-Vector(original[f,i])).length for i,p in enumerate(points))
  if maximum>.1:
   record('fit_failure.json',{'frame':f,'iteration':iteration,'maximum_shift_m':maximum,'cap_m':.1,'pairs':len(pairs)});raise RuntimeError('Bounded upper-back fitting exceeded100mm')
 else:raise RuntimeError('Actual upper seam did not clear in12 iterations')
 samples[f]=np.array(points);key.data.foreach_set('co',samples[f].ravel());rows.append({'frame':f,'iterations':iteration+1,'maximum_shift_m':float(np.linalg.norm(samples[f]-original[f],axis=1).max()),'changed_vertices':np.flatnonzero(np.linalg.norm(samples[f]-original[f],axis=1)>1e-8).tolist()})
 if f%15==0:print('FITTED_BACK',f,rows[-1],flush=True)
np.savez_compressed(OUT/'joined_samples.npz',positions=samples)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Melee_Joined_Cloak_R6.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),joined_samples_sha256=sha(OUT/'joined_samples.npz'),cloth_method='Original native lower cape replay; continuous shared seam and bounded actual-surface upper back/neighbor wrap fitting. Display deformation, no new physics solve.',fit_parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']))
record('manifest.json',r);record('fit_receipt.json',{'candidate_sha256':r['candidate_sha256'],'rows':rows,'maximum_allowed_shift_m':.1,'maximum_actual_shift_m':max(x['maximum_shift_m'] for x in rows),'allowed_joined_vertex_count':len(allowed),'seconds':time.time()-start,'scope':'Only joined displayed upper cape and seam-neighbor wrap points; original body/gear/finger/action/material/hidden source cloth unchanged. Full independent native check and visual review still required.'})
print('FITTED_SAVED',r['candidate_sha256'],flush=True)
