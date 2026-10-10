"""Bind review evidence and prepare row-owned commit; never export/install."""
import json,hashlib,datetime,subprocess
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(name):return json.loads((O/name).read_bytes())
def git_blob(spec):return subprocess.check_output(['git','show',spec],cwd=R)
def main():
 bank=read('fitting_manifest.json');audit=read('saved_audit.json');assert bank['trial']=='R146F'
 assert len(bank['sources'])==len(audit['sources'])==4
 for row in bank['sources']:
  assert sha(R/row['source'])==row['source_sha256'];assert sha(R/row['candidate'])==row['candidate_sha256']
  check=next(r for r in audit['sources'] if r['id']==row['id']);assert check['candidate_sha256']==row['candidate_sha256'] and check['passed'] and not check['failures']
  assert check['maximum_lance_distance_change_m']<.00001 and check['maximum_sling_root_gap_m']<.00001
  assert row['rigid_guide']=='R146_Rigid_Lance_Clock'
 for file in ('render_manifest.json','game_render_manifest.json','proof_render_manifest.json'):
  manifest=read(file)
  for row in manifest['actions']:
   expected=next(r for r in bank['sources'] if r['id']==row['id']);assert row['candidate_sha256']==expected['candidate_sha256']
 for row in read('before_manifest.json')['actions']:
  expected=next(r for r in bank['sources'] if r['id']==row['id']);assert row['source_sha256']==expected['source_sha256']
 media=[]
 for row in read('layout_manifest.json')['outputs']:
  for key in ('gif','decoded_phases','still'):
   hashkey={'gif':'gif_sha256','decoded_phases':'decoded_sha256','still':'still_sha256'}[key];assert sha(O/row[key])==row[hashkey];media.append(row[key])
  assert row['size_bytes']<5*1024*1024
 for row in read('extra_layout_manifest.json')['outputs']:
  assert sha(O/row['path'])==row['sha256'];media.append(row['path'])
  if 'decoded' in row:assert sha(O/row['decoded'])==row['decoded_sha256'];media.append(row['decoded'])
 for name in media:
  if name.endswith('.gif'):
   with Image.open(O/name) as im:
    duration=0
    for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
    assert duration==4000
 frozen=R/'art/border_rider/review/stowed_lance_r144/review_manifest.json'
 assert sha(frozen)=='44726bd81b548a73901330e2ea12e861f39d28402fc66d49a4b367751c5d452b'
 # Retain raw logs locally; publish bounded sanitized tails and exact hashes.
 diagnostics=[];dest=O/'diagnostics';dest.mkdir(exist_ok=True)
 for log in sorted((R/'art/varangian/_scratch/logs').glob('br_r146*')):
  if log.suffix not in ('.log','.err'):continue
  before=log.stat();raw=log.read_bytes();after=log.stat();assert before.st_mtime_ns==after.st_mtime_ns and before.st_size==after.st_size
  decoded=raw.decode('utf-8',errors='replace');tail='\n'.join(decoded.splitlines()[-200:])
  for spelling in (str(R),str(R).replace('\\','/')):tail=tail.replace(spelling,'<repo>')
  tail=tail.replace('C:\\Users\\danjo','<user>').replace('C:/Users/danjo','<user>')
  path=dest/(log.name+'.txt');path.write_text(tail+'\n',encoding='utf-8')
  diagnostics.append({'raw_log':log.relative_to(R).as_posix(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'mtime_ns':after.st_mtime_ns,'changed_during_collection':False,'sanitized_tail':path.relative_to(O).as_posix(),'sanitized_sha256':sha(path),'maximum_lines':200})
 (O/'diagnostics.json').write_text(json.dumps({'collected_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'logs':diagnostics,'raw_retained_locally':True},indent=2)+'\n',encoding='utf-8')
 old=read('reference_frame.json');old.setdefault('superseded_identification',old['visual_identification']);old['visual_identification']='Horse and reference rider face -Y; reference rear is +Y. Original static bones are diagnostic only. Captured rigid chest-clasp geometry is the final attachment authority; the earlier +X reference-torso hypothesis was wrong.'
 (O/'reference_frame.json').write_text(json.dumps(old,indent=2)+'\n',encoding='utf-8')
 result={'schema':'r146-shoulder-sling-review/1','date':'2026-10-10','status':'PROPOSED - author 3D review pending','candidate_trial':'R146F','change':'Full-length shoulder-slung lance with damped body-following motion, wrapped leather support and rigid native-clock node attachment. Original shooting/model/cloth/materials preserved.',
  'sources':[{'id':r['id'],'source':r['source'],'source_sha256':r['source_sha256'],'candidate':r['candidate'],'candidate_sha256':r['candidate_sha256'],'receipt':r['id']+'_receipt.json','receipt_sha256':sha(O/(r['id']+'_receipt.json'))} for r in bank['sources']],
  'fitting_manifest_sha256':sha(O/'fitting_manifest.json'),'saved_audit_sha256':sha(O/'saved_audit.json'),'matched_half_frames':sum(r['sampled_complete_half_frames'] for r in audit['sources']),'independent_hardware_horse_pairings':sum(r['independent_newgear_horse_pairings'] for r in audit['sources']),
  'maximum_rigid_distance_change_m':max(r['maximum_lance_distance_change_m'] for r in audit['sources']),'maximum_socket_gap_m':max(r['maximum_sling_root_gap_m'] for r in audit['sources']),
  'coarse_search':{'file':'measured_fitting_search.json','sha256':sha(O/'measured_fitting_search.json'),'sources':16,'matched_phases':400,'limitation':'Low-rate solver/shaft search only; final saved equipped dense audit covers four actions.'},
  'media':{name:sha(O/name) for name in media},'native_review':'Complete 4s forward stationary and rear riding loops, three low angles plus 30-degree game elevation, before/after source stills and actual encoded GIF phase sheets.',
  'self_review':{'reviewer':'Sol (ChatGPT Codex)','independent':False,'observations':'Inspected native proof views and the actual encoded standing-forward and moving-rear GIF phase sheets through draw, hold, release and recovery, including all three low views and 30-degree elevation. The full shaft stays above/outside the horse in these views; support moves with the shoulders and returns with the recovery. Shaft angle changes substantially as the rider turns rearward, rather than staying saddle-fixed. The two connecting ribbons remain visible in the closer side/rear views; author judgement of the fitting and sway remains pending. Original body, shot motion, cape and equipment appearance match the source comparison. This visual review samples the complete cycles; it is not independent or continuous physical validation.', 'inspected_media':['standing_aim_0_decoded_phases.jpg','moving_aim_4_decoded_phases.jpg','standing_aim_0_game_decoded.jpg','moving_aim_4_game_decoded.jpg','standing_aim_0_before_after.jpg','moving_aim_4_three_angles.jpg']},
  'preserved_r144_manifest_sha256':sha(frozen),'author_review':'pending','sprites_exported':False,'installed':False,'live_acceptance':'pending',
  'limitations':['Reconstructed straps and damped animation, not physical simulation or verified historical mechanism.','Finite surface tests and 25 independent horse poses do not establish arbitrary continuous collision freedom.','Four saved equipped candidates are audited; full visual loops cover standing_aim_0 and moving_aim_4. The other two saved candidates still need complete visual review.','Other12 equipped source copies, all game facings/variants, native layered compositor and final assignment/export remain open.','Original shooting/mounted source motion retained; R143 balance approval remains scoped to its original shown clip.']}
 recipes={p.name:sha(p) for p in sorted(O.iterdir()) if p.suffix in ('.py','.json','.md') and p.name not in ('review_manifest.json',)}
 result['recipes_and_evidence_sha256']=recipes
 (O/'review_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print('R146F evidence bound:',result['matched_half_frames'],'poses,',result['independent_hardware_horse_pairings'],'independent pairings; author review pending')
if __name__=='__main__':main()
