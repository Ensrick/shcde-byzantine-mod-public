"""Freeze failed native source, helpers and bounded diagnostics before correction."""
import sys,shutil,json,hashlib
from pathlib import Path
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r5';tag=sys.argv[1]
receipt={}
for p in list(O.iterdir()):
    if p.is_file() and not p.name.startswith('failed_') and p.suffix in ('.blend','.json','.log'):
        target=O/f'failed_{tag}_{p.name}';assert not target.exists(),target
        shutil.copyfile(p,target);receipt[target.name]=hashlib.sha256(target.read_bytes()).hexdigest()
for p in H.glob('*.py'):
    target=O/f'failed_{tag}_{p.name}';assert not target.exists();shutil.copyfile(p,target);receipt[target.name]=hashlib.sha256(target.read_bytes()).hexdigest()
(O/f'failed_{tag}_inventory.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('PRESERVED',tag,len(receipt))
