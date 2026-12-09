"""Controlled source-only policy checks of the unapplied media-role extension."""
import copy
import importlib.util
import json
from pathlib import Path
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    proposal = module('diagnostic_media_proposal',HERE/'propose_diagnostic_media_320_v2_role.py')
    old,text,worker,pins = proposal.proposed_envelope()
    envelope = types.ModuleType('controlled_proposed_media_envelope')
    envelope.__file__ = str(HERE.parent/'envelope.py')
    exec(compile(text,envelope.__file__,'exec'),envelope.__dict__)
    policies = module('existing_envelope_policies',HERE.parent/'test_envelope.py')
    policies.e = envelope
    result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromModule(policies))
    assert result.wasSuccessful()
    e = envelope
    private = (e.REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    value = dict(schema=e.MEDIA_SCHEMA,python_path='C:/bound/python.exe',
        media_render_receipt_path=str(private/'DIAGNOSTIC_RENDER_V2.json'),
        media_render_receipt_sha256='b'*64, audit_receipt_path=str(private/'ACTUAL_REJECT.json'),
        audit_receipt_sha256=proposal.AUDIT_SHA,media_output='C:/CodexArtReviews/lord-greeting-controlled/media',
        media_receipt=str(private/'DIAGNOSTIC_MEDIA_V2.json'),media_work_seconds=180)
    audit = dict(status='REJECT: actual measured contact(s); no promotion',
        candidate_sha256='8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779',
        total_body_crossings=294,total_nonadjacent_self_crossings=1229,
        actual_saved_integer_contact_frames=433,actual_self_frames=433,raw_replay_half_and_integer_samples=865)
    render = dict(status='COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK',diagnostic_only=True,
        author_approved=False,export_allowed=False,install_allowed=False,scene_sha256=audit['candidate_sha256'],
        audit_status=audit['status'],audit_receipt_sha256=proposal.AUDIT_SHA,
        audit_receipt_path=value['audit_receipt_path'],total_body_crossings=294,total_nonadjacent_self_crossings=1229,
        dimensions=[320,384],records=[])
    for view in ('front_quarter','rear_quarter','right_side'):
        for index,frame in enumerate(range(0,433,2)):
            render['records'].append(dict(view=view,index=index,frame=frame,
                file=str(Path(value['media_output']).parent/view/(str(index).zfill(4)+'.png')),sha256='c'*64))
    checks = []

    def validate(v=value,a=audit,r=render):
        with mock.patch.object(e,'read',side_effect=lambda path: a if Path(path)==Path(v['audit_receipt_path']) else r):
            return e.validate_diagnostic_media_authority(v,{})

    validate()
    checks.append('exact rejected diagnostic receiver accepted under controlled JSON only')
    for field,bad in [('media_work_seconds',181),('media_work_seconds',True),('audit_receipt_sha256','a'*64),
                      ('media_output','D:/CodexArtReviews/lord-greeting-controlled/media'),
                      ('media_output','C:/CodexArtReviews/not-owned/media'),
                      ('media_render_receipt_path',str(private/'OTHER.json')),
                      ('media_receipt',str(private/'OTHER_MEDIA.json'))]:
        changed=dict(value);changed[field]=bad
        try:validate(v=changed)
        except (ValueError,KeyError):checks.append('reject manifest '+field)
        else:raise AssertionError('Invalid media manifest accepted:'+field)
    for field,bad in [('diagnostic_only',False),('author_approved',True),('export_allowed',True),
                      ('install_allowed',True),('status','COMPLETE_ACTUAL_R42_RENDER_BANK'),
                      ('scene_sha256','f'*64),('total_body_crossings',0),
                      ('records',render['records'][:-1]),('audit_receipt_sha256','f'*64)]:
        changed=copy.deepcopy(render);changed[field]=bad
        try:validate(r=changed)
        except (ValueError,KeyError):checks.append('reject render '+field)
        else:raise AssertionError('Invalid render receipt accepted:'+field)
    changed=copy.deepcopy(render);changed['records'][217]['file']='C:/outside/0000.png'
    try:validate(r=changed)
    except ValueError:checks.append('reject actual frame outside own review')
    else:raise AssertionError('Outside frame accepted')
    changed=copy.deepcopy(audit);changed['status']='PASS: actual saved scoped geometry; pixels/author pending'
    try:validate(a=changed)
    except ValueError:checks.append('reject PASS audit on REJECT diagnostic-only role')
    else:raise AssertionError('PASS audit accepted as rejected diagnostic')
    command=e.build_command(value,private/'controlled_run','a'*32)
    assert command==dict(exe=value['python_path'],cwd=str(e.REPO),arguments=['-I','-B',str(e.CPU_MEDIA),
        '--render',value['media_render_receipt_path'],'--audit',value['audit_receipt_path'],
        '--out',value['media_output'],'--receipt',value['media_receipt']])
    checks.append('exact pinned Python-I-B media command constructed')
    old_host,host = proposal.proposed_host()
    path = private/'MEDIA_320_V2_PROPOSED_HOST_SOURCE.txt'
    if path.exists() and proposal.sha(path) != proposal.sha_bytes(host.encode()):
        failed = private/'MEDIA_320_V2_PROPOSED_HOST_SOURCE_CRLF_FAILED.txt'
        assert not failed.exists(), 'Preserve prior fixture failure before writing a new one'
        path.rename(failed)
    path.write_bytes(host.encode('utf-8'))
    record = dict(status='PASS_CONTROLLED_SOURCE_POLICIES_ONLY',existing_policy_tests=result.testsRun,
        new_media_checks=checks,proposed_envelope_sha256=proposal.sha_bytes(text.encode()),
        proposed_host_sha256=proposal.sha_bytes(host.encode()),worker_sha256=worker,
        actual_native_launches=0,actual_audit_or_frame_reads=0,
        limits='Controlled JSON/filesystem boundaries only; no actual encode, Job, guardian, pressure or visual qualification')
    (HERE/'DIAGNOSTIC_MEDIA_320_V2_SOURCE_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
