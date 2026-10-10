"""Cache unchanged equipped source geometry for bounded shoulder carry search."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read
import geometry_reader as geo
import fit_carry as fit
PHASES=list(range(691,812,5))
TERMS=('Warrior_Part_Upper','Male_Peasant_Arms','BR_Tack','Kenchoo_Body_CC0_Gaits_PROOF','BR_Quiver','VikingShieldWood')

def torso_frame(a,b):
 # The old sling spans multiple torso joints and is not a rigid saddle.
 # Infer orientation from its upper twelve vertices only; report residual.
 # This frame fits new gear, and never transforms the actual rider mesh.
 a=a[:12];b=b[:12];ac=a.mean(0);bc=b.mean(0)
 u,s,vt=np.linalg.svd((a-ac).T@(b-bc));r=vt.T@u.T
 if np.linalg.det(r)<0:vt[-1]*=-1;r=vt.T@u.T
 t=bc-r@ac
 return r,t,float(np.linalg.norm(a@r.T+t-b,axis=1).max())

def main():
 bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
 refrow=next(r for r in bank['actions'] if r['id']=='standing_aim_0')
 bpy.ops.wm.open_mainfile(filepath=str(R/refrow['candidate']));read.frame(691)
 ref,_=geo.world(read.obj('BR_Spear_Strap'))
 np.save(O/'_work/strap_reference.npy',ref)
 print('## R146 STRAP_REFERENCE',ref.tolist(),flush=True)
 records=[]
 for row in (r for r in bank['actions'] if '_aim_' in r['id']):
  src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(src))
  cloth=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)]
  parts={t:read.obj(t) for t in TERMS};parts.update({o.name:o for o in cloth});data={};poses=[]
  for i,f in enumerate(PHASES):
   read.frame(f);a,t=geo.world(read.obj('BR_Spear_Strap'));rot,off,err=torso_frame(ref,a)
   poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist(),'fit_error':err})
   for name,ob in parts.items():
    a,t=geo.world(ob);data[name+'_points_'+str(i)]=a
    if i==0:data[name+'_triangles']=t
  dest=O/('_work/cache_'+row['id']+'.npz');np.savez_compressed(dest,**data)
  records.append({'id':row['id'],'source':row['candidate'],'source_sha256':row['candidate_sha256'],'cache':dest.name,'poses':poses,'parts':list(parts)})
  print('## R146 CACHED',row['id'],'complete action',len(PHASES),'poses',flush=True)
 (O/'calibration.json').write_text(json.dumps({'reference':refrow,'phases':PHASES,'sources':records},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
