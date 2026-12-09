"""New-only strict-REJECT proposal; never applies or launches anything."""
import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
AUDIT_STATUS = 'REJECT: actual measured contact(s); no promotion'
PASS_WORKER_SHA = '74b15e92d9d64f04100159b9f3dbd97334ac49805972151df6c42e627970a2b7'
sha = lambda data: hashlib.sha256(data).hexdigest()


def proposal():
    spec = importlib.util.spec_from_file_location('_r43_source_proposal_only', HERE/'review_cpu_render_proposals.py')
    source = importlib.util.module_from_spec(spec); spec.loader.exec_module(source)
    old, text = source.proposed_text()
    worker = HERE/'cpu_render_diagnostic_v1.py'
    worker_sha = sha(worker.read_bytes())
    assert sha((HERE/'cpu_render_v2.py').read_bytes()) == PASS_WORKER_SHA
    text = re.sub(r'\bRENDER_SCHEMA\b', 'DIAGNOSTIC_RENDER_SCHEMA', text)
    text = re.sub(r'\bCPU_RENDER_SHA\b', 'CPU_DIAGNOSTIC_RENDER_SHA', text)
    text = re.sub(r'\bCPU_RENDER\b', 'CPU_DIAGNOSTIC_RENDER', text)
    text = text.replace('lord_r43_cpu_cycles_render_9gib_launch/1','lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1')
    text = text.replace('cpu_render_v2.py','cpu_render_diagnostic_v1.py').replace(PASS_WORKER_SHA,worker_sha)
    text = text.replace('CPU Cycles render only','CPU Cycles diagnostic render only')
    text = text.replace('R43_CPU_RENDER_20261208_1','R43_CPU_RENDER_DIAGNOSTIC_20261208_1')
    text = text.replace('validate_cpu_render_authority','validate_cpu_diagnostic_render_authority')
    text = text.replace('PASS: actual saved scoped geometry; pixels/author pending',AUDIT_STATUS)
    text = text.replace("('total_body_crossings',0),('total_nonadjacent_self_crossings',0)","('total_body_crossings',294),('total_nonadjacent_self_crossings',1229)")
    text = text.replace('lord_r43_cpu_cycles_render_plan/2','lord_r43_cpu_cycles_diagnostic_render_plan/1')
    text = text.replace('FROZEN_FOR_FUTURE_ROOT_CPU_RENDER_ROLE','FROZEN_DIAGNOSTIC_CONTACT_REJECT')
    text = text.replace('cpu_cycles_full_bank','cpu_cycles_diagnostic_bank')
    text = text.replace('CPU_RENDER_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING','WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_RENDER_DISPATCH_COMPLETED; NO_PROMOTION')
    text = text.replace('Actual completed saved audit PASS required','Exact rejected saved audit required for WIP diagnostic only')
    anchor = "        must[str(CPU_DIAGNOSTIC_RENDER)] = CPU_DIAGNOSTIC_RENDER_SHA\n"
    assert text.count(anchor) == 1
    text = text.replace(anchor,anchor+"        must[str(OWN/'next_stage_20261208/cpu_render_v2.py')] = '"+PASS_WORKER_SHA+"'\n")
    anchor = "    audit_path = absolute(value['audit_receipt_path'])\n"
    assert text.count(anchor) == 1
    text = text.replace(anchor,anchor+"    require(value['audit_receipt_sha256'] == '"+AUDIT_SHA+"', 'Exact actual rejected audit SHA required')\n")
    anchor = "            and absolute(plan['audit_receipt']) == audit_path, 'PLAN actual scene/audit binding differs')"
    assert text.count(anchor) == 1
    text = text.replace(anchor,"            and absolute(plan['audit_receipt']) == audit_path\n"
        "            and plan.get('audit_receipt_sha256') == '"+AUDIT_SHA+"', 'PLAN actual scene/audit binding differs')")
    anchor = "    receipt = absolute(plan['receipt']); output = absolute(plan['output'])\n"
    assert text.count(anchor) == 1
    text = text.replace(anchor,"    require(plan.get('diagnostic_only') is True\n"
        "            and all(plan.get(key) is False for key in ('author_approved','export_allowed','install_allowed')),\n"
        "            'WIP diagnostic forbids approval, export and installation')\n"+anchor)
    compile(text,str(source.TARGET),'exec')
    before = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    after = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    changed = [name for name in before if before[name] != after.get(name)]
    assert set(changed)=={'validate_manifest','build_command','launch'}
    return old,text,worker_sha,changed,source


def main():
    old,text,worker_sha,changed,source = proposal()
    relative = source.TARGET.relative_to(HERE.parents[6]).as_posix()
    patch = ''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    out = HERE/'PROPOSED_ENVELOPE_CPU_DIAGNOSTIC_RENDER_ROLE.patch'
    receipt = HERE/'ENVELOPE_CPU_DIAGNOSTIC_RENDER_PATCH.json'
    assert not out.exists() and not receipt.exists()
    out.write_text(patch,encoding='utf-8')
    record = dict(schema='lord_r43_unapplied_cpu_diagnostic_render_envelope_patch/1',
        status='PROPOSED_UNAPPLIED; EXACT_CONTACT_REJECT_DIAGNOSTIC_ONLY',before_sha256=source.BASE_SHA,
        proposed_normalized_sha256=sha(text.encode()),patch_sha256=sha(out.read_bytes()),worker_sha256=worker_sha,
        actual_audit_sha256=AUDIT_SHA,actual_audit_status=AUDIT_STATUS,body_crossings=294,self_crossings=1229,
        changed_functions=changed,added_function='validate_cpu_diagnostic_render_authority',
        static_grant='R43_CPU_RENDER_DIAGNOSTIC_20261208_1',existing_files_modified=False,native_launches=0,
        protected='PASS-only worker/proposals and old numerical/native/source/resource guards unchanged',
        scope='Source compilation and exact changed-function inventory only; no native/render/visual qualification')
    receipt.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
