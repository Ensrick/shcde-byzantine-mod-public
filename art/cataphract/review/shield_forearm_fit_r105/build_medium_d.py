"""Separate rein-route correction on C fit; preserve actor and fixed rein ends."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
read=lambda p:json.loads(p.read_text(encoding='utf8'))
rec=read(H/'medium_receipt.json');source=R/rec['candidate'];assert c.sha(source)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene
rein=bpy.data.objects['Cataphract_R10_Leather_Reins'];original_world=[]
for half in range(201):
 f=half/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();original_world.append(gk.world_mesh(rein)[0])
dest=W/'medium_c_original_reins.npz';assert not dest.exists();np.savez_compressed(dest,world=np.array(original_world))
s.frame_set(0);bpy.context.view_layer.update();base=np.array([v.co[:] for v in rein.data.vertices]);assert len(base)==564
probe=read(H/'medium_rein_probe.json');xyz=probe['selected']['offset_m'];assert xyz==[-.12,-.05,0]
mask=np.zeros(564)
for i in range(141):
 t=np.clip((i-4)/(141-9),0,1);mask[282+i*2:282+i*2+2]=np.sin(np.pi*t)**2
changed=base+mask[:,None]*np.array(xyz)[None,:];assert np.linalg.norm(changed-base,axis=1).max()<=.130001
assert np.array_equal(base[:282],changed[:282]) and np.array_equal(base[282:290],changed[282:290]) and np.array_equal(base[-8:],changed[-8:])
bind=next(m for m in rein.modifiers if m.type=='SURFACE_DEFORM');assert bind.is_bound
bpy.ops.object.select_all(action='DESELECT');rein.select_set(True);bpy.context.view_layer.objects.active=rein
bpy.ops.object.surfacedeform_bind(modifier=bind.name);assert not bind.is_bound
rein.data.vertices.foreach_set('co',changed.ravel());rein.data.update();bpy.context.view_layer.update();bpy.ops.object.surfacedeform_bind(modifier=bind.name);assert bind.is_bound
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_meshes'].items() if n!=rein.name);assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_materials'].items())
dest=W/'Cataphract_Medium_Shield_Forearm_R105D.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest))
rec['fit_c_candidate']=rec['candidate'];rec['fit_c_candidate_sha256']=rec['candidate_sha256'];rec['candidate']=dest.relative_to(R).as_posix();rec['candidate_sha256']=c.sha(dest)
rec['original_surface_and_materials_unchanged']=False;rec['declared_changed_meshes']={rein.name:c.mesh_hash(rein)};rec['rein_route']={'object':rein.name,'offset_m':xyz,'method':'R79 sin(pi*t)^2 middle-span offset, opposite rein and four rings at each fixed attachment unchanged; bind renewed at original frame0','max_rest_displacement_m':float(np.linalg.norm(changed-base,axis=1).max()),'baseline_eval':str((W/'medium_c_original_reins.npz').relative_to(R)),'baseline_eval_sha256':c.sha(W/'medium_c_original_reins.npz')}
rec['status']='PROPOSED forearm fit plus separate loose-rein correction; saved checks and visual review pending';rec['scope']='Only appended shield fitting/rear leather straps and declared shield-side loose-rein middle span. Original rider/horse motion, fists, weapons, armor, UVs, materials, cape/plume preserved.'
(H/'medium_d_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8');print('## R105D forward candidate saved; actors untouched, endpoints preserved in rest coordinates',flush=True)
