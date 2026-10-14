"""Smooth coherent sling on protected complete forward shot; no actor edits."""
import sys,json,hashlib,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))
import torso_hull
import inspect_fitting as read,geometry_reader as geo,body_frame,rigid_lance,propagate as preserve,build_sling as shapes,body_sling_clean as envelope
from preservation_contract_g import host,material
sys.path.insert(0,str(O))
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
O.joinpath('_work').mkdir(exist_ok=True);began=time.time()
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());static=R/r155['candidate'];assert read.sha(static)==r155['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(static));read.frame(691)
ref=np.load(P/'_work/body_reference.npz')['points'];r0,o0,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);old,_=geo.world(bpy.data.objects['R155_Existing_Rifle_Style_Sling']);oldcenters=old.reshape(-1,6,3).mean(1);body_local=(oldcenters[32:613]-o0)@r0;bottom_ref=np.array(r155['butt']);axis_ref=np.array(r155['axis']);port_ref=bottom_ref+axis_ref*((1.965-bottom_ref[2])/axis_ref[2]);port_local=r0.T@(port_ref-o0)
assert len(body_local)>300,'Wrong sling wrap selection';np.savez_compressed(O/'_work/approved_sling_reference_D.npz',body_local=body_local,bottom=bottom_ref,axis=axis_ref,port_local=port_local)
direction_row=json.loads((R/'art/border_rider/review/directional_back_slide_r158/case.json').read_bytes());direction_row=next(a for a in direction_row['sources'] if a['id']=='standing_aim_3');src=R/direction_row['candidate'];assert read.sha(src)==direction_row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o.name for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera];samples={}
for f in (691,706,721,736,751,766,781,796,810):
 read.frame(f);samples[str(f)]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in visible}
read.frame(691);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;raw=np.load(P/'_work/canonical_lance.npz');leather=bpy.data.objects['BR_Spear_Strap'].data.materials[0]
print('## R159 SOURCE',len(originals),len(body_local),'seconds',round(time.time()-began),flush=True)
def mesh(name,p,f,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],f);me.update()
 if mat:me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);return ob
def keyed(ob,poses):
 for i,p in enumerate(poses):
  k=ob.shape_key_add(name='R159_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
  if i==0:ob.data.shape_keys.use_relative=False
 d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='source_clock*2.0';assert max(abs(k.frame-i*10) for i,k in enumerate(ob.data.shape_keys.key_blocks))<.01,'Unexpected native key timing beyond float roundoff'
def resample(p,n):
 lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];assert lengths[-1]>.1
 return np.column_stack([np.interp(np.linspace(0,lengths[-1],n),lengths,p[:,j]) for j in range(3)])
