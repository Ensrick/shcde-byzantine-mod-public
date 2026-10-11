"""Bind the author's R97 approval to frozen native/media and register both styles."""
from pathlib import Path
import json,hashlib,subprocess,copy,shutil,sys
H=Path(__file__).resolve().parent;ART=H.parent;REPO=H.parents[2];SHARED=REPO.parent/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,data):
    assert not p.exists();p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
S=read(ART/'design_r97/scene_receipt.json');R=read(ART/'design_r97/render_receipt.json');G=read(ART/'design_r97/gallery_receipt.json');M=read(ART/'design_r97/media_receipt.json');P=read(ART/'design_r97/package_receipt.json')
assert sha(S['scene'])==S['scene_sha256']==R['scene_sha256']
assert sha(S['source_scene'])==S['source_sha256']
assert sha(P['archive'])==P['sha256']
for row in R['images']+M['outputs']:assert sha(row['path'])==row['sha256']
gallery=Path(G['gallery']);gallery_sha=sha(gallery)
assert gallery_sha==next(r['sha256'] for r in G['files'] if r['path']=='review_dark/index.html')
quote="Great, I like it, it looks good. Let's proceed with this as a variant"
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
approval=ART/'design_r97/AUTHOR_APPROVAL_2026-10-11.json'
write(approval,dict(date='2026-10-11',author_statement=quote,source_commit=head,scene=S['scene'],scene_sha256=S['scene_sha256'],gallery=str(gallery),gallery_sha256=gallery_sha,
    native_review_images=R['images'],existing_verified_backup=P,author_native_appearance_approved=True,authorized_as_armor_style_variant=True,
    scope='Shown R97 scale-mail appearance and material library accepted as an additional Mameluke armor style alongside lamellar. Static appearance approval only; unreviewed transferred motion, full team/loadout banks and game acceptance are separate.',
    armor_styles=['lamellar','scale_mail'],stats_changed=False,spawn_style_weights_assigned=False,installed=False))
actual=read(ART/'design_r96/lamellar_source_audit.json')['sources']
old=read(ART/'design_r41/manifest.json')['variants'];sources=[]
for row in actual:
    ref=next(r for r in old if r['finish']+'_'+r['trim']==row['key'])
    assert ref['candidate']==row['scene'] and ref['candidate_sha256']==row['sha256']
    assert sha(row['scene'])==row['sha256'];sources.append(dict(key=row['key'],scene=row['scene'],scene_sha256=row['sha256']))
records=[]
for style in ['lamellar','scale_mail']:
    for key,e in S['registry'].items():
        source=next(r for r in sources if r['key']==key) if style=='lamellar' else S
        record=dict(id='mameluke/'+style+'/'+key,armor_style=style,finish=e['finish'],trim=e['trim'],palette_key=key,
            scene=source['scene'],scene_sha256=source['scene_sha256'],appearance_status='author-approved',
            approval_reference='TRACKER.md: existing R41 appearance approval' if style=='lamellar' else 'design_r97/AUTHOR_APPROVAL_2026-10-11.json',
            motion_fit_validated_on_this_static_scene=False,installed=False)
        if style=='scale_mail':record.update(recipe_relative_to_unit='design_r97/scene_receipt.json',recipe_sha256=sha(ART/'design_r97/scene_receipt.json'),chest_rim='gold',belts='original leather')
        records.append(record)
assert len(records)==20 and len({r['id'] for r in records})==20
write(H/'approved.json',dict(schema_version=1,unit='mameluke',appearance_axes=dict(armor_style=['lamellar','scale_mail'],finish=['warm','blue_grey','ruddy','brass','charcoal'],trim=['gold','silver']),
    new_author_approval=str(approval),new_author_approval_sha256=sha(approval),appearance_style_spawn_weights=None,unit_default_and_stats_unchanged=True,
    appearances=records,next_gate='Separate protected scale motion carrier candidate, starting with relaxed idle and slow walk; full native gallery and mounted bow clock/layer audit before sprite/game integration.'))
write(H/'registration_receipt.json',dict(source_commit=head,approved_scale_scene_sha256=S['scene_sha256'],approval_sha256=sha(approval),registry_sha256=sha(H/'approved.json'),actual_sources_hash_verified=11,registered_appearances=20,armor_styles=2,
    all_previous_sources_unchanged=True,all_native_and_review_hashes_verified=True,no_new_native_or_backup_duplicate=True,installed=False))
copy_to=Path(G['directory'])/'AUTHOR_APPROVAL_2026-10-11.json';assert not copy_to.exists();shutil.copy2(approval,copy_to);assert sha(copy_to)==sha(approval)
line=('2026-10-11 Sol R97 AUTHOR APPEARANCE APPROVED / armor-style registration claim released: exact author quote: '+quote+'. '
    'Exact native '+S['scene_sha256']+' and gallery/media/backup hashes in private art/mameluke/design_r97/AUTHOR_APPROVAL_2026-10-11.json. '
    'Scale mail retained alongside lamellar as an additional appearance for the same Mameluke. New private art/mameluke/appearances/approved.json registers two styles x five finishes x two trims (20 appearances), source files hash-verified. '
    'Scale belts remain original leather; medallion center matches armor with gold rim on every trim. Existing model/material sources, lamellar motions, stats/defaults and all prior review evidence preserved; no armor-style spawn weights invented. '
    'Static headless source selector available; scale motion carrier/rest/walk validation, full eight-facing teams/coats/loadout gallery and mounted bow aim/gait/layer audit are the next gates. '
    'Historical pending receipts superseded only for this shown native appearance. Full unit acceptance remains OPEN; no sprite export/runtime/game/Steam/desktop/install.')
for path in [ART/'DESIGN.md',ART/'TRACKER.md',ART/'CODEX_HANDOFF_2026-10-07.md',ART/'VARIANT_CATALOG.md',SHARED/'WORK_LOG.md']:
    with path.open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (ART/'design_r97/README.md').open('a',encoding='utf-8') as f:f.write('\n## Author approval — 2026-10-11\n\nThe author approves this shown appearance and asks to keep it as a variant: “'+quote+'”. `AUTHOR_APPROVAL_2026-10-11.json` binds the exact native/gallery hashes. This supersedes the earlier pending appearance state; retained original receipts stay historical. `../appearances/approved.json` registers scale mail alongside lamellar. Next gate is native motion fit on a separate candidate, then the requested full variant/team gallery and bow audit before export/game.\n')
board=SHARED/'PROJECT_WORK_ITEMS.json';raw=board.read_bytes().decode('utf-8');before=json.loads(raw)
item=next(r for r in next(d for d in before['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old_text,length=json.JSONDecoder().raw_decode(raw[pos:])
assert old_text==item['evidence'];new=raw[:pos]+json.dumps(old_text+' '+line,ensure_ascii=False)+raw[pos+length:]
expected=copy.deepcopy(before);next(r for r in next(d for d in expected['deliverables'] if d['id']=='X-MAMELUKE')['items'] if r['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw;board.write_bytes(new.encode('utf-8'))
checks=[]
for args in [['--render'],[]]:
    r=subprocess.run([sys.executable,'-X','utf8',str(SHARED/'tools/project_work_items.py')]+args,cwd=SHARED,capture_output=True,text=True,encoding='utf-8')
    checks.append(dict(args=args,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr));print(r.stdout.strip());assert r.returncode==0,r.stderr
write(H/'tracking_receipt.json',dict(only_owned_evidence_appended=True,all_statuses_and_other_items_preserved=True,checks=checks))
print('Approved R97 exact source registered alongside lamellar: 20 appearance choices; existing assets untouched.')
