"""Rebase only unapplied320px media-role extensions onto final renderV2 sources."""
import ast
import difflib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKER_SHA = '7a81fbb97568998ab0da44366bcf6b548944b41a02ffb36850c99d689d596050'
RENDERER_SHA = 'add54f6b78229fcd995c901ec1b0552985c9caf73e8e3bb4ee65c1a263f47478'
spec = importlib.util.spec_from_file_location('preserved_media_v1_proposal',HERE/'propose_diagnostic_media_role.py')
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)
sha = v1.sha
sha_bytes = v1.sha_bytes
AUDIT_SHA = v1.AUDIT_SHA


def merge_changes(before,after,extended):
    """Apply exact changed source lines; require every insertion/edit unambiguous."""
    left,right = before.splitlines(True),after.splitlines(True)
    result = extended
    for kind,start,end,new_start,new_end in difflib.SequenceMatcher(a=left,b=right,autojunk=False).get_opcodes():
        if kind == 'equal':
            continue
        old,new = ''.join(left[start:end]),''.join(right[new_start:new_end])
        if kind == 'insert':
            anchor = ''.join(left[max(0,start-2):start])
            assert anchor and result.count(anchor)==1,anchor
            result = result.replace(anchor,anchor+new)
        else:
            assert old and result.count(old)==1,old
            result = result.replace(old,new)
    return result


def functions(text):
    return {node.name:ast.dump(node,include_attributes=False) for node in ast.parse(text).body
            if isinstance(node,(ast.FunctionDef,ast.ClassDef))}


def proposed_envelope():
    before,extended,old_worker,pins = v1.proposed_envelope()
    record = json.loads((HERE/'ENVELOPE_DIAGNOSTIC_RENDER_V2_PATCH.json').read_text())
    assert record['worker_sha256']==RENDERER_SHA
    base = v1.apply_unified(before,(HERE/'PROPOSED_ENVELOPE_DIAGNOSTIC_RENDER_V2.patch').read_text())
    assert v1.sha_bytes(base.encode())==record['proposed_normalized_sha256']
    text = merge_changes(before,base,extended)
    text = v1.once(text,"CPU_MEDIA = OWN/'next_stage_20261208/package_diagnostic.py'",
                        "CPU_MEDIA = OWN/'next_stage_20261208/package_diagnostic_320_v2.py'")
    text = v1.once(text,old_worker,WORKER_SHA)
    text = v1.once(text,"render_receipt.get('dimensions') == [480,576]",
                        "render_receipt.get('dimensions') == [320,384]")
    text = text.replace("'DIAGNOSTIC_RENDER.json'","'DIAGNOSTIC_RENDER_V2.json'")
    text = text.replace("'DIAGNOSTIC_MEDIA.json'","'DIAGNOSTIC_MEDIA_V2.json'")
    compile(text,str(HERE.parent/'envelope.py'),'exec')
    prior,current=functions(base),functions(text)
    changed=[name for name in prior if prior[name]!=current.get(name)]
    assert set(changed)=={'validate_manifest','build_command','launch'}
    assert v1.sha(HERE/'package_diagnostic_320_v2.py')==WORKER_SHA
    return base,text,WORKER_SHA,pins


def proposed_host():
    before,extended = v1.proposed_host()
    record = json.loads((HERE/'PS_DIAGNOSTIC_RENDER_V2_PATCH.json').read_text())
    assert record['worker_sha256']==RENDERER_SHA
    base=v1.apply_unified(before,(HERE/'PROPOSED_PS_DIAGNOSTIC_RENDER_V2.patch').read_text())
    assert v1.sha_bytes(base.encode())==record['proposed_sha256']
    text=merge_changes(before,base,extended)
    text=v1.once(text,"'package_diagnostic.py'","'package_diagnostic_320_v2.py'")
    text=v1.once(text,'61a03b355eab8451c879dc8fb067a766826af4dc4273a5cdb550c75a92bb481e',WORKER_SHA)
    text=v1.once(text,'$Receipt.dimensions[0] -eq 480 -and $Receipt.dimensions[1] -eq 576',
                      '$Receipt.dimensions[0] -eq 320 -and $Receipt.dimensions[1] -eq 384')
    text=text.replace("'DIAGNOSTIC_RENDER.json'","'DIAGNOSTIC_RENDER_V2.json'")
    text=text.replace("'DIAGNOSTIC_MEDIA.json'","'DIAGNOSTIC_MEDIA_V2.json'")
    return base,text


def main():
    old,text,worker,pins=proposed_envelope()
    record=v1.write_patch('PROPOSED_ENVELOPE_DIAGNOSTIC_MEDIA_320_V2_ROLE.patch',HERE.parent/'envelope.py',old,text)
    record.update(status='PROPOSED_UNAPPLIED_DIAGNOSTIC320_MEDIA_ONLY',worker_sha256=worker,
        native_launches=0,existing_files_modified=False,source_dimensions=[320,384],video_dimensions=[960,424])
    (HERE/'ENVELOPE_DIAGNOSTIC_MEDIA_320_V2_PATCH.json').write_text(json.dumps(record,indent=2)+'\n')
    old,text=proposed_host()
    host=v1.write_patch('PROPOSED_PS_DIAGNOSTIC_MEDIA_320_V2_ROLE.patch',HERE.parent/'run_host.ps1',old,text)
    host.update(status='PROPOSED_UNAPPLIED_DIAGNOSTIC320_MEDIA_ONLY',native_launches=0,existing_files_modified=False)
    (HERE/'PS_DIAGNOSTIC_MEDIA_320_V2_PATCH.json').write_text(json.dumps(host,indent=2)+'\n')
    (v1.PRIVATE/'MEDIA_320_V2_PROPOSED_HOST_SOURCE.txt').write_bytes(text.encode())
    print(json.dumps(dict(envelope=record,host=host),indent=2))


if __name__=='__main__':main()
