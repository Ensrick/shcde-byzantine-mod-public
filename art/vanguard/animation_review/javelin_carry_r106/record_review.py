"""Record complete carry rechecks without extending the author's verdict."""
import json,hashlib,sys,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
assert sys.argv[1:]==['--all-phase-sheets-inspected']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
current_path=AR/'CURRENT_REVIEW.json';current=json.loads(current_path.read_text())
for kind,count,samples in [('walk',40,161),('sprint',20,81)]:
 m=json.loads((HERE/f'manifest_{kind}.json').read_text());c=json.loads((HERE/f'saved_checks_{kind}.json').read_text());assert sha(m['scene'])==m['sha256']==c['sha256'] and c['samples']==samples and not any(r['hits'] for r in c['rows'])
 root=Path(m['raw_render_root'])/'review';views={};gifs=[]
 for view in ('front_quarter','side','sword_side','rear_quarter'):
  r=json.loads((HERE/f'{kind}_{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and len(r['frames'])==count
  gif=root/f'vanguard_javelin3_{kind}_{view}_r106.gif';files=[gif,root/f'all_phases_{view}.jpg',*[root/f'qa_{view}_{i}.jpg' for i in range(1,math.ceil(count/8)+1)]];assert all(p.is_file() for p in files);views[view]=[{'path':str(p),'sha256':sha(p)} for p in files];gifs.append(str(gif))
 media={'sha256':m['sha256'],'state':'RECHECKED_FOLLOWUP','author_review':'Combined corrected-grip gait scene not separately reviewed; original gait and R105 grip individually approved.','visual_inspection':f'All {count*4} rendered phases across four complete current-material views inspected; corrected spare grasp retained and no new visible body/gear collisions found. Original complete body/action/fingers, shield and weapon angles preserved.','gif_verification':f'{count} decoded images per angle; {round(count*100/30)*10} ms review duration; pixels/timing checked by compose.py. Native cadence/export separate.','views':views,'coverage_limit':c['scope']}
 (HERE/f'media_review_{kind}.json').write_text(json.dumps(media,indent=2)+'\n');m.update(status='RECHECKED follow-up from approved gait and R105 spare grip; author review of combined scene and native export/install pending.',checks=f'saved_checks_{kind}.json',media_review=f'media_review_{kind}.json',preview_gifs=gifs);(HERE/f'manifest_{kind}.json').write_text(json.dumps(m,indent=2)+'\n')
 current[f'javelin_{kind}_grip_r106']={'scene':m['scene'],'sha256':m['sha256'],'rig':m['rig'],'action':m['action'],'manifest':f'javelin_carry_r106/manifest_{kind}.json','status':m['status'],'author_review':'not_separately_reviewed','checks':f'javelin_carry_r106/saved_checks_{kind}.json','media_review':f'javelin_carry_r106/media_review_{kind}.json','preview_gifs':gifs,'installed_in_game':False,'native_export_migration_done':False}
current_path.write_text(json.dumps(current,indent=2)+'\n');print('R106 walk/sprint full rechecks recorded; no new author approval or export/install.')
