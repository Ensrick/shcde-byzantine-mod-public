"""Run only after opening and inspecting every chronological bank for this view."""
import sys, datetime
from common import *
name = sys.argv[1]
assert name in ['game', 'quarter', 'side']
p = read('manifest.json')
m = read('media_receipt.json')[name]
assert sha(O / p['candidate']) == p['candidate_sha256'] == m['candidate_sha256']
assert len(m['banks']) == 7
for bank in m['banks']:
    assert sha(O / bank['file']) == bank['sha256']
record = read('inspection_progress.json') if (O / 'inspection_progress.json').exists() else {'candidate_sha256': p['candidate_sha256'], 'views': {}}
assert record['candidate_sha256'] == p['candidate_sha256']
record['views'][name] = {'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                         'frames': 163, 'opened_banks': m['banks'],
                         'scope': 'Sol same-agent visual inspection of all chronological native poses. Overview may be scaled by transport; no real-time playback or independent review.'}
write('inspection_progress.json', record)
print('ACTUALLY_INSPECTED_ARROW_VIEW', name)
