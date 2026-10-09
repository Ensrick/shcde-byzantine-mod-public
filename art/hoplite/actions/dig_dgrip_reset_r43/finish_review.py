"""Record exact static scope; preserve unrelated tracking and reclaim owned scratch."""
import copy,hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):
    p=Path(p);return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
scene=H/'out/fresh_end_grip_aj.blend';checks=H/'out/saved_aj_pose_checks.json'
check=json.loads(checks.read_bytes());assert check['passed'] and check['sha256']==sha(scene)
for folder in ('review_aj','unobstructed_aj','grips_aj'):
    m=json.loads((H/'out'/folder/'render_manifest.json').read_bytes())
    assert m['status']=='complete' and m['source_sha256']==sha(scene)
    for row in m['records']:
        for im in row['views'].values():assert sha(H/'out'/folder/im['image'])==im['sha256']
recipe=json.loads((H/'out/fresh_end_grip_aj.json').read_bytes());r=recipe['winner']
geo=check['actual_geometry']
summary={s:{'new_distal_skin_faces':len(geo[s]['new_skin_faces_vs_original']),
            'selected_sleeve_coat_crossing_pairs':geo[s]['coat']['crossing'],
            'selected_full_arm_shield_crossing_pairs':geo[s]['full_arm_shield']['crossing']} for s in 'lr'}
manifest={'schema':'hoplite_r43_new_shovel_static_review/1','status':'UNAPPROVED_STATIC_POSE_DRAFT_GRASP_AND_COSTUME_FIT_OPEN',
    'scope':'ONE fresh starting-pose draft only. No accepted animation, end pose, dig/fill bank, sprite export or installation.',
    'source_model':'Author supplied shovel-low-poly.zip; actual FBX has a T crossbar, not a D loop. PCA normalization is uniform 1.12m.',
    'new_shovel':pin(H/'source/model/shovel/Shovel.fbx'),
    'author_reference':pin(H/'author_markers.json'),
    'reference_mapping':'1 LEFT profile; 2 diagonal front slightly from RIGHT; 3 RIGHT profile. Green LEFT heel/knee/hip, yellow LEFT hand/elbow/shoulder, blue RIGHT hand/elbow/shoulder, red RIGHT heel/knee/hip. Hidden landmarks are author estimates.',
    'reference_provenance':'Three author-provided generated blank-background views, derived from garden photograph; not calibrated simultaneous photographic cameras.',
    'candidate':pin(scene),'recipe':pin(H/'out/fresh_end_grip_aj.json'),'builder':pin(H/'build_pose.py'),
    'saved_pose_check':pin(checks),'checker':pin(H/'check_saved_aj.py'),
    'preview':pin(H/'out/fresh_stance_4view_aj.png'),'preview_receipt':pin(H/'out/fresh_stance_4view_aj.json'),
    'unobstructed_preview':pin(H/'out/arms_4view_aj.png'),'render_manifest':pin(H/'out/review_aj/render_manifest.json'),
    'unobstructed_render_manifest':pin(H/'out/unobstructed_aj/render_manifest.json'),
    'grip_render_manifest':pin(H/'out/grips_aj/render_manifest.json'),
    'native_mechanical_passed':True,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,
    'measured_grasp_axis_errors_deg':r['contact_axis_fit'],
    'geometry_summary':summary,'blade_bottom_z_m':r['blade_bottom_z'],
    'preserved':'Original character geometry/rests/UVs/weights, native limb lengths and translations/scales, 40 closed fingers, frozen BOTH arm limits, source-relative clavicle caps and spine-relative shield mount.',
    'added_protection':'Explicit positive hand-finger-axis/forearm dot >=cos(30deg), checked before save and after reopen. Original asin wrist projections alone can accept a backward hand; original policy files are unchanged.',
    'same_agent_second_pass':True,'independent_review':False,
    'pixel_review':'Root opened four equipped native cardinal views, four shield-hidden views, diagonal front/right and grip closeups. Native pixels only; boards add label margins without scaling.',
    'remaining':['RIGHT distal sleeve/skin versus coat crossings remain refused; no equipment acceptance.',
        'Actual tube/finger contact remains open: declared socket equality and 17.51deg LEFT / 10.11deg RIGHT axis fits do not certify contact.',
        'Side-profile shovel pitch remains steeper than supplied reference; alternate AK reaches forward but leaves blade17.3cm high and is not current.',
        'Do not infer safe moving arcs from static near-cap wrist/supination values. Finish pose/refit first, then arm-led insertion, lever, loaded lift, toss and recovery.'],
    'author_approved':False,'installed':False,'current_motion':None,'accepted_shared_bank':None}
