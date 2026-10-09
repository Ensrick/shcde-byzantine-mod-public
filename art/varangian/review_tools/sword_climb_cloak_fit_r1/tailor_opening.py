"""Tailored side-hem opening for the sheath; no actor, gear or cloth-track edits."""
import bpy,bmesh,sys,json,shutil,itertools,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert REVISION=='r17' and not (OUT/'manifest.json').exists();prior=OUT.parent/'r12';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256']
failure=prior/'failure_continuous_side_panel';failure.mkdir(exist_ok=True)
for p in (prior/'quick_contacts.json',H/'tailor_hem.py',H/'seat_hem_faces.py'):shutil.copy2(p,failure/p.name)
(failure/'reason.json').write_text(json.dumps(dict(observed='Blade/sheath pass through interior mantle faces. Inward/lateral/rear displacements produce armor contacts or excessive deformation; R13..R16 failures and native inputs remain retained.',correction='A bounded connected side-hem opening, based on actual rendered-thickness intersections over all145 frames. Tracks and all other geometry unchanged; no hidden actors.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mantle=bpy.data.objects['Fitted climbing cloak | Back mantle'];N=len(mantle.data.vertices)
faces=[tuple(p.vertices) for p in mantle.data.polygons];tri_map=collections.defaultdict(set);edge_map=collections.defaultdict(set)
for i,face in enumerate(faces):
 for tri in itertools.combinations(face,3):tri_map[frozenset(tri)].add(i)
 for a,b in zip(face,face[1:]+face[:1]):edge_map[frozenset((a,b))].add(i)
adjacent={i:set() for i in range(len(faces))}
for fs in edge_map.values():
 for i in fs:adjacent[i].update(fs-{i})
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return v,t
cut=set();rows=[]
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();v,t=surf(mantle);assert len(v)==2*N;tree=BVHTree.FromPolygons(v,t,all_triangles=True);frame_faces=set()
 for name in ('Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension'):
  body=BVHTree.FromPolygons(*surf(bpy.data.objects[name]),all_triangles=True);pairs=tree.overlap(body)
  for j,k in pairs:
   ids=frozenset(i%N for i in t[j]);mapped=tri_map[ids] if len(ids)==3 else edge_map[ids] if len(ids)==2 else set();assert mapped,('Unmapped rendered cloth contact',f,j,ids);frame_faces.update(mapped)
 cut.update(frame_faces);rows.append(dict(frame=f,intersecting_original_faces=len(frame_faces)))
 if f%30==0:print('OPENING_CONTACT_BANK',f,'union',len(cut),flush=True)
assert cut and len(cut)<len(faces)*.15,('Opening would remove excessive cloth',len(cut),len(faces))
# Add one tailoring margin around the exact contact bank, then connect every
# component to the side hem. No isolated holes or sewn neckline cuts allowed.
cut.update(j for i in list(cut) for j in adjacent[i])
sc.frame_set(0);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;ci=chest.inverted();points=[v.co.copy() for v in mantle.data.shape_keys.key_blocks['Native cloth 000'].data];local=[ci@p for p in points]
scab=bpy.data.objects['Varangian climbing sword leather scabbard'];sv,st=surf(scab);sign=1 if sum((ci@p).x for p in sv)>0 else -1
boundary=set()
for edge,ids in edge_map.items():
 if len(ids)!=1:continue
 p=sum((local[i] for i in edge),Vector())/len(edge)
 if p.x*sign>0 and p.y<-.12:boundary.update(ids)
assert boundary,'No actual side hem identified'
remaining=set(cut)
while remaining:
 first=next(iter(remaining));component={first};queue=[first]
 while queue:
  i=queue.pop()
  for j in adjacent[i]&remaining-component:component.add(j);queue.append(j)
 remaining-=component
 if component&boundary:continue
 queue=collections.deque(component);previous={i:None for i in component};target=None
 while queue and target is None:
  i=queue.popleft()
  if i in boundary:target=i;break
  for j in adjacent[i]:
   if j not in previous and all(local[k].y<.02 for k in faces[j]):previous[j]=i;queue.append(j)
 assert target is not None,'No bounded hem path; preserve candidate'
 while target is not None:cut.add(target);target=previous[target]
assert len(cut)<len(faces)*.2 and all(all(local[k].y<.08 for k in faces[i]) for i in cut),('Opening exceeds margin or reaches neckline',len(cut))
before_keys={k.name:[tuple(v.co) for v in k.data] for k in mantle.data.shape_keys.key_blocks};bm=bmesh.new();bm.from_mesh(mantle.data);bm.faces.ensure_lookup_table();bm.verts.ensure_lookup_table();index_layer=bm.verts.layers.int.new('Tailoring original vertex index')
for i,v in enumerate(bm.verts):v[index_layer]=i
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in sorted(cut)],context='FACES_ONLY');bm.to_mesh(mantle.data);bm.free();mantle.data.update()
assert len(mantle.data.vertices)==N
assert [v.value for v in mantle.data.attributes['Tailoring original vertex index'].data]==list(range(N)),'Tailoring changed vertex order'
# BMesh rewrites shape layers relative to its edited basis. Explicitly restore
# every immutable native point after the face-only topology edit, then compare.
for k in mantle.data.shape_keys.key_blocks:
 for v,p in zip(k.data,before_keys[k.name]):v.co=p
assert before_keys=={k.name:[tuple(v.co) for v in k.data] for k in mantle.data.shape_keys.key_blocks},'Tailoring changed native cloth tracks'
assert len(mantle.data.polygons)==len(faces)-len(cut)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Climb_Fitted_Cloak_R17.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json'):shutil.copy2(prior/n,OUT/n)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),cloth='Resting cloak fitted to current shoulders, with a connected tailored side-hem opening around the sheath. Tracks unchanged; raw R10 physics preserved. Full rendered contact/visual review pending.')
record('manifest.json',r);record('opening_receipt.json',dict(parent_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),source_faces=len(faces),removed_faces=len(cut),removed_indices=sorted(cut),remaining_faces=len(mantle.data.polygons),native_shape_key_points_preserved=True,actual_rendered_contact_frames=rows,side_hem_connected=True,neckline_preserved=True,limits='All145 rendered intersection phases select the opening; new Solidify rim and original native tracks must still pass all gates. Numeric clearance is not visual approval.'))
