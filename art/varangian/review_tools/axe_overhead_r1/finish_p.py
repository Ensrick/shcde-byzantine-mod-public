"""Pin complete inspected motion; preserve author pending and clothing-layer limits."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_p.json');m=read(O/'manifest_p.json');v=read(H/'VISUAL_REVIEW_P.json');ph=read(H/'PHASE_VISUAL_P.json');videos=read(O/'video_receipt_p.json');k=read(O/'kinematics_p.json');patch=read(O/'fitting_p.json');assert not m['failures'] and m['sampled_poses']==129;assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and len(v['opened_banks'])==18 and v['native_frames_inspected']==195;assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']
for source in [read(H/'SOURCES.json')['files'],read(R/'art/varangian/review_tools/axe_combat_idle_r1/REVIEW_RECEIPT.json')['files']]:
 for n,d in source.items():assert sha(R/n)==d,n
for mapping in [v['opened_banks'],ph['opened']]:
 for n,d in mapping.items():assert sha(R/n)==d,n
for view,q in videos.items():assert q['frames']==128 and q['fps']==30 and sha(O/q['file'])==q['sha256']
for stage in ['build_i','smooth_m','fit_p','check_p','proof_p','render_p','package_p','encode_p']:assert read(O/(stage+'_worker.json'))['state']=='COMPLETE'
limits=m['limits']+['All native65 frames in each of game/quarter/side opened as18 chronological banks; no real-time playback or independent visual review claimed.','Source cloak remains fitted kinematic cloth. Raw cloak/arm-joint garment crossings are retained in contacts and require separate physical clothing-layer review; no cloth-physics/complete-layer-clearance claim.','Action-specific shoulder bounds are mechanical reference-frame limits, not clinical ROM. All original local wrists/fingers and segment lengths preserved.','Small owned garment key changes10 vertices, max19.81mm world displacement; original mesh/weights/keys/materials unchanged.','Motion author verdict, sprite export, installation and game acceptance pending.']
(H/'README.md').write_text('''# Varangian one-handed axe overhead R1 P

Complete PROPOSED motion, author review pending. Full backswing, faster delivery,
body and right-foot step into strike, recovery to approved axe combat guard A.
Source wrists/fingers/fists and fixed native axe mount retained. Original fitted
forearm shield/hardware, outfit/team shaders and cloak appearance preserved.

Current source: approved axe idle A; independent sword R4 choreography checkpoint
and original CC0 Quaternius A/B native reference banks. The source references and
their actual inspection limits are in SOURCES/REFERENCE_A_VISUAL/REFERENCE_B_VISUAL.

Source-calibrated native shoulder/hinge/roll/leg controls, fixed segments, saved
control fidelity, pure normal fists, actual native grip/mounts, original asset
payload, feet/sole/floor/loop and chest-partition surfaces checked at129 saved
half-frame poses. Delivery shoulder/hinge controls smoothed; forearm pronation
aligns blade with hinge plane, without changing local wrist/fingers or slipping
the weapon. A small additive garment key changes10 source sleeve vertices by
at most19.81mm; original key payload and source geometry/weights retained.

IMPORTANT LIMIT: raw cloak/arm-joint garment layer crossings are still reported.
Chest/true-body partition checks do not prove complete cloth-layer clearance.
Cloak is inherited fitted kinematic cloth; no new Cloth simulation. Physical
clothing-layer fit remains open before export. See native contact rows, full
visual self-review and INCIDENT for exact coverage. No source approval is inferred
from numeric checks. Earlier failed scenes/helpers/logs/receipts remain frozen.

All195 native game/quarter/side frames (including closure) opened in18 banks.
Equipped and unobstructed arm phase stills inspected; no independent review or
real-time video playback claimed. Three420x480 native30fps MP4s repeat the whole
64-frame action twice (4.267s). Source182-file idle package and13 inputs unchanged.
No sprite/export/install/runtime/game/desktop work. No Downloads scratch.

- [Game angle](../../review/axe_overhead_r1/overhead_game_p.mp4)
- [Quarter angle](../../review/axe_overhead_r1/overhead_quarter_p.mp4)
- [Side angle](../../review/axe_overhead_r1/overhead_side_p.mp4)
''')
with (H/'INCIDENT.md').open('a') as out:out.write('''

Final source motion P: actual saved L had56.86deg jump at32.5 and inappropriate
blade delivery. M uses convex nine-tap control smoothing near delivery and
measured47.968deg forearm pronation to align blade with native hinge plane.
No local wrist/digit changes or prop slipping. Actual jump drops to13.61deg.
One residual contact phase35 involved four shirt triangles. Whole-cluster and
averaged-normal repairs failed and remain preserved. Native per-vertex search
P moved existing corrective vertex1654 outward3mm; full129-pose chest geometry
clears within the original25mm fitting bound, max19.81mm on10 vertices.

Contact classification audit: old >.85 sleeve cutoff called arm/joint blends
true body. Actual source skin weights distinguish the unchanged chest partition
at <=.01 deform-arm weight. Both raw layers and actual chest surfaces remain
reported. Raw cloak/joint-garment intersections are not declared physically
resolved; their fitting remains open before export. Original nine-sample audit
found zero chest pairs; final native checker covers all129 actual saved poses.
Self-review only, author motion verdict pending. REVIEW_RECEIPT pins final
actual-source/check/native-media evidence and all archived failures.
''')
paths=[p for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json']+[O/b['candidate']]+[p for p in O.glob('*') if p.is_file() and p.suffix in ['.json','.jpg','.mp4','.log','.err']]+list((O/'proof_p').glob('*.png'))+[p for p in (O/'failures').rglob('*') if p.is_file()]
r={'state':'PROPOSED_COMPLETE_ONE_HAND_AXE_OVERHEAD_AUTHOR_PENDING','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'approved_idle_files_verified':182,'native_sampled_poses':129,'native_inspected_frames':195,'opened_banks':18,'opened_stills':len(ph['opened']),'videos':videos,'native_motion':k,'native_joint_max_half_frame_step_deg':max(q['max_half_frame_step_deg'] for q in m['rows']),'garment_key':{'support_vertices':patch['support_vertices'],'maximum_world_displacement_m':patch['maximum_world_displacement_m']},'visual_self_review':v,'check_limits':limits,'physical_clothing_layer_fit':'OPEN: raw joint/cloth garment crossings; no fresh Cloth solve.','author_motion_review':'PENDING','deployment':'NONE','files':{rel(p):sha(p) for p in sorted(set(paths))},'canonical_helper_text_sha256':{rel(p):hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json'}}
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n');(O/'progress.json').write_text(json.dumps({'state':'COMPLETE_MOTION_SELF_REVIEW_AUTHOR_PENDING','candidate_sha256':b['candidate_sha256'],'cloth_layer_fit':'OPEN','native_frames_inspected':195,'source_preserved':True},indent=2)+'\n');print('OVERHEAD_COMPLETE_REVIEW_PINNED')
