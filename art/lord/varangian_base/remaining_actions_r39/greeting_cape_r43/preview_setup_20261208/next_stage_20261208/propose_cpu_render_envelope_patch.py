"""Prepare, NEVER apply, the CPU-render role after the active audit closes."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETUP = HERE.parent
REPO = HERE.parents[6]
BEFORE = '66d2cf56afbf0b3517268249fb650e31b76529e19de110a27f452ecac1530c79'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text, before, after):
    assert text.count(before) == 1, before[:100]
    return text.replace(before, after)


AUTHORITY = '''
def validate_cpu_render_authority(value, mapping):
    private = (REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    plan_path = absolute(value['plan_path'])
    require(plan_path.is_relative_to(private) and plan_path != private, 'Private C render PLAN required')
    require(value['render_grant'] == 'R43_CPU_RENDER_20261208_1'
            and type(value['work_seconds']) is int and value['work_seconds'] == 1200
            and type(value['output_budget_bytes']) is int and value['output_budget_bytes'] == 805306368,
            'Only the fixed CPU1200s/0.75GiB render role is permitted')
    scene = absolute(value['scene_path'])
    require(scene == Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_tailored2/Lord_R39_greeting_cape_r43_tailored2_Cape.blend')
            and value['scene_sha256'] == '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779',
            'Exact completed8e render scene required')
    audit_path = absolute(value['audit_receipt_path'])
    audit = read(audit_path)
    require(audit.get('status') == 'PASS: actual saved scoped geometry; pixels/author pending'
            and audit.get('candidate_sha256') == value['scene_sha256'], 'Actual completed saved audit PASS required')
    for key, expected in (('actual_saved_integer_contact_frames',433),('actual_self_frames',433),
            ('raw_replay_half_and_integer_samples',865),('total_body_crossings',0),('total_nonadjacent_self_crossings',0)):
        require(type(audit.get(key)) is int and audit[key] == expected, 'Saved audit render prerequisite differs:'+key)
    plan = read(plan_path)
    require(plan.get('schema') == 'lord_r43_cpu_cycles_render_plan/2'
            and plan.get('status') == 'FROZEN_FOR_FUTURE_ROOT_CPU_RENDER_ROLE'
            and plan.get('role') == 'cpu_cycles_full_bank'
            and plan.get('resource_grant') == value['render_grant']
            and plan.get('max_work_seconds') == 1200 and plan.get('outer_wall_seconds') == 1500
            and plan.get('output_budget_bytes') == 805306368,
            'CPU render PLAN role/grant/deadline/budget differs')
    require(absolute(plan['scene']) == scene and plan['scene_sha256'] == value['scene_sha256']
            and absolute(plan['audit_receipt']) == audit_path, 'PLAN actual scene/audit binding differs')
    receipt = absolute(plan['receipt']); output = absolute(plan['output'])
    require(receipt.is_relative_to(private) and receipt != private and receipt != plan_path,
            'Private C render receipt required')
    require(output.parent == Path('C:/CodexArtReviews') and output.name.startswith('lord-greeting-'),
            'Fresh direct C review frame bank required')
    require(plan.get('frames') == list(range(0,433,2))
            and plan.get('views') == {'front_quarter':[3,-4,.1],'rear_quarter':[-3,4,.1],'right_side':[-4,0,.1]},
            'Original complete camera/frame plan required')
    require(type(plan.get('dependencies')) is dict and bool(plan['dependencies']), 'Frozen render dependency closure required')
    for path, digest_value in plan['dependencies'].items():
        require(mapping.get(path) == digest_value, 'PLAN dependency omitted from launch closure:'+path)


'''


def main():
    path = SETUP/'envelope.py'; assert sha(path) == BEFORE
    old = path.read_text('utf-8'); text = old
    worker = HERE/'cpu_render_v2.py'; worker_sha = sha(worker)
    text = once(text, "AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'",
        "AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'\n"
        "RENDER_SCHEMA = 'lord_r43_cpu_cycles_render_9gib_launch/1'\n"
        "CPU_RENDER = OWN/'next_stage_20261208/cpu_render_v2.py'\nCPU_RENDER_SHA = '"+worker_sha+"'")
    text = once(text, "    audit = not fixture and value.get('schema') == AUDIT_SCHEMA",
        "    audit = not fixture and value.get('schema') == AUDIT_SCHEMA\n"
        "    render = not fixture and value.get('schema') == RENDER_SCHEMA")
    text = once(text, "    metadata = {'scope_evidence'",
        "    if render:\n"
        "        fields |= {'blender_path','blender_sha256','scene_path','scene_sha256','plan_path','plan_sha256',\n"
        "                   'render_grant','work_seconds','output_budget_bytes','audit_receipt_path','audit_receipt_sha256'}\n"
        "    metadata = {'scope_evidence'")
    text = once(text, "value['rendering_authorized_by_this_packet'] is False",
                      "value['rendering_authorized_by_this_packet'] is render")
    text = once(text, "'CPU saved audit only' if audit else 'CPU cloth solve only'",
                      "'CPU saved audit only' if audit else 'CPU Cycles render only' if render else 'CPU cloth solve only'")
    text = once(text, "else AUDIT_SCHEMA if audit else 'lord_r43_cpu_cloth_9gib_launch/1'",
                      "else AUDIT_SCHEMA if audit else RENDER_SCHEMA if render else 'lord_r43_cpu_cloth_9gib_launch/1'")
    anchor = "    for path, expected in must.items():"
    insert = """    if render:
        blender = absolute(value['blender_path'])
        require(blender.name.casefold() == 'blender.exe', 'Pinned Blender executable required')
        for key in ('blender_sha256','scene_sha256','plan_sha256','audit_receipt_sha256'):
            require(isinstance(value[key],str) and re.fullmatch('[0-9a-f]{64}',value[key]), 'Render authority SHA required:'+key)
        for field, hash_field in (('blender_path','blender_sha256'),('scene_path','scene_sha256'),
                                  ('plan_path','plan_sha256'),('audit_receipt_path','audit_receipt_sha256')):
            must[str(absolute(value[field]))] = value[hash_field]
        must[str(CPU_RENDER)] = CPU_RENDER_SHA
        must[str(R43.parent/'greeting_r42/render.py')] = 'c3ec381486e3e8cc4bab8ddee35da582d6ae72fd84bce7876016b8d7d8212cea'
        must[str(R43.parent/'greeting_r42/prepare_render.py')] = '773325b7f6a6fb43e1da0c7657c491ff25383e6228b0212da8370b6358ce79c7'
