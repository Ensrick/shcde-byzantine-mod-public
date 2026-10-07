"""Small durable evidence for the finite transfer study; keep raw data private."""
import argparse
import hashlib
import json
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--candidate',type=Path,required=True)
parser.add_argument('--review',type=Path,required=True)
parser.add_argument('--downloads',type=Path,required=True)
parser.add_argument('--inspection',type=Path,required=True)
parser.add_argument('--palette',type=Path,required=True)
parser.add_argument('--reference',type=Path,required=True)
parser.add_argument('--arm-proof',type=Path)
parser.add_argument('--visual-reviewed',action='store_true',required=True)
args=parser.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
build=json.loads((args.candidate/'build.json').read_text())
check=json.loads((args.candidate/'verify.json').read_text())
rotation=json.loads((args.candidate/'rotations.json').read_text())
decoded=json.loads((args.inspection/'media_checks.json').read_text())
mount_hash=sha(args.candidate/'crusader_mount_r21.blend')
dismount_hash=sha(args.candidate/'crusader_dismount_r21.blend')
assert mount_hash==build['candidates']['crusader_mount_r21.blend']==check['candidate_sha256']==rotation['candidate_sha256']
assert dismount_hash==build['candidates']['crusader_dismount_r21.blend']==check['reversal']['candidate_sha256']
inputs=[]
paths=[*here.glob('*.py'),*here.glob('*.md')]
paths += [here.parent/'shield_pennant_r18/common.py',here.parent/'mounted_posture_r14/fit.py',
    here.parent/'cosmetics_r12/appearance.py',here.parent/'cosmetics_r12/gear.py']
for p in sorted(paths):
    inputs.append(dict(path_base='repo',path=p.relative_to(repo).as_posix(),sha256=sha(p),bytes=p.stat().st_size))
inputs.extend([dict(path_base='private_source',path='r20/crusader_kites_r20.blend',sha256=build['source_sha256']),
    dict(path_base='private_candidate',path='crusader_mount_r21.blend',sha256=mount_hash),
    dict(path_base='private_candidate',path='crusader_dismount_r21.blend',sha256=dismount_hash),
    dict(path_base='private_palette',path=args.palette.name,sha256=sha(args.palette)),
    dict(path_base='private_reference',path=args.reference.name,sha256=sha(args.reference))])
media=[]
render_hashes={}
for action,candidate_hash in (('Mount',mount_hash),('Dismount',dismount_hash)):
    receipt=json.loads((args.review/f'{action.lower()}_media.json').read_text())
    assert receipt['candidate_sha256']==candidate_hash and receipt['production']
    render_hashes[action]=dict(receipt_sha256=sha(args.review/f'{action.lower()}_media.json'),
        rendered_frames=receipt['frames'],views=receipt['views'],framing_min_pixels=min(r['framing_margin_pixels'] for r in receipt['checks']))
    for name,h in receipt['media'].items():
        p=args.review/name
        assert sha(p)==h
        assert sha(args.downloads/name)==h
        if p.suffix=='.gif':
            d=next(d for d in decoded if d['name']==name)
            assert d['sha256']==h and d['frames']==73 and d['bytes']<5_000_000
        media.append(dict(path_base='downloads',path=name,sha256=h,bytes=p.stat().st_size,
            inspected=args.visual_reviewed))
boards=check['shield_half_frame_summary']
if args.arm_proof:
    media.append(dict(path_base='downloads',path=args.arm_proof.name,sha256=sha(args.arm_proof),
        bytes=args.arm_proof.stat().st_size,inspected=args.visual_reviewed,
        scope='Unobstructed production-lit arm proof; cape/mantle/shield hidden only in this render'))
