"""Freeze selected complete action batches without replacing raw receipts."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        case=style+'_'+mode
        if case=='lamellar_riding' and (H/'cpu_first4_stop.json').exists():
            stop=json.loads((H/'cpu_first4_stop.json').read_text(encoding='utf-8-sig'));assert sha(stop['render'])==stop['render_sha256'] and sha(stop['readback'])==stop['readback_sha256'];a=json.loads(Path(stop['render']).read_text());b=json.loads((H/(case+'_tail_render.json')).read_text());assert a['native']==b['native'];r=dict(a);r['images']=[x for x in a['images'] if x['aim']<=4]+b['images'];r['readback_aims']=7;r['batch_selection']={'first4':stop,'tail_receipt_sha256':sha(H/(case+'_tail_render.json'))};checks=[x for x in json.loads(Path(stop['readback']).read_text()) if x['aim']<=4]+json.loads((H/(case+'_tail_readback.json')).read_text())
        else:r=json.loads((H/(case+'_fast_render.json')).read_text());checks=json.loads((H/(case+'_fast_readback.json')).read_text())
        assert len(r['images'])==889 and r['readback_aims']==7 and len(checks)==7;assert sorted(x['aim'] for x in checks)==list(range(1,8));assert all(len(x['samples'])==46 and all(not s['shaft_contacts'] for s in x['samples']) for x in checks);assert all(sha(x['path'])==x['sha256'] for x in r['images']);dest=H/(case+'_selected_render.json');read=H/(case+'_selected_readback.json');assert not dest.exists() and not read.exists();dest.write_text(json.dumps(r,indent=2)+'\n');read.write_text(json.dumps(checks,indent=2)+'\n')
print('Four selected complete render/native-readback manifests frozen.')
