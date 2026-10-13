import hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'art/border_rider/review/saddle_side_r155';m=json.loads((old/'review_manifest.json').read_bytes());assert sha(R/m['source'])==m['source_sha256']
evidence={m['source']:m['source_sha256'],str((old/'review_manifest.json').relative_to(R)):sha(old/'review_manifest.json')}
evidence.update({str((old/n).relative_to(R)):h for n,h in m['media'].items()});assert all(sha(R/p)==h for p,h in evidence.items())
(O/'POSITION_APPROVAL.json').write_text(json.dumps({'author':'Much better, avoid jagged and rigid bit of the belt on the lance. Let\'s see him shoot with that','source_commit':'9d2112e4','scope':'R155 shown static saddle-side lance position accepted; sharp/rigid sling needs correction; shooting motion with this carry unreviewed. No game or whole-bank acceptance.','evidence':evidence,'installed':False},indent=2)+'\n',encoding='utf-8')
line='2026-10-11 Sol CLAIM R156 Border Rider soft sling shooting: owns art/border_rider/review/soft_sling_shot_r156 and exact U-BOR-01/current/design/checklist rows. Author accepts R155 static right saddle-side position; soften jagged/rigid sling and show complete standing-forward shot from multiple views. Preserve R147 actors/fists/horse/cape/materials/actions and R155 lance length/lower side position. No socket/ties, physics rewrite, runtime/export/install/game/desktop.'
with (R/'WORK_LOG.md').open('ab') as f:f.write(('\n'+line+'\n').encode())
print('R155 static placement approval frozen; R156 soft-sling forward shooting claimed.')
