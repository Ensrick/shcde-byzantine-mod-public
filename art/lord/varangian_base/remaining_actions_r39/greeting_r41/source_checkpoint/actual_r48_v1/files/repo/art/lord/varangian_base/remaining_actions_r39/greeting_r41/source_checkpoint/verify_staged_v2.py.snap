"""Read-only exact staged blobs and selected repo/external source verification."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

OWN=Path(__file__).resolve().parent
sha=lambda value:hashlib.sha256(value).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--bindings',type=Path,required=True);p.add_argument('--receipt',type=Path)
    a=p.parse_args();repo=a.repo.resolve();manifest=json.loads((OWN/'MANIFEST.json').read_text())
    assert manifest['schema']=='lord_r41_reversible_source_checkpoint/2'
    assert OWN.is_relative_to(repo),'Archive must be inside the selected repository'
    bindings=json.loads(a.bindings.read_text())
    assert all(key in bindings and isinstance(bindings[key],str) and '\n' not in bindings[key] and '\r' not in bindings[key]
        and '__R39_BIND_' not in bindings[key] for key in manifest['binding_markers']),'Complete trusted external bindings required'
    snapshots={row['path']:row['sanitized_sha256'] for row in manifest['files']}
    assert len(snapshots)==len(manifest['files']),'Unique snapshot paths required'
    for row in manifest['files']:
        source=(OWN/row['path']).resolve()
        assert source.is_relative_to(OWN),'Contained snapshot path required'
        assert source.is_file() and sha(source.read_bytes())==row['sanitized_sha256'],('Declared snapshot missing or changed',row['path'])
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
    original_counts={'repo_source':0,'authority_json':0,'report_json':0}
    for row in manifest['files']:
        kind=row['source_kind'];assert kind in original_counts,'Unknown selected source kind'
        locator=row['source_locator']
        for marker,value in bindings.items():locator=locator.replace(marker,value)
        original=Path(locator)
        assert original.is_absolute() and '__R39_BIND_' not in locator,'Fully bound source locator required'
        original=original.resolve()
        if kind=='repo_source':
            relative=Path(row['repo_relative_source'])
            assert not relative.is_absolute() and (repo/relative).resolve().is_relative_to(repo),'Contained repository source required'
            assert original==(repo/relative).resolve(),'Repository root binding differs'
        assert original.stat().st_size==row['original_bytes'],'Selected original size changed'
        assert sha(original.read_bytes())==row['original_sha256'],('Selected original bytes changed',row['path'])
        original_counts[kind]+=1
    result={'status':'PASS STAGED ARCHIVE GIT BLOBS EXACT; SELECTED ORIGINAL BYTES UNCHANGED',
        'files':checked,'snapshots':len(snapshots),'original_sources_exact':sum(original_counts.values()),
        'original_counts':original_counts,'manifest_sha256':sha((OWN/'MANIFEST.json').read_bytes()),
        'native_launches':0,'git_writes':0,
        'scope':'Read-only staged blobs and explicit selected text/JSON bytes. No asset/runtime closure, physics, visuals, author, game or export acceptance.'}
    if a.receipt:
        with a.receipt.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