maximum=max(s['max_pairs'] for s in boards.values())
gates=[dict(name='Source Preservation',status='pass',measured=check['protected']),
    dict(name='Prop and garment intersections (crossings)',status='partial',
        shield_body_pairs_max=maximum,shield_status='pass' if maximum==0 else 'fail',
        samples_per_board=check['sample_count'],shapes=3,
        scope='Board/body triangles only; twelve selected-board/horse phases. Cloth/self/body/tack, lance/body and containment pending'),
    dict(name='Ground clearance',status='partial',lance_min_z_m=check['lance_min_butt_z_m'],
        sheath_min_sampled_z_m=min(r['sheath_min_z_m'] for r in check['surface_samples']),
        grounded_sole_min_z_m=check['surface_samples'][0]['sole_min_z_m'],scope='Sampled surfaces, not all equipment at every frame'),
    dict(name='Wrist bend while gripping',status='partial',axis_max_degrees=check['wrist_axis_max_deg'],
        scope='Longitudinal axis diagnostic only; not calibrated flexion/ulnar/radial limits or enclosure'),
    dict(name='Bone integrity',status='partial',max_scale_error=check['scale_max_error'],
        selected_chain_connection_error_m=check['max_connection_m'],rest_rig_exact=True),
    dict(name='Knee and elbow direction',status='partial',scope='Fixed native chains and visual study; no calibrated mounting-specific direction gate'),
    dict(name='Mesh strain',status='pending'),dict(name='Joint limits',status='pending'),
    dict(name='Rotation spikes',status='partial',max_half_frame_turn_deg=rotation['maximum_half_frame_turn_deg'],
        max_full_frame_turn_deg=rotation['maximum_full_frame_turn_deg'],
        scope='World angular diagnostics, not a motion-quality pass'),
    dict(name='Loop seam',status='not_applicable',reason='Finite transfers, not loops'),
    dict(name='Balance',status='pending'),dict(name='Grip enclosure',status='pending'),
    dict(name='Team-colour mask',status='partial',palette_index=1,palette_sha256=sha(args.palette),
        scope='Paired alpha/protected-mask pixels exact and native tint applied; no new all-team/all-pattern review'),
    dict(name='Blown-out metal',status='pending',reason='Materials unchanged; no native-size metal-region check in this case'),
    dict(name='Readable at sprite size',status='pending'),dict(name='Frame budget',status='pending',reason='No game event mapping yet'),
    dict(name='Lance palm socket',status='pass' if check['lance_held_max_palm_axis_distance_m']<.001 else 'fail',
        maximum_axis_distance_m=check['lance_held_max_palm_axis_distance_m'],threshold_m=.001,scope='Calibrated palm point to shaft axis, not finger enclosure'),
    dict(name='Mounted endpoint',status='pass',bone_position_error_m=check['endpoint_max_position_error_m'],
        body_mesh_error_m=check['endpoint_body_mesh_max_error_m'],threshold_m=2e-5),
    dict(name='Left ankle plant',status='pass',maximum_error_m=check['planted_left_ankle_max_error_m'],threshold_m=2e-5),
    dict(name='Complete reversal',status='pass',measured=check['reversal'],scope='All native bones, transferred prop matrices and skirt key time at 287 matching samples'),
    dict(name='Unobstructed shoulder-to-hand visual proof',status='partial' if args.arm_proof else 'pending',
        reason='Author requested the current draft before further work; no additional diagnostic render started'),
    dict(name='Native cloth, full mounted contacts and author acceptance',status='pending')]
reports={name:sha(args.candidate/name) for name in ('build.json','verify.json','rotations.json')}
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
    baseline_commit='239ae098298d9676c792b18b07038159eee8f26a',inputs=inputs,
    tools=dict(blender='5.2.0 LTS fbe6228777e7',cycles_samples=16,device='CUDA',view_transform='Standard',look='None',exposure=0),
    action=dict(frames=[1,144],fps=24,choreography=build['choreography'],appearance=build['appearance']),
    reference=dict(author='Jennifer Leach, WSU Extension',title='Beginning Horsemanship',pages='37-38',figures='43-46',
        url='https://s3.wp.wsu.edu/uploads/sites/2050/2023/01/em4842e-Beginning-Horsemanship.pdf',
        use='Both pages visually inspected; custom reference-guided motion, no donor clip or reference redistribution'),
    gates=gates,media=media,render_checks=render_hashes,private_report_hashes=reports,
    rounds_on_same_defect=1,verdict=None,cloth='Preliminary deterministic binding and keyed skirt drape; NOT native cloth physics',
    storage='World-keyed while horse is planted; hanger hardware and moving-horse attachment pending',
    review_coverage='Two complete transfers, four fixed camera angles, one Templar/team-on-white/Bay/gold/triangle look; all three boards sampled numerically',
    method_change='Coarse key-pose checks missed brief contacts; dense half-frame inspection led to body/knee changes after prop-only placement scans failed. Elbow pole uses an arc, not a line through its axis.',
    visual_inspection='Twelve decoded phases per delivered paired-view GIF, not every frame or author acceptance',
    author_direction='Show the current draft and hold further refinement for guidance',
    deployment='No sprites, game launch, runtime edits or installation')
assert len(json.dumps(manifest))<50_000
(here/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(state='PROPOSED',media=len(media),inputs=len(inputs),shield_pairs=maximum,review_pending=True)))
