import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion
ref=np.load(P/'_work/body_reference.npz')['points'];raw=np.load(P/'_work/canonical_lance.npz');row=json.loads((O/'anatomy.json').read_bytes())['records'][0];bpy.ops.wm.open_mainfile(filepath=str(R/row['source']));tref=np.load(O/('_work/'+row['id']+'_tack.npz'))['points'];result=[]
for f in (691,751,781):
 rot,off,tr,to,mount,yaw=probe.measured(row,ref,tref,f);cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);parts=[];lp=(cp-off)@rot;region=lp[(lp[:,2]>1.88)&(lp[:,2]<2.08)];print('## R151 CLOTH',f,'local shoulder bounds',region.min(0),region.max(0),flush=True)
 for ob in bpy.context.scene.objects:
  if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
   p,t=geo.world(ob)
   if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
 choices=[]
 for y in (.2,.4,.6,.75):
  bottom=np.array([-.4,y,.60])
  for tilt in range(0,51,2):
   for az in range(-180,181,10):
    a=math.radians(tilt);b=math.radians(az);axis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);p=carry_motion.lance_points(raw['points'],axis,bottom);hits=probe.collisions(p,raw['triangles'],parts)
    if hits:continue
    seat=bottom+axis*((1.98-bottom[2])/axis[2]);near,n,idx,d=tree.find_nearest(Vector(seat));local=rot.T@(np.array(near)-off);choices.append({'y':y,'tilt':tilt,'az':az,'distance':d,'local':local.tolist(),'axis':axis.tolist()})
 choices.sort(key=lambda q:q['distance']);print('## R151 CLEAR',f,choices[:6],flush=True);result.append({'frame':f,'closest_clear':choices[:50]})
(O/'diagnosis.json').write_text(json.dumps({'records':result},indent=2)+'\n',encoding='utf-8')