def smooth(p,radius=3):
 weights=np.exp(-np.arange(-radius*3,radius*3+1,dtype=float)**2/(2*radius**2));weights/=weights.sum();pad=np.pad(p,((len(weights)//2,)*2,(0,0)),mode='edge');return np.column_stack([np.convolve(pad[:,j],weights,mode='valid') for j in range(3)])
def curve(start,end,start_tangent,end_tangent,n):
 d=np.linalg.norm(end-start);a=start_tangent/np.linalg.norm(start_tangent)*d*.6;b=end_tangent/np.linalg.norm(end_tangent)*d*.6;q=np.linspace(0,1,n)[:,None]
 return (2*q**3-3*q**2+1)*start+(q**3-2*q**2+q)*a+(-2*q**3+3*q**2)*end+(q**3-q**2)*b
def make_band(bottom,axis,rot,off):
 hull_p,hull_t=envelope.body_hull(bpy.data.objects,geo.world,rot,off);hull=BVHTree.FromPolygons(hull_p,hull_t,all_triangles=True);body=resample(body_local,177);body=smooth(body,3.0)
 # Smooth coherent centerline with repeated whole-center surface projection;
 # never project individual ribbon corners and twist its cross-section.
 for step in range(3):
  for i,p in enumerate(body):
   near,n,k,d=hull.find_nearest(Vector(p));near=np.array(near);n=np.array(n)
   if n@(near-np.array([0,-.20,1.85]))<0:n=-n
   if (p-near)@n<.009:body[i]=near+n*.009
  if step<2:body=smooth(body,2.0)
 body=body@rot.T+off
 high=bottom+axis*((1.965-bottom_ref[2])/axis_ref[2]);low=bottom+axis*((1.44-bottom_ref[2])/axis_ref[2])
 def latch(c,b):
  v=b-c;v-=axis*(v@axis);return c+v/np.linalg.norm(v)*.027
 high=latch(high,body[0]);low=latch(low,body[-1]);upper=curve(high,body[0],body[0]-high,body[2]-body[0],25);lower=curve(body[-1],low,body[-1]-body[-3],low-body[-1],25)
 centers=np.concatenate([upper[:-1],body,lower[1:]]);centers=resample(centers,225);centers=smooth(centers,1.3);centers[0]=high;centers[-1]=low
 points=[];faces=[];previous=None;max_turn=0.
 for i,c in enumerate(centers):
  tangent=centers[min(i+1,224)]-centers[max(0,i-1)];tangent/=np.linalg.norm(tangent);local=rot.T@(c-off);near,n,k,d=hull.find_nearest(Vector(local));normal=rot@np.array(n)
  if normal@(c-(rot@np.array([0,-.20,1.85])+off))<0:normal=-normal
  desired=np.cross(tangent,normal)
  if np.linalg.norm(desired)<1e-6:desired=rot@np.array([1.,0,0]);desired-=tangent*(desired@tangent)
  desired/=np.linalg.norm(desired)
  if previous is not None:
   transported=previous-tangent*(previous@tangent);transported/=np.linalg.norm(transported)
   if desired@transported<0:desired=-desired
   width=transported*.75+desired*.25;width/=np.linalg.norm(width)
  else:width=desired
  previous=width;normal=np.cross(width,tangent);normal/=np.linalg.norm(normal)
  for w,h in ((-1,-1),(1,-1),(1,1),(-1,1)):points.append(c+width*w*.0125+normal*h*.0015)
 for i in range(224):
  for j in range(4):faces.append((i*4+j,(i+1)*4+j,(i+1)*4+(j+1)%4,i*4+(j+1)%4))
 faces.extend(((3,2,1,0),tuple(224*4+j for j in range(4))))
 tangents=np.diff(centers,axis=0);tangents/=np.linalg.norm(tangents,axis=1)[:,None];turns=np.degrees(np.arccos(np.clip((tangents[1:]*tangents[:-1]).sum(1),-1,1)))
 collars=[];cf=[]
 for c in (bottom+axis*((1.965-bottom_ref[2])/axis_ref[2]),bottom+axis*((1.44-bottom_ref[2])/axis_ref[2])):
  p,f=shapes.ring(c,axis);cf.extend(tuple(j+len(collars) for j in t) for t in f);collars.extend(p)
 return np.array(points),faces,np.array(collars),cf,{'max_centerline_bend_deg':float(turns.max()),'length_m':float(np.linalg.norm(np.diff(centers,axis=0),axis=1).sum())}
settings={'offset_deg': -20, 'slide_gain': 0.75, 'height_offset_m':0,'rearward_slide_m':.15,'slide_gate':'sin squared of half continuous torso yaw'};states=[];raw_x=[];raw_y=[];torso_reference=None;side_ref=np.array(r155['shaft_saddle_side_bearing']);previous_yaw=None
for j in range(239):
 phase=691+j*.5;read.frame(phase);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;lower_z=(tr@bottom_ref+to)[2];delta=r0.T@rot;yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]));
 if previous_yaw is not None:yaw=previous_yaw+(yaw-previous_yaw+180)%360-180
 previous_yaw=yaw;local0=port_local;theta0=math.degrees(math.atan2(local0[0],-(local0[1]+.20)));theta=theta0+settings['offset_deg']+settings['slide_gain']*yaw;theta=-180+75*math.tanh((theta+180)/75)
 hp,ht=torso_hull.hull(bpy.data.objects,geo.world,rot,off);hull=BVHTree.FromPolygons(hp,ht,all_triangles=True);angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0]);center=np.array([0.,-.20,local0[2]]);p,n,k,d=hull.ray_cast(Vector(center+direction*.85),Vector(-direction),1.1);assert p is not None
 p=np.array(p);n=np.array(n)
 if n@direction<0:n=-n
 port=rot@(p+n/np.linalg.norm(n)*.020)+off;sx=(port[0]-bearing[0])/(port[2]-bearing[2]);sy=(port[1]-bearing[1])/(port[2]-bearing[2]);requirements=[sy];world_hull=hp@rot.T+off
 for z in np.linspace(1.58,2.04,40):
  x=bearing[0]+sx*(z-bearing[2]);near=world_hull[(abs(world_hull[:,2]-z)<.04)&(abs(world_hull[:,0]-x)<.08)]
  if len(near):requirements.append((float(near[:,1].max())+.020-bearing[1])/(z-bearing[2]))
 raw_x.append(sx);raw_y.append(max(requirements));states.append((rot,off,bearing,lower_z,theta,yaw))
 if j%40==0:print('## R159 TORSO SLIDE',phase,theta,flush=True)
