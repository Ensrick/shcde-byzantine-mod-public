"""Narrow transaction/receipt negatives and unchanged-production-path proofs.

Controlled fixtures do not certify native geometry, a saved scene, or OS ownership.
"""
from pathlib import Path
from types import SimpleNamespace as NS
import ast,copy,hashlib,json,sys
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
import pending_contract_v22 as contract
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def functions(path):return {node.name:ast.dump(node,include_attributes=False) for node in ast.parse(path.read_text()).body if isinstance(node,ast.FunctionDef)}
def main():
    out=WORK/'pending_regression_v22_r2';out.mkdir(exist_ok=False)
    original=OWN/'resume_overhead_preview_v21.py';new=OWN/'stage_overhead_pending_v22.py'
    assert sha(original)=='30aa7ceacb9783079b3d87bc073a2b3e5c25b5e28a6ebee92cd49adbb0b14d96'
    assert sha(OWN/'dispatch_overhead_resume_v21_popen_r3.py')=='fc28a9168a83ceac6a9864d7fa6db663adbd63bed04e1a10f9070b39b3654bb9'
    old_text=original.read_text();new_text=new.read_text()
    for start,end in (("    def actual_phase(","    try:\n        stored="),
        ("        for i,row in enumerate(plan['rows']):","        # Preserve an explicitly untrusted transaction stage"),
        ("        # Reevaluate keyed native action at every181 phase before saving.","        (out/'KEYED_ACTUAL_READBACK.json')")):
        old_end="        # Reevaluate keyed native action at every181 phase before saving." if 'for i,row' in start else end
        assert old_text[old_text.index(start):old_text.index(old_end)]==new_text[new_text.index(start):new_text.index(end)]
    old=functions(original);fresh=functions(new)
    assert all(old[name]==fresh[name] for name in old if name!='main')
    old_dispatch=functions(OWN/'dispatch_overhead_resume_v21_popen_r3.py');new_dispatch=functions(OWN/'dispatch_overhead_pending_v22_popen.py')
    for name in ('command','stable_gate','resource_clean'):assert old_dispatch[name]==new_dispatch[name]
    assert "(out/'RESULT.json')" not in new_text and new_text.index('pending=publish(')<new_text.index('prekey_count=len(rows);violations.clear()')
    assert new_text.index('capture_source(out,')<new_text.index('body.animation_data.action=')
    # Test the actual atomic writer without importing bpy/native runtime.
    module=ast.parse((OWN/'pending_stage_v22.py').read_text())
    nodes=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ('atomic','serial','action_context')]
    import os
    scope={'json':json,'os':os};exec(compile(ast.Module(body=nodes,type_ignores=[]),'actual_pending_functions','exec'),scope)
    atomic_path=out/'atomic.json';scope['atomic'](atomic_path,{'one':1})
    assert json.loads(atomic_path.read_text())=={'one':1} and not atomic_path.with_name('atomic.json.pending').exists()
    assert scope['action_context'](NS(animation_data=None),True)==dict(animation_data_present=False,action=None,action_slot=None,nla=[])
    try:scope['action_context'](NS(animation_data=None))
    except AssertionError:pass
    else:raise AssertionError('Missing active action accepted')
    fixture=out/'CONTROLLED_NOT_NATIVE';fixture.mkdir()
    candidate=fixture/'Lord_R39_Overhead_PENDING_AUDIT.blend';candidate.write_bytes(b'CONTROLLED NOT NATIVE BLEND')
    source_sha='1'*64;plan_sha='2'*64;recipe_sha='3'*64;freeze_sha='4'*64
    controls=[dict(path='pose.bones["fixture_'+str(i)+'"].rotation_euler',index=0) for i in range(12)]
    source=dict(source_sha256=source_sha,frame=240,original_actions=['old_'+str(i) for i in range(188)],
        object_animation_context={contract.ARMS:dict(action=None),contract.MACE:dict(action=None)},
        object_bindings={},allrig_constraint_seals={},allrig_rest_seals={},allrig_pose_modes_locks={})
    for name in contract.REQUIRED_REFS:write(fixture/name,{'controlled_fixture_only':True})
    write(fixture/'ORIGINAL_SOURCE_CONTEXT_V22.json',source)
    write(fixture/'PENDING_FRAME0_PROOF.json',dict(source_sha256=source_sha,plan_sha256=plan_sha,
        row=dict(frame=240,source_phase=0,keyed_actual_geometry_identity='controlled fixture only'),matrices=dict(frame=240,source_phase=0)))
    coverage={contract.BODY:dict(channels=3,source_channels=3,source_curve_signature_sha256='5'*64,actual_curve_signature_sha256='6'*64)}
    for name,channels in ((contract.ARMS,controls),(contract.MACE,[dict(path='location',index=i) for i in range(3)])):
        coverage[name]=dict(channels=len(channels),keys_per_channel=181,entries=[dict(**entry,keys=181,first=240,last=420,interpolation='LINEAR') for entry in channels])
    refs={name:dict(path=str(fixture/name),sha256=sha(fixture/name)) for name in contract.REQUIRED_REFS}
    value=dict(schema='lord_overhead_pending_stage/1',status=contract.STATUS,review_eligible=False,promotion_eligible=False,
        saved_reopen_complete181=False,movie_ready=False,source_sha256=source_sha,plan_sha256=plan_sha,recipe_sha256=recipe_sha,
        native_freeze_sha256=freeze_sha,candidate=str(candidate),candidate_sha256=sha(candidate),complete_keys=True,
        authoritative_prekey_samples=181,saved_frame=240,range=[240,420],fps=60,fps_base=1,
        original_action_count=188,current_action_count=191,original_actions_preserved=True,declared_actions=contract.DECLARED,
        active_context={name:dict(animation_data_present=True,action=action,action_slot='fixture_slot') for name,action in contract.DECLARED.items()},
        source_body_action_slot='fixture_slot',key_coverage=coverage,native_control_channels=controls,refs=refs,
        original_source_context=str(fixture/'ORIGINAL_SOURCE_CONTEXT_V22.json'),original_source_context_sha256=refs['ORIGINAL_SOURCE_CONTEXT_V22.json']['sha256'])
    def check():return contract.validate_pending(fixture,source_sha,plan_sha,recipe_sha,freeze_sha)
    write(fixture/'PENDING.json',value);accepted=check();assert accepted['review_eligible'] is False and accepted['saved_reopen_complete181'] is False
    negatives=[]
    def reject(name,mutator):
        write(fixture/'PENDING.json',value)
        altered=copy.deepcopy(value);mutator(altered);write(fixture/'PENDING.json',altered)
        try:check()
        except (RuntimeError,KeyError,FileNotFoundError):negatives.append(name)
        else:raise AssertionError('Negative passed '+name)
    for name,mutator in (
        ('wrong source',lambda v:v.update(source_sha256='0'*64)),
        ('wrong plan',lambda v:v.update(plan_sha256='0'*64)),
        ('wrong producer',lambda v:v.update(recipe_sha256='0'*64)),
        ('wrong freeze',lambda v:v.update(native_freeze_sha256='0'*64)),
        ('incomplete keys',lambda v:v.update(complete_keys=False)),
        ('incomplete channel181',lambda v:v['key_coverage'][contract.ARMS]['entries'][0].update(keys=180)),
        ('changed staged scene hash',lambda v:v.update(candidate_sha256='0'*64)),
        ('missing current active slot',lambda v:v['active_context'][contract.ARMS].update(action_slot=None)),
        ('unverified actor called REVIEW',lambda v:v.update(status='UNACCEPTED REVIEW READY')),
        ('false saved181 audit',lambda v:v.update(saved_reopen_complete181=True)),
        ('false review eligibility',lambda v:v.update(review_eligible=True)),
        ('false movie eligibility',lambda v:v.update(movie_ready=True)),
        ('changed source evidence',lambda v:v['refs']['ORIGINAL_SOURCE_CONTEXT_V22.json'].update(sha256='0'*64))):reject(name,mutator)
    write(fixture/'PENDING.json',value)
    saved=(fixture/'PENDING.json').read_bytes();(fixture/'PENDING.json').unlink()
    try:check()
    except FileNotFoundError:negatives.append('missing atomic pending receipt')
    else:raise AssertionError('Missing pending receipt accepted')
    (fixture/'PENDING.json').write_bytes(saved);write(fixture/'RESULT.json',{'status':'REVIEW'})
    try:check()
    except RuntimeError:negatives.append('forbidden REVIEW/RESULT')
    else:raise AssertionError('REVIEW result accepted')
    report=dict(status='PASS controlled pending transaction/path regression only; no native launch or scene audit',
        original_V21_sha256=sha(original),original_R3_sha256=sha(OWN/'dispatch_overhead_resume_v21_popen_r3.py'),
        frozen_original_hard_paths_unchanged=['Entire actual_phase','Entire key insertion/static preservation/entry recovery block','Original complete181 post-key loop/hard-critical refusal','command/stable_gate/resource_clean'],
        pending_only_positive=accepted,negative_cases=negatives,
        inputs={str(OWN/name):sha(OWN/name) for name in ('pending_stage_v22.py','pending_contract_v22.py','stage_overhead_pending_v22.py','dispatch_overhead_pending_v22_popen.py')})
    write(out/'RESULT.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
