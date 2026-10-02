"""Restore omitted R5 ladder receipt hashes only after matching every live file."""
from pathlib import Path
import json,hashlib,datetime
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];HOP=HERE.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
path=ROOT/'runtime/preview/installed.json';old=path.read_bytes();r=json.loads(old)
known=json.loads((HOP/'ladder_no_shadow_r5/receipt.json').read_text())
installation=json.loads((HOP/'ladder_no_shadow_r5/installation.json').read_text())
game=Path(r['game'])/'BepInEx/plugins/ByzantinePreview';mirror=ROOT/'runtime/preview/out/units/Hoplite'
changes=[]
for f in r['files']:
 p=game/f['path'];actual=sha(p)
 if actual!=f['sha256'].upper() or p.stat().st_size!=f['bytes']:
  rel=f['path'].replace('\\','/');assert rel.startswith('units/Hoplite/'),rel
  own=rel.removeprefix('units/Hoplite/')
  assert own in known['changed'] and known['before'][own]==f['sha256'].upper(),rel
  assert known['after'][own]==actual==sha(mirror/own),rel
  changes.append({'path':rel,'before':f['sha256'],'after':actual,'bytes':p.stat().st_size})
assert len(changes)==46 and {c['path'].removeprefix('units/Hoplite/') for c in changes}==set(known['changed'])
backup=HERE/'out/receipt_reconciliation';backup.mkdir();(backup/'installed.before.json').write_bytes(old)
by_path={c['path']:c for c in changes}
for f in r['files']:
 c=by_path.get(f['path'].replace('\\','/'))
 if c:f['sha256']=c['after'];f['bytes']=c['bytes']
r['hopliteLadderNoShadowR5']=installation
evidence={'schema':'hoplite_r5_receipt_reconciliation/1','reason':'Current receipt contained pre-R5 hashes; all 46 live and mirrored files match the approved R5 export exactly',
 'changes':changes,'sourceReceiptSha256':sha(HOP/'ladder_no_shadow_r5/receipt.json'),'sourceInstallationSha256':sha(HOP/'ladder_no_shadow_r5/installation.json'),
 'originalReceiptSha256':hashlib.sha256(old).hexdigest().upper(),'gameFilesChanged':False,'allOtherInventoryEntriesVerified':True}
assert path.read_bytes()==old,'Concurrent receipt update'
path.write_text(json.dumps(r,indent=2)+'\n');evidence['reconciledReceiptSha256']=sha(path)
(HERE/'receipt_reconciliation.json').write_text(json.dumps(evidence,indent=2)+'\n')
print('Reconciled 46 stale receipt entries to the exact approved, live R5 art; no game files changed')
