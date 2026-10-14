"""Finished-source checkpoint with sanitized evidence and actual byte hashes."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
references={
    'E18_gate':Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_v2_run1/GATE.json'),
    'E22_completion':Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_v2_run2/COMPLETE.json'),
    'E22_failure':Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_native_v2_run2/FAILURE.json'),
    'E22_native_log':Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_v2_run2/blender.log'),
}
receipt=json.loads(references['E22_completion'].read_text())
failure=json.loads(references['E22_failure'].read_text())
gate=json.loads(references['E18_gate'].read_text())
assert receipt['exit_code']==1 and receipt['pid']==15292 and receipt['frozen_inputs_unchanged']
summary=dict(status='FAILED diagnostic only; no completed greeting or saved candidate',
             stage='E22 frozen observer V2',pid=15292,exit_code=1,elapsed_seconds=receipt['elapsed_seconds'],
             stop_phase=24,stop_bone='Lord_R26_L_Shoulder',step_degrees=3.0527304245355733,quality_gate_degrees=3,
             failure_class='Temporal-quality gate before full geometry write',
             input_source_unchanged=True,all_frozen_inputs_unchanged=True,
             actual_original_source_face_verification_reached=True,complete_geometry_written=False,candidate_saved=False,
             prior_E18=dict(status='Refused before native child',available_bytes=gate['samples'][-1]['available']),
             preserved_actual_evidence={label:dict(reference=str(p),sha256=sha(p),bytes=p.stat().st_size)
                                        for label,p in references.items()},
             sanitization='Raw stdout/stderr, command execution records and native logs remain local/ignored. This summary carries typed facts and exact actual-evidence hashes only.')
summary_path=OWN/'evidence'/'E22_SANITIZED_SUMMARY.json'
with summary_path.open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
exclude={'CHECKPOINT_MANIFEST.json','CHECKPOINT_MANIFEST_V2.json','make_checkpoint_manifest.py',
         'E22_NATIVE_LOG.txt','E22_COMPLETE.json','E22_NATIVE_FAILURE.json','E18_GATE_REFUSAL.json',
         'NATIVE_TIMING_failed_empty.txt'}
paths=[p for p in sorted(OWN.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
       and p.name not in exclude and (p.suffix in ('.py','.json','.md') or p.name=='.gitignore')]
for p in paths:
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf-8'))
    elif p.suffix=='.json':json.loads(p.read_text(encoding='utf-8'))
rows=[dict(path=p.relative_to(REPO).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in paths]
manifest=dict(status='FINISHED SANITIZED SOURCE CHECKPOINT ONLY; greeting incomplete and unsaved',
              owner='lord_greeting_r39',scope='Exact listed finished owned source, timing and immutable diagnostic history, sanitized receipt, local-evidence ignore rules',
              files=rows,files_total_bytes=sum(r['bytes'] for r in rows),
              E22_sanitized_receipt=summary_path.relative_to(REPO).as_posix(),
              next_diagnostic=dict(recipe='art/lord/varangian_base/remaining_actions_r39/greeting/observe_contacts_v5.py',
                                   freeze='art/lord/varangian_base/remaining_actions_r39/greeting/OBSERVER_V5_FREEZE.json',
                                   freeze_sha256=sha(OWN/'OBSERVER_V5_FREEZE.json'),stage='Frozen/unlaunched RED full observability diagnostic, no action curves/save'),
              exclusions=['Raw stdout/stderr/native logs and copied raw execution receipts (local/ignored)','Old unfiltered manifest/generator (local/ignored)','Empty failed tool stdout (local/ignored)','All bytecode','All large native arrays/models/videos','All other owners/staged changes','Active/future global fitter (not created)'],
              facts='E22 failed at phase24; no complete geometry/candidate/author acceptance or game-ready claim. Manifest itself tracked separately by published SHA.')
path=OWN/'CHECKPOINT_MANIFEST_V2.json'
with path.open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
print(json.dumps(dict(manifest=path.relative_to(REPO).as_posix(),manifest_sha256=sha(path),files=len(rows),bytes=manifest['files_total_bytes'])),flush=True)
