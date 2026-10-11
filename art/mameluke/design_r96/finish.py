"""Archive the inspected static material candidate; update only owned evidence."""
from pathlib import Path
import copy,hashlib,json,shutil,subprocess,sys,zipfile
H=Path(__file__).resolve().parent;ART=H.parent;REPO=H.parents[2];SHARED=REPO.parent/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(n):return json.loads((H/n).read_text(encoding='utf-8'))
def write(n,v):
    p=H/n;assert not p.exists();p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
S,R,M,V,A=map(read,['scene_receipt_v2.json','render_receipt.json','media_receipt.json','review_receipt.json','transfer_audit_final.json'])
assert len(R['images'])==45 and len(A['derived_scale_materials'])==50
assert len(A['independently_captured_source_graph_matches'])==30 and A['actual_appended_materials_checked']==80
assert len(A['effective_silver_materials'])==10 and S['gold_variant_all_material_graphs_and_bindings_identical']
assert S['scene_sha256']==R['scene_sha256']==M['scene_sha256']==V['scene_sha256']==A['scene_sha256']==sha(S['scene'])
assert sha(S['source_scene'])==S['source_sha256'] and S['saved_and_reopened'] and S['original_geometry_poses_grips_head_neck_actions_textures_shield_mount_exact']
assert V['reviewer']=='authoring agent, self-review' and V['author_review']=='pending' and not S['installed']
assert {(r['path'],r['sha256']) for r in R['images']}=={(r['path'],r['sha256']) for r in V['native_images']}
for row in R['images']+M['outputs']:assert sha(row['path'])==row['sha256']
root=Path(S['scene']).parent
downloads=Path('C:/Users/danjo/Downloads/Mameluke_R96_Lamellar_Matched_Scale_Review');assert not downloads.exists();downloads.mkdir()
for name in ['matched_native_v5','review_dark','self_review_batches']:shutil.copytree(root/name,downloads/name)
shutil.copy2(H/'README.md',downloads/'README.md')
files=[dict(path=p.relative_to(downloads).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(downloads.rglob('*')) if p.is_file()]
for row in files:assert sha(downloads/row['path'])==row['sha256']
write('gallery_receipt.json',dict(directory=str(downloads),gallery=str(downloads/'review_dark/index.html'),files=files,
    scene_sha256=S['scene_sha256'],copied_member_hashes_verified=True,author_review='pending',installed=False))
archive=Path('C:/Users/danjo/Downloads/Mameluke_R96_Lamellar_Finish_Transfer.zip');assert not archive.exists()
members=[(p,'recipe/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file()
    and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='package_receipt.json']
members.append((Path(S['scene']),'native/'+Path(S['scene']).name))
members += [(p,'gallery/'+p.relative_to(downloads).as_posix()) for p in downloads.rglob('*') if p.is_file()]
manifest=[dict(path=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in members];assert len({x['path'] for x in manifest})==len(manifest)
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for path,name in members:z.write(path,name)
    z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],files=manifest,
        scope='Private static native candidate. Existing asset licenses apply. Detailed bow source excluded. No runtime/public release.',
        author_review='pending',installed=False),indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in manifest:
        with z.open(row['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
write('package_receipt.json',dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,
    all_member_crc_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False))
line=('2026-10-11 Sol R96 RESULT / lamellar-match claim released: author REJECTS R95 as an appearance match to approved lamellar. '
    'All failed/prior natives, recipes, media, receipts and ZIPs preserved. Exact ten actual R41 lamellar sources hash-verified; '
    '80 helmet/shield/kit-trim materials appended directly, 30 source graph signatures independently captured by source probe match exactly; '
    '50 derived scale shaders take actual source plate/trim ramps, original wear normalization and actual roughness/metal finish; '
    'ten additional body/boot graphs apply the actual downstream R34 silver conversion that remains after legacy gold trim nodes. '
    'First-transfer native/recipe/partial media retained; incorrect silver frames excluded, original reference/gold frames reused only '
    'after exact source or protected geometry/selected shader-graph equivalence proof, '
    'with explicit original-atlas ornament/binding regions. Original relief maps retained. Separate R96 static native '+S['scene_sha256']+' '
    'saves/reopens with frozen R95 geometry/poses/grips, accepted R93 head/neck, shield mount, cloth/team features, all originals/action bank intact. '
    '45 native frames: ten actual lamellar close-ups, two reference mounted views, ten scale close-ups/full models/game-density proofs, '
    'front/side/back; matched lights/cameras/frame and dark-grey comparisons visually SELF-reviewed, not independent/author approval. '
    'Projection preparation failures retained; square canvas and vectorized projection verified against Blender with separate screen/depth bounds. '
    'Render-only bow cleanup passed actual renders, no detailed bow source in native/archive. Downloads R96 native gallery and CRC/SHA-verified '
    'private backup. Receipt private art/mameluke/design_r96/review_receipt.json. Author color verdict, all motion on static scale carrier, '
    'full teams/coats/loadouts/mounted bow banks, sprite export/runtime/game OPEN. Original retained action bank is not animation readiness. '
    'No shared Cataphract edit/install/game/Steam/desktop.')
for path in [ART/'DESIGN.md',ART/'TRACKER.md',ART/'CODEX_HANDOFF_2026-10-07.md',SHARED/'WORK_LOG.md']:
    assert line not in path.read_text(encoding='utf-8')
    with path.open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
board=SHARED/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw)
item=next(r for r in next(d for d in before['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[pos:]);assert old==item['evidence'] and line not in old
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+length:]
expected=copy.deepcopy(before)
next(r for r in next(d for d in expected['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw;board.write_bytes(new.encode('utf-8'))
checks=[]
for args in [['--render'],[]]:
    result=subprocess.run([sys.executable,'-X','utf8',str(SHARED/'tools/project_work_items.py')]+args,cwd=SHARED,capture_output=True,text=True,encoding='utf-8')
    checks.append(dict(args=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    print(result.stdout.strip()[-1200:]);print(result.stderr.strip()[-1200:])
write('tracking_receipt.json',dict(owned_evidence_only=True,all_statuses_and_other_rows_preserved=True,checks=checks))
print('R96 actual-reference candidate, review and verified private backup ready; author verdict pending.')
