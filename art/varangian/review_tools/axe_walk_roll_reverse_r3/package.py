import json,datetime,struct,shutil
from PIL import Image,ImageDraw
from common import *
x=json.loads((S/'manifest.json').read_text());c=json.loads((S/'checks.json').read_text());b=json.loads((S/'media_inputs.json').read_text());p=json.loads((S/'proof_receipt.json').read_text());v=json.loads((S/'video_receipt.json').read_text());visual=json.loads((H/'VISUAL_REVIEW.json').read_text())
assert sha(SOURCE)==SOURCE_SHA and sha(x['candidate'])==x['candidate_sha256']==c['candidate_sha256']==visual['candidate_sha256']
assert not c['failures'] and visual['inspected_native_frames']==122 and visual['inspected_banks']==b['banks'] and visual['inspected_proofs']==p['files']
for row in b['banks']+p['files']:assert sha(row['path'])==row['sha256']
assert set(v)=={'game','quarter'}
for row in v.values():
    assert sha(row['path'])==row['sha256'] and row['candidate_sha256']==x['candidate_sha256']
    data=Path(row['path']).read_bytes();i=data.index(b'mdhd');assert data[i+4]==0;scale,duration=struct.unpack_from('>II',data,i+16);samples=struct.unpack_from('>I',data,data.index(b'stsz')+12)[0];assert samples==180 and duration/scale==6
for view in ['front','side']:
    sheet=Image.new('RGB',(960,504),(183,190,196));draw=ImageDraw.Draw(sheet)
    for i,(stage,label) in enumerate([('before','R2 / rejected direction'),('after','R3 / 180 degrees from R2')]):
        im=Image.open(M/'proofs'/f'{stage}_{view}.png').convert('RGBA');assert im.size==(480,480);bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);sheet.paste(bg.convert('RGB'),(i*480,0));draw.text((i*480+6,484),label,fill=(15,15,15))
    sheet.save(M/f'comparison_{view}.jpg',quality=95,subsampling=0)
# Retain latest two compact sets R2/R3. Native rejected E remains preserved.
retired=json.loads((OLD/'REVIEW_RECEIPT.json').read_text())['selected_media']
for name,digest in retired.items():
    q=Path(name);assert q.resolve().is_relative_to((M.parent/'current_e').resolve()) and q.is_file() and not q.is_symlink();assert sha(q)==digest
(H/'RETIRED_E_MEDIA.json').write_text(json.dumps(dict(reason='Latest two compact derived reviews R2 and R3; original E scene/checks/logs and frozen media hashes preserved.',verified_files=retired),indent=2)+'\n')
for name in retired:Path(name).unlink()
removed=[]
for q in [M/'frames',M/'rgb']:
    assert q.resolve().is_relative_to(M.resolve()) and not q.is_symlink();files=[f for f in q.rglob('*') if f.is_file()];removed.append(dict(path=str(q),files=len(files),bytes=sum(f.stat().st_size for f in files)));shutil.rmtree(q)
record('media_cleanup.json',dict(removed=removed,retired_E_media_count=len(retired),kept='Previous rejected R2 and proposed R3 compact media, native editables outside disposable root.'))
helpers={f.relative_to(R).as_posix():sha(f) for f in H.glob('*.py')}
record('frozen_recipe.json',dict(candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=str(SOURCE),source_sha256=SOURCE_SHA,helpers=helpers,turn_degrees=180,author_approved=False))
receipt=dict(state='PROPOSED_COMPLETE_AXE_WALK_ROLL_REVERSE_R3_AUTHOR_PENDING',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=str(SOURCE),source_sha256=SOURCE_SHA,helpers=helpers,files={str(f):sha(f) for f in S.rglob('*') if f.is_file() and 'tmp' not in f.parts and f.name!='worker.json'},selected_media={str(f):sha(f) for f in M.rglob('*') if f.is_file()},videos=v,visual_review_sha256=sha(H/'VISUAL_REVIEW.json'),author_approved=False,changed='Only displayed weapon quaternion curves; exact180degree local shaft reversal from displayed R2, fixed grip/shaft/body/hands/cloth.',protected=dict(bones=c['protected_bones'],meshes=c['identical_mesh_payloads'],original_actions=c['original_actions_preserved'],maxima=c['maxima']),limits=c['limits']+visual['limits'],deployment='None')
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print('AXE_WALK_R3_PACKAGED',x['candidate_sha256'],flush=True)
