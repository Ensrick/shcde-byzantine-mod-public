"""Repeat the actual full-sheet/body gate without changing an existing receipt."""
from pathlib import Path
import argparse, json, sys
import numpy as np
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN/'attachment_review'))
import contact_gate_dense18 as g
p=argparse.ArgumentParser();p.add_argument('input',type=Path);args=p.parse_args()
root=args.input
with np.load(root/'input.npz') as a:
    inv=json.loads((root/'inventory.json').read_text())
    assert inv['source_sha256']==g.SOURCE_SHA and inv['frame']==240
    surfaces={o['name']:(a['world_'+o['key']],a['triangles_'+o['key']]) for o in inv['surfaces']}
    result=g.check_frame(a['positions'],a['triangles'],surfaces,pins=a['pins'],frame=240,
                         expected_surface_names=surfaces)
result['input_sha256']=g.sha(root/'input.npz');result['inventory_sha256']=g.sha(root/'inventory.json')
result['source_sha256']=inv['source_sha256']
result['gate_recipe_sha256']=g.sha(OWN/'attachment_review/contact_gate_dense18.py')
target=root/'exact_gate_v2.json'
if target.exists():
    assert json.loads(target.read_text())==result,'Recorded gate differs from actual arrays'
else:
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(result['status'],result['total_contact_pairs'],'pairs;',result['surface_count'],'surfaces')
raise SystemExit(0 if result['status']=='PASS' else 2)
