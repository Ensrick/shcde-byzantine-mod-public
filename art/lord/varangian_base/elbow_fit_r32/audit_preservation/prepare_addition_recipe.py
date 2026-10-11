"""Mechanical creation of separate addition recipe; never edits frozen recipes."""
from pathlib import Path
p = Path(__file__).parent
s = (p/'capture_candidate.py').read_text()
changes = {
    'Fresh saved R32 geometry/skin candidate audit. Never saves a .blend.': 'Fresh saved R32 source-arm elbow patch addition audit. Never saves a .blend.',
    'independently pinned saved candidate. Its desired coordinates never define': 'independently pinned saved candidate. Exact source subsets independently define',
    'import modifier_metadata as mm': 'import modifier_metadata as mm\nimport addition_guard as ag',
    "and a.name.startswith('R30_original_source_vertex')": "and (a.name.startswith('R30_original_source_vertex') or a.name in {'R32_original_arm_source_vertex', 'R32_original_arm_source_face'})",
    "if a.domain == 'POINT' and a.data_type == 'INT'": "if a.domain in {'POINT', 'FACE'} and a.data_type == 'INT'",
    "'source_id_convention': 'Stored R30_original_source_vertex value minus one is donor/original source vertex ID',": "'source_id_convention': ('Stored R32 original arm source vertex/face value minus one is original source vertex/face ID' if name.startswith('Lord_R32_Elbow_Underlay_') else 'Stored R30_original_source_vertex value minus one is donor/original source vertex ID'),",
    "'ELBOW_SOURCE_LBS_COORDINATE_WEIGHT_FIT'": "'TWO_SOURCE_ARM_ELBOW_UNDERLAY_ADDITIONS_ONLY'",
    "recipe_path = OWN/'capture_candidate.py'": "recipe_path = OWN/'capture_addition.py'",
    'plan = eg.check_plan(': 'plan = ag.check_plan(',
    "['elbow_guard.py', 'modifier_metadata.py']": "['elbow_guard.py', 'addition_guard.py', 'modifier_metadata.py']",
    "names = baseline['capture']['object_order']": "names = baseline['capture']['object_order'] + sorted(plan['objects'])",
    'len(names) == len(set(names)) == 16': 'len(names) == len(set(names)) == 18',
    "'signature': eg.check_signature(before_signature, plan, baseline)": "'signature': ag.check_signature(before_signature, plan, baseline)",
    "'raw_surfaces': eg.check_objects(objects, plan, baseline)": "'raw_surfaces': ag.check_objects(objects, plan, baseline)",
    "'metadata': eg.check_supplemental(before_extra, before_rest, baseline)": "'metadata': ag.check_supplemental(before_extra, before_rest, plan, baseline)",
    "'modifier_controls': mm.check(before_modifiers, source_modifiers)": "'modifier_controls': check_modifiers(before_modifiers, source_modifiers, plan)",
    'mm.check(mm.capture(), source_modifiers)': 'check_modifiers(mm.capture(), source_modifiers, plan)',
    'motion_report = eg.check_motion(arrays, plan, baseline, compare_hidden_arm_diagnostic=True)': "addition_arrays = {name: arrays['world_' + str(objects[name]['index'])] for name in plan['objects']}\nmotion_report = ag.check_motion(arrays, plan, baseline, addition_arrays)",
    "'R31 PRESERVATION UNDER EXPLICIT R32 ELBOW CO/WEIGHT PLAN'": "'EXACT R31 PRESERVATION WITH TWO SOURCE-DERIVED ELBOW PATCH ADDITIONS'"
}
for before, after in changes.items():
    assert before in s, before
    s = s.replace(before, after)
out = p/'capture_addition.py'
assert not out.exists(), 'Preserve existing addition recipe'
out.write_text(s, encoding='utf-8')
