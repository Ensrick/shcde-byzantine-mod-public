"""Pin exact inspected motion and source preservation; do not grant approval."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_guard_r5';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_a.json');m=read(O/'manifest_a.json');v=read(H/'VISUAL_REVIEW_A.json');ph=read(H/'PHASE_VISUAL_A.json');reg=read(O/'regression_a.json');leg=read(O/'leg_regression.json');assert not m['failures'] and m['sampled_poses']==181;assert len(reg['tests'])==23 and len(leg['tests'])==12 and all(q['passed'] for q in reg['tests']+leg['tests']);assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and len(v['opened_banks'])==24 and v['unique_native_frames_inspected']==270;assert len(ph['opened'])==5
assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']==reg['candidate_sha256']==leg['candidate_sha256'];assert sha(R/b['source'])==b['source_sha256']
for mapping in [v['opened_banks'],ph['opened']]:
 for n,d in mapping.items():assert sha(R/n)==d,n
old=read(R/'art/varangian/review_tools/sword_alert_natural_guard_r4/REVIEW_RECEIPT.json')
for n,d in old['files'].items():assert sha(R/n)==d,n
render=read(O/'render_receipt_a.json');media=read(O/'media_receipt_a.json');videos=read(O/'video_receipt_a.json');assert set(render)==set(media)==set(videos)=={'game','quarter','side'}
for view,rr in render.items():
 assert rr['candidate_sha256']==media[view]['candidate_sha256']==videos[view]['candidate_sha256']==b['candidate_sha256'];assert len(rr['frames'])==len(media[view]['video_input_hashes'])==90
 for n,d in rr['frames'].items():assert sha(O/'frames_a'/view/n)==d
 for n,d in media[view]['video_input_hashes'].items():assert sha(O/'video_inputs_a'/view/n)==d
 q=videos[view];assert q['frames']==180 and q['fps']==30 and q['size']==[420,480] and sha(O/q['file'])==q['sha256']
for stage in ['study','build_a','regression_a','leg_regression','check_a','proof_a','render_a','package_a','encode_a']:assert read(O/(stage+'_worker.json'))['state']=='COMPLETE'
ranges={'blade_elevation_deg':[min(q['sword_elevation_deg'] for q in m['rows']),max(q['sword_elevation_deg'] for q in m['rows'])],'elbow_flex_deg':[min(q['elbow_geometric_flex_deg'] for q in m['rows']),max(q['elbow_geometric_flex_deg'] for q in m['rows'])]}
(H/'README.md').write_text('''# Varangian combat-ready sword guard R5 A

PROPOSED complete motion preview; author quality verdict pending. Author called
R4 C "Better" and requested the sword point farther out and a combat-ready stance
like the Vanguard. R4 C's285 pinned receipt files remain unchanged. Other eight
action approvals retain their scope; no sprites/install/runtime/game/desktop.

The exact approved Vanguard R48 guard was compared in front/side views. Original
Quaternius CC0 Sword_Idle was inspected at three sparse phases/five views as body
reference. It has no fitted Varangian weapons; this is no full donor-motion or
direct retarget claim. SOURCE_REFERENCE.json pins actual sources/views/limits.

A keeps R4 C's original wrists/fingers/fists and palm sword mount. The right arm
uses the unchanged native shoulder/hinge/forearm controls, with elbow flex about
80deg and blade about66deg above horizontal. Old75..90deg upright blade style
is superseded by the author's forward-pointing request; mechanical arm limits
remain unchanged. Left-arm local pose/grip remains source-exact and follows body.

Feet are widened60mm total, left120mm forward and right60mm back. Hips lower35mm
and shift forward25mm; pelvis/spine distribute6deg forward lean with source head
gaze retained. Both feet keep their original flat orientation and sole height.
Existing calibrated native hip/knee/ankle controls and their frozen bounds are
used; no deform-limb rotation, calf axial twist or limb stretch is introduced.
Measured-rest/parent FK targets are refit through the complete quiet source loop,
not used to freeze the rest of the body. Keyed endpoints close exactly.

No geometry/material/weight/UV/finger changes or new wardrobe correction. The
inherited armpit key and fitted kinematic cloak are retained, without a new Cloth
solve. Named sampled equipment/garment contacts and original hand/gear payloads
pass181 saved half-frame samples. Actual native guard tests pass23 arm and12 leg
fixtures, including invalid/NaN requests without partial writes, off-axis knee
bypass, and muted/widened knee refusal. These local checks are not a universal
clinical/body certificate or containment/continuous-collision proof.

All270 unique native game/quarter/side frames were opened in24 chronological
banks, including closure. Five equipped/unobstructed stills were opened. Exact
candidate/input/inspection/video hashes and source preservation are pinned in
REVIEW_RECEIPT.json. Native banks were inspected; no realtime video playback or
independent reviewer is claimed. Author full-action approval remains pending.

- [Game angle](../../review/sword_combat_guard_r5/combat_game_a.mp4)
- [Quarter angle](../../review/sword_combat_guard_r5/combat_quarter_a.mp4)
- [Side angle](../../review/sword_combat_guard_r5/combat_side_a.mp4)
- [Elbow close-up](../../review/sword_combat_guard_r5/proof_a/elbow_unobstructed.png)

Clips repeat the native3-second loop twice at exact30fps. Generated review files
stay in the owned ignored project area; no Downloads scratch/export. The source
workbench refused that area's reference output and required a separately owned
case under art/reference_workflow; that routing refusal is retained. Actor/source
scenes were not altered by it.
''')
progress=read(O/'progress.json');progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',unique_native_frames_inspected=270);(O/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
# Stable LF helper payloads before hashing/row-only Git commit.
for p in H.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.md','.json']:p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
paths=[p for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json']+[O/b['candidate']]+[p for p in O.glob('*') if p.is_file() and p.suffix in ['.json','.log','.err','.jpg','.mp4']]+list((O/'proof_a').glob('*.png'))
x={'state':'PROPOSED_COMPLETE_COMBAT_READY_GUARD_AUTHOR_PENDING','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'prior_R4_files_verified':len(old['files']),'native_guard_tests':35,'native_sampled_poses':181,'native_inspected_frames':270,'opened_banks':24,'opened_stills':5,'motion_ranges':ranges,'videos':videos,'visual_self_review':v,'check_limits':m['limits'],'author_review':'PENDING','deployment':'NONE; no sprites/install/runtime/game/desktop','files':{rel(p):sha(p) for p in sorted(set(paths))}};(H/'REVIEW_RECEIPT.json').write_bytes((json.dumps(x,indent=2)+'\n').encode());print('COMBAT_REVIEW_RECEIPT_COMPLETE',ranges,flush=True)
