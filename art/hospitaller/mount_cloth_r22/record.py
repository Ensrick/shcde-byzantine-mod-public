"""Compact review evidence; keep raw scenes, caches and measurements private."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--candidate-dir',type=Path,required=True)
p.add_argument('--review',type=Path,required=True)
p.add_argument('--downloads',type=Path,required=True)
p.add_argument('--inspection',type=Path,required=True)
p.add_argument('--early-review',type=Path)
p.add_argument('--checkpoints',type=Path)
p.add_argument('--visual-note',required=True)
a=p.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[2]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
build=json.loads((a.candidate_dir/'build.json').read_text())
audit=json.loads((a.candidate_dir/'audit.json').read_text())
media=json.loads((a.review/'media.json').read_text())
decoded=json.loads((a.inspection/'media_checks.json').read_text())
assert build['candidate_sha256']==audit['candidate_sha256']==media['candidate_sha256']
assert sha(a.candidate_dir/build['candidate'])==build['candidate_sha256']
free=max([v.get('outside_fixed_collar',0) for row in audit['contacts'] for v in row['contacts'].values()] or [0])
layers=max(row['contacts']['other garment']['all'] for row in audit['contacts'])
inputs=[]
for path in sorted([*here.glob('*.py'),*here.glob('*.md'),here.parent/'mount_dismount_r21/render.py',here.parent/'mounted_posture_r14/fit.py']):
    inputs.append(dict(path_base='repo',path=path.relative_to(repo).as_posix(),sha256=sha(path)))
inputs.extend([dict(path_base='private_r21',path='crusader_mount_r21.blend',sha256=build['source_sha256']),
    dict(path_base='private_candidate',path=build['candidate'],sha256=build['candidate_sha256']),
    dict(path_base='private_candidate',path='native_samples.npz',sha256=build['native_samples_sha256']),
    dict(path_base='private_palette',path='native-palette.json',sha256=media['palette_sha256'])])
outputs=[]
for name,item in media['media'].items():
    assert sha(a.review/name)==item['sha256']==sha(a.downloads/name)
    if name.endswith('.gif'):
        assert any(row['name']==name and row['sha256']==item['sha256'] and row['frames']==73 for row in decoded)
    outputs.append(dict(path_base='downloads',path=name,**item))
if a.early_review:
    receipt=json.loads((a.early_review/'media.json').read_text())
    assert receipt['candidate_sha256']==build['candidate_sha256']
    path=a.early_review/'Crusader_Mount_Cloth_R22.gif'
    name='Crusader_Mount_Cloth_Front_R22.gif'
    assert sha(path)==sha(a.downloads/name)==receipt['media'][path.name]['sha256']
    outputs.append(dict(path_base='downloads',path=name,sha256=sha(path),bytes=path.stat().st_size,scope='Early complete front-left motion view'))
if a.checkpoints:
    name='Crusader_Mount_Cloth_Checkpoints_R22.png'
    assert sha(a.checkpoints)==sha(a.downloads/name)
    outputs.append(dict(path_base='downloads',path=name,sha256=sha(a.checkpoints),bytes=a.checkpoints.stat().st_size,scope='Early six-checkpoint, four-angle proof'))
registry=['Ground clearance','Wrist bend while gripping','Bone integrity','Knee and elbow direction',
    'Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
    'Blown-out metal','Readable at sprite size','Frame budget']
gates=[dict(name=name,status='pending',reason='No new dedicated gate; retained R21 body/prop actions are not universal certification') for name in registry]
gates.extend([dict(name='Source Preservation',status='pass',measured=audit['preserved']),
    dict(name='Prop and garment intersections (crossings)',status='fail' if free or layers else 'partial',
        maximum_pairs_outside_fixed_collar=free,maximum_garment_pairs=layers,sampled_frames=len(audit['sampled_contact_frames']),
        scope='Reopened visible surface triangles; not continuous containment or signed shell thickness'),
    dict(name='Team-colour mask',status='partial',palette_index=1,paired_alpha_and_unmasked_pixels_exact=True,
        reason='Native palette applied; unchanged source material slots/coordinate attributes; no all-team motion review'),
    dict(name='Frozen Physics',status='pass',measured=audit['frozen']),
    dict(name='Author acceptance',status='pending')])
manifest=dict(schema='byzantine_review_manifest/1',state='PROPOSED',baseline_commit='92fd72a1',
    renderer='cycles-atlas',author_facing=True,inputs=inputs,media=outputs,gates=gates,
    tools=dict(blender='5.2.0 LTS fbe6228777e7',cycles_samples=16,view_transform='Standard',look='None',exposure=0),
    cloth_recipe=build['cloth'],garment_metrics=build['garments'],collider_inventory=build['colliders'],
    private_reports={name:sha(a.candidate_dir/name) for name in ('build.json','audit.json')},
    decoded_media_checks_sha256=sha(a.inspection/'media_checks.json'),
    visual_review=a.visual_note,rounds_on_same_defect=1,internal_trials=2,verdict=None,
    rejected_trial='A: too crumpled in four-angle proof; native/body intersections. UV cage mapping verified, not an index mismatch.',
    method_change='B: graded soft support, goal damping40, increased bending/quality; rider and equipment unchanged.',
    review_scope='Mount only, one Templar/team-on-white/Bay/gold/triangular-kite appearance; dismount cloth pass and unobstructed proof pending',
    limitations=build['limitations']+audit['limitations'],deployment='No sprites, runtime changes, game launch or installation; not a FINAL input')
assert len(json.dumps(manifest))<50_000
(here/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(state='PROPOSED',maximum_free_pairs=free,maximum_garment_pairs=layers,media=len(outputs))))
