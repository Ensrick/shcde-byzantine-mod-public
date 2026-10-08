"""Causal control: same frozen shoulder-fabric setup, only wind strength zero.

This diagnoses the rejected candidate; it is not a promoted art correction.
No attachment/material/body/collision/rest/stiffness/solver/output changes.
"""
from pathlib import Path
import json
import hashlib

runner = Path(__file__).with_name('rerun_cloth.py')
code = runner.read_text()
code = code.replace("assert profile['variant']=='bounded_collision_response'",
                    "assert profile['variant']=='windoff_cause'")
insertion = '''
wind = bpy.data.objects['Lord R11 steady headwind']
assert wind.field.type == 'WIND' and abs(wind.field.strength - 2.0) < 1e-6
assert wind.field.noise == 0 and wind.field.flow == 0
wind.field.strength = 0.0
(OUT/'wind_change.json').write_text(json.dumps(dict(before=2.0,after=0.0,
    scope='Only native steady wind strength changes; same starting geometry, goals, body/action, colliders, fabric settings and frame clock. Includes wind-free settling as part of this control.'),indent=2))
'''
assert code.count('c=cl.collision_settings') == 1
code = code.replace('c=cl.collision_settings', insertion + '\nc=cl.collision_settings')
assert code.count('OUT.mkdir(parents=True)') == 1
code = code.replace('OUT.mkdir(parents=True)',
    "OUT.mkdir(parents=True);(OUT/'recipe_effective.py').write_text(EFFECTIVE_CODE)")
code = code.replace('bounded collision-response comparison', 'zero-wind causal control')
EFFECTIVE_CODE = code
exec(compile(code, str(runner), 'exec'), globals())
report_path = OUT / 'report.json'
report = json.loads(report_path.read_text())
report['headwind']['strength'] = 0.0
report['recipe_effective_sha256'] = hashlib.sha256(code.encode()).hexdigest()
report['base_runner_sha256'] = hashlib.sha256(runner.read_bytes()).hexdigest()
report['scope'] = 'Causal zero-wind control of rejected shoulder-fabric candidate. Exact raw native solve; all other model/motion/settings retained. No acceptance/export/deployment.'
report_path.write_text(json.dumps(report, indent=2))
