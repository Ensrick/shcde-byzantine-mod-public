"""Measure upright right-flank carry against the visible saved actor geometry."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';W.mkdir(exist_ok=True)
P=R/'art/border_rider/review/shoulder_sling_r146';PREV=R/'art/border_rider/review/flank_anchor_r151'
sys.path[:0]=[str(PREV),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion
bank=json.loads((PREV/'fitting_manifest.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];local=np.load(P/'_work/canonical_lance.npz');records=[]
for row in bank['sources']:
 src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);tref,_=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);np.savez_compressed(W/(row['id']+'_tack.npz'),points=tref)
 horse,ht=geo.world(bpy.data.objects['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF']);horse_tree=BVHTree.FromPolygons(horse,ht,all_triangles=True);anchors=[]
 for y in (.22,.36,.48):
  z=1.05;hit,n,i,d=horse_tree.ray_cast(Vector((-.7,y,z)),Vector((1,0,0)),1.4)
  if hit is not None:anchors.append([float(hit.x)-.028,y,z])
 print('## R152 MEASURED FLANK',row['id'],anchors,flush=True)
 poses=[]
 for f in (691,721,751,781):
  rot,off,tr,to,_,yaw=probe.measured({'contact_region':row['contact_region']},ref,tref,f);parts=[];inventory=[]
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
    p,t=geo.world(ob)
    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
    if f==691 and any(q in ob.name for q in ('Body','Cloth','Padding','Armor','Sleeve','Torso')):inventory.append({'name':ob.name,'bounds':[p.min(0).tolist(),p.max(0).tolist()],'points':len(p)})
  cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);choices=[]
  for anchor in anchors:
   bottom=tr@np.array(anchor)+to;valid=[]
   for tilt in range(4,33,2):
    for az in range(-130,36,10):
     a,b=math.radians(tilt),math.radians(az);axis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);p=carry_motion.lance_points(local['points'],axis,bottom)
     if probe.collisions(p,local['triangles'],parts):continue
     seat=bottom+axis*((1.98-bottom[2])/axis[2]);near,n,i,d=tree.find_nearest(Vector(seat));lp=rot.T@(np.array(near)-off)
     if d>.17 or lp[1]<-.16 or not 1.70<lp[2]<2.18:continue
     valid.append({'tilt':tilt,'az':az,'axis':axis.tolist(),'distance':d,'local_seat':lp.tolist(),'bottom':bottom.tolist(),'cost':tilt**2*.15+d*500})
   valid.sort(key=lambda x:x['cost']);choices.append({'anchor':anchor,'count':len(valid),'best':valid[:12]})
  poses.append({'frame':f,'yaw':yaw,'choices':choices,'inventory':inventory});print('## R152 UPRIGHT',row['id'],f,[(q['anchor'],q['count'],q['best'][:1]) for q in choices],flush=True)
 records.append({'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'contact_region':row['contact_region'],'anchors':anchors,'poses':poses});(O/'upright_probe.json').write_text(json.dumps({'records':records},indent=2)+'\n')
