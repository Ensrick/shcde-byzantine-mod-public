import bpy,sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
bpy.ops.wm.open_mainfile(filepath=str(HERE/'_work/Mameluke_Snug_Helmet_R6.blend'))
co,_=gk.world_mesh(bpy.data.objects['Mameluke_Seljuk_Eagle_Helmet'])
for z in (2.08,2.12,2.16,2.20,2.24,2.28,2.32):
 band=co[(co[:,2]>z-.02)&(co[:,2]<z+.02)]
 print('## source band',z,'count',len(band),'width/depth',np.ptp(band[:,:2],axis=0).tolist(),flush=True)
F=np.array(json.loads((HERE/'measurements.json').read_text())['anatomical_head_frame']);inv=np.linalg.inv(F)
for name in ('CC0_Head_Only','Mameluke_Seljuk_Helmet_Snug_Head_Fit_R6'):
 co,_=gk.world_mesh(bpy.data.objects[name]);local=co@inv[:3,:3].T+inv[:3,3]
 for z in (.04,.08,.12,.16,.19):
  band=local[(local[:,2]>z-.015)&(local[:,2]<z+.015)]
  if len(band):print('## fitted band',name,z,'width/depth',np.ptp(band[:,:2],axis=0).tolist(),flush=True)