write(H/'manifest.json',manifest)
readme='''# R43 fresh shovel and marked-reference pose

Current saved draft: `out/fresh_end_grip_aj.blend`. Read `manifest.json` before continuing.
This is ONE unapproved static starting-pose study. Costume and actual grasp contacts remain OPEN.
No animation, shared accepted human action, sprites or installation was produced.

The author explicitly discarded the old shovel, pose and animation. The new FBX is a T-grip shovel.
Only character assets, original closed fingers and immutable anatomy calibration come from p14;
the body is rebuilt from the native rest skeleton, with no old dig pose/action transfer.
The old p14 approval remains historical and is retired as the active new-shovel starting pose.

Reference order: 1 left, 2 diagonal front from right, 3 right. Green left leg; yellow left arm;
blue right arm; red right leg. Leg dots are heel/knee/hip, arm dots hand/elbow/shoulder.
The author supplied hidden landmark positions. `author_markers.json` preserves all36 centroids and source hashes.
These are author-provided generated views, not a calibrated photogrammetry reconstruction.

`build_pose.py` is the complete standalone native authoring recipe. Initialize original anatomy on
untouched p14, rebuild body and soft planted legs, fit reference-compatible native elbow planes,
keep LEFT underhand and RIGHT overhand on the end crossbar, then fit the new tool between closed fists.
`check_saved_aj.py` reopens exact bytes and verifies source character/fingers, both original arm policies,
signed forward wrist cone, declared sockets, soles, knees and back-shield mount.
Its `passed` field means POSE CHECKS ONLY. It explicitly reports equipment and grasp fit as false/unverified.
All other frozen helper/profile/source files remain unchanged.

Opened native production views: `out/fresh_stance_4view_aj.png`, `out/arms_4view_aj.png`,
`out/review_aj/front34/f00001.png` and `out/grips_aj/` (shield hidden for grip inspection).
References, actual scene hashes, render recipe and scope are pinned in the manifest.
No palm-facing scalar, matching socket matrices or numeric policy pass proves a physical grip.

Next small chunk: correct remaining RIGHT costume intersections and actual finger/tube surfaces,
then resolve the steep side-profile shovel slope against all3 supplied views. Do not start motion
or transfer to another model from this draft. Original installed B4 remains unchanged.
'''
(H/'README.md').write_text(readme,encoding='utf-8')
(H/'CHANGES.txt').write_text('1. New downloaded T-grip shovel and three marked author references.\n2. Fresh native body/legs and reference-led elbow/hand placement; no old motion transfer.\n3. Added signed forward-wrist rejection; original joint limits/fingers/assets unchanged.\n4. Exact saved-scene checks, native four-view/diagonal/grip reviews, and open costume/grasp findings.\n5. Retired stale active dig/motion pointers; reclaimed old backups and owned temporary scenes.\n',encoding='utf-8')
(H/'FAILURE_REVIEW.md').write_text('''# R43 failure review and current limits

The initial tool-first fits A–T repeatedly failed original joint policies or created inward arms.
Some generated wrappers also produced syntax errors; logs remain evidence. These were not saved motions.
U passed mechanical checks but visibly buried the right arm and mangled shoulder clothing. It is rejected.
The old asin-based extension/deviation checks lacked an explicit forward-direction sign; a backward hand
could pass those projections. A new cos30deg positive-direction refusal narrows validity without modifying
the original sealed anatomy policy. Fitted trials never recalibrate the policy.

V–AE kept trying preset sockets and elbow guides; their refusal records remain. Moving the right fist
onto the real half-crossbar corrected right-arm placement but did not solve left-arm contact.
AF/AG fitted arm landmarks first. Their LEFT arms were too bent/too high, and tool alignment remained poor.
AH/AI/J progressively lowered the LEFT hand and selected a native elbow plane plus permitted wrist tilt.
AJ is the current reviewable static draft, not an equipment/grasp acceptance. LEFT coat selection clears;
RIGHT selected sleeve/skin-coat intersections remain red. Geometric tube-angle errors are17.51deg LEFT
and10.11deg RIGHT, so surface contact remains unverified despite visually improved hand placement.
AK aimed the LEFT hand forward to reproduce the reference side slope, but raises the blade17.3cm;
it is rejected as the current starting hold. AJ's steep side slope remains an explicit next correction.

R41 P and prior shovel poses/actions are retired for new development at the author's explicit reset.
Historical approval, source assets, old audit evidence and installed game B4 are preserved.
No source bank is now labeled accepted/current. The added direction check and same-agent saved recheck
are implemented; they are not an independent reviewer or universal anatomy certification.

Too much work went into preset socket searches before inspecting native pixels. Continue from small
reference-led static corrections; check all4 equipped views and unobstructed arms before more fitting.
Fix failing geometry instead of treating numerical passes or inferred contact axes as visual approval.
''',encoding='utf-8')
# Only untracked generated intermediates and outer unused duplicate textures.
removed=[]
targets=[p for p in (H/'out').glob('fresh_end_grip_*.blend') if p!=scene]
targets+=list(H.rglob('*.blend1'))+list(H.rglob('*.blend2'))
targets+=list((H/'source/textures').glob('*'))
for p in targets:
    absolute=p.resolve();assert absolute.is_relative_to(H.resolve()) and p.is_file()
    tracked=subprocess.run(['git','ls-files','--error-unmatch','--',str(p.relative_to(ROOT))],cwd=ROOT,capture_output=True)
    assert tracked.returncode!=0,'Cannot remove tracked evidence '+str(p)
    removed.append(pin(p));p.unlink()
