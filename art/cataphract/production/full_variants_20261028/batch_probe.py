"""One-pose production-cost and cross-look native fidelity pilot, no game write."""
from pathlib import Path
import argparse,bpy,json,sys,time
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
sys.path.insert(0,str(H));from capture import Capture,n
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--only',default='mace_rest');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
O=W/f'batch_probe_{a.attempt}';O.mkdir(exist_ok=False)
item=next(v for v in n.read(H/'inputs.json')['actions'] if v['action']==a.only)
extra={'mixed_reference':dict(coat='White',style='lamellar',finish='fire_gilded',palette=4,shield='long_kite/chevrons_gold')}
capture=Capture(item,O/'temporary',extra=extra);started=time.monotonic();capture.snapshot(item['frames'][0]);rows=[]
for key in capture.cases:
    if key=='mixed_reference':continue
    packet,info,_=capture.render(key,3);(O/(key+'.cly')).write_bytes(packet);rows.append(info)
    (O/'progress.json').write_text(json.dumps({'complete':False,'cases':len(rows),'seconds':time.monotonic()-started})+'\n')
for face in range(8):
    packet,info,fields=capture.render('mixed_reference',face,True);(O/f'f{face}_reference.cly').write_bytes(packet)
    rgba,z,team=fields;np.savez_compressed(O/f'f{face}_reference.npz',rgba=rgba.astype(np.float16),team=team.astype(np.float16),origin=np.array(info['origin']))
    for role,key in [('core','core_lamellar_fire_gilded'),('horse','horse_White'),('shield','shield_17_yellow')]:
        packet,info,_=capture.render(key,face);(O/f'f{face}_{role}.cly').write_bytes(packet)
result=capture.verify();result.update(status='OFFLINE_NATIVE_EXPORT_PILOT_NOT_INSTALLABLE',seconds=time.monotonic()-started,cases=rows,output=str(O))
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('## Closed native batch pilot',len(rows),result['seconds'],flush=True)
