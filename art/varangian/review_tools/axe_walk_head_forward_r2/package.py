"""Freeze actual inspected R2 clips; retire only owned reproducible media."""
import json,datetime,struct,shutil
from PIL import Image,ImageDraw
from common import *
x=json.loads((S/'manifest.json').read_text());checks=json.loads((S/'checks.json').read_text());inputs=json.loads((S/'media_inputs.json').read_text());proof=json.loads((S/'proof_receipt.json').read_text());videos=json.loads((S/'video_receipt.json').read_text());visual=json.loads((H/'VISUAL_REVIEW.json').read_text())
assert sha(SOURCE)==SOURCE_SHA and sha(x['candidate'])==x['candidate_sha256']==checks['candidate_sha256']==visual['candidate_sha256']
assert not checks['failures'] and visual['inspected_native_frames']==183 and visual['inspected_banks']==inputs['banks'] and visual['inspected_proofs']==proof['files']
for row in inputs['banks']+proof['files']:assert sha(row['path'])==row['sha256']
for view,row in videos.items():
    assert sha(row['path'])==row['sha256'] and row['candidate_sha256']==x['candidate_sha256']
    data=Path(row['path']).read_bytes();i=data.index(b'mdhd');assert data[i+4]==0;scale,duration=struct.unpack_from('>II',data,i+16);samples=struct.unpack_from('>I',data,data.index(b'stsz')+12)[0];assert samples==180 and duration/scale==6
for view in ['front','side']:
    sheet=Image.new('RGB',(960,504),(183,190,196));draw=ImageDraw.Draw(sheet)
    for i,(stage,label) in enumerate([('before','BEFORE / sideways axe head'),('after','AFTER / weapon turned in fixed grip')]):
        im=Image.open(M/'proofs'/f'{stage}_{view}.png').convert('RGBA');assert im.size==(480,480);bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);sheet.paste(bg.convert('RGB'),(i*480,0));draw.text((i*480+6,484),label,fill=(15,15,15))
    sheet.save(M/f'comparison_{view}.jpg',quality=95,subsampling=0)
# Keep the preceding E review plus current R2; retire compact B diagnostics only.
old=json.loads((OLD/'REVIEW_RECEIPT.json').read_text());retired=old['failed_diagnostic_media']
for name,digest in retired.items():
    p=Path(name);assert p.resolve().is_relative_to(M.parent.resolve()) and not p.resolve().is_relative_to((M.parent/'current_e').resolve()) and not p.resolve().is_relative_to(M.resolve()) and p.is_file() and not p.is_symlink();assert sha(p)==digest
(H/'RETIRED_B_MEDIA.json').write_text(json.dumps(dict(reason='Latest two compact derived review sets are E and R2; failed B editable scene/logs/receipts remain outside disposable media.',verified_files=retired),indent=2)+'\n')
for name in retired:Path(name).unlink()
removed=[]
for p in [M/'frames',M/'rgb']:
    assert p.resolve().is_relative_to(M.resolve()) and not p.is_symlink();files=[f for f in p.rglob('*') if f.is_file()];removed.append(dict(path=str(p),files=len(files),bytes=sum(f.stat().st_size for f in files)));shutil.rmtree(p)
record('media_cleanup.json',dict(removed=removed,retired_B_media_count=len(retired),kept='Previous rejected E compact review and proposed R2; all native scenes/failures/checks preserved separately.'))
helpers={p.relative_to(R).as_posix():sha(p) for p in H.glob('*.py')}
record('frozen_recipe.json',dict(candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=str(SOURCE),source_sha256=SOURCE_SHA,helpers=helpers,method=x['method'],turn_degrees=-90,author_approved=False))
receipt=dict(state='PROPOSED_COMPLETE_AXE_WALK_HEAD_FORWARD_R2_AUTHOR_PENDING',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=str(SOURCE),source_sha256=SOURCE_SHA,helpers=helpers,files={str(p):sha(p) for p in S.rglob('*') if p.is_file() and 'tmp' not in p.parts and p.name!='worker.json'},selected_media={str(p):sha(p) for p in M.rglob('*') if p.is_file()},videos=videos,visual_review_sha256=sha(H/'VISUAL_REVIEW.json'),author_approved=False,changed='Only displayed axe quaternion curves, constant -90degree local shaft roll; fixed grip origin and shaft line.',protected=dict(bones=checks['protected_bones'],meshes=checks['identical_mesh_payloads'],original_actions=checks['original_actions_preserved'],maxima=checks['maxima']),baseline_direction=checks['baseline_direction'],candidate_direction=checks['candidate_direction'],limits=checks['limits']+visual['limits'],deployment='None')
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('AXE_WALK_R2_PACKAGED',x['candidate_sha256'],flush=True)
