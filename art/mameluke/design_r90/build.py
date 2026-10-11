"""Save a scoped, reversible existing-collar fitting and audit after reopen."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(H.parent/'design_r89'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import guard as g,common as c,palettes as p,fit
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
geometry={o.name:g.geo(o) for o in s.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in s.objects};rigs={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
actions=g.actions();mats={m.name:c.material_hash(m) for m in bpy.data.materials}
images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
o=bpy.data.objects[fit.TORSO];probe=json.loads((H/'probe.json').read_text());ids=fit.selection(probe)
coords=np.array([v.co[:] for v in o.data.vertices],np.float32);other=sorted(set(range(len(coords)))-set(ids))
def structure(o):
 h=hashlib.sha256();me=o.data
 for data,key,n,dt in [(me.edges,'vertices',len(me.edges)*2,np.int32),(me.loops,'vertex_index',len(me.loops),np.int32),(me.polygons,'loop_total',len(me.polygons),np.int32),(me.polygons,'material_index',len(me.polygons),np.int32)]:
  a=np.empty(n,dt);data.foreach_get(key,a);h.update(a.tobytes())
 for layer in me.uv_layers:
  a=np.empty(len(layer.data)*2,np.float32);layer.data.foreach_get('uv',a);h.update(layer.name.encode());h.update(a.tobytes())
 h.update(g.digest([gr.name for gr in o.vertex_groups]).encode());h.update(np.array([(v.index,q.group,q.weight) for v in me.vertices for q in v.groups],np.float64).tobytes())
 return h.hexdigest()
struct=structure(o)
# Bounded front-opening reproduction on actual bind triangles; not all-action clearance.
samples=[(x,z) for z in [1.380,1.385,1.390] for x in [-.04,-.02,.02,.04]]
def opening():
 tree=BVHTree.FromPolygons([v.co for v in o.data.vertices],[q.vertices for q in o.data.polygons])
 return [tree.ray_cast(Vector((x,.04,z)),Vector((0,-1,0)),.2)[0] is not None for x,z in samples]
red=opening();assert red==[False]*12
for i in ids:o.data.vertices[i].co=fit.corrected(coords[i])
o.data.update();bpy.context.view_layer.update();green=opening();assert green==[True]*12
target=g.geo(o);expected=np.array([v.co[:] for v in o.data.vertices],np.float32)
assert np.array_equal(coords[other],expected[other]) and structure(o)==struct
delta=expected[ids]-coords[ids]
def verify(deep):
 for n,sig in geometry.items():assert g.geo(bpy.data.objects[n])==(target if n==fit.TORSO else sig),n
 assert g.actions()==actions and {n:c.rig_hash(bpy.data.objects[n]) for n in rigs}==rigs
 assert {n:c.state(bpy.data.objects[n]) for n in states}==states
 if deep:
  assert {m.name:c.material_hash(m) for m in bpy.data.materials}==mats
  assert {i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}==images
 assert structure(bpy.data.objects[fit.TORSO])==struct and opening()==green
 return dict(other_meshes_exact=len(geometry)-1,rigs_exact=len(rigs),actions_exact=len(actions),materials_exact=len(mats),packed_images_exact=len(images),object_states_exact=len(states),changed_collar_vertices=len(ids),unchanged_torso_vertices=len(other),topology_uv_weights_exact=True)
checks=verify(True)
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r90');O.mkdir(parents=True,exist_ok=True)
dest=O/'Mameluke_R90_Scale_Neckline_Fitted.blend';assert not dest.exists()
s['Mameluke_R90_neckline_fit']='Local existing collar and adjoining garment lip; R89 ten palettes retained; native author review pending.'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;o=bpy.data.objects[fit.TORSO];checks=verify(True)
registry=json.loads(s['Mameluke_R89_registry']);assert registry==S['registry'] and len(registry)==10
for key in registry:
 p.apply(registry,key)
 for z in registry[key]['bindings']:
  sl=bpy.data.objects[z['object']].material_slots[z['slot']];assert sl.material.name==z['material'] and sl.link=='OBJECT'
p.apply(registry,p.DEFAULT);verify(False)
phases=[]
for frame in [1,13,25,37,49,61]:
 s.frame_set(frame);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 assert len(me.vertices)==5994 and len(me.polygons)==8187
 assert all(np.isfinite(v.co[:]).all() for v in me.vertices)
 phases.append(dict(frame=frame,vertices=len(me.vertices),faces=len(me.polygons),finite=True));e.to_mesh_clear()
s.frame_set(1);bpy.context.view_layer.update();verify(False)
assert g.sha(S['scene'])==S['scene_sha256']
out=dict(scene=str(dest),scene_sha256=g.sha(dest),source_scene=S['scene'],source_sha256=S['scene_sha256'],source_commit='2d3e436e',registry=registry,default=p.DEFAULT,checks=checks,geometry={n:target if n==fit.TORSO else v for n,v in geometry.items()},rigs=rigs,actions=actions,collar_selection=ids,collar_original=coords[ids].tolist(),max_vertex_displacement=float(np.linalg.norm(delta,axis=1).max()),front_gap_regression=dict(samples=samples,source_RED=red,candidate_GREEN=green,scope='12 front-directed bind-space rays through reported lower-neck opening. Does not certify skin clearance, remaining side joins or all actions.'),native_idle_geometry_samples=phases,ten_palette_sets_after_reopen=True,scope='Existing collar geometry only; no whole-suit scaling, new neck tubes, head/hand/rig/action/horse changes. Static author fit review and complete-action garment clearance pending.',author_review='pending',installed=False)
(H/'scene_receipt.json').write_text(json.dumps(out,indent=2));print('## R90 neckline native preserved and verified',json.dumps(checks),flush=True)
