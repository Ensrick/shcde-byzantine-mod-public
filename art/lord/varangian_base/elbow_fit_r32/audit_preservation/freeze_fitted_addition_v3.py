"""Root-run pure conversion/freeze of selected source-derived radial 0.72 patches.

Usage: python freeze_fitted_addition_v3.py --receipt DONOR_PATCH.json
       --candidate-sha ROOT_SELECTED_NATIVE_SHA --out ROOT_AUTHORITY_FOLDER

No Blender launch/save. Root runs this only after choosing the visual candidate.
Source-derived expected state/signature/layout/binding come from the independent
R31 baseline. Candidate presave snapshots never define expected geometry.
Existing authority files are never overwritten.
"""
import argparse
import json
from pathlib import Path
import elbow_guard as eg
import fitted_addition_guard as ag
import radial_profile as rp

OWN = Path(__file__).resolve().parent
SOURCE = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
BASELINE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
BASELINE_RECEIPT_SHA = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    eg.require(args.receipt.is_absolute() and args.out.is_absolute(), 'Use absolute receipt/output paths')
    eg.require(len(args.candidate_sha) == 64 and all(c in '0123456789abcdef' for c in args.candidate_sha),
               'Expected independently selected lowercase SHA256')
    freeze = json.loads((OWN/'FITTED_ADDITION_HELPER_FREEZE_V3.json').read_text())
    for name, expected in freeze['files'].items():
        eg.require(eg.file_sha(OWN/name) == expected, ('Addition helper changed after freeze', name))
    eg.require(eg.file_sha(SOURCE) == eg.SOURCE_SHA, 'Immutable R31 source changed')
    baseline = eg.load_baseline(BASELINE, BASELINE_RECEIPT_SHA)
    donor_receipt_sha = eg.file_sha(args.receipt)
    receipt = json.loads(args.receipt.read_text())
    eg.require(receipt['source_sha256'] == eg.SOURCE_SHA, 'Donor receipt has wrong original source')
    candidate = Path(receipt['candidate'])
    eg.require(candidate.is_absolute() and candidate != SOURCE
               and receipt['candidate_sha256'] == args.candidate_sha
               and eg.file_sha(candidate) == args.candidate_sha, 'Root selected native bytes differ')
    donor_path = Path(receipt['plan'])
    eg.require(donor_path.is_absolute() and eg.file_sha(donor_path) == receipt['plan_sha256'],
               'Donor selection plan differs from receipt')
    donor = json.loads(donor_path.read_text())
    evidence = (str(args.receipt) + ' SHA256=' + donor_receipt_sha + '; source selection ' +
                str(donor_path) + ' SHA256=' + receipt['plan_sha256'])
    profile = json.loads((OWN/'RADIAL_PROFILE.json').read_text())
    rp.validate_profile(profile, baseline)
    plan = ag.make_plan(donor, evidence, baseline, profile)
    ag.check_plan(plan, eg.digest(plan), baseline, profile)
    dependencies = dict(baseline['receipt']['dependencies'])
    for name in ['elbow_guard.py', 'addition_guard.py', 'fitted_addition_guard.py', 'modifier_metadata_v3.py', 'radial_profile.py', 'RADIAL_PROFILE.json']:
        dependencies[str(OWN/name)] = eg.file_sha(OWN/name)
    for path, expected in dependencies.items():
        eg.require(eg.file_sha(path) == expected, ('Baseline/candidate dependency changed', path))
    args.out.mkdir(parents=True, exist_ok=True)
    plan_path, authority_path = args.out/'ADDITION_PLAN.json', args.out/'ADDITION_AUTHORITY.json'
    eg.require(not plan_path.exists() and not authority_path.exists(), 'Preserve prior selected authority; use a new folder')
    plan_path.write_text(json.dumps(plan, indent=2, allow_nan=False), encoding='utf-8')
    authority = {'mode': 'TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY',
                 'source_sha256': eg.SOURCE_SHA, 'baseline_receipt_sha256': BASELINE_RECEIPT_SHA,
                 'plan_file_sha256': eg.file_sha(plan_path), 'plan_digest_sha256': eg.digest(plan),
                 'candidate_path': str(candidate), 'candidate_sha256': args.candidate_sha,
                 'capture_recipe_sha256': eg.file_sha(OWN/'capture_fitted_addition_v3.py'), 'dependencies': dependencies}
    authority_path.write_text(json.dumps(authority, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps({'plan': str(plan_path), 'plan_file_sha256': authority['plan_file_sha256'],
                      'plan_digest_sha256': authority['plan_digest_sha256'],
                      'authority': str(authority_path), 'authority_sha256': eg.file_sha(authority_path),
                      'candidate_sha256': args.candidate_sha, 'native_saves': 0}, indent=2))


if __name__ == '__main__':
    main()
