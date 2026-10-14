"""Reproduce actual collar/shoulder distortion and trace it to source skin weights."""
from pathlib import Path
import bpy,sys,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec=n.read(H.parent/'forward_cuff_D_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene;ob=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(0);bpy.context.view_layer.update()
q0,tr=n.gk.world_mesh(ob);assert len(q0)==len(ob.data.vertices)
inv=next(x for x in n.read(R/'art/fire_siphoner/carry_candidate/scaled_inventory.json') if x['name']=='Torso');component_of={int(v):i for i,c in enumerate(inv['components']) for v in c['ids']}
names={g.index:g.name for g in ob.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups if names[g.group] in rig.data.bones} for v in ob.data.vertices]
def vertex(i):return {'id':int(i),'world0':q0[i].tolist(),'raw':list(ob.data.vertices[i].co),'weights':weights[i],'component':component_of[int(i)]}
hits=[{'triangle':i,'vertices':[vertex(int(j)) for j in tr[i]]} for i in [1493,1484,1269,6989,5629,1248]]
edges=np.array([e.vertices[:] for e in ob.data.edges]);lens0=np.linalg.norm(q0[edges[:,1]]-q0[edges[:,0]],axis=1)
mask=(q0[edges].mean(1)[:,2]>1.96)&(lens0>.0001);ei=np.flatnonzero(mask);selected=edges[ei];original=lens0[ei];maxratio=np.ones(len(ei));minratio=np.ones(len(ei));peak=np.zeros(len(ei));samples=[]
for fi in range(201):
 f=fi*.5;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();q,_=n.gk.world_mesh(ob);ratio=np.linalg.norm(q[selected[:,1]]-q[selected[:,0]],axis=1)/original
 better=ratio>maxratio;peak[better]=f;maxratio=np.maximum(maxratio,ratio);minratio=np.minimum(minratio,ratio);samples.append(q)
top=np.argsort(-maxratio)[:40];worst=[{'edge':int(ei[k]),'ratio':float(maxratio[k]),'minimum':float(minratio[k]),'peak_frame':float(peak[k]),'vertices':[vertex(int(i)) for i in selected[k]]} for k in top]
components=[]
for ci,comp in enumerate(inv['components']):
 ids=np.array(comp['ids']);qq=q0[ids];count=sum(1 for i in ids if weights[i].get('neck_01',0)>.01)
 if qq[:,2].max()>1.96:components.append({'component':ci,'vertices':len(ids),'bounds':[qq.min(0).tolist(),qq.max(0).tolist()],'neck_weighted':count,'source_bounds':comp['bounds']})
np.savez_compressed(W/'baseline_torso.npz',q=np.array(samples),triangles=tr,edges=edges,frames=np.arange(201)*.5)
result={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'object':ob.name,'ray_hit_triangles':hits,'upper_components':components,'upper_edge_stretch':worst,'samples':201,'scope':'Actual saved deformation; edge strain relative to source pose is diagnostic, not universal fabric or anatomy limits'}
(H/'skin_diagnosis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');assert n.sha(path)==rec['scene_sha256']
print('## Shoulder actual upper skin worst',json.dumps(worst[:5]),flush=True)
print('## Shoulder hit weights',json.dumps(hits[:2]),flush=True)
