"""Freeze a self-reviewed direct-source native candidate, keeping author QA open."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,copy
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
RR=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
B=json.loads((H/'regression.json').read_text(encoding='utf-8'))
assert B['rejected_RED'] and B['candidate_GREEN'] and len(B['rows'])==2
assert B['current_scene_sha256']==S['scene_sha256'] and B['failed_scene_sha256']==I['failed_sha256'] and B['fitted_source_sha256']==I['cataphract_sha256']
assert sha(S['scene'])==S['scene_sha256']==RR['scene_sha256']==M['scene_sha256']
assert sha(I['cataphract_scene'])==I['cataphract_sha256'] and sha(I['failed_scene'])==I['failed_sha256']
assert len(RR['rows'])==7 and len(M['outputs'])==7
assert S['reopened_checks']['donor_body_geometry_uv_weights_exact'] and S['reopened_checks']['donor_PBR_graphs_packed_texture_payloads_exact']
for row in RR['rows']+M['outputs']:assert sha(row['file'])==row['sha256']
(H/'review_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],
    self_review='All seven actual native mounted/rider frames and all seven compositions opened and inspected. Exact-Cataphract-fitted body proportions and complete leg armor; original Mameluke head/helmet/kit; matching horse scale surfaces. Matched R87b/current front comparison.',
    scope='Representative static steel body/horse with existing Mameluke head and trim. No all-action, all-variant, export or game certification.',
    fitted_source_identity_regression='Actual rejected native differs; saved candidate exactly matches Cataphract fitted body mesh/UV/weights. This is source identity, not an anatomy or motion acceptance test.',
    author_review='pending',installed=False),indent=2),encoding='utf-8')
archive=Path('C:/Users/danjo/Downloads/Mameluke_R88_Cataphract_Fitted_Scale_Review.zip');assert not archive.exists()
files=[(p,'review/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='package_receipt.json']
files+=[(Path(S['scene']),'native/'+Path(S['scene']).name)]
files+=[(Path(row['file']),'native_frames/'+Path(row['file']).name) for row in RR['rows']]
manifest=[dict(path=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in files]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for p,n in files:z.write(p,n)
    z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],fitted_donor_sha256=I['cataphract_sha256'],files=manifest,
        scope='Private packed-native review backup, inherited asset licenses retained; not a public asset package.',author_review='pending',installed=False),indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in manifest:
        with z.open(row['path']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(archive),sha256=sha(archive),entries=len(manifest)+1,
    bytes=archive.stat().st_size,all_member_crc_and_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2),encoding='utf-8')
line='2026-10-10 Sol R88 DIRECT CATAPHRACT FITTED SCALE native review candidate: author REJECTS R87b distorted proportions. Frozen R87b native/media/verified ZIP and10ea66c preserved. Actual approved Cataphract R91 fitted Torso/boots geometry, topology, UVs, weights, existing glove mask and original worn PBR graphs/packed texture bytes reused EXACTLY; no raw landmark fitting, sculpting or reweighting. Actual shared weighted rest frames compatible within2e-6, despite five Mameluke-specific IK controls/different forearm control parent. Original Mameluke head/helmet/turban/fists/grips/sash/equipment/horse geometry/actions/rigs protected after save/reopen. Identical base horse mesh; exact matching Cataphract R91 scale shaders on six existing horse armor slots including saddle underlap. Seven actual native Cycles mounted/rider proof frames and matched R87b/current front comparison self-reviewed. Native '+S['scene_sha256']+'. Verified private Downloads review ZIP. Static representative steel body/horse only; author verdict PENDING, full-action garment fit, finish/team/loadout propagation/gallery/bow audit/export/runtime/install OPEN. No game/desktop/source Cataphract mutation.'
for n in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
    with (P/n).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
def find(z):
    if isinstance(z,dict):
        if z.get('id')=='X-MAMELUKE-01':return z
        for v in z.values():
            hit=find(v)
            if hit:return hit
    elif isinstance(z,list):
        for v in z:
            hit=find(v)
            if hit:return hit
p=shared/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes().decode('utf-8');before=json.loads(raw);row=find(before);assert row
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence']
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+n:]
expected=copy.deepcopy(before);find(expected)['evidence']+=' '+line;assert json.loads(new)==expected
assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,'-X','utf8',str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R88 native, media and private ZIP verified',len(manifest)+1)
