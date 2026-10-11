"""Separate captured-actor candidate: saddle contact, full-gear rigid fit, snug sling.

The spear is guided by a saddle butt socket and measured shoulder support.
This is a secured geometric attachment, not a claim of coupled free physics.
"""
import os,sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
import inspect_fitting as read,geometry_reader as geo,body_frame,rigid_lance,propagate as preserve,build_sling as shapes
from preservation_contract_g import material,host
import body_sling_clean as seed
REF=np.load(P/'_work/body_reference.npz')['points'];RAW=np.load(P/'_work/canonical_lance.npz')
IDENT=os.environ.get('R154_AIM','standing_aim_0');TRIAL=os.environ.get('R154_TRIAL','A');PROOF=os.environ.get('R154_PROOF','1')=='1'

def mesh(name,p,f,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],[tuple(x) for x in f]);me.update();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 if mat:me.materials.append(mat)
 return ob

def keyed(ob,states,clock):
 for i,p in enumerate(states):
  k=ob.shape_key_add(name='R154_contact_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
  if i==0:ob.data.shape_keys.use_relative=False
 d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='clock'

def cup(bottom,axis):
 u=np.cross(axis,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(axis,u);p=[];f=[]
 # A close leather butt socket: closed floor, open top, 70mm deep.
 for z,r in ((-.020,.022),(.0,.027),(.070,.027),(.070,.017),(.0,.017)):
  for i in range(24):
   a=i*math.tau/24;p.append(bottom+axis*z+(u*math.cos(a)+v*math.sin(a))*r)
 for ring in range(4):
  for i in range(24):f.append((ring*24+i,ring*24+(i+1)%24,(ring+1)*24+(i+1)%24,(ring+1)*24+i))
 f.extend((tuple(reversed(range(24))),tuple(4*24+i for i in range(24))))
 return np.array(p),f

def fit_pole(bottom,rot,off,parts,previous):
 cape=next(t for n,t,lo,hi in parts if n=='BR_R89_Loop_Fitted_Cloth')
 target=rot@np.array([-.18,.045,2.055])+off
 near,n,_,d=cape.find_nearest(Vector(target));target=np.array(near)+np.array(n)*.038
 if TRIAL not in ('A','B','C'):
  # Back-bearing contact must be measured from the BACK, not a nearest
  # triangle that may belong to the inner cape face or another shoulder.
  back=rot@np.array([0.,1.,0.]);origin=rot@np.array([-.16,.8,2.02])+off
  hit=cape.ray_cast(Vector(origin),Vector(-back),1.4)
  if hit[0] is not None:target=np.array(hit[0])+back*.026
 desired=target-bottom;desired/=np.linalg.norm(desired)
 tilt=math.degrees(math.acos(desired[2]));az=math.degrees(math.atan2(desired[1],desired[0]));axes=[desired]
 for dt,da in sorted([(t,a) for t in (0,-3,3,-6,6,-12,12,-18,18,-25,25) for a in (0,-5,5,-10,10,-20,20,-40,40,-70,70)],key=lambda q:q[0]**2+.35*q[1]**2):
  t=math.radians(np.clip(tilt+dt,.2 if TRIAL in ('E','F') else 8,65));a=math.radians(az+da);axes.append(np.array([math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)]))
 if TRIAL in ('E','F'):
  for t in (0,2,4,6):
   for a in range(-180,180,30):axes.append(np.array([math.sin(math.radians(t))*math.cos(math.radians(a)),math.sin(math.radians(t))*math.sin(math.radians(a)),math.cos(math.radians(t))]))
 valid=[]
 for a in axes:
  rm=np.array(Vector((0,0,1)).rotation_difference(Vector(a)).to_matrix());p=RAW['points']@rm.T+bottom;lo=p.min(0);hi=p.max(0);tree=BVHTree.FromPolygons(p,RAW['triangles'],all_triangles=True)
  if any(tree.overlap(t) for n,t,l,h in parts if not(np.any(hi<l) or np.any(lo>h))):continue
  support=bottom+a*((target[2]-bottom[2])/a[2]);near,n,_,d=cape.find_nearest(Vector(support));gap=float(d)
  cost=float(np.linalg.norm(a-desired)**2+gap**2*(180 if TRIAL not in ('A','B','C') else 10))
  if previous is not None:cost+=np.linalg.norm(a-previous)**2*.25
  valid.append((cost,a,gap))
 assert valid,('No full-gear-clear shaft fit',IDENT,bottom.tolist(),target.tolist())
 _,axis,gap=min(valid,key=lambda x:x[0]);return axis,gap,target

def main():
 bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']==IDENT);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
 originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};materials={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o.name for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera]
 samples={}
 for f in (691,706,721,736,751,766,781,796,810):
  read.frame(f);samples[str(f)]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in visible}
 read.frame(691);tack,tfaces=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys
 # Measured saddle rear cantle, anatomically RIGHT (-X), not horse/flank origin.
 idx=np.array(json.loads((O/'saddle_inventory.json').read_bytes())['tack_components'][7]['vertices']);mask=np.all(np.isin(tfaces,idx),axis=1);saddle_tree=BVHTree.FromPolygons(tack,tfaces[mask],all_triangles=True)
 near,n,tri,d=saddle_tree.find_nearest(Vector((-.134,.025,1.494)));anchor=np.array(near)+np.array(n)*.003
 # Put the shaft on the outside right face of the actual rear cantle.
 anchor[0]-=.018
 if TRIAL!='A':anchor[1]+=.040
 if TRIAL not in ('A','B'):
  # Direct top contact, not a floating right-flank point: two centimetres
  # of saddle-mounted leather socket support the butt above the cantle.
  top=saddle_tree.ray_cast(Vector((-.030 if TRIAL in ('E','F') else -.110,.030,2)),Vector((0,0,-1)),1)
  assert top[0] is not None
  near=top[0];anchor=np.array(near)+np.array([0,0,.024])
 tie_roots=[]
 for point in ((-.100,.024,1.475),(-.125,.0,1.510)):
  q,n,_,_=saddle_tree.find_nearest(Vector(point));tie_roots.append(np.array(q)+np.array(n)*.003)
 print('## SADDLE SOCKET',anchor.tolist(),'surface',list(near),flush=True)
 mat=bpy.data.objects['BR_Spear_Strap'].data.materials[0].copy();mat.name='R154_Secured_Brown_Leather';mat.use_nodes=True
 for node in mat.node_tree.nodes:
  if node.type=='BSDF_PRINCIPLED':node.inputs['Base Color'].default_value=(.17,.063,.026,1);node.inputs['Roughness'].default_value=.76;node.inputs['Metallic'].default_value=0
 states={'guide':[],'sling':[],'cuffs':[],'cup':[],'saddle_tabs':[]};faces={};records=[];previous=None
 frames=range(691,811) if not PROOF else (691,721,751,796)
 for f in frames:
  read.frame(f);rot,off,_=body_frame.fit(REF,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bottom=tr@anchor+to;parts=[]
  for name in visible:
   p,t=geo.world(bpy.data.objects[name]);parts.append((name,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0)))
  axis,gap,target=fit_pole(bottom,rot,off,parts,None if PROOF else previous);previous=axis
  # Use actual corrected coherent mesh; never the raw pre-projection metadata.
  seed.COLLAR_HEIGHTS=(bottom[2]+.22,2.075)
  p,ff,rp,rf,info=seed.fit(bottom,axis,rot,off,bpy.data.objects,geo.world,shapes)
  # Short, near-tension retaining sling, no free dangling lower extension.
  states['sling'].append(p);faces['sling']=ff;states['cuffs'].append(rp);faces['cuffs']=rf
  states['guide'].append(np.array([bottom,bottom+axis]));faces['guide']=[]
  cp,cf=cup(bottom,axis);states['cup'].append(cp);faces['cup']=cf
  # Two short snug ties from the socket to measured rear-cantle attachment points.
  tp=[];tf=[]
  for tie in tie_roots:
   end=tr@tie+to;path=np.linspace(bottom+axis*.037,end,9);sp,sf=shapes.strip(path,.025,.003);tf.extend(tuple(k+len(tp) for k in face) for face in sf);tp.extend(sp)
  states['saddle_tabs'].append(np.array(tp));faces['saddle_tabs']=tf
  records.append({'frame':f,'bottom':bottom.tolist(),'axis':axis.tolist(),'cape_support_gap_m':gap,'support_target':target.tolist()})
  print('## CAPTURE',IDENT,f,'cape gap',round(gap,4),flush=True)
 # PROOF snapshots still use original action times, not a new actor clock.
 for name,values in states.items():
  ob=mesh('R154_'+name,values[0],faces[name],mat)
  if name=='guide':ob.hide_render=True;ob.visible_camera=False
  if PROOF:
   for i,p in enumerate(values):
    k=ob.shape_key_add(name='proof_'+str(frames[i]));k.data.foreach_set('co',p.astype(np.float32).ravel());k.interpolation='KEY_LINEAR'
    if i==0:ob.data.shape_keys.use_relative=False
   keys=ob.data.shape_keys
   for i,f in enumerate(frames):keys.eval_time=i*10;keys.keyframe_insert('eval_time',frame=f)
   for fc in keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  else:keyed(ob,values,clock)
  for poly in ob.data.polygons:poly.use_smooth=True
 lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
 with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
 pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R154_Saddle_Supported_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,bpy.data.objects['R154_guide'],RAW['points'])
 assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items());assert all(host(bpy.data.objects[n])==h for n,h in hosts.items());aa=preserve.actions();assert all(aa.get(n)==h for n,h in actions.items());assert all(material(bpy.data.materials[n])==h for n,h in materials.items())
 read.frame(691);sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0;dest=O/'_work'/('Border_Rider_'+IDENT+'_Secure_R154'+TRIAL+'.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 report={'id':IDENT,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'protected_samples':samples,'visible_original':visible,'original_material_fingerprints':materials,'original_host_fingerprints':hosts,'saddle_reference_anchor':anchor.tolist(),'saddle_surface':list(near),'saddle_component':'actual rear cantle','motion':records,'proof_only':PROOF,'method':'Rigid guided saddle butt socket, actual coherent surface-fitted retaining sling. Not free physics.','installed':False,'author_review':'pending'}
 (O/(IDENT+'_build_'+TRIAL+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('## SAVED',dest.name,flush=True)
if __name__=='__main__':main()
