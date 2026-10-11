"""Package inspected native material variants; author acceptance remains open."""
from pathlib import Path
import json,hashlib,zipfile,sys,subprocess,copy
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());RR=json.loads((H/'render_receipt.json').read_text())
M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'review_receipt.json').read_text())
assert sha(S['scene'])==S['scene_sha256']==RR['scene_sha256']==M['scene_sha256']==V['scene_sha256']
assert sha(S['source_scene'])==S['source_sha256']
assert len(S['registry'])==10 and S['variant_sets_checked_after_reopen']==10
assert len(RR['rows'])==17 and len(M['outputs'])==11
assert V['all_native_frames_opened'] and V['all_compositions_opened']
for row in RR['rows']+M['outputs']:assert sha(row['file'])==row['sha256']
archive=Path('C:/Users/danjo/Downloads/Mameluke_R89_Scale_Finishes_Neck_Shoulders_Review.zip');assert not archive.exists()
files=[(p,'review/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='package_receipt.json']
files+=[(Path(S['scene']),'native/'+Path(S['scene']).name)]
files+=[(Path(row['file']),'native_frames/'+Path(row['file']).name) for row in RR['rows']]
manifest=[dict(path=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in files]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p,n in files:z.write(p,n)
 z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],files=manifest,author_review='pending',installed=False,
  scope='Private review backup only, inherited asset licenses retained; not a public asset package.'),indent=2))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for row in manifest:
  with z.open(row['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,
 all_member_crc_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2))
line='2026-10-10 Sol R89 SCALE METAL FINISHES native review: user says R88 is better and requests established metal colors with gold/silver trim plus neck/shoulder close-ups. Five inherited warm/blue-grey/dark-ruddy/muted-brass/charcoal finishes and both R41 trims saved in one packed ten-set material library; darker ruddy/gold default. Rider/horse metal, helmet/six eagle ornament regions, horse edging and matched hilt/scabbard/rings/bow-case lip use scoped material copies. Source authored wear, leather, normals/roughness/metallic and original crown/eagle/hilt masks retained. All '+str(S['checks']['meshes_exact'])+' meshes, original materials, two rigs/poses,24 original actions and attachments/visibility checked after save/reopen; all ten binding sets verified. Seventeen actual Cycles mounted/neck/shoulder proof frames and11 compositions self-reviewed; actual fitting observations in design_r89/review_receipt.json, no neck/shoulder geometry correction or clearance certification. Native '+S['scene_sha256']+'. Verified private Downloads ZIP. Author appearance verdict pending; fitting issues, full-action garment fit, team/loadout gallery, bow audit/export/runtime/game remain open. No game/Steam/desktop/source Cataphract mutation.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
board=shared/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw)
parent=next(z for z in before['deliverables'] if z['id']=='X-MAMELUKE');item=next(z for z in parent['items'] if z['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==item['evidence']
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+n:]
expected=copy.deepcopy(before);next(z for z in next(z for z in expected['deliverables'] if z['id']=='X-MAMELUKE')['items'] if z['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw
board.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,'-X','utf8',str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R89 native proof, inspected material library and review backup verified')
