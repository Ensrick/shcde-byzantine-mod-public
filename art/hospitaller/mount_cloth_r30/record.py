"""Portable record of failed controls and an optional pending cape proposal."""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--private',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--selected',type=Path)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--review-files',type=Path,nargs='*',default=[])
p.add_argument('--inspected-decoded',action='store_true')
a = p.parse_args()
assert not a.out.exists()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
receipt = lambda path: dict(sha256=sha(path),bytes=path.stat().st_size)
trials = {}
for folder in sorted(a.private.iterdir()):
    if not folder.is_dir() or not (folder/'build.json').exists():
        continue
    build = json.loads((folder/'build.json').read_text())
    assert sha(folder/'crusader_free_cape_r30.blend') == build['candidate_sha256']
    assert sha(folder/'native_samples.npz') == build['samples_sha256']
    reports = {name:receipt(folder/name) for name in (
        'build.json','setup.json','native_setup.blend','diagnosis.json','hanging-diagnosis.json',
        'contacts.json','audit.json','assets.json','key-raw/render.json',
        'review-raw/render.json','review/media.json','review/all-decoded/manifest.json')
        if (folder/name).exists()}
    trials[folder.name] = dict(scene_sha256=build['candidate_sha256'],
        native_samples_sha256=build['samples_sha256'],settings=build['settings'],
        recipe_sha256=build.get('recipe_sha256','fbe08f43469200e2ff400fd5cdf90321479b72886b6abcaacf9a4e9565d28b98'),
        reports=reports)

selected = None
if a.selected:
    folder = a.selected
    build = json.loads((folder/'build.json').read_text())
    audit = json.loads((folder/'audit.json').read_text())
    assets = json.loads((folder/'assets.json').read_text())
    media = json.loads((folder/'review/media.json').read_text())
    assert build['state'] == 'PROPOSED' and build['settings']['object_collision']
    assert build['candidate_sha256'] == audit['candidate_sha256'] == assets['candidate_sha256'] == media['candidate_sha256']
    assert not audit['mesh_errors'] and not audit['action_errors'] and not audit['enabled_physics']
    assert audit['rest_equal'] and audit['half_frame_pose_samples'] == 287
    assert max(audit['maximum_pose_basis_difference'],audit['maximum_prop_matrix_difference'],
               audit['native_display_playback_max_m'],audit['actual_collider_max_error_m']) < 1e-5
    assert audit['collar_error_max_m'] < .001
    assert not assets['different_materials'] and not assets['different_images']
    assert len(media['views']) == 4 and len(media['frames']) >= 37
    pages = sorted((folder/'review/all-decoded').glob('*.png'))
    assert a.inspected_decoded and len(pages) == 12
    selected = dict(folder=folder.name,scene_sha256=build['candidate_sha256'],
        method=build['method'],settings=build['settings'],audit=audit,assets=assets,
        review=dict(frames=media['frames'],views=media['views'],timing=media['timing'],
                    renderer=media['renderer'],author_verdict='Pending',
                    agent_inspection=dict(decoded_pages={f.name:receipt(f) for f in pages},
                        coverage='All 49 decoded frames in each GIF; four views, 12 pages',
                        verdict='Review candidate only; remaining folds and cloth-layer intersections',
                        mantle='Unchanged, not newly approved')))
    assert len(a.review_files) == 3

record = dict(state='PROPOSED' if selected else 'OPEN',
    rejected_source=dict(commit='59d2e51f',scene_sha256='e36a6592d52b28a6da118bdcc3aff485fb05e1dca75b6924cd635f880376237c',
        user_verdict="The cape looks like a potato chip. It's not moving. What are you talking about?"),
    protected=dict(R28='Resting shield fit only; complete mounting action remains pending',
                   R26='95354a78, standing-relative seated sword/scabbard angle only',
                   mantle='Unchanged R29 mantle, not newly approved'),
    trials=trials,selected=selected,palette=receipt(a.palette),
    media={f.name:receipt(f) for f in a.review_files},
    scripts={f.name:receipt(f) for f in Path(__file__).parent.glob('*.py')},
    preserved_private_scripts={f.name:receipt(f) for f in a.private.glob('build-*-preserved.py')},
    limitations=['Deformation/free panels are not a visual or contact quality certificate',
                 'Failure review records self-rejected controls separately from author rejection',
                 'No whole-action approval, dismount, export, game, installation or publication'])
a.out.write_text(json.dumps(record,indent=2)+'\n')
assert a.out.stat().st_size < 50000
print(record['state'],a.out.stat().st_size,flush=True)
