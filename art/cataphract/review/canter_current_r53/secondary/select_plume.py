import numpy as np,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53/secondary')
settings=json.loads((H/'physics_settings.json').read_text(encoding='utf-8'))
all_cycles=np.load(W/'plume_settled_cycles.npz')['plume'];assert len(all_cycles)>=129
candidates=[]
for start in range(0,len(all_cycles)-128,32):
 q=all_cycles[start:start+129]
 candidates.append({'start_index':start,'start_source_frame':769+start,'settled_wind_cycles':6+start/128,'wind_start_phase_frames':start%128,'gait_start_phase':0,'seam_mm':float(np.linalg.norm(q[-1]-q[0],axis=1).max()*1000)})
chosen=min(candidates,key=lambda x:x['seam_mm'])
receipt={'candidates':candidates,'chosen':chosen,'native_trajectory_sha256':hashlib.sha256((W/'plume_settled_cycles.npz').read_bytes()).hexdigest(),'method':'Select one complete 128-frame native wind cycle beginning at a 32-frame gait boundary. Wind start phase may vary; rider/horse gait phase remains zero. No blend, gain change or seam threshold change.'}
(H/'plume_cycle_selection.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
assert chosen['seam_mm']<80,('No complete gait-aligned native plume cycle within limit',chosen)
base=np.load(W/'cloth_raw.npz');out={n:base[n].copy() for n in base.files}
i=chosen['start_index'];q=all_cycles[i:i+129];out['Cataphract_Plume']=q
np.savez_compressed(W/'cloth_raw.npz',**out)
info=settings['garments']['Cataphract_Plume'];info['settle_cycles']=chosen['settled_wind_cycles'];info.update({'selected_cycle':chosen,'raw_loop_join_mm':chosen['seam_mm'],'maximum_frame_step_mm':float(np.linalg.norm(np.diff(q,axis=0),axis=2).max()*1000),'raw_bbox_m':[q.min(axis=(0,1)).tolist(),q.max(axis=(0,1)).tolist()]})
for name,a in out.items():
 settings['garments'][name].update({'raw_loop_join_mm':float(np.linalg.norm(a[-1]-a[0],axis=1).max()*1000),'maximum_frame_step_mm':float(np.linalg.norm(np.diff(a,axis=0),axis=2).max()*1000),'raw_bbox_m':[a.min(axis=(0,1)).tolist(),a.max(axis=(0,1)).tolist()]})
settings['raw_cache_sha256']=hashlib.sha256((W/'cloth_raw.npz').read_bytes()).hexdigest()
settings['garments']['Cataphract_Native_Cloth_Cloak_R1']['settle_cycles']=6
settings['garments']['Cataphract_Native_Cloth_Cloak_R1']['reused_cape_from_first_pass']=True
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8');print('Selected native plume cycle',chosen)
