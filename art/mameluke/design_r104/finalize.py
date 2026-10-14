"""Freeze review hashes and independently verify the private checkpoint archive."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r104')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
names=['failed_cross_action_gate.py.txt','build_a.log','build_a.err','failed_same_pose_lining_gate.py.txt','build_b.log','build_b.err']
(H/'failure_receipt.json').write_text(json.dumps({'observed':'Initial builder refused: relaxed lining175 versus attentive170. Same-pose builder also refused: original172 versus fitted175 at frame1. Both stopped before save. Metal cuff0. Current action adoption preserves exact approved geometry; lining-clearance/repair regression remains OPEN and is not a passed gate.','files':{n:sha(H/n) for n in names},'installed':False},indent=2),encoding='utf-8')
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert sha(S['scene'])==S['scene_sha256']
M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));review=O/'review'
for n,digest in M['files'].items():assert sha(review/n)==digest
archive=O/'Mameluke_R104_Native_Review_Backup.zip';assert not archive.exists()
files=[(Path(S['scene']),Path(S['scene']).name)]+[(p,'review/'+p.name) for p in review.iterdir() if p.is_file()]+[(p,'recipe/'+p.name) for p in H.iterdir() if p.is_file() and p.suffix not in ['.log','.err'] and p.name!='backup_receipt.json']
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p,n in files:z.write(p,n)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for p,n in files:assert hashlib.sha256(z.read(n)).hexdigest()==sha(p)
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'bytes':archive.stat().st_size,'crc_verified':True,'all_member_sha_verified':True,'members':len(files),'source_scene_sha256':S['scene_sha256'],'scope':'Private packed native, complete review, recipes and receipts. Existing source originals remain required to reproduce; no game installation.','author_review':'pending'},indent=2),encoding='utf-8')
(H/'LOCAL_EVIDENCE.json').write_text(json.dumps({'local_ignored_logs':{p.name:sha(p) for p in H.iterdir() if p.suffix in ['.log','.err']},'source_native_sha256':S['appearance_source']['sha256'],'candidate_native_sha256':S['scene_sha256']},indent=2),encoding='utf-8');print('Private native/review backup CRC and all member SHA verified.')