write(H/'owned_scratch_cleanup.json',{'schema':'hoplite_r43_owned_scratch_cleanup/1','scope':'Unapproved generated native intermediates and unused duplicate outer textures only. Current AJ, source FBX/used textures, receipts/images/scripts and user Downloads preserved.',
    'removed':removed,'reclaimed_bytes':sum(x['bytes'] for x in removed)})
# Update only this unit's fields, retaining complete historical data.
authority_path=ROOT/'art/hoplite/actions/DIG_CURRENT.json';authority=json.loads(authority_path.read_bytes())
historical_keys=['current_dig_candidate','current_shared_dig_candidate','current_grip_study','current_static_initial_pose','current_static_study','current_motion','accepted_detail_to_preserve','active_contact_policy','approved_primed_pose']
authority['historical_r41_author_reset']={k:copy.deepcopy(authority.get(k)) for k in historical_keys}
candidate={'revision':'R43 AJ new-shovel starting-pose draft','state':manifest['status'],'scene':pin(scene),'recipe':manifest['recipe'],'verification':pin(checks),'preview':manifest['preview'],'media_manifest':manifest['render_manifest'],
    'mechanical_passed':True,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,'author_approved':False,'installed':False,'scope':manifest['scope']}
authority.update(latest_request='2026-10-09: discard old shovel/pose/animations; new end-grip model. Author marks three views 1 LEFT / 2 diagonal front RIGHT / 3 RIGHT; green LEFT leg, yellow LEFT arm, blue RIGHT arm, red RIGHT leg; hidden joint dots are author estimates. Match static pose across views first.',
    dig_motion_status=manifest['status'],manifest=pin(H/'manifest.json'),verification=pin(checks),current_review_notes=str((H/'README.md').relative_to(ROOT)).replace('\\','/'),
    current_dig_candidate=candidate,current_static_initial_pose=copy.deepcopy(candidate),current_static_study=copy.deepcopy(candidate),
    current_static_end_pose=None,current_motion=None,current_arm_drive_study=None,current_shared_dig_candidate=None,
    current_grip_study={'state':'NEW_TOOL_UNAPPROVED_GRASP_SURFACE_FIT_OPEN','scene':pin(scene),'actual_axis_error_deg':r['contact_axis_fit'],'finger_poses':'Original40 source fingers retained; no old hand/tool socket is active.'},
    preview=manifest['preview'],current_direction_review=manifest['render_manifest'],author_approved=False,installed=False,
    next_work='Review the fresh static draft; resolve RIGHT costume contact, actual new tube/finger surfaces and steep side-profile tool slope. Then author arm-led dig/lever/lift/toss/recovery, reverse fill and reusable human bank. No animation/export/install yet.',
    limitations=manifest['remaining'],active_full_motion_development={'state':'NOT_STARTED_NEW_SHOVEL_STATIC_DRAFT','source_action':None},
    accepted_detail_to_preserve='Historical character and non-dig approvals preserved. Old shovel-grip/pose approval is historical only after explicit reset; no current new-shovel pose approved.',
    active_contact_policy={'state':'NEW_TOOL_CONTACT_NOT_RELEASED','current_actual_contact_verified':False,'source':pin(H/'source/model/shovel/Shovel.fbx')},
    author_feedback={'date':'2026-10-09','on':'New shovel reset and three marked references','quote':'Throw out your shovel model, pose and animations, and start fresh with this one.',
                     'latest_markers':'1 left / 2 diagonal / 3 right. Green left leg; yellow left arm; blue right arm; red right leg. Hand/elbow/shoulder; heel/knee/hip. Obscured dots are intended positions.', 'active_chunk':'Fresh static starting-pose review only'},
    latest_author_dig_correction={'date':'2026-10-09','type':'FRESH_END_GRIP_RESET_THREE_MARKED_VIEWS','scope':'Rebuild initial static pose from new model/reference; all previous dig action/pose development retired.'})
