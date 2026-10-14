"""R39 overhead audit completion and retained-owner restart contracts. No native API."""
import hashlib
import json
import math
from pathlib import Path
import common_eevee as c
import phase_receipts as pr

STATUS='COMPLETE REOPENED181 EXACT CURRENT OVERHEAD DOMAIN; ORIGINAL RED RETAINED'
DECLARED={'Lord_R39_Overhead_UNACCEPTED_Body_60Hz',
          'Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz',
          'Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz'}


def tag(grant):
    c.require(isinstance(grant,str) and grant.strip(),'Explicit root grant required')
    return hashlib.sha256(grant.encode()).hexdigest()[:16]


def clean_resource(record):
    c.require(record['exit_code']==0,'Actual retained owned child did not exit zero')
    c.require(not any(record.get(k) for k in ('termination','monitor_failure','exception_cleanup_owned_child_stopped')),
              'Recorded stop/failure cannot qualify saved observations')
    minimum=record['minimum_available_ram_gib_observed']
    c.require(record['memory_samples']>0 and isinstance(minimum,(int,float)) and not isinstance(minimum,bool) and
              math.isfinite(minimum) and minimum>=2,'Finite actual live reserve observations required')


def prior_owned_closure(lock,completed,started,freeze_sha,candidate_sha):
    """Receipts of the prior retained child only; never reacquire an observed PID."""
    c.require(completed['native_launches']==started['native_launches']==1 and
              type(completed.get('exit_code')) is int,'Prior original retained child closure is unproved')
    c.require(completed['handle_authority']==started['handle_authority']==
              'Original subprocess.Popen._handle from this CreateProcess launch; no PID reacquisition',
              'Prior ownership authority differs')
    c.require(completed['owned_pid']==started['owned_pid']==lock['pid'] and
              completed['actual_native_identity']==started['actual_native_identity'] and
              completed['actual_native_identity']['pid']==lock['pid'],'Prior owned lock/child identity differs')
    c.require(completed['freeze_sha256']==started['freeze_sha256']==freeze_sha and
              completed['source_sha256']==started['source_sha256']==candidate_sha and
              lock['freeze_sha256']==freeze_sha and lock['candidate_sha256']==candidate_sha and
              completed['resource_grant']==started['resource_grant']==lock['resource_grant'],
              'Prior closed child is not this exact audit binding')
    c.require(completed['caller_exit_code'] in (0,1) and completed['status'] in
              ('REFUSED/INCOMPLETE','PASS COMPLETE REOPENED181; ORIGINAL QUALITY RED RETAINED'),
              'Prior durable final caller outcome missing')
    return True


def completed(bank,spec,freeze_sha,grant):
    run=tag(grant);entry_path=bank/('AUDIT_ENTRY.'+run+'.json');done_path=bank/('AUDIT_ONLY.'+run+'.json')
    entry=c.read(entry_path);done=c.read(done_path)
    c.require(not (bank/'AUDIT_LOCK.json').exists(),'Current native audit lock remains')
    c.require(not (bank/('AUDIT_REFUSAL.'+run+'.json')).exists(),'This native audit recorded refusal')
    for value in (entry,done):
        c.require(value['freeze_sha256']==freeze_sha and value['resource_grant']==grant and
                  value['candidate_sha256']==spec['scene']['sha256'],'Audit entry/completion identity differs')
    c.require(Path(entry['opened_file']).resolve()==Path(spec['scene']['path']).resolve() and
              entry['native_saves']==entry['native_solves']==0,'Actual entry file/save/solve identity differs')
    c.require(done['native_entry_sha256']==c.sha(entry_path) and done['spec_sha256']==c.sha(bank/'SPEC.json'),
              'Immutable audit entry/spec snapshot changed')
    path=Path(done['completion_receipt'])
    c.require(path.resolve()==bank.resolve()/('SAVED_AUDIT.'+run+'.json') and c.sha(path)==done['completion_sha256'],
              'Actual grant-bound completed audit receipt differs')
    value=c.read(path)
    c.require(value['status']==STATUS and value['source_sha256']==spec['protected_source_sha256'] and
              value['candidate_sha256']==spec['scene']['sha256'] and value['freeze_sha256']==freeze_sha and
              value['resource_grant']==grant,'Full saved181 source/candidate/validator/grant differs')
    c.require(value['samples']==value['exact_geometry_pose_samples']==181 and value['canonical_original_actions']==188 and
              value['native_saves']==value['native_solves']==0,'Full native proof counts differ')
    folder=bank/'saved_audit';model=c.read(folder/'MODEL_PROOF.json');expected=c.read(folder/'EXPECTED181.json')
    binding=value['phase_binding']
    c.require(c.sha(folder/'MODEL_PROOF.json')==value['model_proof_sha256']==binding['model_proof_sha256'] and
              c.sha(folder/'EXPECTED181.json')==value['expected181_sha256']==binding['expected181_sha256'],
              'Immutable model/source phase authority changed')
    c.require(binding['source_sha256']==spec['protected_source_sha256'] and binding['candidate_sha256']==spec['scene']['sha256'] and
              binding['freeze_sha256']==freeze_sha and binding['validator_sha256']==c.sha(Path(__file__).parent/'audit_saved.py') and
              len(binding['physical38'])==len(set(binding['physical38']))==38,'Actual validator/38-surface binding differs')
    c.require(binding['input_digest']==hashlib.sha256(json.dumps(c.input_hashes(spec),sort_keys=True,default=str).encode()).hexdigest(),
              'Source/candidate input authority map differs')
    c.require(len(model['original188_actions'])==188 and len(model['current191_actions'])==191 and
              all(model['current191_actions'].get(k)==v for k,v in model['original188_actions'].items()) and
              set(model['current191_actions'])-set(model['original188_actions'])==DECLARED,
              'Full original188/current191 action proof missing')
    actual=pr.complete_domain(folder,binding,expected['rows'])
    fingerprints=[{'frame':row['frame'],'actor_and_rig_fingerprint':row['actor_and_rig_fingerprint']} for row in actual]
    c.require(value['phase_fingerprints']==fingerprints and value['phases_sha256']==c.sha(bank/'SAVED_PHASES.jsonl'),
              'Full actual saved phase fingerprints/summary changed')
    summary=[json.loads(line) for line in (bank/'SAVED_PHASES.jsonl').read_text(encoding='utf-8').splitlines()]
    c.require(summary==[dict(frame=row['frame'],valid_receipt_sha256=c.sha(folder/'valid'/f"{row['frame']}.json"),
                  actor_and_rig_fingerprint=row['actor_and_rig_fingerprint']) for row in actual],
              'Exact ordered181 summary/valid receipts differ')
    c.require(done['source_context_exact'] is True and done['native_saves']==done['native_solves']==0,
              'Source context/save/solve proof missing')
    return dict(saved181=True,review_movie_eligible=True,author_approved=False,export_allowed=False,
                candidate_sha256=spec['scene']['sha256'],source_sha256=spec['protected_source_sha256'],
                freeze_sha256=freeze_sha,audit_receipt=str(path),audit_receipt_sha256=c.sha(path),
                native_entry_sha256=c.sha(entry_path),valid_observations=181,physical_surfaces=38,
                limitations='Sampled181 saved equivalence only; original quality RED/cloth/author/native export mapping remain unresolved.')
