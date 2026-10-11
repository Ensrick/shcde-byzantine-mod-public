"""Independent reopened final waist field and whole-R29 skirt check; no saves."""
import bpy, sys, hashlib, json
from pathlib import Path
import numpy as np

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
own = Path(__file__).parent
sys.path[:0] = [str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from protected_skirt import snapshot
from evidence import write_evidence

out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
root = Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30')
spec = json.loads((own/'B_FIELD_PROPOSAL.json').read_text())
candidate = Path(bpy.data.filepath)
receipt = json.loads((candidate.parent/'waist.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
accepted_candidates = {
    '29ccea60895e45095ad418e9ba1d6aa143d3d7516cebbb1b84f673d4946fb2c5': spec['source_native_sha256'],
    '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08': 'b67f5c0642929617d6c22127dcc06644a2c2f19ee7393151f96e42752b083e1f',
}
candidate_sha = sha(candidate)
assert candidate_sha in accepted_candidates, 'Candidate is not an explicitly pinned review target'
assert sha(spec['source_native']) == spec['source_native_sha256']
assert receipt['source_sha256'] == accepted_candidates[candidate_sha]
assert sha(receipt['source']) == receipt['source_sha256']
assert Path(receipt['candidate']).resolve() == candidate.resolve()
assert candidate_sha == receipt['candidate_sha256']
assert receipt['knots'] == spec['field_knots']
names = ['Lord_R14_Belt', 'Lord_R14_Waist_Cushion', 'Lord_R14_Lamellar_Torso', 'Lord_R12_Articulated_Lamellar_Skirt']
bpy.ops.wm.open_mainfile(filepath=spec['source_native'])
bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
old = {n: snapshot(bpy.data.objects[n]) for n in names}
skirt_json = root/'baseline_v1/skirt.json'
held = json.loads(skirt_json.read_text())
assert held == old[names[-1]], 'Frozen baseline whole skirt differs from hash-verified R29'
original = json.loads(Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json').read_text())['state']
lower = [i for i, co in enumerate(original['co']) if co[2] <= .80]
assert len(lower) == 1192
assert old[names[-1]]['co'] == original['co']
assert all(held['weights'][i] == original['weights'][i] for i in lower)

def smooth(a, b, z):
    t = float(np.clip((z-a)/(b-a), 0, 1))
    return t*t*(3-2*t)

def field(z):
    knots = spec['field_knots']; owners = spec['owners']
    if z <= knots[0][0]: return dict(zip(owners, knots[0][1]))
    for (a, x), (b, y) in zip(knots, knots[1:]):
        if z <= b:
            t = smooth(a, b, z)
            return {n: (1-t)*u+t*v for n, u, v in zip(owners, x, y)}
    return dict(zip(owners, knots[-1][1]))

def expected(n, i):
    z = old[n]['co'][i][2]; w = old[n]['weights'][i]
    if 'Skirt' in n: return w
    f = field(z)
    if 'Torso' not in n: return f
    if z >= 1.12: return w
    t = 1-smooth(1.08, 1.12, z)
    return {k: (1-t)*w.get(k, 0)+t*f.get(k, 0) for k in set(w)|set(f)}

def inspect(candidate):
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
    report = dict(candidate=str(candidate), sha256=sha(candidate), meshes={}, pass_field=True,
                  pass_upper_protected=True, pass_whole_R29_skirt=True, pass_raw_scope=True)
    for n in names:
        now = snapshot(bpy.data.objects[n]); maximum = 0.; failed = 0; upchanged = []
        for i, wi in enumerate(now['weights']):
            ex = expected(n, i)
            error = max(abs(wi.get(k, 0)-ex.get(k, 0)) for k in set(wi)|set(ex))
            maximum = max(maximum, error); failed += int(error > 2e-6)
            if 'Torso' in n and old[n]['co'][i][2] >= 1.12 and wi != old[n]['weights'][i]:
                upchanged.append(i)
        raw = all(now[k] == old[n][k] for k in ['co', 'faces', 'uv', 'materials'])
        # The declared field requires groups absent from a rigid single-bone
        # source belt/pad. Retain source groups in order and allow only missing
        # central owners to be appended; never require those legitimate new
        # groups to be absent or allow arbitrary replacement/renaming.
        prior_groups = old[n]['groups']; new_groups = now['groups']
        additions = new_groups[len(prior_groups):]
        groups = new_groups[:len(prior_groups)] == prior_groups
        groups &= set(additions) <= set(spec['owners'])-set(prior_groups)
        groups &= len(additions) == len(set(additions))
        if 'Skirt' in n: groups &= new_groups == prior_groups
        raw &= groups
        report['meshes'][n] = dict(max_expected_field_error=maximum, field_error_vertices=failed,
                                   upper_exact_dictionary_changed_count=len(upchanged),
                                   raw_geometry_uv_materials_exact=all(now[k] == old[n][k] for k in ['co', 'faces', 'uv', 'materials']),
                                   original_group_order_retained=groups, declared_owner_groups_added=additions)
        report['pass_field'] &= not failed
        report['pass_upper_protected'] &= not upchanged
        report['pass_raw_scope'] &= raw
        if 'Skirt' in n:
            report['pass_whole_R29_skirt'] = now == held
    return report

v1 = inspect(spec['native_v1_comparator'])
v2 = inspect(root/'waist_v2/Lord_R30_Shared_Waist.blend')
final = inspect(receipt['candidate'])
passes = ['pass_field', 'pass_upper_protected', 'pass_whole_R29_skirt', 'pass_raw_scope']
report = dict(status='PASS' if all(final[k] for k in passes) else 'FAIL',
              source=spec['source_native'], source_sha256=spec['source_native_sha256'],
              frozen_B_spec_sha256=sha(own/'B_FIELD_PROPOSAL.json'),
              frozen_R29_skirt_snapshot_sha256=sha(skirt_json),
              frozen_R29_skirt_exact_against_native=True, protected_original_lower_vertices=len(lower),
              v1_RED=v1, v2_RED=v2, final=final,
              limits='Read-only saved skin field/raw scope check; no motion, full rig, donor-arm fit, cape or visual fit certification. Full-original R27 skirt experimental recommendation superseded by exact whole R29 skirt authority.')
write_evidence(out/'final_saved_field_review.json', report)
assert not v1['pass_field'], 'Actual v1 field unexpectedly passes B'
assert not v2['pass_upper_protected'] and not v2['pass_whole_R29_skirt'], 'Actual rejected v2 unexpectedly passes final exact scope'
assert all(final[k] for k in passes), report
print('## Independent final B field and whole R29 skirt PASS; actual v1/v2 RED', flush=True)
