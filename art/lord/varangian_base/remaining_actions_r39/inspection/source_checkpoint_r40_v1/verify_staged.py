"""Read-only verification of exact archive Git blobs and preserved source bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

OWN=Path(__file__).resolve().parent
sha=lambda value:hashlib.sha256(value).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--receipt',type=Path)
    a=p.parse_args();repo=a.repo.resolve();manifest=json.loads((OWN/'MANIFEST.json').read_text())
    assert OWN.is_relative_to(repo),'Archive must be inside the selected repository'
    snapshots={row['path']:row['sanitized_sha256'] for row in manifest['files']}
    checked=[]
    for path in sorted(OWN.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:continue
        relative=path.relative_to(repo).as_posix();raw=path.read_bytes()
        key=path.relative_to(OWN).as_posix()
        if key in snapshots:assert sha(raw)==snapshots[key],('Snapshot changed',key)
        child=subprocess.run(['git','show',':'+relative],cwd=repo,capture_output=True,timeout=30)
        assert child.returncode==0,('Exact owned archive file is not staged',relative)
        assert sha(child.stdout)==sha(raw),('Staged Git blob differs from exact archive bytes',relative)
        checked.append({'repo_relative':relative,'sha256':sha(raw),'bytes':len(raw)})
    for row in manifest['files']:
        original=repo/row['repo_relative_source']
        assert sha(original.read_bytes())==row['original_sha256'],('Original frozen/helper source changed',row['repo_relative_source'])
    result={'status':'PASS STAGED ARCHIVE GIT BLOBS EXACT; ORIGINAL SOURCE BYTES UNCHANGED',
            'files':checked,'snapshots':len(snapshots),'original_sources_exact':len(manifest['files']),
            'manifest_sha256':sha((OWN/'MANIFEST.json').read_bytes()),'native_launches':0,'git_writes':0,
            'scope':'Read-only staged blob/source-byte verification. No physics, visuals, author, game or export acceptance.'}
    if a.receipt:
        with a.receipt.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
