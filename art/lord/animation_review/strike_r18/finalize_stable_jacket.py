"""Freeze the corrected garment review and its remaining limitations."""
import json,hashlib,datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19')
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read(ROOT/'jacket_fix.json');v=read(ROOT/'reopened_audit.json');p=read(ROOT/'preservation_scope.json');r=read(ROOT/'review/receipt.json')
assert sha(m['candidate'])==m['candidate_sha256']==v['candidate_sha256']==p['candidate_sha256']==r['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
assert v['all_30_actions_identical'] and v['all_109_integer_rig_poses_and_weapon_transforms_identical'] and v['nongold_body_polygons_preserved_within_2e_6_m']
observations=[
 'All five complete contact sheets inspected, including the previously disappearing frame 36.',
 'The jacket covering remains present through preparation, drive and recovery in the rendered samples.',
 'Preview grain is reduced by 16 samples/denoising; actual material and image hashes remain unchanged.',
 'Stable GIF palette avoids per-frame quantization changes. Full author review remains pending.'
]
case=dict(schema='byzantine_animation_case/1',unit='lord',scope='garment_flicker_correction',request='Preserve the improved complete attack; fix flickering and disappearing torso covering',
 source_resolution=dict(scene=m['source'],sha256=m['source_sha256'],reason='R18 complete action reviewed by author as much better; disappearance correction requested'),
 candidate=dict(path=m['candidate'],sha256=m['candidate_sha256'],action=m['action']),
 allowed_changes=['Derived fixed-trim jacket/body mesh and its local modifier stack','Transfer missing generated coat-boundary weights from source garment','Preview rendering/packaging settings'],
 protected_details=['All 30 actions','Original fists and native rig','83 unrelated meshes','All materials and images','Original raw body donor retained','Noncoat body surfaces'],
 measurements=dict(topology_integer_samples=109,noncoat_max_surface_error_m=v['noncoat_max_surface_error_m'],maximum_coat_armor_triangle_pairs=max(x['new_coat_armor_pairs'] for x in v['samples']),
                   other_semantic_meshes_unchanged=83,all_actions_unchanged=30,materials_and_images_unchanged=True),
 known_limitations=m['known_limitations'],visual_review=dict(status='sampled_images_reviewed_author_pending',observations=observations),author_review=dict(status='not_reviewed'),game_deployment=False)
case_dir=REPO/'art/reference_workflow/cases/lord-jacket-flicker-r19';case_dir.mkdir(exist_ok=True);case_path=case_dir/'case.json';case_path.write_text(json.dumps(case,indent=2)+'\n')
files=[ROOT/n for n in ('jacket_fix.json','reopened_audit.json','appearance_preservation.json','preservation_scope.json','render_receipt.json','review/receipt.json')]
files += [ROOT/'review'/n for n in r['outputs']]
files += [HERE/n for n in ('fix_jacket_flicker.py','audit_stable_jacket.py','preserve_stable_jacket.py','scope_stable_jacket.py','render_stable_jacket.py','check_stable_cameras.py','package_stable_jacket.py','finalize_stable_jacket.py','R19_JACKET_FLICKER.md')]
files += [REPO/n for n in ('art/lord/animation_review/guard_attachment_bindings.py','art/lord/model_edits/r5/manifest.json','art/lord/model_edits/hammered_helmet_r37.py','art/tools/gear_kit.py','art/tools/anim_cookbook.py','art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/sprite_config.json')]
files += [case_path]
manifest=dict(schema='lord_jacket_review/1',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=case['candidate'],source=case['source_resolution'],
              fixed_intermittent_geometry_loss=True,original_motion_unchanged=True,complete_costume_clearance=False,author_approval=False,deployed=False,
              observations=observations,known_limitations=case['known_limitations'],files={x.as_posix():sha(x) for x in files})
(ROOT/'final_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(dict(candidate=m['candidate'],sha256=m['candidate_sha256'],frozen_files=len(files))))
