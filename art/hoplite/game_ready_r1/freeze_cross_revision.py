"""Replace only two appearance sources after the requested R3 preview."""
from pathlib import Path
import json,hashlib
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];HOP=HERE.parent
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
folder=HOP/'shield_icon_candidate/patterns_round3'
audit=read(folder/'audit.json');preview=read(HOP/'review/shield_cross_round3_2026-10-01/receipt.json');frozen=read(HERE/'inputs.json');registry=read(HOP/'shield_icon_candidate/patterns.json')
for item in registry['patterns']:
    if item['id'] not in audit:continue
    key=item['id'];p=folder/key/f'hoplite_{key}.blend';assert sha(p)==audit[key]['candidate_sha256']==preview['patterns'][key]['candidate_sha256']
    scene=p.relative_to(HOP/'shield_icon_candidate').as_posix()
    if item['scene']!=scene:item['previous_scene']=item['scene']
    item['scene']=scene
    item['status']='R3 requested by author: shield-wide cross, quadrant-centered symbols; preview then resume export explicitly authorized 2026-10-01. Preview delivered; no separate post-preview approval claimed.'
    frozen['patterns'][key]={'scene':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
frozen['cross_revision']='Requested R3 layout; actual rendered preview delivered, then export continued per author instruction.'
write(HERE/'inputs.json',frozen);write(HOP/'shield_icon_candidate/patterns.json',registry)
print('Frozen two revised cross sources; other appearance sources unchanged.')
