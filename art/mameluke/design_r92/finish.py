"""Verified private backup and row-owned tracking after all images are opened."""
from pathlib import Path
import json,hashlib,zipfile,sys,subprocess,copy
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());N=json.loads((H/'render_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'review_receipt.json').read_text());T=json.loads((H/'trial_receipt.json').read_text())
assert sha(S['scene'])==S['scene_sha256']==N['scene_sha256']==M['scene_sha256']==V['scene_sha256'];assert S['assembly']==T['assembly']
assert V['all_final_frames_and_compositions_opened'] and S['ten_palette_sets_after_reopen']
for row in N['rows']+M['outputs']+T['rows']:assert sha(row['file'])==row['sha256']
archive=Path('C:/Users/danjo/Downloads/Mameluke_R92_Original_Body_Neck_Review.zip');assert not archive.exists()
files=[(q,'review/'+q.relative_to(H).as_posix()) for q in H.rglob('*') if q.is_file() and '_work' not in q.parts and '__pycache__' not in q.parts and q.name!='package_receipt.json']
files.append((Path(S['scene']),'native/'+Path(S['scene']).name))
for folder in ['diagnostic','trial','native_review']:files.extend((q,folder+'/'+q.name) for q in (Path(S['scene']).parent/folder).glob('*.png'))
manifest=[dict(path=n,sha256=sha(q),bytes=q.stat().st_size) for q,n in files]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for q,n in files:z.write(q,n)
 z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],files=manifest,author_review='pending',installed=False,scope='Private static-fitting review backup; inherited asset licenses retained, not public redistribution.'),indent=2))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for row in manifest:
  with z.open(row['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,all_member_crc_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2))
line='2026-10-10 Sol R92 ORIGINAL CATAPHRACT BODY/NECK STATIC NATIVE REVIEW: author rejects R91 detached head/neck and distorted shoulders, different body position; b7c454b4/native/ZIP preserved. Rebuild from R89 with exact actual Cataphract R91 full-body carrier and unchanged5994-vertex Torso/5686-vertex boots; source-world torso maximum error '+str(S['checks']['source_body_world_error_m'])+'m, versus R89 0.262845m. Existing actual lower neck extended on170vertices into unchanged original collar;1433 other head vertices/face/scalp exact. Original125mesh protection scoped to one neck, two rigs/24 original actions preserved,269original shaders/97packed images and ten material sets checked after reopen. Additional glove Twist bind retained; original40finger bases and calibrated saber/shield mounts preserved. Six static trial views and fresh saved-native mounted/unconcealed-neck views plus four compositions self-inspected. Guard failures preserved, no tolerances relaxed. Static carrier is separate; original Mameluke motion banks remain preserved but not connected/revalidated on this new carrier. Native '+S['scene_sha256']+'. Verified private Downloads backup. Native author verdict, full-action adaptation/clearance, gallery/bow audit/export/integration OPEN. No sprites/runtime/game/Steam/desktop/shared Cataphract modification/install.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 path=P/name;raw=path.read_text(encoding='utf-8');raw=raw.replace('`nR92 OPEN:','\nR92 OPEN:');path.write_text(raw+'\n'+line+'\n',encoding='utf-8')
path=shared/'WORK_LOG.md';raw=path.read_text(encoding='utf-8');corrected=raw.replace('`n2026-10-10 Sol CLAIM R92 private Mameluke:','\n2026-10-10 Sol CLAIM R92 private Mameluke:');assert path.read_text(encoding='utf-8')==raw;path.write_text(corrected+'\n'+line+'\n',encoding='utf-8')
board=shared/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw);parent=next(q for q in before['deliverables'] if q['id']=='X-MAMELUKE');item=next(q for q in parent['items'] if q['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==item['evidence'];new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before)
next(q for q in next(q for q in expected['deliverables'] if q['id']=='X-MAMELUKE')['items'] if q['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw;board.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,'-X','utf8',str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R92 protected static native, inspected review and verified private backup complete; author/motion review OPEN')
