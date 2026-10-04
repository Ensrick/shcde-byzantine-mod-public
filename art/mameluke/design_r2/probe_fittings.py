import bpy,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(HERE/'_work/sabre_source.blend'));o=bpy.data.objects['Sword'];co=np.array([v.co[:] for v in o.data.vertices]);rec={'bounds_local':[co.min(0).tolist(),co.max(0).tolist()],'bins':[]}
for lo in np.arange(co[:,0].min(),co[:,0].max(),.025):
 pts=co[(co[:,0]>=lo)&(co[:,0]<lo+.025)]
 if len(pts):rec['bins'].append({'x_range':[float(lo),float(lo+.025)],'n':len(pts),'y_range':[float(pts[:,1].min()),float(pts[:,1].max())],'z_range':[float(pts[:,2].min()),float(pts[:,2].max())]})
(HERE/'_work/sabre_geometry.json').write_text(json.dumps(rec,indent=2));print('## SABRE_LOCAL',json.dumps(rec),flush=True)
bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'design_r1/_work/Mameluke_Design_R1.blend'));m=bpy.data.objects['Cataphract_Mace'];s=bpy.data.objects['Mameluke_Cloth_Waist_Wrap'];co=np.array([v.co[:] for v in s.data.vertices]);print('## SASH',co.min(0).tolist(),co.max(0).tolist(),flush=True);print('## MACE',list(map(list,m.matrix_world)),flush=True)
