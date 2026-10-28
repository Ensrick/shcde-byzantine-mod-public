"""Faster native transport pilot; compare tiles against individual PBR renders."""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
sys.path.insert(0,str(H));from tiled_capture import TiledCapture,n
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--only',default='mace_rest');p.add_argument('--native',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
O=W/f'tile_probe_{a.attempt}';O.mkdir(exist_ok=False)
item=next(v for v in n.read(H/'inputs.json')['actions'] if v['action']==a.only)
extra={'mixed_reference':dict(coat='White',style='lamellar',finish='fire_gilded',palette=4,shield='long_kite/chevrons_gold')}
capture=TiledCapture(item,O/'temporary',extra=extra,mask_mode='native' if a.native else 'emission');capture.snapshot(item['frames'][0]);started=time.monotonic();rows=[];keys=[k for k in capture.cases if k!='mixed_reference']
groups=[keys[:14],keys[14:44],keys[44:]]
for face in range(8):
    for group in groups:
        result=capture.batch(group,face)
        for key,(packet,info,_) in result.items():
            (O/(key+f'_f{face}.cly')).write_bytes(packet)
            if key in ['core_lamellar_fire_gilded','horse_White','shield_17_yellow']:
                role=capture.cases[key]['role'];(O/f'f{face}_{role}.cly').write_bytes(packet)
        (O/'progress.json').write_text(json.dumps({'face':face,'last_group':keys.index(group[-1]),'seconds':time.monotonic()-started})+'\n')
    _,info,fields=capture.render('mixed_reference',face,True);rgba,z,team=fields
    np.savez_compressed(O/f'f{face}_reference.npz',rgba=rgba.astype(np.float16),team=team.astype(np.float16),origin=np.array(info['origin']))
    # Geometric/color comparison with exact individual part renders covers each
    # role and both material overrides; full catalog native tiles remain stored.
    for key in ['core_lamellar_fire_gilded','horse_White','shield_04','shield_17_yellow']:
        packet,info,fields=capture.render(key,face);(O/(key+f'_single_f{face}.cly')).write_bytes(packet)
        np.savez_compressed(O/(key+f'_single_f{face}.npz'),rgba=fields[0].astype(np.float16),team=fields[2].astype(np.float16),origin=np.array(info['origin']))
    print('## Native tiled face',face,'seconds',time.monotonic()-started,flush=True)
result=capture.verify();result.update(status='TILED_TRANSPORT_PILOT_NOT_INSTALLABLE',seconds=time.monotonic()-started,cases=keys,records=capture.rows)
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('## Closed tiled native pilot',result['seconds'],flush=True)
