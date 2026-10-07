"""Record compact, hash-linked review evidence without private absolute paths."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--download-folder',default='')
a=p.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[2]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text())
scene=a.out/'crusader_mount_support_r24.blend'
build=read(a.out/'build.json')
audit=read(a.out/'audit.json')
render=read(a.out/'review_raw/render.json')
media=read(a.out/'review/media.json')
detail=read(a.out/'detail_review/media.json')
decoded=read(a.out/'inspection/media_checks.json')
baseline=read(here.parent/'mount_cleanup_r23/manifest.json')
assert all(r['candidate_sha256']==sha(scene) for r in (build,audit,render,media,detail))
assert build['source_sha256']==audit['source_sha256']==detail['source_sha256']==sha(a.source)
assert media['palette_sha256']==sha(a.palette)
assert render['production'] and render['renderer']=='CYCLES'
assert len(decoded)==2 and all(r['frames']==73 for r in decoded)

palms={}
for side in ('Left','Right'):
    samples=[r['hands'][side] for r in audit['palm_samples'] if side in r['hands']]
    actual=[r for r in audit['actual_pad_samples'] if r['side']==side]
    palms[side]=dict(support_phase_samples=len(samples),
        socket_error_max_m=max(r['palm_socket_error_m'] for r in samples),
        pad_normal_angle_max_degrees=max(r['normal_angle_degrees'] for r in samples),
        forearm_to_hand_long_axis_max_degrees=max(r['wrist_long_axis_degrees'] for r in samples),
        actual_surface_phase_samples=len(actual),
        actual_pad_center_error_max_m=max(r['actual_pad_center_error_m'] for r in actual),
        actual_pad_normal_angle_max_degrees=max(r['actual_pad_normal_degrees'] for r in actual))
assert build['support_wrist_alignment']
assert all(r['forearm_to_hand_long_axis_max_degrees']<70 for r in palms.values()),palms

inputs=[dict(path_base='repo',path=path.relative_to(repo).as_posix(),sha256=sha(path))
    for path in sorted(here.iterdir()) if path.suffix in ('.py','.md')]
dependencies=[here.parent/'mounted_posture_r14/fit.py',
    here.parent/'mount_dismount_r21/render.py',here.parent/'shield_pennant_r18/common.py',
    here.parent/'mount_cleanup_r23/manifest.json']
inputs += [dict(path_base='repo',path=path.relative_to(repo).as_posix(),sha256=sha(path)) for path in dependencies]
inputs += [dict(path_base='source_r23',path=a.source.name,sha256=sha(a.source)),
    dict(path_base='candidate',path=scene.name,sha256=sha(scene)),
    dict(path_base='palette',path=a.palette.name,sha256=sha(a.palette))]
checks={k:v for k,v in audit.items() if k not in ('palm_samples','actual_pad_samples','limitations')}
inherited=next(g for g in baseline['gates'] if g['name']=='Prop and garment intersections')
gates=[dict(name='Source preservation',status='pass',measured=audit['preserved']),
    dict(name='Saved pose and belt attachment',status='pass',measured=checks,
        coverage='287 half-frame phases, carrier kept visible for real bone-parent evaluation'),
    dict(name='Saddle palm support',status='measured',measured=palms,
        limitations='Actual pad centroid/plane, not all fingers, contact forces or balance'),
    dict(name='Support wrist long-axis diagnostic',status='pass',limit_degrees=70,
        measured={side:r['forearm_to_hand_long_axis_max_degrees'] for side,r in palms.items()},
        limitations='Limited geometric diagnostic; not a clinical wrist/deviation or full joint-limit certificate'),
    dict(name='Prop and garment intersections',status='fail_inherited_not_rechecked',
        source_case='art/hospitaller/mount_cleanup_r23/manifest.json',
        source_measurements=inherited['measured'],
        limitations='Source defects remain; revised arms and rigid chest carry are not clearance-certified'),
    dict(name='Review encoding/framing/palette',status='pass',measured=dict(decoded=decoded,
        views=media['views'],frames=len(media['frames']),native_tint_formula=media['native_tint_formula']))]
for name in ('Ground clearance','Wrist bend while gripping','Bone integrity','Knee and elbow direction',
    'Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
    'Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget'):
    gates.append(dict(name=name,status='not_checked',
        reason='Limited local correction; chain/scale checks are recorded separately, not a full registry certificate; no atlas or game tests'))
evidence=[a.out/x for x in ('build.json','audit.json','saddle_contacts.json','review_raw/render.json',
    'review/media.json','inspection/media_checks.json','detail_raw/render.json','detail_review/media.json')]
receipt=dict(schema='byzantine_review_manifest/1',state='PROPOSED',
    baseline_commit='19575aab00cb09c54496ffb3b8e775fdf5193e75',renderer='cycles-atlas',author_facing=True,
    inputs=inputs,tools=dict(blender='5.2.0 LTS fbe6228777e7',build='build.py',audit='audit.py',
        render='art/hospitaller/mount_dismount_r21/render.py',compose='compose.py',inspection='inspect_media.py'),
    appearance=render['motion']['look'],frames=[1,144],fps=24,
    method='Actual palm/saddle calibration, measured palm rotation and elbow-guide search, fixed native limbs, bounded clavicles and ascent-only torso lean; frozen folds carried by chest delta',
    parameters=dict(support_wrist_alignment=build['support_wrist_alignment'],
        torso_extra_lean_max_degrees=max(r['extra_lean_degrees'] for r in build['samples']),
        clavicle_turn_max_degrees=max(h['limb']['clavicle_turn_degrees'] for r in build['samples'] for h in r['hands'].values() if h['limb']),
        clavicle_limit_degrees=30,pose_recovery_frame=91,left_support_path=build['left_support_path']),
    sheath=build['sheath'],palms=palms,gates=gates,rounds_on_same_defect=1,
    internal_trials=['A lower contact unreachable','B revised lower contact unreachable',
        'C bounded clavicle reach failed','D insufficient torso lean reach failed',
        'E inactive source action dropped on save','F source retained but support wrist over-bent',
        'G fixed-point palm refit oscillated; 110.2-degree diagnostic rejected and full render stopped',
        'H palm rotation search rejected a 76.2-degree support bend',
        'I added bounded elbow-guide alternatives but rejected the same bend',
        'J inboard contact failed initial reach before orientation search',
        'K all initial inboard options failed native reach',
        'L starts on the reachable outer patch and slides inward as the body rises'],
    verification_lesson='Hiding a bone-parented mesh leaves stale world matrices; keep the sheath carrier evaluated during attachment checks',
    media=[dict(path_base='downloads',path=(Path(a.download_folder)/name).as_posix(),**record) for collection in (media,detail) for name,record in collection['media'].items()],
    evidence=[dict(path_base='candidate',path=path.relative_to(a.out).as_posix(),sha256=sha(path)) for path in evidence],
    visual_review='Both complete GIFs decoded (73 frames each); twelve phases per pair, full before/after and three-angle close-ups inspected. Close proof hides cloth/shield only; palm orientation and sword roll improved, inherited cloth folds/overlap remain',
    verdict=None,deferred=['Author review of L','Dismount','Further mounted actions','All cosmetic motion variants',
        'Full cloth/contact and joint-limit checks','Native-size sprites and runtime testing','Installation'])
payload=json.dumps(receipt,indent=2)+'\n'
assert len(payload.encode())<50_000
(here/'manifest.json').write_text(payload)
print(json.dumps(dict(candidate_sha256=sha(scene),palms=palms,bytes=len(payload.encode()))))
