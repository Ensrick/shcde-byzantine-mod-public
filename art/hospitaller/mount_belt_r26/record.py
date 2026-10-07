"""Portable diagnostic receipts; deliberately do not select an action authority."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--private', type=Path, required=True)
p.add_argument('--proof', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--prepare-audit', action='store_true')
a = p.parse_args()
here = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
if a.prepare_audit:
    data = json.loads((a.private / 'trial-a/build.json').read_text())
    data['carrier'] = 'R21 | sheathed longsword carrier'
    (a.private / 'trial-a/audit-input.json').write_text(json.dumps(data, indent=2))
else:
    files = ['trial-a/build.json', 'trial-a/audit.json', 'trial-b/check.json',
             'trial-c2/motion.json', 'suspension-screen-c2.json', 'angle-proof3/proof.json']
    receipts = []
    for name in files:
        path = a.private / name
        if path.exists():
            receipts.append(dict(path_base='private_review', path='hospitaller-mount-belt-r26/' + name, sha256=sha(path)))
    candidates = {name: sha(a.private / name / 'crusader_mount_belt_r26.blend') for name in ('trial-a', 'trial-b', 'trial-c2')}
    audit = json.loads((a.private / 'trial-a/audit.json').read_text())
    b = json.loads((a.private / 'trial-b/check.json').read_text())
    screen = json.loads((a.private / 'suspension-screen-c2.json').read_text())
    result = dict(schema='byzantine_review_manifest/1', state='PROPOSED',
        scope='Standing angle diagnosis; no completed mounting correction', selected_action=None,
        source_sha256='7e42ff70cf592640a825cbbe2222517f2a139585bf466fc8f14bf5e95965d635',
        standing_sha256='0225670a38d15b4764506618b2eeccde210908f0ec43acee6f32ca2d5e6ec0c0',
        source_checkpoint_commit='3a2e16b01add7940b908a181d0efc0845f1c4ca0',
        prior_case_verdict='R25 F rejected by author', candidate_sha256=candidates,
        direct_angle_trial=dict(preserved=audit['preserved'], half_frame_samples=audit['half_frame_samples'],
            all_pose_max_matrix_error=audit['all_pose_max_matrix_error'],
            standing_angle_max_matrix_error=audit['standing_angle_max_matrix_error'],
            carrier_frame_max_matrix_error=audit['target_relative_carrier_max_matrix_error'],
            minimum_sheath_z_m=audit['sheath_geometry_min_z_m'],
            contact_gate='FAIL', increased_contact_records=len(audit['increased_sampled_contacts'])),
        trial_b=dict(contact_gate='FAIL', samples=b['samples'], contact_transform_max_error=b['contact_transform_max_error'],
                     finger_basis_max_error=b['original_finger_basis_max_error']),
        trial_c='Native-length fitting rejected without torso compensation; no saved candidate',
        trial_c2=dict(contact_gate='FAIL', phase_samples=len(screen['continuous_path']),
                      phases_with_contacts=[r['frame'] for r in screen['continuous_path'] if r['contacts']],
                      full_motion_rendered=False),
        renderer='Cycles CPU endpoint diagnostic', samples=16, palette_sha256=sha(a.palette),
        media=[dict(path_base='downloads', path=a.proof.name, sha256=sha(a.proof), bytes=a.proof.stat().st_size)],
        receipts=receipts,
        inputs=[dict(path_base='repo', path='art/hospitaller/mount_belt_r26/' + f.name, sha256=sha(f))
                for f in sorted(here.iterdir()) if f.suffix in ('.py', '.md', '.json') and f.name != 'manifest.json'],
        verdict=json.loads((here / 'angle_approval.json').read_text()) if (here / 'angle_approval.json').exists() else None,
        limitations=['No action authority selected; endpoint comparison does not certify mounting',
            'Surface crossings do not establish continuous or volumetric clearance',
            'No new modeled suspension straps, full cloth certification, dismount, export or installation'])
    (here / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
