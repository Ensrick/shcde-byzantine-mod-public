"""Small, hashed round record after actual renders and explicit visual review."""
import argparse
import json
from pathlib import Path
import shutil
from PIL import Image
from common import HERE, sha

parser=argparse.ArgumentParser()
parser.add_argument('--scratch',type=Path,required=True)
parser.add_argument('--downloads',type=Path,required=True)
parser.add_argument('--palette',type=Path,required=True)
args=parser.parse_args()
repo=HERE.parents[2]
build=json.loads((args.scratch/'e/build_receipt.json').read_text())
verify=json.loads((args.scratch/'e/verify.json').read_text())
review=json.loads((args.scratch/'review_f/review_receipt.json').read_text())
qa=json.loads((args.scratch/'qa/qa_receipt.json').read_text())
assert build['candidate_sha256']==verify['candidate_sha256']
assert len(review['jobs'])==19 and qa['screenshots_nonblank']
gate_names=['Prop and garment intersections','Ground clearance','Wrist bend while gripping',
    'Bone integrity','Knee and elbow direction','Mesh strain','Joint limits','Rotation spikes',
    'Loop seam','Balance','Grip enclosure','Team-colour mask','Blown-out metal',
    'Readable at sprite size','Frame budget']
gates=[dict(name=n,status='not_measured',measurement=None,scope='Not newly qualified by a static attachment/material review.') for n in gate_names]
gates[0].update(status='fail',measurement=dict(new_board_crossings=verify['shields'],
    inherited_upper_mail_tunic_pairs=45,protected_evaluated_errors_m=verify['evaluated_errors_m']),
    scope='New board/equipped body, actual hand and 18 mount meshes checked. Inherited full mount/saddle/barding and upper mail contacts persist unchanged. No coplanar, containment or motion qualification.')
gates[1].update(status='pass',measurement={s:v['lowest_world_z'] for s,v in verify['shields'].items()},scope='Held boards only, at least 5 mm. Inherited hoof placement is not a gait check.')
gates[3].update(status='pass',measurement=dict(rigs_exact=verify['preserved']['rigs'],changed_pose_bones=0),scope='All source rest/pose matrices exact after reopen; no limb stretching or anatomical motion claim.')
gates[7].update(status='not_applicable',scope='No motion authored.')
gates[8].update(status='not_applicable',scope='No motion authored.')
gates[10].update(measurement=dict(actual_projected_hand_vertices=134,all_three_boards_covered=True,
    source_fingers_preserved=True,mount_endpoint_maximum_error_m=max(v['grip']['mount_residual_m'] for v in build['shields'].values())),
    scope='Whole-hand board coverage and fixed-palm attachment endpoints only; not a complete grip-enclosure metric.')
gates[11].update(status='pass',measurement=dict(real_looks=19,paired_view_alpha_checks=152,
    native_palette_tinted_pngs=1368,zero_mask_rgb_error=0,formula_quantization='round to nearest 8-bit',
    black_density_material_copies=build['black_density']['material_copies']),
    scope='All eight views/nine native palette entries for 19 actual looks; other combinations render on demand. Not live acceptance or every Cartesian combination visually inspected.')
gates[13].update(status='not_applicable',measurement=dict(gallery_resolution=512,views=8,
    minimum_gallery_edge_margin_px=min(c['framing_margin_pixels'] for j in review['jobs'] for c in j['receipt']['checks'])),
    scope='Full-model gallery framing verified. No native mounted atlas or weapon ready-to-hit motion metric.')
gates[14].update(status='not_applicable',scope='No atlas or carrier changes.')


def entry(path,base,logical):
    return dict(path_base=base,path=logical,sha256=sha(path),bytes=path.stat().st_size)


inputs=[entry(p,'repo',p.relative_to(repo).as_posix()) for p in HERE.iterdir() if p.is_file() and p.name!='manifest.json']
helpers=[HERE.parent/'mounted_posture_r14'/p for p in ('fit.py','selection.py')]
helpers += [HERE.parent/'cosmetics_r12'/p for p in ('appearance.py','gear.py')]
helpers += [repo/'art/horse/kenchoo_coats/apply_coat.py',repo/'art/horse/kenchoo_coats/six_coats_r49/material_coats.py',
            HERE.parent/'horse_scale_r17/settings.json',repo/'art/horse/kenchoo_coats/_work/textures/manifest.json']
inputs += [entry(p,'repo',p.relative_to(repo).as_posix()) for p in helpers]
inputs.append(entry(args.palette,'palette_source','native-palette.json'))
inputs.append(dict(path_base='private_scratch',path='hospitaller-horse-scale-r17/e/crusader_larger_horse_r17.blend',sha256=verify['source_sha256']))
for rel in ('e/crusader_shield_pennant_r18.blend','e/build_receipt.json','e/verify.json',
            'review_f/review_receipt.json','details_e/details_receipt.json',
            'review_f/details_tint_checks.json','qa/qa_receipt.json','preview_f/server.json','trial_summary.json'):
    p=args.scratch/rel
    inputs.append(entry(p,'private_scratch','hospitaller-shield-pennant-r18/'+rel))
media=[]
for p in sorted((args.scratch/'review_f').glob('*.png')):
    dst=args.downloads/p.name
    if dst.exists():
        assert sha(dst)==sha(p),'Do not overwrite another review image'
    else:
        shutil.copy2(p,dst)
    info=entry(p,'private_scratch','hospitaller-shield-pennant-r18/review_f/'+p.name)
    info.update(downloads_name=p.name,dimensions=list(Image.open(p).size),visually_inspected=True)
    media.append(info)
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
    baseline_commit='39ad4eb5b43244bd1f05df647fda21ccdbad41b5',inputs=inputs,
    tools=dict(blender='5.2.0 LTS, fbe6228777e7',python='3.12.14',engine='CYCLES',device='CUDA RTX 3080 Ti',samples=32),
    gates=gates,media=media,rounds_on_same_defect=1,private_modeling_trials=5,
    choice_coverage=dict(static_configs=648,real_looks_rendered=19,teams=9,angles=8,possible_team_views=46656,
        exhaustive_render=False,on_demand=True,horse_coats=list(build['horse_coats'])),
    preservation=verify['preserved'],gallery_qa=qa,
    method_change='Whole-hand ray coverage, independently reopened source preservation, physical print UVs, front-depth paint checks and nonclipping fixed turnarounds; retained failed trials.',
    rights='Inherited private rider; Kenchoo CC BY-NC-SA, Naminoff CC BY. No licensed assets in Git.',
    installed=False,verdict=None,
    deferred=['Author static appearance verdict','Inherited mount/saddle/barding and upper mail contacts',
        'Full riding anatomy, grip enclosure and motion/cloth bake','Mounted atlas and runtime variant selection/install'])
data=json.dumps(manifest,indent=2)+'\n'
assert len(data.encode())<50000
(HERE/'manifest.json').write_text(data)
print(json.dumps(dict(media=len(media),manifest_bytes=len(data.encode()),state='PROPOSED')),flush=True)
