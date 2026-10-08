"""Uniformly accelerate the equipped R4 path by3.0; leave pose channels intact."""
import bpy, hashlib, json, math
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r6'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_flow_r4/Varangian_Sword_Horizontal_Flow_R4.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='45c827bc91dd61b00553b247e15c4a3873856c35380cfd2783822c2f08c2551a'
r=json.loads((SOURCE.parent/'manifest.json').read_text());FACTOR=3.0
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
def target(t):return t if t<=25 else 25+(t-25)/FACTOR
ACTIVE=target(r['body_active_frames'][1]);END=math.ceil(target(r['frames'][1]))
old_phases=r['phase_frames'];before=[]
for o in [rig]+[bpy.data.objects[n] for n in r['mounts']]:
    action=o.animation_data.action.copy();o.animation_data.action=action
    if o==rig:action.name='Varangian_Horizontal_Speed_R6'
    for fc in action.fcurves:
        for k in fc.keyframe_points:
            # Only key times change. Values, handle heights and interpolation
            # stay exact; each rigid attachment shares the same time transform.
            before.append(tuple(k.co));k.co.x=target(k.co.x)
            k.handle_left.x=target(k.handle_left.x);k.handle_right.x=target(k.handle_right.x)
        fc.update()
sc.frame_start=25;sc.frame_end=END;sc.frame_set(25)
bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Horizontal_Speed_R6_body.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
phases={n:[target(t) for t in a] for n,a in old_phases.items()}
for key in ('body_candidate','body_candidate_sha256'):r.pop(key,None)
r['source_body_key_step']=r.pop('body_bake_step',.25)
r['body_key_step_after_guard']=r['source_body_key_step']/FACTOR
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),action=rig.animation_data.action.name,source_horizontal_r4=SOURCE.relative_to(ROOT).as_posix(),source_horizontal_r4_sha256=sha(SOURCE),frames=[25,END],body_active_frames=[25,ACTIVE],settle_hold_frames=[ACTIVE,END],phase_frames=phases,delivery_frames=phases['delivery'],preparation_frames=phases['preparation'],followthrough_frames=phases['followthrough'],guard_return_frames=phases['recovery'],time_scale_factor=FACTOR,allowed_changes='Uniform3.0x equipped-action timing only; exact R4 pose values, source path, fingers, rigid mounts and appearance; fresh native cloth.')
(OUT/'manifest.json').write_text(json.dumps(r,indent=2))
receipt={'source_sha256':sha(SOURCE),'factor':FACTOR,'key_values_changed':False,'phase_frames':phases,'source_body_duration_seconds':(135-25)/30,'target_body_duration_seconds':(ACTIVE-25)/30,'method':'Scale all rig and rigid-prop FCurve key and handle times after guard25; preserve values/interpolation. Fresh cloth is a separate solve.'}
(OUT/'timing_map.json').write_text(json.dumps(receipt,indent=2));print('SPEED_BODY_READY',r['candidate_sha256'],phases,flush=True)
