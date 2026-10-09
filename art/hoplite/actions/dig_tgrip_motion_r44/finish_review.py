"""Pin actual native review scope and update only owned Hoplite tracking fields."""
import copy,json,hashlib,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p);return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def write(p,v):
 data=(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8');tmp=p.with_name(p.name+'.r44.tmp');tmp.write_bytes(data);tmp.replace(p)
scene=OUT/'hoplite_tgrip_motion.blend';checks=json.loads((OUT/'saved_motion_checks.json').read_bytes());assert checks['passed'] and checks['sha256']==sha(scene)
for folder in ('motion_review_b','key_review'):
 m=json.loads((OUT/folder/'render_manifest.json').read_bytes());assert m['status']=='complete' and m['source_sha256']==sha(scene)
 for row in m['records']:
  for r in row['views'].values():assert sha(OUT/folder/r['image'])==r['sha256']
assert (OUT/'motion_4view.gif').is_file() and (OUT/'shared_human_body_bank.json').is_file()
native=json.loads((OUT/'motion_native.json').read_bytes());level=json.loads((OUT/'level_start.json').read_bytes());old=json.loads((OUT/'saved_motion_checks_a.json').read_bytes())
geometry={s:{'max_new_distal_skin_faces':max(len(r['actual_geometry'][s]['new_skin_faces_vs_original']) for r in checks['mesh_samples']),'max_selected_sleeve_coat_crossing_pairs':max(r['actual_geometry'][s]['coat']['crossing'] for r in checks['mesh_samples']),'max_selected_full_arm_shield_crossing_pairs':max(r['actual_geometry'][s]['full_arm_shield']['crossing'] for r in checks['mesh_samples'])} for s in 'lr'}
manifest={'schema':'hoplite_r44_level_tgrip_motion_review/1','status':'PROPOSED_EMPTY_STROKE_NATIVE_CHECKS_PASS_EQUIPMENT_AUTHOR_PENDING','scope':'New shovel from R43 AJ: complete preparation/insertion/lever/empty-lift/recovery trial only. No dirt-load/deposit, reverse fill, accepted bank, sprites or installation.',
 'source_reason':'Author explicitly requests animation from AJ and horizontal rear T crossbar, superseding previous static-only phase. This is authorization to develop, not approval.',
 'inputs':pin(H/'inputs.json'),'candidate':pin(scene),'native_motion':pin(OUT/'motion_native.json'),'saved_check':pin(OUT/'saved_motion_checks.json'),'builder':pin(H/'build_motion.py'),'checker':pin(H/'check_saved.py'),
 'level_start':pin(OUT/'level_start.blend'),'level_start_check':pin(OUT/'level_start_checks.json'),'preview':pin(OUT/'motion_4view.gif'),'native_video':pin(OUT/'motion_4view.mp4'),'video_receipt':pin(OUT/'video_receipt.json'),'game_preview':pin(OUT/'game_loop.gif'),'preview_receipt':pin(OUT/'motion_4view.json'),'render_manifest':pin(OUT/'motion_review_b/render_manifest.json'),'unobstructed_key_manifest':pin(OUT/'key_review/render_manifest.json'),'unobstructed_key_boards':pin(OUT/'key_review_board.json'),'right_grip_manifest':pin(OUT/'right_grips/render_manifest.json'),'left_grip_manifest':pin(OUT/'left_grips/render_manifest.json'),
 'review_bank':pin(OUT/'shared_human_body_bank.json'),'review_bank_status':'UNAPPROVED; receiver equipment/grip checks required',
 'fps':60,'duration_s':4.8,'frames':289,'full_half_checks':len(checks['rows']),'native_pose_checks_passed':checks['passed'],'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,
 'original_crossbar_tilt_deg':level['source_bar_tilt_deg'],'max_saved_crossbar_tilt_deg':max(r['crossbar_tilt_deg'] for r in checks['rows']),'blade_bottom_range_m':[min(r['blade_bottom'] for r in checks['rows']),max(r['blade_bottom'] for r in checks['rows'])],
 'left_contact_policy':'Underhand throughout; original40 fingers; at most8cm axial shaft travel toward upper hand and return, wrist tilt/turn within unchanged original caps. Entire hand/tool orientation is not frozen.',
 'right_contact_policy':'Overhand throughout at fixed end-bar center; original fingers, bounded tilt/turn with original anatomy caps. Actual finger/bar surface contact still open.',
 'source_preservation':'Original character meshes/rests/UVs/weights, native limb lengths/scales/translations, original40 fingers, sealed BOTH arm caps and positive forward wrist cone; source relative shield mount; fixed R43 hips and planted soft-knee legs.',
 'joint_check_scope':checks['scope'],'loop_error':checks['loop_error'],'failed_a_loop_error':old['loop_error'],'geometry_summary':geometry,'mesh_sample_count':checks['mesh_sample_count'],
 'failed_a':{'scene':pin(OUT/'hoplite_tgrip_motion_a.blend'),'native_motion':pin(OUT/'motion_native_a.json'),'saved_check':pin(OUT/'saved_motion_checks_a.json'),'archival_note':'Original reports retain the then-current canonical path; these exact failed bytes are archived at the scene path above.'},
 'same_agent_second_pass':True,'independent_review':False,'pixel_review':'Root opened all4 unobstructed cardinal views at preparation, insertion, lever, empty lift and exact recovery. Equipped/game sequence and neighborhoods reviewed as recorded in VISUAL_REVIEW.md.',
 'known_remaining':['Actual costume/skin-coat crossings remain; selected arms/shield and shield/coat samples are separately reported. No equipped pass.','Actual new shovel/finger wrap is unverified; center/role checks are limited evidence.','This first moving stroke has no soil load or lateral deposit. Complete dig/fill and game window retiming remain open.','Human bank is unapproved and must not be automatically promoted to other loadouts.'],
 'author_approved':False,'installed':False,'installed_dig_fill':'B4 unchanged'}
write(H/'manifest.json',manifest)
# Reclaim only a byte-identical generated save backup; failed A is kept separately.
removed=[]
for p in OUT.glob('*.blend1'):
 assert p.resolve().is_relative_to(OUT.resolve())
 tracked=subprocess.run(['git','ls-files','--error-unmatch','--',p.relative_to(ROOT).as_posix()],cwd=ROOT,capture_output=True)
 if tracked.returncode==0:continue
 duplicate=next((q for q in OUT.glob('*.blend') if q!=p and sha(q)==sha(p)),None)
 if duplicate:removed.append({'file':pin(p),'identical_preserved_file':pin(duplicate)});p.unlink()
partial=(OUT/'motion_review').resolve();assert partial.is_relative_to(OUT.resolve())
for p in partial.rglob('*.png'):
 if p.name=='f00001.png':continue
 assert p.resolve().is_relative_to(partial)
 tracked=subprocess.run(['git','ls-files','--error-unmatch','--',p.relative_to(ROOT).as_posix()],cwd=ROOT,capture_output=True)
 assert tracked.returncode!=0
 removed.append({'file':pin(p),'reason':'Interrupted failed-A render scratch; exact failed native scene and first-frame views preserved.'});p.unlink()
video_receipt=json.loads((OUT/'video_receipt.json').read_bytes());assert video_receipt['passed'] and video_receipt['sha256']==sha(OUT/'motion_4view.mp4')
for r in video_receipt['inputs']:
 p=(ROOT/r['path']).resolve();assert p.is_relative_to((OUT/'video_frames').resolve()) and sha(p)==r['sha256']
 assert subprocess.run(['git','ls-files','--error-unmatch','--',r['path']],cwd=ROOT,capture_output=True).returncode!=0
 removed.append({'file':pin(p),'reason':'Encoded unscaled composition scratch; source native frames, MP4 and exact input hashes retained.'});p.unlink()
write(H/'cleanup_receipt.json',{'scope':'Owned byte-identical backups, interrupted failed-A PNG scratch and encoded composition scratch only; AJ/current and failed native scenes plus all final native frames preserved.','removed':removed,'reclaimed_bytes':sum(r['file']['bytes'] for r in removed)})
authority_path=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(authority_path.read_bytes())
candidate={'revision':'R44 level T-grip moving trial','state':manifest['status'],'scene':manifest['candidate'],'verification':manifest['saved_check'],'preview':manifest['preview'],'media_manifest':manifest['render_manifest'],'mechanical_passed':True,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,'author_approved':False,'installed':False,'scope':manifest['scope']}
bank={'state':'UNAPPROVED_REVIEW_BANK_EQUIPPED_CLEARANCE_OPEN','source_scene':manifest['candidate'],'body_bank':manifest['review_bank'],'fps':60,'duration':4.8,'bones':65,'frames':289,'author_approved':False,'receiver_validation_required':True,'scope':manifest['scope']}
d.update(latest_request='2026-10-09: Try to animate from R43 AJ; rear T grip top parallel with ground.',dig_motion_status=manifest['status'],manifest=pin(H/'manifest.json'),verification=manifest['saved_check'],current_review_notes=(H/'README.md').relative_to(ROOT).as_posix(),current_dig_candidate=copy.deepcopy(candidate),current_motion=copy.deepcopy(candidate),current_arm_drive_study=copy.deepcopy(candidate),current_shared_dig_candidate=copy.deepcopy(bank),unapproved_reusable_body_source=copy.deepcopy(bank),unapproved_reusable_body_source_motion_verdict='PROPOSED_NATIVE_CHECKS_PASS; no author motion/equipment acceptance or game delivery.',preview=manifest['preview'],current_direction_review=manifest['render_manifest'],next_work='Author motion review; fix actual costume/hand-tool contacts. Add dirt load/deposit, reverse fill and approved human bank before sprite export or installation.',limitations=manifest['known_remaining'],active_full_motion_development={'state':manifest['status'],'source_scene':manifest['candidate'],'full_empty_stroke':True,'complete_loaded_dig_fill':False},latest_author_dig_correction={'date':'2026-10-09','type':'ANIMATE_FROM_AJ_LEVEL_T_BAR','scope':'New moving trial from R43 pose; T crossbar world horizontal throughout.'},author_feedback={'date':'2026-10-09','on':'R43 AJ new-shovel draft','quote':'Try to animate it from there, the shovel is oriented poorly in his hand. the rear T grip should have the top of the T parallel with the ground','verdict':'Development authorization; no motion approval yet'},current_grip_study={'state':'LEVEL_T_GRASP_ROLES_CHECKED_ACTUAL_SURFACES_OPEN','scene':manifest['candidate'],'scope':'LEFT underhand with8cm bounded axial station change; RIGHT overhand at end crossbar; original40 closed fingers. Full matrices may tilt/turn within original caps.'},accepted_detail_to_preserve='Non-dig approvals and original appearance/source anatomy; new shovel LEFT underhand and RIGHT overhand roles, horizontal T crossbar. R44 motion is pending author review.',active_contact_policy={'state':'NEW_TOOL_CONTACT_NOT_RELEASED','current_actual_contact_verified':False,'roles':'LEFT underhand / RIGHT overhand','left_max_axial_travel_m':.08,'right_contact_center_fixed':True,'source':d['active_contact_policy']['source']})
start=copy.deepcopy(candidate);start.update(frame=1,scope='Corrected horizontal-T initial pose, embedded in complete native moving trial; pose/contacts unapproved.');d['current_static_initial_pose']=start;d['current_static_study']=copy.deepcopy(start)
write(authority_path,d)
work=ROOT/'PROJECT_WORK_ITEMS.json';w=json.loads(work.read_bytes());hop=next(x for x in w['deliverables'] if x['id']=='U-HOP');dig=next(x for x in hop['items'] if x['id']=='U-HOP-02')
hop['current_parts']='Non-dig approvals/installed state preserved. R44 horizontal T-grip complete empty shovel stroke and reusable65-bone review bank;577 saved native full/half checks pass. Author verdict, costume/actual grip contacts and loaded dig/fill/game delivery remain open.'
dig['status']='open';evidence=' 2026-10-09 R44 moving trial: art/hoplite/actions/dig_tgrip_motion_r44/manifest.json; complete4.8s preparation/insertion/lever/empty-lift/recovery, world-horizontal T bar, native577 full/half checks pass and exact loop restored. LEFT underhand with8cm controlled axial travel; RIGHT overhand at fixed end-bar center; original fingers/caps/assets and hips/feet protected. Equipped coat/arm contacts remain refused. Four-angle/game previews and unapproved65-bone/289-frame bank supplied. No dirt-load/deposit, reverse-fill, approval/export/install; B4 unchanged.'
if evidence not in dig['evidence']:dig['evidence']+=evidence
write(work,w)
result='2026-10-09 Sol Hoplite R44 RESULT: Horizontal T bar corrected from26.95deg; complete4.8s empty arm shove/lever/lift/recovery and reusable65-bone review bank. All577 reopened full/half native checks pass, exact loop closure fixed, multi-angle equipped/unobstructed and game views pinned. LEFT underhand8cm axial motion/return and RIGHT overhand end bar; original fingers/caps/assets/hips/feet protected. Actual coat/arm and hand/tool contacts, loaded dig/fill and author verdict remain open. No game writes; B4 preserved. art/hoplite/actions/dig_tgrip_motion_r44/manifest.json'
decision='2026-10-09 Hoplite R44 animation direction: Author requests animation from R43 AJ and rear T crossbar parallel with ground. Supersedes the earlier static-only phase; does not constitute approval. Preserve new-tool underhand LEFT/overhand RIGHT roles and original native anatomy/fingers; bounded wrist tilt and8cm lower-hand shaft accommodation in this trial. Native review before full dig/fill, receiver transfer, export or installation.'
for p,line in ((ROOT/'WORK_LOG.md',result),(ROOT/'DESIGN.md',decision)):
 encoded=line.encode('utf-8')
 if encoded not in p.read_bytes().splitlines():p.open('ab').write(b'\n'+encoded+b'\n')
issues=ROOT/'ISSUES.md';before=issues.read_bytes();subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,check=True,capture_output=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
new={x.split(b'|')[1].strip():x for x in issues.read_bytes().splitlines() if own(x)};assert len(new)==2
lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
 if own(line):lines[i]=new[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
issues.write_bytes(b''.join(lines));print(json.dumps({'candidate':manifest['candidate'],'geometry':geometry,'checks':len(checks['rows']),'reclaimed_bytes':sum(r['file']['bytes'] for r in removed)},indent=2))
