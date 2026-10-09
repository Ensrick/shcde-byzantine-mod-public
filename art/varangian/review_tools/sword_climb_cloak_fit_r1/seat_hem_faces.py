"""Actual triangle-face support over the local hem rectangle; no body/gear edits."""
import bpy,sys,json,shutil,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION=='r14' and not (OUT/'manifest.json').exists();prior=OUT.parent/'r13';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
failure=prior/'failure_body_face_bridge';failure.mkdir(exist_ok=True)
for p in (prior/'quick_contacts.json',H/'tailor_hem.py'):shutil.copy2(p,failure/p.name)
(failure/'reason.json').write_text(json.dumps(dict(observed='Hem clears sword/sheath, but155 rendered mantle/torso triangle pairs at each diagnostic phase. Pointwise back rays do not cover the full polygon interior.',correction='Exact rear support of actual body triangles clipped to each collided hem-face lateral/vertical rectangle,9mm cloth margin. No primitive whole-arm inflation.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mantle=bpy.data.objects['Fitted climbing cloak | Back mantle'];faces=[tuple(p.vertices) for p in mantle.data.polygons]
neighbors=[set() for v in mantle.data.vertices]
for face in faces:
 for i in face:neighbors[i].update(j for j in face if j!=i)
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return v,t
def clip(poly,axis,limit,greater):
 output=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=a.dot(axis)-limit;db=b.dot(axis)-limit;ia=da>=0 if greater else da<=0;ib=db>=0 if greater else db<=0
  if ia:output.append(a)
  if ia!=ib:output.append(a+(b-a)*(da/(da-db)))
 return output
def support(body,face_points,lateral,up,back):
 lo=np.array([min(p.dot(a) for p in face_points)-.001 for a in (lateral,up)]);hi=np.array([max(p.dot(a) for p in face_points)+.001 for a in (lateral,up)])
 selected=np.nonzero(np.all(body['high']>=lo,axis=1)&np.all(body['low']<=hi,axis=1))[0];maximum=None
 for i in selected:
  poly=[body['v'][j] for j in body['t'][i]]
  for a,l,h in zip((lateral,up),lo,hi):
   poly=clip(poly,a,float(l),True)
   if not poly:break
   poly=clip(poly,a,float(h),False)
   if not poly:break
  if poly:
   value=max(p.dot(back) for p in poly)+.009;maximum=value if maximum is None else max(maximum,value)
 assert maximum is not None,'Actual intersecting body face missing from support rectangle'
 return maximum
rows=[];samples=[]
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;lateral=(chest.to_3x3()@Vector((1,0,0))).normalized();up=(chest.to_3x3()@Vector((0,1,0))).normalized();back=-(chest.to_3x3()@Vector((0,0,1))).normalized()
 bodies=[]
 for name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
  v,t=surf(bpy.data.objects[name]);xy=np.array([[p.dot(lateral),p.dot(up)] for p in v]);tri=np.array(t,dtype=np.int32);bodies.append(dict(name=name,v=v,t=t,tree=BVHTree.FromPolygons(v,t,all_triangles=True),low=xy[tri].min(axis=1),high=xy[tri].max(axis=1)))
 points=[v.co.copy() for v in mantle.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data];original=[p.copy() for p in points];initial=0
 for iteration in range(8):
  tree=BVHTree.FromPolygons(points,faces);required={};count=0
  for body in bodies:
   pairs=tree.overlap(body['tree']);count+=len(pairs)
   for face_id in set(a for a,b in pairs):
    face=faces[face_id];boundary=support(body,[points[i] for i in face],lateral,up,back)
    for i in face:required[i]=max(required.get(i,0),boundary-points[i].dot(back))
  if iteration==0:initial=count
  if not count:break
  required={i:d for i,d in required.items() if d>0}
  assert required,'Actual body contacts not corrected by exact rear support'
  spread=dict(required)
  for i,d in required.items():
   for j in neighbors[i]:spread[j]=max(spread.get(j,0),d*.25)
  for i,d in spread.items():points[i]+=back*d
  maximum=max((p-q).length for p,q in zip(points,original))
  if maximum>.08:
   record('face_failure.json',dict(frame=f,iteration=iteration,maximum_shift=maximum,original=[list(p) for p in original],points=[list(p) for p in points]));raise RuntimeError('Hem body fit exceeds8cm bound')
 tree=BVHTree.FromPolygons(points,faces);remaining=sum(len(tree.overlap(b['tree'])) for b in bodies);rows.append(dict(frame=f,original_base_pairs=initial,remaining_base_pairs=remaining,maximum_shift_m=max((p-q).length for p,q in zip(points,original))));samples.append(points)
 if f%24==0:print('HEM_FACE_SUPPORT',rows[-1],flush=True)
sc.frame_set(0);a=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-a;samples[-1]=[p+travel for p in samples[0]]
for i in range(len(samples[0])):
 v=((samples[1][i]-samples[0][i])+(samples[-1][i]-samples[-2][i]))*.5;a=samples[0][i]+v-samples[1][i];b=samples[-1][i]-v-samples[-2][i]
 for j in range(1,7):w=(1-(j-1)/6)**2;samples[j][i]+=a*w;samples[-1-j][i]+=b*w
for f,points in enumerate(samples):
 for v,p in zip(mantle.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data,points):v.co=p
for v,p in zip(mantle.data.shape_keys.key_blocks[0].data,samples[0]):v.co=p
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Climb_Fitted_Cloak_R14.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json'):shutil.copy2(prior/n,OUT/n)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='Resting cloak fitted, hem tucked around sheath and seated over actual body triangle-face support. Raw R10 physics retained separately; full rendered contact/visual review pending.')
record('manifest.json',r);record('face_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),rows=rows,margin_m=.009,limits='Base polygon contact and exact projected body support. Final rendered thickness, gear/shield/other body surfaces and native loop/visual checks still required.'))
