"""Select a measured settled window; retain raw output and the unchanged 60 mm gate."""
from pathlib import Path
import json,numpy as np
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/fitted_walk_barding_r59')
z=np.load(W/'native_physics_all_walk.npz');rows=[]
for c in range(4,7):
    start=1+c*32-int(z['first_frame'])
    rows.append({'cycle':c,'start_frame':1+c*32,'seams_mm':{n:float(np.linalg.norm(z[n][start+32]-z[n][start],axis=1).max()*1000) for n in z.files if n!='first_frame'}})
selected=min(rows,key=lambda r:max(r['seams_mm'].values()))
report={'rule':'Smallest maximum seam of cycles 4..6; same 60 mm gate; subsequent rendered geometry checks remain required','windows':rows,'selected':selected}
(H/'window_selection.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
assert max(selected['seams_mm'].values())<60,report
start=selected['start_frame']-int(z['first_frame'])
np.savez_compressed(W/'native_physics_selected_walk.npz',**{n:z[n][start:start+33] for n in z.files if n!='first_frame'})
print(json.dumps(selected))
