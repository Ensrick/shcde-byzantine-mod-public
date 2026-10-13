"""Native cloth with physical pattern guard and complete cycle checkpoints."""
from pathlib import Path
import bpy, sys, json, numpy as np, time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import *

mode='head_turn';rec=read(H/'head_turn_setup_receipt.json');version=rec['cache_version'];assert version=='M'
assert read(H/'rest_passthrough_I_regression.json')['result']=='CHANGED with preserved pins'
p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
dest=W/f'{mode}_native_cloth_raw_{version}.npz';assert not dest.exists()
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth']
cloth=next(m for m in ob.modifiers if m.type=='CLOTH')
assert cloth.settings.rest_shape_key is not None
assert c.digest([list(v.co) for v in cloth.settings.rest_shape_key.data])==rec['physical_pattern_sha256']
inputs=np.load(W/'head_turn_input_A.npz')['cape']
assert c.digest([[(g.group,g.weight) for g in v.groups] for v in ob.data.vertices])==read(H/'rest_passthrough_I_regression.json')['original_weights_sha256']
rows,series,stable=[],[],0;started=time.monotonic()
for f in range(1,1442):
    s.frame_set(f);bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
    assert q.shape==(285,3) and np.isfinite(q).all(),f
    assert np.max(np.abs(q[:15]-inputs[(f-1)%144,:15]))<3e-6,('Native collar pin drift',f)
    series.append(q)
    if f%36==1:print('## R109 native cloth phase',f,'elapsed_seconds',round(time.monotonic()-started,1),flush=True)
    if f>1 and (f-1)%144==0:
        gap=float(np.linalg.norm(series[-1]-series[-145],axis=1).max());cycle=(f-1)//144
        stable=stable+1 if gap<.004 else 0
        rows.append({'cycle':cycle,'raw_endpoint_difference_m':gap});a=np.array(series)
        np.savez_compressed(W/f'{mode}_native_cloth_{version}_cycle_{cycle:02d}.npz',raw=a,last_cycle=a[-145:])
        report={'cycles':rows,'actual_frames':len(a),'two_converged_cycles':stable>=2,'last_seam_m':gap,
                'elapsed_seconds':time.monotonic()-started,'cache_version':version,'solver':rec['cloth_solver'],
                'physical_pattern_sha256':rec['physical_pattern_sha256'],
                'output':'Unmodified raw native samples; no fitting, smoothing or frame blending.'}
        (H/f'{mode}_cloth_settle_{version}.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print('## R109 native idle cloth cycle',version,cycle,gap,flush=True)
        if cycle>=3 and stable>=2:
            np.savez_compressed(dest,raw=a,last_cycle=a[-145:]);break
assert stable>=2,'Native cloak unconverged; completed cycles retained'
print('## R109 raw native cloth converged',version,flush=True)
