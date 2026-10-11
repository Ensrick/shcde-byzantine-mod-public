"""Reopened native waist and source-motion checks, including half-frame guards."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
own = Path(__file__).parent
root = Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30')
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
sys.path[:0] = [str(repo/'art/tools'), str(repo/'art/lord/varangian_base/skirt_restore_r29'), str(repo/'art/lord/varangian_base/arm_reset_r26'), str(repo/'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk
sys.path.insert(0,str(own))
from stable_signature import signature, differences
from protected_skirt import snapshot, check_skirt
from guard import source_guard
from clavicle_guard import check_clavicles
from evidence import write_evidence
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath)
# Compare independently reopened authoritative files through the same path.
# Retain the early capture delta separately; never allow hidden cape changes.
authority=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend')
assert sha(authority)=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
bpy.ops.wm.open_mainfile(filepath=str(authority));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
baseline=signature();assert signature()==baseline, 'Unstable source signature'
held_skirt=snapshot(bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'])
held_torso=snapshot(bpy.data.objects['Lord_R14_Lamellar_Torso'])
held_waist={name:snapshot(bpy.data.objects[name]) for name in ['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso']}
stored_baseline=json.loads((root/'baseline_v1/signature.json').read_text())
capture_delta=differences(baseline,stored_baseline)
write_evidence(out/'paired_authority_signature.json',baseline)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
current=signature();assert signature()==current, 'Unstable candidate signature'
motion = np.load(root/'baseline_v1/motion.npz')
original = json.loads(Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json').read_text())['state']
delta = differences(current, baseline)
waist_names = ['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso']
editable=set(waist_names)
for name,old in baseline['meshes'].items():
    new=current['meshes'][name]
    changed=[k for k in old if old[k]!=new[k]]
    assert set(changed)<=({'weights'} if name in editable else set()),(name,changed)
for category in ['armatures','actions','materials']:
    assert all(current[category].get(name)==value for name,value in baseline[category].items()),(category,delta[category])
has_donor_arms='Lord_R30_Original_Closed_Hands' in current['meshes']
if has_donor_arms:
    fit=json.loads((own/'ARM_FIT_AUTHORITY.json').read_text());new_expected=set(fit['new_objects'])
else:new_expected=set()
assert set(current['meshes'])-set(baseline['meshes'])==new_expected,'Unexpected new/missing arm surfaces'
hide_objects={'Lord_R26_Original_Quaternius_Arms','Lord_R28_Original_Quaternius_Sleeves'} if has_donor_arms else set()
for name,old in baseline['bindings'].items():
    new=current['bindings'][name]
    changes=[k for k in old if old[k]!=new[k]]
    allowed={'hide_render','hidden'} if name in hide_objects else ({'modifiers'} if name in waist_names[:2] else set())
    assert set(changes)<=allowed,(name,changes)
    if 'modifiers' in changes:
        assert len(old['modifiers'])==len(new['modifiers'])
        for a,b in zip(old['modifiers'],new['modifiers']):
            assert all(b[k]==value for k,value in a.items() if k!='preserve_volume')
            assert b['preserve_volume'] is False if b['type']=='ARMATURE' else b['preserve_volume']==a['preserve_volume']
sk = bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt']
skirt = check_skirt(sk, original, [i for i,p in enumerate(original['co']) if p[2] > .80])
assert snapshot(sk)==held_skirt, 'Whole improved R29 skirt changed'
# Independent measured field authority; rejects the older flaring v1 field.
proposal=json.loads((own/'audit_waist/B_FIELD_PROPOSAL.json').read_text())
knots=proposal['field_knots'];owners=proposal['owners']
def smooth(a,b,z):
    t=float(np.clip((z-a)/(b-a),0,1));return t*t*(3-2*t)
def field(z):
    if z<=knots[0][0]:return dict(zip(owners,knots[0][1]))
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if z<=b:
            t=smooth(a,b,z);return dict(zip(owners,(1-t)*np.array(x)+t*np.array(y)))
    return dict(zip(owners,knots[-1][1]))
field_error=0.;upper_protected=0
for name in waist_names:
    state=snapshot(bpy.data.objects[name])
    oldgroups=held_waist[name]['groups']
    assert state['groups'][:len(oldgroups)]==oldgroups, ('Existing group order/names changed',name)
    assert set(state['groups'][len(oldgroups):])<=set(owners)-set(oldgroups), ('Undeclared new groups',name)
    for index,(p,weights) in enumerate(zip(state['co'],state['weights'])):
        z=p[2];expected=field(z)
        if 'Torso' in name:
            original_weights=held_torso['weights'][index]
            if z>=1.12:
                assert weights==original_weights, ('Upper chest skin metadata changed',index)
                upper_protected+=1;continue
            amount=1-smooth(1.08,1.12,z)
            expected={n:(1-amount)*original_weights.get(n,0)+amount*expected.get(n,0) for n in set(original_weights)|set(expected)}
        error=max(abs(weights.get(n,0)-expected.get(n,0)) for n in set(weights)|set(expected));field_error=max(field_error,error)
assert field_error<=2e-6, ('Saved waist does not match prescribed B field',field_error)
rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
mace = bpy.data.objects['Lord_Mace']
reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
profile = json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
errors = dict(lower_panels=0., palms=0., mace=0.)
belt = bpy.data.objects['Lord_R14_Belt']; pad = bpy.data.objects['Lord_R14_Waist_Cushion']
edges = np.array([tuple(e.vertices) for e in belt.data.edges]); lengths = []; belt_local = []; contacts=[]
for step in range(241):
    frame = 240 + step*.5
    scene.frame_set(int(frame), subframe=frame-int(frame)); bpy.context.view_layer.update()
    source_guard(rig, arm, reset); check_clavicles(rig, profile)
    if step % 2: continue
    index = step//2
    errors['lower_panels'] = max(errors['lower_panels'], float(np.abs(gk.world_mesh(sk)[0][motion['lower_ids']]-motion['lower_panels'][index]).max()))
    palms = np.array([np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix) for side in ['l','r']])
    errors['palms'] = max(errors['palms'], float(np.abs(palms-motion['palms'][index]).max()))
    errors['mace'] = max(errors['mace'], float(np.abs(np.array(mace.matrix_world)-motion['mace'][index]).max()))
    points,_ = gk.world_mesh(belt)
    lengths.append(np.linalg.norm(points[edges[:,0]]-points[edges[:,1]],axis=1))
    inverse = np.array((bpy.data.objects['Shared_Humanoid_CC0_Rig'].matrix_world@bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones['spine_01'].matrix).inverted())
    belt_local.append((np.column_stack([points,np.ones(len(points))])@inverse.T)[:,:3])
    if index%10==0:
        tree = gk.world_bvh(sk)
        contacts.append(dict(frame=frame,skirt_overlap_pairs={name:len(tree.overlap(gk.world_bvh(bpy.data.objects[name]))) for name in waist_names}))
    if index%30==0: print('## R30 saved waist/source audit',index,'/120',flush=True)
assert all(v<=1e-6 for v in errors.values()), errors
lengths=np.array(lengths); belt_local=np.array(belt_local)
edge_change=float(np.ptp(lengths,axis=0).max())
assert edge_change > .0001, ('Belt remained internally rigid',edge_change)
write_evidence(out/'audit.json',dict(status='PASS paired saved-source preservation, exact waist field, protected motion and internally active belt; visual fit requires separate review',candidate=str(source),candidate_sha256=sha(source),authority=str(authority),authority_sha256=sha(authority),paired_authority_signature_sha256=sha(out/'paired_authority_signature.json'),early_capture_delta=capture_delta,native_guard_checks=241,protected_motion_frames=121,protected_lower_vertices=len(motion['lower_ids']),max_errors=errors,whole_R29_skirt_held=True,protected_upper_torso_vertices=upper_protected,max_independent_field_weight_error=field_error,skirt=skirt,delta=delta,belt_internal_edge_length_change_max_m=edge_change,belt_motion_in_lumbar_frame_max_m=float(np.linalg.norm(belt_local-belt_local[0],axis=2).max()),waist_contact_diagnostics=contacts,limits='Exact paired native opens compare every protected original raw mesh, shape key, material/action/rig signature. Early captured hidden-mesh discrepancy retained separately, no waiver in final gate. Surface pair counts describe concealed contacts, not garment acceptance. Internal edge activity does not prove natural bending; no universal human-joint or all-action proof; author review required.'))
print('## R30 protected-motion audit saved',errors,'belt edge change',edge_change,flush=True)
