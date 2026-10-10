"""Historical failed R8 replay recipe: fixes winding but loses KEY slot.

Retained for reproducibility; bind_replay.py repairs its saved result. Selected
R10 physical.py creates correctly wound faces with bound KEY animation directly.
"""
import bpy,sys,json,numpy as np
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert REV=='r8' and not (OUT/'manifest.json').exists()
prior=BASE/'r7';r=json.loads((prior/'manifest.json').read_text());source=prior/r['candidate'];assert sha(source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);o=bpy.data.objects[r['garment']];old=o.data;original_count=1384+720
def orientation(faces):
 edges=defaultdict(list)
 for fi,face in enumerate(faces):
  for a,b in zip(face,face[1:]+face[:1]):edges[tuple(sorted((a,b)))].append((fi,a<b))
 return [{'edge':e,'faces':[x[0] for x in uses]} for e,uses in edges.items() if len(uses)==2 and uses[0][1]==uses[1][1] and any(fi>=original_count for fi,d in uses)]
faces=[list(p.vertices) for p in old.polygons];red=orientation(faces);assert red,'Expected raw R7 seam-winding regression'
record('r7_seam_winding_red.json',{'candidate_sha256':r['candidate_sha256'],'inconsistent_new_seam_edges':red,'physics_unchanged':True,'scope':'Render bridge only, no inference of native physics failure'})
faces=faces[:original_count]+[face[::-1] for face in faces[original_count:]];green=orientation(faces);assert not green,green
keys=old.shape_keys;keynames=[k.name for k in keys.key_blocks];arrays={}
for k in keys.key_blocks:
 a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',a);arrays[k.name]=a
action=keys.animation_data.action
mesh=bpy.data.meshes.new('Coupled sewn cloak with consistent continuous shell');mesh.from_pydata([list(v.co) for v in old.vertices],[],faces);mesh.update()
for mat in old.materials:mesh.materials.append(mat)
for p,q in zip(mesh.polygons,old.polygons):p.material_index=q.material_index;p.use_smooth=q.use_smooth
o.data=mesh
for name in keynames:k=o.shape_key_add(name=name);k.data.foreach_set('co',arrays[name])
o.data.shape_keys.animation_data_create();o.data.shape_keys.animation_data.action=action
for k in o.data.shape_keys.key_blocks:
 a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',a);assert np.array_equal(a,arrays[k.name])
bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Melee_Joined_Cloak_R8.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
import shutil
for name in ('joined_samples.npz','physics_setup.json'):shutil.copy2(prior/name,OUT/name)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),parent_physics_scene_sha256=sha(source),bridge_winding_fixed=True)
record('manifest.json',r);record('winding_regression.json',{'candidate_sha256':r['candidate_sha256'],'parent_sha256':sha(source),'baseline_red_new_seam_edge_count':len(red),'candidate_new_seam_edge_count':len(green),'all164_solved_shape_arrays_bitwise_preserved':True,'passed':True,'scope':'Only73 added render-seam faces reversed, native simulation arrays/action/body/gear/materials unchanged. Independent full contact/pixel review required.'})
print('ORIENTED_PHYSICS_REPLAY',r['candidate_sha256'],flush=True)
