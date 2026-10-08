from pathlib import Path
import json,numpy as np,hashlib
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
rows=np.load(W/'soft7/cycles.npz')['cape'];assert rows.shape[1:]==(101,285,3)
cap=np.load(W/'capture.npz');meta=json.loads((W/'capture_meta.json').read_text(encoding='utf-8'))
edges=np.array(sorted({tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in meta['faces']['cape'] for i in range(len(f))}))
length=np.linalg.norm(cap['cape'][0,edges[:,1]]-cap['cape'][0,edges[:,0]],axis=1)
reports=[]
for i,q in enumerate(rows):
 ratios=np.linalg.norm(q[:,edges[:,1]]-q[:,edges[:,0]],axis=2)/length[None,:]
 r={'cycle':i+1,'seam_mm':float(np.linalg.norm(q[-1]-q[0],axis=1).max()*1000),'root_error_m':float(np.abs(q[:100,:15]-cap['cape'][:,:15]).max()),'edge_stretch':{'p95':float(np.percentile(ratios,95)),'max':float(ratios.max())},'step_rms_mm':float(np.sqrt(np.mean(np.linalg.norm(np.diff(q,axis=0),axis=2)**2))*1000)}
 r['passes']=r['seam_mm']<50 and r['root_error_m']<1e-6 and r['edge_stretch']['p95']<1.06 and r['edge_stretch']['max']<1.25;reports.append(r)
(H/'cycle_selection.json').write_text(json.dumps({'cycles':reports,'unchanged_gates':{'raw_seam_mm':50,'p95_stretch':1.06,'max_stretch':1.25,'root_error_m':1e-6}},indent=2),encoding='utf-8')
valid=[r for r in reports if r['passes']];assert valid, reports
chosen=valid[0];out=W/'selected_cape';out.mkdir(exist_ok=True)
np.savez_compressed(out/'cape_pbd.npz',Cataphract_Native_Cloth_Cloak_R1=rows[chosen['cycle']-1])
terminal=json.loads((W/'soft7/cape_metrics.json').read_text(encoding='utf-8'))
metrics={'config':terminal['config'],**chosen,'terminal_run_metrics':terminal,'scope':'Selected earliest full unblended physical period that meets unchanged root/stretch/raw seam gates; terminal_run_metrics describes the final cycle/run, not selected geometry; rendered contacts pending','all_cycles_cache_sha256':hashlib.sha256((W/'soft7/cycles.npz').read_bytes()).hexdigest()}
(out/'cape_metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8');print(json.dumps(chosen,indent=2))
