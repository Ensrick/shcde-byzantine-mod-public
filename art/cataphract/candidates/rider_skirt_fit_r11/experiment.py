import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(R/'art/tools')]
import gear_kit as gk
ob=bpy.data.objects['Cataphract_Varangian_Torso_R1'];reg=json.loads((OUT/'regions.json').read_text());raw=np.array([list(v.co) for v in ob.data.vertices]);_,tr=gk.world_mesh(ob)
parts={r['id']:set(r['vertices']) for r in reg};pantids=parts[2]|parts[3];skirtids=parts[0]|parts[1]|parts[9]
pt=[list(t) for t in tr if all(int(i) in pantids for i in t)];st=[list(t) for t in tr if all(int(i) in skirtids for i in t)]
rig=next(m.object for m in ob.modifiers if m.type=='ARMATURE')
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def adjust(reduction):
 x=raw.copy()
 for part,side in [(2,'l'),(3,'r')]:
  ids=list(parts[part]);p=raw[ids];bone=rig.data.bones['thigh_'+side];h=np.array(bone.head_local);axis=np.array(bone.tail_local)-h;axis/=np.linalg.norm(axis)
  along=(p-h)@axis;cent=h+along[:,None]*axis;rad=p-cent
  influence=smooth(.59,.74,p[:,2])*(1-smooth(.91,.995,p[:,2]))
  x[ids]=p-rad*(reduction*influence[:,None])
 return x
def count():
 co,_=gk.world_mesh(ob);a=BVHTree.FromPolygons(co.tolist(),pt,all_triangles=True);b=BVHTree.FromPolygons(co.tolist(),st,all_triangles=True);pairs=a.overlap(b)
 return len(pairs), sorted(set(int(i) for ia,_ in pairs for i in pt[ia]))
rec={'baseline':count(),'trials':[],'armature_preserve_volume':next(m for m in ob.modifiers if m.type=='ARMATURE').use_deform_preserve_volume}
for reduction in [.15,.25,.35,.45,.55]:
 x=adjust(reduction)
 for v,co in zip(ob.data.vertices,x):v.co=co
 ob.data.update();bpy.context.view_layer.update()
 rec['trials'].append({'reduction':reduction,'max_displacement':float(np.linalg.norm(x-raw,axis=1).max()),'contacts':count()})
(OUT/'experiment.json').write_text(json.dumps(rec,indent=2));print('## trouser trials',json.dumps(rec),flush=True)
