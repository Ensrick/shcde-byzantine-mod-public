import bpy,json,sys,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/hoplite_teardrop_r38';OUT.mkdir(parents=True,exist_ok=True)
rec=json.loads((R/'art/cataphract/review/teardrop_designs_r37/manifest.json').read_text());v=next(v for v in rec['variants'] if v['key']=='almond_kite/chi_rho_gold')
bpy.ops.wm.open_mainfile(filepath=str(R/v['candidate']));o=bpy.data.objects[v['objects']['paint']]
pts=sorted(set((float(v.co.x),float(v.co.z)) for v in o.data.vertices))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
lo=[];hi=[]
for p in pts:
 while len(lo)>1 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
 lo.append(p)
for p in reversed(pts):
 while len(hi)>1 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
 hi.append(p)
hull=lo[:-1]+hi[:-1];a=np.array(pts);center=[float((a[:,0].min()+a[:,0].max())/2),float((a[:,1].min()+a[:,1].max())/2)]
(OUT/'outline.json').write_text(json.dumps({'source':v['candidate'],'source_sha256':v['candidate_sha256'],'hull_xz':hull,'center_xz':center,'bounds_xz':[a.min(0).tolist(),a.max(0).tolist()]},indent=2))
print('## teardrop outline',center,[a.min(0).tolist(),a.max(0).tolist()],len(hull),flush=True)
