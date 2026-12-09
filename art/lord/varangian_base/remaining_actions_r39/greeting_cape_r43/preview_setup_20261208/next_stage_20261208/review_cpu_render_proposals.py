"""Source-only proposed-role checks; never applies a patch or starts a worker.

Writes only new V2 parent proposal/receipt after controlled pure policies pass.
The actual admission, Job, native, pixels and author stages remain untested.
"""
import ast
import copy
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent/'envelope.py'
BASE_SHA = '66d2cf56afbf0b3517268249fb650e31b76529e19de110a27f452ecac1530c79'
PARENT_RENDER_SHA = 'de46b06cc1f8cf3af84d9583024b07c1d9e537c2b0768238141443f1b581e74b'
sha = lambda data: hashlib.sha256(data).hexdigest()


def proposed_text():
    assert sha(TARGET.read_bytes()) == BASE_SHA, 'Active source changed; do not rebase silently'
    old = TARGET.read_text('utf-8')
    source = old.splitlines(True)
    patch = (HERE/'PROPOSED_ENVELOPE_CPU_RENDER_ROLE.patch').read_text('utf-8').splitlines(True)
    result, cursor, i = [], 0, 2
    while i < len(patch):
        match = re.match(r'@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@', patch[i])
        assert match, patch[i]
        start = int(match[1])-1
        result.extend(source[cursor:start]); cursor = start; i += 1
        while i < len(patch) and not patch[i].startswith('@@ '):
            line = patch[i]; i += 1
            assert line[0] in ' +-'
            if line[0] in ' -':
                assert source[cursor] == line[1:]
                cursor += 1
            if line[0] in ' +': result.append(line[1:])
    result.extend(source[cursor:]); text = ''.join(result)
    anchor = '        must[str(CPU_RENDER)] = CPU_RENDER_SHA\n'
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor+"        must[str(OWN/'next_stage_20261208/cpu_render.py')] = '"+PARENT_RENDER_SHA+"'\n")
    compile(text, str(TARGET), 'exec')
    return old, text


def main():
    old, text = proposed_text()
    module = types.ModuleType('r43_proposed_cpu_render')
    module.__file__ = str(TARGET)
    exec(compile(text, str(TARGET), 'exec'), module.__dict__)
    spec = importlib.util.spec_from_file_location('r43_existing_policies', HERE.parent/'test_envelope.py')
    policies = importlib.util.module_from_spec(spec); spec.loader.exec_module(policies)
    policies.e = module
    cases = []
    e = module
    private = (e.REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    scene = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_tailored2/Lord_R39_greeting_cape_r43_tailored2_Cape.blend')
    audit_path = private/'synthetic_results.json'; plan_path = private/'synthetic_plan.json'
    value = dict(schema=e.RENDER_SCHEMA, python_path='C:/bound/python.exe', plan_path=str(plan_path), audit_receipt_path=str(audit_path),
                 scene_path=str(scene), scene_sha256='8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779',
                 render_grant='R43_CPU_RENDER_20261208_1', work_seconds=1200, output_budget_bytes=805306368,
                 blender_path='C:/bound/blender.exe', plan_sha256='a'*64)
    audit = dict(status='PASS: actual saved scoped geometry; pixels/author pending', candidate_sha256=value['scene_sha256'],
                 actual_saved_integer_contact_frames=433, actual_self_frames=433, raw_replay_half_and_integer_samples=865,
                 total_body_crossings=0, total_nonadjacent_self_crossings=0)
    plan = dict(schema='lord_r43_cpu_cycles_render_plan/2', status='FROZEN_FOR_FUTURE_ROOT_CPU_RENDER_ROLE',
                role='cpu_cycles_full_bank', resource_grant=value['render_grant'], max_work_seconds=1200,
                outer_wall_seconds=1500, output_budget_bytes=805306368, scene=str(scene), scene_sha256=value['scene_sha256'],
                audit_receipt=str(audit_path), receipt=str(private/'synthetic_render.json'), output='C:/CodexArtReviews/lord-greeting-synthetic',
                frames=list(range(0,433,2)), views={'front_quarter':[3,-4,.1],'rear_quarter':[-3,4,.1],'right_side':[-4,0,.1]},
                dependencies={'C:/bound/source.py':'b'*64})
    mapping = dict(plan['dependencies'])
    def check(v=value, p=plan, a=audit, m=mapping):
        with mock.patch.object(e, 'read', side_effect=lambda path: p if Path(path)==plan_path else a):
            e.validate_cpu_render_authority(v,m)
    check(); cases.append('actual proposed authority predicate accepts controlled exact complete input only')
    for key, changed in [('status','INCOMPLETE'),('actual_saved_integer_contact_frames',432),
                         ('actual_self_frames',False),('raw_replay_half_and_integer_samples',864),
                         ('total_body_crossings',1),('total_nonadjacent_self_crossings',1)]:
        bad = dict(audit); bad[key] = changed
        try: check(a=bad)
        except ValueError: cases.append('refused audit '+key)
        else: raise AssertionError('Audit corruption admitted: '+key)
    for key, changed in [('resource_grant','nonce'),('max_work_seconds',1201),('outer_wall_seconds',1501),
                         ('output_budget_bytes',805306369),('frames',[0]),('output','D:/wrong')]:
        bad = copy.deepcopy(plan); bad[key] = changed
        try: check(p=bad)
        except ValueError: cases.append('refused PLAN '+key)
        else: raise AssertionError('PLAN corruption admitted: '+key)
    try: check(m={})
    except ValueError: cases.append('refused omitted PLAN dependency')
    else: raise AssertionError('Missing closure admitted')
    command = e.build_command(value, private/'synthetic_launch', 'a'*32)
    assert command['exe'] == value['blender_path']
    assert command['arguments'] == ['--factory-startup','-b',str(scene),'-t','2','--python-exit-code','1',
        '--python',str(e.CPU_RENDER),'--','--plan',str(plan_path),'--expected-plan-sha256','a'*64,
        '--resource-grant','R43_CPU_RENDER_20261208_1']
    cases.append('exact pinned Blender CPU worker argv; static grant distinct from nonce')
    suite = unittest.defaultTestLoader.loadTestsFromModule(policies)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    assert result.wasSuccessful()
    before = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    after = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    changed = [name for name in before if before[name]!=after.get(name)]
    assert set(changed)=={'validate_manifest','build_command','launch'}
    relative = TARGET.relative_to(e.REPO).as_posix()
    patch = ''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    patch_path = HERE/'PROPOSED_ENVELOPE_CPU_RENDER_ROLE_V2.patch'
    receipt_path = HERE/'CPU_RENDER_SOURCE_REVIEW.json'
    assert not patch_path.exists() and not receipt_path.exists(), 'Preserve existing receipts'
    patch_path.write_text(patch,encoding='utf-8')
    record = dict(schema='lord_r43_cpu_render_proposal_source_review/1', status='SOURCE_CHECKS_PASS; PROPOSED_UNAPPLIED',
        before_sha256=BASE_SHA, proposed_normalized_sha256=sha(text.encode()), patch_sha256=sha(patch_path.read_bytes()),
        worker_sha256=sha((HERE/'cpu_render_v2.py').read_bytes()), cases=cases, original_policy_tests=result.testsRun,
        production_functions_changed=changed, added_required_pin='cpu_render.py '+PARENT_RENDER_SHA,
        existing_files_modified=False, native_launches=0, API_calls=0,
        scope='Controlled production-source predicates and argv; filesystem/executable/native/render/appearance/author qualification remain pending.')
    receipt_path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__': main()
