"""Generate, never apply, one exact audit-role patch after solve closure.

The live qualified sources are read only. Root must preserve/version them and
rebuild the input packet before applying any generated patch or launching audit.
"""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETUP = HERE.parent
REPO = HERE.parents[6]
BEFORE = 'dfb22f7e02dc8b4b06fe4a51374610b77dcba306e8491d2c84dba6e80e533692'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text, before, after):
    assert text.count(before) == 1, before[:100]
    return text.replace(before, after)


def main():
    source = SETUP/'envelope.py'
    assert sha(source) == BEFORE
    audit_sha = sha(HERE/'cpu_saved_audit.py')
    old = source.read_text('utf-8'); text = old
    text = once(text, "OWN_CODE = ('envelope.py', 'run_host.ps1', 'tiny_fixture.py')",
        "AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'\n"
        "CPU_AUDIT = OWN/'next_stage_20261208/cpu_saved_audit.py'\n"
        "CPU_AUDIT_SHA = '"+audit_sha+"'\n"
        "PARENT_AUDIT = R43/'audit_exclusive.py'\n"
        "PARENT_AUDIT_SHA = '338ae949795355506aaca54d7bf63f1c8ca97af4c81d5162cba4adf1a6e82ef7'\n"
        "OWN_CODE = ('envelope.py', 'run_host.ps1', 'tiny_fixture.py')")
    text = once(text, 'def validate_manifest(value, fixture=False):\n',
                "def validate_manifest(value, fixture=False):\n    audit = not fixture and value.get('schema') == AUDIT_SCHEMA\n")
    text = once(text, "        fields |= {'freeze_path', 'freeze_sha256'}",
        "        fields |= {'freeze_path', 'freeze_sha256'}\n"
        "    if audit:\n"
        "        fields |= {'solve_freeze_path', 'solve_freeze_sha256', 'candidate_path', 'candidate_sha256', 'audit_out'}")
    text = once(text,
        "('tiny lifecycle fixture only' if fixture else 'CPU cloth solve only')",
        "('tiny lifecycle fixture only' if fixture else 'CPU saved audit only' if audit else 'CPU cloth solve only')")
    text = once(text, "'This envelope has no saved-audit/render role'", "'This envelope has no render/GPU role'")
    text = once(text, "else 'lord_r43_cpu_cloth_9gib_launch/1'), 'Launch schema differs')",
                      "else AUDIT_SCHEMA if audit else 'lord_r43_cpu_cloth_9gib_launch/1'), 'Launch schema differs')")
    text = once(text, '        must[str(CPU_DISPATCH)] = CPU_DISPATCH_SHA',
        "        must[str(CPU_DISPATCH)] = CPU_DISPATCH_SHA\n"
        "    if audit:\n"
        "        case = absolute(value['freeze_path']).parent\n"
        "        solve = absolute(value['solve_freeze_path'])\n"
        "        require(solve == case/'dispatch_solve/SOLVE_FREEZE.json', 'Exact completed solve freeze required')\n"
        "        candidate = absolute(value['candidate_path'])\n"
        "        audit_out = absolute(value['audit_out'])\n"
        "        require(audit_out.is_relative_to(case) and audit_out != case, 'Audit output must stay in exact case')\n"
        "        for key in ('solve_freeze_sha256', 'candidate_sha256'):\n"
        "            require(isinstance(value[key], str) and re.fullmatch('[0-9a-f]{64}', value[key]), 'Exact audit authority SHA required')\n"
        "        must[str(solve)] = value['solve_freeze_sha256']\n"
        "        must[str(candidate)] = value['candidate_sha256']\n"
        "        must[str(CPU_AUDIT)] = CPU_AUDIT_SHA\n"
        "        must[str(PARENT_AUDIT)] = PARENT_AUDIT_SHA")
    text = once(text,
        "    else:\n        command['arguments'] += [str(CPU_DISPATCH), '--freeze'",
        "    elif manifest['schema'] == AUDIT_SCHEMA:\n"
        "        command['arguments'] += [str(CPU_AUDIT), '--solve-freeze', manifest['solve_freeze_path'],\n"
        "                                  '--out', manifest['audit_out'], '--resource-grant', 'R43_AUDIT9_'+nonce]\n"
        "    else:\n        command['arguments'] += [str(CPU_DISPATCH), '--freeze'")
    text = once(text,
        "else 'LEGACY_DISPATCH_COMPLETED; SAVED_AUDIT_AND_MEDIA_PENDING',",
        "else ('SAVED_AUDIT_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING' if manifest['schema'] == AUDIT_SCHEMA\n"
        "                                else 'LEGACY_DISPATCH_COMPLETED; SAVED_AUDIT_AND_MEDIA_PENDING'),")
    compile(text, str(source), 'exec')  # Source compilation only, no entry execution.
    before = ast.parse(old); after = ast.parse(text)
    def functions(tree):
        return {n.name: ast.dump(n, include_attributes=False) for n in tree.body
                if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    a, b = functions(before), functions(after)
    changed = [name for name in a if a[name] != b.get(name)]
    assert set(changed) == {'validate_manifest', 'build_command', 'launch'}
    relative = source.relative_to(REPO).as_posix()
    patch = ''.join(difflib.unified_diff(old.splitlines(True), text.splitlines(True),
        fromfile='a/'+relative, tofile='b/'+relative))
    out = HERE/'PROPOSED_ENVELOPE_AUDIT_ROLE.patch'
    assert not out.exists(); out.write_text(patch, encoding='utf-8')
    record = {'schema': 'lord_r43_unapplied_audit_envelope_patch/1',
        'status': 'PROPOSED_NOT_APPLIED; ROOT_COMMIT_AND_JOB_CLOSURE_REQUIRED',
        'target': str(source), 'before_sha256': BEFORE,
        'proposed_normalized_text_sha256': hashlib.sha256(text.encode()).hexdigest(),
        'patch_sha256': sha(out), 'audit_adapter_sha256': audit_sha,
        'changed_functions': changed, 'python_compilation_only': True,
        'existing_files_modified': False, 'native_launches': 0,
        'future_schema': 'lord_r43_cpu_saved_audit_9gib_launch/1',
        'future_stage': 'CPU saved audit only', 'render_role_added': False,
        'candidate_authority': 'Root must freshly hash actual saved8e1960dc... candidate plus SOLVE_FREEZE and all V8 required files.'}
    (HERE/'ENVELOPE_AUDIT_PATCH.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
