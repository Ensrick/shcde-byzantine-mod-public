"""Freeze the exact inspected leg-only revision without approving the full stance."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_stagger_r6'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_a.json');m=read(O/'manifest_a.json');v=read(H/'VISUAL_REVIEW_A.json');ph=read(H/'PHASE_VISUAL_A.json');leg=read(O/'leg_regression.json')
assert not m['failures'] and m['sampled_poses']==181 and len(leg['tests'])==12 and all(q['passed'] for q in leg['tests'])
assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and len(v['opened_banks'])==24 and v['unique_native_frames_inspected']==270 and len(ph['opened'])==5
assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']==leg['candidate_sha256'];assert sha(R/b['source'])==b['source_sha256']
for mapping in [v['opened_banks'],ph['opened']]:
 for n,d in mapping.items():assert sha(R/n)==d,n
old=read(R/'art/varangian/review_tools/sword_combat_guard_r5/REVIEW_RECEIPT.json')
for n,d in old['files'].items():assert sha(R/n)==d,n
for n,d in read(H/'DEPENDENCIES.json')['files'].items():assert sha(R/n)==d,n
render=read(O/'render_receipt_a.json');media=read(O/'media_receipt_a.json');videos=read(O/'video_receipt_a.json');assert set(render)==set(media)==set(videos)=={'game','quarter','side'}
for view,rr in render.items():
 assert rr['candidate_sha256']==media[view]['candidate_sha256']==videos[view]['candidate_sha256']==b['candidate_sha256'] and len(rr['frames'])==len(media[view]['video_input_hashes'])==90
 for n,d in rr['frames'].items():assert sha(O/'frames_a'/view/n)==d
 for n,d in media[view]['video_input_hashes'].items():assert sha(O/'video_inputs_a'/view/n)==d
 q=videos[view];assert q['frames']==180 and q['fps']==30 and q['size']==[420,480] and sha(O/q['file'])==q['sha256']
for stage in ['build_a','leg_regression','check_a','proof_a','render_a','package_a','encode_a']:assert read(O/(stage+'_worker.json'))['state']=='COMPLETE'
ranges={'blade_elevation_deg':[min(q['sword_elevation_deg'] for q in m['rows']),max(q['sword_elevation_deg'] for q in m['rows'])],'protected_upper_world_error':max(q['protected_upper_world_error'] for q in m['rows']),'protected_prop_world_error':max(q['protected_prop_world_error'] for q in m['rows']),'maximum_left_right_leg_crossing_pairs':max(q['leg_surface_crossings']['left_right_pairs'] for q in m['rows'])}
(H/'README.md').write_text('''# Varangian sword guard stagger R6 A

PROPOSED complete right-foot-forward stance, author verdict pending. Author:
"Let's try left leg back, right leg forward, sword is good". The sword pose has
scoped acceptance; the revised complete stance/idle remains pending. Other
eight complete-action approvals retain their scope. No sprites/install/game.

Only six existing native hip/knee/ankle control channels change from R5 A.
Left foot moves180mm back and right180mm forward, exchanging fore-aft positions.
Foot width, flat orientation and sole height retain their R5 targets. Pelvis,
torso, head, both arms, original wrists/fingers/fists/grips and all sword/shield/
cloak world transforms retain their source motion through the entire3-second
quiet loop. Native limb bounds, rest rig, assets, weights, UVs, shape payloads,
material nodes and packed images are unchanged. No new cloth solve; fitted
kinematic cloak and armpit key remain inherited.

The original inspected Quaternius/Vanguard references from R5 are retained as
context, with their sparse/source limits. This local leg reversal is no new
donor transfer or general anatomical certificate. All101 R5 receipt files
were reverified unchanged. Actual saved native leg refusal tests pass12 cases;
181 half-frame samples pass original assets/hands/grips/guard/contact/floor,
new reversed/planted feet, separate left/right leg surface and exact upper-body/
prop world preservation checks. Local triangle selections exclude mixed joint
transitions; surface pairs do not establish containment/continuous collision.

All270 native game/quarter/side frames opened in24 chronological banks, including
closure; five equipped/diagnostic stills opened. No realtime video inspection
or independent review claimed. Clips repeat the full3-second native cycle twice
at30fps,420x480. Exact scene/input/view/video hashes and limits are pinned in
REVIEW_RECEIPT.json. No Downloads scratch or game/desktop/runtime changes.

- [Game angle](../../review/sword_combat_stagger_r6/combat_game_a.mp4)
- [Quarter angle](../../review/sword_combat_stagger_r6/combat_quarter_a.mp4)
- [Side angle](../../review/sword_combat_stagger_r6/combat_side_a.mp4)
''')
progress=read(O/'progress.json');progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',unique_native_frames_inspected=270);(O/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
for p in H.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.md','.json']:p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
paths=[p for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json']+[O/b['candidate']]+[p for p in O.glob('*') if p.is_file() and p.suffix in ['.json','.log','.err','.jpg','.mp4']]+list((O/'proof_a').glob('*.png'))
x={'state':'PROPOSED_COMPLETE_REVERSED_STAGGER_AUTHOR_PENDING','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'prior_R5_files_verified':len(old['files']),'native_guard_tests':12,'native_sampled_poses':181,'native_inspected_frames':270,'opened_banks':24,'opened_stills':5,'motion_ranges':ranges,'videos':videos,'visual_self_review':v,'check_limits':m['limits']+['Left/right leg skin selections exclude mixed joint transitions; source-relative triangle crossing test, not continuous self-collision.','External dependency hashes captured after build/check/proof and reverified at final packaging; earlier dependency bytes not separately frozen.'],'author_review':'PENDING complete stance; R5 sword pose accepted','deployment':'NONE; no sprites/install/runtime/game/desktop','files':{rel(p):sha(p) for p in sorted(set(paths))}}
(H/'REVIEW_RECEIPT.json').write_bytes((json.dumps(x,indent=2)+'\n').encode());print('STAGGER_REVIEW_RECEIPT_COMPLETE',ranges,flush=True)
