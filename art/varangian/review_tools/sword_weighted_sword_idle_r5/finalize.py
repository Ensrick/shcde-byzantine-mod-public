"""Bind complete native review evidence and commit only owned pending-review rows."""
from pathlib import Path
import json, hashlib, subprocess, tempfile, sys
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
O=R/'art/varangian/review/sword_weighted_sword_idle_r5'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
m=read(O/'manifest_b.json');v=read(H/'VISUAL_REVIEW_B.json');media=read(O/'media_receipt_b.json');videos=read(O/'video_receipt_b.json')
assert not m['failures'] and m['sampled_poses']==169
assert v['state']=='COMPLETE_THREE_VIEW_SELF_REVIEW_AUTHOR_PENDING' and v['candidate_sha256']==m['candidate_sha256']
assert sha(O/m['candidate'])==m['candidate_sha256'] and sha(R/m['source'])==m['source_sha256']
assert read(O/'progress_b.json')['state']=='COMPLETE_MEDIA_READY_FOR_SELF_REVIEW'
for p,d in read(H/'FAILED_A.json')['preserved_artifacts'].items():assert sha(R/p)==d,p
for p,d in read(H/'DEPENDENCIES.json')['files'].items():assert sha(R/p)==d,p
for p,d in read(H/'CONTINUITY_REPAIR.json')['evidence'].items():assert sha(R/p)==d,p
files=[O/m['candidate'],R/m['source']]
for name in ['build_receipt_a.json','manifest_a.json','manifest_b.json','source_preservation_a.json','continuity_b.json','proof_receipt_b.json','render_receipt_b.json','media_receipt_b.json','video_receipt_b.json','progress_b.json']:
    files.append(O/name)
for p in read(O/'proof_receipt_b.json')['views']:
    assert sha(R/p['file'])==p['sha256'];files.append(R/p['file'])
assert len(v['inspected_banks'])==21
for view in ['game','quarter','side']:
    assert media[view]['native_frames']==84 and len(media[view]['banks'])==7
    for b in media[view]['banks']:
        p=O/b['file'];assert sha(p)==b['sha256']==v['inspected_banks'][p.relative_to(R).as_posix()];files.append(p)
    for p,d in media[view]['native_frame_hashes'].items():assert sha(O/'frames_b'/view/p)==d
    vid=videos[view];assert vid['candidate_sha256']==m['candidate_sha256'] and vid['fps']==30 and vid['encoded_frames']==168
    assert sha(O/vid['video'])==vid['sha256'];files.append(O/vid['video'])
    assert sha(O/media[view]['gif'])==media[view]['gif_sha256'];files.append(O/media[view]['gif'])
