"""Hash a reviewed static correction and preserve inherited failed checks honestly."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

p=argparse.ArgumentParser()
for name in ('repo','scratch','source','candidate','baseline','palette','font','downloads'):
    p.add_argument(name,type=Path)
args=p.parse_args();here=Path(__file__).resolve().parent
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text())
build=read(args.candidate/'build_receipt.json');check=read(args.candidate/'check.json')
verify=read(args.candidate/'verify.json');baseline=read(args.candidate.parent/'source_check.json')
candidate=args.candidate/'crusader_seated_skirt_r15.blend'
assert sha(candidate)==build['candidate_sha256']==check['source_sha256']==verify['candidate_sha256']
assert sha(args.source)==build['source_sha256']==verify['source_sha256']==baseline['source_sha256']
assert build['settings_sha256']==sha(here/'settings.json')
assert check['contacts']['mail_skirt/other_body']==baseline['contacts']['mail_skirt/other_body']==45
assert check['crossing_locations']['mail_skirt/other_body']['minimum_z']>1.48
assert all(v==0 for k,v in check['contacts'].items() if k!='mail_skirt/other_body')
assert all(v['vertices']>0 and v['triangles']>0 for v in check['regions'].values())
tints=[]
for folder in (args.candidate/'review',args.candidate/'native'):
    render=read(folder/'render_receipt.json')
    assert render['source_sha256']==sha(candidate)
    tints.extend(read(folder/'tint_checks.json')['checks'])
assert len(tints)==28
assert all(c[k]==0 for c in tints for k in ('formula_error','alpha_error','zero_mask_rgb_error','paired_alpha_error'))
roots=dict(repo=args.repo,private_scratch=args.scratch,palette_repo=args.palette.parent,
           system_font=args.font.parent,downloads=args.downloads)


def entry(path,base):
    return dict(path_base=base,path=path.relative_to(roots[base]).as_posix(),
                sha256=sha(path),bytes=path.stat().st_size)


inputs=[entry(args.source,'private_scratch'),entry(candidate,'private_scratch'),entry(args.palette,'palette_repo'),entry(args.font,'system_font')]
inputs.extend(entry(f,'repo') for f in sorted(here.iterdir()) if f.suffix in ('.md','.py','.json') and f.name!='manifest.json')
inputs.extend(entry(args.repo/'art/hospitaller/mounted_posture_r14'/name,'repo') for name in ('fit.py','selection.py','render.py','manifest.json'))
inputs.extend(entry(args.repo/'art/hospitaller/cosmetics_r12'/name,'repo') for name in ('gear.py','appearance.py','compose.py'))
inputs.extend(entry(args.candidate/name,'private_scratch') for name in ('build_receipt.json','check.json','verify.json','compose_receipt.json'))
inputs.extend(entry(args.candidate.parent/name,'private_scratch') for name in ('source_check.json','source_probe.json'))
for folder in (args.candidate/'review',args.candidate/'native'):
    inputs.extend(entry(f,'private_scratch') for f in sorted(folder.glob('*.png')))
    inputs.extend(entry(folder/name,'private_scratch') for name in ('render_receipt.json','tint_checks.json'))
for view in ('mounted','legs'):
    inputs.append(entry(args.baseline/'review/tinted'/('red_'+view+'.png'),'private_scratch'))
media=[]
for f in sorted(args.downloads.glob('Crusader_Seated_Skirt_*_R15.png')):
    e=entry(f,'downloads');e.update(dimensions=list(Image.open(f).size),visually_inspected=True);media.append(e)
assert len(media)==3
names=['Prop and garment intersections (crossings)','Ground clearance','Wrist bend while gripping','Bone integrity',
       'Knee and elbow direction','Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
       'Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget']
gates=[dict(name=n,status='NOT_REQUALIFIED',measurement=None,scope='Not implemented or measured for this correction.') for n in names]
by={g['name']:g for g in gates}
by[names[0]].update(status='PARTIAL_STATIC',measurement=dict(contacts=check['contacts'],regions=check['regions']),
    scope='Target crossings zero in one saved pose. 45 inherited upper mail/tunic crossings remain; not a whole-outfit, containment, coplanar, self-contact or motion pass.')
by['Bone integrity'].update(status='PASS_STATIC_PRESERVATION',measurement=dict(changed_pose_bones=verify['changed_pose_bones'],rest_and_scales_exact=True),
    scope='All native rest matrices/scales and other pose bases exact. No clinical joint-range or strain claim.')
by['Wrist bend while gripping'].update(status='PARTIAL_AXES_PRESERVED',measurement=dict(hand_forearm_axis_radians=verify['hand_forearm_axis_radians'],elbow_wrist_drift_m=build['elbow_wrist_anchor_errors_m']),
    scope='Forearm axial roll with hand/forearm axes still aligned and original hand basis. Not a calibrated flexion/deviation or enclosure gate.')
by['Grip enclosure'].update(status='PARTIAL_AXIS_ONLY',measurement=dict(palm_to_actual_lance_axis_m=verify['right_palm_to_lance_axis_m'],original_fingers_exact=True),
    scope='Retained authored fingers and saved palm calibration; per-finger penetration/enclosure not measured.')
by['Team-colour mask'].update(status='PASS_LIMITED_STATIC_REVIEW',measurement=dict(tint_checks=len(tints),formula_alpha_zero_mask_error=0),
    scope='Native red/blue, paired masks, UV/corner attribute preservation and visual review. Not every team/action.')
by['Readable at sprite size'].update(status='PARTIAL_STATIC_DENSITY',measurement=dict(pixels_per_metre=57.37,facings=2,untouched_1x=True,nearest_4x=True),
    scope='Static silhouette review, not a six-of-eight-facing or attack-tip movement guarantee.')
for name in ('Rotation spikes','Loop seam','Frame budget'):
    by[name].update(status='NOT_APPLICABLE_STATIC',scope='No new clip, loop or carrier atlas.')
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
    baseline_commit='8186c925fd0d248bc1fb344211ce99b0d755fd68',inputs=inputs,tools=dict(scripts=[f.name for f in sorted(here.glob('*.py'))],blender='5.2.0 LTS fbe6228777e7',python='3.12.14',pillow='12.3.0'),
    scope='Reject inflated R14 skirt; closer static tabard/mail and minimal dependent forearm/lance carry roll, no install.',
    build=build,preservation=verify,source_contacts=baseline['contacts'],gates=gates,media=media,rounds_on_same_defect=2,
    method_change='Broad oval replaced by seated-leg-sampled narrower height profile, original waist protection and localized 3 mm mail correction. Actual lance/garment and lance/leg checks added; grip transported by a bounded axial carry roll.',
    private_trials='a and b retained for inspection; c is this candidate. b retained ten mail/thigh pairs, cleared locally in c without expanding the visible skirt.',
    renderer_settings=dict(engine='CYCLES',device='CPU',samples=32,view_transform='Standard',look='None',exposure=0,inherited_lighting=True,team_shader='sourceRGB*(1-maskR+maskR*rendererTeamRGB)'),
    reference='Retained original purchased tabard geometry/materials and actual seated leg samples. Rejected AI fit is not quality evidence; no suitable installed mounted donor, no new motion authored.',
    rights='Private-use purchased rider and Kenchoo horse noncommercial restrictions retained; no new assets or public binary redistribution.',
    deferred=['Author visual verdict','45 inherited upper mail/tunic junction crossings','Dynamic cloth and mounted actions','Containment, coplanar contacts, self-contact, strain and calibrated joint/grip limits','All atlas/export/install and in-game acceptance'],
    verdict=None,installed=False)
content=json.dumps(manifest,indent=2)+'\n';assert len(content.encode())<50000
out=here/'manifest.json';assert not out.exists();out.write_text(content)
print(json.dumps(dict(manifest_bytes=len(content.encode()),inputs=len(inputs),media=len(media),tint_checks=len(tints),gates=len(gates))))
