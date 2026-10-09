"""Complete displayed mail and face-covered armor constraints on fitted cloth."""
import bpy,bmesh,sys,json,numpy as np,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION=='r18' and not (OUT/'manifest.json').exists();prior=OUT.parent/'r17';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
failure=OUT.parent/'r12'/'failure_complete_mail_and_pose_contacts';failure.mkdir(exist_ok=True)
for p in (OUT.parent/'r12'/'cloth_checks.json',H/'fit_display.py'):shutil.copy2(p,failure/p.name)
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];garments=[bpy.data.objects['Fitted climbing cloak | '+s] for s in ('Shoulder wrap','Back mantle')]
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return v,t
segments={}
for name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
 o=bpy.data.objects[name];groups={g.index:g.name for g in o.vertex_groups};labels=[]
 for v in o.data.vertices:
  actual=[g for g in v.groups if groups[g.group] in rig.pose.bones];n=groups[max(actual,key=lambda g:g.weight).group];labels.append(n if 'arm' in n else 'core')
 parts={}
 for p in o.data.polygons:
  for label in {labels[i] for i in p.vertices}:parts.setdefault(label,set()).update(p.vertices)
 segments[name]=parts
def hull(points):
 bm=bmesh.new()
 for p in points:bm.verts.new(p)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.normal_update();tree=BVHTree.FromBMesh(bm);center=sum((v.co for v in bm.verts),Vector())/len(bm.verts);planes=[]
 for face in bm.faces:
  n=face.normal.copy();p=face.verts[0].co
  if n.dot(p-center)<0:n=-n
  planes.append((*n,-n.dot(p)))
 bm.free();return tree,np.array(planes)
samples={o.name:[] for o in garments};rows=[];started=time.time()
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();trees=[]
 for name,parts in segments.items():
  v,t=surf(bpy.data.objects[name]);assert len(v)==len(bpy.data.objects[name].data.vertices)
  for ids in parts.values():trees.append(hull([v[i] for i in ids]))
 # Includes every displayed rigid AND mixed-weight chain-mail vertex; the old
 # collision cap is not used for this fitted-display constraint.
 trees.append(hull(surf(bpy.data.objects['Varangian_Helmet_Mail'])[0]+surf(bpy.data.objects['Varangian_Helmet_Coif'])[0]))
 trees.append(hull(surf(bpy.data.objects['Varangian_Core_sword_shield_Shield'])[0]))
 for o in garments:
  points=[v.co.copy() for v in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data];original=[p.copy() for p in points];faces=[tuple(p.vertices) for p in o.data.polygons]
  for iteration in range(12):
   count=0
   for tree,planes in trees:
    coords=np.array([list(p) for p in points]);signed=coords@planes[:,:3].T+planes[:,3];inside=np.max(signed,axis=1)<0
    for i in np.nonzero(inside)[0]:
     q,n,j,d=tree.find_nearest(points[i]);direction=(q-points[i]).normalized() if d>1e-8 else n;points[i]+=direction*(d+.007);count+=1
    cloth=BVHTree.FromPolygons(points,faces);contacts=cloth.overlap(tree)
    for face_id in set(i for i,j in contacts):
     face=faces[face_id];center=sum((points[i] for i in face),Vector())/len(face);dist=planes[:,:3]@np.array(center)+planes[:,3];plane=planes[int(np.argmax(dist))];normal=Vector(plane[:3])
     for i in face:
      delta=.007-(normal.dot(points[i])+float(plane[3]))
      if delta>0:points[i]+=normal*delta;count+=1
   maximum=max((p-q).length for p,q in zip(points,original))
   if maximum>.05:
    record('refine_failure.json',dict(frame=f,garment=o.name,maximum_shift_m=maximum,iteration=iteration,original=[list(p) for p in original],points=[list(p) for p in points]));raise RuntimeError('Surface refinement exceeds5cm bound')
   if not count:break
  rows.append(dict(frame=f,garment=o.name,maximum_shift_m=maximum,iterations=iteration+1));samples[o.name].append(points)
 if f%24==0:print('COMPLETE_SURFACE_FIT',f,round(time.time()-started,1),rows[-2:],flush=True)
sc.frame_set(0);a=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-a
for o in garments:
 data=samples[o.name];data[-1]=[p+travel for p in data[0]]
 for i in range(len(data[0])):
  v=((data[1][i]-data[0][i])+(data[-1][i]-data[-2][i]))*.5;a=data[0][i]+v-data[1][i];b=data[-1][i]-v-data[-2][i]
  for j in range(1,7):w=(1-(j-1)/6)**2;data[j][i]+=a*w;data[-1-j][i]+=b*w
 for f,points in enumerate(data):
  for v,p in zip(o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data,points):v.co=p
 for v,p in zip(o.data.shape_keys.key_blocks[0].data,data[0]):v.co=p
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Climb_Fitted_Cloak_R18.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json','opening_receipt.json'):shutil.copy2(prior/n,OUT/n)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='Resting cloak fitted with tailored side opening and complete displayed-mail/face-covered armor constraints. Raw R10 physics retained separately; full rendered contact/visual review pending.')
record('manifest.json',r);record('refine_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),rows=rows,seconds=time.time()-started,complete_displayed_mail_used=True,armor_triangle_coverage='Every source armor polygon included in the convex region of each contributing dominant bone; no omitted transition faces.',limits='Constrained display fitting, not untouched physics. Convex face support can conservatively alter drape; full actual rendered surfaces, loop and visual gates remain required.'))
