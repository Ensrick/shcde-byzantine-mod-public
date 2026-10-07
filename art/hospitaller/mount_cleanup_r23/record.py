"""Compact review record; raw poses, cache and media remain private."""
import argparse
import hashlib
import json
from pathlib import Path

sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--native-parent',type=Path,required=True)
p.add_argument('--native-samples',type=Path,required=True)
p.add_argument('--native-receipt',type=Path,required=True)
a=p.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[2]
audit=json.loads((a.out/'audit.json').read_text())
render=json.loads((a.out/'review_raw/render.json').read_text())
media=json.loads((a.out/'review/media.json').read_text())
decoded=json.loads((a.out/'inspection/media_checks.json').read_text())
build=json.loads((a.out/'build.json').read_text())
native=json.loads(a.native_receipt.read_text())
assert all(r['candidate_sha256']==sha(a.scene) for r in (audit,render,media))
assert audit['source_sha256']==sha(a.source)
assert build['source_sha256']==sha(a.native_parent)==native['candidate_sha256']
assert build['source_samples_sha256']==sha(a.native_samples)==native['native_samples_sha256']
assert native['source_sha256']==sha(a.source)
maxima={}
for row in audit['contacts']:
    for name,value in row['contacts'].items():
        key=row['garment']+' / '+name
        if key not in maxima or value['all']>maxima[key]['all']:
            maxima[key]=dict(frame=row['frame'],**value)
inputs=[dict(path_base='repo',path=str(path.relative_to(repo)).replace('\\','/'),sha256=sha(path))
    for path in sorted(here.iterdir()) if path.suffix in ('.py','.md')]
inputs += [dict(path_base='repo',path=str(path.relative_to(repo)).replace('\\','/'),sha256=sha(path))
    for path in (here.parent/'mount_dismount_r21/render.py',
                 here.parent/'mounted_posture_r14/fit.py',
                 here.parent/'mount_cloth_r22/manifest.json')]
inputs += [dict(path_base='source_r22',path=a.source.name,sha256=sha(a.source)),
    dict(path_base='candidate',path=a.scene.name,sha256=sha(a.scene)),
    dict(path_base='native_i',path=a.native_parent.name,sha256=sha(a.native_parent)),
    dict(path_base='native_i',path=a.native_samples.name,sha256=sha(a.native_samples)),
    dict(path_base='native_i',path=a.native_receipt.name,sha256=sha(a.native_receipt)),
    dict(path_base='palette',path=a.palette.name,sha256=sha(a.palette))]
gates=[dict(name='Source preservation',status='pass',measured=audit['preserved']),
    dict(name='Frozen replay',status='pass',measured=audit['frozen']),
    dict(name='Prop and garment intersections',status='fail' if any(v['all'] for v in maxima.values()) else 'pass',
        measured=maxima,coverage_frames=len(audit['sampled_contact_frames']),
        limitations='Actual sampled triangle crossings, not continuous containment or self-contact'),
    dict(name='Review encoding/framing/palette',status='pass',measured=dict(decoded=decoded,
        views=media['views'],frames=len(media['frames']),native_tint_formula=media['native_tint_formula']))]
for name in ('Ground clearance','Wrist bend while gripping','Bone integrity','Knee and elbow direction',
    'Mesh strain','Joint limits','Rotation spikes','Loop seam','Balance','Grip enclosure',
    'Team-colour mask','Blown-out metal','Readable at sprite size','Frame budget'):
    gates.append(dict(name=name,status='not_checked',reason='Cloth-only review; original motion/materials retained, not newly certified; no atlas/game tests'))
receipt=dict(schema='byzantine_review_manifest/1',state='PROPOSED',baseline_commit='4e3436b40c61196081d853e5041fd988311391a4',
    renderer='cycles-atlas',author_facing=True,inputs=inputs,
    tools=dict(blender='5.2.0 LTS fbe6228777e7',build='transport.py on frozen native-I samples',
        native_builder='native.py --guided --quality 32',
        native_i_builder_sha256='eeb16dca6457fc200841edfa0fa067b287ba4baf46eafbfb03810b1210b09c70',
        native_builder_note='Current native.py also has the later J/reuse branch and corrected receipt metadata; original I scene/samples are the replay authority',
        render='art/hospitaller/mount_dismount_r21/render.py',audit='audit.py'),
    method='Guided native cages against isolated actual moving collision copies, followed by triangle-frame detail transport and uniform display shell',
    native_parameters=dict(garments=native['garments'],collider_count=len(native['colliders']),
        headwind=[0,1,0],strength=8,response=.06,noise=0,preroll_frames=48,
        collision_quality=24,original_receipt_metadata_error='Top-level I receipt says 12; per-garment values and actual settings are 24; original receipt preserved'),
    display_correction=build['garments'],
    gates=gates,rounds_on_same_defect=1,internal_trials=['A','B','C','D','E','F2','G','H2','H3','I','transport-I','J','K'],
    changed_method='Normal/ray/radial display edits failed; actual moving colliders improved several native contacts. Unguided J bunched excessively and was rejected. K retains I with triangle-frame detail transport and paired physical shell; crossing gate still fails',
    media=[dict(path_base='downloads',path=name,**record) for name,record in media['media'].items()],
    evidence=[dict(path_base='candidate',path=str(path.relative_to(a.out)).replace('\\','/'),sha256=sha(path))
        for path in (a.out/'build.json',a.out/'audit.json',a.out/'review_raw/render.json',a.out/'review/media.json',a.out/'inspection/media_checks.json')],
    visual_review='Complete encoded front/left/rear/right sequences decoded and inspected; draft has unresolved cloth/body and cloth-layer overlap; not clearance-approved',verdict=None,
    deferred=['Dismount cloth','Further mounted actions','All shield/cosmetic motion variants','Native-size sprites and runtime testing','Installation'])
(here/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(candidate_sha256=sha(a.scene),contact_gate=gates[2]['status'],contact_maxima=maxima)))
