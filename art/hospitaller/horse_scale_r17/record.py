"""Hash the inspected private round without committing model or render binaries."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
import numpy as np

parser=argparse.ArgumentParser()
for name in ('repo','private_root','palette','font','output'):
    parser.add_argument(name,type=Path)
parser.add_argument('--inspected',action='store_true',required=True)
args=parser.parse_args()
assert not args.output.exists()
round_dir=args.repo/'art/hospitaller/horse_scale_r17'
work=args.private_root/'hospitaller-horse-scale-r17'
candidate=work/'e'
source=args.private_root/'hospitaller-cross-cleanup-r16/candidate/crusader_clean_cloth_r16.blend'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
build=read(candidate/'build_receipt.json');verify=read(candidate/'verify.json')
measure=read(candidate/'measure.json');skirt=read(candidate/'skirt_check.json')
baseline=read(work/'source_measure.json');base_skirt=read(work/'source_skirt_check.json')
scene=candidate/'crusader_larger_horse_r17.blend'
assert build['candidate_sha256']==verify['candidate_sha256']==measure['source_sha256']==skirt['source_sha256']==sha(scene)
assert build['source_sha256']==sha(source)
assert skirt['contacts']==base_skirt['contacts']
assert verify['rider_scale_unchanged'] and verify['appearance_combinations']==108
assert abs(measure['hip_to_seat_z_m']-baseline['hip_to_seat_z_m'])<1e-5
assert measure['horse_bounds'][0][2]==baseline['horse_bounds'][0][2]
inputs=[]


def item(path,base,root):
    return dict(path_base=base,path=path.relative_to(root).as_posix(),sha256=sha(path),bytes=path.stat().st_size)


for path in sorted(round_dir.iterdir()):
    if path.name!='manifest.json' and path.is_file():
        inputs.append(item(path,'repo',args.repo))
for relative in ('art/hospitaller/mounted_posture_r14/fit.py',
                 'art/hospitaller/mounted_posture_r14/selection.py',
                 'art/hospitaller/cosmetics_r12/appearance.py',
                 'art/hospitaller/cosmetics_r12/gear.py',
                 'art/hospitaller/cosmetics_r12/compose.py',
                 'art/hospitaller/mounted_barding_r8/tack.py',
                 'art/hospitaller/mounted_skirt_r15/check.py'):
    inputs.append(item(args.repo/relative,'repo',args.repo))
for path in (source,scene):
    inputs.append(item(path,'private_scratch',args.private_root))
inputs.append(dict(path_base='palette_repo',path=args.palette.name,sha256=sha(args.palette),bytes=args.palette.stat().st_size))
inputs.append(dict(path_base='system_font',path=args.font.name,sha256=sha(args.font),bytes=args.font.stat().st_size))
evidence=[]
for path in sorted(work.glob('*.json')):
    evidence.append(item(path,'private_scratch',args.private_root))
for trial in ('a','b','c','d','e'):
    for path in sorted((work/trial).glob('*')):
        if path.is_file() and path.suffix in ('.json','.py'):
            evidence.append(item(path,'private_scratch',args.private_root))
framing=[];tint_count=0
for folder in (work/'source_review',candidate/'review'):
    receipt=read(folder/'render_receipt.json')
    assert receipt['paired_jobs']==10 and receipt['fixed_world_scale']
    checks=read(folder/'tint_checks.json')['checks']
    assert len(checks)==20
    for entry in checks:
        assert all(entry[key]==0 for key in ('formula_error','alpha_error','zero_mask_rgb_error','paired_alpha_error'))
        tint_count+=1
    for name in receipt['jobs']:
        image=Image.open(folder/('neutral_'+name+'.png')).convert('RGBA')
        mask=Image.open(folder/('mask_'+name+'.png')).convert('RGBA')
        assert np.array_equal(np.array(image)[:,:,3],np.array(mask)[:,:,3])
        if name.startswith(('feet','saddle')):
            continue
        box=image.getbbox();w,h=image.size
        margin=min(box[0],box[1],w-box[2],h-box[3])
        assert margin>=5,(folder,name,box)
        framing.append(dict(source='before' if folder==work/'source_review' else 'after',view=name,bbox=box,minimum_edge_margin_px=margin))
    for name in ('render_receipt.json','tint_checks.json'):
        evidence.append(item(folder/name,'private_scratch',args.private_root))
media=[]
for path in sorted((work/'review').glob('*.png')):
    assert path.stat().st_size<5_000_000
    media.append(dict(**item(path,'private_scratch',args.private_root),
                      downloads_name=path.name,dimensions=Image.open(path).size,visually_inspected=args.inspected))
assert len(media)==5
gates=[]


def gate(name,status,measurement,scope):
    gates.append(dict(name=name,status=status,measurement=measurement,scope=scope))


gate('Prop and garment intersections','fail',dict(source_mount=baseline['contacts'],candidate_mount=measure['contacts'],
     source_internal=base_skirt['contacts'],candidate_internal=skirt['contacts']),
     'Nonempty actual triangle selectors. New internal garment crossings removed; 45 inherited upper mail/tunic and many mount/saddle/barding crossings remain. Not containment/coplanar/motion coverage.')
gate('Ground clearance','pass' if min(measure['held_prop_minimum_z_m'].values())>=.005 else 'fail',measure['held_prop_minimum_z_m'],
     'Selected held lance/leaf/heater only. Lowest hoof remains inherited -4.160 mm; not a gait or ground-plane qualification.')
gate('Wrist bend while gripping','not_measured',None,'Protected source upper pose/fingers and held props exact apart from seated translation; no anatomical wrist metric calibrated in this round.')
gate('Bone integrity','pass',dict(rest_matrices_exact=True,pose_scales_and_translations_exact=True,changed_pose_bones=verify['changed_pose_bones'],
     maximum_leg_connection_error_m=max(v['connection_error_m'] for v in build['leg_fit'].values())),
     'No rider limb stretch. Horse object/rig uniformly scaled intentionally; rest bone data unchanged. Does not certify anatomical motion.')
gate('Knee and elbow direction','not_measured',build['leg_fit'],'Fixed lengths and original foot world orientations, not a clinical knee-direction test; static visual review only.')
gate('Mesh strain','not_measured',None,'Basis/UV/weights unchanged; dependent pose and reversible cloth key do deform the evaluated surface. No edge-strain comparator.')
gate('Joint limits','not_measured',None,'No physiological riding limits calibrated; do not interpret fixed-length IK or rest preservation as limits validation.')
gate('Rotation spikes','not_applicable',None,'No motion authored.')
gate('Loop seam','not_applicable',None,'No motion authored.')
gate('Balance','not_measured',dict(hip_to_seat_z_m=measure['hip_to_seat_z_m'],boot_irons=measure['boot_irons']),
     'Actual sampled saddle and iron surfaces only, not mass or complete boot support/enclosure.')
gate('Grip enclosure','not_measured',dict(maximum_held_prop_translation_error_m=max(verify['held_props_upper_garments_translation_errors_m'].values())),
     'Source fingers and prop sockets preserved; original enclosure not newly certified.')
gate('Team-colour mask','pass',dict(paired_alpha_checks=20,native_red_blue_tint_checks=tint_count,formula_error=0,zero_mask_rgb_error=0,
     material_networks_exact=verify['materials_networks_exact']),
     'Exact native formula and paired alpha on ten before/after static views; visually inspected red/blue sheet. Not in-game colour acceptance.')
gate('Blown-out metal','not_measured',None,'Metal networks preserved; no metal-only pixel segmentation, so no numeric glint qualification.')
gate('Readable at sprite size','not_applicable',dict(native_pixels_per_metre=57.37,framing=framing),
     'Static 1x/nearest 4x silhouettes inspected; weapon ready-to-hit metric cannot apply without motion.')
gate('Frame budget','not_applicable',None,'No atlas packed or carrier slot changed.')
assert len(gates)==15
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
              baseline_commit='9d138d8bd92930fd0dfaeb7fa3ed68a4beb30277',inputs=inputs,
              tools=dict(blender='5.2.0 LTS',blender_build='fbe6228777e7',threads=4,python='3.12.14',pillow='12.3.0',
                         scripts=[p['path'] for p in inputs if p['path'].endswith('.py')]),
              renderer_settings=read(candidate/'review/render_receipt.json'),
              preservation=verify,seated_fit=build,gates=gates,evidence=evidence,media=media,
              rounds_on_same_defect=1,private_trial_count=5,
              method_change='After fixed legs, unchecked leg-weight cloth and analytic-only hem trials failed, use reversible evaluated-surface compensation and bounded triangle-based contact fitting; fresh-open internal checks match source.',
              reference='Human-authored purchased rider and Kenchoo horse; no installed riding donor/route was found, no new motion. Earlier AI fits are checkpoints, not quality evidence.',
              rights='Private purchased rider redistribution unresolved; inherited Kenchoo horse CC BY-NC-SA, Naminoff tack CC BY. No new asset imported; no licensed binaries redistributed in Git.',
              rollback='Untouched packed R16 source and all five private trials retained. Cloth Basis remains exact; shape-key zero removes only static garment fitting.',
              deferred=['Author proportion verdict','Full mount/saddle/barding contact correction','Inherited 45 upper mail/tunic pairs',
                        'Riding anatomy and strain','Full boot enclosure/support','Mounted actions and cloth bake','All atlas exports and installation'],
              verdict=None,installed=False)
encoded=json.dumps(manifest,indent=2)
assert len(encoded.encode())<50_000
args.output.write_text(encoded+'\n')
print(json.dumps(dict(manifest_bytes=len(encoded.encode()),media=len(media),gates=len(gates),tint_checks=tint_count,candidate_sha256=sha(scene))),flush=True)
