"""Pin the actual R26 D entry/recovery scene and native review evidence."""
import hashlib,json,shutil
from pathlib import Path
from PIL import Image

H=Path(__file__).resolve().parent
REPO=H.parents[3]
REVIEW=REPO/'art/hoplite/review/dig_arm_push_r26'
REVIEW.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):
    p=Path(p).resolve()
    return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def portable(value):
    if isinstance(value,dict):return {k:portable(v) for k,v in value.items()}
    if isinstance(value,list):return [portable(v) for v in value]
    if isinstance(value,str) and value.lower().startswith(str(REPO).lower()):
        return Path(value).resolve().relative_to(REPO).as_posix()
    return value
candidate=H/'out/hoplite_arm_push_r26_d.blend'
ch=sha(candidate)
mechanical=json.loads((H/'out/reopened_checks_d.json').read_text())
mesh=json.loads((H/'out/native_mesh_d.json').read_text())
render=json.loads((H/'out/review_d/render_manifest.json').read_text())
media=json.loads((H/'out/media_d/media_manifest.json').read_text())
assert mechanical['candidate_sha256']==ch and mechanical['mechanical_checks_passed'] and not mechanical['failures']
assert mesh['candidate_sha256']==ch and mesh['no_new_skin_beyond_R24_G'] and not mesh['new_skin_gate_failures']
assert render['source_sha256']==media['candidate_scene_sha256']==ch
assert render['cycle_sha256']==sha(H/'cycle.json')
assert mesh['frames_checked']==109 and mechanical['sample_count']==217
assert mesh['native_protected_invariants']['passed']
contribution=json.loads((H/'out/arm_contribution_d.json').read_text())
assert contribution['sha256']==ch and all(v==0 for side in contribution['anatomy_overrun_deg'].values() for v in side.values())
assert mechanical['maxima']['locked_entry_body_basis_error']['value']<2e-5
independent=json.loads((H/'reference/pixel_review_d.json').read_text())
assert ch in json.dumps(independent)
assert render['diagnostic_hidden_objects_by_view']=={'right':['Byzantine_Left_Forearm_Shield'],'front34':[]}
for row in render['records']:
    for v,item in row['views'].items():
        assert sha(H/'out/review_d'/item['image'])==item['sha256']
protected={
    'primed_pose':('art/hoplite/actions/dig_r20/out/key/p14.blend','98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'),
    'primed_dump':('art/hoplite/review/dig_motion_r21/protected_baseline_key.json','ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'),
    'repaired_master':('art/hoplite/sleeve_join_r1/model/hoplite_sleeve_join.blend','9e711895fa6b36ef92ebe4ec672f7b6d1623de31c13ac27604e402624357384c'),
}
for name,(path,expected) in protected.items():assert sha(REPO/path)==expected,name
copies={
    'out/reopened_checks_d.json':'reopened_checks.json',
    'out/native_mesh_d.json':'native_mesh_checks.json',
    'out/motion_report.json':'motion_report.json',
    'out/review_d/render_manifest.json':'render_manifest.json',
    'out/media_d/media_manifest.json':'media_manifest.json',
    'out/media_d/dig_arm_push_r26_multiview.gif':'dig_arm_push_r26_multiview.gif',
    'out/media_d/dig_arm_push_r26_phases.png':'dig_arm_push_r26_phases.png',
    'out/media_d/dig_arm_push_r26_hand_strips.png':'dig_arm_push_r26_hand_strips.png',
    'out/inspection_d/inspection_manifest.json':'inspection_manifest.json',
    'out/arm_contribution_d.json':'arm_contribution_checks.json',
    'out/body_regression_r25.json':'body_regression_rejected_r25.json',
    'out/body_regression_d.json':'body_regression_candidate.json',
    'reference/pixel_review_d.json':'independent_pixel_review.json',
}
for src,dst in copies.items():
    original=H/src
    if original.suffix=='.json':
        data=portable(json.loads(original.read_text()))
        if isinstance(data,dict):
            data['path_normalization']={'captured_receipt_sha256':sha(original),'scope':'Only local path strings are made repository-relative; captured native receipt remains in out/ with the recorded hash.'}
        (REVIEW/dst).write_text(json.dumps(data,indent=2)+'\n',newline='\n')
    else:shutil.copyfile(original,REVIEW/dst)
with Image.open(REVIEW/'dig_arm_push_r26_multiview.gif') as im:
    total=0
    for i in range(im.n_frames):im.seek(i);total+=im.info['duration']
