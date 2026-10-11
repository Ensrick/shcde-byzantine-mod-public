"""Validate the actual R96 action-list schema and exact shown source authority."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=read(H.parent/'sprite_pilot_r96/approved_sources.json');assert isinstance(m['actions'],list)
rows=[a for a in m['actions'] if a['action']=='downward_lance'];assert len(rows)==1
a=rows[0];rec=read(R/a['receipt']);approval=read(R/a['author_approval'])
assert a['scene']==rec['scene'] and a['sha256']==rec['scene_sha256']
assert sha(R/a['scene'])==a['sha256'] and sha(R/a['receipt'])==a['receipt_sha256'] and sha(R/a['author_approval'])==a['approval_sha256']
assert approval['scene_receipts']['downward']==a['sha256']
assert rec['frames']==[0,100] and rec['fps']==40
(H/'authority.json').write_text(json.dumps({'action':a,'receipt_and_shown_approval_match':True,'approved_source_hash_unchanged':True,'scope':'R94 original shown small-round source only; no new gear, sprite, runtime or game approval'},indent=2)+'\n',encoding='utf8')
print('R104 exact R96 downward source and R94 shown approval hashes match.')
