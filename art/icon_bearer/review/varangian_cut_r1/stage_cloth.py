"""Stage fresh cloth from the frozen passing body; refuse to overwrite."""
import argparse,hashlib,json,shutil
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--body-folder',type=Path,default=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r4'))
ap.add_argument('--out',type=Path,default=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r6'))
a=ap.parse_args();r=json.loads((a.body_folder/'body_receipt.json').read_text())
p=a.body_folder/(a.body_folder.name+'_BODY_ONLY.blend')
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['body_sha256'],'Use original passing body, not INPUT overwritten by cloth'
a.out.mkdir(parents=True,exist_ok=False)
name=a.out.name+'_INPUT.blend';shutil.copy2(p,a.out/name)
r.update(body_file=name,body_revision='R4 retained verbatim',cloth_revision='R6 native air12; actual equipment colliders with pole10mm margin')
(a.out/'body_receipt.json').write_text(json.dumps(r,indent=1))
for n in ('body_audit.json','fidelity.json'):shutil.copy2(a.body_folder/n,a.out/n)
print('Fresh cloth stage:',a.out,'exact body SHA',r['body_sha256'])
