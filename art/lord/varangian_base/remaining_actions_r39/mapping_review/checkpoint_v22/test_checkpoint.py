"""Bounded recovery-hash/write-safety regression; Python only, no native tools."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--python',type=Path,required=True);ap.add_argument('--work',type=Path,required=True);args=ap.parse_args()
    own=Path(__file__).resolve().parent;args.work.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((own/'MANIFEST.json').read_text());expected=manifest['file_count'];assert expected>0
    helper=own/'validate_restore.py';cases=[]
    def run(root,repo,out=None):
        cmd=[sys.executable,'-B',str(root/'validate_restore.py'),'--repo',str(repo),'--python',str(args.python)]
        if out is not None:cmd.extend(['--out',str(out)])
        return subprocess.run(cmd,capture_output=True,text=True)
    positive=run(own,args.repo);assert positive.returncode==0,positive.stderr
    facts=json.loads(positive.stdout);assert facts['files']==expected and facts['writes']==facts['native_launches']==0 and not facts['native_actor_exists']
    cases.append(f'Exact{expected} original hashes reconstructed, read-only')
    bad=run(own,args.work/'wrong_historic_checkout');assert bad.returncode!=0 and 'Rebound source differs' in bad.stderr
    cases.append('Wrong historical binding refused before write')
    changed=args.work/'changed_snapshot';shutil.copytree(own,changed,ignore=shutil.ignore_patterns('__pycache__'))
    target=changed/'source/stage_overhead_pending_v22.py';target.write_bytes(target.read_bytes()+b'\n# Controlled changed-snapshot negative.\n')
    bad=run(changed,args.repo);assert bad.returncode!=0 and 'Checkpoint bytes changed' in bad.stderr
    cases.append('Changed snapshot bytes refused before write')
    occupied=args.work/'occupied';occupied.mkdir();sentinel=occupied/'sentinel.txt';sentinel.write_bytes(b'PRESERVE')
    bad=run(own,args.repo,occupied);assert bad.returncode!=0 and 'Use a new output directory' in bad.stderr and sentinel.read_bytes()==b'PRESERVE'
    cases.append('Existing output refused; sentinel unchanged')
    recovered=args.work/'fresh_recovery';positive=run(own,args.repo,recovered);assert positive.returncode==0,positive.stderr
    facts=json.loads(positive.stdout);assert facts['files']==facts['writes']==expected and facts['native_launches']==0
    assert all(sha(recovered/row['path'])==row['original_sha256'] for row in manifest['files'])
    cases.append(f'Fresh explicit recovery writes{expected} exact original files')
    report=dict(status='PASS bounded exact recovery/hash/write-safety regression; no native geometry or animation acceptance',cases=cases,
        files=expected,native_launches=0,native_actor_exists=False,manifest_sha256=sha(own/'MANIFEST.json'),helper_sha256=sha(helper),test_sha256=sha(__file__))
    (args.work/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
