"""Reproduce the mixed-look mask/depth discrepancy at the actual native surfaces."""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028';sys.path.insert(0,str(H))
from capture import Capture,n
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--native',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);O=W/f'depth_probe_{a.attempt}';O.mkdir(exist_ok=False)
item=next(v for v in n.read(H/'inputs.json')['actions'] if v['action']=='mace_rest')
capture=Capture(item,O/'temporary',extra={'mixed_reference':dict(coat='White',style='lamellar',finish='fire_gilded',palette=4,shield='long_kite/chevrons_gold')},mask_mode='native' if a.native else 'emission');capture.snapshot(0)
for role in ['core','horse','shield']:
    capture.cases['same_'+role]=dict(capture.cases['mixed_reference'],role=role)
rows=[]
for face in range(8):
    for role,key in [(role,'same_'+role) for role in ['core','horse','shield']]:
        packet,info,_=capture.render(key,face);(O/f'f{face}_{role}.cly').write_bytes(packet);rows.append(info)
    _,info,fields=capture.render('mixed_reference',face,True)
    np.savez_compressed(O/f'f{face}_reference.npz',rgba=fields[0].astype(np.float16),team=fields[2].astype(np.float16),origin=np.array(info['origin']))
result=capture.verify();result.update(records=rows,status='DEPTH_FIDELITY_DIAGNOSTIC_NOT_INSTALLABLE');(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
