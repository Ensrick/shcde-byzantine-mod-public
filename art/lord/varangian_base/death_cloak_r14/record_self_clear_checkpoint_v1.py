"""Freeze failed/stopped tests and verified replacement input, without promotion."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
stop=load(root/'feasible_contact48_v1/stopped_warmup_evidence_v3/stop_receipt.json')
assert stop['state']=='STOPPED_INCOMPLETE' and stop['frame']==60 and stop['rawContacts']==1645
assert all(row['sourceStableDuringCopy'] for row in stop['evidence'])
assert not(root/'feasible_contact48_v1/Lord_Death_Unified_R14.blend').exists()
failed=root/'self_clear_rest_v1';assert failed.is_dir() and not(failed/'Lord_Death_Unified_NATIVE_SETUP.blend').exists()
fit=load(root/'rest_self_fit_v1/rest_self_fit.json');assert fit['pass_input'] and fit['initial_pairs']==9 and not fit['remaining_pairs'] and not fit['shell_contacts']
case=root/'self_clear_rest_v2';start=load(case/'initial_self_clear_input.json');setup=load(case/'self_clear_setup_audit.json')
repeat=load(root/'self_clear_reopened_start_v1/rest_self_contact.json');protected=load(case/'protected_sources_recheck.json')
assert start['pass_initial_input'] and setup['pass_setup'] and repeat['pass_raw_self_intersections'] and protected['all_unchanged']
assert sha(case/'Lord_Death_Unified_NATIVE_SETUP.blend')==setup['setup_sha256']==repeat['source_sha256']
record=dict(state='CHECKPOINT_ONLY',authorApproved=False,exported=False,installed=False,
    stopped_trial=dict(directory='feasible_contact48_v1',frame=60,raw_contacts=1645,stop_receipt_sha256=sha(root/'feasible_contact48_v1/stopped_warmup_evidence_v3/stop_receipt.json'),log_snapshots=stop['evidence'],complete_action=False),
    failed_input=dict(directory='self_clear_rest_v1',native_builder_sha256=sha(here/'native_self_clear_rest_v1.py'),reason='Bitwise rest assertion failed before physics. Fitted evaluated supports differ slightly from stored rest. V2 applies only measured free delta, preserving stored supports exactly.'),
    source_rest_defect=dict(directory='initial_self_contact_v1',nonadjacent_crossings=9,receipt_sha256=sha(root/'initial_self_contact_v1/rest_self_contact.json')),
    replacement_input=dict(directory='self_clear_rest_v2',setup=setup,rebuilt=start,reopened_self_contact=repeat,protected_sources=protected,simulation_complete=False,visual_action_review_complete=False),
    fit_receipt_sha256=sha(root/'rest_self_fit_v1/rest_self_fit.json'),fit_maximum_displacement_m=fit['maximum_free_displacement_m'],
    recipes={name:sha(here/name) for name in ['native_self_clear_rest_v1.py','native_self_clear_rest_v2.py','run_self_clear_rest_v1.ps1','run_self_clear_rest_v2.ps1','audit_self_clear_setup_v1.py','fit_self_clear_rest_v1.py','audit_rest_self_contact_v1.py']},
    scope='Initial input regression9->0; actual2mm shell/body/gear/proxy clear;43 targets/controller/lower cape exact; actual settings unchanged. Full native death/corpse hold and saved/visual author review required. No game or desktop.')
dest=here/'SELF_CLEAR_INPUT_CHECKPOINT_V1.json';assert not dest.exists()
dest.write_text(json.dumps(record,indent=2)+'\n');print('Replacement initial input and failed/stopped evidence frozen.')
