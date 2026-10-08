"""Small portable receipt for selected frozen physics and inspected review media."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--private',type=Path,required=True)
p.add_argument('--selected',type=Path,required=True)
p.add_argument('--downloads',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=lambda p:dict(sha256=sha(p),bytes=p.stat().st_size)
build=json.loads((a.selected/'build.json').read_text())
audit=json.loads((a.selected/'audit.json').read_text())
assets=json.loads((a.selected/'assets.json').read_text())
media=json.loads((a.selected/'review/media.json').read_text())
assert build['candidate_sha256']==audit['candidate_sha256']==media['candidate_sha256']==assets['candidate_sha256']
assert not audit['mesh_errors'] and not audit['action_errors'] and not audit['enabled_physics']
assert audit['rest_equal'] and audit['half_frame_pose_samples']==287
assert audit['maximum_pose_basis_difference']<1e-5 and audit['maximum_prop_matrix_difference']<1e-5
assert audit['native_display_playback_max_m']<1e-5 and audit['actual_collider_max_error_m']<1e-5
assert audit['collar_error_max_m']<.001
assert not assets['different_materials'] and not assets['different_images']
assert len(media['frames'])==49 and len(media['views'])==4
files={name:receipt(a.downloads/name) for name in ('Crusader_Mount_R29.gif','Crusader_Mount_R29_Rear_Right.gif',
                                                'Crusader_Mount_Cloth_R29_Before_After.png')}
inputs={f.name:receipt(f) for f in root.iterdir() if f.suffix in ('.md','.py')}
for name in ('mounted_posture_r14/fit.py','mount_clearance_r27/render.py','mount_clearance_r27/compose.py',
             'mount_clearance_r27/assets.py','shield_stow_r28/decode_all.py','shield_stow_r28/manifest.json',
             'mount_belt_r26/angle_approval.json'):
    inputs[name]=receipt(root.parent/name)
reports={}
selected=a.selected.relative_to(a.private).as_posix()
for name in ('inspection.json','preflight-mantle.json','preflight-cape.json','preflight-d.json','preflight-e.json',
             'build-a.py','build-b.py','cape-c.py','cape-d.py','guided-e.py',
             'native-b/native_samples.npz','native-d/build.json','native-d/audit-key.json',
             'native-d/key-raw/render.json','clean-d/visibility.json','clean-d/key-raw/render.json',
             'guided-e/build.json',selected+'/build.json',
             selected+'/audit.json',selected+'/assets.json',selected+'/visibility.json',
             selected+'/key-raw/render.json',selected+'/review-raw/render.json',selected+'/review/media.json'):
    reports[name]=receipt(a.private/name)
native_continuity=audit['native_continuity']
data=dict(state='PROPOSED',author_review='Pending for new cloth',whole_action_authority_promoted=False,
    source_commit='4586d73e',source_sha256=build['source_sha256'],review_candidate_sha256=build['candidate_sha256'],
    source_reason='R28 C resting shield fit approved; preserve its current complete mounting body/equipment choreography',
    protected_approvals=dict(R28='Resting shield fit only, author: Ok, good, what\'s next? Cloak physics',
                            R26='Seated standing-relative sword/scabbard angle only; 95354a78'),
    selected_look=dict(cross='templar',pattern='team_on_white',shield='cataphract_kite_no_boss',
                       coat='White',finish='gold',team=1),
    method=build['method'],cloth=build['garments'],wind=build['wind'],
    visibility=build['visibility_correction'],
    preservation={k:audit[k] for k in ('mesh_count','action_count','bone_count','mesh_errors','action_errors','rest_equal',
        'half_frame_pose_samples','maximum_pose_basis_difference','maximum_prop_matrix_difference',
        'native_display_playback_max_m','collar_error_max_m','actual_collider_max_error_m','enabled_physics')},
    native_continuity=native_continuity,contact_coverage=dict(frames=audit['contact_frames'],
        actual_collider_correspondence_frames=sorted(set(audit['contact_frames']) & {1,48,69,95,111,144}),
        frames_with_crossings=audit['contact_frames_with_crossings'],state='Residual crossings disclosed, not continuous collision certification'),
    assets=assets,palette=receipt(a.palette),inputs=inputs,private_evidence=reports,downloads=files,
    review_coverage=dict(frames=media['frames'],views=media['views'],renderer=media['renderer'],
        timing=media['timing'],opened='Complaint-focused stills, before/after, and every decoded GIF frame in paginated sheets'),
    interrupted='Detailed 5265-point cape stopped during preroll for cost; completed detailed mantle retained',
    rejected='Weak-support D cape collapse and duplicate visible mantle; E re-baked with supported goals and separate visibility regression',
    limitations=build['limitations'][:2]+audit['limitations']+[
        'Material and preservation audits passed; surface crossings remain and author review is pending',
        'Final-frame review hold freezes the baked result; native cloth is not fully settled at the clip end'],
    deferred=['Author cloth verdict','Residual contact/fold cleanup','Other two shield storage/motion looks',
              'Dismount cloth and adaptation','Mounted idle/attacks','Native carrier timing, sprites and installation'],
    no_live_render_physics=True,no_game_or_desktop=True,no_export_or_install=True)
path=root/'manifest.json'
path.write_text(json.dumps(data,indent=2)+'\n')
assert path.stat().st_size<50000
print(path.stat().st_size,flush=True)
