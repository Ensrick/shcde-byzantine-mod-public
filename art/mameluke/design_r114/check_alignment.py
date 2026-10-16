from pathlib import Path
import json,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
a=json.loads((H/'motion_receipt.json').read_text());b=json.loads((H/'donor_receipt.json').read_text());assert len(a)==len(b)==14;rows=[]
for r in a:
    d=next(s for s in b if s['id']==('standing' if r['mode']=='stationary' else 'moving')+'_aim_'+str(r['aim']));assert sha(r['cache'])==r['sha256'] and sha(d['cache'])==d['sha256'];assert sha(R/d['source']['candidate'])==d['source']['candidate_sha256'];p=np.load(r['cache']);q=np.load(d['cache']);err=float(np.linalg.norm(p['bow_vertices']-q['bow'],axis=2).max());assert err<.00005 and np.array_equal(p['indices'],q['indices']);assert p['basis'].shape==(46,65,4,4) and np.isfinite(p['basis']).all() and np.isfinite(p['posed']).all();rows.append({'action':r['id'],'samples':46,'native_donor_bow_max_difference_m':err,'original_pose_loop_matrix_max_difference':float(abs(p['basis'][0]-p['basis'][-1]).max()),'visible_arrow_indices':p['indices'][p['arrow_visible']].tolist()})
preserved=[]
for r in json.loads((H.parent/'design_r113/CURRENT_REVIEW.json').read_text())['native_setups']:
    assert sha(r['scene'])==r['sha256'];preserved.append({'scene':r['scene'],'sha256':r['sha256']})
record={'actions':rows,'preserved_approved_R113_natives':preserved,'scope':'Actual native bow surfaces compared by corresponding vertex at all46 sample phases, not a rigid-fit approximation. Finite full-body source matrices. Original source actions reused unchanged; no new motion authored.'};(H/'source_alignment.json').write_text(json.dumps(record,indent=2)+'\n');print('All14 actual-surface alignments pass; largest difference m:',max(x['native_donor_bow_max_difference_m'] for x in rows))
