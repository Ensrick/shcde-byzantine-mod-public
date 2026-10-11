"""Save the selected R31 skin only after complete-source preservation checks."""
import bpy, sys, json, hashlib
from pathlib import Path
own = Path(__file__).parent; repo = own.parents[3]
sys.path[:0] = [str(own),str(own/'audit_waist'),str(repo/'art/lord/varangian_base/donor_arms_r30'),
               str(repo/'art/lord/varangian_base/skirt_restore_r29'),str(own/'audit_preservation')]
from stable_signature import signature, differences
from gradient_profile import apply_profile, SOURCE_SHA, NAMES
from protected_skirt import snapshot
from scoped_guard import supplemental_metadata, check_plan, check_states, check_signature, digest
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath); assert sha(source) == SOURCE_SHA
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
frozen = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/baseline_v1/signature.json')
before = signature(); assert before == json.loads(frozen.read_text()), 'Wrong or unstable complete R30 source'
before_states = {n:snapshot(bpy.data.objects[n]) for n in NAMES}
before_extra = supplemental_metadata()
profile = apply_profile(.15)
bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
after = signature(); delta = differences(after,before)
assert supplemental_metadata() == before_extra, 'Protected shape state/image binding changed'
for category in after:
    if category != 'meshes': assert after[category] == before[category], (category,delta[category])
assert set(delta['meshes']) <= set(NAMES)
for name in before['meshes']:
    changed = {k for k in before['meshes'][name] if before['meshes'][name][k] != after['meshes'][name][k]}
    assert changed <= ({'weights'} if name in NAMES else set()), (name, changed)
plan = dict(source_sha256=SOURCE_SHA,signature_sha256=sha(frozen),objects={})
for name, updates in profile['expected_updates'].items():
    lower = sorted(i for i in updates if name == NAMES[-1] and before_states[name]['co'][i][2] <= .80)
    plan['objects'][name] = dict(allowed_weight_ids=sorted(updates),
        expected_weights={str(i):w for i,w in updates.items()},lower_front_exception_ids=lower,
        lower_front_evidence={str(i):dict(source_co=before_states[name]['co'][i],
          source_weights=before_states[name]['weights'][i],
          reason='Continuous original-UV front support; preserve0.85 original residual leg skin, fade to no edit at side. Exact former lower trajectories preserve measured223..245mm flare.',
          measurement_receipt='C:/CodexArtBackups/lord-varangian/waist_connection_r31/audit_waist/projection_v1/projection.json') for i in lower})
plan_hash = digest(plan); check_plan(plan,plan_hash)
check_signature(before,after,plan)
check_states(before_states,{n:snapshot(bpy.data.objects[n]) for n in NAMES},plan)
(out/'PLAN.json').write_text(json.dumps(plan,indent=2))
candidate = out/'Lord_R31_Flexible_Waist.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
profile.update(status='SAVED NATIVE FIT; INDEPENDENT AUDIT AND VISUAL REVIEW REQUIRED',
    candidate=str(candidate),candidate_sha256=sha(candidate),source=str(source),
    plan_sha256=sha(out/'PLAN.json'),plan_digest=plan_hash,
    frozen_signature_sha256=sha(frozen),delta=delta,
    dependencies={str(p.relative_to(repo)):sha(p) for p in [own/'gradient_profile.py',
      own/'profile.py',own/'profile_original_seed.py',own/'audit_waist/source_belt_field.py']})
(out/'candidate.json').write_text(json.dumps(profile,indent=2))
print('## R31 saved',str(candidate),sha(candidate),flush=True)
