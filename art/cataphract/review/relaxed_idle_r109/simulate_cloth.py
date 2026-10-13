from pathlib import Path
import bpy,json,sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
mode=sys.argv[-1];rec=read(H/f'{mode}_setup_receipt.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
assert not (W/f'{mode}_native_cloth_raw_A.npz').exists()
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth']
rows=[];series=[];stable=0
for f in range(1,1442):
    s.frame_set(f);bpy.context.view_layer.update();q=gk.world_mesh(ob)[0];assert q.shape==(285,3) and np.isfinite(q).all();series.append(q)
    if f>1 and (f-1)%144==0:
        seam=float(np.linalg.norm(series[-1]-series[-145],axis=1).max());cycle=(f-1)//144
        rows.append({'cycle':cycle,'raw_endpoint_difference_m':seam});stable=stable+1 if seam<.004 else 0
        print('## R109 native idle cloth cycle',mode,cycle,seam,flush=True)
        if cycle>=4 and stable>=2:break
series=np.array(series)
np.savez_compressed(W/f'{mode}_native_cloth_raw_A.npz',raw=series,last_cycle=series[-145:])
(H/f'{mode}_cloth_settle.json').write_text(json.dumps({'cycles':rows,'actual_frames':len(series),'two_converged_cycles':stable>=2,'last_seam_m':rows[-1]['raw_endpoint_difference_m'],'solver':'Unmodified raw native simulation samples; no frame blending, fitting or smoothing after bake.'},indent=2)+'\n',encoding='utf8')
assert stable>=2,'Cloth has not converged: retain raw evidence; inspect before repair'
print('## R109 raw native cloth complete',mode,flush=True)
