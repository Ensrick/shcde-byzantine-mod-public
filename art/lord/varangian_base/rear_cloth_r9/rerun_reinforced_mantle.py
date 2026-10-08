"""Isolated native regional stretch-resistance test on conditioned H21 setup.

No pin/rest geometry/motion/wind/collision/bending/output changes.
The measured failing region is the 459-vertex shoulder mantle, not the
lower cape. Give it native structural/shear stiffness weights with a four
row transition. Preserve every raw native frame, including full recovery.
"""
from pathlib import Path
import sys
import hashlib
import json

runner = Path(__file__).with_name('rerun_cloth.py')
code = runner.read_text()
code = code.replace("assert profile['variant']=='bounded_collision_response'",
                    "assert profile['variant']=='reinforced_mantle'")
insertion = '''
s = cl.settings
assert s.vertex_group_structural_stiffness == ''
assert s.vertex_group_shear_stiffness == ''
assert s.tension_stiffness == s.shear_stiffness == s.compression_stiffness == 15
reinforcement = cape.vertex_groups.new(name='R9 shoulder fabric stretch resistance')
reinforcement.add(list(range(459)), 1.0, 'REPLACE')
transition_rows = profile['transition_rows']
assert transition_rows == 4
for row in range(transition_rows):
    ids = list(range(459 + row * 17, 459 + (row + 1) * 17))
    reinforcement.add(ids, (transition_rows - row) / (transition_rows + 1), 'REPLACE')
s.vertex_group_structural_stiffness = reinforcement.name
s.vertex_group_shear_stiffness = reinforcement.name
for field in ['tension_stiffness_max', 'shear_stiffness_max', 'compression_stiffness_max']:
    setattr(s, field, profile['mantle_stiffness'])
    assert abs(getattr(s, field) - profile['mantle_stiffness']) < 1e-5
(OUT/'regional_fabric.json').write_text(json.dumps(dict(group=reinforcement.name,
    mantle_vertices=list(range(459)), transition_rows=transition_rows,
    base=15, maximum=profile['mantle_stiffness'], bending=s.bending_stiffness,
    scope='Native regional stretch and shear resistance only; all attachment targets/rest geometry/native collisions/headwind/body/actions/materials retained.'), indent=2))
'''
needle = "c=cl.collision_settings"
assert code.count(needle) == 1
code = code.replace(needle, insertion + '\n' + needle)
needle = "OUT.mkdir(parents=True)"
# The runner combines this creation with an assert on the same source line.
assert code.count(needle) == 1
code = code.replace(needle, needle + ";(OUT/'recipe_effective.py').write_text(EFFECTIVE_CODE)")
code = code.replace('bounded collision-response comparison', 'regional reinforced-mantle comparison')
code = code.replace('Two native collision-response settings only.',
                    'Regional native shoulder fabric stretch/shear resistance only.')
EFFECTIVE_CODE = code
exec(compile(code, str(runner), 'exec'), globals())
report_path = OUT / 'report.json'
report = json.loads(report_path.read_text())
report['recipe_effective_sha256'] = hashlib.sha256(code.encode()).hexdigest()
report['base_runner_sha256'] = hashlib.sha256(runner.read_bytes()).hexdigest()
report['regional_fabric'] = json.loads((OUT / 'regional_fabric.json').read_text())
report['cloth_parameters']['regional_shoulder_maximum'] = profile['mantle_stiffness']
report_path.write_text(json.dumps(report, indent=2))
