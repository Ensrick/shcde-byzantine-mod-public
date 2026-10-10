"""Collect rejected input studies and frozen failed-script/log evidence."""
from pathlib import Path
import hashlib,json
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
cases={}
for case in ['helmet_core_v1','rear_collar_bind_v1','rear_collar_bind_v2']:
    folder=root/case; files=[p for p in folder.iterdir() if p.is_file()]
    cases[case]=dict(artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},physics=False)
    if (folder/'preflight.json').exists():
        receipt=json.loads((folder/'preflight.json').read_text());assert not receipt['pass_input']
        cases[case]['state']='REJECTED_INPUT'
    else:cases[case]['state']='CHECKER_ERROR_BEFORE_VERDICT'
logs=here.parents[3]/'art/varangian/_scratch/logs'
tags=['lord_death_r14_helmet_cloud_v1','lord_death_r14_helmet_preflight_v1','lord_death_r14_rear_binding_preflight_v1','lord_death_r14_rear_binding_preflight_v2','lord_death_r14_spring_contact_v1']
record=dict(cases=cases,logs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for tag in tags for suffix in ['.log','.err'] if (p:=logs/(tag+suffix)).exists()},
 finding='Filled helmet violates921 attachment samples; rear collar neck/chest bindings both cross actual body/gear. Neither is used. Empty evaluated triangle sets caused V1 checker error; V2 tests all nonempty surfaces and rejects actual unsafe trajectories.',
 scope='Private read-only input/contact evidence, not a full action or approved repair. All prior scripts retained.')
(here/'REJECTED_INPUT_STUDIES_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Rejected input studies preserved; none launched in physics.')
