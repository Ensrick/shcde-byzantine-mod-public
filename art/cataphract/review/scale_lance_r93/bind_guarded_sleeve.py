"""Bind late-imported forearm armor to the existing native deform twist route."""
from pathlib import Path
import bpy,json,sys,numpy as np,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7')];import common as c
rec=json.loads((H/'scene_receipt.json').read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];backup=W/'Cataphract_R93_Before_Sleeve_Bind.blend';assert not backup.exists();shutil.copy2(p,backup);(W/'before_sleeve_bind_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['R93_Cataphract_R83_Full_Original_Torso'];setup=json.loads(rig['cataphract_arm_guard_setup']);lower=rig.data.bones['lowerarm_r'];e=lower.head_local.copy();axis=(rig.data.bones['hand_r'].head_local-e).normalized();length=(rig.data.bones['hand_r'].head_local-e).length;group=o.vertex_groups['lowerarm_r'];twist=setup['controls']['Twist'];assert o.vertex_groups.get(twist) is None
coords=np.array([list(v.co) for v in o.data.vertices]);original={x.name:c.mesh_hash(x) for x in s.objects if x.type=='MESH'};mats={m.name:c.material_hash(m) for m in bpy.data.materials};weights0=[sum(g.weight for g in v.groups) for v in o.data.vertices];selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in o.data.vertices];selected=[(i,w) for i,w in selected if w>1e-7];assert selected;target=o.vertex_groups.new(name=twist);to_rig=rig.matrix_world.inverted()@o.matrix_world;changed=0
# Same rest-frame ramp already used by controls.install for original arm/glove:
# preserve total influences, proximal quarter stays on lowerarm, distal rolls.
for i,w in selected:
 t=((to_rig@o.data.vertices[i].co-e).dot(axis))/length;t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t);group.add([i],w*(1-t),'REPLACE')
 if t>0:target.add([i],w*t,'REPLACE');changed+=1
error=max(abs(a-sum(g.weight for g in v.groups)) for a,v in zip(weights0,o.data.vertices));assert error<1e-6
assert np.array_equal(coords,np.array([list(v.co) for v in o.data.vertices]));assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in original.items() if n!=o.name);assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mats.items())
rec['all_saved_mesh_hashes'][o.name]=c.mesh_hash(o);rec['late_imported_sleeve_bind']={'object':o.name,'source_group':'lowerarm_r','existing_native_deform_group':twist,'selected':len(selected),'redistributed':changed,'max_total_weight_error':error,'recipe':'controls.install existing rest-frame smoothstep .25..80% forearm-length blend; no rig or bone/pose/control edits','protected':'All source coordinates/topology/UV/materials, original actor meshes, joints, fists/wrist/grip and complete R66 action unchanged.'}
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);rec['scene_sha256']=c.sha(p);(H/'scene_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('## R93 late-import sleeve route bound',rec['late_imported_sleeve_bind'],flush=True)
