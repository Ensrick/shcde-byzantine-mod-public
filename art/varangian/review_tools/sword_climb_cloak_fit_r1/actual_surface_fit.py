"""Local separating planes from real intersecting body triangles, without hull filling."""
import bpy,sys,json,shutil,itertools,collections,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION in ('r19','r20','r21') and not (OUT/'manifest.json').exists();prior=OUT.parent/'r17';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];garments=[bpy.data.objects['Fitted climbing cloak | '+s] for s in ('Shoulder wrap','Back mantle')]
names=['Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Core_sword_shield_Shield']
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return v,t
maps={};dominant={}
for o in garments:
 tri=collections.defaultdict(set);edge=collections.defaultdict(set)
 for p in o.data.polygons:
  face=tuple(p.vertices)
  for ids in itertools.combinations(face,3):tri[frozenset(ids)].add(p.index)
  for a,b in zip(face,face[1:]+face[:1]):edge[frozenset((a,b))].add(p.index)
 maps[o.name]=(tri,edge)
for name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
 o=bpy.data.objects[name];groups={g.index:g.name for g in o.vertex_groups};bone=[]
 for v in o.data.vertices:
  actual=[g for g in v.groups if groups[g.group] in rig.pose.bones];bone.append(groups[max(actual,key=lambda g:g.weight).group])
 dominant[name]=bone
def direction(name,center,body,triangle,chest):
 if 'Shield' in name:return (chest.to_3x3()@Vector((0,0,1))).normalized()
 if 'Helmet' in name:
  head=rig.matrix_world@rig.pose.bones['Head'].matrix;axis=(head.to_3x3()@Vector((0,1,0))).normalized();origin=head.translation;nearest=origin+axis*(center-origin).dot(axis)
 else:
  counter=collections.Counter(dominant[name][i] for i in triangle);bone=rig.pose.bones[counter.most_common(1)[0][0]];a=rig.matrix_world@bone.head;b=rig.matrix_world@bone.tail;axis=b-a;amount=max(0,min(1,(center-a).dot(axis)/axis.length_squared));nearest=a+axis*amount
 d=center-nearest
 assert d.length>.001,'Ambiguous exterior direction'
 return d.normalized()
setup=json.loads((prior/'climb_setup.json').read_text());pins={o.name:set(next(e['pins'] for e in setup['source_cloth'] if e['name']==o.name)) for o in garments}
samples={o.name:[] for o in garments};rows=[];started=time.time()
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;bodies={}
 for name in names:
  v,t=surf(bpy.data.objects[name]);bodies[name]=(v,t,BVHTree.FromPolygons(v,t,all_triangles=True))
 for o in garments:
  N=len(o.data.vertices);key=o.data.shape_keys.key_blocks[f'Native cloth {f:03}'];points=[v.co.copy() for v in key.data];original=[p.copy() for p in points];tri_map,edge_map=maps[o.name];initial=0
  for iteration in range(10):
   for v,p in zip(key.data,points):v.co=p
   bpy.context.view_layer.update();v,t=surf(o);assert len(v)==2*N;tree=BVHTree.FromPolygons(v,t,all_triangles=True);corrections={};contacts=0
   for name,(body,bt,body_tree) in bodies.items():
    pairs=tree.overlap(body_tree);contacts+=len(pairs);by_face=collections.defaultdict(set)
    for i,j in pairs:
     ids=frozenset(k%N for k in t[i]);fs=tri_map[ids] if len(ids)==3 else edge_map[ids] if len(ids)==2 else set();assert fs,('Unmapped cloth shell',f,o.name,ids)
     for face_id in fs:by_face[face_id].add(j)
    for face_id,body_faces in by_face.items():
     face=tuple(o.data.polygons[face_id].vertices);center=sum((points[i] for i in face),Vector())/len(face);representative=bt[next(iter(body_faces))];d=direction(name,center,body,representative,chest);boundary=max(body[k].dot(d) for j in body_faces for k in bt[j])+.005
     for i in face:
      shift=boundary-points[i].dot(d)
      if shift>0:
       delta=d*shift
       if i not in corrections or delta.length>corrections[i].length:corrections[i]=delta
   if iteration==0:initial=contacts
   if not contacts:break
   assert corrections,('Actual contacts without outward correction',f,o.name)
   for i,delta in corrections.items():points[i]+=delta
   maximum=max((p-q).length for p,q in zip(points,original))
   pinned=max((points[i]-original[i]).length for i in pins[o.name]);free_limit=.04 if REVISION=='r19' else .06
   pin_limit=.04 if REVISION=='r21' else .025
   if maximum>free_limit or pinned>pin_limit:
    record('actual_fit_failure.json',dict(frame=f,garment=o.name,iteration=iteration,maximum_shift_m=maximum,pinned_shift_m=pinned,free_trial_limit_m=free_limit,collar_trial_limit_m=pin_limit,contacts=contacts,points=[list(p) for p in points],original=[list(p) for p in original]));raise RuntimeError('Actual surface correction exceeds recorded fitting trial caps')
  rows.append(dict(frame=f,garment=o.name,initial_rendered_pairs=initial,last_rendered_pairs=contacts,iterations=iteration+1,maximum_shift_m=max((p-q).length for p,q in zip(points,original))));samples[o.name].append(points)
 if f%24==0:print('ACTUAL_SURFACE_FIT',f,round(time.time()-started,1),rows[-2:],flush=True)
sc.frame_set(0);a=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-a
for o in garments:
 data=samples[o.name];data[-1]=[p+travel for p in data[0]]
 for i in range(len(data[0])):
  speed=((data[1][i]-data[0][i])+(data[-1][i]-data[-2][i]))*.5;a=data[0][i]+speed-data[1][i];b=data[-1][i]-speed-data[-2][i]
  for j in range(1,7):weight=(1-(j-1)/6)**2;data[j][i]+=a*weight;data[-1-j][i]+=b*weight
 for f,points in enumerate(data):
  for v,p in zip(o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data,points):v.co=p
 for v,p in zip(o.data.shape_keys.key_blocks[0].data,data[0]):v.co=p
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/f'Varangian_Sword_Climb_Fitted_Cloak_{REVISION.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json','opening_receipt.json'):shutil.copy2(prior/n,OUT/n)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='Resting cloak, small connected side opening, local actual rendered body/mail/shield triangle clearance corrections. Raw native physics preserved in R10; complete contact/loop/visual review pending.')
record('manifest.json',r);record('actual_fit_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),rows=rows,seconds=time.time()-started,body_surfaces=names,limits='Local real surface collision correction, not a cloth simulation. No convex filling. Full native gear/floor/layer/contact checks and complete visual inspection remain required.'))
