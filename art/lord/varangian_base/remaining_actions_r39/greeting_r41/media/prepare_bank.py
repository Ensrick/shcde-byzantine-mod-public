"""Freeze actual audited greeting/cape into fresh approved-camera media banks."""
import argparse
import ast
import copy
import json
from pathlib import Path
import shutil
from adapter import (UNIT, OWN, OLD, PIPE, ROOT, BASE, RESET, MONITOR, MONITOR_SHA,
                     MODEL_SOURCE_SHA, CODE, c, frame_plan, actor_result, source_authorities)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    names = ('build','audit','solve_freeze','material_proof','actor_proof')
    for name in names:
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
        p.add_argument('--'+name.replace('_','-')+'-sha256',required=True)
    p.add_argument('--body-action',help='Optional expected-name assertion; actual assignment comes from actor proof')
    p.add_argument('--arms-action',help='Optional expected-name assertion; actual assignment comes from actor proof')
    p.add_argument('--bank-label',default='v1')
    a = p.parse_args(); bound = {}
    c.bank_path(a.bank_label)  # Reuse the existing conservative safe-component rule.
    for name in names:
        path = getattr(a,name).resolve(); digest = getattr(a,name+'_sha256')
        c.require(c.sha(path) == digest, 'Explicit audited input changed:'+name); bound[str(path)] = digest
    build = c.read(a.build); audit = c.read(a.audit); solve = c.read(a.solve_freeze); actor = c.read(a.actor_proof)
    active = actor['active_actions']
    expected_actions = {name:None if assignment is None else assignment['name'] for name,assignment in active.items()}
    expected_slots = {name:None if assignment is None else assignment['slot'] for name,assignment in active.items()}
    body_action = expected_actions['Shared_Humanoid_CC0_Rig']
    arms_action = expected_actions['Lord_R26_Original_Quaternius_Arm_Rig']
    c.require(body_action and arms_action and (a.body_action is None or a.body_action == body_action)
              and (a.arms_action is None or a.arms_action == arms_action), 'Actual body/arm assignments differ from optional assertions')
    for terminal, result_path in [(a.solve_freeze.resolve().parent/'COMPLETED.json',a.build),
        (a.audit.resolve().parent.parent/(a.audit.parent.name+'_dispatch')/'COMPLETED.json',a.audit)]:
        closed = c.read(terminal)
        c.require(closed['status'] == 'COMPLETED' and closed['exit_code'] == closed['caller_exit_code'] == 0
                  and closed['completed_output']['result_sha256'] == c.sha(result_path),
                  'Actual clean original solve/audit completion required')
        bound[str(terminal)] = c.sha(terminal)
    action = build['action']; rows = frame_plan(action)
    c.require(build['candidate_sha256'] == audit['candidate_sha256'] and c.sha(build['candidate']) == build['candidate_sha256'],
              'Actual saved audited native scene required')
    c.require(build['freeze_sha256'] == c.sha(a.solve_freeze) == audit['solve_freeze_sha256']
              and action == solve['action'] == audit['action'], 'Actual actor/solve/audit clock differs')
    c.require(solve['cloth_profile'] == 'quiet_standing' and solve['warmup'] == 120,
              'Actual approved quiet-standing greeting physics required')
    for name in ('material_proof','actor_proof'):
        c.require(solve['dependencies'].get(str(getattr(a,name).resolve())) == getattr(a,name+'_sha256'),
                  'Proof must actually be bound by the native solve:'+name)
    binding_path = OWN.parent/'cloth/ACTOR_BINDING.json'
    c.require(solve['dependencies'].get(str(binding_path.resolve())) == c.sha(binding_path),
              'Current greeting cloth/model binding required')
    binding = c.read(binding_path)
    c.require(binding['schema'] == 'lord_r41_greeting_cloth_binding/1'
              and binding['model_source_sha256'] == MODEL_SOURCE_SHA,
              'Current approved dd831 appearance lineage required')
    raw = a.build.resolve().parent/'native_samples.npz'
    c.require(c.sha(raw) == build['raw_sha256'], 'Fresh raw samples changed')
    phase_paths = [Path(path) for path in solve['prepared_sha256'] if Path(path).name == 'ACTOR_PHASES.json']
    c.require(len(phase_paths) == 1, 'One actual prepared source phase authority required')
    phases = phase_paths[0]
    prior = c.read(BASE/'FREEZE.json')
    c.require(c.sha(BASE/'SPEC.json') == prior['spec_sha256'], 'Approved R40 camera/settings baseline changed')
    spec0 = c.read(BASE/'SPEC.json')
    c.require(spec0['views'] == c.DEFAULT_VIEWS and spec0['target'] == [0,-.04,1.02]
              and spec0['ortho_scale'] == 2.8 and spec0['dimensions'] == [480,576]
              and spec0['samples'] == 32 and spec0['render_engine'] == 'BLENDER_EEVEE_NEXT',
              'Exact approved full-body camera/lighting contract required')
    extra = [OLD/name for name in ('common_eevee.py','render_eevee.py','run_rest.py','package_eevee.py')]
    extra += [PIPE/'native_common.py', MONITOR, RESET, UNIT.parent/'arm_reset_r26/guard.py',
              UNIT.parent/'carry_skirt_r28/clavicle_guard.py',
              UNIT/'signature_memory/rest_render_compare_v2/compare_render.py',
              UNIT.parent/'skirt_restore_r29/model_signature.py', Path(prior['launch_gate']), Path(prior['affinity_source']),
              c.CONFIG, c.SETUP_SOURCE, UNIT/'media/pixel_guard.py', UNIT/'media/common.py',
              UNIT/'media/review_reel_v1/timing_fix_v3/build.py']
    for filename in CODE:
        path = OWN/filename; ast.parse(path.read_text(encoding='utf-8')); extra.append(path)
    c.require(c.sha(MONITOR) == MONITOR_SHA, 'Tested monitor changed')
    c.require(c.sha(c.CONFIG) == c.CONFIG_SHA and c.sha(c.SETUP_SOURCE) == c.SETUP_SHA,
              'Original production camera/light setup changed')
    for path in extra:
        digest = c.sha(path)
        expected = prior['recipes'].get(str(path),prior['input_hashes'].get(str(path)))
        if expected is not None:
            c.require(digest == expected, 'Original accepted media helper changed')
        bound[str(path)] = digest
    for domain in ('dependencies','prepared_sha256'):
        for path, digest in solve[domain].items():
            c.require(c.sha(path) == digest, 'Frozen native/prepared dependency changed'); bound[path] = digest
    for path,digest in actor['authorities'].items():
        c.require(solve['dependencies'].get(path) == digest and c.sha(path) == digest,
                  'Actual saved actor dependency must be bound by native solve'); bound[path] = digest
    for path, digest in audit['phase_receipts_sha256'].items():
        c.require(c.sha(path) == digest, 'Actual saved audit phase changed'); bound[path] = digest
    for name, field in [('ACTUAL_HALF_REPLAY.json','half_replay_receipt_sha256'),('CAPTURED_STATIC.json','captured_static_receipt_sha256')]:
        path = a.audit.resolve().parent/name; c.require(c.sha(path) == audit[field], 'Audit-declared half/static receipt changed')
        bound[str(path)] = audit[field]
    for name, field in [('SETUP.json','setup_sha256'),('SIMULATED_ACTOR_PHASES.json','simulated_actor_sha256')]:
        path = a.build.resolve().parent/name; c.require(c.sha(path) == build[field], 'Native-declared setup/body receipt changed')
        bound[str(path)] = build[field]
    # Keep image dependencies needed by the original appearance, never stale inspection pose approvals.
    assets = {path:digest for path,digest in spec0['check_authorities'].items()
              if Path(path).suffix.lower() in ('.png','.jpg','.jpeg','.tga','.dds')}
    for path, digest in assets.items(): c.require(c.sha(path) == digest, 'Original appearance texture changed')
    ROOT.mkdir(parents=True,exist_ok=True)
    c.require(shutil.disk_usage(ROOT).free > 2_000_000_000, 'At least2GB private work disk required')
    ready = []
    for view in c.DEFAULT_VIEWS:
        spec = copy.deepcopy(spec0)
        for old in ('actor_result_authority',): spec.pop(old,None)
        spec.update(id='caped_greeting_eevee32', source_action=action, purpose='complete_source_action',
            source_action_range=[action['frame_start'],action['frame_end']], source_scene_fps=action['fps'],
            source_duration_seconds=(action['frame_end']-action['frame_start'])/action['fps'],
            looping=False, frames=rows, duration_seconds=len(rows)/30, review_endpoint_hold_seconds=1,
            endpoint_quantization_seconds=(len(rows)-30)/30-(action['frame_end']-action['frame_start'])/action['fps'],
            unique_source_phases=len(set(row['scene_frame'] for row in rows)),
            scene={'path':build['candidate'],'sha256':build['candidate_sha256']}, capture_view=view,
            expected_action=body_action, expected_actions=expected_actions, expected_action_slots=expected_slots,
            expected_visible_meshes=42,
            greeting_actor_authority=str(a.actor_proof.resolve()), actor_phases_authority=str(phases), reset_authority=str(RESET),
            cape_object='Lord_R39_Native_Cape_'+action['action_id'], cape_status='new_action_native_replay',
            cape_raw_path=str(raw), cape_build_authority=str(a.build.resolve()), cape_audit_authority=str(a.audit.resolve()),
            cape_authorities={str(raw):build['raw_sha256'],**bound}, actor_authorities=dict(bound),
            timing_authorities={str(a.actor_proof.resolve()):a.actor_proof_sha256,str(a.solve_freeze.resolve()):a.solve_freeze_sha256},
            check_authorities={**assets,**{str(q):c.sha(q) for q in extra}})
        spec['limitations'] = [
            'Actual fresh quiet-standing Blender cloth replay on the current model/greeting; media does not simulate or save.',
            'Approved R40 EEVEE32 cameras/lights/team tints, original materials; no postgrading or model rescale.',
            'All42 visible mesh object IDs (including inherited empty donor placeholders) and full nonempty geometry stay in frame; complete manifest action at30Hz followed by30 actual endpoint hold frames.',
            'For an odd60Hz source-frame span, the endpoint first appears at the next30Hz output sample (up to1/60s quantization); source samples are never retimed. The expected0..282 span has zero quantization.',
            'Every captured body/all4rig pose must match clothprepared source signatures; supporting right-mace mount and original fists/native guards retained. Both hands retain the approved paired carry.',
            'Full saved native replay/integer fullshell body+self audit separately bound. Continuous/half-body/coplanar/containment, cloth naturalness, five native game greeting orders, sprite/export and author acceptance remain pending.',
            'Three sequential root-granted jobs:600second child cap,2CPU/BelowNormal,5.5GiB15second entry and2GiB live reserve unchanged.']
        c.validate_spec(spec); actor_result(spec); source_authorities(spec)
        bank = ROOT/('caped_greeting_'+view+'_'+a.bank_label)
        c.require(not bank.exists(), 'Previous native/media bank immutable')
        bank.mkdir(); c.write_new(bank/'SPEC.json',spec)
        freeze = dict(schema='lord_r39_eevee_motion_freeze/1', spec_sha256=c.sha(bank/'SPEC.json'),
            recipes={str(path):c.sha(path) for path in extra}, binaries=prior['binaries'], input_hashes=c.input_hashes(spec),
            unique_phases=c.unique_phases(spec), output_frames=len(rows), native_capture_view=view,
            owned_monitor=str(MONITOR), launch_gate=prior['launch_gate'], affinity_source=prior['affinity_source'],
            native_saves=0, native_solves=0, export_allowed=False, resource_policy=prior['resource_policy'],
            estimated_new_media_bytes_per_view=90_000_000, native_monitor_terminal_grace_source_sha256=MONITOR_SHA)
        c.write_new(bank/'FREEZE.json',freeze); c.verify_bank(bank.name)
        ready.append(dict(bank=bank.name,freeze_sha256=c.sha(bank/'FREEZE.json'),
                          images=len(c.unique_phases(spec)),output_frames=len(rows),view=view))
    c.write_new(ROOT/('PREPARED_'+a.bank_label+'.json'),dict(
        status='FROZEN ACTUAL AUDITED CAPED GREETING; ROOT NATIVE GRANT REQUIRED',
        banks=ready,source_sha256=build['candidate_sha256'],native_launches=0))
    print(json.dumps(ready,indent=2))


if __name__ == '__main__': main()
