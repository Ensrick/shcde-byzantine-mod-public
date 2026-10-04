import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_straight_tip_r29';OUT.mkdir(parents=True,exist_ok=True)
v=next(v for v in json.loads((R/'art/cataphract/shields/catalog.json').read_text())['entries'] if v['key']=='almond_kite/chi_rho_gold')
bpy.ops.wm.open_mainfile(filepath=str(R/v['library']));o=bpy.data.objects[v['objects']['board']]
ids={i for p in o.data.polygons if p.material_index in [1,3] for i in p.vertices};points=sorted(set((round(o.data.vertices[i].co.x,7),round(o.data.vertices[i].co.z,7)) for i in ids))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
lower=[];upper=[]
for p in points:
 while len(lower)>1 and cross(lower[-2],lower[-1],p)<=0:lower.pop()
 lower.append(p)
for p in reversed(points):
 while len(upper)>1 and cross(upper[-2],upper[-1],p)<=0:upper.pop()
 upper.append(p)
hull=lower[:-1]+upper[:-1];cx=.4332;right=sorted([(z,x-cx) for x,z in hull if x>=cx]);widest=max(right,key=lambda p:p[1])
(OUT/'outline_probe.json').write_text(json.dumps({'hull_xz':hull,'right_z_halfwidth':right,'widest':widest,'selected_vertices':len(ids),'source':v},indent=2));print('## shield outline',{'widest':widest,'range_z':[min(z for x,z in hull),max(z for x,z in hull)],'hull_vertices':len(hull)},flush=True)
