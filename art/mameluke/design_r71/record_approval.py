"""Record the author's R70 verdict without changing historical stage receipts."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;B=H.parent/'design_r70'
S=json.loads((B/'scene_receipt.json').read_text());M=json.loads((B/'media_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
out={'date':'2026-10-09','status':'AUTHOR APPROVED shown native R70 ordinary saber/shield death',
 'author_quote':'Excellent! Next arrow!','source_commit':'bcd9bb20','scene':S['scene'],'scene_sha256':S['sha256'],
 'preview':M['gif'],'preview_sha256':M['gif_sha256'],
 'scope':'Shown complete native three-angle ordinary saber/Seljuk-shield death and corpse hold. New arrow variant requested next.',
 'not_inferred':'Ordinary lance loadout, arrow candidate, all palettes, sprite export, runtime routing and game acceptance remain separate.'}
p=B/'AUTHOR_APPROVAL_2026-10-09.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf-8')
print('Recorded exact shown ordinary-death native approval')
