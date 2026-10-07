"""Record material-only evidence, original rollback and explicitly deferred gates."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
for name in ('repo','scratch','source','candidate','maps','arrays','palette','font','downloads'):
    p.add_argument(name,type=Path)
args=p.parse_args();here=Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


read=lambda path:json.loads(path.read_text())
build=read(args.candidate/'build_receipt.json');verify=read(args.candidate/'verify.json')
repair=read(args.maps/'repair_receipt.json');compose=read(args.candidate/'framed/compose_receipt.json')
candidate=args.candidate/'crusader_clean_cloth_r16.blend';baseline=args.candidate.parent/'before'
assert sha(candidate)==build['candidate_sha256']==verify['candidate_sha256']
assert sha(args.source)==build['source_sha256']==verify['source_sha256']
assert sha(args.maps/'repair_receipt.json')==build['repair_receipt_sha256']
assert verify['raw_meshes_exact']==102 and verify['derived_cloth_materials']==27 and verify['appearance_combinations']==108
assert len(compose['comparisons'])==18
assert all(c['team_mask_difference_pixels']==c['beauty_alpha_difference_pixels']==0 for c in compose['comparisons'])
tints=[]
for root in (baseline,args.candidate):
    for mode in ('proof','styles'):
        receipt=read(root/'framed'/mode/'render_receipt.json');assert receipt['source_sha256']==sha(args.source if root==baseline else candidate)
        tints.extend(read(root/'framed'/mode/'tint_checks.json')['checks'])
assert len(tints)==72
assert all(c[k]==0 for c in tints for k in ('formula_error','alpha_error','zero_mask_rgb_error','paired_alpha_error'))
roots=dict(repo=args.repo,private_scratch=args.scratch,palette_repo=args.palette.parent,system_font=args.font.parent,downloads=args.downloads)


def entry(path,base):
    return dict(path_base=base,path=path.relative_to(roots[base]).as_posix(),sha256=sha(path),bytes=path.stat().st_size)


inputs=[entry(args.source,'private_scratch'),entry(candidate,'private_scratch'),entry(args.palette,'palette_repo'),entry(args.font,'system_font')]
inputs.extend(entry(f,'repo') for f in sorted(here.iterdir()) if f.suffix in ('.md','.py','.json') and f.name!='manifest.json')
inputs.extend(entry(args.repo/'art/hospitaller'/folder/name,'repo') for folder,name in (
    ('mounted_skirt_r15','manifest.json'),('mounted_posture_r14','selection.py'),('cosmetics_r12','appearance.py'),('cosmetics_r12','compose.py'),('cosmetics_r12','README.md')))
inputs.extend(entry(f,'private_scratch') for folder in (args.arrays,args.maps) for f in sorted(folder.iterdir()) if f.suffix in ('.npy','.json','.png'))
inputs.extend(entry(args.candidate/name,'private_scratch') for name in ('build_receipt.json','verify.json','framed/compose_receipt.json'))
for root in (baseline,args.candidate):
    for mode in ('proof','styles'):
        inputs.extend(entry(f,'private_scratch') for f in sorted((root/'framed'/mode).glob('*.png')))
        inputs.extend(entry(root/'framed'/mode/name,'private_scratch') for name in ('render_receipt.json','tint_checks.json'))
media=[]
for output in compose['outputs']:
    path=args.downloads/output['name'];assert sha(path)==output['sha256']==sha(args.candidate/'framed/sheets'/path.name)
    e=entry(path,'downloads');e.update(dimensions=list(Image.open(path).size),visually_inspected=True);media.append(e)
assert len(media)==6
names=['Prop and garment intersections (crossings)','Ground clearance','Wrist bend while gripping','Bone integrity',
       'Knee and elbow direction','Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
       'Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget']
gates=[dict(name=n,status='NOT_REQUALIFIED',measurement=None,scope='No new measurement for this material-only correction.') for n in names]
by={g['name']:g for g in gates}
by['Bone integrity'].update(status='PASS_STATIC_PRESERVATION',measurement=dict(meshes_exact=102,pose_rest_object_matrices_exact=True),
    scope='Source preservation only, not clinical joint limits or a new anatomy qualification.')
by['Prop and garment intersections (crossings)'].update(status='INHERITED_PARTIAL_STATIC',measurement=dict(new_contacts_measured=False,inherited_upper_mail_tunic_pairs=45),
    scope='No geometry or pose change. R15 target checks are inherited, including its protected upper junction limitation; no motion, containment or self-contact pass.')
by['Team-colour mask'].update(status='PASS_LIMITED_STATIC_REVIEW',measurement=dict(paired_before_after_masks_exact=18,tint_formula_checks=72,network_choices_exact=27),
    scope='Native red/blue render formula, same mask and alpha pixels, actual glove guard. Not every team or action.')
by['Readable at sprite size'].update(status='PARTIAL_STATIC_DENSITY',measurement=dict(pixels_per_metre=57.37,facings=1,untouched_1x=True,nearest_4x=True),
    scope='Material proof at native density; not six-of-eight combat facing or weapon-tip motion coverage.')
for name in ('Rotation spikes','Loop seam','Frame budget'):
    by[name].update(status='NOT_APPLICABLE_STATIC',scope='No new action or carrier atlas.')
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',renderer='cycles-atlas',author_facing=True,
    baseline_commit='68d8bd804e745ce11b8d97a5ec115912c9c8f7bd',inputs=inputs,tools=dict(scripts=[f.name for f in sorted(here.glob('*.py'))],blender='5.2.0 LTS fbe6228777e7',
    python='3.12.14',pillow='12.3.0',opencv='5.0.0 private scratch install only'),
    scope='Derived donor pigment/stitched-outline cleanup across nine current mounted rider appearance choices; all geometry and pose protected.',
    repair=repair,preservation=verify,gates=gates,media=media,rounds_on_same_defect=1,
    private_trials='maps and maps_b retained. Broad and narrow smooth normal fills left visible bands; maps_c adds nearby unprinted weave residual.',
    method_change='Normal edge removal separates low-frequency field repair from cloth-weave restoration; original unselected array pixels remain exact.',
    rollback='Original packed maps and all 27 original material choices remain in the saved scene; r16_rollback_bank restores prior selection.',
    renderer_settings=dict(engine='CYCLES',device='CPU',samples=32,seed=0,adaptive_sampling=False,view_transform='Standard',look='None',exposure=0,
        inherited_lighting=True,team_shader='sourceRGB*(1-maskR+maskR*rendererTeamRGB)'),
    reference='Private purchased donor albedo/normal and retained cloth weave; earlier AI previews are diagnostic history, not appearance-quality references.',
    rights='Purchased rider redistribution rights unresolved; Kenchoo horse CC BY-NC-SA and Naminoff tack CC BY retained. No new asset or release clearance; no binaries redistributed in Git.',
    deferred=['Author visual verdict','Dynamic cloth/mounted actions','R15 inherited 45 upper mail/tunic contacts','All other anatomy/contact/strain qualifications',
        'Historical foot-atlas rebuild','All exports and installation'],verdict=None,installed=False)
content=json.dumps(manifest,indent=2)+'\n';assert len(content.encode())<50000
out=here/'manifest.json';assert not out.exists();out.write_text(content)
print(json.dumps(dict(manifest_bytes=len(content.encode()),inputs=len(inputs),media=len(media),tint_checks=len(tints),gates=len(gates))))