raw_x=np.array(raw_x);raw_y=np.array(raw_y);weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum();filtered_x=np.convolve(np.pad(raw_x,(9,9),mode='wrap'),weights,mode='valid');filtered_y=np.convolve(np.pad(raw_y,(9,9),mode='wrap'),weights,mode='valid');global_lift=float(np.max(raw_y-filtered_y))+.003;filtered_y+=global_lift
guides=[];bands=[];cuffs=[];motion=[]
for j,(rot,off,bearing,lower_z,theta,yaw) in enumerate(states):
 read.frame(691+j*.5);axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);rear_slide=float(json.loads((O/'selection_D.json').read_bytes())['amount'])*math.sin(min(abs(math.radians(yaw)),math.pi)/2)**2;target=bearing+axis*((1.965-bearing[2])/axis[2])+np.array([float(json.loads((O/'selection_D.json').read_bytes())['lateral'])*math.sin(min(abs(math.radians(yaw)),math.pi)/2)**2,rear_slide,0.]);axis=target-bearing;axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':691+j*.5,'bottom':bottom.tolist(),'axis':axis.tolist(),'saddle_side_contact':bearing.tolist(),'back_angle_deg':theta,'torso_yaw_deg':yaw,**info})
assert len(guides)==len(bands)==len(cuffs)==len(motion)==239
(O/'back_support_recipe_D.json').write_text(json.dumps({'settings':settings,'global_y_lift_slope':global_lift,'pivot_reference':side_ref.tolist(),'method':'Author-requested greater far-right clearance; anatomical torso back trajectory throughout turn; actual right saddle-side bearing retained, extra lower shaft pivots along right flank at original lower height. No elbow/cape or per-frame alternate angle in motion driver. Globally smoothed geometric contact, not native rigid-body simulation.'},indent=2)+'\n',encoding='utf-8')
np.savez_compressed(O/'_work/captured_gear_D.npz',guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
guide=mesh('R159_Right_Side_Guide',guides[0],[],None);guide.hide_render=True;guide.visible_camera=False;keyed(guide,guides)
band=mesh('R159_Soft_Rifle_Sling',bands[0],bf,leather);keyed(band,bands);cuff=mesh('R159_Shaft_Cuffs',cuffs[0],cf,leather);keyed(cuff,cuffs)
for ob in (band,cuff):
 for poly in ob.data.polygons:poly.use_smooth=True
lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R159_Carried_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,raw['points'])
assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==hosts[n] for n,v in originals.items());aa=preserve.actions();assert all(aa.get(n)==v for n,v in actions.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items())
for f,hashes in samples.items():
 read.frame(int(f));assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==h for n,h in hashes.items())
read.frame(691);sc.frame_start=691;sc.frame_end=810;sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0;dest=O/'_work/Border_Rider_standing_aim_3_Back_Slide_R159D.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
np.savez_compressed(O/'_work/captured_gear_D.npz',guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
record={'source':direction_row['candidate'],'source_sha256':direction_row['candidate_sha256'],'approved_static_source':r155['candidate'],'approved_static_source_sha256':r155['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'scope':'Complete standing_aim_3 only','frame_range':[691,810],'fps':30,'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'protected_samples':samples,'visible_original':visible,'motion':motion,'bottom_reference':bottom_ref.tolist(),'axis_reference':axis_ref.tolist(),'original_cape_visible':True,'method':'Anatomical torso back slide with preserved right saddle-side bearing; lower extra length pivots along right flank at original height. Valid239 half-phase action capture excludes source reset sentinel. No elbow/cape drives the shaft, no per-pose alternate-axis selection. Continuous unwrapped torso yaw, smooth back-hemisphere saturation and one enlarged whole-action rearward-and-lateral slide driven by torso turn; geometric fitted contact, not free native physics.','author_review':'pending','installed':False};(O/'build_D.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print('## R159 SAVED',dest.name,flush=True)
