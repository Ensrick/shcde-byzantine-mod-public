"""Freeze review evidence without changing the candidate or raw failed audits."""
from pathlib import Path
import datetime
import hashlib
import json
from PIL import Image

REPO = Path(__file__).resolve().parents[4]
ROOT = Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
meta = read(ROOT / 'authoring_report.json')
media = read(ROOT / 'review/receipt.json')
ready = read(ROOT / 'review_readiness.json')
candidate = Path(meta['candidate'])
digest = sha(candidate)
assert digest == meta['candidate_sha256'] == media['candidate_sha256'] == ready['candidate_sha256']
assert ready['complete_action'] and ready['core_pose_checks_passed'] and ready['protected_assets_passed']
assert not ready['aggregate_outfit_checks_passed'] and not ready['author_approval']
gif_checks = {}
for name, expected in media['outputs'].items():
    p = ROOT / 'review' / name
    assert sha(p) == expected, name
    if p.suffix == '.gif':
        with Image.open(p) as im:
            duration = 0
            for frame in range(im.n_frames):
                im.seek(frame)
                duration += im.info['duration']
            assert im.n_frames == 36 and duration == 3600
            gif_checks[name] = dict(frames=im.n_frames, total_duration_ms=duration)

observations = [
    'Inspected all five whole-action sheets, covering preparation, drive, follow-through and recovery.',
    'Inspected side frames 30/36/39/42 through the downstroke, and previously side 0/24/36/45/81/105 plus front 21.',
    'Closed fists stay on the haft in these images; no visible grip reversal. Complete weapon remains in frame.',
    'Backward step and body turn accompany the downstroke; recovery returns near the starting pose.',
    'Image review is sampled, not continuous collision certification or author approval.'
]
limitations = [
    'Two covered rear-waist skirt triangles contact the trouser seat in 73 integer poses; aggregate outfit audit remains failed.',
    'Cape is the preserved settled shape transported with the chest, not a new cloth simulation.',
    'Author motion review and final outfit cleanup precede sprite export or deployment.'
]
case_path = REPO / 'art/reference_workflow/cases/lord-overhead-active-fit-r18/case.json'
case = read(case_path)
case['candidate'] = dict(path=candidate.as_posix(), sha256=digest, action=meta['saved_action'], frames=[0, 108], fps=30)
case['required_views'] = ['front', 'quarter', 'side', 'opposite', 'rear']
case['allowed_changes'] = [
    'Native complete arm-chain poses with original R13 grasp references',
    'Body drive, backward step and recovery pose',
    'Recorded absolute clavicle pose interpolation, with actual cadence checked',
    'Weapon transform and intended upper-hand slide',
    'Rigid transport of preserved settled cape'
]
case['measurements'] = [
    '109 integer authored poses, complete 108-frame/30 fps/3.6-second cycle.',
    '865 reopened eighth-frame evaluations pass core native/hinge/wrist/grip/arm/ground/cadence checks.',
    'About 92 cm mace-head descent, 12 cm right-foot backward step, 10 degrees of rig-space vertical body turn.',
    '84 meshes, 83 rest bones and all 27 original actions preserved; raw comparator differences restricted to 14 authorized weapon/cape transform paths.',
    'Aggregate outfit checks remain failed for two covered rear-waist triangles; original guard and comparator were not weakened.'
]
case['visual_review'] = dict(status='sampled_images_reviewed_author_pending', candidate_sha256=digest,
                            reviewer='Codex', observations=observations, remaining_defects=limitations,
                            evidence=[(ROOT / 'review' / n).as_posix() for n in media['outputs']])
case['author_review'] = dict(status='not_reviewed', candidate_sha256=digest, evidence=None)
case_path.write_text(json.dumps(case, indent=2) + '\n', encoding='utf-8')

files = [ROOT / n for n in (
    'authoring_report.json', 'verification.json', 'appearance_preservation.json',
    'preservation_scope.json', 'review_readiness.json', 'skirt_diagnostic.json',
    'render_receipt.json', 'review/receipt.json')]
files += [ROOT / 'review' / n for n in media['outputs']]
scripts = ['author.py', 'reflective.py', 'fixed_girdle.py', 'diagonal_clear_cut.py',
           'build_diagonal.py', 'continuous_keys.py', 'verify_girdle.py', 'preservation.py',
           'scope_reports.py', 'render_complete.py', 'package_complete.py', 'finalize_review.py']
files += [Path(__file__).parent / n for n in scripts]
files += [REPO / n for n in (
    'art/lord/animation_review/motion_safety_r16/guard.py',
    'art/lord/animation_review/motion_safety_r16/native_profile.json',
    'art/lord/animation_review/strike_r17/body_prior.json')]
files += [case_path, Path(__file__).parent / 'SAVED_REVIEW.md']
manifest = dict(schema='lord_attack_review/1', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                candidate=case['candidate'], source=case['source_resolution'], reference=case['reference'],
                complete_action=True, core_pose_checks_passed=True, protected_assets_passed=True,
                aggregate_outfit_checks_passed=False, author_approval=False, deployed=False,
                observations=observations, known_limitations=limitations, gif_checks=gif_checks,
                files={p.as_posix(): sha(p) for p in files})
(ROOT / 'final_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(candidate=candidate.as_posix(), sha256=digest, gif_checks=gif_checks, frozen_files=len(files))))
