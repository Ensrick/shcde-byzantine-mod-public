"""New-only resource-identical fast diagnostic role proposal; never applies."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE='d16fda71a3ab435a0a8d6a9691693476e1f7c8664f51e6fbada710bc4ea2b2ab'
V1='8bf975903a0482c2778e826abf18c924eaf37207b6eb9cf91d31dcff4e9c6a11'
sha=lambda data:hashlib.sha256(data).hexdigest()


def proposal():
    target=HERE.parent/'envelope.py';assert sha(target.read_bytes())==BASE
    worker=HERE/'cpu_render_diagnostic_v2.py';worker_sha=sha(worker.read_bytes())
    assert sha((HERE/'cpu_render_diagnostic_v1.py').read_bytes())==V1
    old=target.read_text('utf-8');text=old
    for before,after in [('cpu_render_diagnostic_v1.py','cpu_render_diagnostic_v2.py'),
        (V1,worker_sha),('R43_CPU_RENDER_DIAGNOSTIC_20261208_1','R43_CPU_RENDER_DIAGNOSTIC_V2_20261208_1'),
        ('lord_r43_cpu_cycles_diagnostic_render_plan/1','lord_r43_cpu_cycles_diagnostic_render_plan/2')]:
        assert text.count(before)==1,(before,text.count(before));text=text.replace(before,after)
    anchor='        must[str(CPU_DIAGNOSTIC_RENDER)] = CPU_DIAGNOSTIC_RENDER_SHA\n';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+"        must[str(OWN/'next_stage_20261208/cpu_render_diagnostic_v1.py')] = '"+V1+"'\n")
    anchor="    require(plan.get('frames') == list(range(0,433,2))\n";assert text.count(anchor)==1
    text=text.replace(anchor,"    require(plan.get('dimensions') == [320,384], 'Exact fast diagnostic dimensions required')\n"
        "    progress = absolute(plan['progress'])\n"
        "    require(progress.is_relative_to(private) and progress not in (private,plan_path,receipt),\n"
        "            'Strict private diagnostic timing path required')\n"+anchor)
    compile(text,str(target),'exec')
    functions=lambda s:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    before,after=functions(old),functions(text);changed=[k for k in before if before[k]!=after[k]]
    assert set(changed)=={'validate_manifest','validate_cpu_diagnostic_render_authority'}
    return target,old,text,worker_sha,changed


def main():
    target,old,text,worker_sha,changed=proposal();repo=HERE.parents[6];relative=target.relative_to(repo).as_posix()
    patch=''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    out=HERE/'PROPOSED_ENVELOPE_DIAGNOSTIC_RENDER_V2.patch';receipt=HERE/'ENVELOPE_DIAGNOSTIC_RENDER_V2_PATCH.json'
    assert not out.exists() and not receipt.exists();out.write_text(patch,encoding='utf-8')
    record=dict(status='PROPOSED_UNAPPLIED_FAST_WIP_DIAGNOSTIC_ONLY',before_sha256=BASE,worker_sha256=worker_sha,
        proposed_normalized_sha256=sha(text.encode()),patch_sha256=sha(out.read_bytes()),changed_functions=changed,
        protected='Exact8e/e708 REJECT and all651 clock/cameras/body/resource/Job/guardian/deadlines remain unchanged',
        worker_changes='CPU2 samples; persistent data;320x384; private per-frame timing; no native/scene save',
        existing_files_modified=False,native_launches=0)
    receipt.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(json.dumps(record,indent=2))


if __name__=='__main__':main()
