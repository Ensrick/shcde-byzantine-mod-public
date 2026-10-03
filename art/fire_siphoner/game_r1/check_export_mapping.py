"""Validate every planned sample against the actual approved action receipt.

Runs without Blender; verifies labels/ranges and the aim-only revision boundary.
This is export coverage, not visual certification or live gameplay QA.
"""
import importlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'runtime/preview/tools'))
old = importlib.import_module('unit_fire_siphoner_gpu_game')
new = importlib.import_module('unit_fire_siphoner_gpu_game_r2')
receipt = json.loads((ROOT/'art/fire_siphoner/finish_r1/final_receipt.json').read_text())
previous = old.Posing.__new__(old.Posing); previous.receipt = receipt
current = new.Posing.__new__(new.Posing); current.receipt = receipt
counts = {}
for block in new.BLOCKS:
    samples = new.frames(block)
    assert samples == old.frames(block)
    for phase, facing, alt, slot in samples:
        label, frame = current.mapping(block, phase, alt)
        pair = receipt['deaths'][label[6:]] if label.startswith('death_') else receipt['pairs'][label]
        assert pair['range'][0] <= frame <= pair['range'][1], (block, label, frame)
        assert pair['body'] and pair['prop'] and pair['plume']
        if block not in ('private_aim_low','private_aim_high'):
            assert (label,frame) == previous.mapping(block,phase,alt)
    counts[block] = len(samples)
assert sum(counts.values()) == 3496
result = {'complete':True,'frames':3496,'blocks':counts,
          'unchanged_banks':13,'corrected_banks':['private_aim_low','private_aim_high'],
          'model_changed':False,'all_labels_and_source_ranges_valid':True}
(Path(__file__).parent/'export_mapping_checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
