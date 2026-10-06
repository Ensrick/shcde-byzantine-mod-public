"""Record frozen local review inputs, honest gate coverage and media hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image

sys.dont_write_bytecode=True
p=argparse.ArgumentParser()
for name in ('repo','scratch','candidate','baseline','source','palette','font','downloads'):
    p.add_argument(name,type=Path)
args=p.parse_args();here=Path(__file__).resolve().parent
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text())
build=read(args.candidate/'build_receipt.json');verify=read(args.candidate/'verify_final.json')
audit=read(args.candidate/'audit.json');baseline=read(args.baseline/'audit.json')
source_hash=sha(args.source);candidate_hash=sha(args.candidate/'crusader_mounted_fit_r14.blend')
assert source_hash==build['source_sha256']==verify['source_sha256']
assert candidate_hash==build['candidate_sha256']==verify['candidate_sha256']==audit['source_sha256']
assert build['settings_sha256']==sha(here/'fit_settings.json')
contacts=audit['contacts'];values=[]
for name,entry in contacts.items():
    values.extend([entry['triangle_pairs']] if 'triangle_pairs' in entry else entry.values())
assert values and max(values)==0
assert all(r['vertices']>0 and r['triangles']>0 for r in audit['regions'].values())
checks=[]
for folder in (args.candidate/'review',args.candidate/'native',args.candidate/'attachment_final',args.baseline):
    checks.extend(read(folder/'tint_checks.json')['checks'])
assert len(checks)==38
for check in checks:
    assert all(check[k]==0 for k in ('formula_error','alpha_error','zero_mask_rgb_error','paired_alpha_error'))


def entry(path,base):
    root={'repo':args.repo,'private_scratch':args.scratch,'palette_repo':args.palette.parent,
          'system_font':args.font.parent,'downloads':args.downloads}[base]
    return dict(path_base=base,path=path.relative_to(root).as_posix(),sha256=sha(path),bytes=path.stat().st_size)


inputs=[entry(args.source,'private_scratch'),entry(args.candidate/'crusader_mounted_fit_r14.blend','private_scratch'),
        entry(args.palette,'palette_repo'),entry(args.font,'system_font')]
inputs.extend(entry(path,'repo') for path in sorted(here.iterdir()) if path.suffix in ('.py','.md','.json') and path.name!='manifest.json')
inputs.extend(entry(args.repo/('art/hospitaller/cosmetics_r12/'+name),'repo') for name in ('appearance.py','gear.py','compose.py'))
inputs.extend(entry(args.repo/'art/hospitaller/cosmetics_r13'/name,'repo') for name in ('manifest.json','README.md'))
for folder in (args.candidate/'review',args.candidate/'native',args.candidate/'attachment_final',args.baseline):
    inputs.extend(entry(path,'private_scratch') for path in sorted(folder.glob('*.png')))
    inputs.extend(entry(folder/name,'private_scratch') for name in ('render_receipt.json','tint_checks.json'))
inputs.extend(entry(args.candidate/name,'private_scratch') for name in ('build_receipt.json','audit.json','verify_final.json','compose_receipt.json'))
inputs.append(entry(args.baseline/'audit.json','private_scratch'))
media=[]
for path in sorted(args.downloads.glob('Crusader_Mounted_*_R14.png')):
    e=entry(path,'downloads');e.update(visually_inspected=True,dimensions=list(Image.open(path).size));media.append(e)
assert len(media)==4
names=['Prop and garment intersections (crossings)','Ground clearance','Wrist bend while gripping',
       'Bone integrity','Knee and elbow direction','Mesh strain','Joint limits','Rotation spikes','Loop seam',
       'Balance','Grip enclosure','Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget']
gates=[dict(name=n,status='NOT_REQUALIFIED',measurement=None,
            scope='Static review; this gate has not been implemented or measured for this riding candidate.') for n in names]
byname={g['name']:g for g in gates}
byname[names[0]].update(status='PASS_LIMITED_STATIC',measurement=dict(max_selected_triangle_pairs=0,contacts=contacts,regions=audit['regions']),
    scope='One saved pose; nonempty evaluated surfaces and triangle crossings only. No coplanar/contained-volume, grip enclosure or moving cloth certification.')
byname['Bone integrity'].update(status='PASS_STATIC',measurement=dict(rest_matrix_error=verify['rest_matrix_error'],scale_error=verify['scale_error'],original_finger_bases_exact=True),
    scope='Native hierarchy, rest matrices and fingers exact; scale error under 1e-6. Not a joint-range or strain pass.')
byname['Wrist bend while gripping'].update(status='PARTIAL_AXIS_ONLY',measurement=dict(hand_bone_axis_angle_degrees=[build['limbs'][s+' arm']['distal_axis_angle_degrees'] for s in ('Right','Left')]),
    scope='Hand/forearm bone axes aligned; not a clinical wrist-bend or palm-roll/enclosure certification.')
byname['Grip enclosure'].update(status='PARTIAL_ATTACHMENT_ONLY',measurement=dict(lance_axis_error_m=verify['right_palm_to_actual_lance_axis_m'],band_mount_errors_m=verify['strap_board_mount_errors_m']),
    scope='Attachment axis and board endpoints only; no per-finger penetration/enclosure gate.')
byname['Team-colour mask'].update(status='PASS_LIMITED_REVIEW',measurement=dict(tint_checks=len(checks),formula_error=0,alpha_error=0,zero_mask_error=0,paired_alpha_error=0),
    scope='Exact native red/blue formula and paired alpha; explicit glove exclusion, white cross/metal preservation and visual sheets. Not all team colors or every frame.')
byname['Readable at sprite size'].update(status='PARTIAL_STATIC_DENSITY',measurement=dict(pixels_per_metre=57.37,fitting_diameter_m=.040,diameter_pixels_before_foreshortening=2.2948,facings=2),
    scope='Untouched 300x300 1x views and nearest 4x enlargement; no attack-tip movement or six-of-eight-facing guarantee.')
for name in ('Rotation spikes','Loop seam','Frame budget'):
    byname[name].update(status='NOT_APPLICABLE_STATIC',scope='No new animation, loop or carrier atlas in this round.')
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
    baseline_commit='341a85d21a59026bbbe9db3888b4c4daec1876fc',
    scope='Mounted posture, larger round fittings and heater support, static arm/garment and leg/skirt fit; inherited glove-mask spill excluded. No runtime or animation install.',
    inputs=inputs,tools=dict(scripts=[path.name for path in here.glob('*.py')],blender='5.2.0 LTS fbe6228777e7',python='3.12.14',pillow='12.3.0'),
    preservation=verify,build_summary={k:v for k,v in build.items() if k not in ('skirt',)},
    skirt_summary={k:v for k,v in build['skirt'].items() if k!='changed_vertex_ids'},
    renderer_settings=dict(engine='CYCLES',device='CPU',samples=32,view_transform='Standard',look='None',exposure=0,inherited_lighting=True,
       team_shader='sourceRGB*(1-maskR+maskR*rendererTeamRGB)',native_pixels_per_metre=57.37),
    gates=gates,media=media,rounds_on_same_defect=1,
    tests=dict(blender_fixtures_passed=5,known_bad_crossing_fixture_detected=True,known_bad_cases_rejected=['empty surface selector','unreachable limb target'],
       known_bad_source=dict(right_arm_mantle=baseline['contacts']['R12 | shoulder mantle']['Right_arm'],right_arm_cape=baseline['contacts']['R12 | back cape']['Right_arm'],
                            cloth_legs=baseline['contacts']['outer_skirt/legs']['triangle_pairs'],mail_legs=baseline['contacts']['mail_skirt/legs']['triangle_pairs'])),
    local_iteration_notes='Private trials a through o preserved; p is the final static candidate. Pose-angle skirt mapping folded faces; bind-space panel order plus local topology changed the method. Triangulate garment quads before fitting to stop fresh-open crossings. Coupled shield-side arm plus minimal rigid board clearance replaced excessive stand-offs. Inherited glove UV mask spill found by colored close-up; original hand UVs checked exact before exclusion. Fresh-open selection caught unused appearance materials being discarded; fake users now retain all nine.',
    recipe_note='All final views use the current recipe. The isolated rear attachment camera derives from the actual board normal. Final attachment is separately rendered from the same candidate and is the view used in the Details sheet.',
    rights=dict(source='Existing private packed R13/R12 composites and their retained CREDITS provenance.',new_downloads_or_ai_images=0,
                limitations='Purchased rider private-use and Kenchoo horse noncommercial limits retained; no public licensed binary redistribution approval.'),
    deferred=['Author visual verdict','Mounted gait/cloth simulation and secure animated cape attachment','Saddle/stirrup/sole and balance review','Per-finger grip and whole-body strain/joint-limit checks','Other two shields in the changed arm pose','Metal highlight count at new orientations','All atlas export, installation and in-game acceptance'],
    verdict=None,installed=False)
content=json.dumps(manifest,indent=2)
assert len(content.encode())<50000
out=here/'manifest.json';assert not out.exists();out.write_text(content+'\n')
print(json.dumps(dict(manifest_bytes=len(content),inputs=len(inputs),media=len(media),gates=len(gates),tint_checks=len(checks))))
