"""Deliver inspected private candidate and backup; never imply author acceptance."""
from pathlib import Path
import copy, hashlib, json, shutil, subprocess, sys, zipfile
H=Path(__file__).resolve().parent
ART=H.parent;REPO=H.parents[2];SHARED=REPO.parent/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(name):return json.loads((H/name).read_text(encoding='utf-8'))
def write(name,obj):
    p=H/name;assert not p.exists(),p
    p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
S,R,P,M,V=map(read,['scene_receipt.json','render_receipt.json','proof_receipt.json','media_receipt.json','review_receipt.json'])
assert S['scene_sha256']==R['scene_sha256']==P['scene_sha256']==M['scene_sha256']==V['scene_sha256']==sha(S['scene'])
assert sha(S['source_scene'])==S['source_sha256']
assert S['saved_and_reopened'] and not S['installed'] and V['reviewer']=='authoring agent, self-review'
assert V['author_review']=='pending' and V['all31_native_images_visually_reviewed_via_composed_sheets']
assert len(R['images'])==20 and len(P['images'])==11
opened={(r['path'],r['sha256']) for r in V['native_images']}
assert len(opened)==31
for row in R['images']+P['images']:
    assert (row['path'],row['sha256']) in opened and sha(row['path'])==row['sha256']
for row in M['outputs']+read('proof_media_receipt.json')['outputs']:
    assert sha(row['path'])==row['sha256']
assert len(read('coverage_receipt.json')['derived_materials_checked'])==50
assert not read('shield_contact_check.json')['new_crossing_regressions']
assert S['all_protected_mesh_rig_pose_action_original_shader_texture_signatures_exact']
root=Path(S['scene']).parent
downloads=Path('C:/Users/danjo/Downloads/Mameluke_R95_Color_Correction_Review')
assert not downloads.exists();downloads.mkdir()
for name in ['native_palettes','proof_v2','proof_review','review_dark']:
    shutil.copytree(root/name,downloads/name)
shutil.copy2(H/'README.md',downloads/'README.md')
files=[dict(path=p.relative_to(downloads).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
       for p in sorted(downloads.rglob('*')) if p.is_file()]
for row in files:assert sha(downloads/row['path'])==row['sha256']
write('gallery_receipt.json',dict(directory=str(downloads),gallery=str(downloads/'review_dark/index.html'),
    files=files,scene_sha256=S['scene_sha256'],copied_member_hashes_verified=True,author_review='pending',installed=False))
archive=Path('C:/Users/danjo/Downloads/Mameluke_R95_Color_Shield_Correction.zip');assert not archive.exists()
members=[(p,'recipe/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file()
         and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='package_receipt.json']
members.append((Path(S['scene']),'native/'+Path(S['scene']).name))
members += [(p,'gallery/'+p.relative_to(downloads).as_posix()) for p in downloads.rglob('*') if p.is_file()]
# Preserve completed failed-job media as evidence, not as replacement gallery.
members += [(p,'failure/native_proof_v1/'+p.name) for p in (root/'proof').glob('*.png')]
manifest=[dict(path=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in members]
assert len({r['path'] for r in manifest})==len(manifest)
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for path,name in members:z.write(path,name)
    z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],files=manifest,
        scope='Private static native candidate backup. Existing asset licenses apply. Detailed bow source excluded. No runtime or public release.',
        author_review='pending',installed=False),indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in manifest:
        with z.open(row['path']) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==row['sha256']
write('package_receipt.json',dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,
    entries=len(manifest)+1,all_member_crc_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False))
line=('2026-10-11 Sol R95 RESULT / color-shield claim released: R94 author REJECTED (armor color unchanged; shield tilted inward). '
    'Frozen old native/reviews/receipts/ZIP preserved. R95 separate static candidate '+S['scene_sha256']+' restores R89 shield surface '
    'attitude about actual current palm socket (46.63 to13.49deg), without arm/wrist/fist/handle edits. Actual original metal map '
    'reflectance had diluted finish color;50 derived shaders give full metal color-region coverage while retaining wear/leather '
    'and all non-color PBR graph edges. Actual source-image baseline RED/candidate GREEN; all125 meshes/head normals/UVs/weights, '
    '3 rest rigs/poses,24 actions,269 original shaders and97 packed images exact within declared material-slot/shield-mount exceptions. '
    'Saved/reopened verification and static shield narrow-phase no-new-crossing check pass. All11 matched before/after proofs and20 '
    'ten-set native renders/17 dark-grey comparison sheets visually SELF-reviewed; not independent or author approval. R94 bow-import '
    'cleanup failed on Render Result after4 baselineframes, frozen failed script/logs/media retained; new ownership captured before '
    'render and cleanup passed through both complete actual render jobs. New Downloads native gallery and CRC/SHA-verified private ZIP. '
    'Receipt private art/mameluke/design_r95/review_receipt.json. R93 limited static head/neck approval preserved. '
    'Author color/shield verdict, motion carrier/all-action fit, full teams/coats/loadouts/bow banks, export/runtime/game OPEN. '
    'Original action bank retained, not connected or revalidated on static carrier. No shared Cataphract edit, install, game/Steam/desktop.')
for path in [ART/'DESIGN.md',ART/'TRACKER.md',ART/'CODEX_HANDOFF_2026-10-07.md',SHARED/'WORK_LOG.md']:
    assert line not in path.read_text(encoding='utf-8')
    with path.open('a',encoding='utf-8') as stream:stream.write('\n'+line+'\n')
board=SHARED/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw)
parent=next(r for r in before['deliverables'] if r['id']=='X-MAMELUKE')
item=next(r for r in parent['items'] if r['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[pos:]);assert old==item['evidence'] and line not in old
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+length:]
expected=copy.deepcopy(before)
next(r for r in next(r for r in expected['deliverables'] if r['id']=='X-MAMELUKE')['items']
     if r['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw
board.write_bytes(new.encode('utf-8'))
checks=[]
for args in [['--render'],[]]:
    result=subprocess.run([sys.executable,'-X','utf8',str(SHARED/'tools/project_work_items.py')]+args,
        cwd=SHARED,capture_output=True,text=True,encoding='utf-8')
    checks.append(dict(args=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    print(result.stdout.strip()[-1200:]);print(result.stderr.strip()[-1200:])
write('tracking_receipt.json',dict(owned_evidence_only=True,all_statuses_and_other_rows_preserved=True,checks=checks))
print('R95 corrected static gallery and verified private backup delivered; author review pending.')
