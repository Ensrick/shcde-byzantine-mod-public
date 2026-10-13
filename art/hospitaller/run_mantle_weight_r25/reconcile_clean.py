"""Replace inherited cloth statistics with actual finished raw-sample evidence."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'run_mantle_r24'))
from record_rejection import sha, write

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--job', type=Path, required=True)
args = parser.parse_args()
job = json.loads((args.job / 'completed.json').read_text())
assert job['state'] == 'SUCCEEDED' and job['exit_code'] == 0
receipt = args.source.with_name('bake.json')
record = json.loads(receipt.read_text())
assert sha(args.source) == record['candidate_sha256']
assert record['native_startup']['after']['disjoint_self_crossings'] == 0
raw_path = args.source.with_name('native_cloth.npz')
assert sha(raw_path) == record['raw_samples_sha256']
raw = np.load(raw_path)['mantle']
assert raw.shape == (241, 1425, 3) and np.isfinite(raw).all()
backup = receipt.with_name('bake_before_clean_stats.json')
assert not backup.exists()
shutil.copy2(receipt, backup)
garment = next(item for item in record['garments'] if item['role'] == 'mantle')
seed_fields = ('seed_frame_aligned', 'helmet_seed_fit_vertices', 'helmet_seed_fit_max',
               'seed_fit_max', 'seed_fit_vertices', 'rest_edge_offset_max', 'rest_edge_vertices', 'seam_z')
garment['inherited_seed_metadata_not_current'] = {name:garment.pop(name) for name in seed_fields if name in garment}
garment.update(vertices=raw.shape[1], raw_frames=raw.shape[0],
    maximum_step=float(np.linalg.norm(raw[1:]-raw[:-1], axis=2).max()),
    end_start_max_delta=float(np.linalg.norm(raw[-1]-raw[0], axis=1).max()),
    statistics_scope='Actual R25 mantle local raw coordinates; unchanged cloak statistics remain historical source evidence. No seam/visual pass inferred.')
record['clean_statistics_readback'] = dict(previous_receipt_sha256=sha(backup),
    raw_samples_sha256=sha(raw_path), changed_geometry=False, changed_samples=False,
    change='Metadata only: actual raw statistics and explicitly historical seed fitting; final source/world audit supplies restoration proof.')
receipt.write_text(json.dumps(record, indent=2) + '\n')
write(receipt.with_name('clean_statistics_reconciliation.json'), dict(source_sha256=sha(args.source),
    previous_receipt_sha256=sha(backup), current_receipt_sha256=sha(receipt),
    raw_samples_sha256=sha(raw_path), maximum_step=garment['maximum_step'],
    end_start_max_delta=garment['end_start_max_delta'], geometry_or_sample_change=False))
print('R25 ACTUAL RAW STATISTICS', garment['maximum_step'], garment['end_start_max_delta'], flush=True)
