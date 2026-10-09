"""Actual save/reopen, native controls, donor identity and cloth topology."""
from pathlib import Path
import sys,json,hashlib,math,importlib.util
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
I=json.loads((H/'intake.json').read_text());B=json.loads((H/'body_receipt.json').read_text());O=Path(B['scene']).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import bulk_surface,controls
sp=importlib.util.spec_from_file_location('preserve',R/'art/cataphract/candidates/rear_trim_r7/common.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
motion=np.load(I['donor_samples']);names=I['donor_rider_names'];hnames=I['donor_horse_names']
assert sha(I['donor']['path'])==I['donor']['sha256']
bpy.ops.wm.open_mainfile(filepath=I['donor']['path']);s=bpy.context.scene
cloth_topology={}
for name in B['allowed_mesh_changes']:
    o=bpy.data.objects[name]
    cloth_topology[name]={'faces':[list(p.vertices) for p in o.data.polygons],
      'uv':{uv.name:[list(x.uv) for x in uv.data] for uv in o.data.uv_layers},'materials':[p.material_index for p in o.data.polygons]}
# Fresh original donor proof at distributed phases, real modifiers enabled.
donor_proof=[]
for f in [1,14,25,49,73,113,153,193]:
    s.frame_set(f);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];j=(f-1)*2
    err=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-motion['rider_basis'][j,k]))) for k,n in enumerate(names))
    err=max(err,max(float(np.max(np.abs(np.array(horse.pose.bones[n].matrix_basis)-motion['horse_basis'][j,k]))) for k,n in enumerate(hnames)))
    donor_proof.append({'frame':f,'full_source_vs_inventory_error':err});assert err<2e-6
assert sha(B['scene'])==B['sha256'];bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
for name,expected in cloth_topology.items():
    o=bpy.data.objects[name]
    actual={'faces':[list(p.vertices) for p in o.data.polygons],
      'uv':{uv.name:[list(x.uv) for x in uv.data] for uv in o.data.uv_layers},'materials':[p.material_index for p in o.data.polygons]}
    assert actual==expected,(name,'Control vertex correspondence/topology/UV/material-index mismatch')
for n,v in B['protected_meshes'].items():
    if n not in B['allowed_mesh_changes']:assert c.mesh_hash(bpy.data.objects[n])==v,n
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in B['materials'].items())
assert all(float(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-np.array(v))))<2e-6 for n,v in B['rest_bones'].items())
left=json.loads((H.parent/'design_r19/manifest.json').read_text())['setup'];right=json.loads(rig['cataphract_arm_guard_setup'])
skip=set(B['finger_bases'])|{'upperarm_l','lowerarm_l','hand_l'}
fit=B.get('kit_fit');right_fit=fit['ready_right_control_bases'] if fit else {}
skip.update(right_fit)
assert all([{'link':slot.link,'material':slot.material.name if slot.material else None} for slot in bpy.data.objects[n].material_slots]==v for n,v in B['material_bindings'].items())
checks=[];failed=[]
for j in range(385):
    f=1+j/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    controls.ROT='Cataphract anatomical bounds';controls.LOC='Cataphract no joint translation';controls.SCALE='Cataphract no limb stretch';controls.validate(rig,right)
    controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch';controls.validate(rig,left)
    finger_error=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(v)))) for n,v in B['finger_bases'].items())
    left_error=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(v)))) for n,v in B['left_control_bases'].items())
    donor_error=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-motion['rider_basis'][j,k]))) for k,n in enumerate(names) if n not in skip)
    horse_error=max(float(np.max(np.abs(np.array(horse.pose.bones[n].matrix_basis)-motion['horse_basis'][j,k]))) for k,n in enumerate(hnames))
    right_error=0.
    for n,ready in right_fit.items():
        expected=[]
        for integer in [math.floor(f),math.ceil(f)]:
            u=np.clip((integer-fit['start'])/(fit['end']-fit['start']),0,1);u=float(u*u*(3-2*u))
            a=Matrix(ready).to_euler('XYZ');z=Matrix(motion['rider_basis'][(integer-1)*2,names.index(n)]).to_euler('XYZ')
            expected.append(np.array([(1-u)*x+u*y for x,y in zip(a,z)]))
        target=(1-f%1)*expected[0]+(f%1)*expected[1]
        right_error=max(right_error,float(np.max(np.abs(np.array(rig.pose.bones[n].rotation_euler)-target))))
    row={'frame':f,'finger_error':finger_error,'left_control_error':left_error,'shared_donor_basis_error':donor_error,'horse_basis_error':horse_error,'right_chain_fit_error':right_error}
    checks.append(row)
    if max(finger_error,left_error)>2e-6 or max(donor_error,horse_error,right_error)>3e-5:failed.append(row)
    if f%32==1:print('## reopened native body/control check',f,flush=True)
result={'scene_sha256':B['sha256'],'samples':len(checks),'checks':checks,'failed_samples':failed,'original_donor_probe':donor_proof,
    'cloth_control_topology_uv_material_indices_exact':True,'original_fists_and_both_guard_profiles_preserved':True,'original_meshes_outside_four_derived_cloth_surfaces_preserved':True,
    'status':'NATIVE BODY PASS ONLY' if not failed else 'REVISE saved motion','installed':False,'limitations':'Source-relative saved pose/asset proof, not full equipped contact or visual acceptance.'}
(H/'body_saved_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
assert not failed,failed[:5]
print('## complete reopened body verified',len(checks),flush=True)
