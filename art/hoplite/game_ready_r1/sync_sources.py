"""Copy only this task's new art/recipe folders; preserve edits made after a sync."""
from pathlib import Path
import argparse,hashlib,json,shutil,os
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--destination',type=Path,required=True);a=ap.parse_args();dest=a.destination.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record=HERE/'out/source_sync.json';old=json.loads(record.read_text(encoding='utf-8')) if record.exists() else {}
folders=['art/hoplite/game_ready_r1','art/hoplite/shield_icon_candidate/patterns_round3','art/hoplite/review/shield_cross_round3_2026-10-01']
files={}
for folder in folders:
    for directory,children,names in os.walk(REPO/folder,topdown=True,followlinks=False):
        children[:]=[name for name in children if name not in ('out','__pycache__')]
        for name in names:
            p=Path(directory)/name
            if p.suffix in ('.log','.err'):continue
            rel=p.relative_to(REPO).as_posix();target=dest/rel
            if target.exists() and sha(target)!=old.get(rel,sha(p)):
                raise RuntimeError('Destination changed outside this sync: '+rel)
            files[rel]=p
for rel,p in files.items():
    target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
registry_path=dest/'art/hoplite/shield_icon_candidate/patterns.json'
registry=json.loads(registry_path.read_text(encoding='utf-8'));local=json.loads((REPO/'art/hoplite/shield_icon_candidate/patterns.json').read_text(encoding='utf-8'))
updates={p['id']:p for p in local['patterns'] if p['id'] in ('tetragrammatic_cross','four_discs_cross')}
for item in registry['patterns']:
    if item['id'] in updates:item.update(updates[item['id']])
registry_path.write_text(json.dumps(registry,indent=2)+'\n',encoding='utf-8')
record.parent.mkdir(exist_ok=True);record.write_text(json.dumps({rel:sha(p) for rel,p in files.items()},indent=2)+'\n',encoding='utf-8')
print('Synced',len(files),'owned source/review files; only two shield registry entries updated.')
