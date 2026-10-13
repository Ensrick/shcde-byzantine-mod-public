"""New fold002 five-phase probe with actual shell/raw bounds, no prior edits."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
BASE = OWN.parent / 'mass4_audit'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(BASE / 'probe.py') == 'b38439835dfbb565b426a3998a6f8ba9e9a30eaf1b2697b25b5030637c10fbab'
assert sha(BASE / 'freeze.py') == 'e1441f1627ecbe59219e9f817709cf38ad082f401250555ae760805e8b14b3c4'
text = (BASE / 'probe.py').read_text()
assert text.count('pattern_mass4_v1') == 1 and text.count('mass4_audit/saved_v1') == 1
text = text.replace('pattern_mass4_v1', 'pattern_fold002_v1').replace('mass4_audit/saved_v1', 'fold002_audit/saved_v1')
old = "        row = {'frame': frame, 'actor_source_exact': True, 'scene_controls': scene_controls, 'shell_mapping_error_m': map_error,"
new = "        row = {'frame': frame, 'actor_source_exact': True, 'scene_controls': scene_controls,\n               'actual_shell_world_bounds_m': {'minimum': cv.min(axis=0).tolist(), 'maximum': cv.max(axis=0).tolist()},\n               'shell_mapping_error_m': map_error,"
assert text.count(old) == 1
text = text.replace(old, new)
old = "              'scene_controls': scene_controls,\n"
new = "              'scene_controls': scene_controls,\n              'actual_five_phase_shell_bounds_m': {'minimum': np.min([row['actual_shell_world_bounds_m']['minimum'] for row in rows], axis=0).tolist(),\n                                                  'maximum': np.max([row['actual_shell_world_bounds_m']['maximum'] for row in rows], axis=0).tolist()},\n              'next_full_check_scope': 'Not run: all121 integers plus120 replay half phases, full actual2mm shell/body integer contacts, raw/header/scene controls and loop positions/velocities; empty extras explicit.',\n"
assert text.count(old) == 1
text = text.replace(old, new)
ast.parse(text)
with (OWN / 'probe.py').open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
text = (BASE / 'freeze.py').read_text()
assert text.count('pattern_mass4_v1') == 1
text = text.replace('pattern_mass4_v1', 'pattern_fold002_v1')
text = text.replace('completed mass4 native candidate', 'completed fold002 native candidate').replace('COMPLETED MASS4 CANDIDATE', 'COMPLETED FOLD002 CANDIDATE')
ast.parse(text)
with (OWN / 'freeze.py').open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
receipt = {'status': 'NEW FOLD002 TARGETED CONTACT PROBE PREPARED; ACTUAL INPUT FREEZE PENDING',
           'proven_source_probe_sha256': sha(BASE / 'probe.py'), 'new_probe_sha256': sha(OWN / 'probe.py'),
           'new_freezer_sha256': sha(OWN / 'freeze.py'), 'actual_bounds_observations': 'Actual both-sheet/rim shell bounds at5phases; not all121 or continuous bounds',
           'native_jobs': 0, 'native_solves': 0, 'native_saves': 0, 'source_recaptures': 0}
with (OWN / 'PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
