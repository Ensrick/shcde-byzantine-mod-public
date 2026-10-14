"""Certify disjoint completed witness coverage, never claim floor clearance."""
from pathlib import Path
import json,hashlib,numpy as np
OWN=Path(__file__).resolve().parent;WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
contract=load(OWN/'CURRENT_FLOOR_TAIL_V4_RANGE.json');freeze=load(OWN/'CURRENT_FLOOR_TAIL_V4_FREEZE.json')
for p,h in freeze['dependencies'].items():assert sha(p)==h,('Frozen source/input drift',p)
prefix_path=Path(contract['prefix_phases']);tail=WORK/'current_floor_tail_v4_run1'
assert sha(prefix_path)==contract['prefix_phases_sha256']
tail_result=load(tail/'RESULT.json');runner=load(WORK/'current_floor_tail_v4_run1.json')
assert runner['status']=='COMPLETE' and runner['exit_code']==0
assert tail_result['phase_count']==235 and tail_result['native_start']==207 and tail_result['native_end']==324
assert tail_result['source_sha256']==contract['actor_sha256'] and tail_result['plan_sha256']==contract['plan_sha256'] and tail_result['death_source_sha256']==contract['death_source_sha256']
assert sha(tail/'PHASES.jsonl')==tail_result['phase_receipt_sha256']
assert sha(tail/'HOLDS.json')==tail_result['terminal_holds_sha256']
read_rows=lambda p:[json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]
prefix=read_rows(prefix_path);remaining=read_rows(tail/'PHASES.jsonl');rows=prefix+remaining
assert len(prefix)==414 and len(remaining)==235 and len(rows)==649
assert np.array_equal([r['native_frame'] for r in rows],np.arange(0,324.01,.5)),'Complete649 exact-once coverage missing'
assert not set(r['native_frame'] for r in prefix)&set(r['native_frame'] for r in remaining)
assert all(r['source_guard'] and r['clavicle_guard'] and r['original_fists'] for r in rows)
clock_prefix=load(prefix_path.parent/'CLOCK.json');clock_tail=load(tail/'CLOCK.json')
for key in ('source_capture_sha256','retimed_capture_sha256','curves','keys','native_sample_count','maximum_curve_value_error'):
    assert clock_prefix[key]==clock_tail[key],('Source clock changes between witness chunks',key)
assert clock_tail['native_sample_count']==649 and clock_tail['maximum_curve_value_error']==0
names={o['name'] for o in rows[0]['objects']};worst={};final={};empty={}
for r in rows:
    assert {o['name'] for o in r['objects']}==names,'Actual physical/preservation object set changes'
    for o in r['objects']:
        if 'status' in o:empty[o['name']]=o;continue
        if o['name'] not in worst or o['below_ground_mm']>worst[o['name']]['below_ground_mm']:worst[o['name']]=dict(o,native_frame=r['native_frame'],source_phase=r['source_phase'])
        if r['native_frame']==324:final[o['name']]=o
assert set(empty)=={'Male_Peasant_Feet','Varangian_Armour_Torso'},'Unexpected source/candidate physical geometry disappearance'
assert all(not o['source_capture_was_nonempty'] for o in empty.values())
assert all((r['source_body_error'] is not None and r['source_body_error']<2e-5) for r in rows if r['native_frame']%1==0)
result=dict(status='UNACCEPTED complete native equipped death-floor witness; source/body/anatomy pass but floor failures remain',coverage_exact_once=True,phase_count=649,native_clock=[0,324,60],duration_seconds=5.4,prefix_sha256=sha(prefix_path),tail_sha256=sha(tail/'PHASES.jsonl'),tail_result_sha256=sha(tail/'RESULT.json'),tail_runner_sha256=sha(WORK/'current_floor_tail_v4_run1.json'),source_clock_sha256=sha(tail/'CLOCK.json'),terminal_holds_sha256=sha(tail/'HOLDS.json'),all_raw_arm_fist_clavicle_guards=True,source_body_exact325_max_error=max(r['source_body_error'] or 0 for r in rows),original_empty_cutouts_preservation_only=list(empty),worst_per_object=worst,final_per_object=final,limitations='No model/action save or canonical188-action certificate. This certifies completed observations, not geometry/contact/visual/cloth approval. Corrected action still requires full native and author preview.')
out=WORK/'current_floor_complete_v4';out.mkdir(exist_ok=False)
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'path':str(out/'RESULT.json'),'sha256':sha(out/'RESULT.json'),'phase_count':649,'max_source_error':result['source_body_exact325_max_error']}))
