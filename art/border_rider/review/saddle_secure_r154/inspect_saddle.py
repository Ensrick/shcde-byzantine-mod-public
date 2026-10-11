import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']=='standing_aim_0');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
visible=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and o.visible_camera:
  p,t=geo.world(o);visible.append({'name':o.name,'count':len(p),'bounds':[p.min(0).tolist(),p.max(0).tolist()]})
tack=bpy.data.objects['BR_R89_Display_BR_Tack'];p,t=geo.world(tack);parent=list(range(len(p)))
def root(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for tri in t:
 for j in tri[1:]:parent[root(int(j))]=root(int(tri[0]))
groups={}
for i in range(len(p)):groups.setdefault(root(i),[]).append(i)
components=[]
for idx in groups.values():
 q=p[idx];components.append({'vertices':idx,'count':len(idx),'bounds':[q.min(0).tolist(),q.max(0).tolist()],'mean':q.mean(0).tolist()})
(O/'_work').mkdir(exist_ok=True);np.savez_compressed(O/'_work/saddle_geometry.npz',points=p,triangles=t)
(O/'saddle_inventory.json').write_text(json.dumps({'source':row['candidate'],'source_sha256':row['candidate_sha256'],'visible':visible,'tack_components':components},indent=2)+'\n',encoding='utf-8')
print('## VISIBLE',json.dumps(visible));print('## TACK COMPONENTS',json.dumps([{k:v for k,v in c.items() if k!='vertices'} for c in components]))
