"""Read-only final committed source/media/ledger/backup integrity check."""
import json,hashlib,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((O/'review_manifest.json').read_bytes())
for key in ('source_bank','audit','preservation','render','layout'):
    assert sha(O/manifest[key])==manifest[key+'_sha256']
assert manifest['author_review']=='pending' and not manifest['installed'] and not manifest['sprites_exported']
assert manifest['whole_half_samples']==482 and manifest['extra_quarter_samples']==169 and manifest['total_saved_samples']==651
for r in json.loads((O/manifest['source_bank']).read_bytes())['sources']:
    assert sha(R/r['source'])==r['source_sha256'];assert sha(R/r['candidate'])==r['candidate_sha256']
for r in json.loads((O/manifest['audit']).read_bytes())['records']:assert r['pass'] and not r['failures']
for r in json.loads((O/manifest['preservation']).read_bytes())['records']:assert r['pass']
for r in json.loads((O/manifest['layout']).read_bytes())['files']:assert sha(O/r['file'])==r['sha256']
for r in json.loads((O/'backup_receipt_g.json').read_bytes())['records']:assert sha(Path(r['backup']))==r['sha256']
for p in O.glob('*.py'):assert sha(p)==manifest['recipes'][p.name],('Changed recipe',p)
failure=json.loads((O/'FAILURE_REVIEW.json').read_bytes())
for r in failure['withdrawn_evidence']:assert sha(R/r['file'])==r['sha256'],'Frozen left trial changed'
current=json.loads((R/'art/border_rider/CURRENT_ART.json').read_text(encoding='latin1'))
assert 'WITHDRAWN' in current['rested_carry_r149']['state'];assert 'withdrawn' in current['left_shoulder_carry_r148']['state']
assert current['right_shoulder_carry_r150']['side'].startswith('RIGHT') and not current['right_shoulder_carry_r150']['active']
spec=json.loads((O/'_work/final_commit_spec.json').read_bytes())
for path in spec['whole']:
    data=subprocess.check_output(['git','show','HEAD:'+path],cwd=R)
    assert hashlib.sha256(data).hexdigest()==sha(R/path),('Uncommitted own bytes',path)
print('PASS: exact committed owned files,651 saved poses,protected actors,final native/media bindings,verified backups,withdrawn left trials,source-review-only state.')
