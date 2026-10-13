"""Full clean native replay gated on the actual contact-only recipe comparison."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import sha

stage = Path(sys.argv[sys.argv.index('--stage') + 1])
receipt = json.loads(stage.with_name('contact_shell.json').read_text())
proof = json.loads(stage.with_name('shell_settings.json').read_text())
probe = json.loads(stage.with_name('moving_probe.json').read_text())
containment = json.loads(stage.with_name('initial_containment.json').read_text())
assert sha(stage) == receipt['candidate_sha256'] == proof['after_sha256'] == probe['stage_sha256']
assert containment['source_sha256'] == receipt['candidate_sha256']
assert containment['free_contacts_clear'], 'Native collision input penetration blocks full bake'
assert proof['exact_other_recipe_equal'] and not proof['differing_categories']
assert len(probe['rows']) == 61 and max(row['maximum_edge_ratio'] for row in probe['rows']) < 3
implementation = HERE / 'build_clean.py'
code = implementation.read_text()
marker = "    r['correction_round']='R25 clean relaxed startup, original mass and headwind'"
assert code.count(marker) == 1
code = code.replace(marker, "    r['correction_round']='R25 clean startup with isolated contact-shell calibration, original mass/headwind'\n    r['contact_recipe_proof_sha256']=sha(a.stage.with_name('shell_settings.json'))\n    r['contact_replay_builder_sha256']='" + sha(Path(__file__)) + "'")
exec(compile(code, str(implementation), 'exec'), dict(__file__=str(implementation), __name__='r25_shell_replay'))
