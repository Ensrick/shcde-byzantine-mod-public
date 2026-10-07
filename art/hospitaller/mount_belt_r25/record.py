"""Compact portable evidence for the standing-relative equipment correction."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--standing',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',type=Path,required=True)
p.add_argument('--download-folder',required=True)
a=p.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[2]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text())
scene=a.out/'crusader_mount_belt_r25.blend'
build=read(a.out/'build.json');audit=read(a.out/'audit.json')
render=read(a.out/'review_raw/render.json');media=read(a.out/'review/media.json')
decoded=read(a.out/'inspection/media_checks.json')
assert all(r['candidate_sha256']==sha(scene) for r in (build,audit,render,media))
assert build['source_sha256']==audit['source_sha256']==sha(a.source)
assert build['standing_reference_sha256']==sha(a.standing)
assert media['palette_sha256']==sha(a.palette)
assert render['production'] and render['renderer']=='CYCLES'
assert len(decoded)==2 and all(r['frames']==73 for r in decoded)
inputs=[dict(path_base='repo',path=path.relative_to(repo).as_posix(),sha256=sha(path))
    for path in sorted(here.iterdir()) if path.suffix in ('.py','.md')]
dependencies=['mounted_posture_r14/fit.py','mount_support_r24/audit.py',
    'mount_support_r24/manifest.json','mount_support_r24/render_detail.py',
    'mount_support_r24/inspect_media.py','mount_dismount_r21/render.py','shield_pennant_r18/common.py']
inputs+=[dict(path_base='repo',path=(here.parent/name).relative_to(repo).as_posix(),
    sha256=sha(here.parent/name)) for name in dependencies]
inputs+=[dict(path_base=base,path=path.name,sha256=sha(path)) for base,path in
    (('source_r24',a.source),('standing_r10',a.standing),('candidate',scene),('palette',a.palette),('font',a.font))]
maxima={}
for row in audit['candidate_contacts']:
    for key,count in row['crossings'].items():
        if count>maxima.get(key,{}).get('pairs',0):
            maxima[key]=dict(pairs=count,frame=row['frame'])
gates=[dict(name='Source preservation',status='pass',measured=audit['preserved']),
    dict(name='Pose and belt attachment',status='pass',
        measured={k:audit[k] for k in ('half_frame_samples','all_pose_max_matrix_error',
            'target_relative_carrier_max_matrix_error','standing_angle_max_matrix_error','live_simulation_modifiers')},
        coverage='287 half-frame phases; fixed visible bone-parent carrier, all rig bones'),
    dict(name='Prop and garment intersections',status='fail' if maxima else 'sampled_pass_not_continuous',
        measured=dict(sampled_frames=[r['frame'] for r in audit['candidate_contacts']],
            maxima=maxima,increased_vs_source=audit['increased_sampled_contacts']),
        coverage='Changed sheath and all four child sword meshes versus every visible mesh at thirteen phases',
        limitations='No continuous or containment/thickness clearance; inherited non-sword cloth defects unchanged'),
    dict(name='Ground clearance',status='pass_local_sheath' if audit['sheath_geometry_min_z_m']>=.005 else 'fail',
        measured=dict(sheath_min_z_m=audit['sheath_geometry_min_z_m'],samples=287,threshold_m=.005),
        coverage='Only changed sheath geometry; other props and feet not newly certified'),
    dict(name='Review encoding/framing/palette',status='pass',measured=dict(decoded=decoded,
        views=media['views'],native_tint_formula=media['native_tint_formula']))]
for name in ('Wrist bend while gripping','Bone integrity','Knee and elbow direction',
    'Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
    'Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget'):
    gates.append(dict(name=name,status='not_checked',
        reason='Equipment transform only; protected poses/geometry/materials, no sprite or runtime changes'))
evidence=['build.json','audit.json','review_raw/render.json','detail_raw/render.json',
    'review/media.json','inspection/media_checks.json']
receipt=dict(schema='byzantine_review_manifest/1',state='PROPOSED',
    baseline_commit='3a2e16b01add7940b908a181d0efc0845f1c4ca0',renderer='cycles-atlas',author_facing=True,
    inputs=inputs,tools=dict(blender='5.2.0 LTS fbe6228777e7',build='build.py',audit='audit.py',
        render='art/hospitaller/mount_dismount_r21/render.py',compose='compose.py',
        inspection='art/hospitaller/mount_support_r24/inspect_media.py'),
    appearance=render['motion']['look'],frames=[1,144],fps=24,
    method='Measured standing hip-to-scabbard orientation with explicit constant seated clearance translation; no motion edits',
    belt={k:build[k] for k in ('carrier','bone','before_hip_relative','target_hip_relative',
        'standing_hip_relative','seated_clearance_hip_offset','seated_mouth_before','seated_mouth_after')},
    gates=gates,rounds_on_same_defect=1,
    internal_trials=['A exact standing position rejected: body and saddle crossings',
        'B intermediate seated clearance rejected: grip/body and shield crossings; incomplete full render stopped',
        'C outward fit rejected: hilt/left forearm; complete draft render retained',
        'D/E backward and lower belt fits rejected: left upper arm or pommel; lowering limited by standing ground clearance',
        'Method changed to actual body-region diagnosis and bounded surface searches, not blind offsets',
        'F standing orientation with constant translation [.55,0,.36]; exact seated search has zero crossings'],
    provenance=dict(reference='Inherited WSU Beginning Horsemanship pp37-38 figures43-46 (R21)',
        reference_url='https://s3.wp.wsu.edu/uploads/sites/2050/2023/01/em4842e-Beginning-Horsemanship.pdf',
        standing='R10 long-scabbard fitting retained from Standing Sheath R4; local geometry checkpoint, not motion-quality proof',
        licensing='Inherited paid rider/private review and horse CC BY-NC-SA; no new assets; old CC0 object name is not licensing evidence'),
    media=[dict(path_base='downloads',path=(Path(a.download_folder)/name).as_posix(),**item)
        for name,item in media['media'].items()],
    evidence=[dict(path_base='candidate',path=name,sha256=sha(a.out/name)) for name in evidence],
    visual_review='Complete encoded four-angle motion and matched seated belt before/after inspected; author review pending',
    verdict=None,deferred=['Author review','Climb/pickup sword intersections introduced by the new fitting',
        'Dismount','All cosmetic motion variants','Comprehensive cloth clearance',
        'Physical belt suspension straps','Native sprites and game testing','Installation'])
payload=json.dumps(receipt,indent=2)+'\n'
assert len(payload.encode())<50_000
(here/'manifest.json').write_text(payload)
print(json.dumps(dict(candidate_sha256=sha(scene),contact_maxima=maxima,bytes=len(payload.encode()))))
