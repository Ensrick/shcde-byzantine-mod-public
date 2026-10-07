"""Record complete material review only after the agent inspects all phase sheets."""
import json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
assert sys.argv[1:]==['--all-phase-sheets-inspected']
m=json.loads((HERE/'manifest.json').read_text());checks=json.loads((HERE/'saved_checks.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(m['scene'])==m['sha256']==checks['sha256'];assert checks['samples']==313 and not checks['contact_hit_frames']
root=Path(m['raw_render_root'])/'review';views={};gifs=[]
for view in ('front_quarter','side','rear_quarter','sword_side'):
    receipt=json.loads((HERE/f'{view}_receipt.json').read_text());assert receipt['sha256']==m['sha256'] and len(receipt['frames'])==78
    gif=root/f'vanguard_javelin3_relaxed_idle_{view}_r103.gif';sheets=[root/f'qa_{view}_{i}.jpg' for i in range(1,11)];overviews=[root/f'all_phases_{view}_{i}.jpg' for i in (1,2)]
    assert gif.is_file() and all(p.is_file() for p in [*sheets,*overviews])
    views[view]=[{'path':str(p),'sha256':sha(p)} for p in [gif,*sheets,*overviews]];gifs.append(str(gif))
media={'sha256':m['sha256'],'state':'PROPOSED','author_review':'pending','material_renderer':'Cycles CPU, original sprite config and preset, six samples, 512x512, 13-degree elevation','visual_inspection':'All 78 phases in each of four views inspected through 40 phase sheets / eight complete phase mosaics (312 rendered poses). Slow look-around, modest coordinated motion, lowered shield and upright spare pair reviewed; no obvious new surface/material/framing discontinuity. Source timing retained. Original hands also inspected in opposite-side diagnostic views. Author review remains required.','gif_checks':'All 78 decoded phase pixels and durations independently verified by compose.py; 6500 ms per complete loop. Native game cadence remains separate.','views':views,'coverage_limit':'Sampled rendered phases and actual surface tests; not real-time playback, continuous collision, containment, universal anatomy certification or in-game acceptance.'}
(HERE/'media_review.json').write_text(json.dumps(media,indent=2)+'\n')
for count in (3,2,1):
    p=HERE/f'manifest_javelin{count}.json';record=json.loads(p.read_text());assert sha(record['scene'])==record['sha256']
    record['status']='PROPOSED; full three-javelin idle material review and saved checks complete; author review pending; no native migration/export/install.' if count==3 else 'Prepared reduced-count copy; complete separate material review pending; no export/install.'
    if count==3:record.update(checks='saved_checks.json',media_review='media_review.json',preview_gifs=gifs)
    p.write_text(json.dumps(record,indent=2)+'\n')
    if count==3:(HERE/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
path=AR/'CURRENT_REVIEW.json';current=json.loads(path.read_text());current['javelin_relaxed_idle_r103']={'scene':m['scene'],'sha256':m['sha256'],'rig':m['rig'],'action':m['action'],'kit':'javelin3','manifest':'javelin_idle_r103/manifest.json','body_source':'relaxed_idle_review','appearance_source':'javelin_sprint_r102','status':'PROPOSED; complete six-and-a-half-second relaxed look-around with upright spares and four-degree left shoulder carry correction. Original elbow/wrist/fist local pose and other body channels unchanged. Full four-angle material review and 313 saved samples complete; author review pending.','author_review':'pending','checks':'javelin_idle_r103/saved_checks.json','media_review':'javelin_idle_r103/media_review.json','preview_gifs':gifs,'installed_in_game':False,'native_export_migration_done':False};path.write_text(json.dumps(current,indent=2)+'\n')
print('R103 complete material review recorded; author approval pending.')
