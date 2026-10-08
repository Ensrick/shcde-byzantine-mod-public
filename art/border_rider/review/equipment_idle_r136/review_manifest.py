"""Bind current private sources/candidates, portable proof and rendered media."""
import json,hashlib,datetime,py_compile
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bank=json.loads((O/'bank_attachment_audit.json').read_text());assert len(bank['actions'])==30
inputs=json.loads((O/'inputs.json').read_text());bound=[]
for row in inputs:
 rec=json.loads((O/(row['id']+'_receipt.json')).read_text());assert sha(R/row['source'])==row['source_sha256'];assert sha(R/rec['candidate'])==rec['candidate_sha256']
 assert next(x for x in bank['actions'] if x['id']==row['id'])['candidate_sha256']==rec['candidate_sha256']
 bound.append(dict(id=row['id'],source=row['source'],source_sha256=row['source_sha256'],candidate=rec['candidate'],candidate_sha256=rec['candidate_sha256']))
for kind in ('relaxed','attentive'):
 rec=json.loads((O/('spear_'+kind+'_receipt.json')).read_text());assert sha(R/rec['candidate'])==rec['candidate_sha256']
 bound.append(dict(id=rec['id'],source=rec['source'],source_sha256=rec['source_sha256'],candidate=rec['candidate'],candidate_sha256=rec['candidate_sha256']))
media=json.loads((O/'media_receipt.json').read_text());assert media['complete_mp4_decode_pass']
for name,h in media['files'].items():assert sha(O/name)==h
logs=[];dest=O/'logs';dest.mkdir(exist_ok=True)
for p in sorted((R/'art/varangian/_scratch/logs').glob('br_r136*')):
 if p.suffix not in ('.log','.err'):continue
 before=sha(p);body=p.read_text(encoding='utf-8',errors='replace');assert sha(p)==before,'Log still changing'
 body=body.replace(str(R),'<repository>').replace(R.as_posix(),'<repository>')
 q=dest/(p.name+'.txt');q.write_text(body,encoding='utf-8')
 logs.append(dict(original_log=p.relative_to(R).as_posix(),original_sha256=before,portable_copy=q.relative_to(O).as_posix(),portable_sha256=sha(q)))
for p in O.glob('*.py'):py_compile.compile(str(p),doraise=True)
files={p.relative_to(O).as_posix():sha(p) for p in O.rglob('*') if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='review_manifest.json'}
manifest=dict(date='2026-10-08',state='PROPOSED 3D preview',author_review='pending',installed=False,source_approval='art/border_rider/review/bow_mount_r135/approval.json',source_approval_sha256=sha(R/'art/border_rider/review/bow_mount_r135/approval.json'),actions=bound,proof_and_media=files,logs=logs,bank_half_frame_attachment_samples=sum(x['half_frame_attachment_samples'] for x in bank['actions']),visual_self_review=['equipment overview, standing and moving aim sheets','death release/final sheet','both idle angle and four-phase sheets; actual native frames'],reviewer='Sol, self-audit; not independent',limits='One horse coat/shield pattern; finite collision coverage in receipts; full sprite facings/variants, assignment and game acceptance remain open')
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Bound',len(bound),'scenes and',len(files),'portable files;',manifest['bank_half_frame_attachment_samples'],'bank attachment phases')
