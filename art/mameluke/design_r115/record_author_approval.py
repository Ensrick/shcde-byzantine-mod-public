"""Record the author's later verdict without rewriting historical receipts."""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;repo=H.parents[2];R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
current=json.loads((H/'CURRENT_REVIEW.json').read_text());dest=H/'AUTHOR_APPROVAL_2026-10-15.json';assert not dest.exists()
for row in current['native_banks']:assert sha(row['scene'])==row['sha256']
record={'verbatim':'Looks good! What comes next?','scope':'Shown R115 belt-under-shield native correction and previews accepted as seen. Does not certify remaining cuff/lining/underarm/waist fit, independent clocks/layers, continuous bank, export or game.','source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),'review':current['review'],'review_manifest_sha256':sha(H/'CURRENT_REVIEW.json'),'native_banks':[{'case':r['case'],'scene':r['scene'],'sha256':r['sha256']} for r in current['native_banks']],'installed':False}
dest.write_text(json.dumps(record,indent=2)+'\n')
with (R/'WORK_LOG.md').open('a',encoding='utf8') as f:f.write('\n2026-10-15 Sol CLAIM Mameluke R115 approval record: author accepts shown belt correction. Own private R115 approval/current checklist and shared X-MAMELUKE-01 evidence/new approval artifact only. No native art/sprites/runtime/install/game changes.\n')
print('R115 shown correction approved; original pending-stage receipts preserved.')
