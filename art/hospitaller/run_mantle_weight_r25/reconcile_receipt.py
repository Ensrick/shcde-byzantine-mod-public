"""Correct inherited baseline mass metadata after actual settings readback."""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'run_mantle_r24'))
from record_rejection import sha, write

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--settings', type=Path, required=True)
args = parser.parse_args()
receipt = args.source.with_name('bake.json')
record = json.loads(receipt.read_text())
settings = json.loads(args.settings.read_text())
assert sha(args.source) == record['candidate_sha256'] == settings['source_sha256']
assert settings['pass_scoped_settings'] and settings['mass_readback_matches_trial']
mass = record['mantle_mass_trial']
assert mass == settings['mass_change']
garment = next(item for item in record['garments'] if item['role'] == 'mantle')
assert garment['native_settings']['mass'] == mass['before']
backup = receipt.with_name('bake_inherited_metadata.json')
assert not backup.exists()
shutil.copy2(receipt, backup)
garment['native_settings']['mass'] = mass['after']
record['mass_metadata_readback'] = dict(inherited_receipt_sha256=sha(backup),
    settings_sha256=sha(args.settings), before=mass['before'], after=mass['after'],
    scope='Receipt metadata only, after actual Blender settings readback; no scene, cache, raw sample or animation changes.')
receipt.write_text(json.dumps(record, indent=2) + '\n')
write(receipt.with_name('mass_metadata_reconciliation.json'), dict(
    source_sha256=sha(args.source), before_receipt_sha256=sha(backup), after_receipt_sha256=sha(receipt),
    settings_sha256=sha(args.settings), change=record['mass_metadata_readback']))
print('R25 VERIFIED MASS METADATA', mass['after'], flush=True)
