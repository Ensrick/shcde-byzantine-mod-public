"""Close and smooth actual flexible physics without suppressing excursion."""
from pathlib import Path
import numpy as np,json,hashlib
H=Path(__file__).resolve().parent
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')
W=P.parent/'fitted_walk_barding_r59';B=P.parent/'heavy_walk_r50'
raw=np.load(W/'cloth_raw.npz');target=np.load(B/'physics_input.npz')
settings=json.loads((H/'physics_settings.json').read_text(encoding='utf-8'))
report={};output={}
for name in raw.files:
    q=raw[name];assert q.shape[0]==129 and np.isfinite(q).all()
    drift=q[-1]-q[0];maximum=float(np.linalg.norm(drift,axis=1).max())
    assert maximum<(.15 if 'Cloak' in name else .08),('Unsettled flexible loop',name,maximum)
    weight=(.5-.5*np.cos(np.pi*np.arange(129)/128))[:,None,None]
    closed=q-weight*drift[None]
    carry=target[name][np.arange(128)%32]
    residual=closed[:-1]-carry
    gait_response=np.tile(residual.reshape(4,32,len(residual[0]),3).mean(axis=0),(4,1,1))
    filtered=residual-gait_response
    passes=12 if 'Cloak' in name else 6
    for _ in range(passes):
        filtered=sum(w*np.roll(filtered,shift,axis=0) for shift,w in [(-2,1/16),(-1,4/16),(0,6/16),(1,4/16),(2,1/16)])
    result=carry+gait_response+filtered
    pins=settings['garments'][name]['protected_root_indices']
    root_error=float(np.linalg.norm(q[:-1,pins]-carry[:,pins],axis=2).max())
    assert root_error<.002,('Detached native roots',name,root_error)
    result[:,pins]=carry[:,pins]
    output[name]=np.concatenate([result,result[:1]])
    def metrics(a):
        d=np.roll(a,-1,axis=0)-a
        dd=np.roll(a,-1,axis=0)-2*a+np.roll(a,1,axis=0)
        return {'step_rms_mm':float(np.sqrt(np.mean(np.sum(d*d,axis=2)))*1000),
                'second_difference_rms_mm':float(np.sqrt(np.mean(np.sum(dd*dd,axis=2)))*1000),
                'maximum_vertex_range_mm':float(np.linalg.norm(a.max(axis=0)-a.min(axis=0),axis=1).max()*1000)}
    report[name]={'native_seam_mm':maximum*1000,'native_root_error_mm':root_error*1000,
                  'smoothing_displacement_max_mm':float(np.linalg.norm(result-closed[:-1],axis=2).max()*1000),
                  'native_closed_motion':metrics(residual),'smoothed_motion':metrics(result-carry),
                  'excursion_gain':1.,'cyclic_binomial_passes':passes,'protected_roots':len(pins),'preserved_stride_phase_mean':True}
original_plume=np.load(P.parent/'soft_cloth_r52/cloth_loop.npz')['Cataphract_Plume']
output['Cataphract_Plume']=original_plume.copy()
np.savez_compressed(W/'cloth_loop.npz',**output)
report={'method':'128-frame physical wind response; explicit half-cosine seam closure, followed by 12 cape cyclic binomial passes on deviations from the repeated 32-frame gait response. That stride-phase mean is preserved exactly; no projection, clamp or amplitude multiplier. Gain remains 1.0; root locations follow exact native carry. Approved R52 plume copied exactly unchanged. No collision pushout.',
        'surfaces':report,'raw_sha256':hashlib.sha256((W/'cloth_raw.npz').read_bytes()).hexdigest(),
        'loop_sha256':hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest()}
(H/'loop_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
