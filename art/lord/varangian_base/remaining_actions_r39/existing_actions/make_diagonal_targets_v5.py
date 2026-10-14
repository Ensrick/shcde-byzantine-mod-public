"""Explicit V5 derivation: publish full targets before costly contact work.

Preserves the stopped V4 recipe and observations. V5 adds checkpoints and stops
at the first known unsafe desired pose; a partial scan cannot claim clearance.
"""
import hashlib
import json
from pathlib import Path

own = Path(__file__).resolve().parent
parent = own / 'prepare_diagonal_targets_v4.py'
text = parent.read_text()
assert hashlib.sha256(parent.read_bytes()).hexdigest() == 'fc62fb96050ca186802c3f4aacef5b30a6f60c229f7e0048816b33f23fa29bd8'
text = text.replace("out = WORK / 'existing_actions/diagonal_source_world_targets_v4'", "out = WORK / 'existing_actions/diagonal_source_world_targets_v5'")
start = text.index('    desired_points = points(weapon, raw)')
end = text.index("assert all(sha(path) == before for path, before in dependencies.items())", start)
text = text[:start] + text[end:]
start = text.index("result = dict(status='COMPLETE exact-current rigid")
text = text[:start] + '''print('TARGETS_PUBLISHED_BEFORE_CONTACTS', path, flush=True)
with (out / 'DESIRED_PHASES.jsonl').open('x', encoding='utf-8') as stream:
    for index, target in enumerate(rows):
        phase = source['phases'][index]
        desired_points = points(target['desired_weapon_world'], raw)
        part_rows = []
        for part in parts:
            surface = points(source['world'][index] @ source['pose'][index, part['index']], part['points'])
            found = contacts(desired_points, triangles, surface, part['triangles'])
            part_rows.append(dict(name=part['name'], noncoplanar_crossing_pairs=found['noncoplanar_crossing_pairs']))
        observation = dict(source_phase=float(phase), parts=part_rows)
        observations.append(observation)
        stream.write(json.dumps(observation) + '\\n')
        stream.flush()
        (out / 'CHECKPOINT.json').write_text(json.dumps(dict(status='INCOMPLETE desired-target scan', samples=len(observations), last_phase=float(phase), targets_sha256=sha(path))) + '\\n', encoding='utf-8')
        print('SOURCE_WORLD_V5', phase, sum(part['noncoplanar_crossing_pairs'] for part in part_rows), flush=True)
        if any(part['noncoplanar_crossing_pairs'] for part in part_rows):
            break
assert all(sha(path) == before for path, before in dependencies.items())
bad = [row['source_phase'] for row in observations if any(part['noncoplanar_crossing_pairs'] for part in row['parts'])]
result = dict(status='REJECTED known unsafe desired pose; incomplete early-stop scan' if bad else 'COMPLETE exact-current rigid noncoplanar desired-target observations; no accepted arm path',
              targets_sha256=sha(path), samples=len(observations), expected_samples=181, actual_equipment_names=[part['name'] for part in parts],
              bad_phases=bad, rows=observations, elapsed_seconds=time.monotonic() - started,
              limits='Desired target only; not protected-arm reachable. First unsafe desired pose stops expensive scan; incomplete results cannot claim clearance. Actual current mace/rigid helmet/collar transported by exact approved source body. No skinned, containment, continuous, native, cloth or pixel pass.')
(out / 'DESIRED_RIGID_SURFACES.json').write_text(json.dumps(result, indent=2) + '\\n', encoding='utf-8')
print(json.dumps(dict(status=result['status'], samples=result['samples'], bad_phases=result['bad_phases'], elapsed_seconds=result['elapsed_seconds'])), flush=True)
'''
target = own / 'prepare_diagonal_targets_v5.py'
assert not target.exists()
target.write_text(text, encoding='utf-8')
wrapper_parent = own / 'run_diagonal_targets_v4.py'
wrapper_text = wrapper_parent.read_text().replace('diagonal_targets_v4', 'diagonal_targets_v5').replace('diagonal_source_world_targets_v4', 'diagonal_source_world_targets_v5')
wrapper_text = wrapper_text.replace("assert targets['sample_count'] == len(targets['rows']) == result['samples'] == len(result['rows']) == 181", "assert targets['sample_count'] == len(targets['rows']) == result['expected_samples'] == 181\n            assert result['samples'] == len(result['rows']) and (result['samples'] == 181 or result['bad_phases'])")
wrapper = own / 'run_diagonal_targets_v5.py'
assert not wrapper.exists()
wrapper.write_text(wrapper_text, encoding='utf-8')
compile(text, str(target), 'exec')
compile(wrapper_text, str(wrapper), 'exec')
receipt = own / 'DIAGONAL_TARGET_V5_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED derivative only; unlaunched', parent_recipe=str(parent), parent_sha256=hashlib.sha256(parent.read_bytes()).hexdigest(),
                                  parent_wrapper=str(wrapper_parent), parent_wrapper_sha256=hashlib.sha256(wrapper_parent.read_bytes()).hexdigest(),
                                  generator=str(Path(__file__).resolve()), generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                  recipe_sha256=hashlib.sha256(target.read_bytes()).hexdigest(), wrapper_sha256=hashlib.sha256(wrapper.read_bytes()).hexdigest(),
                                  changes='Targets all181 published before expensive rigid observations; flushed per-phase checkpoints; first known unsafe desired pose stops with explicit incomplete/rejected receipt. Original target equations, source body, native controls and limits unchanged.'), indent=2) + '\n', encoding='utf-8')
print(target, wrapper, flush=True)
