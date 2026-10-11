"""Deliver inspected art, verify private backup, append only owned tracking evidence."""
from pathlib import Path
import json,hashlib,shutil,zipfile,copy,subprocess,sys
H=Path(__file__).resolve().parent;ART=H.parent;REPO=H.parents[2];SHARED=REPO.parent/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(n):return json.loads((H/n).read_text(encoding='utf-8'))
def write(n,v):
    p=H/n;assert not p.exists();p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
S,R,M,V=map(read,['scene_receipt.json','render_receipt.json','media_receipt.json','review_receipt.json'])
assert S['scene_sha256']==R['scene_sha256']==M['scene_sha256']==V['scene_sha256']==sha(S['scene'])
assert sha(S['source_scene'])==S['source_sha256'] and len(S['changes'])==10 and len(R['images'])==16
assert S['saved_and_reopened'] and S['geometry_uv_skin_pose_actions_head_neck_shield_horse_team_cloth_original_materials_images_exact']
assert V['reviewer']=='authoring agent, self-review' and V['author_review']=='pending'
assert {(r['path'],r['sha256']) for r in R['images']}=={(r['path'],r['sha256']) for r in V['native_images']}
for row in R['images']+M['outputs']:assert sha(row['path'])==row['sha256']
root=Path(S['scene']).parent
dest=Path('C:/Users/danjo/Downloads/Mameluke_R97_Leather_Belts_Gold_Chest_Review');dest.mkdir(exist_ok=False)
for name in ['native','before','review_dark','self_review_batches']:shutil.copytree(root/name,dest/name)
shutil.copy2(H/'README.md',dest/'README.md')
files=[dict(path=p.relative_to(dest).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(dest.rglob('*')) if p.is_file()]
for row in files:assert sha(dest/row['path'])==row['sha256']
write('gallery_receipt.json',dict(directory=str(dest),gallery=str(dest/'review_dark/index.html'),files=files,copied_member_hashes_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False))
archive=Path('C:/Users/danjo/Downloads/Mameluke_R97_Leather_Belts_Gold_Chest.zip');assert not archive.exists()
members=[(p,'recipe/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='package_receipt.json']
members.append((Path(S['scene']),'native/'+Path(S['scene']).name))
members += [(p,'gallery/'+p.relative_to(dest).as_posix()) for p in dest.rglob('*') if p.is_file()]
manifest=[dict(path=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in members]
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for path,name in members:z.write(path,name)
    z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],files=manifest,scope='Private static material-review candidate; existing asset licenses apply. Detailed bow source excluded. No runtime or public release.',author_review='pending',installed=False),indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in manifest:
        with z.open(row['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
write('package_receipt.json',dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,all_member_crc_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False))
line=('2026-10-11 Sol R97 RESULT / leather-centerpiece claim released: author requests leather scale belts and armor-colored chest centerpiece with gold trim. '
    'New private static native '+S['scene_sha256']+' changes ten body material copies only. Engraved strap original albedo/metallic/roughness restored on source leather texels; real metal fittings excluded. '
    'Medallion center takes selected actual lamellar armor finish; original relief rim uses gold for all ten variants, including otherwise silver-edged kits. All other R96 graphs/bindings and source textures unchanged. '
    'All125 meshes/UVs/skin,146 object/attachment states except declared torso material slot,3 rigs/poses,24 actions, all existing shaders and97 packed images guarded before save and after reopening. '
    'Sixteen actual native frames cover ten finish/trim close-ups, full/front/side/back and two game-density views. Exact preserved R96 frames reused by SHA for identical-camera/light/frame dark before-after review. '
    'All native views visually SELF-reviewed, not independent or author approval. Native gallery and CRC/SHA-verified private Downloads ZIP prepared; render-only bow cleaned and excluded from saved native/archive. '
    'Receipt private art/mameluke/design_r97/review_receipt.json. Corrected material author verdict pending; motion on static scale carrier, full teams/coats/loadouts/mounted bow banks, export/runtime/game remain OPEN. '
    'Original action bank retained, not connected/revalidated on static carrier. No shared Cataphract edit, sprites, install, game/Steam/desktop.')
for path in [ART/'DESIGN.md',ART/'TRACKER.md',ART/'CODEX_HANDOFF_2026-10-07.md',SHARED/'WORK_LOG.md']:
    assert line not in path.read_text(encoding='utf-8')
    with path.open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
board=SHARED/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw)
item=next(r for r in next(d for d in before['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[pos:]);assert old==item['evidence'] and line not in old
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+length:];expected=copy.deepcopy(before)
next(r for r in next(d for d in expected['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw;board.write_bytes(new.encode('utf-8'))
checks=[]
for args in [['--render'],[]]:
    result=subprocess.run([sys.executable,'-X','utf8',str(SHARED/'tools/project_work_items.py')]+args,cwd=SHARED,capture_output=True,text=True,encoding='utf-8')
    checks.append(dict(args=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr));print(result.stdout.strip());print(result.stderr.strip())
    assert result.returncode==0
write('tracking_receipt.json',dict(owned_evidence_only=True,all_statuses_and_other_rows_preserved=True,checks=checks))
print('R97 inspected material candidate and verified Downloads review/backup ready; author verdict pending.')
