"""Smooth coherent sling on protected complete forward shot; no actor edits."""
import sys,json,hashlib,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
import inspect_fitting as read,geometry_reader as geo,body_frame,rigid_lance,propagate as preserve,build_sling as shapes,body_sling_clean as envelope
from preservation_contract_g import host,material
sys.path.insert(0,str(O))
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
O.joinpath('_work').mkdir(exist_ok=True);began=time.time()
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());static=R/r155['candidate'];assert read.sha(static)==r155['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(static));read.frame(691)
ref=np.load(P/'_work/body_reference.npz')['points'];r0,o0,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);old,_=geo.world(bpy.data.objects['R155_Existing_Rifle_Style_Sling']);oldcenters=old.reshape(-1,6,3).mean(1);body_local=(oldcenters[32:613]-o0)@r0;bottom_ref=np.array(r155['butt']);axis_ref=np.array(r155['axis']);port_ref=bottom_ref+axis_ref*((1.965-bottom_ref[2])/axis_ref[2]);port_local=r0.T@(port_ref-o0)
assert len(body_local)>300,'Wrong sling wrap selection';np.savez_compressed(O/'_work/approved_sling_reference_B.npz',body_local=body_local,bottom=bottom_ref,axis=axis_ref,port_local=port_local)
src=R/r155['source'];assert read.sha(src)==r155['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o.name for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera];samples={}
for f in (691,706,721,736,751,766,781,796,810):
 read.frame(f);samples[str(f)]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in visible}
read.frame(691);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;raw=np.load(P/'_work/canonical_lance.npz');leather=bpy.data.objects['BR_Spear_Strap'].data.materials[0]
print('## R156 SOURCE',len(originals),len(body_local),'seconds',round(time.time()-began),flush=True)
def mesh(name,p,f,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],f);me.update()
 if mat:me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);return ob
def keyed(ob,poses):
 for i,p in enumerate(poses):
  k=ob.shape_key_add(name='R156_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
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
guides=[];bands=[];cuffs=[];motion=[];previous=None
for j in range(241):
 phase=691+j*.5
 read.frame(phase);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bottom=tr@bottom_ref+to;goal=rot@port_local+off;wanted=goal-bottom;wanted/=np.linalg.norm(wanted);parts=[]
 for name in visible:
  p,t=geo.world(bpy.data.objects[name]);parts.append((name,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0)))
 # Body and horse are hard guards. Cloth/tack contacts are listed separately,
 # not quietly changed into passes or allowed to move the pole far outboard.
 hard_names=('BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms')
 assert set(hard_names).issubset(visible),'Missing evaluated horse/body selection'
 hard=[p for p in parts if p[0] in hard_names];assert len(hard)==9
 for nearby in (max(691,phase-.25),min(811,phase+.25)):
  read.frame(nearby)
  for name in hard_names:
   q,t=geo.world(bpy.data.objects[name]);hard.append((name,BVHTree.FromPolygons(q,t,all_triangles=True,epsilon=.002),q.min(0)-.002,q.max(0)+.002))
 read.frame(phase)
 base=tr@axis_ref;axes=[base,wanted]
 if previous is not None:
  for mix in (.08,.16,.25,.5):
   a=previous*(1-mix)+wanted*mix;a/=np.linalg.norm(a);axes.append(a)
  axes.append(previous)
 for dt in (-8,-4,0,4,8):
  for da in (-20,-10,0,10,20):
   tilt=math.acos(np.clip(base[2],-1,1))+math.radians(dt);az=math.atan2(base[1],base[0])+math.radians(da);axes.append(np.array([math.sin(tilt)*math.cos(az),math.sin(tilt)*math.sin(az),math.cos(tilt)]))
 valid=[]
 for axis in axes:
  if axis[2]<.92:continue
  bearing=bottom+axis*((1.24-bottom[2])/axis[2]);local=tr.T@(bearing-to)
  if not -.29<local[0]<-.22 or np.linalg.norm(local[1:]-np.array(r155['shaft_saddle_side_bearing'])[1:])>.06:continue
  rm=np.array(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());p=raw['points']@rm.T+bottom;lo=p.min(0);hi=p.max(0);tree=BVHTree.FromPolygons(p,raw['triangles'],all_triangles=True)
  if any(tree.overlap(t) for n,t,l,h in hard if not(np.any(hi<l) or np.any(lo>h))):continue
  cost=np.linalg.norm((bottom+axis*((1.965-bottom[2])/axis[2]))-goal)**2+np.linalg.norm(axis-base)**2*.18
  if previous is not None:cost+=np.linalg.norm(axis-previous)**2*.8
  valid.append((cost,axis))
 assert valid,('No bounded right-side complete-body-clear carry',phase)
 axis=min(valid,key=lambda q:q[0])[1]
 if j==0:
  assert any(np.linalg.norm(a-base)<1e-7 for _,a in valid),'Approved starting pose not body-clear with margin'
  axis=base
 previous=axis;guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':phase,'bottom':bottom.tolist(),'axis':axis.tolist(),**info})
 assert len(guides)==len(bands)==len(cuffs)==len(motion)==j+1,'Missing complete capture sample'
 if j%15==0:print('## R156 FRAME',phase,'bend',round(info['max_centerline_bend_deg'],1),'seconds',round(time.time()-began),flush=True)
assert len(guides)==len(bands)==len(cuffs)==len(motion)==241,'Incomplete forward clock'
np.savez_compressed(O/'_work/captured_gear_B.npz',guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
guide=mesh('R156_Right_Side_Guide',guides[0],[],None);guide.hide_render=True;guide.visible_camera=False;keyed(guide,guides)
band=mesh('R156_Soft_Rifle_Sling',bands[0],bf,leather);keyed(band,bands);cuff=mesh('R156_Shaft_Cuffs',cuffs[0],cf,leather);keyed(cuff,cuffs)
for ob in (band,cuff):
 for poly in ob.data.polygons:poly.use_smooth=True
lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R156_Carried_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,raw['points'])
assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==hosts[n] for n,v in originals.items());aa=preserve.actions();assert all(aa.get(n)==v for n,v in actions.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items())
for f,hashes in samples.items():
 read.frame(int(f));assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==h for n,h in hashes.items())
read.frame(691);sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0;dest=O/'_work/Border_Rider_Forward_Soft_Sling_R156B.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
np.savez_compressed(O/'_work/captured_gear_B.npz',guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
record={'source':r155['source'],'source_sha256':r155['source_sha256'],'approved_static_source':r155['candidate'],'approved_static_source_sha256':r155['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'scope':'Complete standing-forward shot only','frame_range':[691,811],'fps':30,'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'protected_samples':samples,'visible_original':visible,'motion':motion,'bottom_reference':bottom_ref.tolist(),'axis_reference':axis_ref.tolist(),'original_cape_visible':True,'method':'Smooth coherent centerline surface-guided strap with parallel transported cross-section; guided rigid pole within approved right-side saddle region. Not native free leather or coupled rigid-body physics.','author_review':'pending','installed':False};(O/'build_B.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print('## R156 SAVED',dest.name,flush=True)
