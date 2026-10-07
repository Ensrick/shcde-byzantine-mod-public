"""Pin the actual R25 B entry/recovery scene and native review evidence."""
import hashlib,json,shutil
from pathlib import Path
from PIL import Image

H=Path(__file__).resolve().parent
REPO=H.parents[3]
REVIEW=REPO/'art/hoplite/review/dig_thrust_r25'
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
candidate=H/'out/hoplite_thrust_r25_b.blend'
ch=sha(candidate)
mechanical=json.loads((H/'out/reopened_checks_b.json').read_text())
mesh=json.loads((H/'out/native_mesh_b.json').read_text())
render=json.loads((H/'out/review_final/render_manifest.json').read_text())
media=json.loads((H/'out/media_final/media_manifest.json').read_text())
assert mechanical['candidate_sha256']==ch and mechanical['mechanical_checks_passed'] and not mechanical['failures']
assert mesh['candidate_sha256']==ch and mesh['no_new_skin_beyond_R24_G'] and not mesh['new_skin_gate_failures']
assert render['source_sha256']==media['candidate_scene_sha256']==ch
assert render['cycle_sha256']==sha(H/'cycle.json')
assert mesh['frames_checked']==109 and mechanical['sample_count']==217
assert render['diagnostic_hidden_objects_by_view']=={'right':['Byzantine_Left_Forearm_Shield'],'front34':[]}
for row in render['records']:
    for v,item in row['views'].items():
        assert sha(H/'out/review_final'/item['image'])==item['sha256']
protected={
    'primed_pose':('art/hoplite/actions/dig_r20/out/key/p14.blend','98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'),
    'primed_dump':('art/hoplite/review/dig_motion_r21/protected_baseline_key.json','ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'),
    'repaired_master':('art/hoplite/sleeve_join_r1/model/hoplite_sleeve_join.blend','9e711895fa6b36ef92ebe4ec672f7b6d1623de31c13ac27604e402624357384c'),
}
for name,(path,expected) in protected.items():assert sha(REPO/path)==expected,name
copies={
    'out/reopened_checks_b.json':'reopened_checks.json',
    'out/native_mesh_b.json':'native_mesh_checks.json',
    'out/motion_report.json':'motion_report.json',
    'out/review_final/render_manifest.json':'render_manifest.json',
    'out/media_final/media_manifest.json':'media_manifest.json',
    'out/media_final/dig_thrust_r25_multiview.gif':'dig_thrust_r25_multiview.gif',
    'out/media_final/dig_thrust_r25_phases.png':'dig_thrust_r25_phases.png',
    'out/media_final/dig_thrust_r25_hand_strips.png':'dig_thrust_r25_hand_strips.png',
    'out/inspection_final/inspection_manifest.json':'inspection_manifest.json',
}
for src,dst in copies.items():
    original=H/src
    if original.suffix=='.json':
        data=portable(json.loads(original.read_text()))
        if isinstance(data,dict):
            data['path_normalization']={'captured_receipt_sha256':sha(original),'scope':'Only local path strings are made repository-relative; captured native receipt remains in out/ with the recorded hash.'}
        (REVIEW/dst).write_text(json.dumps(data,indent=2)+'\n')
    else:shutil.copyfile(original,REVIEW/dst)
with Image.open(REVIEW/'dig_thrust_r25_multiview.gif') as im:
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
    'coverage':'All 27 timestamps in each of two B diagnostic views reviewed independently; root inspected all 54 final paired right/front34 images across four hash-checked inspection pages, including equipped front34.',
    'findings':['Arm moves down/front earlier than A, before the deepest body bend.','No obvious grasp inversion, sleeve gap or sudden elbow branch change in these sampled images.','Right-view back shield hidden for arm visibility; front34 remains equipped.'],
    'limitations':['Forearm still crosses the visor at the low hold, limiting the exposed chest silhouette.','This is sampled pixel review, not every native or half-frame image or author acceptance.'],
    'author_approved':False,
}
(REVIEW/'pixel_review.json').write_text(json.dumps(pixel,indent=2)+'\n')
files=[H/'cycle.json',H/'build_cycle.py',H/'arm_solver.py',H/'validate_cycle.py',H/'render_review.py',H/'assemble_review.py',H/'inspect_frames.py',H/'package_review.py',H/'reference/native_mesh_audit.py']
files+=[REVIEW/d for d in copies.values()]+[REVIEW/'pixel_review.json',H/'README.md',REVIEW/'changes.md']
manifest={
    'schema':'hoplite_r25_direct_thrust_review/1','state':'PROPOSED','author_approved':False,'installed':False,
    'candidate':ref(candidate),'action':'Hoplite_R25_Dig','recipe':ref(H/'cycle.json'),
    'scope':'Direct arm-thrust entry and complete recovery only. Loaded lever, soil lift and side toss await this entry review.',
    'fps':60,'duration_s':1.8,'protected_source':refs,'human_reference':human,
    'coverage':{'native_frames':109,'full_half_mechanical_samples':217,'native_mesh_frames':109,'rendered_timestamps':27,'views':['right (arm view, shield hidden)','front34 (equipped)'],'gif_duration_ms':total},
    'mechanical_checks_passed':True,'new_skin_gate_passed':True,
    'limitations':['Original left sleeve/source skin contacts near the exact source endpoints remain; no universal collision freedom claim.','Mesh checks cover integer frames only, using the existing distal selector.','Numerical bounds and sampling do not certify human motion or grant author approval.','The render-only soil context and right-view shield visibility change are not saved in the candidate.','Deep endpoint hunch and forearm/visor overlap remain visible for author assessment.'],
    'packet_files':[ref(p) for p in files],
    'captured_receipts':{dst:ref(H/src) for src,dst in copies.items() if src.endswith('.json')},
}
(REVIEW/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'manifest':ref(REVIEW/'manifest.json'),'candidate':ref(candidate),'preview':ref(REVIEW/'dig_thrust_r25_multiview.gif')},indent=2))