assert total==1800
refs={name:ref(REPO/path) for name,(path,_) in protected.items()}
human={
    'tools_glb':ref(REPO/'art/reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb'),
    'license':ref(REPO/'art/reference_workflow/sources/kaykit_tools_1_1/LICENSE_animations.txt'),
    'installed_source_manifest':ref(REPO/'art/reference_workflow/sources/kaykit_tools_1_1/source_manifest.json'),
    'reference_render':ref(REPO/'art/reference_workflow/dig_reference_kaykit/prop_fit_review/camera_b_contact_sheet.png'),
    'scope':'Human-authored KayKit Tools Digging/Dig technique reference. This action preserves native p14 equipment contacts rather than copying its different grip stations.',
}
pixel={
    'candidate_sha256':ch,
    'coverage':'Root inspected all 54 actual final D rendered images across four hash-checked inspection pages and the connected stroke phase sheet. Independent final D reviewer evidence copied separately.',
    'findings':['Right humerus rotates from rear/high down and forward into the chest workspace while root, pelvis and spine hold p14.','Blade inserts into the soil patch, then returns to source along the same approach.','Left underhand support stays in its workspace while shaft slides through its fixed palm orientation; source finger poses remain intact.','No obvious sampled grip inversion, cuff gap or elbow branch snap.','Right-view back shield hidden for arm visibility; front34 retains the shield.'],
    'limitations':['Sampled pixel review covers27 timestamps in two views; it does not certify every native or half-frame image.','This is direct insertion and empty recovery; loaded levering and side toss are not included.'],
    'author_approved':False,
}
(REVIEW/'pixel_review.json').write_text(json.dumps(pixel,indent=2)+'\n',newline='\n')
files=[H/'cycle.json',H/'build_cycle.py',H/'arm_solver.py',H/'contact_path.py',H/'validate_cycle.py',H/'render_review.py',H/'assemble_review.py',H/'inspect_frames.py',H/'package_review.py',H/'reference/native_mesh_audit_r26.py',H/'reference/audit_saved_arm_contribution.py',H/'reference/candidate_body_regression.py']
files+=[REVIEW/d for d in copies.values()]+[REVIEW/'pixel_review.json',H/'README.md',REVIEW/'changes.md',REVIEW/'FAILURE_REVIEW.md']
manifest={
    'schema':'hoplite_r26_direct_thrust_review/1','state':'PROPOSED','author_approved':False,'installed':False,
    'candidate':ref(candidate),'action':'Hoplite_R26_Dig','recipe':ref(H/'cycle.json'),
    'scope':'Arm-driven insertion with root/pelvis/spine held p14 and complete empty recovery. Left axial shaft slide preserves source palm orientation/fingers; right complete grasp is fixed. Loaded lever/lift/toss follow entry review.',
    'fps':60,'duration_s':1.8,'protected_source':refs,'human_reference':human,
    'coverage':{'native_frames':109,'full_half_mechanical_samples':217,'native_mesh_frames':109,'rendered_timestamps':27,'views':['right (arm view, shield hidden)','front34 (equipped)'],'gif_duration_ms':total},
    'mechanical_checks_passed':True,'new_skin_gate_passed':True,
    'contact_policy':{'initial_final':'Exact p14 entire hand matrices and fingers restored.','right':'Entire hand/tool contact fixed.','left':'Source rotation and radial offset fixed; axial travel0..0.402604975m only, as conditionally allowed by the author.','finger_basis':'All source finger bones unchanged.','body':'Root/pelvis/spine fixed throughout.','anatomy':'Original bounds/lengths/rests/scales unchanged; solve selection margin0.05deg inside original wrist limits.'},
    'limitations':['Inherited source join contacts remain in the distal selection; no universal collision freedom claim.','Mesh checks cover integer frames only, using the existing distal selector.','Numerical bounds and sampling do not certify human motion or grant author approval.','The render-only soil context and right-view shield visibility change are not saved in the candidate.','No loaded lever, soil load or side toss in this focused entry chunk.'],
    'packet_files':[ref(p) for p in files],
    'captured_receipts':{dst:ref(H/src) for src,dst in copies.items() if src.endswith('.json')},
}
(REVIEW/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',newline='\n')
print(json.dumps({'manifest':ref(REVIEW/'manifest.json'),'candidate':ref(candidate),'preview':ref(REVIEW/'dig_arm_push_r26_multiview.gif')},indent=2))
