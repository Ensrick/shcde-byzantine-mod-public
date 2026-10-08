"""Save compact, sanitized failure evidence; never promote a bake to acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--work',type=Path,required=True)
p.add_argument('--media',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args()
assert not a.out.exists()
sha = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
trials = {}
for name in ('native-standing-c','original-rest-d','seam-only-f'):
    root = a.work/name
    receipt = json.loads((root/'build.json').read_text())
    native = json.loads((root/'probe.json').read_text())
    for field,file in (('candidate_sha256','crusader_mount_standing_drape_r32.blend'),('samples_sha256','native_samples.npz')):
        assert receipt[field] == sha(root/file)
    trials[name] = dict(state='FAILED later native motion; NOT_SELECTED',
        source_sha256=receipt['source_sha256'],candidate_sha256=receipt['candidate_sha256'],
        native_samples_sha256=receipt['samples_sha256'],recipe_sha256=receipt['recipe_sha256'],
        metrics={role:{key:value for key,value in entry.items() if key!='phases'}
                 for role,entry in native['roles'].items()},
        evidence_sha256={file:sha(root/file) for file in ('build.json','probe.json')})
audit = json.loads((a.work/'native-standing-c/audit.json').read_text())
topology = json.loads((a.work/'topology.json').read_text())
manifest = dict(state='OPEN investigation; no corrected mounting action selected',
    failed_baseline_commit='53d8feb6',author_review='R31 REJECTED; R32 diagnostic only, no approval',
    source_approvals='R28 shield resting fit and R26 sword angle remain scoped',
    standing_reference_sha256='0225670a38d15b4764506618b2eeccde210908f0ec43acee6f32ca2d5e6ec0c0',
    trials=trials,source_preservation_c={key:audit[key] for key in (
        'mesh_count','action_count','bone_count','mesh_errors','action_errors','rest_equal','enabled_physics',
        'half_frame_pose_samples','maximum_pose_basis_difference','maximum_prop_matrix_difference',
        'native_display_playback_max_m','collar_error_max_m','actual_collider_max_error_m','contact_frames_with_crossings')},
    topology=topology['results'],
    first_frame_regression=json.loads((a.work/'seam-only-f/entry_regression.json').read_text()),
    media=dict(name=a.media.name,sha256=sha(a.media),bytes=a.media.stat().st_size,
        coverage='F frame1 only, four matched production views with native palette and failure banner',
        full_motion=False),
    visual_review=dict(reviewer='Sol, self-review',opened=['four-view starting comparison',
        'C front-left frame67','D back-left frames67/144','F back-left frames67/144'],
        limitations=['C full392 production/mask images retained, not all opened',
                     'D/F nine-phase two-view renders retained, not complete visual action acceptance',
                     'C fresh full source preservation passed; D/F no complete preservation audit was claimed']),
    remaining=['Actual initial collar/mantle/body/scabbard contacts unresolved',
        'Complete native climb/pickup/finish must pass visual review before proposing an action',
        'No game/export/install/browser or authority pointer changed'])
# Input hashes are sufficient in a shared receipt; keep private user paths local.
manifest['first_frame_regression'].pop('inputs',None)
a.out.write_text(json.dumps(manifest,indent=2)+'\n')
print(a.out.name,sha(a.out))
