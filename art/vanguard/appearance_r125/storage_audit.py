"""Read-only duplicate verification for the author's explicitly approved scope."""
import hashlib,json
from pathlib import Path

ROOT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-game-r123').resolve()
BUILD=ROOT/'build_73fb9bb9c8'
TARGETS=[BUILD/'staged-plugin-1791498429954090300',BUILD/'staged-plugin-1791498470991829900',ROOT/'offline-staged-plugin']
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/BepInEx/plugins/ByzantineUnits')
OUT=Path('C:/CodexArtReviews/vanguard-r125')
OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
retained={}
for base in [GAME,BUILD/'src',BUILD/'delta',ROOT/'atlas',ROOT/'failed_baseline',ROOT/'offline-stage-previous-vanguard']:
    if not base.exists():continue
    for p in base.rglob('*'):
        if p.is_file():retained.setdefault((p.stat().st_size,sha(p)),str(p.resolve()))
rows=[];unique=[]
for target in TARGETS:
    assert target.resolve().is_relative_to(ROOT) and target.name in [p.name for p in TARGETS]
    assert target.is_dir() and not target.is_symlink()
    for p in target.rglob('*'):
        assert not p.is_symlink(),p
        if not p.is_file():continue
        n=p.stat().st_size;h=sha(p);keep=retained.get((n,h))
        row={'path':str(p.resolve()),'bytes':n,'sha256':h,'retained':keep,'target':str(target.resolve())}
        (rows if keep else unique).append(row)
report={'authorization':'Author: Delete verified staging duplicates','allowedRoot':str(ROOT),'targets':[str(p.resolve()) for p in TARGETS], 'verifiedDuplicates':rows,'notVerifiedKept':unique,'duplicateBytes':sum(r['bytes'] for r in rows),'uniqueBytes':sum(r['bytes'] for r in unique)}
(OUT/'cleanup_plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'duplicates':len(rows),'duplicateBytes':report['duplicateBytes'],'unmatched':len(unique),'unmatchedBytes':report['uniqueBytes'],'unmatchedPaths':[r['path'] for r in unique]},indent=2))
