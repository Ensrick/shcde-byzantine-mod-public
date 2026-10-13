"""Pin the complete inspected proposed axe idle; never author-approve it."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_a.json');m=read(O/'manifest_b.json');v=read(H/'VISUAL_REVIEW_A.json');ph=read(H/'PHASE_VISUAL_A.json');gr=read(O/'grip_regression.json');rr=read(O/'rigid_regression_c.json')
assert not m['failures'] and m['sampled_poses']==181 and len(gr['tests'])==len(rr['tests'])==7 and all(q['passed'] for q in gr['tests']+rr['tests'])
assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and len(v['opened_banks'])==24 and v['unique_native_frames_inspected']==270 and len(ph['opened'])==7
assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']==gr['candidate_sha256']==rr['candidate_sha256'];assert sha(R/b['source'])==b['source_sha256']
for mapping in [v['opened_banks'],ph['opened']]:
 for n,d in mapping.items():assert sha(R/n)==d,n
old=read(R/'art/varangian/review_tools/sword_combat_stagger_r6/REVIEW_RECEIPT.json')
for n,d in old['files'].items():assert sha(R/n)==d,n
for n,d in read(H/'SOURCES.json')['files'].items():assert sha(R/n)==d,n
render=read(O/'render_receipt_a.json');media=read(O/'media_receipt_a.json');videos=read(O/'video_receipt_a.json');assert set(render)==set(media)==set(videos)=={'game','quarter','side'}
for view,q in render.items():
 assert q['candidate_sha256']==media[view]['candidate_sha256']==videos[view]['candidate_sha256']==b['candidate_sha256'] and len(q['frames'])==len(media[view]['video_input_hashes'])==90
 for n,d in q['frames'].items():assert sha(O/'frames_a'/view/n)==d
 for n,d in media[view]['video_input_hashes'].items():assert sha(O/'video_inputs_a'/view/n)==d
 q=videos[view];assert q['frames']==180 and q['fps']==30 and q['size']==[420,480] and sha(O/q['file'])==q['sha256']
for stage in ['build_a','grip_regression','rigid_regression_c','check_b','proof_a','render_a','package_a','encode_a']:assert read(O/(stage+'_worker.json'))['state']=='COMPLETE'
ranges={'axe_elevation_deg':[min(q['sword_elevation_deg'] for q in m['rows']),max(q['sword_elevation_deg'] for q in m['rows'])],'edge_forward_dot':[min(q['axe_edge_forward_dot'] for q in m['rows']),max(q['axe_edge_forward_dot'] for q in m['rows'])],'protected_upper_world_error':max(q['protected_upper_world_error'] for q in m['rows']),'protected_prop_world_error':max(q['protected_prop_world_error'] for q in m['rows']),'minimum_actual_wrist_radial_clearance_m':min(q['axe_grip']['actual_wrist_radial_clearance_m'] for q in m['rows']),'maximum_relative_fist_error_m':max(q['axe_grip']['relative_skin_error_m'] for q in m['rows'])}
(H/'README.md').write_text('''# Varangian one-handed axe combat-ready idle R1 A

PROPOSED complete axe/shield idle, author verdict pending. Author: Do it after
selecting this action next. Use approved sword guard R6 body/quiet motion with
right leg forward, left leg back and normal fists/wrists. Sword motion approval
does not approve axe equipment. Historical axe rest/inspection approvals kept.

Rigid prop swap only: existing Cyril43 CC BY4.0 one-handed axe, exact native
mesh/materials, mounted to original hand with head raised and edge forward.
Entire rig action keys, source body/limbs/fingers/wrists, guarded joints,
shield/forearm hardware, outfit and fitted kinematic cloak stay source-exact.
No new cloth simulation. Original human-authored Quaternius Sword_Idle body
reference inspection retained with sparse-phase limits; no new axe donor claim.
All91 prepared R6 files reverified unchanged; current approval retained.

Seven actual geometry/shaft/edge/guard fixtures and seven rigid-grasp fixtures
pass. Complete positive seven-criterion native grasp atf0, exact relative fist/
digit/weapon invariance and actual wrist clearance through181 saved half-frame
poses. Named equipped triangle contacts/floor/feet/loop, complete asset payload
and source motion checks pass. Raw failed world signed-distance audit remains
frozen; INCIDENT.md explains its cap/seam sign errors and diagnostic adaptation.
These are local frozen-rig gates, not clinical or continuous collision proof.

All270 native game/quarter/side frames opened in24 chronological banks,
including closure; seven equipped/unobstructed arm/grip stills inspected.
CPU4-sample420x480 clips repeat the full3-second quiet loop twice at30fps.
No realtime video playback or independent review claimed. REVIEW_RECEIPT.json
pins actual candidate/source/check/native media and retained failure hashes.
No Downloads scratch, sprite/export/install/runtime/game/desktop changes.

- [Game angle](../../review/axe_combat_idle_r1/combat_game_a.mp4)
- [Quarter angle](../../review/axe_combat_idle_r1/combat_quarter_a.mp4)
- [Side angle](../../review/axe_combat_idle_r1/combat_side_a.mp4)
''')
progress=read(O/'progress.json');progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',unique_native_frames_inspected=270);(O/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
for p in H.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.md','.json']:p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
paths=[p for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json']+[O/b['candidate']]+[p for p in O.glob('*') if p.is_file() and p.suffix in ['.json','.log','.err','.jpg','.mp4']]+list((O/'proof_a').glob('*.png'))+[p for p in (O/'failures').rglob('*') if p.is_file()]
x={'state':'PROPOSED_COMPLETE_ONE_HAND_AXE_COMBAT_IDLE_AUTHOR_PENDING','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'prior_R6_files_verified':len(old['files']),'source_author_approval_sha256':sha(R/read(H/'SOURCES.json')['source_approval']),'native_grip_regression_tests':14,'native_sampled_poses':181,'native_inspected_frames':270,'opened_banks':24,'opened_stills':7,'motion_ranges':ranges,'videos':videos,'visual_self_review':v,'check_limits':m['limits']+['Complete positive enclosure atf0 is transferred only by proven frozen relative grasp geometry; raw world nearest-face sign failures retained separately.','Actual radial wrist clearance checks a centered shaft section; it is not general concave solid containment.'],'author_review':'PENDING axe-specific complete idle','deployment':'NONE; no sprites/install/runtime/game/desktop','observed_output_bytes':sum(p.stat().st_size for p in O.rglob('*') if p.is_file()),'files':{rel(p):sha(p) for p in sorted(set(paths))}}
(H/'REVIEW_RECEIPT.json').write_bytes((json.dumps(x,indent=2)+'\n').encode());print('AXE_COMBAT_REVIEW_RECEIPT_COMPLETE',ranges,flush=True)
