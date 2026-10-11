"""Fresh saved candidate fidelity check; reuse exact original evaluated signatures."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
read=lambda p:json.loads(p.read_text(encoding='utf8'))
checks=read(H/'checks.json');expected=read(W/'original_evaluated_signatures.json');catalog=read(H.parent/'shield_packages_r100/catalog.json');local_refs=read(W/'package_carrier_local_geometry.json');assert len(expected)==201
p=R/checks['candidate'];assert c.sha(p)==checks['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in checks['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in checks['original_materials'].items())
for e in catalog['entries']:
 for n in e['parts']:assert c.mesh_hash(bpy.data.objects[n])==e['mesh_checks'][n]['mesh_hash']
delta=0.;part_samples=0
for half in range(201):
 f=half/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();actual={}
 for n in ['Shared_Humanoid_CC0_Rig','AnimalArmature']:
  o=bpy.data.objects[n];a=np.array([np.array(o.matrix_world@b.matrix) for b in o.pose.bones],dtype=np.float64);actual[n]=hashlib.sha256(a.tobytes()).hexdigest()
 for n in ['Cataphract_Shield','Cataphract_Lance','Cataphract_Mace']:actual[n]=hashlib.sha256(np.array(bpy.data.objects[n].matrix_world,dtype=np.float64).tobytes()).hexdigest()
 for n in checks['body_surfaces']:
  a,t=gk.world_mesh(bpy.data.objects[n]);actual[n]=hashlib.sha256(a.tobytes()+t.tobytes()).hexdigest()
 assert actual==expected[half],(f,'fresh saved native fidelity failure')
 for e in catalog['entries']:
  for n in e['parts']:
   v,t=gk.world_mesh(bpy.data.objects[n]);ref=local_refs[n];nt=np.asarray(ref['triangles']);lv=np.asarray(ref['vertices']);nv=(np.c_[lv,np.ones(len(lv))]@np.array(bpy.data.objects['Cataphract_Shield'].matrix_world).T)[:,:3];assert np.array_equal(t,nt);d=float(np.abs(v-nv).max());assert d<3e-6;(part_samples:=part_samples+1);delta=max(delta,d)
 if half%64==0:print('## R104 fresh saved whole-action fidelity phase',f,flush=True)
assert c.sha(p)==checks['candidate_sha256'];assert c.sha(R/checks['source'])==checks['source_sha256'];assert all(c.sha(R/e['library'])==e['sha256'] for e in catalog['entries'])
(H/'saved_verification.json').write_text(json.dumps({'candidate_sha256':checks['candidate_sha256'],'source_sha256':checks['source_sha256'],'fresh_saved_reopen_phases':201,'protected_rigs':2,'protected_carrier_weapon_matrices':3,'protected_actor_horse_cloth_surfaces':len(checks['body_surfaces']),'all_native_evaluated_signatures_exact':True,'shield_surface_samples':part_samples,'max_shield_surface_error_m':delta,'raw_original_mesh_material_and_packaged_mesh_hashes_match':True,'source_and_library_shas_unchanged':True,'scope':'Fresh saved native candidate vs exact original R94 downward evaluated state; actual shield triangles match frozen R100 carrier-local geometry; no original full shield catalog exists in R94 downward. Check.py supplies crossing coverage; no continuous/containment/positive grip certification or new author/game approval.'},indent=2)+'\n',encoding='utf8')
print('## R104 fresh saved verification complete',part_samples,'shield surfaces',delta,flush=True)
