"""Verified native copies; never overwrite an existing different backup."""
import json,hashlib,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];root=Path('C:/CodexArtBackups/border-rider/right_shoulder_carry_r150')
root.mkdir(parents=True,exist_ok=True);records=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for row in json.loads((O/'fitting_manifest_g.json').read_bytes())['sources']:
    src=R/row['candidate'];assert sha(src)==row['candidate_sha256'];dest=root/src.name
    if dest.exists():assert sha(dest)==row['candidate_sha256'],'Different backup must be preserved'
    else:shutil.copy2(src,dest)
    assert sha(dest)==row['candidate_sha256'];records.append({'id':row['id'],'source':row['candidate'],'backup':str(dest),'sha256':sha(dest),'size':dest.stat().st_size})
(O/'backup_receipt_g.json').write_text(json.dumps({'schema':'r150-native-backup/1','records':records,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Verified native candidate backups:',len(records))
