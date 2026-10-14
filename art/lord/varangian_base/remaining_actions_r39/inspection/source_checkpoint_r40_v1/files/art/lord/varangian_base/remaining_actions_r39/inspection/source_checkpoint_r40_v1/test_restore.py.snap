"""Exact archive recovery and refusal checks. No original edits or native runs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

OWN=Path(__file__).resolve().parent
sha=lambda data:hashlib.sha256(data).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bindings',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--receipt',type=Path,required=True)
    args=parser.parse_args()
    assert not args.work.exists() and not args.receipt.exists(),'Fresh owned test workspace/receipt required'
    args.work.mkdir(parents=True)
    manifest=json.loads((OWN/'MANIFEST.json').read_text())
    frozen={str(path.relative_to(OWN)):sha(path.read_bytes()) for path in OWN.rglob('*') if path.is_file()}
    calls=[]
    def run(label,archive,bindings,*extra,expected=0):
        command=[sys.executable,'-B',str(archive/'restore.py'),'--bindings',str(bindings),*extra]
        child=subprocess.run(command,capture_output=True,text=True,timeout=30)
        assert (child.returncode==0)==(expected==0),(label,child.returncode,child.stdout,child.stderr)
        calls.append({'case':label,'status':'PASS' if expected==0 else 'PASS EXPECTED REFUSAL','exit_code':child.returncode})
    run('verify_all_exact_original_bytes',OWN,args.bindings,'--verify-only')
    destination=args.work/'restored'
    run('fresh_exact_byte_restoration',OWN,args.bindings,'--out',str(destination))
    syntax=0
    for row in manifest['files']:
        actual=(destination/row['path']).read_bytes()
        assert len(actual)==row['original_bytes'] and sha(actual)==row['original_sha256']
        if row['original_filename'].endswith('.py'):
            compile(actual.decode('utf-8'),row['original_filename'],'exec');syntax+=1
        elif row['original_filename'].endswith('.json'):
            json.loads(actual)
    # A declaration can include optional unused root forms; corrupt a binding
    # actually used by a payload so this negative fixture tests hash protection.
    used=sorted({marker for row in manifest['files'] for marker in row['bindings']})
    assert used, 'At least one actual payload binding is required for this fixture'
    wrong=json.loads(args.bindings.read_text());first=used[0]
    wrong[first]+='_INCORRECT_BINDING'
    wrong_path=args.work/'WRONG_BINDINGS.json';wrong_path.write_text(json.dumps(wrong),encoding='utf-8')
    wrong_target=args.work/'wrong_binding_target'
    run('changed_binding_rejected_before_write',OWN,wrong_path,'--out',str(wrong_target),expected=1)
    assert not wrong_target.exists()
    run('occupied_target_rejected',OWN,args.bindings,'--out',str(destination),expected=1)
    corrupt=args.work/'corrupt_archive';shutil.copytree(OWN,corrupt)
    changed=corrupt/manifest['files'][0]['path'];changed.write_bytes(changed.read_bytes()+b' ')
    corrupt_target=args.work/'corrupt_target'
    run('changed_payload_rejected_before_write',corrupt,args.bindings,'--out',str(corrupt_target),expected=1)
    assert not corrupt_target.exists()
    assert frozen=={str(path.relative_to(OWN)):sha(path.read_bytes()) for path in OWN.rglob('*') if path.is_file()},'Archive bytes changed during verification'
    result={'status':'PASS EXACT REVERSIBLE RECOVERY AND3 REFUSALS','manifest_sha256':sha((OWN/'MANIFEST.json').read_bytes()),
            'restore_sha256':sha((OWN/'restore.py').read_bytes()),'test_sha256':sha(Path(__file__).read_bytes()),
            'original_files_exact':len(manifest['files']),'python_syntax_checked':syntax,'calls':calls,
            'archive_unchanged':True,'native_launches':0,'source_saves':0,
            'limits':'Exact source-byte preservation/recovery only. External native assets/dependencies, actual imports, geometry, contacts, cloth and author review remain untested.'}
    args.receipt.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
