"""Bind final honest occlusion notes; preserve pre-refresh stale note hashes."""
import json,hashlib,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;P=H/'REVIEW_RECEIPT.json';PY='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads(P.read_text());failed=[x['path'] for x in r['evidence'] if sha(R/x['path'])!=x['sha256']]
assert set(failed)=={(H/'VISUAL_REVIEW.json').relative_to(R).as_posix(),(H/'FRAMING_FAILURE.json').relative_to(R).as_posix()}
archive=H/'STALE_NOTE_RECEIPT.json';assert not archive.exists();archive.write_text(json.dumps({'receipt_sha256':sha(P),'preserved_original_receipt':r,'failure':'Two note files updated to disclose actual shield/torso occlusion after receipt hash inventory. Native scene/checks/media unchanged.','mismatched_files':failed},indent=2)+'\n',encoding='utf-8')
for x in r['evidence']:x['sha256']=sha(R/x['path'])
r['limits'][-1]='Side and outer-left equipped cameras remain gear/torso/shield-occluded. Final inner view partly exposes fingers; two isolated fist views show full restoration. No complete equipped fitting/visibility claim.'
r['receipt_repair']='Stale visual-note hashes preserved in STALE_NOTE_RECEIPT.json and rebound after final occlusion review; native candidate/media unchanged.'
P.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');assert all(sha(R/x['path'])==x['sha256'] for x in r['evidence'])
tmp=Path(tempfile.mkdtemp(prefix='fist-note-bind-'));spec={'whole':[p.relative_to(R).as_posix() for p in [Path(__file__),P,archive]]};(tmp/'spec.json').write_text(json.dumps(spec),encoding='utf-8');(tmp/'message').write_text('record(varangian): bind final fist inspection scope\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8');subprocess.run([PY,str(R/'tools/git/rowcommit.py'),str(R),str(tmp/'spec.json'),str(tmp/'message')],check=True);print('PASS: final source/check/media and visual-note hashes')
