"""Create separate fitted recipes without changing earlier frozen paths."""
from pathlib import Path
p = Path(__file__).parent
capture = (p/'capture_addition.py').read_text()
capture_changes = {
    'Fresh saved R32 source-arm elbow patch addition audit. Never saves a .blend.': 'Fresh saved R32 radially fitted source-arm elbow patch audit. Never saves a .blend.',
    'import addition_guard as ag': 'import fitted_addition_guard as ag\nimport radial_profile as rp',
    "'TWO_SOURCE_ARM_ELBOW_UNDERLAY_ADDITIONS_ONLY'": "'TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY'",
    "recipe_path = OWN/'capture_addition.py'": "recipe_path = OWN/'capture_fitted_addition.py'",
    "plan = ag.check_plan(json.loads(plan_path.read_text()), authority['plan_digest_sha256'], baseline)": "profile = json.loads((OWN/'RADIAL_PROFILE.json').read_text())\nrp.validate_profile(profile, baseline)\nplan = ag.check_plan(json.loads(plan_path.read_text()), authority['plan_digest_sha256'], baseline, profile)",
    "['elbow_guard.py', 'addition_guard.py', 'modifier_metadata.py']": "['elbow_guard.py', 'addition_guard.py', 'fitted_addition_guard.py', 'modifier_metadata.py', 'radial_profile.py', 'RADIAL_PROFILE.json']",
    "'EXACT R31 PRESERVATION WITH TWO SOURCE-DERIVED ELBOW PATCH ADDITIONS'": "'EXACT R31 PRESERVATION WITH TWO SOURCE-DERIVED RADIAL 0.72 ELBOW PATCHES'",
    'motion_report = ag.check_motion(arrays, plan, baseline, addition_arrays)': 'motion_report = ag.check_motion(arrays, plan, baseline, addition_arrays)'
}
for before, after in capture_changes.items():
    assert before in capture, before
    capture = capture.replace(before, after)
out = p/'capture_fitted_addition.py'
assert not out.exists()
out.write_text(capture, encoding='utf-8')
utility = (p/'freeze_addition.py').read_text()
utility_changes = {
    'Root-run pure conversion/freeze of the selected exact-source patch proposal.': 'Root-run pure conversion/freeze of selected source-derived radial 0.72 patches.',
    'python freeze_addition.py': 'python freeze_fitted_addition.py',
    'import addition_guard as ag': 'import fitted_addition_guard as ag\nimport radial_profile as rp',
    "OWN/'ADDITION_HELPER_FREEZE.json'": "OWN/'FITTED_ADDITION_HELPER_FREEZE.json'",
    'plan = ag.make_plan(donor, evidence, baseline)': "profile = json.loads((OWN/'RADIAL_PROFILE.json').read_text())\n    rp.validate_profile(profile, baseline)\n    plan = ag.make_plan(donor, evidence, baseline, profile)",
    'ag.check_plan(plan, eg.digest(plan), baseline)': 'ag.check_plan(plan, eg.digest(plan), baseline, profile)',
    "['elbow_guard.py', 'addition_guard.py', 'modifier_metadata.py']": "['elbow_guard.py', 'addition_guard.py', 'fitted_addition_guard.py', 'modifier_metadata.py', 'radial_profile.py', 'RADIAL_PROFILE.json']",
    "'TWO_SOURCE_ARM_ELBOW_UNDERLAY_ADDITIONS_ONLY'": "'TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY'",
    "OWN/'capture_addition.py'": "OWN/'capture_fitted_addition.py'"
}
for before, after in utility_changes.items():
    assert before in utility, before
    utility = utility.replace(before, after)
out = p/'freeze_fitted_addition.py'
assert not out.exists()
out.write_text(utility, encoding='utf-8')
