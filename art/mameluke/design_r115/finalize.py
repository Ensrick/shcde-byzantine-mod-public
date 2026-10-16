from pathlib import Path
import json,hashlib,re
H=Path(__file__).parent;T=json.loads((H/'TASK.json').read_text());O=Path(T['output'])
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
v=json.loads((H/'validation_summary.json').read_text());m=json.loads((H/'media.json').read_text());qa=json.loads((H/'SELF_REVIEW.json').read_text());assert qa['reviewed'] and len(qa['opened_qa_sheets'])==8
for p in qa['opened_qa_sheets']:assert sha(p['path'])==p['sha256']
for r in v['native_banks']:assert sha(r['scene'])==r['sha256'] and sha(r['actions'])==r['actions_sha256']
for r in m['media']:assert sha(r['path'])==r['sha256']
refs=re.findall(r'(?:src|href)="([^"]+)"',Path(m['review']).read_text());assert all((Path(m['review']).parent/p).exists() for p in refs)
d=json.loads((H.parent/'design_r114/render_dependency_readback.json').read_text())
for row in d['dependencies']:assert sha(row['path'])==row['sha256'],row['path']
(H/'render_dependency_readback.json').write_text(json.dumps({'scope':'During/after R115 rendering, matched unchanged R114 shared lighting/render and private apply dependencies. Readback, not pre-run capture.','dependencies':d['dependencies']},indent=2)+'\n')
record={'review':m['review'],'scope':'Belt/sling beneath back shield in all8 relative bow aims, scale/lamellar, stationary/riding. Cuffs slide along unchanged shaft to retain sling endpoints. Native previews before game.','native_banks':v['native_banks'],'validation':str(H/'validation_summary.json'),'media':m,'self_review':str(H/'SELF_REVIEW.json'),'R114_author_verdict':'Shown shooting accepted as seen, with belt correction requested; exact quote and source hash retained separately.','author_review':'pending','known_limits':['Exact46-sample review banks, not continuous baked game actions.','All32 belt actions receive sampled geometry checks. New full visual chronology is aim6 in four outfit/state combinations; all8 aims have new back/quarter full-draw proofs. Complete original R114 motion galleries preserved.','Other garment contacts, independent clocks, sprite facings/layers/palette export/runtime/game integration remain separate.'],'installed':False}
(H/'CURRENT_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n');print('Native/media/inspection/dependency checks pass; current review sealed.')