"""
    text = once(text, anchor, insert+anchor)
    text = once(text, "    verify_files(mapping)\n    return value", "    verify_files(mapping)\n    if render:\n        validate_cpu_render_authority(value, mapping)\n    return value")
    text = once(text, 'def load_probe():', AUTHORITY+'def load_probe():')
    text = once(text, "    elif manifest['schema'] == AUDIT_SCHEMA:",
        "    elif manifest['schema'] == RENDER_SCHEMA:\n"
        "        command = {'exe': manifest['blender_path'], 'cwd': str(REPO), 'arguments':\n"
        "            ['--factory-startup','-b',manifest['scene_path'],'-t','2','--python-exit-code','1',\n"
        "             '--python',str(CPU_RENDER),'--','--plan',manifest['plan_path'],\n"
        "             '--expected-plan-sha256',manifest['plan_sha256'],'--resource-grant',manifest['render_grant']]}\n"
        "    elif manifest['schema'] == AUDIT_SCHEMA:")
    text = once(text, "    command = build_command(manifest, out, nonce, fixture)",
        "    command = build_command(manifest, out, nonce, fixture)\n"
        "    render = not fixture and manifest['schema'] == RENDER_SCHEMA")
    text = once(text, "'child_wall_seconds': 12 if fixture else 1600,",
                      "'child_wall_seconds': 12 if fixture else 1500 if render else 1600,")
    text = once(text, "    env.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')",
        "    env.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')\n"
        "    if render:\n"
        "        env.update(NUMEXPR_NUM_THREADS='2', CUDA_VISIBLE_DEVICES='-1', HIP_VISIBLE_DEVICES='-1', ROCR_VISIBLE_DEVICES='-1')")
    text = once(text, "else ('SAVED_AUDIT_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING' if manifest['schema'] == AUDIT_SCHEMA",
        "else ('CPU_RENDER_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING' if render else\n"
        "                                'SAVED_AUDIT_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING' if manifest['schema'] == AUDIT_SCHEMA")
    compile(text, str(path), 'exec')
    before_functions = {n.name: ast.dump(n,include_attributes=False) for n in ast.parse(old).body
                        if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    after_functions = {n.name: ast.dump(n,include_attributes=False) for n in ast.parse(text).body
                       if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    changed = [name for name in before_functions if before_functions[name] != after_functions.get(name)]
    assert set(changed) == {'validate_manifest','build_command','launch'}
    relative = path.relative_to(REPO).as_posix()
    patch = ''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    out = HERE/'PROPOSED_ENVELOPE_CPU_RENDER_ROLE.patch'; assert not out.exists()
    out.write_text(patch,encoding='utf-8')
    record = {'schema':'lord_r43_unapplied_cpu_render_envelope_patch/1',
        'status':'PROPOSED_UNAPPLIED; AUDIT_PASS_ALL_JOB_CLOSURE_AND_ROOT_VERSIONING_REQUIRED',
        'before_sha256':BEFORE,'proposed_normalized_sha256':hashlib.sha256(text.encode()).hexdigest(),
        'patch_sha256':sha(out),'worker_sha256':worker_sha,'changed_functions':changed,
        'new_function':'validate_cpu_render_authority','python_compilation_only':True,
        'existing_files_modified':False,'native_launches':0,
        'role':'CPU Cycles8/OIDN only;1200s work/1500s child; no GPU',
        'static_grant':'R43_CPU_RENDER_20261208_1'}
    (HERE/'ENVELOPE_CPU_RENDER_PATCH.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__ == '__main__': main()