hand=max(max(x['pure_hand_skin_error_m'].values()) for x in m['rows'])
flex=[min(x['elbow_geometric_flex_deg'] for x in m['rows']),max(x['elbow_geometric_flex_deg'] for x in m['rows'])]
notes=f'''# Separate sword adjustment R5

PROPOSED motion, author review pending. Shield adjustment R4 B is3D-approved2026-10-10: "That's good, next"; exact approval and media in AUTHOR_SHIELD_APPROVAL_2026-10-10.json. Both original R2 motions remain rejected. This is the separate sword gesture; alert idle remains next.8/9 action approvals retained.

One supported sword lift: short quiet entry/preload, brisk lift14..24, brief hold24..36, slower lowering36..68, quiet return68..84. Native84 unique frames at30fps,2.8sec; videos show two full cycles168frames/5.6sec. [Game angle](../../review/sword_weighted_sword_idle_r5/sword_game_b.mp4), [quarter](../../review/sword_weighted_sword_idle_r5/sword_quarter_b.mp4), [side](../../review/sword_weighted_sword_idle_r5/sword_side_b.mp4).

Source fitted E: {m['source']}, SHA{m['source_sha256']}. New motion: art/varangian/review/sword_weighted_sword_idle_r5/{m['candidate']}, SHA{m['candidate_sha256']}. Neither accepted E nor shield B was rewritten. Original wrists/digits, left clavicle/arm and shield/grip/forearm strap remain; sword maintains its original palm-relative axial orientation and mount.

Human reference: original Quaternius CC0 UAL1 Idle_Loop supplies actual quiet torso/head rotation deltas. All16 UAL2 Idle_Shield_Loop reference times/five-view banks were reopened for coordination context. A fresh original UAL1 Sword_Idle audition was inspected across all11 sampled times/five views: quiet crouched combat guard, no equipped sword and no dedicated reseating gesture. Its open right-hand pose and crouch were not transferred. This deliberate sword lift is a bounded authored adaptation, not equipped mocap or mass simulation; SOURCE_REFERENCE.json pins actual clips/licenses/observations.

Actual saved169 integer/half-frame poses: original geometry/UVs/weights/masks/shape payload, node/link/default material fingerprints, packed images/rest/modes/hierarchy preserved.1018 left and993 right pure hand vertices match source within{hand:.9f}m in each hand frame. Actual right elbow flex{flex[0]:.2f}..{flex[1]:.2f}degrees, right wrist height excursion{m['wrist_z_excursion_m']*100:.2f}cm. Native planted legs/feet/floor and original gear/cloth mounts checked; loop seam{m['loop_seam_error']:.9f}matrix units. All named sampled contact counts no higher than source E; fitted shield hardware/body/hand, shield/body/cloth and both pure hand selections checked.

Original source contacts remain disclosed: sword/grasp arm497pairs, pommel/backing armor24pairs, pure left hand/bracer18pairs and hand/torso12pairs. Counts are actual triangle surface crossings; containment and continuous collision untested. Native saved legs are guarded, original local wrists/fingers and hand skin protected; added arms are not certified against a universal clinical anatomy envelope. Original fitted cloak follows chest kinematically, no fresh Cloth solve or mass-based weight simulation.

The first continuity checker incorrectly counted quaternion sign flips as357..359degree steps at19,19.5,48,49. Failed original169-pose manifest, checker, candidate and logs are frozen in FAILED_A.json. Independently reopening all169 native poses reproduced the signed-angle RED and compared shortest rotation arc against principal matrix trace; largest actual step2.609degrees, largest adjacent right-hand movement9.074mm. Corrected manifest_b.json reuses unchanged actual source/candidate contact/preservation rows from manifest_a.json and replaces only the erroneous continuity field. It does not claim a new contact rerun. No model, pose, guard threshold, wrist, or fitting changed. CONTINUITY_REPAIR.json binds the diagnosis; check_b_reproduction.py is a repeatable corrected recipe, not an additional executed contact test.

Single-agent self-review of all252 complete native game/quarter/side frames across21 chronological banks and12 equipped phases. Full equipped appearance visible; no apparent hand/prop separation or endpoint snap. Native banks provide temporal inspection, no independent real-time video playback claim. VISUAL_REVIEW_B.json and REVIEW_RECEIPT.json pin actual evidence and limitations. Numeric/self checks do not imply author motion acceptance. No sprites/export/install/runtime/audio/game/desktop changes.
'''
(H/'README.md').write_text(notes,encoding='utf-8')
files += [p for p in H.iterdir() if p.is_file() and p.name!='REVIEW_RECEIPT.json']
receipt={'state':'COMPLETE_SEPARATE_SWORD_ADJUSTMENT_AUTHOR_PENDING','candidate_sha256':m['candidate_sha256'],'source_sha256':m['source_sha256'],'files':{p.relative_to(R).as_posix():sha(p) for p in files},'numeric_scope':'Original actual169 saved contact/preservation/feet/skin rows on identical candidate, plus independently reopened169-pose principal rotation continuity diagnosis.','visual_scope':'Complete252 native three-view frames through21 chronological banks,12 equipped phase stills, single-agent self-review.','author_motion':'PENDING','approved_shield_motion':'R4 B retained unchanged','remaining':'Author sword gesture verdict, alert idle, other loadouts/variants/complete export/install/game acceptance.8/9 action approvals retained.','limits':m['limits']}
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
claim=(O/'claim.txt').read_text()
result='2026-10-11 Sol COMPLETE PREVIEW: separate weighty sword adjustment R5, brisk elbow-supported lift/brief check/slower lower, original wrists/fingers/left arm/shield fitting/weapon axial mount/native planted legs/outfit unchanged.169 actual saved contact/preservation poses show no contact increase over E. Failed quaternion signed-angle checker preserved; independent169-pose native diagnosis reproduces sign flips and passes principal2.609deg rotation steps without model/threshold changes. Complete252 native three-view frames/21 banks plus12 equipped phases self-reviewed, exact30fps168frame videos packaged. Shield R4 B approved and frozen; sword motion PROPOSED author pending, alert next,8/9 retained. Actual source/human-reference/check/media/limits in sword_weighted_sword_idle_r5/README.md and REVIEW_RECEIPT.json. No approved scene rewrite/export/install/runtime/game changes.'
check=R/'art/varangian/CHECKLIST_SWORD_SHIELD.md';oldrow=next(x for x in check.read_text().splitlines() if x.startswith('| 2 | Idle |'))
newrow='| 2 | Idle | B3 guard with breathing | Fixed E fist/wrist/connected shield fitting and [weighty shield R4 B](review_tools/sword_weighted_shield_idle_r4/README.md) approved; [separate sword R5](review_tools/sword_weighted_sword_idle_r5/README.md) lift/check/slower lower, original wrists/fingers/left shield arm/mounts retained.169 saved poses and complete native three-view cycle self-reviewed; contact/kinematic-cloth limits explicit | Fitting and shield gesture3D-APPROVED2026-10-10; sword R5 PROPOSED author pending;8/9 retained | Review separate sword gesture, then alert idle | [ ] |'
board=read(R/'PROJECT_WORK_ITEMS.json');item=next(i for d in board['deliverables'] for i in d.get('items',[]) if i['id']=='U-VAR-01');old=item['evidence'];new=old+' October11 separate weighty sword adjustment R5 complete preview: original wrists/digits/left arm/shield hardware and sword palm-relative axial orientation preserved on fitted E. Actual169 saved contacts/hand skin/native feet/source assets pass; signed quaternion false discontinuity preserved and independently reopened native principal-angle witness passes2.609deg without model changes. All252 native game/quarter/side frames across21 banks and12 equipped phases self-inspected; exact30fps168frame clips packaged. Source/reference/check/visual limitations and hashes in art/varangian/review_tools/sword_weighted_sword_idle_r5/README.md and REVIEW_RECEIPT.json. Sword motion PROPOSED author pending; shield R4 B approval retained, alert next,8/9 approvals unchanged. No export/install/runtime/game acceptance.'
app='| Varangian sword/shield separate weighty sword adjustment R5 | PROPOSED2026-10-11 author motion pending | candidate'+m['candidate_sha256']+'; original fitted E and approved shield B retained | [Complete native three-view review](review_tools/sword_weighted_sword_idle_r5/README.md), [receipt](review_tools/sword_weighted_sword_idle_r5/REVIEW_RECEIPT.json);252 native frames/21 banks and12 equipped phases self-inspected,169 saved contact/preservation plus independent169-pose continuity witness | Original hands/left arm/shield/weapon mounts preserved, contact/cloth limits explicit; alert next,8/9 retained, no export/install/game acceptance |'
t=Path(tempfile.mkdtemp(prefix='sword-idle-final-'));spec={'whole':[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()],'rows':[{'path':'WORK_LOG.md','text':'','replace':[[claim,result]]},{'path':'art/varangian/CHECKLIST_SWORD_SHIELD.md','text':'','replace':[[oldrow,newrow]]},{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]},{'path':'art/varangian/APPROVALS.md','after':None,'text':app}]}
(t/'spec.json').write_text(json.dumps(spec));(t/'message.txt').write_text('Varangian: package separate sword adjustment for author review\n\nAgent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable,str(R/'tools/git/rowcommit.py'),str(R),str(t/'spec.json'),str(t/'message.txt')],check=True)
for p,d in receipt['files'].items():assert sha(R/p)==d,p
print('COMPLETE_SWORD_ADJUSTMENT_COMMITTED_AUTHOR_PENDING',m['candidate_sha256'])
