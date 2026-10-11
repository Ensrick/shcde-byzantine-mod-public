"""Save a separately guarded static assembly, not a replacement motion bank."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(H.parent/'design_r89'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import assembly,guard as g,common as c,palettes as p
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());T=json.loads((H/'trial_receipt.json').read_text())
assert g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
geometry={o.name:g.geo(o) for o in s.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in s.objects};rigs={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
rigworld={n:[list(z) for z in bpy.data.objects[n].matrix_world] for n in rigs}
actions=g.actions();mats={m.name:c.material_hash(m) for m in bpy.data.materials}
images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
head=bpy.data.objects['CC0_Head_Only'];base=np.array([v.co[:] for v in head.data.vertices],np.float32)
def structure(o):
 h=hashlib.sha256();me=o.data
 for data,key,n,dt in [(me.edges,'vertices',len(me.edges)*2,np.int32),(me.loops,'vertex_index',len(me.loops),np.int32),(me.polygons,'loop_total',len(me.polygons),np.int32),(me.polygons,'material_index',len(me.polygons),np.int32)]:
  a=np.empty(n,dt);data.foreach_get(key,a);h.update(a.tobytes())
 for layer in me.uv_layers:
  a=np.empty(len(layer.data)*2,np.float32);layer.data.foreach_get('uv',a);h.update(layer.name.encode());h.update(a.tobytes())
 h.update(g.digest([gr.name for gr in o.vertex_groups]).encode());h.update(np.array([(v.index,q.group,q.weight) for v in me.vertices for q in v.groups],np.float64).tobytes())
 return h.hexdigest()
struct=structure(head);out=assembly.apply();assert out==T['assembly'], 'Save must use the visually reviewed exact assembly recipe'
head=bpy.data.objects['CC0_Head_Only'];target=g.geo(head);fixed=sorted(set(range(len(base)))-set(out['lower_neck_changed']))
expected=json.loads(json.dumps(states))
held=['Mameluke_Sabre_Roll_Corrected_R10','Mameluke_Seljuk_Eagle_Shield_R28']
for n in out['reparented_objects']:expected[n]['parent']=out['actor_rig']
for n in held:
 actual=json.loads(json.dumps(c.state(bpy.data.objects[n])))
 # These two mounts are intentionally reapplied relative to the new palm/arm.
 for key in ['parent','parent_type','parent_bone','basis','action']:expected[n][key]=actual[key]
 assert actual['parent'] is None and actual['parent_type']=='OBJECT' and actual['parent_bone']=='',n
 # Unparenting deliberately clears the shield's BONE metadata. Its mount is
 # independently checked in the actual forearm frame; parent inverse retained.
def verify():
 for n,sig in geometry.items():assert g.geo(bpy.data.objects[n])==(target if n=='CC0_Head_Only' else sig),n
 current_actions=g.actions();assert all(current_actions.get(n)==v for n,v in actions.items())
 assert {n:c.rig_hash(bpy.data.objects[n]) for n in rigs}==rigs
 assert {n:[list(z) for z in bpy.data.objects[n].matrix_world] for n in rigs}==rigworld
 actual_states=json.loads(json.dumps({n:c.state(bpy.data.objects[n]) for n in states}))
 differences={n:{k:dict(expected=expected[n][k],actual=actual_states[n][k]) for k in expected[n] if expected[n][k]!=actual_states[n][k]} for n in states if expected[n]!=actual_states[n]}
 if differences:
  q=H/'state_failure_v3.json';assert not q.exists();q.write_text(json.dumps(differences,indent=2));print('## R92 state failure details',json.dumps(differences),flush=True)
 assert not differences,'Unscoped attachment/state change'
 assert {n:c.material_hash(bpy.data.materials[n]) for n in mats}==mats
 assert {n:hashlib.sha256(bytes(bpy.data.images[n].packed_file.data)).hexdigest() for n in images}==images
 h=bpy.data.objects['CC0_Head_Only'];assert structure(h)==struct
 assert np.array_equal(base[fixed],np.array([v.co[:] for v in h.data.vertices],np.float32)[fixed])
 nr=bpy.data.objects[out['actor_rig']];assert not nr.animation_data or not nr.animation_data.action
 torso=bpy.data.objects[assembly.TORSO];v,_=assembly.old.gk.world_mesh(torso)
 D=json.loads((H/'anatomy.json').read_text());error=float(np.max(np.abs(v-np.array(D['cataphract']['objects']['Cataphract_R83_Full_Original_Torso']['face_world_vertices']))));assert error<2e-6
 for n in out['retargeted_skin_objects']:assert all(m.object==nr for m in bpy.data.objects[n].modifiers if m.type=='ARMATURE')
 return dict(other_meshes_exact=len(geometry)-1,original_rigs_actions_preserved=[len(rigs),len(actions)],original_materials_exact=len(mats),packed_images_exact=len(images),head_fixed_vertices_exact=len(fixed),lower_neck_changed=len(out['lower_neck_changed']),head_topology_uv_weights_exact=True,original_attachment_states_scoped=len(states),source_body_world_error_m=error,static_only=True)
checks=verify();O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r92');dest=O/'Mameluke_R92_Original_Cataphract_Assembly_Neck_Fit.blend';assert not dest.exists()
for a in bpy.data.actions:a.use_fake_user=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();checks=verify()
registry=json.loads(bpy.context.scene['Mameluke_R89_registry']);assert registry==S['registry'] and len(registry)==10
for key in registry:
 p.apply(registry,key)
 for z in registry[key]['bindings']:
  sl=bpy.data.objects[z['object']].material_slots[z['slot']];assert sl.material.name==z['material'] and sl.link=='OBJECT'
p.apply(registry,p.DEFAULT);verify()
assert g.sha(S['scene'])==S['scene_sha256'] and g.sha(out['donor_scene'])==out['donor_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=g.sha(dest),assembly=out,source_scene=S['scene'],source_sha256=S['scene_sha256'],checks=checks,registry=registry,ten_palette_sets_after_reopen=True,author_review='pending',installed=False,scope='Static source-carrier assembly and continuous original neck. Original Mameluke rig/actions remain present; no claim that they drive the new carrier or pass full-action fitting.'),indent=2))
print('## R92 saved/reopened protected static assembly',json.dumps(checks),flush=True)
