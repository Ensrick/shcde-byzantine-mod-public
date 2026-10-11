"""Independent reopened source/candidate preservation at every half walk phase."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
own=Path(__file__).parent;repo=own.parents[3]
sys.path[:0]=[str(own/'audit_preservation'),str(repo/'art/lord/varangian_base/donor_arms_r30'),
 str(repo/'art/lord/varangian_base/skirt_restore_r29'),str(repo/'art/lord/varangian_base/arm_reset_r26'),
 str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/tools')]
from stable_signature import signature
from protected_skirt import snapshot
from scoped_guard import check_plan,check_signature,check_states,check_motion,supplemental_metadata
from guard import source_guard
from clavicle_guard import check_clavicles
import gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
root=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31')
source=Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend')
assert sha(source)=='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
candidate=Path(bpy.data.filepath);receipt=json.loads((candidate.parent/'candidate.json').read_text())
assert sha(candidate)==receipt['candidate_sha256'] and sha(candidate.parent/'PLAN.json')==receipt['plan_sha256']
plan=check_plan(json.loads((candidate.parent/'PLAN.json').read_text()),receipt['plan_digest'])
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
arm_profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
frames=[240+i*.5 for i in range(241)];names=list(plan['objects'])
def collect(label):
    s=bpy.context.scene;rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
    arrays={n:[] for n in names};palms=[];weapon=[]
    for i,f in enumerate(frames):
        s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
        source_guard(rig,arm,reset);check_clavicles(rig,arm_profile)
        for name in names:arrays[name].append(gk.world_mesh(bpy.data.objects[name])[0])
        palms.append([np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix) for side in ['l','r']])
        weapon.append(np.array(mace.matrix_world))
        if i%60==0:print('## R31 paired native audit',label,i,'/240',flush=True)
    return {n:np.array(rows) for n,rows in arrays.items()},np.array(palms),np.array(weapon)
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
original_signature=signature();frozen=root/'baseline_v1/signature.json'
assert original_signature==json.loads(frozen.read_text()),'Reopened source differs from complete frozen R30'
original_states={n:snapshot(bpy.data.objects[n]) for n in names};extra=supplemental_metadata()
native_before,palms_before,mace_before=collect('source')
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
delta=check_signature(original_signature,signature(),plan)
state_check=check_states(original_states,{n:snapshot(bpy.data.objects[n]) for n in names},plan)
assert supplemental_metadata()==extra,'Shape state/image bindings/packed image bytes changed'
native_after,palms_after,mace_after=collect('candidate')
motion_check=check_motion(native_before,native_after,original_states,plan,frames)
grip=dict(palms_max_abs=float(abs(palms_before-palms_after).max()),mace_max_abs=float(abs(mace_before-mace_after).max()))
assert max(grip.values())<=1e-6,grip
np.savez_compressed(out/'paired_motion.npz',frames=frames,
 **{f'source_{i}':native_before[n] for i,n in enumerate(names)},
 **{f'candidate_{i}':native_after[n] for i,n in enumerate(names)})
report=dict(status='PASS scoped saved skin, exact protected geometry/rig/materials and241-phase complement motion',
 source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),
 plan_sha256=receipt['plan_sha256'],plan_digest=receipt['plan_digest'],signature_sha256=sha(frozen),
 signature_delta=delta,state_check=state_check,motion_check=motion_check,grip=grip,
 native_phases=len(frames),source_arm_guard_phases=len(frames),supplemental_shape_and_image_metadata='EXACT',
 limits='Modified front motion and fit need independent geometry/visible review. Shared source fields below the pristine belt are explicitly clamped guides. Cape held hidden, other actions and game export/install not reviewed.')
(out/'audit.json').write_text(json.dumps(report,indent=2))
print('## R31 saved preservation PASS',grip,flush=True)
