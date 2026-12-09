"""Pure proposed diagnostic receiver/argv checks; no native or asset reads."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import types
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    proposal=load(HERE/'propose_cpu_diagnostic_render_role.py','r43_diag_proposal')
    old,text,worker_sha,changed,source=proposal.proposal()
    e=types.ModuleType('r43_diagnostic_receiver');e.__file__=str(source.TARGET)
    exec(compile(text,str(source.TARGET),'exec'),e.__dict__)
    private=(e.REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    audit_path=private/'controlled_RESULTS.json';plan_path=private/'controlled_PLAN.json'
    scene=Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_tailored2/Lord_R39_greeting_cape_r43_tailored2_Cape.blend')
    value=dict(schema=e.DIAGNOSTIC_RENDER_SCHEMA,python_path='C:/bound/python.exe',blender_path='C:/bound/blender.exe',
        scene_path=str(scene),scene_sha256='8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779',
        plan_path=str(plan_path),plan_sha256='a'*64,audit_receipt_path=str(audit_path),audit_receipt_sha256=proposal.AUDIT_SHA,
        render_grant='R43_CPU_RENDER_DIAGNOSTIC_20261208_1',work_seconds=1200,output_budget_bytes=805306368)
    audit=dict(status=proposal.AUDIT_STATUS,candidate_sha256=value['scene_sha256'],actual_saved_integer_contact_frames=433,
        actual_self_frames=433,raw_replay_half_and_integer_samples=865,total_body_crossings=294,total_nonadjacent_self_crossings=1229)
    plan=dict(schema='lord_r43_cpu_cycles_diagnostic_render_plan/1',status='FROZEN_DIAGNOSTIC_CONTACT_REJECT',role='cpu_cycles_diagnostic_bank',
        resource_grant=value['render_grant'],max_work_seconds=1200,outer_wall_seconds=1500,output_budget_bytes=805306368,
        scene=str(scene),scene_sha256=value['scene_sha256'],audit_receipt=str(audit_path),audit_receipt_sha256=proposal.AUDIT_SHA,
        receipt=str(private/'controlled_RENDER.json'),output='C:/CodexArtReviews/lord-greeting-controlled',
        frames=list(range(0,433,2)),views={'front_quarter':[3,-4,.1],'rear_quarter':[-3,4,.1],'right_side':[-4,0,.1]},
        dependencies={'C:/bound/source.py':'b'*64},diagnostic_only=True,author_approved=False,export_allowed=False,install_allowed=False)
    cases=[]
    def check(v=value,p=plan,a=audit,m=None):
        with mock.patch.object(e,'read',side_effect=lambda path:p if Path(path)==plan_path else a):
            e.validate_cpu_diagnostic_render_authority(v,plan['dependencies'] if m is None else m)
    check();cases.append('exact actual REJECT authority/diagnostic flags accepted in controlled receiver')
    negatives=[('audit','status','PASS: actual saved scoped geometry; pixels/author pending'),('audit','total_body_crossings',0),
        ('audit','total_nonadjacent_self_crossings',0),('audit','actual_saved_integer_contact_frames',432),
        ('audit','actual_self_frames',False),('audit','raw_replay_half_and_integer_samples',864),
        ('manifest','audit_receipt_sha256','f'*64),('plan','audit_receipt_sha256','f'*64),
        ('plan','diagnostic_only',False),('plan','author_approved',True),('plan','export_allowed',True),('plan','install_allowed',True),
        ('plan','max_work_seconds',1201),('plan','outer_wall_seconds',1501),('plan','output_budget_bytes',805306369),
        ('plan','resource_grant','R43_CPU_RENDER_20261208_1'),('plan','schema','lord_r43_cpu_cycles_render_plan/2'),
        ('plan','frames',[0]),('plan','output','D:/wrong')]
    for kind,key,change in negatives:
        v,p,a=copy.deepcopy(value),copy.deepcopy(plan),copy.deepcopy(audit)
        {'manifest':v,'plan':p,'audit':a}[kind][key]=change
        try:check(v,p,a)
        except ValueError:cases.append('refused '+kind+'.'+key)
        else:raise AssertionError('Diagnostic corruption admitted: '+kind+'.'+key)
    try:check(m={})
    except ValueError:cases.append('refused omitted dependency')
    else:raise AssertionError('Omitted dependency admitted')
    command=e.build_command(value,private/'controlled_launch','a'*32)
    assert command['exe']==value['blender_path'] and command['arguments']==[
        '--factory-startup','-b',str(scene),'-t','2','--python-exit-code','1','--python',str(e.CPU_DIAGNOSTIC_RENDER),
        '--','--plan',str(plan_path),'--expected-plan-sha256','a'*64,'--resource-grant','R43_CPU_RENDER_DIAGNOSTIC_20261208_1']
    cases.append('exact diagnostic Blender command; no GPU/extra command; grant is not fresh nonce')
    policies=load(HERE.parent/'test_envelope.py','r43_diagnostic_old_policy');policies.e=e
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(policies))
    assert result.wasSuccessful()
    receipt=HERE/'CPU_DIAGNOSTIC_RENDER_SOURCE_REVIEW.json';assert not receipt.exists()
    record=dict(status='SOURCE_CHECKS_PASS; UNAPPLIED_CONTACT_REJECT_DIAGNOSTIC_ONLY',worker_sha256=worker_sha,
        proposed_normalized_parent_sha256=hashlib.sha256(text.encode()).hexdigest(),cases=cases,baseline_policy_tests=result.testsRun,
        actual_audit_sha256=proposal.AUDIT_SHA,existing_inputs_modified=False,native_launches=0,API_calls=0,
        scope='Production-source predicates/argv with controlled static reads; no filesystem/Job/native/render/appearance/author qualification')
    receipt.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(json.dumps(record,indent=2))


if __name__=='__main__':main()
