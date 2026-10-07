"""Record exact candidate/media hashes only after complete visual inspection."""
import json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
assert not (HERE/'rejection.json').exists(), 'Do not regenerate review metadata over an author rejection.'
assert not (HERE/'approval.json').exists(), 'Do not regenerate proposal metadata over an author approval.'
assert sys.argv[1:]==['--all-phase-sheets-inspected'];m=json.loads((HERE/'manifest.json').read_text());c=json.loads((HERE/'saved_checks.json').read_text());assert m['sha256']==c['sha256'] and c['samples']==313 and not any(r['hits'] for r in c['rows']);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(m['scene'])==m['sha256']
root=Path(m['raw_render_root'])/'review';views={};gifs=[]
for view in ('front_quarter','side','sword_side','rear_quarter'):
    r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and len(r['frames'])==78
    gif=root/f'vanguard_javelin3_relaxed_idle_{view}_r105.gif';files=[gif,*[root/f'qa_{view}_{i}.jpg' for i in range(1,11)],*[root/f'all_phases_{view}_{i}.jpg' for i in (1,2)]];assert all(p.is_file() for p in files);views[view]=[{'path':str(p),'sha256':sha(p)} for p in files];gifs.append(str(gif))
grips=[]
for label in ('baseline','corrected'):
    receipt=json.loads((HERE/f'grip_{label}_receipt.json').read_text());assert len(receipt)==3
    for r in receipt:
        assert r['sha256']==(m['baseline_sha256'] if label=='baseline' else m['sha256']);p=Path(r['path']);assert p.is_file();grips.append({'label':label,'view':r['view'],'path':str(p),'sha256':sha(p),'shield_hidden_for_diagnostic':r['shield_hidden_for_diagnostic']})
media={'sha256':m['sha256'],'state':'PROPOSED','author_review':'pending','visual_inspection':'All 312 rendered phases across four complete current-material views inspected through 40 sheets and eight mosaics. Six same-camera baseline/candidate grip images inspected, including unobstructed palm and top views. Both spare shafts moved into the unchanged cupped hand. Original whole idle, arm, wrist, shield and spare orientations retained. Author verdict still required.','gif_verification':'78 decoded phases per angle, 6500 ms duration and composed pixels checked; native game timing separate.','renderer':'Cycles CPU, original sprite-config lighting, 512x512 six samples; grips 800x800 sixteen samples.','views':views,'grip_comparison':grips,'coverage_limit':c['scope']}
(HERE/'media_review.json').write_text(json.dumps(media,indent=2)+'\n')
m.update(status='PROPOSED corrected spare palm placement; saved checks and four-view complete material review ready; author review pending; no export/install.',checks='saved_checks.json',media_review='media_review.json',preview_gifs=gifs,allowed_changed_quaternion_paths=[])
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=AR/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_relaxed_idle_r105']={'scene':m['scene'],'sha256':m['sha256'],'rig':m['rig'],'action':m['action'],'kit':'javelin3','manifest':'javelin_palm_r105/manifest.json','baseline':'javelin_relaxed_idle_r104 (REJECTED)','status':m['status'],'author_review':'pending','checks':'javelin_palm_r105/saved_checks.json','media_review':'javelin_palm_r105/media_review.json','preview_gifs':gifs,'installed_in_game':False,'native_export_migration_done':False,'follow_up':'After author review, apply spare translations to R101/R102 and reduced-count kits, recheck complete actions.'};p.write_text(json.dumps(current,indent=2)+'\n');print('R105 full review recorded; author approval pending.')
