"""Fit near-upright shaft with fixed right-flank anchor, sling-supported upper."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';PREV=R/'art/border_rider/review/flank_anchor_r151'
sys.path[:0]=[str(PREV),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion
ref=np.load(P/'_work/body_reference.npz')['points'];local=np.load(P/'_work/canonical_lance.npz');bank=json.loads((PREV/'fitting_manifest.json').read_bytes());records=[];began=time.time()
lower=np.array([-.325,.36,1.20]);options=[]
for tilt in range(6,33,2):
 for az in range(-110,36,5):
  a,b=math.radians(tilt),math.radians(az);options.append({'tilt':tilt,'az':az,'axis':np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])})
for row in bank['sources']:
 src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));tref=np.load(O/('_work/'+row['id']+'_tack.npz'))['points'];layers=[]
 for f in range(691,812,5):
  rot,off,tr,to,_,yaw=probe.measured({'contact_region':row['contact_region']},ref,tref,f);bottom=tr@lower+to;cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);parts=[]
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
    p,t=geo.world(ob)
    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
  target=np.array([-.23,-.01,2.10]);w=float(probe.smooth((-yaw-5)/35));target=target*(1-w)+(rot@target+off)*w;wanted=target-bottom;wanted/=np.linalg.norm(wanted);valid=[]
  for q in options:
   axis=q['axis'];points=carry_motion.lance_points(local['points'],axis,bottom)
   if probe.collisions(points,local['triangles'],parts):continue
   seat=bottom+axis*((2.10-bottom[2])/axis[2]);near,n,index,d=tree.find_nearest(Vector(seat));lp=rot.T@(np.array(near)-off)
   if d>.25 or lp[1]<-.16 or not 1.8<lp[2]<2.16:continue
   angle=math.degrees(math.acos(np.clip(axis@wanted,-1,1)))
   valid.append({'tilt':q['tilt'],'az':q['az'],'axis':axis.tolist(),'surface_distance':d,'seat':seat.tolist(),'surface':list(near),'cost':angle**2*.45+q['tilt']**2*.15+d*100})
  layers.append({'frame':f,'yaw':yaw,'bottom':bottom.tolist(),'valid':valid});print('## R152 SEARCH',row['id'],f,'choices',len(valid),'seconds',round(time.time()-began,1),flush=True)
 records.append({'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'contact_region':row['contact_region'],'lower_reference':lower.tolist(),'layers':layers});(O/'flank_search.json').write_text(json.dumps({'records':records},indent=2)+'\n')
