"""Audit rear source anew; reuse completed forward audit only on exact SHA."""
from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'validate.py').read_text()
old="for row in bank['sources']:\n        src=R/row['source']"
new="for row in bank['sources']:\n        if row['id']=='standing_aim_0':\n            receipt=json.loads((O/'saved_audit_forward.json').read_bytes());prior=receipt['records'][0];assert prior['pass'] and prior['candidate_sha256']==row['candidate_sha256'] and read.sha(R/row['candidate'])==row['candidate_sha256'];results.append({**prior,'reused_exact_audit':'saved_audit_forward.json'});continue\n        print('## R151 REAR preservation check',row['id'],flush=True)\n        src=R/row['source']"
assert code.count(old)==1
exec(compile(code.replace(old,new),str(O/'validate.py'),'exec'))
