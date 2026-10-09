"""Native idle comparison: less air damping, optionally softer bending.

Blender args: drag|soft FRESH_OUTPUT_DIRECTORY. Preserves original approved
body/asset source and frozen native construction; no wind, noise or posing.
"""
import bpy, hashlib, json, sys
from pathlib import Path

here = Path(__file__).parent
source = Path(bpy.data.filepath)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source) == '2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7'
variant = sys.argv[-2]
choices = {
    'drag': dict(air_damping=1., bending_stiffness=.05, bending_damping=.2),
    'soft': dict(air_damping=1., bending_stiffness=.0125, bending_damping=.08),
}
assert variant in choices
params = choices[variant]
recipe = here.parent / 'rear_cloth_r10/reference_recipe_r12.py'
assert sha(recipe) == '59cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3'
code = recipe.read_text()
replacements = [
    ('P=Path(__file__).parent;', 'P=Path(__file__).parent.parent;'),
    ("CYCLIC='Walk' in SOURCE.stem", 'CYCLIC=True'),
    ('s.air_damping=1;', f"s.air_damping={params['air_damping']};"),
    ('s.bending_stiffness=.05;', f"s.bending_stiffness={params['bending_stiffness']};"),
    ('s.bending_damping=.2;', f"s.bending_damping={params['bending_damping']};"),
    ('OUT.mkdir(parents=True);', "OUT.mkdir(parents=True);(OUT/'effective_recipe.py').write_text(EFFECTIVE_CODE);"),
]
for old, new in replacements:
    assert code.count(old) == 1, (old, code.count(old))
    code = code.replace(old, new)
CLOTH_CLOCK_SCALE = 2
COLLAR_REARWARD_M = .045
HEADWIND_STRENGTH = 0.
EFFECTIVE_CODE = code
exec(compile(code, str(recipe), 'exec'), globals())
report.update(wrapper_sha256=sha(__file__),
              frozen_native_recipe_sha256=sha(recipe),
              effective_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
              variant=variant, softness_parameters=params,
              baseline_review_sha256='04a66d6d487596d05015993d2e3436c017db86efe3b4dbb6ccdad78c86d44a10',
              action='Approved standing idle; cloak softness only',
              scope='New native cloth parameter comparison with unchanged source/body/fists/equipment/materials; no wind/noise or installation.')
(OUT / 'report.json').write_text(json.dumps(report, indent=2))
print('## R13 native comparison complete', variant, OUT, flush=True)
