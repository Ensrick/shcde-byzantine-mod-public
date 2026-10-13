"""Whole-action global back-surface paths; never choose an elbow dodge per pose."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';old=R/'art/border_rider/review/soft_sling_shot_r156'
sys.path[:0]=[str(old),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
import inspect_fitting as read,geometry_reader as geo,body_frame,body_sling_clean as envelope
sys.path.insert(0,str(O));import torso_hull
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
row=json.loads((old/'build_B.json').read_bytes());src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);ref=np.load(P/'_work/body_reference.npz')['points'];rot0,off0,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());bottom_ref=np.array(r155['butt']);axis_ref=np.array(r155['axis']);port0=bottom_ref+axis_ref*((1.965-bottom_ref[2])/axis_ref[2]);local0=rot0.T@(port0-off0);center=np.array([0.,-.20,local0[2]]);theta0=math.degrees(math.atan2(local0[0],-(local0[1]+.20)));raw=np.load(P/'_work/canonical_lance.npz')
hard_names=('BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms')
def contact(hull,theta,z):
 a=math.radians(theta);direction=np.array([math.sin(a),-math.cos(a),0]);c=np.array([0.,-.20,z]);p,n,i,d=hull.ray_cast(Vector(c+direction*.85),Vector(-direction),1.1);assert p is not None,'No measured back-surface contact';p=np.array(p);n=np.array(n)
 if n@direction<0:n=-n
 return p+n/np.linalg.norm(n)*.020
settings=[{'offset_deg':shift,'slide_gain':gain,'height_offset_m':0} for shift in (-20,-10,0) for gain in (.5,1.,1.5)]
records=[{'settings':s,'hard_hits':[],'side_range':[],'motion':[],'back_gap':[]} for s in settings]
phases=sorted(set([691+i*3 for i in range(40)]+[f+q for f in (755,782,783,786,787) for q in (0,.25,.5,.75)]))
for f in phases:
 read.frame(f);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);lower_z=(tr@bottom_ref+to)[2];bearing=tr@np.array(r155['shaft_saddle_side_bearing'])+to;delta=rot0.T@rot;yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]));hp,ht=torso_hull.hull(bpy.data.objects,geo.world,rot,off);hull=BVHTree.FromPolygons(hp,ht,all_triangles=True);parts=[]
 for name in hard_names:
  p,t=geo.world(bpy.data.objects[name]);parts.append((name,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0)))
 # The old saddle reference sits inside the horse silhouette for inward
 # leans. Use the actual exposed horse/tack side at the same y/z, not a
 # made-up bracket, keeping the bearing on the anatomical RIGHT side.
 skin=[]
 for name,tree,l,h in parts[:3]:
  p,n,k,d=tree.ray_cast(Vector((-1.,bearing[1],bearing[2])),Vector((1,0,0)),1.2)
  if p is not None:skin.append(p.x)
 if skin:bearing[0]=min(bearing[0],min(skin)-.020)
 world_hull=hp@rot.T+off
 for rec in records:
  s=rec['settings'];theta=theta0+s['offset_deg']-s['slide_gain']*yaw;local=contact(hull,theta,local0[2]+s['height_offset_m']);port=rot@local+off;sx=(port[0]-bearing[0])/(port[2]-bearing[2]);sy=(port[1]-bearing[1])/(port[2]-bearing[2]);req=[sy]
  for z in np.linspace(1.58,2.04,40):
   x=bearing[0]+sx*(z-bearing[2]);near=world_hull[(abs(world_hull[:,2]-z)<.04)&(abs(world_hull[:,0]-x)<.08)]
   if len(near):req.append((float(near[:,1].max())+.020-bearing[1])/(z-bearing[2]))
  axis=np.array([sx,max(req),1.]);axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);m=np.array(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());p=raw['points']@m.T+bottom;tree=BVHTree.FromPolygons(p,raw['triangles'],all_triangles=True);lo=p.min(0);hi=p.max(0)
  for name,t,l,h in parts:
   if not(np.any(hi<l) or np.any(lo>h)) and tree.overlap(t):rec['hard_hits'].append([f,name])
  bearing=bottom+axis*((1.24-bottom[2])/axis[2]);rec['side_range'].append(float((tr.T@(bearing-to))[0]));rec['motion'].append({'frame':f,'bottom':bottom.tolist(),'axis':axis.tolist(),'theta':theta,'yaw':yaw,'contact':port.tolist()})
 if int((f-691))%15==0:print('## R157 BACK PROBE',f,flush=True)
for rec in records:
 rec['hard_hit_count']=len(rec['hard_hits']);rec['side_x_range']=[min(rec['side_range']),max(rec['side_range'])];rec.pop('side_range');rec['lower_right_region']=rec['side_x_range'][1]<-.20
records.sort(key=lambda q:(q['hard_hit_count'],not q['lower_right_region'],abs(q['settings']['offset_deg']),abs(q['settings']['height_offset_m']),abs(q['settings']['slide_gain']-1)))
(O/'torso_supported_probe.json').write_text(json.dumps({'source':row['source'],'source_sha256':row['source_sha256'],'scope':'Anatomical torso-only back tangent and actual right horse-side support. No cape or elbow in motion driver. Screening only.','theta0':theta0,'local_contact_reference':local0.tolist(),'sample_count':len(phases),'candidates':records},indent=2)+'\n',encoding='utf-8');print('## R157 BEST TORSO SUPPORT',records[0]['settings'],'hits',records[0]['hard_hit_count'],'side',records[0]['side_x_range'],flush=True)