authority['approved_primed_pose']=copy.deepcopy(authority['approved_primed_pose']);authority['approved_primed_pose']['retired_as_active_new_shovel_start']=True
authority['unapproved_reusable_body_source_motion_verdict']='RETIRED_AT_AUTHOR_NEW_SHOVEL_RESET; no accepted reusable dig action or active motion source.'
write(authority_path,authority)
work=ROOT/'PROJECT_WORK_ITEMS.json';w=json.loads(work.read_bytes());hop=next(x for x in w['deliverables'] if x['id']=='U-HOP');dig=next(x for x in hop['items'] if x['id']=='U-HOP-02')
hop['current_parts']='Installed/non-dig approvals preserved. Old dig shovel/pose/motion retired by author. R43 AJ fresh T-grip starting-pose draft with three marked views and four-view native previews. RIGHT costume and actual grip/side slope open; complete dig/fill/shared bank/game delivery remain open.'
dig['status']='open';dig['evidence']+=' 2026-10-09 fresh shovel reset: art/hoplite/actions/dig_dgrip_reset_r43/manifest.json; current native AJ and four-view/diagonal/grip previews. Original native source/caps/fingers and positive wrist direction checks pass one static pose; RIGHT garment and actual grasp contacts remain open. No motion or installation.'
dig['acceptance']='Approve fresh new-shovel starting pose and complete arm-led shove/pry/loaded lift/toss/recovery plus reverse fill. Preserve native human anatomy, approved appearance and final reviewed contacts; release retargetable human action bank only after complete validated motion. Historical p14 pose is retired as active starting stance.'
write(work,w)
result='2026-10-09 Sol Hoplite R43 RESULT: New downloaded T-grip shovel and all3 marked author references copied with provenance; old pose/motion retired for current development. Fresh native AJ static review with original assets/fingers/caps, added forward-wrist refusal, exact saved recheck and equipped/unobstructed4views+grip detail. RIGHT costume/actual grasp/steep side slope remain open; no motion/shared bank/export/install. Reclaimed154961592bytes old untracked backups/caches; removed owned intermediate scenes separately. art/hoplite/actions/dig_dgrip_reset_r43/manifest.json'
with (ROOT/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+result+'\n')
decision='2026-10-09 Hoplite fresh shovel reset (author direction): retire all prior dig shovel/pose/action development and fit new end-grip model to three marked reference views. Preserve historical approvals and character/anatomy source, but do not use p14 body or old sockets as active pose. R43 AJ is one static draft, not equipped/grasp or motion approval; LEFT underhand and RIGHT overhand end grip, wrist tilt within original limits. Native views and actual surface/equipment review precede animation or transfer.'
with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:f.write('\n'+decision+'\n')
# Regenerate only the two owned issue rows; retain all foreign issue content.
issues=ROOT/'ISSUES.md';before=issues.read_bytes()
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,check=True,capture_output=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
new={x.split(b'|')[1].strip():x for x in issues.read_bytes().splitlines() if own(x)};assert len(new)==2
lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
    if own(line):lines[i]=new[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
issues.write_bytes(b''.join(lines))
print(json.dumps({'scope':manifest['status'],'geometry':summary,'scratch_bytes_reclaimed':sum(x['bytes'] for x in removed),'current_scene':pin(scene)}))
